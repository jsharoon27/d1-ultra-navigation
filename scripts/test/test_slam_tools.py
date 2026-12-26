"""record_sequence.py and align_trajectory.py, without a camera or a robot."""
import math
import os
import sys
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import align_trajectory as at  # noqa: E402
import record_ros_trajectories as rrt  # noqa: E402
import record_sequence as rs  # noqa: E402


def test_record_sequence_layout(tmp_path):
    clock = {"t": 1000.0}

    def now():
        return clock["t"]

    def read():                                    # a 30-per-second camera at 1280x720
        clock["t"] += 1.0 / 30.0
        return True, np.full((720, 1280, 3), 90, dtype=np.uint8)

    out = str(tmp_path / "seq")
    saved = rs.record(read, out, seconds=4.0, fps=15.0, width=640, height=360, now=now, quiet=True)
    assert 56 <= saved <= 62                       # half of the 120 frames that arrived
    lines = open(os.path.join(out, "rgb.txt"), encoding="utf-8").read().splitlines()
    assert len(lines) == saved + 3 and all(line.startswith("#") for line in lines[:3])
    stamp, name = lines[3].split()
    assert name == "rgb/000000.png" and float(stamp) > 1000.0
    assert cv2.imread(os.path.join(out, name)).shape == (360, 640, 3)
    stamps = [float(line.split()[0]) for line in lines[3:]]
    assert np.allclose(np.diff(stamps), 1.0 / 15.0, atol=0.02)


def test_record_sequence_stops_when_the_stream_ends(tmp_path):
    frames = iter([(True, np.zeros((360, 640, 3), np.uint8))] * 3 + [(False, None)])
    assert rs.record(lambda: next(frames), str(tmp_path / "s"), 60.0, 1000.0, 640, 360,
                     quiet=True) == 3


def walk(n=400, seconds=40.0):
    """A looping walk in metres: times and positions."""
    t = np.linspace(0.0, seconds, n)
    return t, np.column_stack([2.0 * np.cos(0.3 * t) + 0.05 * t, 1.5 * np.sin(0.45 * t),
                               0.35 + 0.01 * np.sin(3.0 * t)])


def to_slam(p, scale=0.37, yaw=1.1, tilt=0.4):
    """The same path as a camera-SLAM system would report it: other units, other axes."""
    cz, sz, cx, sx = math.cos(yaw), math.sin(yaw), math.cos(tilt), math.sin(tilt)
    R = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array(
        [[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    return (R @ p.T).T / scale + np.array([4.0, -2.0, 7.0])


def test_align_recovers_scale_exactly():
    t, p = walk()
    result = at.align(t[::4], to_slam(p)[::4], t, p)
    assert result["scale"] == pytest.approx(0.37, rel=1e-6)
    assert result["rmse"] < 1e-6 and result["pairs"] == 100
    assert np.allclose(result["aligned"], p[::4], atol=1e-6)


def test_align_with_noise_and_drift_reports_the_error():
    t, p = walk()
    rng = np.random.default_rng(1)
    drifted = p + np.column_stack([0.004 * t, np.zeros_like(t), np.zeros_like(t)])   # 16 cm
    result = at.align(t, to_slam(drifted) + rng.normal(0, 0.02, p.shape), t, p)
    assert result["scale"] == pytest.approx(0.37, rel=0.05)
    assert 0.01 < result["rmse"] < 0.10


def test_search_finds_the_video_delay():
    t, p = walk(n=2000)
    slam_t = t[100:1900:10] + 0.24                 # pictures stamped 0.24 s late
    result = at.best_offset(slam_t, to_slam(p)[100:1900:10], t, p)
    assert result["offset"] == pytest.approx(-0.24, abs=0.011)
    assert result["rmse"] < 0.005
    assert at.align(slam_t, to_slam(p)[100:1900:10], t, p)["rmse"] > 5 * result["rmse"]


def test_no_overlap_and_file_round_trip(tmp_path, capsys):
    t, p = walk()
    assert at.align(t + 1000.0, to_slam(p), t, p) is None
    slam, ref, out, picture = (str(tmp_path / n) for n in ("s.txt", "r.txt", "o.txt", "p.png"))
    with open(slam, "w", encoding="utf-8") as f:
        f.write("# comment\n")
        for stamp, q in zip(t[::5], to_slam(p)[::5]):
            f.write("%.6f %.7f %.7f %.7f 0 0 0 1\n" % (stamp, q[0], q[1], q[2]))
    with open(ref, "w", encoding="utf-8") as f:
        for stamp, q in zip(t, p):
            f.write("%.6f %.6f %.6f %.6f 0 0 0 1\n" % (stamp, q[0], q[1], q[2]))
    result = at.main(["--slam", slam, "--reference", ref, "--out", out, "--plot", picture,
                      "--camera", "0", "0", "0"])           # the reference is the same point
    assert result["scale"] == pytest.approx(0.37, rel=1e-3)
    assert "metres per SLAM unit" in capsys.readouterr().out
    back_t, back_p = at.load_tum(out)
    assert np.allclose(back_p, p[::5], atol=1e-3) and cv2.imread(picture) is not None
    with pytest.raises(ValueError):
        at.load_tum(_empty(tmp_path))


def _empty(tmp_path):
    path = tmp_path / "empty.txt"
    path.write_text("# nothing\n", encoding="utf-8")
    return str(path)


def test_camera_offset_is_taken_into_account(tmp_path):
    # The body walks a circle while always facing along its path; the camera is 0.3 m ahead.
    t = np.linspace(0.0, 30.0, 300)
    heading = 0.4 * t
    body = np.column_stack([np.sin(heading), -np.cos(heading), np.full_like(t, 0.35)])
    quats = np.column_stack([np.zeros_like(t), np.zeros_like(t), np.sin(heading / 2),
                             np.cos(heading / 2)])
    camera = at.apply_lever(body, quats, (0.30, 0.0, 0.05))
    assert np.allclose(np.linalg.norm(camera[:, :2], axis=1), math.hypot(1.0, 0.30))
    assert np.allclose(camera[:, 2], 0.40)

    slam, ref = str(tmp_path / "s.txt"), str(tmp_path / "r.txt")
    with open(slam, "w", encoding="utf-8") as f:
        for stamp, q in zip(t, to_slam(camera)):
            f.write("%.6f %.7f %.7f %.7f 0 0 0 1\n" % (stamp, q[0], q[1], q[2]))
    with open(ref, "w", encoding="utf-8") as f:
        for stamp, p, q in zip(t, body, quats):
            f.write("%.6f %.6f %.6f %.6f %.8f %.8f %.8f %.8f\n" % ((stamp,) + tuple(p) + tuple(q)))
    right = at.main(["--slam", slam, "--reference", ref])
    wrong = at.main(["--slam", slam, "--reference", ref, "--camera", "0", "0", "0"])
    assert right["scale"] == pytest.approx(0.37, rel=1e-3) and right["rmse"] < 1e-3
    assert wrong["scale"] == pytest.approx(0.37 / math.hypot(1.0, 0.30), rel=1e-2)   # 4% out


def test_tum_line_keeps_nanoseconds():
    v = SimpleNamespace(x=1.0, y=2.0, z=3.0)
    q = SimpleNamespace(x=0.0, y=0.0, z=0.0, w=1.0)
    assert rrt.tum_line(1700000000, 5, v, q).split()[0] == "1700000000.000000005"
