from docsum.summarizer import split_into_chunks, summarize


def test_chunks_respect_limit_and_keep_all_text():
    text = "\n".join(f"Paragraph {i}. " + "word " * 40 for i in range(30))
    chunks = split_into_chunks(text, 1000)
    assert len(chunks) > 1
    assert all(len(c) <= 1000 for c in chunks)
    assert "Paragraph 29." in chunks[-1]
    assert sum(c.count("Paragraph") for c in chunks) == 30


def test_very_long_paragraph_is_cut():
    chunks = split_into_chunks("sentence one. " * 500, 1000)
    assert len(chunks) > 1 and all(len(c) <= 1000 for c in chunks)


def test_short_document_uses_one_request():
    calls = []
    def fake(system, user):
        calls.append(user)
        return "## Summary\nOK.\n\n## Key points\n- a\n- b"
    result = summarize("short text", "English", fake, single_pass_chars=1000, chunk_chars=500)
    assert result["chunks"] == 1 and len(calls) == 1


def test_long_document_is_summarized_in_parts_then_combined():
    calls = []
    def fake(system, user):
        calls.append(user)
        return "- fact" if "PART" in user else "## Summary\nOK.\n\n## Key points\n- a\n- b"
    text = "\n".join("Line %d with some words in it." % i for i in range(400))
    result = summarize(text, "Polish", fake, single_pass_chars=2000, chunk_chars=1000)
    assert result["chunks"] > 1
    assert len(calls) == result["chunks"] + 1          # one call per part + one final call
    assert "Streszczenie" in calls[-1]                  # final prompt uses Polish headings


def test_very_long_document_is_reduced_in_several_rounds():
    def fake(system, user):
        return ("- " + "fact " * 120) if "PART" in user else "## Summary\nOK.\n\n## Key points\n- a\n- b"
    text = "\n".join("Line %d with some words in it." % i for i in range(3000))
    result = summarize(text, "English", fake, single_pass_chars=3000, chunk_chars=1000)
    assert result["chunks"] > 1 and result["summary_markdown"].startswith("## Summary")
