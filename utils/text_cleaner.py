"""Text normalization utilities."""

import re


def clean_text(text: str) -> str:
    """Normalize whitespace: collapse spaces/tabs, strip edges, remove newlines.
    Use for question text, answer choices — anywhere newlines are not meaningful.
    """
    if not text:
        return ""
    text = text.strip()
    text = re.sub(r"[ \t　]+", " ", text)   # full-width space included
    text = re.sub(r"\n+", " ", text)
    return text.strip()


def clean_grammar_text(text: str) -> str:
    """Normalize whitespace but PRESERVE \\n for grammar dialogue examples.

    - Strips leading/trailing whitespace per line
    - Collapses runs of spaces/tabs within a line
    - Keeps single newlines; collapses 3+ consecutive newlines to 2
    """
    if not text:
        return ""
    lines = [re.sub(r"[ \t　]+", " ", line).strip() for line in text.split("\n")]
    result = "\n".join(lines)
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result.strip()


def normalize_blank_marker(text: str) -> str:
    """Normalize various blank representations to a uniform （　）.

    Sites use: _____, （　　）, (  ), ＿＿＿, 〔　〕, etc.
    """
    # Full-width underscore sequences
    text = re.sub(r"[＿_]{2,}", "（　）", text)
    # Square-bracket blanks: 〔 &nbsp; 〕 / 〔　〕 / 〔〕
    text = re.sub(r"〔[^〕]*〕", "（　）", text)
    # Empty parentheses variants
    text = re.sub(r"[（(]\s*[）)]", "（　）", text)
    return text
