"""
Stream 6 — JLPT 語形成 Practice Questions from infinitemind.jp.

Source: https://www.infinitemind.jp/jlpt-n1-n2/
  A Japanese language school providing JLPT N1/N2 practice sets. The word-
  formation exercises (語形成) are rendered via an AYS Quiz WordPress plugin.

Available volumes with word-formation content (all N2, 8 questions each):
  Vol 1: /n2-exercises01/jlpt-test-for-n2-vol-1-word-formation/
  Vol 2: /n2-exercises01/jlpt-test-for-n2-vol2-word-formation/
  Vol 3: /n2-exercises03/jlpt-test-for-n2-vol3-word-formation/
  Vol 4: /n2-exercises03/jlpt-test-for-n2-vol4-word-formation/
  Vol 5: /n2-exercises05/jlpt-test-for-n2-vol-5-word-formation/

Each page contains 8 questions in the format:
  - Question sentence with （　　　） blank
  - 4 answer choices (numbered 1–4)
  - Japanese explanation starting with 「correct_word」
  - English explanation

Correct answer extraction:
  The explanation always quotes the completed word in 「」brackets. We match
  the quoted morpheme back to one of the 4 answer choices. For conjugated
  compound-verb forms (e.g., 「～そこなう」 ↔ そこねた), we fall back to
  longest-common-prefix matching.

Output schema (same as Stream 4):
  {
    "question":      "<sentence with （　） blank>",
    "answers":       ["<str>", "<str>", "<str>", "<str>"],
    "correctAnswer": <int 0-3, or -1 if extraction failed>,
    "label":         "<prefix|suffix|compound_verb|word_formation>"
  }

Usage:
  scraper = InfinitemindScraper(output_dir="data/raw")
  records = scraper.scrape_all()
"""

import logging
import re
from typing import Any

from bs4 import BeautifulSoup

from .base_scraper import BaseScraper
from utils.text_cleaner import clean_text, normalize_blank_marker
from utils.html_parser import normalize_ruby_html
from utils.word_formation_labeler import WordFormationLabeler

logger = logging.getLogger(__name__)

# All confirmed WF practice URLs on infinitemind.jp (N2, Vol 1–5, 8 questions each)
WF_URLS: list[str] = [
    "https://www.infinitemind.jp/jlpt-n1-n2/n2-exercises01/jlpt-test-for-n2-vol-1-word-formation/",
    "https://www.infinitemind.jp/jlpt-n1-n2/n2-exercises01/jlpt-test-for-n2-vol2-word-formation/",
    "https://www.infinitemind.jp/jlpt-n1-n2/n2-exercises03/jlpt-test-for-n2-vol3-word-formation/",
    "https://www.infinitemind.jp/jlpt-n1-n2/n2-exercises03/jlpt-test-for-n2-vol4-word-formation/",
    "https://www.infinitemind.jp/jlpt-n1-n2/n2-exercises05/jlpt-test-for-n2-vol-5-word-formation/",
]

# Regex: extract text between Japanese quotation marks 「…」
_RE_QUOTED = re.compile(r"「([^」]+)」")


def _longest_common_prefix(a: str, b: str) -> str:
    """Return the longest prefix shared by strings a and b."""
    result = []
    for ca, cb in zip(a, b):
        if ca != cb:
            break
        result.append(ca)
    return "".join(result)


def _match_answer(quoted_raw: str, answers: list[str]) -> int:
    """Find which answer (0-indexed) best matches the quoted morpheme.

    Strategy:
    1. Strip leading ～ from quoted word: 「～化」→ 化
    2. Direct substring: check if answer ⊆ quoted or quoted ⊆ answer
    3. LCP fallback: pick answer with longest common prefix to quoted
       (handles conjugated forms like そこなう ↔ そこねた)

    Returns index 0-3, or -1 if no match found.
    """
    quoted = quoted_raw.lstrip("～〜")

    # 1. Direct substring match
    for i, ans in enumerate(answers):
        if ans and (ans in quoted or quoted in ans):
            return i

    # 2. LCP fallback (require ≥ 2 chars in common)
    lcp_lengths = [len(_longest_common_prefix(ans, quoted)) for ans in answers]
    best_len = max(lcp_lengths)
    if best_len >= 2:
        return lcp_lengths.index(best_len)

    return -1


