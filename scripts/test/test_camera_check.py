import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import check_camera  # noqa: E402


class FakeStream:
    """Delivers a frame every `period` seconds of a fake clock, with optional freezes."""

    def __init__(self, period, size=(1280, 720), stop_after=None, freeze_at=None, freeze=0.0):
        self.t, self.n = 0.0, 0
        self.period, self.size = period, size
        self.stop_after, self.freeze_at, self.freeze = stop_after, freeze_at, freeze

    def now(self):
        return self.t

    def read(self):
        if self.stop_after is not None and self.n >= self.stop_after:
            return False, None
        self.t += self.period + (self.freeze if self.n == self.freeze_at else 0.0)
        self.n += 1
        return True, np.zeros((self.size[1], self.size[0], 3), np.uint8)


def test_healthy_stream():
    s = FakeStream(1 / 30.0)
    r = check_camera.measure(s.read, 5.0, now=s.now)
    assert (r["width"], r["height"]) == (1280, 720)
    assert r["fps"] == pytest.approx(30.0, rel=0.01)
    assert r["worst_gap"] == pytest.approx(1 / 30.0)
    assert check_camera.verdict(r) == []


def test_freeze_and_slow_stream_are_reported():
    s = FakeStream(1 / 30.0, freeze_at=50, freeze=1.2)
    r = check_camera.measure(s.read, 5.0, now=s.now)
    assert r["worst_gap"] == pytest.approx(1.2 + 1 / 30.0)
    assert any("gap" in p for p in check_camera.verdict(r))

    s = FakeStream(0.25)
    assert any("Frame rate" in p for p in check_camera.verdict(check_camera.measure(s.read, 5.0, now=s.now)))


def test_lost_and_empty_streams():
    s = FakeStream(1 / 30.0, stop_after=20)
    r = check_camera.measure(s.read, 5.0, now=s.now)
    assert r["lost"] and r["frames"] == 20
    assert any("ended" in p for p in check_camera.verdict(r))

    s = FakeStream(1 / 30.0, stop_after=0)
    r = check_camera.measure(s.read, 5.0, now=s.now)
    assert r["frames"] == 0 and check_camera.verdict(r) == ["No frames arrived."]
