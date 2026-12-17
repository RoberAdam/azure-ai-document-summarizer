"""Automatic quality checks for a generated summary (4 checks, 10 points each).

Important: these checks look at FORM and at numbers that do not occur in the source.
They cannot prove that a summary is true. A manual comparison with the original is still needed.
"""
import re
from collections import Counter
from dataclasses import dataclass
from typing import List

CAPITALIZED = r"\b[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+\b"
DATE = r"\d{4}-\d{2}-\d{2}|\d{2}\.\d{2}\.\d{4}"
NUMBER = r"\d+(?:[.,]\d+)?"


@dataclass
class CheckResult:
    name: str
    score: int
    max_score: int
    notes: List[str]


def _body(summary_markdown: str) -> str:
    """Summary text without the '## heading' lines."""
    return "\n".join(l for l in summary_markdown.splitlines() if not l.strip().startswith("##")).strip()


def check_length(original: str, summary: str) -> CheckResult:
    ratio = len(_body(summary)) / max(len(original), 1) * 100
    if 5 <= ratio <= 40:
        score, note = 10, "Length is in the target range (5-40% of the original)."
    elif ratio < 5:
        score, note = 6, "Summary is very short compared with the original."
    elif ratio > 60:
        score, note = 4, "Summary is almost as long as the original."
    else:
        score, note = 8, "Summary is a bit long."
    return CheckResult("Length", score, 10, [f"Ratio: {ratio:.1f}%", note])


def check_repetition(summary: str) -> CheckResult:
    words = re.findall(r"\w+", _body(summary).lower())
    repeated = {w: c for w, c in Counter(w for w in words if len(w) > 3).items() if c > 3}
    if not repeated:
        return CheckResult("Repetition", 10, 10, ["No word is repeated more than 3 times."])
    score = 7 if len(repeated) <= 2 else 4
    return CheckResult("Repetition", score, 10, [f"Repeated: {', '.join(sorted(repeated))}"])


def check_key_info(original: str, summary: str) -> CheckResult:
    score, notes = 10, []
    if re.findall(DATE, original) and not re.findall(DATE, summary):
        score -= 3
        notes.append("The source has dates, the summary has none.")
    if re.findall(CAPITALIZED, original) and not re.findall(CAPITALIZED, summary):
        score -= 2
        notes.append("No proper names in the summary.")
    sentences = [s for s in re.split(r"[.!?]\s", _body(summary)) if s.strip()]
    if len(sentences) < 2:
        score -= 3
        notes.append("Fewer than 2 sentences.")
    return CheckResult("Key information", score, 10, notes or ["Dates, names and sentence count look fine."])


def _normalize(number: str) -> str:
    n = number.replace(",", ".")
    return n.rstrip("0").rstrip(".") if "." in n else n


def check_numbers_in_source(original: str, summary: str) -> CheckResult:
    source = {_normalize(n) for n in re.findall(NUMBER, original)}
    unsupported = sorted({n for n in re.findall(NUMBER, _body(summary)) if _normalize(n) not in source})
    if not unsupported:
        return CheckResult("Numbers found in source", 10, 10, ["Every number in the summary also occurs in the source."])
    return CheckResult(
        "Numbers found in source", max(0, 10 - 4 * len(unsupported)), 10,
        [f"Not in the source: {', '.join(unsupported)}",
         "Check these by hand (possible invented or recalculated values)."],
    )


def run_all(original: str, summary: str) -> List[CheckResult]:
    return [
        check_length(original, summary),
        check_repetition(summary),
        check_key_info(original, summary),
        check_numbers_in_source(original, summary),
    ]


def report_markdown(results: List[CheckResult]) -> str:
    total, maximum = sum(r.score for r in results), sum(r.max_score for r in results)
    lines = [f"### Quality checks: {total}/{maximum} ({total / maximum * 100:.0f}%)", ""]
    for r in results:
        lines.append(f"- **{r.name}: {r.score}/{r.max_score}**. " + " ".join(r.notes))
    lines += ["", "_These checks test form and numbers, not truth. Compare with the original._"]
    return "\n".join(lines)
