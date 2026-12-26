#!/usr/bin/env python3
"""Check the robot's camera stream without ROS: size, frame rate, gaps, and one saved picture.

    python3 scripts/check_camera.py --url rtsp://192.168.168.168:8554/test --save ~/frame.png

Uses the same way of opening the stream as the d1_camera node, so a pass here means the
node's settings will work. Needs python3-opencv and python3-yaml.
"""
import argparse
import os
import sys
import time

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "d1_camera"))
from d1_camera.core import ffmpeg_options, gstreamer_pipeline  # noqa: E402


def open_stream(url, backend="gstreamer", transport="auto", decoder="avdec_h264", latency_ms=0):
    if backend == "gstreamer":
        return cv2.VideoCapture(gstreamer_pipeline(url, latency_ms, decoder, transport),
                                cv2.CAP_GSTREAMER)
    options = ffmpeg_options(transport)
    if options:
        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = options
    cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


def measure(read, seconds, now=time.monotonic):
    """read() returns (ok, frame) like cv2.VideoCapture.read. Returns a dict of results;
    "frames" is 0 if nothing arrived, and "lost" is True if the stream ended early."""
    start = now()
    times, last, lost = [], None, False
    while now() - start < seconds:
        ok, frame = read()
        if not ok:
            lost = True
            break
        times.append(now())
        last = frame
    result = {"frames": len(times), "lost": lost, "frame": last}
    if last is not None:
        result["width"], result["height"] = last.shape[1], last.shape[0]
    if len(times) >= 2:
        gaps = sorted(b - a for a, b in zip(times, times[1:]))
        result["fps"] = (len(times) - 1) / (times[-1] - times[0])
        result["median_gap"] = gaps[len(gaps) // 2]
        result["worst_gap"] = gaps[-1]
    return result


def verdict(result, min_fps=10.0, max_gap=0.5):
    """A list of plain-language problems; empty means the stream looks healthy."""
    problems = []
    if result["frames"] == 0:
        return ["No frames arrived."]
    if result["lost"]:
        problems.append("The stream ended during the test.")
    if result.get("fps", 0.0) < min_fps:
        problems.append("Frame rate is below %.0f per second." % min_fps)
    if result.get("worst_gap", 0.0) > max_gap:
        problems.append("The longest gap between frames was %.2f s; the picture freezes."
                        % result["worst_gap"])
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--url", required=True)
    ap.add_argument("--backend", choices=["gstreamer", "ffmpeg"], default="gstreamer")
    ap.add_argument("--transport", choices=["auto", "tcp", "udp"], default="auto")
    ap.add_argument("--decoder", default="avdec_h264", help="GStreamer decoder element")
    ap.add_argument("--latency-ms", type=int, default=0)
    ap.add_argument("--seconds", type=float, default=10.0)
    ap.add_argument("--save", help="write the last frame to this file")
    args = ap.parse_args(argv)

    cap = open_stream(args.url, args.backend, args.transport, args.decoder, args.latency_ms)
    if not cap.isOpened():
        print("Cannot open %s with the %s backend." % (args.url, args.backend))
        return 1
    print("Stream open. Measuring for %.0f s ..." % args.seconds)
    result = measure(cap.read, args.seconds)
    cap.release()

    if result["frames"]:
        print("size        %d x %d" % (result["width"], result["height"]))
        print("frames      %d" % result["frames"])
    if "fps" in result:
        print("frame rate  %.1f per second" % result["fps"])
        print("gaps        median %.0f ms, worst %.0f ms"
              % (1000 * result["median_gap"], 1000 * result["worst_gap"]))
    if args.save and result["frame"] is not None:
        path = os.path.expanduser(args.save)
        cv2.imwrite(path, result["frame"])
        print("saved       %s" % path)
    problems = verdict(result)
    for line in problems:
        print("PROBLEM: " + line)
    if not problems:
        print("OK: the stream looks healthy.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
