"""Separate tester app: shows the summary, the 4 quality checks and exports a full TXT report.

Run:  python tester_app.py      then open http://localhost:7862
"""
import os
import tempfile
from datetime import datetime

import gradio as gr

from docsum import quality
from docsum.config import load_settings
from docsum.pipeline import run_pipeline
from docsum.readers import DocumentError
from docsum.summarizer import LANGUAGES

SETTINGS = load_settings()


def build_report(r) -> str:
    lines = [f"QUALITY REPORT · {datetime.now():%Y-%m-%d %H:%M}", f"Source: {r['source_name']}",
             f"Characters read: {len(r['text']):,} · parts: {r['chunks']} · time: {r['seconds']:.1f} s", "",
             "SUMMARY", r["summary"], "", "CHECKS"]
    for c in r["checks"]:
        lines.append(f"- {c.name}: {c.score}/{c.max_score}. " + " ".join(c.notes))
    total, maximum = sum(c.score for c in r["checks"]), sum(c.max_score for c in r["checks"])
    lines += ["", f"TOTAL: {total}/{maximum} ({total / maximum * 100:.0f}%)",
              "Note: the checks test form and numbers, not truth. Compare with the original."]
    return "\n".join(lines)


def test_document(path, language, progress=gr.Progress()):
    if not path:
        return "", "Please upload a document.", None
    try:
        r = run_pipeline(path, language, SETTINGS, lambda f, d="": progress(f, desc=d))
    except DocumentError as error:
        return "", f"**Problem with the document:** {error}", None
    except Exception as error:
        return "", f"**Something went wrong:** {error}", None
    report_path = os.path.join(tempfile.mkdtemp(), f"quality_report_{datetime.now():%Y%m%d_%H%M%S}.txt")
    with open(report_path, "w", encoding="utf-8") as handle:
        handle.write(build_report(r))
    return r["summary"], quality.report_markdown(r["checks"]), report_path


with gr.Blocks(title="Azure AI Document Summarizer: Tester") as demo:
    gr.Markdown("# Summary quality tester\nUpload a document, see the summary and the 4 quality checks, download the report.")
    with gr.Row():
        with gr.Column():
            file = gr.File(label="Document", file_types=[".pdf", ".docx", ".txt"], type="filepath")
            language = gr.Dropdown(list(LANGUAGES), value="English", label="Summary language")
            run = gr.Button("Run tests", variant="primary")
        with gr.Column():
            summary = gr.Markdown()
            results = gr.Markdown()
            report = gr.File(label="Download report")
    run.click(test_document, [file, language], [summary, results, report])

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=int(os.getenv("TESTER_PORT", "7862")))
