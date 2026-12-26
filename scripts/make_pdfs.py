#!/usr/bin/env python3
"""Render the project's manuals from Markdown to PDF.

    pip install reportlab
    python3 scripts/make_pdfs.py            # writes docs/pdf/*.pdf

Handles the Markdown these manuals use: headings, paragraphs, bullet and numbered lists,
tables, fenced code, **bold**, `code` and links. It is not a general Markdown converter.
"""
import os
import re
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (ListFlowable, ListItem, Paragraph, Preformatted,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MANUALS = ["INSTALL_RK3588", "ROS2_BRIDGE", "CAMERA_NODE", "ON_ROBOT_COMPUTER", "LIDAR_NAVIGATION", "NPU_OBJECT_DETECTION", "APRILTAG_LOCALISATION", "ORBSLAM3_CAMERA", "CAMERA_CALIBRATION", "RK3588_MANUAL", "ETHERCAT_LEG_MOTOR_MANUAL"]
REPO_URL = "https://github.com/jsharoon27/d1-ultra-navigation/blob/main/docs/"

INK, MUTED, RULE, SHADE, LINK = "#1b1f24", "#57606a", "#d0d7de", "#f3f5f7", "#0b5cad"
BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=9.5, leading=13.5,
                      textColor=INK, alignment=TA_LEFT, spaceAfter=6)
STYLES = {
    1: ParagraphStyle("h1", parent=BODY, fontName="Helvetica-Bold", fontSize=19, leading=23,
                      spaceBefore=4, spaceAfter=10),
    2: ParagraphStyle("h2", parent=BODY, fontName="Helvetica-Bold", fontSize=13, leading=17,
                      spaceBefore=12, spaceAfter=5, keepWithNext=1),
    3: ParagraphStyle("h3", parent=BODY, fontName="Helvetica-Bold", fontSize=10.5, leading=14,
                      spaceBefore=8, spaceAfter=4, keepWithNext=1),
}
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.2, leading=10.6, spaceAfter=0)
HEAD = ParagraphStyle("head", parent=CELL, fontName="Helvetica-Bold")
ITEM = ParagraphStyle("item", parent=BODY, spaceAfter=2)
CODE = ParagraphStyle("code", fontName="Courier", fontSize=7.4, leading=9.4, textColor=INK,
                      backColor=colors.HexColor(SHADE), borderPadding=5, spaceBefore=2,
                      spaceAfter=9, leftIndent=5, rightIndent=5)
CODE_COLUMNS = 104


def inline(text):
    """Markdown inline markup -> reportlab paragraph markup."""
    spans = []

    def stash(markup):
        spans.append(markup)
        return "\x00%d\x00" % (len(spans) - 1)

    def esc(s):
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def link(label, url):
        if not re.match(r"[a-z]+://", url):            # relative link to another document
            url = REPO_URL + url
        return '<link href="%s" color="%s">%s</link>' % (esc(url), LINK, label)

    text = re.sub(r"`([^`]+)`", lambda m: stash('<font face="Courier" size="8.6">%s</font>'
                                                % esc(m.group(1))), text)
    text = re.sub(r"<(https?://[^>]+)>", lambda m: stash(link(esc(m.group(1)), m.group(1))), text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)",
                  lambda m: stash(link(esc(m.group(1)), m.group(2))), text)
    text = esc(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: spans[int(m.group(1))], text)


def code_block(lines):
    out = []
    for line in lines:
        while len(line) > CODE_COLUMNS:                # hard-wrap very long lines
            out.append(line[:CODE_COLUMNS])
            line = "    " + line[CODE_COLUMNS:]
        out.append(line)
    return Preformatted("\n".join(out), CODE)


def table(rows, width):
    cells = [[c.strip() for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))] for r in rows]
    cells = [r for r in cells if not all(re.fullmatch(r":?-+:?", c) for c in r)]
    n = max(len(r) for r in cells)
    cells = [r + [""] * (n - len(r)) for r in cells]
    # Column widths follow the longest content, within limits, then fill the page width.
    weight = [min(42, max(7, max(len(r[i]) for r in cells))) for i in range(n)]
    widths = [width * w / sum(weight) for w in weight]
    data = [[Paragraph(inline(c), HEAD if i == 0 else CELL) for c in row]
            for i, row in enumerate(cells)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(SHADE)),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor(RULE)),
        ("LINEABOVE", (0, 0), (-1, 0), 0.5, colors.HexColor(RULE)),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return [t, Spacer(1, 8)]


