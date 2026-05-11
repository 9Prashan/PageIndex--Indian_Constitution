"""
app.py  —  Bharat Samvidhan: Indian Constitution AI Assistant
Streamlit frontend for the Vectorless PageIndex RAG pipeline.
 
Run:
    streamlit run app.py
"""
 
import logging
import streamlit as st
 
from utils.config import validate, GEMINI_MODEL, TOP_K_PAGES
from utils.data_loader import load_page_index, load_manifest, get_parts
from utils.rag_pipeline import run as rag_run
from utils.gemini_client import GeminiConfigError
 
logging.basicConfig(level=logging.INFO)
 
# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Bharat Samvidhan — Constitution AI",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)
 
# ── Startup validation ────────────────────────────────────────────────────────
config_errors = validate()
if config_errors:
    st.error("### ⚠️ Setup required")
    for err in config_errors:
        st.error(err)
 
    st.markdown("---")
    st.markdown("**Quick start:**")
    st.code(
        "cp .env.example .env\n"
        "# Open .env and set: GOOGLE_API_KEY=your_key_here\n"
        "streamlit run app.py",
        language="bash",
    )
 
    from utils.config import debug_info
    with st.expander("🔍 Debug info — click to diagnose your .env"):
        info = debug_info()
        st.markdown(f"| Key | Value |\n|---|---|\n"
            + "\n".join(f"| `{k}` | `{v}` |" for k, v in info.items()))
        st.caption(
            "Check that **dotenv_loaded** shows a real path (not 'NOT FOUND'), "
            "and **api_key_set** is True."
        )
    st.stop()
 
# ── Load data (cached) ────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def _load():
    return load_page_index(), load_manifest(), get_parts()
 
page_index, manifest, parts = _load()
 
# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image(
        "https://upload.wikimedia.org/wikipedia/commons/thumb/5/55/"
        "Emblem_of_India.svg/120px-Emblem_of_India.svg.png",
        width=72,
    )
    st.markdown("## Bharat Samvidhan")
    st.caption("Constitution of India — AI Assistant")
    st.divider()
 
    st.markdown("**📄 Document**")
    st.info(
        "Constitution of India\n\n"
        f"**{len(page_index)} pages** indexed\n\n"
        "Updated to 106th Amendment (2023)"
    )
 
    st.divider()
    st.markdown("**🤖 Model**")
    st.success(f"`{GEMINI_MODEL}`\nGoogle Gemini · Free tier")
 
    st.divider()
    st.markdown("**⚙️ Settings**")
    top_k = st.slider(
        "Pages to retrieve per query",
        min_value=3, max_value=10,
        value=TOP_K_PAGES,
        help="More pages → more thorough but slightly slower",
    )
 
    st.divider()
    st.markdown("**📑 Browse by Part**")
    selected_part = st.selectbox(
        "Jump to Part",
        options=["— Select a Part —"] + parts,
        label_visibility="collapsed",
    )
 
    st.divider()
    st.caption(
        "⚡ Vectorless PageIndex RAG\n"
        "No vector DB · No embeddings\n"
        "[View on GitHub](https://github.com)"
    )
 
# ── Header ────────────────────────────────────────────────────────────────────
st.title("⚖️ Indian Constitution — AI Legal Assistant")
st.caption(
    "Ask any question about the Constitution of India. "
    "Every answer is grounded in exact page citations from the official document."
)
 
# ── Sample questions ──────────────────────────────────────────────────────────
SAMPLE_QUESTIONS = [
    "What are the Fundamental Rights of citizens?",
    "What does Article 21 say about right to life?",
    "How can the Constitution be amended?",
    "What are the powers of the President of India?",
    "Explain the Directive Principles of State Policy",
    "What are the emergency provisions?",
    "What is the composition of the Supreme Court?",
    "What are the Fundamental Duties of citizens?",
]
 
st.markdown("**Try a sample question:**")
cols = st.columns(4)
clicked_q = None
for i, q in enumerate(SAMPLE_QUESTIONS):
    if cols[i % 4].button(q, key=f"sq_{i}", use_container_width=True):
        clicked_q = q
 
