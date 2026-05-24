"""
Stream 3 — JLPT Grammar scraper.

Primary source: https://jlptsensei.com/jlpt-n{level}-grammar-list/
  - List page contains grammar patterns with links to detail pages.
  - Detail page (e.g. /learn-japanese-grammar/ながら-nagara-meaning/) contains:
      * grammar pattern
      * formation / structure rule
      * meaning explanation + example sentences

Required JSON output:
{
  "id":        <int>,
  "grammar":   "<str>",   -- e.g. "～ながら"
  "level":     "<n1|n2|n3|n4|n5>",
  "meaning":   "<str>",   -- full explanation; \\n preserved for dialogue examples
  "structure": "<str>"    -- conjugation / formation rule
}

IMPORTANT: The `meaning` field MUST preserve \\n characters so that
dialogue examples (A: ...\\nB: ...) are readable and usable in training data.
The `clean_grammar_text()` utility handles this correctly.
"""

import logging
from typing import Any

from bs4 import BeautifulSoup, Tag

from .base_scraper import BaseScraper
from utils.text_cleaner import clean_text, clean_grammar_text
from utils.html_parser import strip_all_html, tag_to_text_preserving_newlines

logger = logging.getLogger(__name__)

# jlptsensei.com URL templates
_LIST_URL   = "https://jlptsensei.com/jlpt-{lv}-grammar-list/"
_LIST_PAGE  = "https://jlptsensei.com/jlpt-{lv}-grammar-list/page/{page}/"


