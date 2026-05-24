"""HTML parsing utilities for JLPT scrapers.

Ruby handling rules (CRITICAL for NLP):
  - question_html  → raw HTML with <ruby>/<rt> preserved (for front-end display)
  - question_text  → kanji-only plain text, <rt> (furigana) stripped (for ML pipeline)

Example:
  input:  <ruby>西<rt>にし</rt></ruby><ruby>村<rt>むら</rt></ruby>
  text:   西村          ← keep kanji base, drop reading
  html:   <ruby>西<rt>にし</rt></ruby><ruby>村<rt>むら</rt></ruby>
"""

import re
from bs4 import BeautifulSoup, Tag


# ---------------------------------------------------------------------------
# Ruby helpers
# ---------------------------------------------------------------------------

def ruby_to_kanji_only(html_fragment: str) -> str:
    """Strip <rt>/<rp> from ruby tags, keeping only the kanji base text.

    <ruby>西<rt>にし</rt></ruby>  →  西
    Works on any HTML string; non-ruby content is untouched.
    """
    soup = BeautifulSoup(html_fragment, "lxml")
    for rt in soup.find_all(["rt", "rp"]):
        rt.decompose()
    for ruby in soup.find_all("ruby"):
        ruby.unwrap()
    return soup.get_text()


def normalize_ruby_html(html_fragment: str) -> str:
    """Return a clean HTML string with only <ruby>/<rt> tags preserved;
    all other tags (span, div, etc.) are unwrapped (their text kept).
    """
    soup = BeautifulSoup(html_fragment, "lxml")
    allowed = {"ruby", "rt", "rp"}
    for tag in soup.find_all(True):
        if tag.name not in allowed:
            tag.unwrap()
    body = soup.find("body")
    if body is None:
        return str(soup)
    raw = "".join(str(c) for c in body.children)
    # collapse excess whitespace while preserving content
    return re.sub(r"\s{2,}", " ", raw).strip()


def strip_all_html(html_fragment: str) -> str:
    """Remove ALL HTML tags and return plain text."""
    return BeautifulSoup(html_fragment, "lxml").get_text()


# ---------------------------------------------------------------------------
# Block-level → newline conversion (for grammar meaning fields)
# ---------------------------------------------------------------------------

def tag_to_text_preserving_newlines(tag: Tag) -> str:
    """Convert a BeautifulSoup Tag to text, inserting \\n at <br> and block
    boundaries so that dialogue examples (A: ...\\nB: ...) are preserved.
    """
    for br in tag.find_all("br"):
        br.replace_with("\n")
    for block in tag.find_all(["p", "div", "li"]):
        block.insert_before("\n")
    return tag.get_text()
