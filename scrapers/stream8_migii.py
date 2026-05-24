"""
Stream 8 — JLPT 語形成 Questions from Migii JLPT.

Source: https://jlpt.migii.net  (React SPA, Vietnamese learning platform)
  JLPT N2 vocabulary practice section contains word-formation questions mixed
  with other vocabulary types. We filter for 語形成 using WordFormationLabeler.

Scraping approach (Network interception):
  Migii is a React SPA that fetches question data from a REST API.
  We use Playwright to:
    1. Navigate to the practice page.
    2. Intercept all XHR/fetch responses that return JSON arrays of questions.
    3. Parse intercepted JSON for question + answer data.
    4. Apply WordFormationLabeler to keep only 語形成 questions.

  Because the page is a SPA, we try several candidate URLs and use the first
  one that loads questions. Run diagnostic mode first if none work.

IMPORTANT — run diagnostic mode first if no records are collected:
  python main.py --stream 8 --diagnostic
  This opens a visible Chrome window, saves the rendered HTML, all intercepted
  API responses, and a screenshot to data/debug/migii_*.

Output schema (same as Stream 4/6/7):
  {
    "question":      "<sentence with blank>",
    "answers":       ["<str>", "<str>", "<str>", "<str>"],
    "correctAnswer": <int 0-3, or -1 if unknown>,
    "label":         "<prefix|suffix|compound_verb|word_formation>"
  }
"""

import json
import logging
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup

from .base_scraper import BaseScraper
from utils.text_cleaner import clean_text, normalize_blank_marker
from utils.html_parser import ruby_to_kanji_only
from utils.word_formation_labeler import WordFormationLabeler

logger = logging.getLogger(__name__)

# Candidate practice-page URLs to try in order (first that loads wins)
CANDIDATE_URLS: list[str] = [
    "https://jlpt.migii.net/en/practice/n2/vocabulary",
    "https://jlpt.migii.net/vi/practice/n2/vocabulary",
    "https://jlpt.migii.net/en/practice/jlpt-n2/vocabulary",
    "https://migii.net/en/practice/jlpt-n2/vocabulary",
    "https://jlpt.migii.net/en/practice/n2",
]

# API response keys to look for in intercepted JSON (update after diagnostic run)
_Q_KEY   = "question"    # key holding question text in question object
_ANS_KEY = "answers"     # key holding list of answer strings
_COR_KEY = "correct"     # key holding correct answer (index or text)

# Wait this long for the practice page to load questions (ms)
_PAGE_TIMEOUT = 20_000
_IDLE_TIMEOUT = 8_000


