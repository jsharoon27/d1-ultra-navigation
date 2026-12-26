"""Camera helpers with no ROS imports, so they can be tested anywhere."""
import math
import sys
import time

import yaml


def gstreamer_pipeline(url, latency_ms=0, decoder="avdec_h264", transport="auto"):
    """Low-delay pipeline for the robot's H.264 RTSP stream (from AGIBOT's video guide).

    decoder: "avdec_h264" decodes on the CPU; "mppvideodec" uses the RK3588's hardware decoder
    when Rockchip's GStreamer plugin is installed. transport: "auto" (UDP, falling back to TCP),
    "tcp" or "udp"."""
    if transport not in ("auto", "tcp", "udp"):
        raise ValueError("transport must be auto, tcp or udp, got %r" % (transport,))
    protocols = "" if transport == "auto" else " protocols=%s" % transport
    return ("rtspsrc location=%s latency=%d%s ! rtph264depay ! h264parse ! %s ! "
            "videoconvert ! video/x-raw,format=BGR ! appsink sync=false drop=true max-buffers=1"
            % (url, latency_ms, protocols, decoder))


def ffmpeg_options(transport="auto"):
    """Value for OPENCV_FFMPEG_CAPTURE_OPTIONS, or None to leave OpenCV's default."""
    if transport not in ("auto", "tcp", "udp"):
        raise ValueError("transport must be auto, tcp or udp, got %r" % (transport,))
    return None if transport == "auto" else "rtsp_transport;%s" % transport


def aspect_mismatch(cal, width, height, tolerance=0.02):
    """True when width x height is a different shape from the calibrated picture, so that
    resizing stretched it and the scaled calibration no longer describes a real lens."""
    calibrated = cal["width"] / float(cal["height"])
    return abs(width / float(height) - calibrated) > tolerance * calibrated


class StreamStats:
    """Counts frames read and published, for a periodic health line and a stall warning."""

    def __init__(self, now=time.monotonic):
        self._now = now
        self._since = now()
        self._read = self._published = 0
        self._last_frame = None
        self.source_size = None

    def on_read(self, width, height):
        self._read += 1
        self._last_frame = self._now()
        self.source_size = (width, height)

    def on_publish(self):
        self._published += 1

    def age(self):
        """Seconds since the last frame arrived, or None before the first one."""
        return None if self._last_frame is None else self._now() - self._last_frame

    def report(self):
        """(stream fps, published fps) since the last call. Resets the counters."""
        now = self._now()
        elapsed = max(now - self._since, 1e-9)
        rates = (self._read / elapsed, self._published / elapsed)
        self._since, self._read, self._published = now, 0, 0
        return rates


class RateLimiter:
    """Lets at most max_fps frames per second through. max_fps <= 0 lets everything through."""

    def __init__(self, max_fps, now=time.monotonic):
        self._period = 1.0 / max_fps if max_fps > 0 else 0.0
        self._now = now
        self._next = None

    def accept(self):
        now = self._now()
        if self._next is None or now >= self._next:
            # Schedule from the ideal time so the average rate holds, unless we fell behind.
            base = self._next if self._next is not None and now - self._next < self._period else now
            self._next = base + self._period
            return True
        return False


class Backoff:
    """Reconnect delays: 1 s, 2 s, 4 s ... capped, reset after a success."""

    def __init__(self, first=1.0, cap=10.0):
        self.first, self.cap = first, cap
        self._next = first

    def delay(self):
        value, self._next = self._next, min(self.cap, self._next * 2)
        return value

    def reset(self):
        self._next = self.first


def default_calibration(width, height, hfov_deg=90.0):
    """A rough guess from the horizontal field of view. Good enough to see a picture,
    NOT good enough for SLAM or tag localisation: calibrate the camera."""
    f = (width / 2.0) / math.tan(math.radians(hfov_deg) / 2.0)
    return {"width": width, "height": height, "model": "plumb_bob", "calibrated": False,
            "k": [f, 0.0, width / 2.0, 0.0, f, height / 2.0, 0.0, 0.0, 1.0],
            "d": [0.0, 0.0, 0.0, 0.0, 0.0]}


def load_calibration(path):
    """Read the YAML written by ROS's camera_calibration tool."""
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    k = [float(v) for v in raw["camera_matrix"]["data"]]
    d = [float(v) for v in raw["distortion_coefficients"]["data"]]
    if len(k) != 9:
        raise ValueError("camera_matrix must have 9 values, got %d" % len(k))
    return {"width": int(raw["image_width"]), "height": int(raw["image_height"]),
            "model": raw.get("distortion_model", "plumb_bob"), "calibrated": True,
            "k": k, "d": d + [0.0] * (5 - len(d))}


def scale_calibration(cal, width, height):
    """Calibration for the same camera after resizing its images to width x height."""
    sx, sy = width / cal["width"], height / cal["height"]
    k = list(cal["k"])
    k[0], k[2], k[4], k[5] = k[0] * sx, k[2] * sx, k[4] * sy, k[5] * sy
    return dict(cal, width=width, height=height, k=k)


def projection_matrix(cal):
    k = cal["k"]
    return [k[0], 0.0, k[2], 0.0, 0.0, k[4], k[5], 0.0, 0.0, 0.0, 1.0, 0.0]


def to_orbslam_yaml(cal, fps, n_features=1000):
    """An ORB-SLAM3 settings file (File.version 1.0, pinhole) for this calibration."""
    k, d = cal["k"], cal["d"]
    return """%%YAML:1.0
# ORB-SLAM3 settings for the AGIBOT D1 built-in camera.
# Generated by d1_camera calib_to_orbslam%s
File.version: "1.0"
Camera.type: "PinHole"
Camera1.fx: %.6f
Camera1.fy: %.6f
Camera1.cx: %.6f
Camera1.cy: %.6f
Camera1.k1: %.6f
Camera1.k2: %.6f
Camera1.p1: %.6f
Camera1.p2: %.6f
Camera1.k3: %.6f
Camera.fps: %d
# The d1_orbslam3 node sends grayscale images, so this is ignored.
Camera.RGB: 0
Camera.width: %d
Camera.height: %d

ORBextractor.nFeatures: %d
ORBextractor.scaleFactor: 1.2
ORBextractor.nLevels: 8
ORBextractor.iniThFAST: 20
ORBextractor.minThFAST: 7

Viewer.KeyFrameSize: 0.05
Viewer.KeyFrameLineWidth: 1.0
Viewer.GraphLineWidth: 0.9
Viewer.PointSize: 2.0
Viewer.CameraSize: 0.08
Viewer.CameraLineWidth: 3.0
Viewer.ViewpointX: 0.0
Viewer.ViewpointY: -0.7
Viewer.ViewpointZ: -1.8
Viewer.ViewpointF: 500.0
""" % ("" if cal.get("calibrated") else "\n# WARNING: built from a guessed calibration. Tracking will be poor.",
       k[0], k[4], k[2], k[5], d[0], d[1], d[2], d[3], d[4], int(round(fps)),
       cal["width"], cal["height"], n_features)


def calib_to_orbslam_main(argv=None):
    """calib_to_orbslam <calibration.yaml> <width> <height> <fps> > D1_camera.yaml"""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 4:
        print(calib_to_orbslam_main.__doc__, file=sys.stderr)
        return 2
    cal = scale_calibration(load_calibration(args[0]), int(args[1]), int(args[2]))
    sys.stdout.write(to_orbslam_yaml(cal, float(args[3])))
    return 0
