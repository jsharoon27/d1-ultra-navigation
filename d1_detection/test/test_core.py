import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from d1_detection import core  # noqa: E402

SIZE = 640


def nearest_resize(image, wh):
    w, h = wh
    ys = (np.arange(h) * image.shape[0] / h).astype(int)
    xs = (np.arange(w) * image.shape[1] / w).astype(int)
    return image[ys][:, xs]


def empty_outputs(n_classes=80, with_sum=True):
    outs = []
    for h in (80, 40, 20):
        outs.append(np.zeros((1, 64, h, h), np.float32))
        outs.append(np.zeros((1, n_classes, h, h), np.float32))
        if with_sum:
            outs.append(np.zeros((1, 1, h, h), np.float32))
    return outs


def plant(outs, scale_index, per_scale, gx, gy, dists, cls, score):
    """Put one detection in a grid cell: distances (l, t, r, b) in grid units."""
    box, scores = outs[scale_index * per_scale], outs[scale_index * per_scale + 1]
    for side, d in enumerate(dists):
        box[0, side * 16:(side + 1) * 16, gy, gx] = -20.0
        box[0, side * 16 + d, gy, gx] = 20.0         # distribution peaked on bin d
    scores[0, cls, gy, gx] = score


def test_letterbox_params():
    assert core.letterbox_params(640, 360, 640) == (1.0, 640, 360, 0, 140)
    assert core.letterbox_params(1280, 720, 640) == (0.5, 640, 360, 0, 140)
    assert core.letterbox_params(360, 640, 640) == (1.0, 360, 640, 140, 0)


def test_letterbox_image():
    img = np.full((360, 640, 3), 200, np.uint8)
    out, params = core.letterbox(img, SIZE, nearest_resize)
    assert out.shape == (640, 640, 3)
    assert out[0, 0, 0] == 114 and out[320, 320, 0] == 200 and out[139, 0, 0] == 114


def test_decodes_one_box_and_undoes_letterbox():
    outs = empty_outputs()
    # stride 16 scale (40x40), cell (20, 20): centre (328, 328), 3 cells each way = 96 px box
    plant(outs, 1, 3, 20, 20, (3, 3, 3, 3), cls=0, score=0.9)
    params = core.letterbox_params(1280, 720, SIZE)                # scale 0.5, top pad 140
    dets = core.postprocess(outs, SIZE, params)
    assert len(dets) == 1
    x1, y1, x2, y2, score, cls = dets[0]
    assert cls == 0 and score == pytest.approx(0.9)
    assert (x1, x2) == pytest.approx((560.0, 752.0), abs=0.01)     # (280, 376) / 0.5
    assert (y1, y2) == pytest.approx((280.0, 472.0), abs=0.01)     # (280-140, 376-140) / 0.5


def test_nms_merges_duplicates_but_keeps_other_classes():
    outs = empty_outputs()
    plant(outs, 1, 3, 20, 20, (3, 3, 3, 3), cls=0, score=0.9)
    plant(outs, 1, 3, 21, 20, (3, 3, 3, 3), cls=0, score=0.6)      # overlaps heavily, same class
    plant(outs, 1, 3, 21, 20, (3, 3, 3, 3), cls=0, score=0.6)
    plant(outs, 0, 3, 10, 10, (2, 2, 2, 2), cls=16, score=0.8)     # a dog elsewhere
    dets = core.postprocess(outs, SIZE, core.letterbox_params(640, 640, SIZE))
    assert [(d[5], round(d[4], 2)) for d in dets] == [(0, 0.9), (16, 0.8)]


def test_low_scores_and_no_sum_tensor():
    outs = empty_outputs(with_sum=False)
    plant(outs, 2, 2, 5, 5, (1, 1, 1, 1), cls=2, score=0.2)
    assert core.postprocess(outs, SIZE, core.letterbox_params(640, 640, SIZE)) == []
    plant(outs, 2, 2, 5, 5, (1, 1, 1, 1), cls=2, score=0.7)
    assert len(core.postprocess(outs, SIZE, core.letterbox_params(640, 640, SIZE))) == 1


def test_bad_output_count():
    with pytest.raises(ValueError):
        core.postprocess([np.zeros((1, 64, 8, 8))] * 7, SIZE, core.letterbox_params(640, 640, SIZE))


def test_nms_basic():
    boxes = np.array([[0, 0, 10, 10], [1, 1, 11, 11], [50, 50, 60, 60]], float)
    assert core.nms(boxes, np.array([0.9, 0.8, 0.7]), 0.45) == [0, 2]


def test_anything_ahead():
    person, dog = 0, 16
    near = (250, 100, 400, 350, 0.9, person)          # central, 250 of 360 px tall
    far = (300, 150, 340, 220, 0.9, person)           # central but small
    side = (0, 50, 100, 350, 0.9, person)             # tall but at the edge
    assert core.anything_ahead([near], 640, 360, {person})
    assert not core.anything_ahead([far, side], 640, 360, {person})
    assert not core.anything_ahead([near], 640, 360, {dog})
    assert len(core.COCO_CLASSES) == 80
