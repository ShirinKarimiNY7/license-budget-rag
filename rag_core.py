"""RAG core: read PDFs, split them into chunks, embed the chunks, search them,
and compute budget numbers exactly from the invoice fields.

Retrieval uses sentence-transformers embeddings (all-MiniLM-L6-v2) when the
package is installed, and falls back to TF-IDF vectors otherwise.
Nothing in this module prints to stdout, because the MCP server talks over stdout.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path

import numpy as np
from pypdf import PdfReader

DATA_DIR = Path(__file__).resolve().parent / "data"
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
SAMPLE_LINES = ("SAMPLE", "SAMPLE DOCUMENT")


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


# ---------------------------------------------------------------- documents
@dataclass
class Chunk:
    file: str
    page: int
    text: str


def read_pdf(path: Path) -> list[tuple[int, str]]:
    pages = []
    for i, page in enumerate(PdfReader(str(path)).pages, start=1):
        lines = [l for l in (page.extract_text() or "").splitlines()
                 if l.strip() and not l.startswith(SAMPLE_LINES)]
        pages.append((i, "\n".join(lines)))
    return pages


def split_page(text: str, max_chars: int = 700) -> list[str]:
    """Split a page into chunks. Numbered sections ("3. How spending...") start a
    new chunk; long sections are cut at max_chars on line breaks."""
    parts, cur = [], []
    for line in text.splitlines():
        if re.match(r"^\d+\.\s", line) and cur:
            parts.append("\n".join(cur)); cur = []
        cur.append(line)
    if cur:
        parts.append("\n".join(cur))
    chunks = []
    for p in parts:
        while len(p) > max_chars:
            cut = p.rfind("\n", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            chunks.append(p[:cut]); p = p[cut:].lstrip()
        if p.strip():
            chunks.append(p)
    return chunks


def load_chunks(data_dir: Path = DATA_DIR) -> list[Chunk]:
    chunks = []
    for path in sorted(data_dir.glob("*.pdf")):
        for page_no, text in read_pdf(path):
            # Invoices are short: keep a whole invoice page as one chunk.
            pieces = [text] if text.startswith("INVOICE") else split_page(text)
            chunks += [Chunk(path.name, page_no, t) for t in pieces]
    return chunks


# ---------------------------------------------------------------- retrieval
class Index:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        texts = [c.text for c in chunks]
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(EMBED_MODEL)
            self.vectors = self.model.encode(texts, normalize_embeddings=True)
            self.method = "embeddings (all-MiniLM-L6-v2)"
        except Exception as err:  # package missing or model download failed
            from sklearn.feature_extraction.text import TfidfVectorizer
            log(f"[rag] sentence-transformers not available ({type(err).__name__}); using TF-IDF")
            self.model = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
            self.vectors = self.model.fit_transform(texts)
            self.method = "TF-IDF"

    def _embed(self, query: str):
        if self.method.startswith("embeddings"):
            return self.model.encode([query], normalize_embeddings=True)
        return self.model.transform([query])

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        q = self._embed(query)
        scores = self.vectors @ q.T
        scores = scores.toarray().ravel() if hasattr(scores, "toarray") else np.asarray(scores).ravel()
        order = np.argsort(-scores)[:top_k]
        return [dict(file=self.chunks[i].file, page=self.chunks[i].page,
                     score=round(float(scores[i]), 3), text=self.chunks[i].text)
                for i in order]


@lru_cache(maxsize=1)
def get_index() -> Index:
    log("[rag] building the index ...")
    idx = Index(load_chunks())
    log(f"[rag] {len(idx.chunks)} chunks indexed with {idx.method}")
    return idx


def search(query: str, top_k: int = 5) -> list[dict]:
    return get_index().search(query, top_k)


# ---------------------------------------------------------------- structured fields
FIELDS = {
    "invoice_no": r"Invoice No:\s*(\S+)",
    "date": r"Invoice date:\s*(\d{4}-\d{2}-\d{2})",
    "vendor": r"Vendor:\s*(.+)",
    "department": r"Department:\s*(\w+)",
    "product": r"Product:\s*(.+)",
    "license_type": r"License type:\s*(.+)",
    "seats": r"Seats:\s*(\d+)",
    "renewal_date": r"Renewal date:\s*(\d{4}-\d{2}-\d{2})",
    "total_usd": r"Total \(USD\):\s*([\d,]+\.\d{2})",
}


@lru_cache(maxsize=1)
def invoices() -> tuple[dict, ...]:
    out = []
    for path in sorted(DATA_DIR.glob("*.pdf")):
        text = "\n".join(t for _, t in read_pdf(path))
        if not text.startswith("INVOICE"):
            continue
        rec = {"file": path.name}
        for key, pat in FIELDS.items():
            m = re.search(pat, text)
            rec[key] = m.group(1).strip() if m else None
        rec["seats"] = int(rec["seats"]) if rec["seats"] else None
        rec["total_usd"] = float(rec["total_usd"].replace(",", "")) if rec["total_usd"] else 0.0
        out.append(rec)
    return tuple(out)


@lru_cache(maxsize=1)
def budgets() -> dict[str, float]:
    """Monthly budget per department, read from the policy PDF."""
    out = {}
    for path in DATA_DIR.glob("*Policy*.pdf"):
        text = "\n".join(t for _, t in read_pdf(path))
        for dept, amount in re.findall(r"^(\w+): USD ([\d,]+) per month", text, flags=re.M):
            out[dept] = float(amount.replace(",", ""))
    return out


MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], start=1)}


def parse_month(text: str | None, today: date | None = None) -> str:
    """Turn 'December', 'Dec 2026', '2026-12', 'this month' or 'last month' into 'YYYY-MM'."""
    today = today or date.today()
    t = (text or "").lower()
    m = re.search(r"(20\d{2})-(\d{1,2})", t)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}"
    if "last month" in t or "previous month" in t:
        y, mo = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
        return f"{y:04d}-{mo:02d}"
    for name, num in MONTHS.items():
        if re.search(rf"\b{name[:3]}(?:{name[3:]})?\b", t):
            y = re.search(r"\b(20\d{2})\b", t)
            return f"{int(y.group(1)) if y else today.year:04d}-{num:02d}"
    return f"{today.year:04d}-{today.month:02d}"   # default: this month


def parse_department(text: str | None) -> str:
    t = (text or "").lower()
    for dept in budgets():
        if dept.lower() != "total" and re.search(rf"\b{dept.lower()}\b", t):
            return dept
    return "All"


def budget_status(month: str, department: str = "All") -> dict:
    """Exact budget numbers for one month (YYYY-MM) and one department or 'All'."""
    b = budgets()
    rows = [r for r in invoices() if r["date"] and r["date"].startswith(month)
            and (department == "All" or r["department"] == department)]
    budget = b.get("Total", sum(v for k, v in b.items() if k != "Total")) if department == "All" \
        else b.get(department, 0.0)
    spent = round(sum(r["total_usd"] for r in rows), 2)
    return dict(month=month, department=department, budget_usd=budget, spent_usd=spent,
                remaining_usd=round(budget - spent, 2),
                used_percent=round(100 * spent / budget, 1) if budget else None,
                invoices=[{k: r[k] for k in ("invoice_no", "date", "vendor", "department",
                                             "product", "total_usd", "file")} for r in rows])


def renewals(month: str) -> list[dict]:
    return [{k: r[k] for k in ("product", "vendor", "department", "renewal_date", "license_type", "file")}
            for r in invoices() if r["renewal_date"] and r["renewal_date"].startswith(month)]


# ---------------------------------------------------------------- simple question router
BUDGET_WORDS = ("left", "remain", "spent", "spend", "budget")


def answer(question: str, today: date | None = None) -> tuple[str, list[dict]]:
    """Return (answer text, sources). Budget questions are computed exactly;
    all other questions are answered from the most relevant retrieved chunks."""
    q = question.lower()
    if any(w in q for w in BUDGET_WORDS) and "policy" not in q and "approval" not in q:
        month = parse_month(question, today)
        dept = parse_department(question)
        s = budget_status(month, dept)
        who = "the whole company" if dept == "All" else f"the {dept} department"
        text = (f"For {who} in {month}: budget USD {s['budget_usd']:,.2f}, "
                f"spent USD {s['spent_usd']:,.2f} on {len(s['invoices'])} invoice(s), "
                f"remaining USD {s['remaining_usd']:,.2f} ({s['used_percent']}% used).\n\n"
                "The sum is computed from the invoice totals; the budget comes from the policy document.")
        sources = [dict(file=i["file"], page=1, score=None,
                        text=f"{i['invoice_no']} | {i['vendor']} | {i['department']} | USD {i['total_usd']:,.2f}")
                   for i in s["invoices"]]
        return text, sources
    hits = search(question, top_k=3)
    best = hits[0]
    text = (f"Most relevant passage ({best['file']}, page {best['page']}, score {best['score']}):\n\n"
            f"{best['text']}")
    return text, hits


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "When does the CodeVault license renew?"
    text, src = answer(question)
    print(text)
    print("\nSources:")
    for s in src:
        print(f"- {s['file']} p.{s['page']} score={s['score']}")
