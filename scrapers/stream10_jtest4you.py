"""
Stream 10 — JLPT 語形成 Questions from JapaneseTest4You.

Source: https://japanesetest4you.com/category/jlpt-n2/jlpt-n2-vocabulary-test/
  N2 vocabulary exercises 1–N containing word-formation questions mixed with
  other vocabulary types. We filter for 語形成 using WordFormationLabeler.

Scraping approach (static HTML):
  Each exercise is a WordPress post rendered as static HTML.
  Questions: <p> elements containing "______" as blank + <input type="radio">
             for each answer choice (values 1–4).
  Answer key: paragraph starting "Question N: M" where M is the 1-based index.

Output schema (same as Stream 4/6/7/8/9):
  {
    "question":      "<sentence with blank>",
    "answers":       ["<str>", "<str>", "<str>", "<str>"],
    "correctAnswer": <int 0-3, or -1 if unknown>,
    "label":         "<prefix|suffix|compound_verb|word_formation>"
  }
"""

import logging
import re
import time
from typing import Any

import requests
from bs4 import BeautifulSoup

from .base_scraper import BaseScraper
from utils.text_cleaner import clean_text, normalize_blank_marker
from utils.word_formation_labeler import WordFormationLabeler

logger = logging.getLogger(__name__)

BASE_URL     = "https://japanesetest4you.com"
EXERCISE_URL = BASE_URL + "/japanese-language-proficiency-test-jlpt-n2-vocabulary-exercise-{n}/"
_HEADERS     = {"User-Agent": "Mozilla/5.0 (research scraper; educational use)"}
_DELAY       = 1.5   # seconds between requests

# Answer key pattern: "Question 1: 2 (full sentence...)"
_RE_ANSWER_KEY = re.compile(r"Question\s+(\d+):\s+(\d+)", re.IGNORECASE)


def _discover_max_exercise(session: requests.Session) -> int:
    """Find the highest vocabulary exercise number by scanning category pages."""
    max_n = 0
    for page in range(1, 10):
        url = f"{BASE_URL}/category/jlpt-n2/jlpt-n2-vocabulary-test/" + (
            "" if page == 1 else f"page/{page}/"
        )
        try:
            resp = session.get(url, timeout=15)
            if resp.status_code == 404:
                break
            nums = re.findall(r"vocabulary-exercise-(\d+)", resp.text)
            if not nums:
                break
            max_n = max(max_n, max(int(n) for n in nums))
        except Exception:
            break
    return max_n or 26   # fallback to known count


class JTest4YouScraper(BaseScraper):
    """Scraper for JLPT N2 語形成 questions from JapaneseTest4You.

    Fetches all N2 vocabulary exercises and filters for 語形成 questions.
    No JavaScript / Playwright required.
    """

    stream_name = "stream10"

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._labeler = WordFormationLabeler()

    # ------------------------------------------------------------------
    # BaseScraper interface
    # ------------------------------------------------------------------

    def scrape(self, urls: list[str] | None = None) -> list[dict[str, Any]]:
        return self.scrape_all()

    def scrape_all(self) -> list[dict[str, Any]]:
        """Scrape all N2 vocabulary exercises and return 語形成 records."""
        session = requests.Session()
        session.headers.update(_HEADERS)

        max_n = _discover_max_exercise(session)
        logger.info("JTest4You: discovered %d vocabulary exercises", max_n)

        records: list[dict[str, Any]] = []
        for n in range(1, max_n + 1):
            url = EXERCISE_URL.format(n=n)
            logger.info("Fetching exercise %d: %s", n, url)
            try:
                resp = session.get(url, timeout=15)
                resp.raise_for_status()
                resp.encoding = "utf-8"
            except Exception as exc:
                logger.warning("  Skipping exercise %d: %s", n, exc)
                time.sleep(_DELAY)
                continue

            new = self._parse_exercise(resp.text, url)
            logger.info("  Exercise %d: %d WF records", n, len(new))
            records.extend(new)
            time.sleep(_DELAY)

        logger.info("JTest4You: %d WF records total", len(records))
        return records

    # ------------------------------------------------------------------
    # Parse a single exercise page
    # ------------------------------------------------------------------

    def _parse_exercise(self, html: str, source_url: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "lxml")

        # ── Extract answer key {1-based question num → 0-based answer idx} ─
        answers_map = self._parse_answer_key(soup)

        # ── Extract questions ────────────────────────────────────────────
        records: list[dict[str, Any]] = []
        q_num = 0

        for p in soup.find_all("p"):
            # Identify question paragraphs: contain "_____" and radio inputs
            inputs = p.find_all("input", attrs={"type": "radio"})
            raw_text = p.get_text()
            if not inputs or "_____" not in raw_text:
                continue

            q_num += 1

            # ── Question text: strip the leading "N. " and the answer choices
            # The first text node before the first <br> is the question line
            first_text = ""
            for child in p.children:
                text_str = str(child)
                if "<br" in text_str or "<input" in text_str:
                    break
                if hasattr(child, "get_text"):
                    first_text += child.get_text()
                else:
                    first_text += str(child)

            # Strip leading "N. " question number
            first_text = re.sub(r"^\s*\d+\.\s*", "", first_text).strip()
            question = normalize_blank_marker(clean_text(first_text))
            if not question:
                continue

            # ── Answer choices: text nodes following each <input> ────────
            answers: list[str] = []
            for inp in inputs:
                # Gather text between this <input> and the next <br> or <input>
                ans_text = ""
                node = inp.next_sibling
                while node is not None:
                    ns = str(node)
                    if "<br" in ns or "<input" in ns:
                        break
                    if hasattr(node, "get_text"):
                        ans_text += node.get_text()
                    else:
                        ans_text += str(node)
                    node = node.next_sibling
                cleaned = clean_text(ans_text)
                if cleaned:
                    answers.append(cleaned)

            answers = [a for a in answers if a]
            if len(answers) != 4:
                continue

            # ── Correct answer ───────────────────────────────────────────
            correct_idx = answers_map.get(q_num, -1)

            # ── WF label ─────────────────────────────────────────────────
            label = self._labeler.detect(answers, question)
            if not label:
                continue

            records.append({
                "question":      question,
                "answers":       answers,
                "correctAnswer": correct_idx,
                "label":         label,
            })

        return records

    # ------------------------------------------------------------------
    # Parse answer key section
    # ------------------------------------------------------------------

    def _parse_answer_key(self, soup: BeautifulSoup) -> dict[int, int]:
        """Return {1-based question num: 0-based correct answer index}."""
        result: dict[int, int] = {}
        # Find the paragraph containing "Answer Key:" header
        for strong in soup.find_all("strong"):
            if "answer key" in strong.get_text(strip=True).lower():
                # The answer text is in the next <p> sibling
                node = strong.find_parent("p")
                if node:
                    node = node.find_next_sibling("p")
                if node:
                    text = node.get_text(" ")
                    for m in _RE_ANSWER_KEY.finditer(text):
                        q = int(m.group(1))
                        a = int(m.group(2))
                        result[q] = a - 1   # convert to 0-based
                break
        return result
