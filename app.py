"""Web interface for the License Budget Assistant (Gradio).

Run:  python app.py   then open http://127.0.0.1:7860
"""
from datetime import date

import gradio as gr
import pandas as pd

import rag_core as rag

EXAMPLES = [
    "How much budget is left in December 2026?",
    "How much has the Engineering department spent in December 2026?",
    "When does the CodeVault license renew?",
    "Which purchases need approval from the finance manager?",
    "Which tool do we use for test case management?",
    "Do annual licenses count in one month?",
]


def sources_table(sources):
    return pd.DataFrame([{"File": s["file"], "Page": s["page"],
                          "Score": "" if s["score"] is None else s["score"],
                          "Text": s["text"][:300]} for s in sources])


def ask(question):
    if not question.strip():
        return "Please type a question.", pd.DataFrame()
    text, sources = rag.answer(question)
    return text, sources_table(sources)


def search(query, k):
    if not query.strip():
        return pd.DataFrame()
    return sources_table(rag.search(query, int(k)))


def budget(month, department):
    s = rag.budget_status(rag.parse_month(month), department)
    summary = (f"### {s['department']} · {s['month']}\n"
               f"- Budget: **USD {s['budget_usd']:,.2f}**\n"
               f"- Spent: **USD {s['spent_usd']:,.2f}** ({s['used_percent']}% used)\n"
               f"- Remaining: **USD {s['remaining_usd']:,.2f}**")
    return summary, pd.DataFrame(s["invoices"])


def documents():
    return pd.DataFrame(list(rag.invoices()))


months = sorted({r["date"][:7] for r in rag.invoices() if r["date"]}, reverse=True)
departments = ["All"] + list(rag.budgets())

with gr.Blocks(title="License Budget Assistant") as demo:
    gr.Markdown("# License Budget Assistant\n"
                "A RAG demo over **sample** software-license invoices and a budget policy "
                "of a fictional company (Demo Tech Ltd.).")
    with gr.Tab("Ask"):
        q = gr.Textbox(label="Your question", placeholder=EXAMPLES[0])
        btn = gr.Button("Ask", variant="primary")
        out = gr.Markdown()
        src = gr.Dataframe(label="Retrieved sources", wrap=True)
        gr.Examples(EXAMPLES, inputs=q)
        btn.click(ask, q, [out, src])
        q.submit(ask, q, [out, src])
    with gr.Tab("Search documents"):
        sq = gr.Textbox(label="Search query", placeholder="security software for laptops")
        k = gr.Slider(1, 10, value=5, step=1, label="Number of results")
        sbtn = gr.Button("Search", variant="primary")
        sres = gr.Dataframe(label="Most similar chunks", wrap=True)
        sbtn.click(search, [sq, k], sres)
        sq.submit(search, [sq, k], sres)
    with gr.Tab("Budget dashboard"):
        with gr.Row():
            m = gr.Dropdown(months, value=months[0] if months else None, label="Month")
            d = gr.Dropdown(departments, value="All", label="Department")
        bbtn = gr.Button("Show", variant="primary")
        bsum = gr.Markdown()
        btab = gr.Dataframe(label="Invoices in this month")
        bbtn.click(budget, [m, d], [bsum, btab])
    with gr.Tab("Documents"):
        gr.Markdown("Fields read automatically from each invoice PDF.")
        gr.Dataframe(value=documents(), wrap=True)
    gr.Markdown(f"Retrieval method: {rag.get_index().method} · today: {date.today()}")

if __name__ == "__main__":
    demo.launch()
