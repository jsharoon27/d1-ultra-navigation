"""detect_image.py with a stand-in for the model, so it runs without an NPU."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import detect_image as di  # noqa: E402


def fake_outputs(size=640):
    """Empty model outputs with one confident 'dog' (class 16) planted at the middle scale."""
    outs = []
    for grid in (size // 8, size // 16, size // 32):
        box = np.zeros((1, 64, grid, grid), dtype=np.float32)
        cls = np.zeros((1, 80, grid, grid), dtype=np.float32)
        outs += [box, cls, np.zeros((1, 1, grid, grid), dtype=np.float32)]
    box, cls = outs[3], outs[4]
    gx, gy = 20, 18                                     # cell on the 40x40 grid, stride 16
    box[0, :, gy, gx] = -20.0
    for side, bins in enumerate((3, 2, 4, 5)):           # left, top, right, bottom in cells
        box[0, side * 16 + bins, gy, gx] = 20.0
    cls[0, 16, gy, gx] = 0.9
    return outs


def test_detect_maps_back_to_the_original_image():
    image = np.zeros((360, 640, 3), dtype=np.uint8)     # 640x360: padded top and bottom by 140
    calls = []

    def infer(rgb):
        calls.append(rgb.shape)
        return fake_outputs()

    dets, seconds = di.detect(image, infer, repeat=3)
    assert calls == [(640, 640, 3)] * 3
    assert seconds >= 0.0
    assert len(dets) == 1
    x1, y1, x2, y2, score, cls = dets[0]
    assert cls == 16 and abs(score - 0.9) < 1e-6
    # cell centre (20.5, 18.5) * 16 = (328, 296) in the padded image; minus 140 rows of padding
    assert [round(v) for v in (x1, y1, x2, y2)] == [280, 124, 392, 236]


def test_main_writes_an_annotated_image(tmp_path, monkeypatch, capsys):
    src, out = str(tmp_path / "in.jpg"), str(tmp_path / "out.png")
    cv2.imwrite(src, np.zeros((360, 640, 3), dtype=np.uint8))
    monkeypatch.setattr(di, "rknn_backend",
                        lambda path, cores: ((lambda rgb: fake_outputs()), (lambda: None)))
    dets = di.main(["--model", "m.rknn", "--image", src, "--out", out, "--repeat", "2"])
    assert len(dets) == 1
    assert "dog" in capsys.readouterr().out
    assert cv2.imread(out)[124, 330].tolist() == [0, 220, 0]    # top edge of the drawn box
