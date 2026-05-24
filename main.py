"""
Entry point for the JLPT data collection pipeline.

Usage examples:
  # Scrape vocabulary list (stream 2)
  python main.py --stream 2 --level N5

  # Scrape grammar list (stream 3)
  python main.py --stream 3 --level N5

  # Scrape word-formation questions (stream 4, N2 only — nihonez.com)
  python main.py --stream 4 --level N2

  # Scrape additional WF practice questions (stream 6 — infinitemind.jp)
  python main.py --stream 6

  # Diagnostic: dump JPDrills DOM to data/debug/ for selector inspection (stream 7)
  python main.py --stream 7 --diagnostic

  # Scrape WF questions from JPDrills N2 vocabulary set (stream 7)
  python main.py --stream 7

  # Diagnostic: dump Migii API responses to data/debug/ (stream 8)
  python main.py --stream 8 --diagnostic

  # Scrape WF questions from Migii JLPT N2 vocabulary (stream 8)
  python main.py --stream 8

  # Scrape WF questions from biglobe nifongo/kentei (stream 9, static HTML)
  python main.py --stream 9

  # Scrape WF questions from JapaneseTest4You N2 vocabulary (stream 10)
  python main.py --stream 10

  # Run streams 2 & 3 for all levels
  python main.py --stream all --level N5
"""

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

from scrapers import VocabScraper, GrammarScraper, WordFormationScraper, InfinitemindScraper, JPDrillsScraper, MigiiScraper, BiglobeScraper, JTest4YouScraper

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

def setup_logging(log_dir: str = "logs") -> None:
    Path(log_dir).mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = Path(log_dir) / f"scraper_{timestamp}.log"
    # Use reconfigure if available (Python 3.7+) to force UTF-8 on Windows console
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    logging.info("Log file: %s", log_file)


# ---------------------------------------------------------------------------
# Stream runners
# ---------------------------------------------------------------------------

def run_stream2(urls: list[str], level: str = "") -> None:
    scraper = VocabScraper(level=level, output_dir="data/raw/vocab")
    filename = f"vocab_{level.lower() or 'all'}.json"

    if urls:
        scraper.run(urls, output_filename=filename)
    elif level:
        # Auto-paginate jlptsensei.com for the given level
        logging.info("Stream 2: auto-scraping jlptsensei.com for level %s", level)
        records = scraper.scrape_level(level)
        scraper.save_json(records, filename)
    else:
        logging.warning("Stream 2: provide --urls or --level to auto-scrape jlptsensei.com")


def run_stream3(urls: list[str], level: str = "", no_details: bool = False) -> None:
    scraper = GrammarScraper(
        level=level,
        scrape_details=not no_details,
        output_dir="data/raw/grammar",
    )
    filename = f"grammar_{level.lower() or 'all'}.json"

    if urls:
        scraper.run(urls, output_filename=filename)
    elif level:
        logging.info("Stream 3: auto-scraping jlptsensei.com for level %s", level)
        records = scraper.scrape_level(level)
        scraper.save_json(records, filename)
    else:
        logging.warning("Stream 3: provide --urls or --level to auto-scrape jlptsensei.com")


def run_stream10() -> None:
    """Stream 10: WF questions from JapaneseTest4You N2 vocabulary exercises."""
    scraper = JTest4YouScraper(output_dir="data/raw/word_formation_question")
    logging.info("Stream 10: scraping JapaneseTest4You N2 vocabulary exercises")
    records = scraper.scrape_all()
    scraper.save_json(records, "wordformation_jtest4you.json")


def run_stream9() -> None:
    """Stream 9: WF questions from nifongo/kentei (biglobe.ne.jp), static HTML."""
    scraper = BiglobeScraper(output_dir="data/raw/word_formation_question")
    logging.info("Stream 9: scraping biglobe nifongo/kentei 語形成 questions")
    records = scraper.scrape_all()
    scraper.save_json(records, "wordformation_biglobe.json")


