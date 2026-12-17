import os
import pytest
from docx import Document

from docsum.config import load_settings
from docsum.exporters import export_pdf, export_txt
from docsum.readers import DocumentError, read_document

SETTINGS = load_settings()


def test_txt_utf8_and_windows1250(tmp_path):
    a = tmp_path / "a.txt"; a.write_text("Zażółć gęślą jaźń", encoding="utf-8")
    b = tmp_path / "b.txt"; b.write_bytes("Zażółć gęślą jaźń".encode("windows-1250"))
    assert read_document(str(a), SETTINGS) == read_document(str(b), SETTINGS) == "Zażółć gęślą jaźń"


def test_docx(tmp_path):
    path = tmp_path / "a.docx"
    doc = Document(); doc.add_paragraph("First paragraph."); doc.add_paragraph("Second paragraph."); doc.save(path)
    assert read_document(str(path), SETTINGS) == "First paragraph.\nSecond paragraph."


def test_unsupported_and_empty(tmp_path):
    bad = tmp_path / "a.exe"; bad.write_text("x")
    empty = tmp_path / "e.txt"; empty.write_text("   ")
    with pytest.raises(DocumentError): read_document(str(bad), SETTINGS)
    with pytest.raises(DocumentError): read_document(str(empty), SETTINGS)


def test_exports(tmp_path):
    md = "## Summary\nZażółć gęślą jaźń & <test>.\n\n## Key points\n- one\n- two"
    txt, pdf = export_txt(md, "a.txt", str(tmp_path)), export_pdf(md, "a.txt", str(tmp_path))
    assert "Key points" in open(txt, encoding="utf-8").read()
    assert open(pdf, "rb").read(4) == b"%PDF" and os.path.getsize(pdf) > 1000
