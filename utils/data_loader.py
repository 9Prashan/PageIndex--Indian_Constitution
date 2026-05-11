"""
utils/data_loader.py
Loads page_index.json and page_manifest.json from disk.
Uses functools.lru_cache so files are read only once per process.
"""

import json
import logging
from functools import lru_cache

from utils.config import PAGE_INDEX_PATH, MANIFEST_PATH

logger = logging.getLogger(__name__)


class IndexNotFoundError(FileNotFoundError):
    """Raised when the PageIndex files are missing."""


@lru_cache(maxsize=1)
def load_page_index() -> list[dict]:
    """
    Load the full page index (includes raw page text).

    Returns
    -------
    list[dict]
        Each dict: {page, part, article_titles, summary, char_count, text}

    Raises
    ------
    IndexNotFoundError
    """
    if not PAGE_INDEX_PATH.exists():
        raise IndexNotFoundError(
            f"page_index.json not found at {PAGE_INDEX_PATH}.\n"
            "Run:  python build_index.py"
        )
    logger.info("Loading page index from %s", PAGE_INDEX_PATH)
    with open(PAGE_INDEX_PATH, encoding="utf-8") as f:
        data = json.load(f)
    logger.info("Loaded %d pages into index", len(data))
    return data


@lru_cache(maxsize=1)
def load_manifest() -> list[dict]:
    """
    Load the compact manifest (no raw text — used by the page selector LLM).

    Returns
    -------
    list[dict]
        Each dict: {page, part, article_titles, summary}

    Raises
    ------
    IndexNotFoundError
    """
    if not MANIFEST_PATH.exists():
        raise IndexNotFoundError(
            f"page_manifest.json not found at {MANIFEST_PATH}.\n"
            "Run:  python build_index.py"
        )
    logger.info("Loading manifest from %s", MANIFEST_PATH)
    with open(MANIFEST_PATH, encoding="utf-8") as f:
        data = json.load(f)
    logger.info("Loaded %d page summaries into manifest", len(data))
    return data


def get_page_map() -> dict[int, dict]:
    """Return page_index keyed by page number for O(1) lookup."""
    return {p["page"]: p for p in load_page_index()}


def get_parts() -> list[str]:
    """Return sorted list of unique Part names from the manifest."""
    return sorted({p["part"] for p in load_manifest() if "PART" in p["part"]})
