import os
import sys

import pytest
import yaml

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from d1_camera import core  # noqa: E402

CALIB = """
image_width: 1280
image_height: 720
camera_matrix: {rows: 3, cols: 3, data: [800.0, 0.0, 640.0, 0.0, 810.0, 360.0, 0.0, 0.0, 1.0]}
distortion_model: plumb_bob
distortion_coefficients: {rows: 1, cols: 5, data: [-0.3, 0.1, 0.001, -0.002, 0.0]}
"""


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


def test_rate_limiter_holds_average_rate():
    clock = Clock()
    lim = core.RateLimiter(10.0, now=clock)
    passed = 0
    for i in range(300):                 # 30 fps input for 10 s
        clock.t = i / 30.0
        passed += lim.accept()
    assert 98 <= passed <= 102


def test_rate_limiter_unlimited_and_recovers_after_gap():
    assert all(core.RateLimiter(0).accept() for _ in range(5))
    clock = Clock()
    lim = core.RateLimiter(10.0, now=clock)
    assert lim.accept()
    clock.t = 5.0
    assert lim.accept()
    clock.t = 5.01
    assert not lim.accept()              # no burst to catch up


def test_backoff():
    b = core.Backoff()
    assert [b.delay() for _ in range(6)] == [1.0, 2.0, 4.0, 8.0, 10.0, 10.0]
    b.reset()
    assert b.delay() == 1.0


def test_calibration_load_and_scale(tmp_path):
    f = tmp_path / "cal.yaml"
    f.write_text(CALIB)
    cal = core.load_calibration(str(f))
    assert cal["calibrated"] and cal["width"] == 1280
    half = core.scale_calibration(cal, 640, 360)
    assert half["k"][0] == 400.0 and half["k"][2] == 320.0
    assert half["k"][4] == 405.0 and half["k"][5] == 180.0
    assert cal["k"][0] == 800.0          # original untouched
    assert core.projection_matrix(half)[:4] == [400.0, 0.0, 320.0, 0.0]


def test_default_calibration_is_marked_uncalibrated():
    cal = core.default_calibration(640, 360, hfov_deg=90.0)
    assert not cal["calibrated"]
    assert cal["k"][0] == pytest.approx(320.0)


def test_orbslam_yaml(tmp_path, capsys):
    f = tmp_path / "cal.yaml"
    f.write_text(CALIB)
    assert core.calib_to_orbslam_main([str(f), "640", "360", "15"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("%YAML:1.0")
    data = yaml.safe_load(out.split("\n", 1)[1])
    assert data["Camera1.fx"] == 400.0 and data["Camera.width"] == 640
    assert data["Camera1.k1"] == -0.3 and data["Camera.fps"] == 15
    assert "WARNING" not in out
    assert "WARNING" in core.to_orbslam_yaml(core.default_calibration(640, 360), 15)
    assert core.calib_to_orbslam_main([]) == 2


def test_pipeline_mentions_url():
    assert "rtsp://x/y" in core.gstreamer_pipeline("rtsp://x/y")