# ── Query input ───────────────────────────────────────────────────────────────
if clicked_q:
    st.session_state["pending_query"] = clicked_q
 
query = st.text_input(
    "Your question",
    value=st.session_state.pop("pending_query", ""),
    placeholder="e.g. What does Article 19 guarantee?",
    label_visibility="collapsed",
)
 
col_ask, col_clear = st.columns([5, 1])
ask_clicked = col_ask.button(
    "Ask the Constitution ⚖️", type="primary", use_container_width=True
)
if col_clear.button("Clear history", use_container_width=True):
    st.session_state["history"] = []
    st.rerun()
 
# ── Session history ───────────────────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state["history"] = []
 
# ── Run RAG pipeline ──────────────────────────────────────────────────────────
if ask_clicked and query.strip():
    with st.status("Running PageIndex RAG pipeline...", expanded=True) as status:
        st.write("🔍 Stage 1 — Scanning PageIndex across 402 pages...")
        try:
            result = rag_run(query, top_k=top_k)
            st.write(
                f"📄 Stage 2 — Retrieved pages: `{result['page_nums']}`"
            )
            st.write("✍️ Stage 3 — Synthesising cited answer...")
            st.session_state["history"].insert(0, result)
            status.update(label="Done ✅", state="complete", expanded=False)
        except GeminiConfigError as e:
            status.update(label="Configuration error", state="error")
            st.error(str(e))
        except Exception as e:
            status.update(label="Pipeline error", state="error")
            st.error(f"Unexpected error: {e}")
            st.info("Check your API key and try again.")
 
# ── Browse by Part ────────────────────────────────────────────────────────────
if selected_part and selected_part != "— Select a Part —":
    st.divider()
    st.subheader(f"📑 {selected_part}")
    part_pages = [p for p in page_index if p["part"] == selected_part]
    st.caption(f"{len(part_pages)} pages in this part")
    for p in part_pages[:10]:
        label = (
            ", ".join(p["article_titles"][:2])
            if p["article_titles"]
            else "Content"
        )
        with st.expander(f"Page {p['page']} — {label}"):
            st.text(
                p["text"][:800] + ("…" if len(p["text"]) > 800 else "")
            )
 
# ── Render history ────────────────────────────────────────────────────────────
for item in st.session_state["history"]:
    st.divider()
    st.markdown(f"### 🔎 {item['query']}")
 
    # Pipeline trace expander
    with st.expander("🔬 Pipeline trace", expanded=False):
        c1, c2, c3 = st.columns(3)
        c1.metric("Stage 1 — Scanned", "402 pages")
        c2.metric("Stage 2 — Retrieved", f"{len(item['page_nums'])} pages")
        c3.metric("Stage 3 — Answer", "Generated ✓")
        st.code(f"Pages: {item['page_nums']}", language=None)
 
    # Answer
    st.markdown(item["answer"])
 
    # Source cards
    st.markdown("**📌 Sources**")
    src_cols = st.columns(min(len(item["pages"]), 3))
    for j, pg in enumerate(item["pages"]):
        with src_cols[j % 3]:
            arts = (
                "\n".join(pg["article_titles"][:2])
                if pg["article_titles"]
                else "Content"
            )
            st.info(
                f"**Page {pg['page']}**\n\n"
                f"{pg['part'][:55]}\n\n"
                f"_{arts[:80]}_"
            )
 
    # Raw page text viewer
    with st.expander("📄 View retrieved page texts"):
        for pg in item["pages"]:
            st.markdown(f"**Page {pg['page']}** — {pg['part']}")
            st.text(
                pg["text"][:600] + ("…" if len(pg["text"]) > 600 else "")
            )
            st.divider()
 
# ── Footer ────────────────────────────────────────────────────────────────────
st.divider()
st.caption(
    "Constitution of India · 106th Amendment Act 2023 · "
    f"Powered by Google Gemini `{GEMINI_MODEL}` · "
    "Vectorless PageIndex RAG · No vector DB"
)