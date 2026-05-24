import json
import logging
import time
import random
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
}


class BaseScraper(ABC):
    """Abstract base class for all data scrapers."""

    stream_name: str = "base"

    def __init__(
        self,
        output_dir: str | Path = "data/raw",
        delay_range: tuple[float, float] = (1.0, 3.0),
    ) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.delay_range = delay_range
        self.session = requests.Session()
        self.session.headers.update(HEADERS)

    # ------------------------------------------------------------------
    # HTTP helpers
    # ------------------------------------------------------------------

    @retry(
        retry=retry_if_exception_type((requests.ConnectionError, requests.Timeout)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=2, max=10),
        reraise=True,
    )
    def fetch(self, url: str, encoding: str | None = None, **kwargs) -> requests.Response:
        """GET a URL with automatic retry on network errors."""
        logger.debug("GET %s", url)
        resp = self.session.get(url, timeout=15, **kwargs)
        resp.raise_for_status()
        if encoding:
            resp.encoding = encoding
        return resp

    def polite_sleep(self) -> None:
        """Sleep a random interval to be polite to the server."""
        delay = random.uniform(*self.delay_range)
        logger.debug("Sleeping %.2fs", delay)
        time.sleep(delay)

    # ------------------------------------------------------------------
    # IO helpers
    # ------------------------------------------------------------------

    def save_json(self, data: list[dict[str, Any]], filename: str) -> Path:
        path = self.output_dir / filename
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info("Saved %d records -> %s", len(data), path)
        return path

    # ------------------------------------------------------------------
    # Abstract interface
    # ------------------------------------------------------------------

    @abstractmethod
    def scrape(self, urls: list[str]) -> list[dict[str, Any]]:
        """Scrape all target URLs and return a list of records."""
        ...

    def run(self, urls: list[str], output_filename: str = "output.json") -> Path:
        logger.info("[%s] Starting scrape of %d URL(s)", self.stream_name, len(urls))
        records = self.scrape(urls)
        return self.save_json(records, output_filename)
