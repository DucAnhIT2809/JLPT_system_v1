"""
Stream 4 — JLPT 語形成 (Word-Formation) Question Scraper.

Primary source: nihonez.com
  Real JLPT past exam papers (N1/N2) rendered via JavaScript.
  The vocabulary section contains 問題３ (Word Formation) with 5 questions
  per exam — answers are morphemes: prefixes, suffixes, or compound-verb
  auxiliary elements.

Because nihonez.com renders questions via JavaScript and determines correct
answers server-side, this scraper uses Playwright (headless Chromium) to:
  1. Load the test page (?start=test&mode=real)
  2. Submit blank answers via the WordPress AJAX endpoint (submit_jlpt_test)
     to receive the correct_answer for every question
  3. Filter the response to word-formation questions only
  4. Parse question text + answer choices from the rendered DOM

Required JSON output:
{
  "question":      "<str>  — sentence with （　） blank",
  "answers":       ["<str>", "<str>", "<str>", "<str>"],
  "correctAnswer": <int 0-3>,
  "label":         "<prefix|suffix|compound_verb|word_formation>"
}

Playwright must be installed:
  pip install playwright
  playwright install chromium

Usage:
  scraper = WordFormationScraper(output_dir="data/raw")
  records = scraper.scrape_level("N2")
"""

import logging
from typing import Any
from urllib.parse import urljoin, urlparse, parse_qs, urlencode, urlunparse

from bs4 import BeautifulSoup

from .base_scraper import BaseScraper
from utils.text_cleaner import clean_text, normalize_blank_marker
from utils.html_parser import ruby_to_kanji_only, normalize_ruby_html
from utils.word_formation_labeler import WordFormationLabeler

logger = logging.getLogger(__name__)

_EXAM_INDEX: dict[str, str] = {
    "n2": "https://nihonez.com/jlpt-n2-test/",
}


def _build_test_url(exam_url: str) -> str:
    """Append ?start=test&mode=real to an exam URL."""
    parsed = urlparse(exam_url)
    params = parse_qs(parsed.query)
    params["start"] = ["test"]
    params["mode"] = ["real"]
    new_query = urlencode(params, doseq=True)
    return urlunparse(parsed._replace(query=new_query))


