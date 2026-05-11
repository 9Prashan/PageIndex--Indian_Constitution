"""
tests/test_build_index.py
Tests for the PDF ingestion and PageIndex builder.
"""

import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from build_index import _extract_english, _detect_part, _detect_articles, _make_summary


def test_extract_english_removes_hindi():
    raw = "PART III\nमूल अधिकार\nFundamental Rights\n12. Definition"
    result = _extract_english(raw)
    assert "PART III" in result
    assert "Fundamental Rights" in result
    assert "मूल अधिकार" not in result


def test_extract_english_keeps_ascii_lines():
    raw = "Article 21. Protection of life and personal liberty."
    result = _extract_english(raw)
    assert "Article 21" in result


def test_detect_part_identifies_part_three():
    text = "PART III FUNDAMENTAL RIGHTS General"
    current = "Preamble / Preliminary"
    result = _detect_part(text, current)
    assert "PART III" in result
    assert "Fundamental Rights" in result


def test_detect_part_returns_current_if_no_match():
    text = "No part information here."
    current = "PART III — Fundamental Rights"
    result = _detect_part(text, current)
    assert result == current


def test_detect_part_handles_part_iva_before_part_iv():
    """PART IVA must match before PART IV (longer key wins)."""
    text = "PART IVA FUNDAMENTAL DUTIES"
    result = _detect_part(text, "")
    assert "IVA" in result


def test_detect_articles_finds_articles():
    text = "21. Protection of life and personal liberty.\n22. Protection against arrest."
    result = _detect_articles(text)
    assert any("21" in a for a in result)


def test_detect_articles_returns_max_four():
    text = (
        "12. Definition.\n13. Laws inconsistent.\n14. Equality.\n"
        "15. Prohibition.\n16. Equality of opportunity.\n"
    )
    result = _detect_articles(text)
    assert len(result) <= 4


def test_make_summary_strips_header():
    text = "1 THE CONSTITUTION OF INDIA Some article text follows here."
    result = _make_summary(text)
    assert "THE CONSTITUTION OF INDIA" not in result
    assert "Some article text" in result


def test_make_summary_max_length():
    long_text = "A" * 1000
    result = _make_summary(long_text)
    assert len(result) <= 400