class InfinitemindScraper(BaseScraper):
    """Scraper for JLPT word-formation practice from infinitemind.jp.

    The quiz content is rendered by JavaScript (AYS Quiz plugin), so Playwright
    is required. All 8 questions per page are fully present in the rendered DOM.
    """

    stream_name = "stream6"

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._labeler = WordFormationLabeler()

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def scrape_all(self) -> list[dict[str, Any]]:
        """Scrape all known WF exercise pages from infinitemind.jp."""
        return self.scrape(WF_URLS)

    def scrape(self, urls: list[str]) -> list[dict[str, Any]]:
        """Scrape word-formation questions from the given infinitemind.jp URLs."""
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            logger.error("playwright not installed.")
            return []

        all_records: list[dict[str, Any]] = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page()
            for url in urls:
                try:
                    records = self._scrape_page(page, url)
                    all_records.extend(records)
                    logger.info("  %s -> %d record(s)", url, len(records))
                except Exception as exc:
                    logger.error("Failed: %s — %s", url, exc)
                self.polite_sleep()
            browser.close()
        return all_records

    # ------------------------------------------------------------------
    # Per-page scraping
    # ------------------------------------------------------------------

    def _scrape_page(self, page: Any, url: str) -> list[dict[str, Any]]:
        """Render a single infinitemind.jp WF page and parse all questions."""
        page.goto(url, wait_until="networkidle", timeout=30_000)
        html = page.content()
        return self._parse_page(html)

    # ------------------------------------------------------------------
    # HTML parsing
    # ------------------------------------------------------------------

    def _parse_page(self, html: str) -> list[dict[str, Any]]:
        """Parse all questions from a rendered infinitemind.jp WF page.

        The page renders as a flat sequence of text lines:
          <N> / 8
          （　　　）の中に入れるのに最もよいものを...  ← instruction (skip)
          <question sentence>
          1. <answer1>
          2. <answer2>
          3. <answer3>
          4. <answer4>
          「<quoted_word>」は、... ← Japanese explanation
          "..." ← English explanation (skip)
        """
        soup = BeautifulSoup(html, "lxml")
        lines = [l.strip() for l in soup.get_text(separator="\n").split("\n") if l.strip()]

        records: list[dict[str, Any]] = []
        i = 0

        while i < len(lines):
            # Detect question header: "N / 8"
            if not re.match(r"^\d+\s*/\s*8$", lines[i]):
                i += 1
                continue

            # Skip the instruction line ("（　　　）の中に入れるのに...")
            i += 1
            if i < len(lines) and "最もよいもの" in lines[i]:
                i += 1

            # Question sentence
            if i >= len(lines):
                break
            question_raw = lines[i]
            i += 1

            # Collect 4 answer choices: lines matching "N. <text>"
            answers: list[str] = []
            while i < len(lines) and len(answers) < 4:
                m = re.match(r"^[1-4][.．]\s*(.+)$", lines[i])
                if m:
                    answers.append(m.group(1).strip())
                    i += 1
                else:
                    break

            if len(answers) != 4:
                continue

            # Japanese explanation line (starts with 「)
            explanation_ja = ""
            while i < len(lines):
                if lines[i].startswith("「"):
                    explanation_ja = lines[i]
                    i += 1
                    # Skip English explanation line (next non-empty)
                    if i < len(lines) and lines[i].startswith('"'):
                        i += 1
                    break
                # Stop if we hit the next question number
                if re.match(r"^\d+\s*/\s*8$", lines[i]):
                    break
                i += 1

            # Extract correct answer from explanation
            correct_idx = -1
            m_quoted = _RE_QUOTED.search(explanation_ja)
            if m_quoted and answers:
                correct_idx = _match_answer(m_quoted.group(1), answers)

            # Normalize question text
            question = normalize_blank_marker(clean_text(question_raw))
            if not question:
                continue

            # Filter: only keep questions the labeler recognizes as WF
            label = self._labeler.detect(answers, question)
            if not label:
                logger.debug("Skipping non-WF question: %s", question[:40])
                continue

            records.append({
                "question":      question,
                "answers":       answers,
                "correctAnswer": correct_idx,
                "label":         label,
            })

        return records
