"""
Stream 7 — JLPT 語形成 Questions from JPDrills.

Source: https://www.jpdrills.com/practice/Japanese/38/JLPT_N2_Vocabulary/Practice
  JLPT N2 vocabulary practice set containing word-formation questions mixed
  with other vocabulary types. We filter for 語形成 using WordFormationLabeler.

Scraping approach:
  JPDrills renders questions via JavaScript. After page load, the JS variable
  window.fullQuizArr contains the current question data including the correct
  answer. We read this via page.evaluate() and advance using loadNextQuestion().

  Key JS variables (readable via page.evaluate):
    window.correctArr    — correct answer text (e.g. "だらしない")
    window.correctIdArr  — button ID of correct choice (e.g. "1.4")
    window.fullQuizArr   — full question JSON from /api/practice/next.php

  We call window.loadNextQuestion() to advance without submitting an answer,
  which avoids triggering the guest daily cap check.

Output schema (same as Stream 4/6):
  {
    "question":      "<sentence with blank>",
    "answers":       ["<str>", "<str>", "<str>", "<str>"],
    "correctAnswer": <int 0-3, or -1 if unknown>,
    "label":         "<prefix|suffix|compound_verb|word_formation>"
  }

Note: blank marker is __________ (underscores) on JPDrills, normalized to （　）
      by normalize_blank_marker. The labeler's _guess_from_context handles both.
"""

import logging
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup

from .base_scraper import BaseScraper
from utils.text_cleaner import clean_text, normalize_blank_marker
from utils.html_parser import ruby_to_kanji_only
from utils.word_formation_labeler import WordFormationLabeler

logger = logging.getLogger(__name__)

PRACTICE_URL = "https://www.jpdrills.com/practice/Japanese/38/JLPT_N2_Vocabulary/Practice"

# Stop after this many questions (guest daily limit is ~50–100 answered questions;
# we're not submitting answers so we can usually fetch more)
MAX_QUESTIONS = 300


