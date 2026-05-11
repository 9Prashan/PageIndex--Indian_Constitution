"""
query.py  —  CLI tool for the Indian Constitution RAG pipeline.

Usage:
    python query.py "What are the Fundamental Rights?"
    python query.py "What is Article 21?" --top-k 4
    python query.py --interactive
"""

import argparse
import logging
import sys

from utils.config import validate, GEMINI_MODEL, TOP_K_PAGES
from utils.rag_pipeline import run as rag_run
from utils.gemini_client import GeminiConfigError


def setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.WARNING
    logging.basicConfig(level=level, format="%(levelname)s | %(name)s | %(message)s")


def print_result(result: dict) -> None:
    sep = "─" * 60
    print(f"\n{sep}")
    print(f"Q: {result['query']}")
    print(sep)
    print(f"\n{result['answer']}\n")
    print("📌 Sources")
    for pg in result["pages"]:
        arts = ", ".join(pg["article_titles"][:2]) or "—"
        print(f"  • Page {pg['page']:>3}  {pg['part'][:50]}  |  {arts}")
    print(f"\nPages retrieved: {result['page_nums']}\n")


def ask_once(query: str, top_k: int) -> None:
    result = rag_run(query, top_k=top_k)
    print_result(result)


def interactive_mode(top_k: int) -> None:
    print("\n⚖️  Indian Constitution RAG — Interactive Mode")
    print(f"   Model : {GEMINI_MODEL}")
    print("   Type 'quit' to exit\n")
    while True:
        try:
            q = input("Your question: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nBye!")
            break
        if not q:
            continue
        if q.lower() in ("quit", "exit", "q"):
            break
        try:
            ask_once(q, top_k)
        except GeminiConfigError as e:
            print(f"\n❌ Config error: {e}\n")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Query the Indian Constitution via Vectorless RAG",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            '  python query.py "What are the Fundamental Rights?"\n'
            '  python query.py "What is Article 21?" --top-k 4\n'
            "  python query.py --interactive\n"
        ),
    )
    parser.add_argument("query", nargs="?", help="Question to ask")
    parser.add_argument(
        "--top-k", type=int, default=TOP_K_PAGES,
        metavar="N", help=f"Pages to retrieve (default {TOP_K_PAGES})",
    )
    parser.add_argument(
        "--interactive", "-i", action="store_true",
        help="Start interactive Q&A session",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Show debug logs",
    )
    args = parser.parse_args()

    setup_logging(args.verbose)

    # Config check
    errors = validate()
    if errors:
        for err in errors:
            print(f"❌ {err}")
        sys.exit(1)

    print(f"✓ Model : {GEMINI_MODEL}")
    print(f"✓ Top-K : {args.top_k} pages")

    try:
        if args.interactive:
            interactive_mode(args.top_k)
        elif args.query:
            ask_once(args.query, args.top_k)
        else:
            parser.print_help()
    except GeminiConfigError as e:
        print(f"\n❌ {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
