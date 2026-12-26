#!/usr/bin/env python3
"""Check a tag map file before using it, and draw it from above.

    python3 scripts/check_tag_map.py tags.yaml --fx 420 --out tags_map.png

It lists every tag, reports mistakes it can detect, says how far away each tag can be used
for a given lens (--fx, in pixels, from your camera calibration), and draws the layout with
an arrow showing which way each tag faces. Compare the drawing with the room.
"""
import argparse
import math
import os
import sys

import yaml

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                "d1_tag_localization"))

from d1_tag_localization import core  # noqa: E402


def check(raw):
    """Returns (problems, warnings) as lists of text."""
    problems, warnings = [], []
    size = raw.get("tag_size")
    if not isinstance(size, (int, float)) or size <= 0:
        problems.append("tag_size is missing or not a positive number")
    elif not 0.03 <= size <= 1.0:
        warnings.append("tag_size %.3f m is unusual; it is in metres (16 cm is 0.16)" % size)
    tags = raw.get("tags") or {}
    if not tags:
        problems.append("no tags listed")
    seen = {}
    for tag_id, t in tags.items():
        name = "tag %s" % tag_id
        try:
            number = int(tag_id)
        except (TypeError, ValueError):
            problems.append("%s: the id must be a whole number" % name)
            continue
        if not 0 <= number <= 586:
            problems.append("%s: 36h11 ids run from 0 to 586" % name)
        missing = [k for k in ("x", "y", "z", "facing_yaw_deg") if not isinstance(
            (t or {}).get(k), (int, float))]
        if missing:
            problems.append("%s: missing or not a number: %s" % (name, ", ".join(missing)))
            continue
        if not 0.05 <= t["z"] <= 2.5:
            warnings.append("%s: z = %.2f m. z is the height of the tag's centre above the floor"
                            % (name, t["z"]))
        if abs(t["facing_yaw_deg"]) > 360:
            warnings.append("%s: facing_yaw_deg = %s is in degrees?" % (name, t["facing_yaw_deg"]))
        for other, o in seen.items():
            if math.dist((t["x"], t["y"], t["z"]), (o["x"], o["y"], o["z"])) < (size or 0.1):
                problems.append("%s and tag %s are in the same place" % (name, other))
        seen[tag_id] = t
    return problems, warnings


def draw(raw, out, pixels_per_metre=80):
    import cv2
    import numpy as np
    tags = raw["tags"]
    xs = [t["x"] for t in tags.values()] + [0.0]
    ys = [t["y"] for t in tags.values()] + [0.0]
    pad = 1.0
    x0, y0 = min(xs) - pad, min(ys) - pad
    w = int((max(xs) + pad - x0) * pixels_per_metre)
    h = int((max(ys) + pad - y0) * pixels_per_metre)

    def px(x, y):                       # map x to the right, map y up the picture
        return int((x - x0) * pixels_per_metre), int(h - (y - y0) * pixels_per_metre)

    img = np.full((h, w, 3), 255, dtype=np.uint8)
    for gx in range(math.ceil(x0), math.floor(x0 + w / pixels_per_metre) + 1):
        cv2.line(img, px(gx, y0), px(gx, y0 + h / pixels_per_metre), (225, 225, 225), 1)
    for gy in range(math.ceil(y0), math.floor(y0 + h / pixels_per_metre) + 1):
        cv2.line(img, px(x0, gy), px(x0 + w / pixels_per_metre, gy), (225, 225, 225), 1)
    cv2.arrowedLine(img, px(0, 0), px(0.8, 0), (0, 0, 220), 2, tipLength=0.2)      # x: red
    cv2.arrowedLine(img, px(0, 0), px(0, 0.8), (0, 160, 0), 2, tipLength=0.2)      # y: green
    cv2.putText(img, "x", px(0.85, -0.05), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 220), 1)
    cv2.putText(img, "y", px(-0.05, 0.9), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 160, 0), 1)
    for tag_id, t in tags.items():
        yaw = math.radians(t["facing_yaw_deg"])
        along = (-math.sin(yaw) * 0.15, math.cos(yaw) * 0.15)          # the tag seen edge-on
        cv2.line(img, px(t["x"] - along[0], t["y"] - along[1]),
                 px(t["x"] + along[0], t["y"] + along[1]), (0, 0, 0), 4)
        cv2.arrowedLine(img, px(t["x"], t["y"]),
                        px(t["x"] + 0.5 * math.cos(yaw), t["y"] + 0.5 * math.sin(yaw)),
                        (200, 90, 0), 2, tipLength=0.25)
        cv2.putText(img, str(tag_id), px(t["x"] + 0.12, t["y"] + 0.12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
    cv2.imwrite(out, img)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("map_file")
    ap.add_argument("--fx", type=float, default=0.0,
                    help="focal length in pixels (first number of camera_matrix)")
    ap.add_argument("--min-pixels", type=float, default=45.0, help="the node's min_tag_pixels")
    ap.add_argument("--out", default="", help="write a top-down drawing to this image file")
    args = ap.parse_args(argv)

    with open(args.map_file, encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    problems, warnings = check(raw)
    for text in problems:
        print("PROBLEM:", text)
    for text in warnings:
        print("warning:", text)
    if problems:
        return 1
    size, tags = core.load_tag_map(args.map_file)        # the loader the robot uses
    print("tag_size %.3f m, %d tags" % (size, len(tags)))
    for tag_id in sorted(tags):
        T = tags[tag_id]
        print("  tag %-3d at x %6.2f  y %6.2f  z %5.2f   faces %4.0f deg" % (
            tag_id, T[0, 3], T[1, 3], T[2, 3], math.degrees(math.atan2(T[1, 2], T[0, 2]))))
    if args.fx > 0:
        print("With fx = %.0f px, a tag is %.0f px wide at 1 m. It stays at least %.0f px wide, "
              "and so usable, out to %.2f m." % (args.fx, args.fx * size, args.min_pixels,
                                                 args.fx * size / args.min_pixels))
    if args.out:
        print("wrote", draw(raw, args.out))
    print("OK" if not warnings else "OK, with warnings")
    return 0


if __name__ == "__main__":
    sys.exit(main())
