#!/usr/bin/env python3
"""
md_to_docx.py

Convert docu/paper/draft/paper.md into a single-column Word manuscript.

Supported markdown subset: ATX headings, paragraphs, bullet and numbered lists,
pipe tables, and figure markers of the form::

    [[FIG:filename.png|Figure N. Caption text.]]

The script replaces the figure marker with a centred image and a caption.
"""

import os
import re
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

REPO = "/home/ksschkw/Projects/fyp"
SRC = os.path.join(REPO, "docu/paper/draft/paper.md")
FIG_DIR = os.path.join(REPO, "docu/paper/figures")
OUT = os.path.join(REPO, "docu/paper/draft/CongestiQ_paper.docx")


def add_paragraph(doc, text, style=None, bold=False, italic=False,
                  align=None, size=None):
    p = doc.add_paragraph(style=style)
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    if align is not None:
        p.alignment = align
    return p


def parse_table(lines, start):
    rows = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|"):
        line = lines[i].strip().strip("|")
        cells = [c.strip() for c in line.split("|")]
        if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
            rows.append(cells)
        i += 1
    return rows, i


def main():
    with open(SRC, encoding="utf-8") as f:
        text = f.read()
    lines = text.split("\n")
    doc = Document()

    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(11)
    for section in doc.sections:
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("<!--"):
            while i < len(lines) and "-->" not in lines[i]:
                i += 1
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            if level == 1:
                p = add_paragraph(doc, title, bold=True,
                                  align=WD_ALIGN_PARAGRAPH.CENTER, size=16)
            elif level == 2:
                add_paragraph(doc, title, bold=True, size=13)
            elif level == 3:
                add_paragraph(doc, title, bold=True, size=12)
            else:
                add_paragraph(doc, title, bold=True, size=11)
            i += 1
            continue
        m = re.match(r"^\[\[FIG:(.+?)\|(.+?)\]\]$", stripped)
        if m:
            fname, caption = m.group(1).strip(), m.group(2).strip()
            path = os.path.join(FIG_DIR, fname)
            if os.path.exists(path):
                doc.add_picture(path, width=Inches(6.2))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                cap = add_paragraph(doc, caption, italic=False,
                                    align=WD_ALIGN_PARAGRAPH.CENTER, size=9)
                cap.paragraph_format.space_after = Pt(10)
            else:
                add_paragraph(doc, "[missing figure: %s]" % fname, italic=True)
            i += 1
            continue
        if stripped.startswith("|"):
            rows, i = parse_table(lines, i)
            if not rows:
                continue
            ncols = max(len(r) for r in rows)
            table = doc.add_table(rows=len(rows), cols=ncols)
            table.style = "Table Grid"
            for r_idx, row in enumerate(rows):
                for c_idx in range(ncols):
                    cell = table.cell(r_idx, c_idx)
                    cell.text = row[c_idx] if c_idx < len(row) else ""
                    for p in cell.paragraphs:
                        for run in p.runs:
                            run.font.size = Pt(9)
                            if r_idx == 0:
                                run.bold = True
            doc.add_paragraph()
            continue
        if re.match(r"^[-*]\s+", stripped):
            parts = [stripped[2:].strip()]
            i += 1
            while i < len(lines):
                nxt = lines[i].strip()
                if (not nxt or nxt.startswith("#") or nxt.startswith("|") or
                        nxt.startswith("[[FIG:") or re.match(r"^[-*]\s+", nxt) or
                        re.match(r"^\d+\.\s+", nxt)):
                    break
                parts.append(nxt)
                i += 1
            p = add_paragraph(doc, " ".join(parts))
            p.paragraph_format.left_indent = Inches(0.25)
            p.paragraph_format.first_line_indent = Inches(-0.18)
            continue
        if re.match(r"^\d+\.\s+", stripped):
            parts = [stripped]
            i += 1
            while i < len(lines):
                nxt = lines[i].strip()
                if (not nxt or nxt.startswith("#") or nxt.startswith("|") or
                        nxt.startswith("[[FIG:") or re.match(r"^[-*]\s+", nxt) or
                        re.match(r"^\d+\.\s+", nxt)):
                    break
                parts.append(nxt)
                i += 1
            p = add_paragraph(doc, " ".join(parts))
            p.paragraph_format.left_indent = Inches(0.25)
            p.paragraph_format.first_line_indent = Inches(-0.22)
            continue
        # Regular paragraph: join until blank line or a structural line.
        para = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith("#") or nxt.startswith("|") or
                    nxt.startswith("[[FIG:") or re.match(r"^[-*]\s+", nxt) or
                    re.match(r"^\d+\.\s+", nxt)):
                break
            para.append(nxt)
            i += 1
        add_paragraph(doc, " ".join(para))

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
