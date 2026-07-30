#!/usr/bin/env python3
"""检查疑似缩写是否在首次出现时给出全称。"""

from pathlib import Path
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


ABBR_RE = re.compile(r"\b[A-Z][A-Z0-9-]{1,}\b")
FULL_FORM_RE = re.compile(r"([A-Za-z][A-Za-z0-9,\-\s]{3,}?)\s*\(([A-Z][A-Z0-9-]{1,})\)")
IGNORED = {
    "IEEE",
    "ACM",
    "SCI",
    "PDF",
    "PNG",
    "EPS",
    "TIFF",
    "CPU",
    "GPU",
    "MATLAB",
}


def strip_latex_commands(text: str) -> str:
    text = re.sub(r"\\cite[t|p]?\{[^}]*\}", " ", text)
    text = re.sub(r"\\ref\{[^}]*\}", " ", text)
    text = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?(?:\{[^}]*\})?", " ", text)
    return text


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: check_abbreviations.py <tex-or-md-file> [more files...]")
        return 2

    text_parts = []
    for raw_path in sys.argv[1:]:
        path = Path(raw_path)
        if not path.exists():
            raise FileNotFoundError(path)
        text_parts.append(path.read_text(encoding="utf-8-sig"))

    text = strip_latex_commands("\n".join(text_parts))
    defined = {match.group(2) for match in FULL_FORM_RE.finditer(text)}
    seen = set()
    warnings = []

    for match in ABBR_RE.finditer(text):
        abbr = match.group(0)
        if abbr in IGNORED or abbr.isdigit():
            continue
        if abbr in seen:
            continue
        seen.add(abbr)
        if abbr not in defined:
            start = max(0, match.start() - 70)
            end = min(len(text), match.end() + 70)
            context = re.sub(r"\s+", " ", text[start:end]).strip()
            warnings.append((abbr, context))

    if not warnings:
        print("OK: no obvious first-use abbreviation issues found")
        return 0

    print("Potential first-use abbreviation issues:")
    for abbr, context in warnings:
        print(f"- {abbr}: {context}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
