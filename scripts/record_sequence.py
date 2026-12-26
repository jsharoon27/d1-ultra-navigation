#!/usr/bin/env python3
"""Record the robot's camera as a numbered image sequence that ORB-SLAM3 can replay. No ROS.

    python3 scripts/record_sequence.py --url rtsp://192.168.168.168:8554/test \
        --out ~/seq1 --seconds 60 --fps 15 --width 640 --height 360

Writes <out>/rgb/000000.png ... and <out>/rgb.txt in the layout of the TUM RGB-D dataset,
which ORB-SLAM3's own example program reads:

    ORB_SLAM3/Examples/Monocular/mono_tum ORB_SLAM3/Vocabulary/ORBvoc.txt D1_camera.yaml ~/seq1

Use the same width, height and fps here as in the ORB-SLAM3 settings file.
"""
import argparse
import os
import sys
import time

import cv2

HEADER = "# colour images\n# file: recorded by record_sequence.py\n# timestamp filename\n"


def record(read, out_dir, seconds, fps, width, height, now=time.time, quiet=False):
    """read() returns (ok, frame) like cv2.VideoCapture.read. Returns the number saved."""
    os.makedirs(os.path.join(out_dir, "rgb"), exist_ok=True)
    period, saved = 1.0 / fps, 0
    start = next_time = now()
    with open(os.path.join(out_dir, "rgb.txt"), "w", encoding="utf-8") as index:
        index.write(HEADER)                       # ORB-SLAM3 skips exactly three lines
        while True:
            ok, frame = read()
            stamp = now()
            if not ok or stamp - start >= seconds:
                break
            if stamp < next_time:
                continue                          # keep reading so the stream does not back up
            next_time = max(next_time + period, stamp - period)
            if frame.shape[1] != width or frame.shape[0] != height:
                frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
            name = "rgb/%06d.png" % saved
            cv2.imwrite(os.path.join(out_dir, name), frame)
            index.write("%.6f %s\n" % (stamp, name))
            saved += 1
            if not quiet and saved % 50 == 0:
                print("  %d images, %.0f s" % (saved, stamp - start))
    return saved


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--url", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.add_argument("--fps", type=float, default=15.0)
    ap.add_argument("--width", type=int, default=640)
    ap.add_argument("--height", type=int, default=360)
    args = ap.parse_args(argv)
    cap = cv2.VideoCapture(args.url)
    if not cap.isOpened():
        sys.exit("Cannot open %s" % args.url)
    try:
        saved = record(cap.read, args.out, args.seconds, args.fps, args.width, args.height)
    finally:
        cap.release()
    print("saved %d images to %s (%.1f per second)" % (saved, args.out, saved / args.seconds))


if __name__ == "__main__":
    main()
