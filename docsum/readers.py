"""Text extraction. Every reader raises a clear error instead of returning an empty string."""
import os

from .azure_clients import get_document_intelligence_client
from .config import Settings

SUPPORTED = (".pdf", ".docx", ".txt")


class DocumentError(Exception):
    """A problem with the uploaded document that the user can understand."""


def read_txt(path: str) -> str:
    for encoding in ("utf-8-sig", "windows-1250"):
        try:
            with open(path, "r", encoding=encoding) as handle:
                return handle.read().strip()
        except UnicodeDecodeError:
            continue
    raise DocumentError("Could not decode the text file (tried UTF-8 and Windows-1250).")


def read_docx(path: str) -> str:
    from docx import Document

    parts, previous_blank = [], True
    for paragraph in Document(path).paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)
            previous_blank = False
        elif not previous_blank:
            parts.append("")
            previous_blank = True
    return "\n".join(parts).strip()


def read_pdf(path: str, settings: Settings) -> str:
    """Azure AI Document Intelligence, prebuilt-read model (also works for scanned pages)."""
    client = get_document_intelligence_client(settings)
    with open(path, "rb") as handle:
        poller = client.begin_analyze_document("prebuilt-read", body=handle, content_type="application/octet-stream")
    result = poller.result()
    if not result or not result.pages:
        return ""
    lines = [line.content for page in result.pages for line in (page.lines or []) if line.content.strip()]
    return "\n".join(lines).strip()


def read_document(path: str, settings: Settings) -> str:
    if not path or not os.path.isfile(path):
        raise DocumentError("File not found.")
    extension = os.path.splitext(path)[1].lower()
    if extension not in SUPPORTED:
        raise DocumentError(f"Unsupported format '{extension}'. Use PDF, DOCX or TXT.")
    if os.path.getsize(path) > settings.max_upload_mb * 1024 * 1024:
        raise DocumentError(f"File is larger than {settings.max_upload_mb} MB.")
    if extension == ".txt":
        text = read_txt(path)
    elif extension == ".docx":
        text = read_docx(path)
    else:
        text = read_pdf(path, settings)
    if not text.strip():
        raise DocumentError("No text could be read from this document.")
    return text
