#!/usr/bin/env python3
"""Make a PDF of AprilTags (family 36h11) to print, one per page, at an exact size.

    python3 scripts/make_apriltags.py --ids 0-5 --size 0.16 --out tags.pdf

--size is the width of the black square in metres. Print at 100% ("actual size", no "fit to
page"), then measure the 100 mm check line and the black square with a ruler. Put the
measured square width in your tag map as tag_size.

Needs python3-opencv (with aruco) and reportlab. Run it on any computer.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                "d1_tag_localization"))

from d1_tag_localization import vision  # noqa: E402

PAPER_MM = {"a4": (210.0, 297.0), "letter": (215.9, 279.4), "a3": (297.0, 420.0)}


def parse_ids(text):
    ids = []
    for part in text.split(","):
        if "-" in part:
            first, last = part.split("-")
            ids += list(range(int(first), int(last) + 1))
        else:
            ids.append(int(part))
    return ids


def make_pdf(ids, size_m, out, paper="a4"):
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    page_w, page_h = PAPER_MM[paper]
    side = size_m * 1000.0                                   # black square, mm
    cell = side / vision.CELLS
    # The white border round the tag is just unprinted paper, so only the black square has to
    # fit inside the area a printer can reach (about 10 mm in from each edge).
    if side > min(page_w, page_h) - 20.0:
        raise ValueError("A %.0f mm tag does not fit on %s paper (largest: %.0f mm)"
                         % (side, paper, min(page_w, page_h) - 20.0))
    c = canvas.Canvas(out, pagesize=(page_w * mm, page_h * mm))
    for tag_id in ids:
        bits = vision.tag_image(tag_id, vision.CELLS)        # one pixel per cell
        left, top = (page_w - side) / 2.0, (page_h + side) / 2.0 + 10.0
        c.setFillGray(0.0)
        for row in range(vision.CELLS):
            for col in range(vision.CELLS):
                if bits[row, col] < 128:                     # tiny overlap hides hairlines
                    c.rect((left + col * cell) * mm, (top - (row + 1) * cell) * mm,
                           (cell + 0.05) * mm, (cell + 0.05) * mm, stroke=0, fill=1)
        c.setFont("Helvetica", 11)
        c.drawCentredString(page_w / 2.0 * mm, (top - side - 2 * cell - 6.0) * mm,
                            "AprilTag 36h11   id %d   black square %.0f mm   this side down"
                            % (tag_id, side))
        y = 15.0
        c.setLineWidth(0.3 * mm)
        c.line(20.0 * mm, y * mm, 120.0 * mm, y * mm)
        for x in (20.0, 120.0):
            c.line(x * mm, (y - 2.0) * mm, x * mm, (y + 2.0) * mm)
        c.setFont("Helvetica", 8)
        c.drawString(124.0 * mm, (y - 1.0) * mm, "check: this line must measure 100 mm")
        c.showPage()
    c.save()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ids", default="0-5", help='for example "0-5" or "0,3,7"')
    ap.add_argument("--size", type=float, default=0.16, help="black square width in metres")
    ap.add_argument("--out", default="apriltags.pdf")
    ap.add_argument("--paper", default="a4", choices=sorted(PAPER_MM))
    args = ap.parse_args(argv)
    ids = parse_ids(args.ids)
    make_pdf(ids, args.size, args.out, args.paper)
    print("wrote %s: %d tags, black square %.0f mm, on %s" % (args.out, len(ids),
                                                             args.size * 1000, args.paper))


if __name__ == "__main__":
    main()