def run_stream8(diagnostic: bool = False) -> None:
    """Stream 8: WF questions from Migii JLPT N2 vocabulary (Playwright + network interception).

    Run with diagnostic=True first to find the correct URL and inspect API response
    shapes. Check data/debug/migii_api_responses.json to update _Q_KEY/_ANS_KEY/_COR_KEY
    in scrapers/stream8_migii.py if no records are collected.
    """
    scraper = MigiiScraper(diagnostic=diagnostic, output_dir="data/raw/word_formation_question")
    logging.info("Stream 8: %s Migii JLPT N2 vocabulary",
                 "diagnosing" if diagnostic else "scraping")
    records = scraper.scrape_all()
    if not diagnostic:
        scraper.save_json(records, "wordformation_migii.json")


def run_stream7(diagnostic: bool = False) -> None:
    """Stream 7: WF questions from JPDrills N2 vocabulary set (Playwright).

    Run with diagnostic=True first to dump the rendered DOM and identify
    the correct CSS selectors in scrapers/stream7_jpdrills.py (_SEL dict).
    """
    scraper = JPDrillsScraper(diagnostic=diagnostic, output_dir="data/raw/word_formation_question")
    logging.info("Stream 7: %s JPDrills N2 vocabulary",
                 "diagnosing" if diagnostic else "scraping")
    records = scraper.scrape_all()
    if not diagnostic:
        scraper.save_json(records, "wordformation_jpdrills.json")


def run_stream6() -> None:
    """Stream 6: additional WF practice questions from infinitemind.jp."""
    scraper = InfinitemindScraper(output_dir="data/raw/word_formation_question")
    logging.info("Stream 6: scraping infinitemind.jp WF practice questions")
    records = scraper.scrape_all()
    scraper.save_json(records, "wordformation_infinitemind.json")


def run_stream4(urls: list[str], level: str = "") -> None:
    """Stream 4: JLPT word-formation questions from nihonez.com (Playwright).

    Scrapes real JLPT past exam papers and extracts 問題３ (語形成) questions.
    Each record includes a 'label' field: prefix / suffix / compound_verb.
    Requires: pip install playwright && playwright install chromium
    """
    lv = level.lower() if level else "n2"
    scraper = WordFormationScraper(level=lv, output_dir="data/raw/word_formation_question")
    filename = f"wordformation_{lv}.json"

    if urls:
        scraper.run(urls, output_filename=filename)
    elif level:
        logging.info("Stream 4: scraping nihonez.com for level %s", level)
        records = scraper.scrape_level(lv)
        scraper.save_json(records, filename)
    else:
        logging.warning("Stream 4: provide --urls or --level (n1/n2) for nihonez.com")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="JLPT data collection pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument(
        "--stream", choices=["2", "3", "4", "6", "7", "8", "9", "10", "all"], default="all",
        help="Which data stream to run (default: all)",
    )
    p.add_argument(
        "--urls", nargs="*", default=[],
        help="Target URLs (comma-separated or space-separated)",
    )
    p.add_argument(
        "--level", default="",
        help="JLPT level: N1/N2/N3/N4/N5",
    )
    p.add_argument(
        "--no-details", action="store_true",
        help="Stream 3: skip fetching grammar detail pages (faster, less data)",
    )
    p.add_argument(
        "--diagnostic", action="store_true",
        help="Stream 7: dump rendered DOM to data/debug/ for selector inspection",
    )
    return p


def main() -> None:
    setup_logging()
    args = build_parser().parse_args()

    stream     = args.stream
    urls       = args.urls or []
    level      = args.level.upper() if args.level else ""
    no_details = args.no_details
    diagnostic = args.diagnostic

    if stream in ("2", "all"):
        run_stream2(urls, level=level)

    if stream in ("3", "all"):
        run_stream3(urls, level=level, no_details=no_details)

    if stream in ("4",):
        run_stream4(urls, level=level)

    if stream in ("6",):
        run_stream6()

    if stream in ("7",):
        run_stream7(diagnostic=diagnostic)

    if stream in ("8",):
        run_stream8(diagnostic=diagnostic)

    if stream in ("9",):
        run_stream9()

    if stream in ("10",):
        run_stream10()

    logging.info("Pipeline finished.")


if __name__ == "__main__":
    main()
