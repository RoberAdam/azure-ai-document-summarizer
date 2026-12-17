"""The whole flow in one place: read -> summarize -> check. Used by app.py and tester_app.py."""
import os
import time

from . import quality
from .azure_clients import get_openai_client
from .config import Settings
from .readers import read_document
from .summarizer import make_llm, summarize


def run_pipeline(path: str, language: str, settings: Settings, progress=lambda fraction, desc="": None) -> dict:
    started = time.time()
    progress(0.15, "Reading the document...")
    text = read_document(path, settings)
    progress(0.45, "Generating the summary...")
    client, deployment = get_openai_client(settings)
    llm = make_llm(client, deployment, settings.max_output_tokens)
    result = summarize(text, language, llm, settings.single_pass_chars, settings.chunk_chars)
    progress(0.85, "Running quality checks...")
    checks = quality.run_all(text, result["summary_markdown"])
    return {
        "source_name": os.path.basename(path),
        "text": text,
        "summary": result["summary_markdown"],
        "chunks": result["chunks"],
        "checks": checks,
        "seconds": time.time() - started,
    }