class JPDrillsScraper(BaseScraper):
    """Scraper for JLPT N2 word-formation questions from JPDrills.

    Uses Playwright + page.evaluate() to read question data from JS variables
    without submitting answers (avoids triggering the guest daily cap).
    """

    stream_name = "stream7"

    def __init__(self, diagnostic: bool = False, **kwargs) -> None:
        super().__init__(**kwargs)
        self._labeler    = WordFormationLabeler()
        self._diagnostic = diagnostic

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def scrape_all(self) -> list[dict[str, Any]]:
        """Scrape WF questions from JPDrills N2 vocabulary set."""
        return self.scrape(PRACTICE_URL)

    def scrape(self, url: str = PRACTICE_URL) -> list[dict[str, Any]]:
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
            page    = browser.new_page()
            try:
                records = self._run(page, url)
                all_records.extend(records)
            except Exception as exc:
                logger.error("Scrape failed: %s", exc, exc_info=True)
            finally:
                browser.close()
        return all_records

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    def _run(self, page: Any, url: str) -> list[dict[str, Any]]:
        from playwright.sync_api import TimeoutError as PWTimeout

        logger.info("Loading JPDrills: %s", url)
        page.goto(url, wait_until="networkidle", timeout=30_000)

        # Accept cookie banner if present
        try:
            page.click("#acceptCookies", timeout=3_000)
        except Exception:
            pass

        # ── Diagnostic: dump rendered HTML + screenshot ─────────────
        if self._diagnostic:
            self._save_diagnostic(page)
            logger.info(
                "Diagnostic saved to data/debug/. "
                "Inspect jpdrills_diagnostic.html and update selectors if needed."
            )
            return []

        # ── Wait for the JS to populate fullQuizArr on first question ──
        try:
            page.wait_for_function(
                "window.fullQuizArr && window.fullQuizArr.question_id",
                timeout=15_000,
            )
        except PWTimeout:
            logger.error(
                "fullQuizArr not populated after 15 s. "
                "The guest session may have expired or the page structure changed."
            )
            return []

        records: list[dict[str, Any]] = []
        seen_qids: set[str] = set()

        for attempt in range(MAX_QUESTIONS):
            # ── Read current question from JS context ──────────────────
            card = self._read_card(page)
            if not card:
                logger.info("No card data at attempt %d, stopping", attempt)
                break

            qid = card.get("question_id", "")
            if qid and qid in seen_qids:
                logger.info("Seen question %s before — full loop completed", qid)
                break
            if qid:
                seen_qids.add(qid)

            # ── Parse + label ──────────────────────────────────────────
            record = self._build_record(card)
            if record:
                records.append(record)
                logger.debug(
                    "[%d] %s… → %s (correct=%s)",
                    len(records), record["question"][:35],
                    record["label"], record["correctAnswer"]
                )

            # ── Advance without submitting an answer ───────────────────
            prev_qid = qid
            advanced = self._advance(page, prev_qid)
            if not advanced:
                logger.info("Could not advance after attempt %d", attempt)
                break

            self.polite_sleep()

        logger.info("JPDrills: %d WF records collected", len(records))
        return records

    # ------------------------------------------------------------------
    # Read card data from JS context
    # ------------------------------------------------------------------

    def _read_card(self, page: Any) -> dict[str, Any] | None:
        """Extract current question data using page.evaluate()."""
        try:
            return page.evaluate("""() => {
                // Correct answer from JS globals
                const correctText = window.correctArr   || '';
                const correctId   = window.correctIdArr || '';

                // question_id from fullQuizArr
                const qa  = window.fullQuizArr;
                const qid = qa ? String(qa.question_id || '') : '';

                // Question text: div.col-xs-12 immediately before #choice-grp-parent
                const choiceGrp = document.getElementById('choice-grp-parent');
                const choicesWrapper = choiceGrp ? choiceGrp.closest('.col-xs-12') : null;
                const questionDiv    = choicesWrapper ? choicesWrapper.previousElementSibling : null;
                const questionText   = questionDiv ? questionDiv.textContent.trim() : '';

                // Answer choices: buttons inside #choice-grp-parent (ordered)
                const buttons = choiceGrp
                    ? Array.from(choiceGrp.querySelectorAll('button'))
                    : [];
                const answers = buttons.map(b => b.textContent.trim());

                return {
                    question_id:  qid,
                    question:     questionText,
                    answers:      answers,
                    correct_text: correctText,
                    correct_id:   correctId,
                };
            }""")
        except Exception as exc:
            logger.warning("page.evaluate() failed: %s", exc)
            return None

    # ------------------------------------------------------------------
    # Build output record
    # ------------------------------------------------------------------

    def _build_record(self, card: dict[str, Any]) -> dict[str, Any] | None:
        q_raw   = card.get("question", "")
        answers = card.get("answers", [])

        # Normalize blank marker: "________" → "（　）"
        question = normalize_blank_marker(clean_text(q_raw))
        if not question:
            return None

        answers = [clean_text(a) for a in answers if a]
        if len(answers) != 4:
            return None

        # Determine correct answer index
        correct_idx = self._resolve_correct_idx(
            card.get("correct_text", ""),
            card.get("correct_id",   ""),
            answers,
        )

        # Filter + label via question context
        label = self._labeler.detect(answers, question)
        if not label:
            return None  # not a WF question

        return {
            "question":      question,
            "answers":       answers,
            "correctAnswer": correct_idx,
            "label":         label,
        }

    def _resolve_correct_idx(
        self, correct_text: str, correct_id: str, answers: list[str]
    ) -> int:
        """Resolve the 0-based correct answer index.

        Strategy 1: match correct_text (JS correctArr) against answer list.
        Strategy 2: parse button ID "q.N" → N-1 (JS correctIdArr format).
        """
        # Strategy 1: text match
        if correct_text:
            ct = clean_text(correct_text)
            for i, ans in enumerate(answers):
                if ans == ct or (ans and ans in ct) or (ct and ct in ans):
                    return i

        # Strategy 2: button ID "1.4" → index 3
        if correct_id and "." in str(correct_id):
            try:
                idx = int(str(correct_id).split(".")[-1]) - 1
                if 0 <= idx < len(answers):
                    return idx
            except ValueError:
                pass

        return -1

    # ------------------------------------------------------------------
    # Advance to next question
    # ------------------------------------------------------------------

    def _advance(self, page: Any, prev_qid: str) -> bool:
        """Call loadNextQuestion() and wait for a new question to load."""
        from playwright.sync_api import TimeoutError as PWTimeout

        try:
            page.evaluate("window.loadNextQuestion()")
        except Exception as exc:
            logger.warning("loadNextQuestion() failed: %s", exc)
            # Fallback: click the Continue button if present
            try:
                page.click("button#nextQuestion", timeout=3_000)
            except Exception:
                return False

        # Wait for fullQuizArr to update to a different question
        js_wait = f"""
            window.fullQuizArr &&
            window.fullQuizArr.question_id &&
            String(window.fullQuizArr.question_id) !== {repr(prev_qid)}
        """
        try:
            page.wait_for_function(js_wait, timeout=10_000)
            return True
        except PWTimeout:
            return False

    # ------------------------------------------------------------------
    # Diagnostic helper
    # ------------------------------------------------------------------

    def _save_diagnostic(self, page: Any) -> None:
        debug_dir = Path("data") / "debug"
        debug_dir.mkdir(parents=True, exist_ok=True)

        html_path = debug_dir / "jpdrills_diagnostic.html"
        shot_path = debug_dir / "jpdrills_screenshot.png"

        html_path.write_text(page.content(), encoding="utf-8")
        page.screenshot(path=str(shot_path), full_page=True)

        logger.info("HTML saved : %s", html_path)
        logger.info("Screenshot : %s", shot_path)
