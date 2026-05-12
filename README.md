# ⚖️ Bharatiya Samvidhan — Indian Constitution AI Assistant

> Vectorless PageIndex RAG · Google Gemini (Free Tier) · Streamlit · No Vector DB

[![CI](https://github.com/YOUR_USERNAME/bharat-samvidhan/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/bharat-samvidhan/actions)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)](https://www.python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.57-FF4B4B)](https://streamlit.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A production-ready RAG application that lets you query all **402 pages** of the Constitution of India using natural language. Every answer is grounded in exact page citations. Runs entirely on **free-tier APIs** — no vector database, no embeddings, no paid infrastructure.

---

## ✨ Features

- 🔍 **Vectorless PageIndex RAG** — no FAISS, no Pinecone, no chunking hacks
- 📄 **402 pages indexed** — full Constitution updated to the 106th Amendment (2023)
- 📌 **Page-level citations** — every claim links back to an exact page
- 🆓 **100% free tier** — Google Gemini `gemini-1.5-flash` (15 RPM free)
- 🌐 **Streamlit web app** + **CLI tool** included
- ✅ **27 unit tests** with mocking — no API calls needed to test
- 🚀 **GitHub Actions CI** + **Streamlit Cloud** deployment ready

---

## 🏗️ Architecture — How it works

```
┌─────────────────────────────────────────────────────────────────┐
│  INGESTION  (run once via build_index.py)                       │
│                                                                 │
│  PDF ──► Page splitter ──► English extraction ──► summaries    │
│                                         │                       │
│                              page_index.json  (full text)       │
│                              page_manifest.json  (summaries)    │
└─────────────────────────────────────────────────────────────────┘
                               │
               ┌───────────────┴────────────────┐
               │  QUERY  (per user question)     │
               │                                 │
               │  Stage 1 — Page Selector LLM    │
               │  Reads page_manifest.json        │
               │  Returns top-K page numbers      │
               │       │                         │
               │  Stage 2 — Retrieve full text    │
               │  Fetch pages from index          │
               │       │                         │
               │  Stage 3 — Answer LLM           │
               │  Cited answer with [Page N]      │
               └─────────────────────────────────┘
```

**Why vectorless?** Traditional RAG embeds text into vectors and does approximate nearest-neighbour search. This approach skips all of that — Gemini reasons directly over a compact summary manifest to choose pages, then reads only the relevant full-text pages to answer. For a bounded document like the Constitution, this is faster to build, cheaper to run, and produces more precise citations.

---

## 📁 Project Structure

```
bharat-samvidhan/
├── app.py                        # Streamlit web application
├── query.py                      # CLI tool
├── build_index.py                # PDF → PageIndex builder (run once)
│
├── utils/
│   ├── config.py                 # Central config (reads .env)
│   ├── gemini_client.py          # Google Gemini API wrapper (google-genai v2)
│   ├── data_loader.py            # PageIndex file loader (cached)
│   └── rag_pipeline.py           # Core RAG logic
│
├── tests/
│   ├── test_rag_pipeline.py      # 18 pipeline unit tests
│   └── test_build_index.py       # 9 ingestion unit tests
│
├── .streamlit/
│   ├── config.toml               # UI theme
│   ├── deploy.toml               # Streamlit Cloud config
│   └── secrets.toml.example      # Secrets template
│
├── .github/workflows/ci.yml      # GitHub Actions CI
│
├── page_index.json               # Full PageIndex (402 pages + text)
├── page_manifest.json            # Compact manifest (summaries only)
├── Consttution_of_india.pdf      # Source document
│
├── .env.example                  # ← copy to .env and fill in your key
├── .gitignore
├── requirements.txt              # Pinned production deps
├── requirements-dev.txt          # Dev/test deps
└── pytest.ini
```

---

## 🚀 Quick Start

### 1. Clone & install

```bash
git clone https://github.com/YOUR_USERNAME/bharat-samvidhan.git
cd bharat-samvidhan

python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### 2. Configure your API key

```bash
cp .env.example .env
# Open .env and add your key
```

Get a **free** key at [Google AI Studio](https://aistudio.google.com/app/apikey) — no credit card required.

### 3. Build the PageIndex (first time only)

```bash
python build_index.py
```

Reads the PDF → generates `page_index.json` + `page_manifest.json`. Takes ~30 seconds. Only needed once.

### 4. Run

```bash
# Web app
streamlit run app.py

# CLI — single question
python query.py "What are the Fundamental Rights?"

# CLI — interactive
python query.py --interactive
```

---

## 🧪 Tests

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

27 tests, all mocked — no API key or PDF required to run them.

---

## ☁️ Deployment (Streamlit Cloud — free)

1. Push repo to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io) → **New app**
3. Select repo + `app.py`
4. **Settings → Secrets** → add:
   ```toml
   GOOGLE_API_KEY = "your_key_here"
   GEMINI_MODEL   = "gemini-1.5-flash"
   ```
5. Deploy ✅

---

## ⚙️ Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GOOGLE_API_KEY` | ✅ | — | Google Gemini API key |
| `GEMINI_MODEL` | No | `gemini-1.5-flash` | Model to use |
| `TOP_K_PAGES` | No | `6` | Pages retrieved per query |

**Free tier limits** — Gemini 1.5 Flash: 15 req/min · 1M tokens/min · 1,500 req/day · $0/month.

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| LLM | Google Gemini `gemini-1.5-flash` |
| SDK | `google-genai` v2 (latest official) |
| PDF parsing | `pdfplumber` |
| Vector DB | **None** |
| Embeddings | **None** |
| UI | Streamlit |
| Testing | pytest + pytest-mock |
| CI | GitHub Actions |

---

## 📜 License

MIT © 2024. Constitution text is in the public domain (Government of India).
