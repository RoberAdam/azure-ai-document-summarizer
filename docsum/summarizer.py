"""Prompting and long-document handling (map-reduce chunking).

`llm` is any function (system_prompt, user_prompt) -> text, so the logic can be tested without Azure.
"""
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, List

LLM = Callable[[str, str], str]

LANGUAGES = {
    "English": {"summary": "Summary", "points": "Key points", "name": "English"},
    "Polish": {"summary": "Streszczenie", "points": "Kluczowe punkty", "name": "Polish"},
}

SYSTEM_PROMPT = (
    "You are a precise document analysis assistant. Use only facts that are in the text. "
    "Never invent numbers, dates or names. Answer in {language}."
)

FINAL_PROMPT = """Analyse the document text below.

INSTRUCTIONS:
1. Read the whole text carefully.
2. Write a short summary (1-3 sentences).
3. List the 2-5 most important points.
4. Include numbers, dates and names that appear in the text; copy them exactly.
5. If the text is unclear or contradicts itself, say so in one key point.
6. Write in {language}.

ANSWER FORMAT:
## {summary_heading}
[your summary]

## {points_heading}
- [point 1]
- [point 2]

TEXT:
{text}
"""

PARTIAL_PROMPT = """This is PART {index} of {total} of a long document. List the facts that matter for a
summary of the whole document: names, numbers, dates, decisions. Use short bullet points and copy
numbers exactly. Do not write a summary. Answer in {language}.

TEXT:
{text}
"""


def split_into_chunks(text: str, max_chars: int) -> List[str]:
    """Split on paragraph boundaries; very long paragraphs are cut at sentence or space boundaries."""
    if max_chars < 200:
        raise ValueError("max_chars is too small")
    pieces: List[str] = []
    for paragraph in text.split("\n"):
        while len(paragraph) > max_chars:
            cut = max(paragraph.rfind(". ", 0, max_chars), paragraph.rfind(" ", 0, max_chars))
            cut = cut + 1 if cut > 0 else max_chars
            pieces.append(paragraph[:cut])
            paragraph = paragraph[cut:].lstrip()
        pieces.append(paragraph)
    chunks, current = [], ""
    for piece in pieces:
        if current and len(current) + len(piece) + 1 > max_chars:
            chunks.append(current.strip())
            current = ""
        current += piece + "\n"
    if current.strip():
        chunks.append(current.strip())
    return chunks


def _reduce_to_notes(text: str, system: str, language: str, llm: LLM, chunk_chars: int, workers: int):
    """One map step: split the text, extract facts from every part (parts run in parallel)."""
    parts = split_into_chunks(text, chunk_chars)
    prompts = [PARTIAL_PROMPT.format(index=i, total=len(parts), text=p, language=language) for i, p in enumerate(parts, 1)]
    with ThreadPoolExecutor(max_workers=max(1, min(workers, len(parts)))) as pool:
        notes = list(pool.map(lambda prompt: llm(system, prompt), prompts))
    return "\n\n".join(f"[Part {i}]\n{n}" for i, n in enumerate(notes, 1)), len(parts)


def summarize(text: str, language: str, llm: LLM, single_pass_chars: int, chunk_chars: int,
              workers: int = 4, max_rounds: int = 3) -> dict:
    """Return {"summary_markdown": str, "chunks": int}.

    Short text: one request. Long text: extract facts from every part, and if the collected facts are
    still too long repeat the step (up to max_rounds), then write the final summary from the facts.
    """
    lang = LANGUAGES[language]
    system = SYSTEM_PROMPT.format(language=lang["name"])
    material, chunks, rounds = text, 1, 0
    while len(material) > single_pass_chars and rounds < max_rounds:
        material, parts = _reduce_to_notes(material, system, lang["name"], llm, chunk_chars, workers)
        chunks = max(chunks, parts) if rounds else parts
        rounds += 1
    prompt = FINAL_PROMPT.format(
        language=lang["name"], summary_heading=lang["summary"], points_heading=lang["points"], text=material
    )
    return {"summary_markdown": llm(system, prompt).strip(), "chunks": chunks}


def make_llm(client, deployment: str, max_output_tokens: int) -> LLM:
    def call(system: str, user: str) -> str:
        response = client.chat.completions.create(
            model=deployment,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            max_completion_tokens=max_output_tokens,
        )
        return response.choices[0].message.content or ""

    return call
