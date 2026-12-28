"""Case Library RAG — Gradio WebUI (spec 05). Single file, no JS, no build step.

Run: python app.py  →  http://localhost:7860
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import gradio as gr

from caselibrary import config as cfg
from caselibrary.ingest import main as ingest_main
from caselibrary.rag import answer
from caselibrary.store import CaseStore

store = CaseStore()
_ingested = False


# ---------- helpers ----------

def status_line() -> str:
    return (
        f"{store.count()} cases indexed · "
        f"embeddings: {cfg.EMBED_MODEL} · "
        f"LLM: {cfg.LLM_MODEL} @ {cfg.LLM_BASE_URL}"
    )


def browser_rows() -> list[list]:
    rows = []
    for r in sorted(store.list_cases(), key=lambda r: r.uid):
        rows.append([r.uid, "; ".join(r.mesh), r.status, (r.findings or "")[:120]])
    return rows


def source_body(hit) -> str:
    lines = []
    for label, value in [("Indication", hit.indication), ("Findings", hit.findings), ("Impression", hit.impression)]:
        if value:
            lines.append(f"{label}: {value}")
    lines.append(f"MeSH: {'; '.join(hit.mesh)}")
    return "\n".join(lines)


# ---------- handlers ----------

def on_chat(message: str, history: list, min_score: float):
    a = answer(message, min_score=float(min_score))
    history = history + [
        {"role": "user", "content": message},
        {"role": "assistant", "content": a.text},
    ]
    outs = [history]
    for i in range(3):
        if i < len(a.sources):
            h = a.sources[i]
            outs.append(gr.update(label=f"Case {h.uid}", open=True))
            outs.append(source_body(h))
        else:
            outs.append(gr.update(label=f"Case {i + 1}", open=False))
            outs.append("")
    return outs


def on_ingest(progress=gr.Progress()):
    global _ingested
    if _ingested:
        return gr.update(interactive=False, value="Ingested (70)"), browser_rows(), status_line()
    progress(0.1, desc="Ingesting first 70 frozen uids (Option A re-run)...")
    ingest_main(["--count", "70"])
    _ingested = True
    progress(1.0, desc="Done")
    return gr.update(interactive=False, value="Ingested (70)"), browser_rows(), status_line()


def on_status_edit(df):
    if df is None:
        return browser_rows()
    if isinstance(df, dict):  # DataframeData envelope
        df = df.get("data", [])
    if hasattr(df, "values"):  # pandas DataFrame
        df = df.values.tolist()
    current = {r.uid: r.status for r in store.list_cases()}
    for row in df:
        try:
            uid, status = int(row[0]), str(row[2])
        except (TypeError, ValueError):
            continue
        if status in {"approved", "pending"} and current.get(uid) != status:
            store.set_status(uid, status)
    return browser_rows()


# ---------- layout ----------

with gr.Blocks() as demo:
    gr.Markdown("# Case Library RAG — chest X-ray reports (fully on-prem)")
    with gr.Row():
        with gr.Column(scale=2):
            chatbot = gr.Chatbot(label="Chat")
            with gr.Row():
                question = gr.Textbox(placeholder="Ask about the case library...", scale=4, label="Question")
                submit = gr.Button("Submit", variant="primary")
        with gr.Column(scale=1):
            gr.Markdown("### Sources")
            accs, mds = [], []
            for i in range(3):
                with gr.Accordion(f"Case {i + 1}") as acc:
                    md = gr.Markdown("")
                accs.append(acc)
                mds.append(md)
    with gr.Row():
        slider = gr.Slider(0, 1, value=cfg.RETRIEVAL_MIN_SCORE, step=0.05, label="min_score threshold")
        ingest_btn = gr.Button("Ingest +20")
        status = gr.Textbox(value=status_line(), interactive=False, label="Status")
    browser = gr.Dataframe(
        headers=["uid", "MeSH", "status", "findings (excerpt ≤120)"],
        value=browser_rows(),
        interactive=True,
        label="Case browser (edit the status column: approved ↔ pending)",
    )

    chat_outputs = [chatbot, accs[0], mds[0], accs[1], mds[1], accs[2], mds[2]]
    submit.click(on_chat, [question, chatbot, slider], chat_outputs)
    question.submit(on_chat, [question, chatbot, slider], chat_outputs)
    ingest_btn.click(on_ingest, None, [ingest_btn, browser, status])
    browser.change(on_status_edit, browser, browser)

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860)
