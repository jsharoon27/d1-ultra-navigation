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


def test_labels(tmp_path):
    f = tmp_path / "labels.txt"
    f.write_text("cone\n\n charger \nperson\n", encoding="utf-8")
    labels = core.load_labels(str(f))
    assert labels == ("cone", "charger", "person")
    assert core.label_of(1, labels) == "charger"
    assert core.label_of(7, labels) == "7"              # model has more classes than names
    assert core.label_of(0) == "person"                 # COCO by default
    (tmp_path / "empty.txt").write_text("\n", encoding="utf-8")
    with pytest.raises(ValueError):
        core.load_labels(str(tmp_path / "empty.txt"))


def test_draw_marks_the_box():
    cv2 = pytest.importorskip("cv2")
    image = np.zeros((120, 160, 3), dtype=np.uint8)
    core.draw(image, [(40.0, 30.0, 100.0, 90.0, 0.9, 0)], core.COCO_CLASSES, cv2)
    assert image[30, 70].tolist() == [0, 220, 0]        # top edge of the box
    assert image[60, 70].tolist() == [0, 0, 0]          # inside stays untouched


# --- cross-check against Rockchip's own reference decoder, stored in this repository -------

ZOO_DEMO = os.path.join(os.path.dirname(__file__), "..", "..", "third_party", "rknn_model_zoo",
                        "examples", "yolov8", "python", "yolov8.py")


def _reference_decoder():
    """Rockchip's post_process() and helpers, taken verbatim from their demo. Only dfl() is
    replaced, because theirs needs PyTorch; the replacement is the same softmax expectation."""
    import ast
    with open(ZOO_DEMO, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    wanted = {"filter_boxes", "nms_boxes", "box_process", "post_process"}
    body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted]
    assert {n.name for n in body} == wanted

    def dfl(position):
        n, c, h, w = position.shape
        y = position.reshape(n, 4, c // 4, h, w).astype(np.float64)
        y = np.exp(y - y.max(axis=2, keepdims=True))
        y /= y.sum(axis=2, keepdims=True)
        return (y * np.arange(c // 4).reshape(1, 1, c // 4, 1, 1)).sum(axis=2)

    space = {"np": np, "dfl": dfl, "OBJ_THRESH": 0.25, "NMS_THRESH": 0.45, "IMG_SIZE": (640, 640)}
    exec(compile(ast.Module(body=body, type_ignores=[]), ZOO_DEMO, "exec"), space)
    return space["post_process"]


@pytest.mark.parametrize("seed", [0, 1, 2, 3])
def test_matches_rockchip_reference_decoder(seed):
    if not os.path.exists(ZOO_DEMO):
        pytest.skip("rknn_model_zoo not present (sparse clone)")
    rng = np.random.default_rng(seed)
    outputs = []
    for grid in (80, 40, 20):
        box = rng.normal(0.0, 2.0, (1, 64, grid, grid)).astype(np.float32)
        cls = rng.uniform(0.0, 0.05, (1, 80, grid, grid)).astype(np.float32)
        for _ in range(12):                              # a few confident cells per scale
            cls[0, rng.integers(80), rng.integers(grid), rng.integers(grid)] = rng.uniform(0.3, 0.95)
        outputs += [box, cls, cls.sum(axis=1, keepdims=True)]

    ref_boxes, ref_classes, ref_scores = _reference_decoder()(outputs)
    params = core.letterbox_params(640, 640, 640)        # no scaling, no padding
    ours = core.postprocess(outputs, 640, params, conf=0.25, iou=0.45, max_detections=10000)

    assert ref_boxes is not None and len(ours) == len(ref_boxes) > 10
    theirs = sorted(zip(ref_scores.tolist(), ref_classes.tolist(),
                        np.clip(ref_boxes, 0, 640).tolist()), reverse=True)
    mine = sorted(((s, c, [x1, y1, x2, y2]) for x1, y1, x2, y2, s, c in ours), reverse=True)
    for (s1, c1, b1), (s2, c2, b2) in zip(mine, theirs):
        assert c1 == c2
        assert s1 == pytest.approx(s2, abs=1e-6)
        assert b1 == pytest.approx(b2, abs=1e-2)
