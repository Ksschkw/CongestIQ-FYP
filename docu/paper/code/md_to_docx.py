#!/usr/bin/env python3
"""
md_to_docx.py

Convert docu/paper/draft/paper.md into a single-column MECS-style Word
manuscript.

Supported markdown subset: ATX headings, paragraphs, bullet and numbered lists,
pipe tables, inline bold (**...**), inline math ($...$), display equations
([[EQ:...]]) and figure markers of the form
[[FIG:filename.png|Fig. N. Caption text.]].

Math markup supports subscripts (_), superscripts (^), and the \\min command.
"""

import os
import re

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Inches, Mm, Pt

REPO = "/home/ksschkw/Projects/fyp"
SRC = os.path.join(REPO, "docu/paper/draft/paper.md")
FIG_DIR = os.path.join(REPO, "docu/paper/figures")
OUT = os.path.join(REPO, "docu/paper/draft/CongestiQ_paper.docx")

BODY_PT = 10
TABLE_PT = 9
REF_PT = 9
FONT = "Times New Roman"


def set_run(run, size=BODY_PT, bold=False, italic=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    return run


def add_math_runs(paragraph, expr, size=BODY_PT):
    """Render a simple math expression as italic variables with sub/superscripts."""
    i = 0
    n = len(expr)
    while i < n:
        ch = expr[i]
        if ch == "\\":
            j = i + 1
            while j < n and expr[j].isalpha():
                j += 1
            cmd = expr[i + 1:j]
            word = {"min": "min", "max": "max"}.get(cmd, cmd)
            set_run(paragraph.add_run(word), size=size, italic=False)
            i = j
            continue
        if ch in "_^":
            i += 1
            if i < n and expr[i] == "{":
                depth = 1
                j = i + 1
                buf = []
                while j < n and depth > 0:
                    if expr[j] == "{":
                        depth += 1
                    elif expr[j] == "}":
                        depth -= 1
                    if depth > 0:
                        buf.append(expr[j])
                    j += 1
                script = "".join(buf)
                i = j
            elif i < n:
                script = expr[i]
                i += 1
            else:
                script = ""
            r = set_run(paragraph.add_run(script), size=size,
                        italic=len(script) <= 2 and script.isalpha())
            if ch == "_":
                r.font.subscript = True
            else:
                r.font.superscript = True
            continue
        if ch.isalpha():
            j = i
            while j < n and expr[j].isalpha():
                j += 1
            set_run(paragraph.add_run(expr[i:j]), size=size, italic=True)
            i = j
            continue
        j = i
        while j < n and not expr[j].isalpha() and expr[j] not in "_^\\":
            j += 1
        if j == i:
            j += 1
        set_run(paragraph.add_run(expr[i:j]), size=size, italic=False)
        i = j


def add_text_runs(paragraph, text, size=BODY_PT, base_bold=False):
    """Parse **bold** and $math$ spans inside a text string."""
    tokens = re.split(r"(\*\*.*?\*\*|\$[^$]+\$)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**") and len(tok) >= 4:
            set_run(paragraph.add_run(tok[2:-2]), size=size, bold=True)
        elif tok.startswith("$") and tok.endswith("$") and len(tok) >= 2:
            add_math_runs(paragraph, tok[1:-1], size=size)
        else:
            set_run(paragraph.add_run(tok), size=size, bold=base_bold)


def new_paragraph(doc, text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                  first_indent=Inches(0.25), left_indent=Inches(0),
                  space_before=0, space_after=0, size=BODY_PT,
                  base_bold=False, keep_with_next=False, line_spacing=1.0):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.first_line_indent = first_indent
    pf.left_indent = left_indent
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    pf.keep_with_next = keep_with_next
    if text:
        add_text_runs(p, text, size=size, base_bold=base_bold)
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


def detect_structural(stripped):
    return (not stripped or stripped.startswith("#") or stripped.startswith("|") or
            stripped.startswith("[[FIG:") or stripped.startswith("[[EQ:") or
            re.match(r"^[-*]\s+", stripped) or re.match(r"^\d+\.\s+", stripped))


def main():
    with open(SRC, encoding="utf-8") as f:
        lines = f.read().split("\n")

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(BODY_PT)
    for section in doc.sections:
        section.page_width = Mm(210)
        section.page_height = Mm(297)
        section.left_margin = Cm(2.0)
        section.right_margin = Cm(2.0)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)

    in_refs = False
    pending_label = None
    before_abstract = True
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue

        # headings
        m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            if level == 1:
                p = new_paragraph(doc, align=WD_ALIGN_PARAGRAPH.LEFT,
                                  first_indent=Inches(0),
                                  space_before=0, space_after=12)
                set_run(p.add_run(title), size=24, bold=True)
            elif level == 2:
                if title in ("Abstract", "Index Terms"):
                    pending_label = title
                    before_abstract = False
                else:
                    in_refs = (title == "References")
                    before_abstract = False
                    p = new_paragraph(doc, align=WD_ALIGN_PARAGRAPH.LEFT,
                                      first_indent=Inches(0),
                                      space_before=12, space_after=6,
                                      keep_with_next=True)
                    set_run(p.add_run(title), size=11, bold=True)
            elif level == 3:
                p = new_paragraph(doc, align=WD_ALIGN_PARAGRAPH.LEFT,
                                  first_indent=Inches(0),
                                  space_before=8, space_after=4,
                                  keep_with_next=True)
                set_run(p.add_run(title), size=10, italic=True)
            else:
                p = new_paragraph(doc, align=WD_ALIGN_PARAGRAPH.LEFT,
                                  first_indent=Inches(0),
                                  space_before=6, space_after=3,
                                  keep_with_next=True)
                set_run(p.add_run(title), size=10, italic=True)
            i += 1
            continue

        # display equation
        m = re.match(r"^\[\[EQ:(.+?)\]\]$", stripped)
        if m:
            p = new_paragraph(doc, align=WD_ALIGN_PARAGRAPH.CENTER,
                              first_indent=Inches(0),
                              space_before=6, space_after=6, size=11)
            add_math_runs(p, m.group(1).strip(), size=11)
            i += 1
            continue

        # figure marker
        m = re.match(r"^\[\[FIG:(.+?)\|(.+?)\]\]$", stripped)
        if m:
            fname, caption = m.group(1).strip(), m.group(2).strip()
            path = os.path.join(FIG_DIR, fname)
            if os.path.exists(path):
                pic = doc.add_paragraph()
                pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
                pic.paragraph_format.space_before = Pt(6)
                pic.paragraph_format.space_after = Pt(2)
                pic.add_run().add_picture(path, width=Inches(6.2))
                p = new_paragraph(doc, align=WD_ALIGN_PARAGRAPH.LEFT,
                                  first_indent=Inches(0), space_after=10)
                add_text_runs(p, caption, size=9)
            else:
                new_paragraph(doc, "[missing figure: %s]" % fname,
                              first_indent=Inches(0))
            i += 1
            continue

        # table
        if stripped.startswith("|"):
            rows, i = parse_table(lines, i)
            if not rows:
                continue
            ncols = max(len(r) for r in rows)
            table = doc.add_table(rows=len(rows), cols=ncols)
            table.style = "Table Grid"
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            for r_idx, row in enumerate(rows):
                for c_idx in range(ncols):
                    cell = table.cell(r_idx, c_idx)
                    cell.text = ""
                    p = cell.paragraphs[0]
                    p.paragraph_format.space_before = Pt(1)
                    p.paragraph_format.space_after = Pt(1)
                    p.paragraph_format.line_spacing = 1.0
                    txt = row[c_idx] if c_idx < len(row) else ""
                    add_text_runs(p, txt, size=TABLE_PT,
                                  base_bold=(r_idx == 0))
            new_paragraph(doc, align=WD_ALIGN_PARAGRAPH.LEFT,
                          first_indent=Inches(0), space_after=0)
            continue

        # bullet list
        if not in_refs and re.match(r"^[-*]\s+", stripped) and not stripped.startswith("**"):
            parts = [re.sub(r"^[-*]\s+", "", stripped)]
            i += 1
            while i < n:
                nxt = lines[i].strip()
                if detect_structural(nxt):
                    break
                parts.append(nxt)
                i += 1
            p = new_paragraph(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                              first_indent=Inches(-0.18),
                              left_indent=Inches(0.3), space_after=0)
            add_text_runs(p, "• " + " ".join(parts), size=BODY_PT)
            continue

        # numbered list / reference entries
        if re.match(r"^\d+\.\s+", stripped):
            parts = [stripped]
            i += 1
            while i < n:
                nxt = lines[i].strip()
                if detect_structural(nxt):
                    break
                parts.append(nxt)
                i += 1
            p = new_paragraph(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                              first_indent=Inches(-0.22),
                              left_indent=Inches(0.3), space_after=2)
            add_text_runs(p, " ".join(parts), size=BODY_PT)
            continue

        # reference entries [n]
        if in_refs and re.match(r"^\[\d+\]\s+", stripped):
            parts = [stripped]
            i += 1
            while i < n:
                nxt = lines[i].strip()
                if detect_structural(nxt) or re.match(r"^\[\d+\]\s+", nxt):
                    break
                parts.append(nxt)
                i += 1
            p = new_paragraph(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                              first_indent=Inches(-0.35),
                              left_indent=Inches(0.35),
                              space_after=3, size=REF_PT)
            add_text_runs(p, " ".join(parts), size=REF_PT)
            continue

        # regular paragraph
        parts = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if detect_structural(nxt):
                break
            parts.append(nxt)
            i += 1
        text = " ".join(parts)

        if pending_label is not None:
            p = new_paragraph(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                              first_indent=Inches(0), space_after=6)
            set_run(p.add_run(pending_label + ": "), size=BODY_PT, bold=True)
            add_text_runs(p, text, size=BODY_PT)
            pending_label = None
            continue

        if before_abstract:
            is_name = text.startswith("**") and text.endswith("**")
            p = new_paragraph(doc, align=WD_ALIGN_PARAGRAPH.LEFT,
                              first_indent=Inches(0), space_after=2,
                              size=11 if is_name else BODY_PT)
            add_text_runs(p, text, size=11 if is_name else BODY_PT)
            continue

        if re.match(r"^Table \d+\.", text):
            p = new_paragraph(doc, align=WD_ALIGN_PARAGRAPH.LEFT,
                              first_indent=Inches(0), space_before=8,
                              space_after=2, keep_with_next=True)
            add_text_runs(p, text, size=9)
            continue

        new_paragraph(doc, text)

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
