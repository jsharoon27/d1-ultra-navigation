#!/usr/bin/env python3
"""Calibrate a camera from checkerboard images, without ROS or a screen.

Two steps, both run on any computer with python3-opencv:

  1. Collect images from the robot's stream (move the board between shots):
       calibrate_camera.py capture --url rtsp://192.168.168.168:8554/test \
           --out shots --width 640 --height 360 --count 60 --interval 1.5

  2. Calibrate from the folder:
       calibrate_camera.py solve --images shots --cols 8 --rows 6 --square 0.025 \
           --out d1_camera_calibration.yaml

--cols and --rows count INNER corners (squares minus one in each direction).
--square is the side of one square in metres, measured on the printed board.

The output file is in the format ROS's camera_calibration tool writes, so d1_camera reads it
directly (calibration_file:=...).
"""
import argparse
import glob
import os
import sys
import time

import cv2
import numpy as np


def find_corners(gray, cols, rows):
    """Checkerboard inner corners refined to sub-pixel accuracy, or None."""
    flags = cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE
    found, corners = cv2.findChessboardCorners(gray, (cols, rows), flags)
    if not found:
        return None
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
    return cv2.cornerSubPix(gray, corners, (5, 5), (-1, -1), criteria)


def board_points(cols, rows, square):
    pts = np.zeros((cols * rows, 3), np.float32)
    pts[:, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * square
    return pts


def coverage(all_corners, width, height, grid=4):
    """Fraction of a grid x grid division of the image that contains at least one corner."""
    hit = np.zeros((grid, grid), bool)
    for corners in all_corners:
        pts = corners.reshape(-1, 2)
        gx = np.clip((pts[:, 0] / width * grid).astype(int), 0, grid - 1)
        gy = np.clip((pts[:, 1] / height * grid).astype(int), 0, grid - 1)
        hit[gy, gx] = True
    return float(hit.mean())


def solve(image_paths, cols, rows, square, max_error=None):
    """Returns a dict with the calibration and quality figures."""
    obj = board_points(cols, rows, square)
    object_points, image_points, used, size = [], [], [], None
    for path in image_paths:
        gray = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
        if gray is None:
            continue
        if size is None:
            size = (gray.shape[1], gray.shape[0])
        elif size != (gray.shape[1], gray.shape[0]):
            raise ValueError("%s is %dx%d but earlier images are %dx%d: use one size"
                             % (path, gray.shape[1], gray.shape[0], size[0], size[1]))
        corners = find_corners(gray, cols, rows)
        if corners is not None:
            object_points.append(obj)
            image_points.append(corners)
            used.append(path)
    if len(used) < 10:
        raise ValueError("Board found in only %d images; at least 10 are needed, 40+ is better"
                         % len(used))

    def run(objs, imgs):
        rms, K, D, rvecs, tvecs = cv2.calibrateCamera(objs, imgs, size, None, None)
        errors = []
        for o, i, r, t in zip(objs, imgs, rvecs, tvecs):
            proj, _ = cv2.projectPoints(o, r, t, K, D)
            errors.append(float(np.sqrt(np.mean(np.sum((proj - i) ** 2, axis=2)))))
        return rms, K, D, errors

    rms, K, D, errors = run(object_points, image_points)
    dropped = []
    if max_error is not None:
        keep = [k for k, e in enumerate(errors) if e <= max_error]
        if 10 <= len(keep) < len(errors):
            dropped = [used[k] for k in range(len(used)) if k not in keep]
            object_points = [object_points[k] for k in keep]
            image_points = [image_points[k] for k in keep]
            used = [used[k] for k in keep]
            rms, K, D, errors = run(object_points, image_points)
    return {"width": size[0], "height": size[1], "K": K, "D": D.reshape(-1)[:5], "rms": float(rms),
            "per_image": list(zip(used, errors)), "dropped": dropped,
            "coverage": coverage(image_points, size[0], size[1])}


def to_ros_yaml(result, name="d1_camera"):
    K, D = result["K"], result["D"]
    fmt = lambda values: "[" + ", ".join("%.6f" % v for v in values) + "]"  # noqa: E731
    P = [K[0, 0], 0, K[0, 2], 0, 0, K[1, 1], K[1, 2], 0, 0, 0, 1, 0]
    return ("image_width: %d\nimage_height: %d\ncamera_name: %s\n"
            "camera_matrix:\n  rows: 3\n  cols: 3\n  data: %s\n"
            "distortion_model: plumb_bob\n"
            "distortion_coefficients:\n  rows: 1\n  cols: 5\n  data: %s\n"
            "rectification_matrix:\n  rows: 3\n  cols: 3\n  data: %s\n"
            "projection_matrix:\n  rows: 3\n  cols: 4\n  data: %s\n"
            % (result["width"], result["height"], name, fmt(K.reshape(-1)), fmt(D),
               fmt([1, 0, 0, 0, 1, 0, 0, 0, 1]), fmt(P)))


def report(result):
    K = result["K"]
    lines = ["Images used: %d   dropped: %d" % (len(result["per_image"]), len(result["dropped"])),
             "RMS reprojection error: %.3f px" % result["rms"],
             "Image coverage: %d%%" % round(100 * result["coverage"]),
             "fx %.1f  fy %.1f  cx %.1f  cy %.1f" % (K[0, 0], K[1, 1], K[0, 2], K[1, 2]),
             "distortion k1 k2 p1 p2 k3: " + " ".join("%.4f" % v for v in result["D"])]
    rms = result["rms"]
    lines.append("Verdict: " + ("good" if rms < 0.5 else "usable" if rms < 1.0 else
                                "poor - recalibrate with a flatter board and sharper images"))
    if result["coverage"] < 0.8:
        lines.append("Warning: the board never reached parts of the image; add shots near "
                     "the edges and corners.")
    w, h = result["width"], result["height"]
    if abs(K[0, 2] - w / 2) > 0.15 * w or abs(K[1, 2] - h / 2) > 0.15 * h:
        lines.append("Warning: the optical centre is far from the image centre; suspect the result.")
    if abs(K[0, 0] - K[1, 1]) > 0.05 * K[0, 0]:
        lines.append("Warning: fx and fy differ by more than 5%; suspect the result "
                     "(or the image was resized to a different shape).")
    worst = sorted(result["per_image"], key=lambda p: -p[1])[:3]
    lines.append("Worst images: " + ", ".join("%s (%.2f px)" % (os.path.basename(p), e)
                                              for p, e in worst))
    return "\n".join(lines)


def capture(url, out_dir, width, height, count, interval):
    os.makedirs(out_dir, exist_ok=True)
    cap = cv2.VideoCapture(url)
    if not cap.isOpened():
        raise RuntimeError("Cannot open %s" % url)
    saved, next_time = 0, time.monotonic() + interval
    print("Saving %d images, one every %.1f s. Move the board, then hold it still." % (count, interval))
    while saved < count:
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Stream ended")
        if time.monotonic() >= next_time:
            frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
            cv2.imwrite(os.path.join(out_dir, "shot_%03d.png" % saved), frame)
            saved += 1
            next_time = time.monotonic() + interval
            print("  %d / %d" % (saved, count))
    cap.release()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("capture")
    c.add_argument("--url", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--width", type=int, default=640)
    c.add_argument("--height", type=int, default=360)
    c.add_argument("--count", type=int, default=60)
    c.add_argument("--interval", type=float, default=1.5)
    s = sub.add_parser("solve")
    s.add_argument("--images", required=True, help="folder of images")
    s.add_argument("--cols", type=int, required=True, help="inner corners across")
    s.add_argument("--rows", type=int, required=True, help="inner corners down")
    s.add_argument("--square", type=float, required=True, help="square side in metres")
    s.add_argument("--out", required=True)
    s.add_argument("--max-error", type=float, default=1.5,
                   help="drop images worse than this many pixels and solve again")
    args = parser.parse_args(argv)

    if args.command == "capture":
        capture(args.url, args.out, args.width, args.height, args.count, args.interval)
        return 0
    paths = sorted(p for ext in ("png", "jpg", "jpeg", "bmp")
                   for p in glob.glob(os.path.join(args.images, "*." + ext)))
    result = solve(paths, args.cols, args.rows, args.square, args.max_error)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(to_ros_yaml(result))
    print(report(result))
    print("Wrote " + args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