class WordFormationScraper(BaseScraper):
    """Playwright-based scraper for JLPT word-formation questions.

    Targets nihonez.com JLPT past exam papers and extracts only the
    問題３ (Word Formation) questions from the vocabulary section.

    Requires: playwright (pip install playwright && playwright install chromium)
    """

    stream_name = "stream4"

    def __init__(self, level: str = "n2", **kwargs) -> None:
        super().__init__(**kwargs)
        self.level = level.lower()
        self._labeler = WordFormationLabeler()

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def scrape(self, urls: list[str]) -> list[dict[str, Any]]:
        """Scrape word-formation questions from supplied exam page URLs."""
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            logger.error(
                "playwright not installed. Run: pip install playwright && "
                "playwright install chromium"
            )
            return []

        all_records: list[dict[str, Any]] = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page()
            for url in urls:
                try:
                    records = self._scrape_exam_page(page, url)
                    all_records.extend(records)
                    logger.info("  %s -> %d record(s)", url, len(records))
                except Exception as exc:
                    logger.error("Failed: %s — %s", url, exc)
                self.polite_sleep()
            browser.close()
        return all_records

    def scrape_level(self, level: str, max_exams: int = 20) -> list[dict[str, Any]]:
        """Discover and scrape all available past exams for a JLPT level."""
        lv = level.lower()
        index_url = _EXAM_INDEX.get(lv)
        if not index_url:
            logger.error("Unsupported level: %s. Choose n1 or n2.", level)
            return []

        exam_urls = self._discover_exam_urls(index_url, max_exams)
        logger.info("Discovered %d exam URL(s) for %s", len(exam_urls), lv.upper())
        return self.scrape(exam_urls)

    # ------------------------------------------------------------------
    # Discovery: find exam page links from the index page
    # ------------------------------------------------------------------

    def _discover_exam_urls(self, index_url: str, max_exams: int) -> list[str]:
        """Fetch the static exam index page and extract past-exam URLs."""
        try:
            resp = self.fetch(index_url, encoding="utf-8")
        except Exception as exc:
            logger.error("Cannot fetch exam index %s: %s", index_url, exc)
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        seen: set[str] = set()
        urls: list[str] = []
        for a in soup.select("a[href*='past-test']"):
            href = a.get("href", "")
            if href.startswith("/"):
                href = "https://nihonez.com" + href
            if href and href not in seen:
                seen.add(href)
                urls.append(href)
            if len(urls) >= max_exams:
                break
        return urls

    # ------------------------------------------------------------------
    # Per-exam scraping (Playwright required)
    # ------------------------------------------------------------------

    def _scrape_exam_page(self, page: Any, exam_url: str) -> list[dict[str, Any]]:
        """Navigate to an exam in real-test mode, submit blank answers to get
        correct answers via AJAX, then parse word-formation questions."""
        test_url = _build_test_url(exam_url)
        logger.debug("Loading: %s", test_url)
        page.goto(test_url, wait_until="networkidle", timeout=30_000)

        # Get correct answers for ALL questions via WordPress AJAX
        ajax_response = page.evaluate("""async () => {
            const formData = new FormData();
            formData.append('action', 'submit_jlpt_test');
            formData.append('security', jlptTestData.nonce);
            formData.append('test_id', document.getElementById('test_id').value);
            formData.append('answers', JSON.stringify({}));
            formData.append(
                'test_slug_in_question_post_type',
                testData.test_slug_in_question_post_type
            );
            formData.append('mode', 'real');
            formData.append('time_spent', '0');

            const response = await fetch(jlptTestData.ajaxurl, {
                method: 'POST',
                body: formData,
                credentials: 'same-origin'
            });
            return await response.json();
        }""")

        if not ajax_response.get("success"):
            logger.warning("AJAX submission failed for %s", exam_url)
            return []

        q_results: dict[str, dict] = ajax_response["data"]["question_results"]

        # Filter to word-formation questions only
        wf_ids = [
            qid for qid, data in q_results.items()
            if data.get("question_type_slug") == "word-formation"
        ]

        if not wf_ids:
            logger.debug("No word-formation questions found in %s", exam_url)
            return []

        # Extract HTML for each WF question container
        containers_html: list[dict] = page.evaluate("""(ids) => {
            return ids.map(qid => {
                const el = document.getElementById('question-' + qid);
                return {id: qid, html: el ? el.outerHTML : null};
            });
        }""", wf_ids)

        records: list[dict[str, Any]] = []
        for item in containers_html:
            qid = item["id"]
            html = item.get("html")
            if not html:
                logger.warning("No HTML for question %s", qid)
                continue

            correct_answer_1indexed = int(q_results[qid]["correct_answer"])
            correct_idx = correct_answer_1indexed - 1  # convert to 0-indexed

            record = self._parse_question_container(html, correct_idx)
            if record:
                records.append(record)

        return records

    # ------------------------------------------------------------------
    # HTML parsing
    # ------------------------------------------------------------------

    def _parse_question_container(
        self, container_html: str, correct_idx: int
    ) -> dict[str, Any] | None:
        """Parse a single div.question-container into a record dict."""
        soup = BeautifulSoup(container_html, "lxml")

        # Question text
        q_elem = soup.select_one("div.question-content")
        if not q_elem:
            return None
        raw_q = str(q_elem)
        question = normalize_ruby_html(raw_q)
        question = normalize_blank_marker(clean_text(question))
        if not question:
            return None

        # Answer choices (ordered: 1-4)
        choice_spans = soup.select("label.answer-choice span.choice-text-furigana")
        answers: list[str] = []
        for span in choice_spans:
            span_html = str(span)
            # Strip ruby readings (keep only the base kanji/kana)
            answer_text = ruby_to_kanji_only(span_html).strip()
            answer_text = clean_text(answer_text)
            if answer_text:
                answers.append(answer_text)

        if len(answers) != 4:
            logger.debug(
                "Expected 4 answers, got %d (question: %s…)",
                len(answers), question[:30]
            )
            return None

        label = self._labeler.detect(answers, question) or "word_formation"

        return {
            "question":      question,
            "answers":       answers,
            "correctAnswer": correct_idx,
            "label":         label,
        }
