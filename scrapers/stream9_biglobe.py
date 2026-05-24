"""
Stream 9 — JLPT 語形成 Questions from nifongo/kentei (biglobe.ne.jp).

Source: https://www7a.biglobe.ne.jp/nifongo/kentei/gss.html
  6 practice sets (問題1–6), each with 20 語形成 questions at JLPT N2 level.
  Question pages: gss_001.html – gss_006.html
  Answer pages:   gssa_001.html – gssa_006.html

Scraping approach (static HTML):
  Pages are static XHTML — no JavaScript needed.
  Questions: <dl class="t4"> with <dt> (sentence) / <dd> (choices).
  Blank marker in questions: 〔 &nbsp; 〕 → normalized to （　）.
  Correct answers: table on answer page, 1-based index → converted to 0-based.

Output schema (same as Stream 4/6/7/8):
  {
    "question":      "<sentence with blank>",
    "answers":       ["<str>", "<str>", "<str>", "<str>"],
    "correctAnswer": <int 0-3, or -1 if unknown>,
    "label":         "<prefix|suffix|compound_verb|word_formation>"
  }
"""

import logging
import time
import warnings
from typing import Any

import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

from .base_scraper import BaseScraper
from utils.text_cleaner import clean_text, normalize_blank_marker
from utils.html_parser import ruby_to_kanji_only
from utils.word_formation_labeler import WordFormationLabeler

logger = logging.getLogger(__name__)

BASE_URL = "https://www7a.biglobe.ne.jp/nifongo/kentei/"
N_SETS   = 6
_HEADERS = {"User-Agent": "Mozilla/5.0 (research scraper; educational use)"}
_DELAY   = 1.0   # seconds between requests (polite crawling)


class BiglobeScraper(BaseScraper):
    """Scraper for JLPT N2 語形成 questions from nifongo/kentei (biglobe.ne.jp).

    Fetches 6 static HTML problem sets and their answer pages using requests.
    No JavaScript / Playwright required.
    """

    stream_name = "stream9"

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._labeler = WordFormationLabeler()

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def scrape(self, urls: list[str] | None = None) -> list[dict[str, Any]]:
        """BaseScraper interface — delegates to scrape_all (URLs unused)."""
        return self.scrape_all()

    def scrape_all(self) -> list[dict[str, Any]]:
        """Scrape all 6 problem sets (120 questions) from biglobe."""
        records: list[dict[str, Any]] = []
        for i in range(1, N_SETS + 1):
            q_url = f"{BASE_URL}gss_{i:03d}.html"
            a_url = f"{BASE_URL}gssa_{i:03d}.html"
            logger.info("Fetching set %d: %s", i, q_url)
            try:
                q_html = self._fetch(q_url)
                time.sleep(_DELAY)
                a_html = self._fetch(a_url)
                time.sleep(_DELAY)
            except Exception as exc:
                logger.error("Failed to fetch set %d: %s", i, exc)
                continue

            answers_map = self._parse_answers(a_html)
            new_records = self._parse_questions(q_html, answers_map)
            logger.info("  Set %d: %d WF records", i, len(new_records))
            records.extend(new_records)

        logger.info("Biglobe: %d WF records total", len(records))
        return records

    # ------------------------------------------------------------------
    # HTTP fetch
    # ------------------------------------------------------------------

    def _fetch(self, url: str) -> str:
        resp = requests.get(url, headers=_HEADERS, timeout=15)
        resp.raise_for_status()
        resp.encoding = "utf-8"
        return resp.text

    # ------------------------------------------------------------------
    # Parse answer page → {question_number (1-based): correct_idx (0-based)}
    # ------------------------------------------------------------------

    def _parse_answers(self, html: str) -> dict[int, int]:
        """Extract correct answer indices from the answer table.

        The table has two groups of 10 (q1-10, q11-20); all <td class="c0">
        cells appear in order and hold 1-based choice numbers.
        """
        soup   = BeautifulSoup(html, "lxml")
        result: dict[int, int] = {}
        for i, td in enumerate(soup.select("td.c0"), start=1):
            try:
                result[i] = int(td.get_text(strip=True)) - 1
            except (ValueError, TypeError):
                pass
        return result

    # ------------------------------------------------------------------
    # Parse question page → records
    # ------------------------------------------------------------------

    def _parse_questions(
        self, html: str, answers_map: dict[int, int]
    ) -> list[dict[str, Any]]:
        """Extract question records from <dl class="t4"> on the question page."""
        soup = BeautifulSoup(html, "lxml")
        dl   = soup.find("dl", class_="t4")
        if not dl:
            logger.warning("No <dl class='t4'> found on question page")
            return []

        dt_list = dl.find_all("dt")
        dd_list = dl.find_all("dd")

        records: list[dict[str, Any]] = []
        for q_num, (dt, dd) in enumerate(zip(dt_list, dd_list), start=1):

            # ── Question text ────────────────────────────────────────
            q_raw    = ruby_to_kanji_only(str(dt))
            question = normalize_blank_marker(clean_text(q_raw))
            if not question:
                continue

            # ── Answer choices ───────────────────────────────────────
            answers = [
                clean_text(ruby_to_kanji_only(str(li)))
                for li in dd.select("ol > li")
            ]
            answers = [a for a in answers if a]
            if len(answers) != 4:
                continue

            # ── Correct answer (0-based) ─────────────────────────────
            correct_idx = answers_map.get(q_num, -1)

            # ── WF label ─────────────────────────────────────────────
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
