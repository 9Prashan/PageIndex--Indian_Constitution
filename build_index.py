"""
build_index.py  —  PageIndex builder for the Indian Constitution RAG pipeline.

Run this ONCE after cloning the repo to generate the index files.
Re-run if you update the PDF to a newer edition.

Usage:
    python build_index.py
    python build_index.py --pdf path/to/other.pdf --out ./data
"""

import argparse
import json
import logging
import re
import sys
from pathlib import Path

import pdfplumber

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

PARTS: dict[str, str] = {
    "PART I":    "The Union and its Territory",
    "PART II":   "Citizenship",
    "PART III":  "Fundamental Rights",
    "PART IV":   "Directive Principles of State Policy",
    "PART IVA":  "Fundamental Duties",
    "PART V":    "The Union",
    "PART VI":   "The States",
    "PART VIII": "The Union Territories",
    "PART IX":   "The Panchayats",
    "PART IXA":  "The Municipalities",
    "PART X":    "The Scheduled and Tribal Areas",
    "PART XI":   "Relations between the Union and the States",
    "PART XII":  "Finance, Property, Contracts and Suits",
    "PART XIII": "Trade, Commerce and Intercourse",
    "PART XIV":  "Services under the Union and the States",
    "PART XV":   "Elections",
    "PART XVI":  "Special Provisions — Certain Classes",
    "PART XVII": "Official Language",
    "PART XVIII":"Emergency Provisions",
    "PART XIX":  "Miscellaneous",
    "PART XX":   "Amendment of the Constitution",
    "PART XXI":  "Temporary Provisions",
    "PART XXII": "Short Title, Commencement",
}
# Sort longest first so "PART IVA" matches before "PART IV"
_PARTS_SORTED = sorted(PARTS.keys(), key=len, reverse=True)


def _extract_english(raw: str) -> str:
    """Keep only lines that are predominantly ASCII (English)."""
    lines = raw.split("\n")
    return "\n".join(
        l for l in lines
        if l.strip()
        and sum(1 for c in l if ord(c) < 128) / max(len(l), 1) > 0.6
    ).strip()


def _detect_part(text: str, current: str) -> str:
    for key in _PARTS_SORTED:
        if key in text:
            return f"{key} — {PARTS[key]}"
    return current


def _detect_articles(text: str) -> list[str]:
    matches = re.findall(
        r'\b(\d{1,3}[A-Z]?)\.\s+([A-Z][A-Za-z ,\-]{5,60}?)[\.\—]', text
    )
    return [f"Article {a[0]}: {a[1].strip()}" for a in matches[:4]]


def _make_summary(text: str) -> str:
    s = re.sub(r'^\d+\s+THE CONSTITUTION OF INDIA\s*', '', text)
    s = re.sub(r'\([ivx]+\)\s*Contents', '', s)
    return s[:400].replace("\n", " ").strip()


def build_index(pdf_path: str, out_dir: str = ".") -> list[dict]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    page_index: list[dict] = []
    current_part = "Preamble / Preliminary"

    logger.info("Opening %s …", pdf_path)
    with pdfplumber.open(pdf_path) as pdf:
        total = len(pdf.pages)
        logger.info("Total pages: %d", total)

        for i, page in enumerate(pdf.pages):
            raw = page.extract_text() or ""
            text = _extract_english(raw)
            current_part = _detect_part(text, current_part)

            entry = {
                "page":           i + 1,
                "part":           current_part,
                "article_titles": _detect_articles(text),
                "summary":        _make_summary(text),
                "char_count":     len(text),
                "text":           text,
            }
            page_index.append(entry)

            if (i + 1) % 100 == 0:
                logger.info("  Processed %d/%d pages …", i + 1, total)

    # Write full index (with text)
    idx_path = out / "page_index.json"
    with open(idx_path, "w", encoding="utf-8") as f:
        json.dump(page_index, f, ensure_ascii=False, indent=2)
    logger.info("Saved full index → %s  (%.1f KB)", idx_path, idx_path.stat().st_size / 1024)

    # Write compact manifest (without text — for selector LLM)
    manifest = [{k: v for k, v in p.items() if k != "text"} for p in page_index]
    man_path = out / "page_manifest.json"
    with open(man_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    logger.info("Saved manifest    → %s  (%.1f KB)", man_path, man_path.stat().st_size / 1024)

    logger.info("Done. PageIndex built for %d pages.", len(page_index))
    return page_index


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build PageIndex from Constitution PDF")
    parser.add_argument("--pdf", default="Consttution_of_india.pdf", help="Path to PDF")
    parser.add_argument("--out", default=".", help="Output directory for JSON files")
    args = parser.parse_args()

    if not Path(args.pdf).exists():
        logger.error("PDF not found: %s", args.pdf)
        sys.exit(1)

    build_index(args.pdf, args.out)
