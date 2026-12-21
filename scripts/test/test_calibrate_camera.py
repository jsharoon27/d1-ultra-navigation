"""End-to-end check of calibrate_camera.py on rendered checkerboard images of a known camera."""
import os
import sys

import cv2
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import calibrate_camera as cc  # noqa: E402

W, H = 640, 360
K_TRUE = np.array([[420.0, 0, 322.0], [0, 418.0, 178.0], [0, 0, 1]])
COLS, ROWS, SQUARE = 8, 6, 0.03


def board_image(pixels_per_square=60):
    """A flat checkerboard texture with a white margin, and the metres-per-pixel scale."""
    squares_x, squares_y = COLS + 1, ROWS + 1
    img = np.full(((squares_y + 2) * pixels_per_square, (squares_x + 2) * pixels_per_square), 255, np.uint8)
    for y in range(squares_y):
        for x in range(squares_x):
            if (x + y) % 2 == 0:
                img[(y + 1) * pixels_per_square:(y + 2) * pixels_per_square,
                    (x + 1) * pixels_per_square:(x + 2) * pixels_per_square] = 0
    return img, SQUARE / pixels_per_square


def render(texture, metres_per_pixel, rvec, tvec):
    """View the board (lying in its own z=0 plane) from a camera with K_TRUE, no distortion."""
    R, _ = cv2.Rodrigues(np.array(rvec, float))
    # Texture pixel (u, v) -> board metres -> camera -> image: a homography.
    S = np.array([[metres_per_pixel, 0, -2 * SQUARE], [0, metres_per_pixel, -2 * SQUARE], [0, 0, 1]])
    Hm = K_TRUE @ np.column_stack((R[:, 0], R[:, 1], np.array(tvec, float))) @ S
    return cv2.warpPerspective(texture, Hm, (W, H), flags=cv2.INTER_LINEAR, borderValue=128)


@pytest.fixture(scope="module")
def shots(tmp_path_factory):
    folder = tmp_path_factory.mktemp("shots")
    texture, mpp = board_image()
    rng = np.random.default_rng(0)
    n = 0
    for _ in range(60):
        rvec = rng.uniform(-0.45, 0.45, 3) * [1, 1, 0.3]
        tvec = [rng.uniform(-0.28, 0.08), rng.uniform(-0.17, 0.03), rng.uniform(0.35, 0.75)]
        img = render(texture, mpp, rvec, tvec)
        if cc.find_corners(img, COLS, ROWS) is not None:
            cv2.imwrite(str(folder / ("shot_%03d.png" % n)), img)
            n += 1
    assert n >= 20, "test set-up produced too few usable views"
    return folder


def test_recovers_known_camera(shots, tmp_path):
    out = tmp_path / "cal.yaml"
    assert cc.main(["solve", "--images", str(shots), "--cols", str(COLS), "--rows", str(ROWS),
                    "--square", str(SQUARE), "--out", str(out)]) == 0
    text = out.read_text()
    data = [float(v) for v in text.split("camera_matrix:")[1].split("data: [")[1].split("]")[0].split(",")]
    assert data[0] == pytest.approx(420.0, rel=0.02)      # fx
    assert data[4] == pytest.approx(418.0, rel=0.02)      # fy
    assert data[2] == pytest.approx(322.0, abs=6)         # cx
    assert data[5] == pytest.approx(178.0, abs=6)         # cy
    assert "image_width: 640" in text and "distortion_model: plumb_bob" in text


def test_report_and_quality(shots):
    import glob
    result = cc.solve(sorted(glob.glob(str(shots / "*.png"))), COLS, ROWS, SQUARE)
    assert result["rms"] < 0.5
    assert np.abs(result["D"]).max() < 0.2                # rendered without distortion
    assert "Verdict: good" in cc.report(result)


def test_too_few_images(tmp_path):
    with pytest.raises(ValueError):
        cc.solve([], COLS, ROWS, SQUARE)
