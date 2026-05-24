"""
Stream 2 — JLPT Vocabulary scraper.

Primary source: https://jlptsensei.com/jlpt-n{level}-vocabulary-list/
  - Paginated list pages: /jlpt-n4-vocabulary-list/  →  /jlpt-n4-vocabulary-list/page/2/ …
  - Each <tr> row in the vocab table contains: word, reading, meaning

Required JSON output:
{
  "id":      <int>,
  "word":    "<str>",      -- kanji / kana form
  "reading": "<str>",      -- hiragana reading ("" when word is already kana)
  "meaning": "<str>",      -- Vietnamese/English meaning
  "level":   "<N1|N2|N3|N4|N5>"
}

HTML structure confirmed for jlptsensei.com:
  <table id="jl-grammar-table" …>
    <tbody>
      <tr class="jl-row-…">
        <td class="jl-col-number">1</td>
        <td class="jl-col-kanji"><a>…word…</a></td>
        <td class="jl-col-furigana">…reading…</td>
        <td class="jl-col-romaji">…romaji…</td>
        <td class="jl-col-meaning">…meaning…</td>
      </tr>
    </tbody>
  </table>
"""

import logging
from typing import Any

from bs4 import BeautifulSoup

from .base_scraper import BaseScraper
from utils.text_cleaner import clean_text
from utils.html_parser import strip_all_html

logger = logging.getLogger(__name__)

# jlptsensei.com list URL template
_LIST_URL = "https://jlptsensei.com/jlpt-{level_lower}-vocabulary-list/"


class VocabScraper(BaseScraper):
    """Scraper for JLPT vocabulary lists.

    Default source: jlptsensei.com  (English meanings)
    Override _parse_row() to adapt to a different source with Vietnamese content.
    """

    stream_name = "stream2"

    def __init__(self, level: str = "", **kwargs) -> None:
        super().__init__(**kwargs)
        self.level = level.upper()  # "N4", "N3", …
        self._id_counter = 1

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def scrape(self, urls: list[str]) -> list[dict[str, Any]]:
        all_records: list[dict[str, Any]] = []
        for url in urls:
            try:
                resp = self.fetch(url, encoding="utf-8")
                records = self._parse_page(resp.text, url)
                all_records.extend(records)
                logger.info("  %s -> %d vocab item(s)", url, len(records))
            except Exception as exc:
                logger.error("Failed to scrape %s: %s", url, exc)
            self.polite_sleep()
        return all_records

    # ------------------------------------------------------------------
    # Convenience: scrape all pages for a given level automatically
    # ------------------------------------------------------------------

    def scrape_level(self, level: str, max_pages: int = 30) -> list[dict[str, Any]]:
        """Scrape all paginated vocabulary pages for a given JLPT level.

        Usage:
            scraper = VocabScraper(output_dir="data/raw")
            records = scraper.scrape_level("N4")
        """
        lv = level.lower()
        base = _LIST_URL.format(level_lower=lv)
        urls = [base] + [f"{base}page/{i}/" for i in range(2, max_pages + 1)]

        all_records: list[dict[str, Any]] = []
        for url in urls:
            try:
                resp = self.fetch(url, encoding="utf-8")
            except Exception as exc:
                logger.info("Stopping pagination at %s: %s", url, exc)
                break

            records = self._parse_page(resp.text, url)
            if not records:
                break  # no more pages
            all_records.extend(records)
            logger.info("  %s -> %d item(s)  (total so far: %d)", url, len(records), len(all_records))
            self.polite_sleep()

        return all_records

    # ------------------------------------------------------------------
    # Page parser — jlptsensei.com table structure
    # ------------------------------------------------------------------

    def _parse_page(self, html: str, source_url: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "lxml")
        records: list[dict[str, Any]] = []

        # jlptsensei.com uses a <table> with id "jl-grammar-table" (shared with grammar)
        table = (
            soup.select_one("table#jl-grammar-table")
            or soup.select_one("table.jl-table-3")
            or soup.select_one("table")
        )
        if table is None:
            logger.warning("No vocab table found: %s", source_url)
            return []

        level = self.level or _infer_level(source_url)

        for tr in table.select("tr.jl-row, tbody tr"):
            try:
                record = self._parse_row(tr, level)
                if record:
                    records.append(record)
            except Exception as exc:
                logger.debug("Skipping row: %s", exc)

        return records

    def _parse_row(self, tr: Any, level: str) -> dict[str, Any] | None:
        """Parse one <tr> row from jlptsensei.com vocabulary table.

        Confirmed column classes (jlptsensei.com):
          jl-td-num    → row number  (ignored)
          jl-td-v      → word (kanji/kana)
          jl-td-vr     → romaji + furigana:  "abiru<p>あびる</p>"
                         → we extract ONLY the <p> child (hiragana)
          jl-td-v-type → part of speech  (ignored)
          jl-td-vm     → meaning
        """
        word_td    = tr.select_one("td.jl-td-v")
        reading_td = tr.select_one("td.jl-td-vr")
        meaning_td = tr.select_one("td.jl-td-vm")

        if word_td is None or meaning_td is None:
            return None

        word    = clean_text(strip_all_html(str(word_td)))
        meaning = clean_text(strip_all_html(str(meaning_td)))

        if not word:
            return None

        # Extract only the hiragana reading from the <p> inside jl-td-vr
        # Structure: <td class="jl-td-vr">romaji<p class="mb-0 mt-2">ひらがな</p></td>
        reading = ""
        if reading_td:
            hiragana_p = reading_td.select_one("p")
            if hiragana_p:
                reading = clean_text(hiragana_p.get_text())
            # If no <p>, the word is already kana — reading stays empty

        # Skip if word is identical to reading (pure kana word)
        if word == reading:
            reading = ""

        return {
            "id":      self._next_id(),
            "word":    word,
            "reading": reading,
            "meaning": meaning,
            "level":   level,
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _next_id(self) -> int:
        val = self._id_counter
        self._id_counter += 1
        return val


def _infer_level(url: str) -> str:
    for lv in ("n1", "n2", "n3", "n4", "n5"):
        if lv in url.lower():
            return lv.upper()
    return ""
