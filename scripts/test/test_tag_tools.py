"""The three AprilTag helper scripts: printing, checking a map, and reading a picture."""
import math
import os
import sys

import cv2
import numpy as np
import pytest
import yaml

if not hasattr(cv2, "aruco"):
    pytest.skip("OpenCV without the aruco module", allow_module_level=True)

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "d1_tag_localization"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "d1_tag_localization", "test"))

import check_tag_map  # noqa: E402
import detect_tags  # noqa: E402
import make_apriltags  # noqa: E402
from d1_tag_localization import core, vision  # noqa: E402
from render import render  # noqa: E402

MAP = {"tag_size": 0.16, "tags": {0: {"x": 0.0, "y": 2.0, "z": 0.4, "facing_yaw_deg": 0},
                                  1: {"x": 3.0, "y": 4.0, "z": 0.4, "facing_yaw_deg": -90}}}


def test_parse_ids():
    assert make_apriltags.parse_ids("0-3,7,10-11") == [0, 1, 2, 3, 7, 10, 11]


def test_printed_pdf_has_the_right_tag_at_the_right_size(tmp_path):
    pytest.importorskip("reportlab")
    pdfium = pytest.importorskip("pypdfium2")
    out = str(tmp_path / "tags.pdf")
    make_apriltags.make_pdf([4, 17], 0.16, out)
    pdf = pdfium.PdfDocument(out)
    assert len(pdf) == 2
    scale = 2.0                                   # rendered pixels per PDF point (1/72 inch)
    for page, tag_id in zip(pdf, (4, 17)):
        gray = np.array(page.render(scale=scale, grayscale=True).to_pil())
        corners, ids = vision.make_detector()(gray)
        assert ids is not None and ids.flatten().tolist() == [tag_id]
        c = corners[0].reshape(4, 2)
        side_mm = np.mean([np.linalg.norm(c[i] - c[(i + 1) % 4]) for i in range(4)]) / scale / 72 * 25.4
        assert side_mm == pytest.approx(160.0, abs=0.7)
    with pytest.raises(ValueError):
        make_apriltags.make_pdf([0], 0.25, out)   # does not fit on A4


def test_check_tag_map(tmp_path, capsys):
    good = tmp_path / "tags.yaml"
    good.write_text(yaml.safe_dump(MAP), encoding="utf-8")
    picture = str(tmp_path / "map.png")
    assert check_tag_map.main([str(good), "--fx", "420", "--out", picture]) == 0
    text = capsys.readouterr().out
    assert "usable, out to 1.49 m" in text and "OK" in text
    assert cv2.imread(picture) is not None

    assert check_tag_map.check({"tag_size": 16, "tags": MAP["tags"]})[1]        # centimetres
    bad = {"tag_size": 0.16, "tags": {0: {"x": 0, "y": 0, "z": 0.4},            # no facing
                                      700: {"x": 1, "y": 0, "z": 0.4, "facing_yaw_deg": 0},
                                      5: {"x": 2, "y": 2, "z": 0.4, "facing_yaw_deg": 0},
                                      6: {"x": 2, "y": 2.05, "z": 0.4, "facing_yaw_deg": 0}}}
    problems, _ = check_tag_map.check(bad)
    assert len(problems) == 3
    assert check_tag_map.check({"tags": {}})[0]


def test_detect_tags_on_a_rendered_picture(tmp_path, capsys):
    K = np.array([[420.0, 0.0, 318.0], [0.0, 420.0, 182.0], [0.0, 0.0, 1.0]])
    T_base_cam = core.base_to_camera(0.30, 0.0, 0.05)
    T_map_tag = core.wall_tag_pose(0.0, 2.0, 0.4, 0.0)
    truth = core.pose_2d(1.4, 2.3, math.radians(-170))
    truth[2, 3] = 0.35
    gray = render(0, 0.16, core.inverse(T_base_cam) @ core.inverse(truth) @ T_map_tag, K, 640, 360)
    shot, cal, tags, out = (str(tmp_path / n) for n in ("shot.png", "cal.yaml", "tags.yaml", "o.jpg"))
    cv2.imwrite(shot, gray)
    with open(cal, "w", encoding="utf-8") as f:
        yaml.safe_dump({"image_width": 640, "image_height": 360,
                        "camera_matrix": {"rows": 3, "cols": 3, "data": K.flatten().tolist()},
                        "distortion_model": "plumb_bob",
                        "distortion_coefficients": {"rows": 1, "cols": 5, "data": [0.0] * 5}}, f)
    with open(tags, "w", encoding="utf-8") as f:
        yaml.safe_dump(MAP, f)

    rows, fix = detect_tags.main(["--image", shot, "--calibration", cal, "--map", tags,
                                  "--out", out])
    assert [r["id"] for r in rows] == [0]
    assert rows[0]["distance"] == pytest.approx(1.16, abs=0.05)
    T = fix["T_map_base"]
    assert abs(T[0, 3] - 1.4) < 0.04 and abs(T[1, 3] - 2.3) < 0.04
    assert "robot position: x 1.4" in capsys.readouterr().out
    assert cv2.imread(out) is not None