def parse(markdown, width):
    """Markdown text -> list of flowables."""
    lines = markdown.split("\n")
    story, para, i = [], [], 0
    list_items, list_kind, list_start = [], None, 1

    def flush_para():
        if para:
            story.append(Paragraph(inline(" ".join(para)), BODY))
            para.clear()

    def flush_list():
        nonlocal list_kind, list_start
        if list_items:
            story.append(ListFlowable(
                [ListItem(item, leftIndent=14) for item in list_items],
                bulletType="1" if list_kind == "ol" else "bullet", start=list_start if list_kind == "ol" else "•",
                bulletFontName="Helvetica", bulletFontSize=9, leftIndent=14))
            story.append(Spacer(1, 5))
            list_items.clear()
        list_kind = None

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("```"):
            indent = len(line) - len(line.lstrip())
            block, i = [], i + 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i][indent:] if lines[i][:indent].strip() == "" else lines[i])
                i += 1
            flush_para()
            if list_items and indent:                  # code inside a list item
                list_items[-1].append(code_block(block))
            else:
                flush_list()
                story.append(code_block(block))
        elif stripped.startswith("|"):
            flush_para(); flush_list()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i])
                i += 1
            story.extend(table(rows, width))
            continue
        elif re.match(r"#{1,3} ", stripped):
            flush_para(); flush_list()
            level = len(stripped) - len(stripped.lstrip("#"))
            story.append(Paragraph(inline(stripped[level + 1:]), STYLES[level]))
        elif re.match(r"(-|\d+\.) ", stripped):
            flush_para()
            kind = "ul" if stripped.startswith("- ") else "ol"
            if list_kind not in (None, kind):
                flush_list()
            if not list_items and kind == "ol":      # keep the source's number after a break
                list_start = int(stripped.split(".", 1)[0])
            list_kind = kind
            list_items.append([[stripped.split(" ", 1)[1]]])
        elif stripped == "":
            flush_para()
            # A blank line ends a list unless the next text is an indented continuation.
            nxt = next((l for l in lines[i + 1:] if l.strip()), "")
            if list_items and not (nxt.startswith("  ") or re.match(r"\s*(-|\d+\.) ", nxt)):
                flush_list()
        elif list_items and line.startswith("  "):
            last = list_items[-1][-1]
            if isinstance(last, list):
                last.append(stripped)                  # continuation of the item's text
            else:
                list_items[-1].append([stripped])      # text after a code block in the item
        else:
            flush_list()
            para.append(stripped)
        i += 1
    flush_para(); flush_list()

    # List items were collected as lists of text fragments; turn them into paragraphs.
    for flowable in story:
        if isinstance(flowable, ListFlowable):
            for item in flowable._flowables:
                item._flowables = [Paragraph(inline(" ".join(f)), ITEM) if isinstance(f, list) else f
                                   for f in item._flowables]
    return story


def build(name):
    source = os.path.join(ROOT, "docs", name + ".md")
    target = os.path.join(ROOT, "docs", "pdf", name + ".pdf")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(source, encoding="utf-8") as f:
        markdown = f.read()
    title = markdown.split("\n", 1)[0].lstrip("# ").strip()
    margin = 18 * mm
    doc = SimpleDocTemplate(target, pagesize=A4, leftMargin=margin, rightMargin=margin,
                            topMargin=16 * mm, bottomMargin=18 * mm, title=title,
                            author="d1-ultra-navigation", subject="AGIBOT D1 Ultra project manual")

    def footer(canvas, d):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor(MUTED))
        canvas.drawString(margin, 10 * mm, title)
        canvas.drawRightString(A4[0] - margin, 10 * mm, "Page %d" % d.page)
        canvas.restoreState()

    doc.build(parse(markdown, A4[0] - 2 * margin), onFirstPage=footer, onLaterPages=footer)
    return target


def main():
    for name in MANUALS:
        print("wrote", os.path.relpath(build(name), ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
