#!/usr/bin/env python3
"""Convert an annotated catalogue copy in .docx into the Markdown feedback format.

Usage:
    docx_to_feedback_md.py IN.docx OUT.md

Reviewers working in Word mark their choice by highlighting a tick box (☐) and
write comments as highlighted or red text. Highlighted boxes become ☒ so that
parse_feedback.py reads them as votes. Red marks inside a question heading
(e.g. "[NE!]") are moved to their own line below it, so they end up in the
comment instead of altering the question text.
"""
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
RED = "FF0000"


def run_props(run):
    rpr = run.find(W + "rPr")
    if rpr is None:
        return False, False
    highlight = rpr.find(W + "highlight") is not None
    color = rpr.find(W + "color")
    return highlight, color is not None and color.get(W + "val", "").upper() == RED


def convert(path):
    root = ET.fromstring(zipfile.ZipFile(path).read("word/document.xml"))
    lines = []
    for p in root.iter(W + "p"):
        parts, red_parts = [], []
        for run in p.iter(W + "r"):
            if run.find(f".//{W}delText") is not None:  # tracked deletion
                continue
            text = "".join(t.text or "" for t in run.iter(W + "t"))
            if not text:
                continue
            highlight, red = run_props(run)
            if highlight:
                text = text.replace("☐", "☒")
            parts.append(text)
            red_parts.append(text if red else None)
        line = "".join(parts).rstrip()
        if re.match(r"^\*\*[\w.-]+(\s*⭐)?\*\*", line.strip()) and any(red_parts):
            line = "".join(t for t, r in zip(parts, red_parts) if r is None).rstrip()
            lines.append(line)
            lines.append(" ".join(r.strip() for r in red_parts if r))
            continue
        lines.append(line)
    return "\n".join(lines) + "\n"


def main():
    open(sys.argv[2], "w", encoding="utf-8").write(convert(sys.argv[1]))


if __name__ == "__main__":
    main()
