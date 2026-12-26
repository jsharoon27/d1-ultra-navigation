#!/usr/bin/env python3
"""Find AprilTags in one picture and say where the camera, and the robot, must be. No ROS.

    python3 scripts/detect_tags.py --image shot.jpg --calibration d1_camera_calibration.yaml \
        --tag-size 0.16
    python3 scripts/detect_tags.py --image shot.jpg --calibration d1_camera_calibration.yaml \
        --map tags.yaml --camera-x 0.30 --camera-z 0.05 --out shot_tags.jpg

Use it to check the calibration and the tag map with a tape measure before running the node:
put the robot at a known spot, take a picture (calibrate_camera.py capture), and compare.
"""
import argparse
import math
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "d1_tag_localization"))
sys.path.insert(0, os.path.join(HERE, "..", "d1_camera"))

from d1_camera.core import load_calibration, scale_calibration  # noqa: E402
from d1_tag_localization import core, vision  # noqa: E402


def analyse(image_bgr, K, D, tag_size, tag_map=None, T_base_cam=None, min_pixels=45.0,
            max_range=3.0, max_angle_deg=60.0):
    """Returns (list of per-tag dicts, robot fix dict or None, found)."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY) if image_bgr.ndim == 3 else image_bgr
    found = vision.find_tags(gray, K, D, tag_size, vision.make_detector())
    rows = []
    for tag_id in sorted(found):
        f = found[tag_id]
        T, error = f["solutions"][0]
        distance, angle = core.view_quality(T)
        second = f["solutions"][1][1] if len(f["solutions"]) > 1 else float("inf")
        rows.append({"id": tag_id, "width": f["width"], "distance": distance,
                     "angle_deg": math.degrees(angle), "error": error,
                     "clear": second > 2.0 * error + 0.2,
                     "in_map": tag_map is None or tag_id in tag_map})
    fix = None
    if tag_map and T_base_cam is not None:
        fix = vision.locate(found, tag_map, tag_size, K, D, T_base_cam, None, max_range,
                            math.radians(max_angle_deg), min_pixels)
    return rows, fix, found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--image", required=True)
    ap.add_argument("--calibration", required=True, help="camera calibration YAML")
    ap.add_argument("--tag-size", type=float, default=0.0,
                    help="black square width in metres (not needed with --map)")
    ap.add_argument("--map", default="", help="tag map YAML; gives the robot's position")
    ap.add_argument("--camera-x", type=float, default=0.30)
    ap.add_argument("--camera-y", type=float, default=0.0)
    ap.add_argument("--camera-z", type=float, default=0.05)
    ap.add_argument("--camera-pitch-down-deg", type=float, default=0.0)
    ap.add_argument("--min-pixels", type=float, default=45.0)
    ap.add_argument("--out", default="", help="write the picture with tags outlined")
    args = ap.parse_args(argv)

    image = cv2.imread(args.image)
    if image is None:
        sys.exit("Could not read image: %s" % args.image)
    cal = load_calibration(args.calibration)
    h, w = image.shape[:2]
    if (cal["width"], cal["height"]) != (w, h):
        print("note: calibration is for %dx%d, picture is %dx%d; scaling the calibration"
              % (cal["width"], cal["height"], w, h))
        cal = scale_calibration(cal, w, h)
    K, D = np.array(cal["k"], dtype=float).reshape(3, 3), np.array(cal["d"], dtype=float)

    tag_map, size = None, args.tag_size
    if args.map:
        size, tag_map = core.load_tag_map(args.map)
    if size <= 0:
        sys.exit("Give --tag-size, or --map")
    T_base_cam = core.base_to_camera(args.camera_x, args.camera_y, args.camera_z,
                                     math.radians(args.camera_pitch_down_deg))
    rows, fix, found = analyse(image, K, D, size, tag_map, T_base_cam, args.min_pixels)

    print("%d tags found (fx = %.0f px, tag %.3f m)" % (len(rows), K[0, 0], size))
    for r in rows:
        notes = []
        if r["width"] < args.min_pixels:
            notes.append("too small to use (under %.0f px)" % args.min_pixels)
        if not r["clear"]:
            notes.append("left/right reading not clear on its own")
        if not r["in_map"]:
            notes.append("not in the map")
        print("  id %-3d  %4.0f px wide  %.2f m away  %2.0f deg off square  fit %.2f px  %s" % (
            r["id"], r["width"], r["distance"], r["angle_deg"], r["error"], "; ".join(notes)))
    if tag_map:
        if fix is None:
            print("robot position: no usable fix from this picture")
        else:
            T = fix["T_map_base"]
            print("robot position: x %.2f  y %.2f  heading %.0f deg   (from tag%s %s, %s)" % (
                T[0, 3], T[1, 3], math.degrees(core.yaw_of(T)), "s" if len(fix["ids"]) > 1 else "",
                ", ".join(str(i) for i in fix["ids"]), fix["method"]))
    if args.out:
        for tag_id, f in found.items():
            pts = f["corners"].astype(np.int32).reshape(-1, 1, 2)
            cv2.polylines(image, [pts], True, (0, 220, 0), 2)
            cv2.putText(image, str(tag_id), tuple(int(v) for v in f["corners"][0]),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        cv2.imwrite(args.out, image)
        print("wrote", args.out)
    return rows, fix


if __name__ == "__main__":
    main()