class GrammarScraper(BaseScraper):
    """Scraper for JLPT grammar pattern lists.

    Default source: jlptsensei.com
    Two-step process:
      1. Scrape list page to get (grammar_pattern, detail_url) pairs.
      2. For each detail URL, scrape meaning + structure.

    Override _parse_list_page() and _parse_detail_page() to adapt
    to a different source (e.g. a Vietnamese JLPT site).
    """

    stream_name = "stream3"

    def __init__(self, level: str = "", scrape_details: bool = True, **kwargs) -> None:
        super().__init__(**kwargs)
        self.level = level.lower()    # "n4", "n3", …
        self.scrape_details = scrape_details  # False = list-only (fast, less data)
        self._id_counter = 1

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def scrape(self, urls: list[str]) -> list[dict[str, Any]]:
        """Scrape grammar list pages supplied as URLs."""
        all_records: list[dict[str, Any]] = []
        for url in urls:
            try:
                resp = self.fetch(url, encoding="utf-8")
                records = self._parse_list_page(resp.text, url)
                all_records.extend(records)
                logger.info("  %s -> %d grammar item(s)", url, len(records))
            except Exception as exc:
                logger.error("Failed to scrape %s: %s", url, exc)
            self.polite_sleep()
        return all_records

    def scrape_level(self, level: str, max_pages: int = 10) -> list[dict[str, Any]]:
        """Scrape all paginated grammar pages for a given JLPT level.

        Usage:
            scraper = GrammarScraper(output_dir="data/raw")
            records = scraper.scrape_level("N4")
        """
        lv = level.lower()
        urls = [_LIST_URL.format(lv=lv)]
        urls += [_LIST_PAGE.format(lv=lv, page=i) for i in range(2, max_pages + 1)]

        all_records: list[dict[str, Any]] = []
        for url in urls:
            try:
                resp = self.fetch(url, encoding="utf-8")
            except Exception as exc:
                logger.info("Stopping pagination at %s: %s", url, exc)
                break
            records = self._parse_list_page(resp.text, url)
            if not records:
                break
            all_records.extend(records)
            logger.info("  %s -> %d item(s) (total: %d)", url, len(records), len(all_records))
            self.polite_sleep()

        return all_records

    # ------------------------------------------------------------------
    # Step 1: Parse grammar list page
    # ------------------------------------------------------------------

    def _parse_list_page(self, html: str, source_url: str) -> list[dict[str, Any]]:
        """Parse the grammar list page; optionally follow detail links."""
        soup = BeautifulSoup(html, "lxml")

        # jlptsensei.com grammar list uses the same table structure as vocab
        table = (
            soup.select_one("table#jl-grammar-table")
            or soup.select_one("table.jl-table-3")
            or soup.select_one("table")
        )
        if table is None:
            logger.warning("No grammar table found: %s", source_url)
            return []

        level = self.level or _infer_level(source_url)
        records: list[dict[str, Any]] = []

        for tr in table.select("tr.jl-row, tbody tr"):
            try:
                record = self._parse_list_row(tr, level)
                if record is None:
                    continue

                if self.scrape_details and record.get("_detail_url"):
                    self._enrich_from_detail(record)
                    record.pop("_detail_url", None)
                    self.polite_sleep()
                else:
                    record.pop("_detail_url", None)

                records.append(record)
            except Exception as exc:
                logger.debug("Skipping grammar row: %s", exc)

        return records

    def _parse_list_row(self, tr: Any, level: str) -> dict[str, Any] | None:
        """Parse one <tr> from jlptsensei.com grammar list.

        Confirmed column classes (jlptsensei.com):
          jl-td-num  → row number  (ignored)
          jl-td-gr   → romaji form + <a> link to detail page (link extracted here)
          jl-td-gj   → Japanese grammar pattern  ← used as `grammar` field
          jl-td-gm   → short English meaning
        """
        romaji_td  = tr.select_one("td.jl-td-gr")
        grammar_td = tr.select_one("td.jl-td-gj")
        meaning_td = tr.select_one("td.jl-td-gm")

        if grammar_td is None:
            return None

        grammar = clean_text(strip_all_html(str(grammar_td)))
        if not grammar:
            return None

        # Detail page link lives in the romaji cell
        detail_url = ""
        link = (romaji_td or grammar_td).select_one("a[href]")
        if link:
            href = link["href"]
            if href.startswith("/"):
                href = "https://jlptsensei.com" + href
            detail_url = href

        meaning = clean_text(strip_all_html(str(meaning_td))) if meaning_td else ""

        return {
            "id":          self._next_id(),
            "grammar":     grammar,
            "level":       level,
            "meaning":     meaning,
            "structure":   "",
            "_detail_url": detail_url,
        }

    # ------------------------------------------------------------------
    # Step 2: Enrich from detail page
    # ------------------------------------------------------------------

    def _enrich_from_detail(self, record: dict[str, Any]) -> None:
        """Fetch the grammar detail page and fill in meaning + structure."""
        url = record.get("_detail_url", "")
        if not url:
            return
        try:
            resp = self.fetch(url, encoding="utf-8")
            detail = self._parse_detail_page(resp.text)
            if detail.get("meaning"):
                record["meaning"] = detail["meaning"]
            if detail.get("structure"):
                record["structure"] = detail["structure"]
        except Exception as exc:
            logger.warning("Could not enrich from detail %s: %s", url, exc)

    def _parse_detail_page(self, html: str) -> dict[str, str]:
        """Extract meaning and structure from a jlptsensei.com grammar detail page.

        Confirmed HTML structure (jlptsensei.com):
          <div id="meaning">
            <p class="eng-definition">while; during; as; simultaneously</p>
          </div>
          <div id="usage">
            <table class="table usage">...</table>   ← formation rules
          </div>
          <div id="examples">                        ← example sentences
            ...
          </div>
        """
        soup = BeautifulSoup(html, "lxml")
        result: dict[str, str] = {"meaning": "", "structure": ""}

        # --- Short meaning (top of page) ---
        eng_def = soup.select_one("p.eng-definition")
        short_meaning = clean_text(eng_def.get_text()) if eng_def else ""

        # --- Structure / formation (usage table) ---
        usage_div = soup.select_one("div#usage")
        if usage_div:
            usage_table = usage_div.select_one("table.usage, table")
            if usage_table:
                # Each row: e.g. "Verb ます | stem | ながら"
                rows = []
                for tr in usage_table.find_all("tr"):
                    row_text = "  ".join(
                        clean_text(td.get_text()) for td in tr.find_all(["td", "th"])
                        if clean_text(td.get_text())
                    )
                    if row_text:
                        rows.append(row_text)
                result["structure"] = "\n".join(rows)

        # --- Example sentences (preserve \n for dialogue-like examples) ---
        examples_div = soup.select_one("div#examples, section#examples")
        examples_text = ""
        if examples_div:
            examples_text = clean_grammar_text(
                tag_to_text_preserving_newlines(examples_div)
            )
            # Strip leading boilerplate ("Each example sentence includes...")
            lines = examples_text.split("\n")
            clean_lines = [
                l for l in lines
                if not any(noise in l for noise in [
                    "Each example sentence includes",
                    "Click the below red button",
                    "Toggle all hints",
                    "hint romaji English",
                ])
            ]
            examples_text = "\n".join(clean_lines).strip()

        # Combine: short meaning + examples
        parts = [p for p in [short_meaning, examples_text] if p]
        result["meaning"] = "\n".join(parts)
        return result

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
            return lv
    return ""