class MigiiScraper(BaseScraper):
    """Scraper for JLPT N2 word-formation questions from Migii JLPT.

    Uses Playwright network interception to capture the question API responses.
    Run with --diagnostic first to find the correct URL and API key names.
    """

    stream_name = "stream8"

    def __init__(self, diagnostic: bool = False, **kwargs) -> None:
        super().__init__(**kwargs)
        self._labeler    = WordFormationLabeler()
        self._diagnostic = diagnostic

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def scrape_all(self) -> list[dict[str, Any]]:
        """Scrape WF questions from Migii JLPT N2 vocabulary practice."""
        return self.scrape(CANDIDATE_URLS)

    def scrape(self, urls: list[str] = CANDIDATE_URLS) -> list[dict[str, Any]]:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            logger.error(
                "playwright not installed. "
                "Run: pip install playwright && playwright install chromium"
            )
            return []

        all_records: list[dict[str, Any]] = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=not self._diagnostic)
            ctx     = browser.new_context()
            page    = ctx.new_page()
            try:
                records = self._run(page, urls)
                all_records.extend(records)
            except Exception as exc:
                logger.error("Scrape failed: %s", exc, exc_info=True)
            finally:
                browser.close()
        return all_records

    # ------------------------------------------------------------------
    # Main run
    # ------------------------------------------------------------------

    def _run(self, page: Any, urls: list[str]) -> list[dict[str, Any]]:
        from playwright.sync_api import TimeoutError as PWTimeout

        # ── Set up network interception ────────────────────────────────
        intercepted: list[dict] = []   # list of parsed JSON from API responses
        raw_bodies:  list[str]  = []   # raw response bodies for diagnostic

        def _on_response(response: Any) -> None:
            ct = response.headers.get("content-type", "")
            if "json" not in ct:
                return
            try:
                body = response.json()
                intercepted.append({"url": response.url, "body": body})
                raw_bodies.append(json.dumps(body, ensure_ascii=False)[:500])
            except Exception:
                pass

        page.on("response", _on_response)

        # ── Try each candidate URL until one loads questions ───────────
        loaded_url = None
        for url in urls:
            logger.info("Trying: %s", url)
            intercepted.clear()
            raw_bodies.clear()
            try:
                page.goto(url, wait_until="networkidle", timeout=_PAGE_TIMEOUT)
            except PWTimeout:
                logger.warning("Timeout on %s", url)
                continue
            except Exception as exc:
                logger.warning("Error on %s: %s", url, exc)
                continue

            # Wait a bit more for lazy-loaded API calls
            page.wait_for_timeout(3_000)

            if intercepted:
                loaded_url = url
                logger.info("Questions intercepted from: %s (%d API calls)", url, len(intercepted))
                break
            else:
                logger.warning("No JSON API responses on %s", url)

        # ── Diagnostic: dump everything and exit ───────────────────────
        if self._diagnostic:
            self._save_diagnostic(page, intercepted, raw_bodies, loaded_url)
            return []

        if not loaded_url:
            logger.error(
                "Could not load any Migii practice URL. "
                "Run with --diagnostic to inspect and update CANDIDATE_URLS."
            )
            return []

        # ── Parse question records from intercepted API responses ──────
        records = self._parse_intercepted(intercepted)

        # ── If page paginates or has "Next" button, click through ──────
        records.extend(self._scrape_remaining_pages(page, intercepted))

        logger.info("Migii: %d WF records collected", len(records))
        return records

    # ------------------------------------------------------------------
    # Page navigation (click through question sets)
    # ------------------------------------------------------------------

    def _scrape_remaining_pages(
        self, page: Any, intercepted: list[dict]
    ) -> list[dict[str, Any]]:
        """Click 'Next' or pagination buttons to load more questions."""
        from playwright.sync_api import TimeoutError as PWTimeout

        records: list[dict[str, Any]] = []
        seen_urls: set[str] = {r["url"] for r in intercepted}

        new_intercepted: list[dict] = []

        def _on_new_response(response: Any) -> None:
            ct = response.headers.get("content-type", "")
            if "json" not in ct or response.url in seen_urls:
                return
            try:
                body = response.json()
                new_intercepted.append({"url": response.url, "body": body})
                seen_urls.add(response.url)
            except Exception:
                pass

        page.on("response", _on_new_response)

        # Common next/pagination button selectors for React quiz apps
        next_selectors = [
            "button[class*='next']",
            "button[class*='Next']",
            "[aria-label*='next']",
            "button[class*='submit']",
            ".next-btn",
            ".btn-next",
        ]

        for _ in range(50):   # up to 50 additional pages
            new_intercepted.clear()
            clicked = False
            for sel in next_selectors:
                try:
                    page.click(sel, timeout=2_000)
                    page.wait_for_timeout(2_000)
                    clicked = True
                    break
                except PWTimeout:
                    continue

            if not clicked:
                break

            if new_intercepted:
                records.extend(self._parse_intercepted(new_intercepted))
            else:
                break

        return records

    # ------------------------------------------------------------------
    # Parse intercepted API responses → records
    # ------------------------------------------------------------------

    def _parse_intercepted(self, intercepted: list[dict]) -> list[dict[str, Any]]:
        """Extract WF question records from all intercepted API responses."""
        records: list[dict[str, Any]] = []
        for item in intercepted:
            body = item.get("body")
            if not body:
                continue
            try:
                new = self._parse_question_payload(body, item["url"])
                records.extend(new)
            except Exception as exc:
                logger.debug("Could not parse response from %s: %s", item["url"], exc)
        return records

    def _parse_question_payload(
        self, payload: Any, source_url: str
    ) -> list[dict[str, Any]]:
        """Try to extract question records from a JSON payload.

        Migii API responses may have several shapes:
          - List of question objects directly: [{question, answers, correct}, ...]
          - Nested: {data: [{...}]}  or  {questions: [{...}]}  or  {items: [{...}]}
        """
        question_list: list[Any] = []

        if isinstance(payload, list):
            question_list = payload
        elif isinstance(payload, dict):
            for key in ("questions", "data", "items", "results", "list"):
                val = payload.get(key)
                if isinstance(val, list) and val:
                    question_list = val
                    break

        if not question_list:
            return []

        records: list[dict[str, Any]] = []
        for obj in question_list:
            if not isinstance(obj, dict):
                continue
            record = self._parse_question_obj(obj)
            if record:
                records.append(record)

        if records:
            logger.debug("  %s → %d questions (%d WF)", source_url, len(question_list), len(records))
        return records

    def _parse_question_obj(self, obj: dict) -> dict[str, Any] | None:
        """Parse a single question object from the API JSON."""
        # ── Question text ──────────────────────────────────────────────
        q_raw = ""
        for key in (_Q_KEY, "content", "text", "sentence", "title", "question_text"):
            val = obj.get(key)
            if isinstance(val, str) and val.strip():
                q_raw = val
                break
        if not q_raw:
            return None

        question = normalize_blank_marker(clean_text(q_raw))
        if not question:
            return None

        # ── Answer choices ─────────────────────────────────────────────
        answers: list[str] = []
        for key in (_ANS_KEY, "choices", "options", "selections"):
            val = obj.get(key)
            if isinstance(val, list):
                # Answers can be strings or objects {text:..., id:...}
                for item in val:
                    if isinstance(item, str):
                        answers.append(clean_text(item))
                    elif isinstance(item, dict):
                        for ak in ("text", "content", "answer", "value", "label"):
                            txt = item.get(ak)
                            if isinstance(txt, str) and txt.strip():
                                answers.append(clean_text(txt))
                                break
                if answers:
                    break

        answers = [a for a in answers if a]
        if len(answers) != 4:
            return None

        # ── Correct answer index ───────────────────────────────────────
        correct_idx = self._resolve_correct(obj, answers)

        # ── WF label ──────────────────────────────────────────────────
        label = self._labeler.detect(answers, question)
        if not label:
            return None

        return {
            "question":      question,
            "answers":       answers,
            "correctAnswer": correct_idx,
            "label":         label,
        }

    def _resolve_correct(self, obj: dict, answers: list[str]) -> int:
        """Try to extract the correct answer index from a question object."""
        for key in (_COR_KEY, "correct_answer", "answer", "correctIndex",
                    "correct_index", "rightAnswer", "right_answer"):
            val = obj.get(key)
            if val is None:
                continue

            # Integer index (0-based or 1-based)
            if isinstance(val, int):
                if 0 <= val < len(answers):
                    return val
                if 1 <= val <= len(answers):
                    return val - 1

            # String that is a number
            if isinstance(val, str) and val.isdigit():
                v = int(val)
                if 0 <= v < len(answers):
                    return v
                if 1 <= v <= len(answers):
                    return v - 1

            # String matching an answer text
            if isinstance(val, str):
                ct = clean_text(val)
                for i, ans in enumerate(answers):
                    if ans == ct or (ans and ans in ct) or (ct and ct in ans):
                        return i

        return -1

    # ------------------------------------------------------------------
    # Diagnostic helper
    # ------------------------------------------------------------------

    def _save_diagnostic(
        self,
        page: Any,
        intercepted: list[dict],
        raw_bodies: list[str],
        loaded_url: str | None,
    ) -> None:
        debug_dir = Path("data") / "debug"
        debug_dir.mkdir(parents=True, exist_ok=True)

        # Rendered page HTML
        html_path = debug_dir / "migii_diagnostic.html"
        html_path.write_text(page.content(), encoding="utf-8")

        # Screenshot
        shot_path = debug_dir / "migii_screenshot.png"
        page.screenshot(path=str(shot_path), full_page=True)

        # All intercepted JSON responses
        api_path = debug_dir / "migii_api_responses.json"
        api_path.write_text(
            json.dumps(intercepted, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        logger.info("HTML saved      : %s", html_path)
        logger.info("Screenshot      : %s", shot_path)
        logger.info("API responses   : %s  (%d calls)", api_path, len(intercepted))
        if loaded_url:
            logger.info("Loaded URL      : %s", loaded_url)
        else:
            logger.warning(
                "No URL loaded successfully. "
                "Add the correct URL to CANDIDATE_URLS in stream8_migii.py"
            )
        logger.info(
            "\nNext steps:\n"
            "  1. Open migii_api_responses.json — look for arrays with "
            "question/answers fields\n"
            "  2. Update _Q_KEY, _ANS_KEY, _COR_KEY at the top of stream8_migii.py\n"
            "  3. If no API responses: open migii_screenshot.png to see "
            "what loaded, fix CANDIDATE_URLS"
        )
