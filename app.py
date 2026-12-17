"""Azure AI Document Summarizer - Gradio web app (port 8000)."""
import os

import gradio as gr

from docsum import quality
from docsum.config import load_settings
from docsum.exporters import export_pdf, export_txt
from docsum.pipeline import run_pipeline
from docsum.readers import DocumentError
from docsum.summarizer import LANGUAGES

SETTINGS = load_settings()


def analyze(path, language, progress=gr.Progress()):
    if not path:
        return ("Please upload a PDF, DOCX or TXT file.", "", "", None, None)
    try:
        r = run_pipeline(path, language, SETTINGS, lambda f, d="": progress(f, desc=d))
        txt_path, pdf_path = export_txt(r["summary"], r["source_name"]), export_pdf(r["summary"], r["source_name"])
    except DocumentError as error:
        return (f"**Problem with the document:** {error}", "", "", None, None)
    except Exception as error:  # service or network problem: show it, do not crash the app
        return (f"**Something went wrong:** {error}", "", "", None, None)
    note = f"Done in {r['seconds']:.1f} s · {len(r['text']):,} characters read"
    if r["chunks"] > 1:
        note += f" · long document: summarized in {r['chunks']} parts"
    return (r["summary"], quality.report_markdown(r["checks"]), note, txt_path, pdf_path)


with gr.Blocks(title="Azure AI Document Summarizer") as demo:
    gr.Markdown("# Azure AI Document Summarizer\nUpload a PDF, DOCX or TXT file and get a short summary with key points.")
    with gr.Row():
        with gr.Column(scale=1):
            file = gr.File(label="Document", file_types=[".pdf", ".docx", ".txt"], type="filepath")
            language = gr.Dropdown(list(LANGUAGES), value="English", label="Summary language")
            run = gr.Button("Analyze document", variant="primary")
            note = gr.Markdown()
        with gr.Column(scale=2):
            summary = gr.Markdown("Results will appear here.")
            report = gr.Markdown()
            with gr.Row():
                txt_file = gr.File(label="Download TXT")
                pdf_file = gr.File(label="Download PDF")
    run.click(analyze, [file, language], [summary, report, note, txt_file, pdf_file])

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=int(os.getenv("PORT", "8000")))
