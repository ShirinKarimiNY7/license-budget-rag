# License Budget Assistant: a RAG + MCP demo

Homework for Advanced Artificial Intelligence (Atlas University, Fall 2026): a basic
Retrieval-Augmented Generation (RAG) application with a simple user interface and an
MCP server.

The assistant answers questions about a company's **software-license spending**. It reads
invoice PDFs and a budget policy PDF, finds the passages that match a question, and
computes how much of the monthly budget is spent and left.

> All documents in `data/` are **fictional samples** (company "Demo Tech Ltd." and invented
> vendors such as TaskFlow Pro and CodeVault). Every page is marked SAMPLE. No real company
> data is used.

## Architecture

```
PDFs (invoices + policy)
   │  1. read text (pypdf)
   ▼
chunks  ── 2. split: one chunk per invoice, one per policy section
   │  3. embed (sentence-transformers all-MiniLM-L6-v2; TF-IDF fallback)
   ▼
vector index ── 4. retrieve: cosine similarity, top-k chunks with file, page, score
   │
   ├── web UI (Gradio): Ask · Search documents · Budget dashboard · Documents
   └── MCP server: tools search_documents, budget_status, list_renewals
          └── Claude Desktop calls the tools and writes the answer (generation)
```

Amounts are **never added up by the language model**. Invoice fields (date, department,
total, renewal date) are read from the PDFs with fixed patterns, and the budget is summed
in Python, so the numbers are exact. Retrieval answers the text questions; code answers
the arithmetic.

## Files

| File | What it does |
|---|---|
| `rag_core.py` | Reads PDFs, chunks, embeds, searches; reads invoice fields; exact budget math |
| `app.py` | Web interface (Gradio) |
| `mcp_server.py` | MCP server with three tools |
| `setup_claude_desktop.py` | Adds the MCP server to Claude Desktop's config |
| `make_sample_data.py` | Recreates the sample PDFs (needs `pip install reportlab`) |
| `data/` | 10 sample invoices and the budget policy |

## Setup (macOS)

Needs Python 3.10 or newer (`python3 --version`; if older, install Python from python.org).

```bash
cd license-budget-rag
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The first run downloads the embedding model (about 90 MB). Without internet, or without
`sentence-transformers`, the app falls back to TF-IDF retrieval automatically.

## Run the web interface

```bash
python app.py
```

Open http://127.0.0.1:7860 in the browser.

## Connect to Claude Desktop (MCP)

1. Install Claude Desktop and sign in.
2. With the virtual environment active: `python setup_claude_desktop.py`
3. Quit Claude Desktop completely (Cmd+Q) and open it again.
4. In a new chat, the tools of `license-budget-rag` appear under the tools (connectors)
   menu. Ask a question below; Claude calls the tools and answers with the sources.

## Demo questions

- How much budget is left in December 2026?
- How much has the QA department spent in December 2026?
- When does the CodeVault license renew?
- Which licenses renew in January 2027?
- Which purchases need approval from the finance manager?
- Which tool do we use for test case management?
- Do annual licenses count in one month?

Expected numbers for December 2026: budget USD 3,100, spent USD 2,220, remaining USD 880
(Engineering 1,139 of 1,500; QA 310 of 600; Finance 195 of 300; Design 576 of 700).

## Limitations

- Ten short sample documents; a real system needs OCR for scanned receipts and a parser for
  each vendor's invoice layout.
- Field extraction uses fixed patterns that match the sample layout.
- "This month" uses the computer's date; give the month explicitly in a demo.
- The web interface shows retrieved passages; written answers come from the MCP client.

## AI assistance

The code and sample data were written with help from an AI assistant (Claude) and were
reviewed and run by the author.
