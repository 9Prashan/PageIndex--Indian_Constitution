"""
utils/rag_pipeline.py
Vectorless PageIndex RAG — two-stage pipeline:

  Stage 1 — select_pages()
    Gemini reads the compact page manifest (summaries only) and returns
    the most relevant page numbers for a given query.

  Stage 2 — synthesise_answer()
    Full text of selected pages is fed to Gemini which returns a cited answer.
"""

import logging
import re

from utils.config import TOP_K_PAGES, MAX_PAGES, MAX_SUMMARY_CHARS
from utils.data_loader import load_manifest, get_page_map
from utils.gemini_client import generate

logger = logging.getLogger(__name__)

# ── Prompt templates ──────────────────────────────────────────────────────────

_SELECTOR_PROMPT = """\
You are an expert on the Indian Constitution.

Given the user query and a manifest of all {total} pages of the Constitution \
(each with a short summary), select the {top_k} most relevant page numbers \
that would best answer the query.

Rules:
- Return ONLY a raw JSON array of integers, e.g. [37, 42, 150]
- No markdown fences. No explanation. Just the JSON array.
- Choose pages most likely to contain the exact answer, not just related topics.

User Query: {query}

Page Manifest:
{manifest_text}
"""

_ANSWER_PROMPT = """\
You are a constitutional law expert specialising in the Indian Constitution.
Answer the user's question using ONLY the provided Constitution pages below.

Rules:
1. Cite every factual claim inline as [Page N].
2. If a point is covered across multiple pages, cite all: [Page N, Page M].
3. Explain legal language in plain English when helpful.
4. If the answer is NOT found in the provided pages, say so explicitly — \
   never fabricate information.
5. Structure your response:
   • **Direct answer** (1–2 sentences)
   • **Detailed explanation** with citations
   • **Relevant Articles / Clauses** (if applicable)

User Question: {query}

Constitution Pages:
{pages_text}
"""


# ── Helpers ───────────────────────────────────────────────────────────────────

def _build_manifest_text() -> str:
    """Compact one-line-per-page representation for the selector LLM."""
    manifest = load_manifest()
    lines = []
    for p in manifest:
        arts = "; ".join(p["article_titles"]) if p["article_titles"] else "—"
        preview = p["summary"][:MAX_SUMMARY_CHARS].replace("\n", " ")
        lines.append(f"[Page {p['page']}] {p['part']} | {arts} | {preview}")
    return "\n".join(lines)


def _parse_page_nums(raw: str, top_k: int) -> list[int]:
    """Robustly extract page numbers from the selector LLM response."""
    # Strip any markdown fences Gemini might accidentally add
    cleaned = re.sub(r"```[a-z]*|```", "", raw).strip()
    nums = re.findall(r"\d+", cleaned)
    valid = [int(n) for n in nums if 1 <= int(n) <= MAX_PAGES]
    # Deduplicate while preserving order
    seen: set[int] = set()
    result = []
    for n in valid:
        if n not in seen:
            seen.add(n)
            result.append(n)
    return result[:top_k]


# ── Public API ────────────────────────────────────────────────────────────────

def select_pages(query: str, top_k: int = TOP_K_PAGES) -> list[int]:
    """
    Stage 1 — Ask Gemini which pages are most relevant for the query.

    Parameters
    ----------
    query : str
        The user's natural-language question.
    top_k : int
        Maximum number of pages to return.

    Returns
    -------
    list[int]
        Ordered list of page numbers (most relevant first).
    """
    manifest_text = _build_manifest_text()
    prompt = _SELECTOR_PROMPT.format(
        total=MAX_PAGES,
        top_k=top_k,
        query=query,
        manifest_text=manifest_text,
    )
    logger.debug("Sending selector prompt (%d chars)", len(prompt))
    raw = generate(prompt)
    logger.debug("Selector raw response: %s", raw[:200])
    page_nums = _parse_page_nums(raw, top_k)
    logger.info("Selected pages: %s", page_nums)
    return page_nums


def retrieve_pages(page_nums: list[int]) -> list[dict]:
    """
    Retrieve full-text page records for the given page numbers.

    Parameters
    ----------
    page_nums : list[int]

    Returns
    -------
    list[dict]
        Page records in the same order as page_nums.
    """
    page_map = get_page_map()
    pages = [page_map[n] for n in page_nums if n in page_map]
    logger.info("Retrieved %d/%d requested pages", len(pages), len(page_nums))
    return pages


def synthesise_answer(query: str, pages: list[dict]) -> str:
    """
    Stage 2 — Ask Gemini to answer the query using the retrieved pages.

    Parameters
    ----------
    query : str
    pages : list[dict]
        Full page records from retrieve_pages().

    Returns
    -------
    str
        Cited markdown answer.
    """
    pages_text = ""
    for p in pages:
        pages_text += (
            f"\n\n=== Page {p['page']} | {p['part']} ===\n"
            f"{p['text']}"
        )

    prompt = _ANSWER_PROMPT.format(query=query, pages_text=pages_text)
    logger.debug("Sending answer prompt (%d chars)", len(prompt))
    answer = generate(prompt)
    logger.info("Answer generated (%d chars)", len(answer))
    return answer


def run(query: str, top_k: int = TOP_K_PAGES) -> dict:
    """
    Full pipeline: select → retrieve → synthesise.

    Returns
    -------
    dict with keys: query, answer, page_nums, pages
    """
    if not query.strip():
        raise ValueError("Query cannot be empty.")

    page_nums = select_pages(query, top_k)
    if not page_nums:
        return {
            "query": query,
            "answer": "Could not identify relevant pages. Please rephrase your question.",
            "page_nums": [],
            "pages": [],
        }

    pages = retrieve_pages(page_nums)
    answer = synthesise_answer(query, pages)

    return {
        "query": query,
        "answer": answer,
        "page_nums": page_nums,
        "pages": pages,
    }
