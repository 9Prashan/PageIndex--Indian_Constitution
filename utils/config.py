"""
utils/config.py
Central configuration — reads from .env / environment variables.
Import this everywhere instead of calling os.getenv() directly.
"""
 
import os
from pathlib import Path
from dotenv import load_dotenv
 
# ── Robust .env loading ───────────────────────────────────────────────────────
# Search for .env in multiple candidate locations so it works regardless of
# whether you run `streamlit run app.py` from the project root, a subdirectory,
# or via Streamlit Cloud. `override=True` ensures .env always wins over any
# stale environment variables cached by the shell or a parent process.
 
def _find_and_load_dotenv() -> Path | None:
    """Search common locations for .env and load the first one found."""
    candidates = [
        Path.cwd() / ".env",                    # wherever the shell is right now
        Path(__file__).parent.parent / ".env",  # project root relative to this file
        Path(__file__).parent / ".env",          # inside utils/ (fallback)
    ]
    for candidate in candidates:
        if candidate.is_file():
            load_dotenv(dotenv_path=candidate, override=True)
            return candidate
    # No .env file found — silently continue (env vars may be set another way,
    # e.g. Streamlit Cloud secrets or shell export)
    load_dotenv(override=True)  # still loads system env vars
    return None
 
_dotenv_path = _find_and_load_dotenv()
 
# Project root = parent of the utils/ package directory
_ROOT: Path = Path(__file__).parent.parent
 
# ── API ───────────────────────────────────────────────────────────────────────
GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
GEMINI_MODEL: str   = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
 
# ── Retrieval ─────────────────────────────────────────────────────────────────
TOP_K_PAGES: int      = int(os.getenv("TOP_K_PAGES", "6"))
MAX_PAGES: int        = 402   # Total pages in the Constitution PDF
MAX_SUMMARY_CHARS: int = 120  # Chars per page used in the manifest
MAX_TEXT_PREVIEW: int  = 600  # Chars shown in the UI page viewer
 
# ── Paths ─────────────────────────────────────────────────────────────────────
DATA_DIR: Path        = _ROOT
PAGE_INDEX_PATH: Path = DATA_DIR / "page_index.json"
MANIFEST_PATH: Path   = DATA_DIR / "page_manifest.json"
PDF_PATH: Path        = DATA_DIR / "Consttution_of_india.pdf"
 
# ── Generation ────────────────────────────────────────────────────────────────
SELECTOR_MAX_TOKENS: int = 200
ANSWER_MAX_TOKENS: int = 1500
 
 
def validate() -> list[str]:
    """Return a list of configuration errors (empty = all good)."""
    errors = []
    if not GOOGLE_API_KEY:
        dotenv_hint = (
            f"(looked for .env at: {_dotenv_path})"
            if _dotenv_path else
            f"(no .env file found — searched in {Path.cwd()} and {_ROOT})"
        )
        errors.append(
            f"GOOGLE_API_KEY is not set {dotenv_hint}.\n"
            f"  1. Make sure your .env file is in: {_ROOT}\n"
            f"  2. It must contain exactly: GOOGLE_API_KEY=your_key_here\n"
            f"  3. Get a free key from https://aistudio.google.com/app/apikey\n"
            f"  4. Then restart Streamlit."
        )
    if not PAGE_INDEX_PATH.exists():
        errors.append(
            f"page_index.json not found at {PAGE_INDEX_PATH}. "
            "Run: python build_index.py"
        )
    if not MANIFEST_PATH.exists():
        errors.append(
            f"page_manifest.json not found at {MANIFEST_PATH}. "
            "Run: python build_index.py"
        )
    return errors
 
 
def debug_info() -> dict:
    """Return a dict of config state — useful for troubleshooting."""
    return {
        "cwd":             str(Path.cwd()),
        "project_root":    str(_ROOT),
        "dotenv_loaded":   str(_dotenv_path) if _dotenv_path else "NOT FOUND",
        "api_key_set":     bool(GOOGLE_API_KEY),
        "api_key_preview": (GOOGLE_API_KEY[:8] + "…") if GOOGLE_API_KEY else "—",
        "model":           GEMINI_MODEL,
        "top_k":           TOP_K_PAGES,
        "index_exists":    PAGE_INDEX_PATH.exists(),
        "manifest_exists": MANIFEST_PATH.exists(),
    }