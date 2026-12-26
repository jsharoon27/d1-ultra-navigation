"""YOLOv8 pre- and post-processing for RKNN models. numpy only.

Written for models exported the way Rockchip's rknn_model_zoo does it: for each of the three
detection scales the model returns a box tensor (1, 64, H, W) holding four 16-bin distance
distributions, a class score tensor (1, classes, H, W) already passed through sigmoid, and
optionally a score-sum tensor (1, 1, H, W).
"""
import numpy as np

COCO_CLASSES = (
    "person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck", "boat",
    "traffic light", "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat",
    "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "backpack",
    "umbrella", "handbag", "tie", "suitcase", "frisbee", "skis", "snowboard", "sports ball",
    "kite", "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket",
    "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple",
    "sandwich", "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair",
    "couch", "potted plant", "bed", "dining table", "toilet", "tv", "laptop", "mouse",
    "remote", "keyboard", "cell phone", "microwave", "oven", "toaster", "sink",
    "refrigerator", "book", "clock", "vase", "scissors", "teddy bear", "hair drier",
    "toothbrush")


def load_labels(path):
    """Class names from a text file, one per line, in the model's class order."""
    with open(path, encoding="utf-8") as f:
        names = tuple(line.strip() for line in f if line.strip())
    if not names:
        raise ValueError("No class names in %s" % path)
    return names


def label_of(cls, labels=COCO_CLASSES):
    """Name of class index `cls`, or the number as text if the list is too short."""
    return labels[cls] if 0 <= cls < len(labels) else str(cls)


def draw(image, detections, labels, cv2):
    """Draw boxes and names on a BGR image in place. `cv2` is the OpenCV module."""
    for x1, y1, x2, y2, score, cls in detections:
        a, b = (int(x1), int(y1)), (int(x2), int(y2))
        cv2.rectangle(image, a, b, (0, 220, 0), 2)
        cv2.putText(image, "%s %.2f" % (label_of(cls, labels), score), (a[0], max(12, a[1] - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 220, 0), 1, cv2.LINE_AA)
    return image


def letterbox_params(width, height, size):
    """How to fit a width x height image into a size x size square without distortion.
    Returns (scale, new_width, new_height, pad_left, pad_top)."""
    scale = min(size / width, size / height)
    new_w, new_h = int(round(width * scale)), int(round(height * scale))
    return scale, new_w, new_h, (size - new_w) // 2, (size - new_h) // 2


def letterbox(image, size, resize, fill=114):
    """Resize and pad an HxWx3 image to size x size. `resize(image, (w, h))` does the
    resizing (pass cv2.resize). Returns (padded image, params)."""
    params = letterbox_params(image.shape[1], image.shape[0], size)
    _, new_w, new_h, left, top = params
    out = np.full((size, size, 3), fill, dtype=np.uint8)
    out[top:top + new_h, left:left + new_w] = resize(image, (new_w, new_h))
    return out, params


def _decode_boxes(box, size):
    """(1, 4*bins, H, W) distance distributions -> (H*W, 4) boxes x1, y1, x2, y2 in pixels."""
    _, channels, h, w = box.shape
    bins = channels // 4
    logits = box.reshape(4, bins, h, w).astype(np.float32)
    logits -= logits.max(axis=1, keepdims=True)
    prob = np.exp(logits)
    prob /= prob.sum(axis=1, keepdims=True)
    dist = (prob * np.arange(bins, dtype=np.float32).reshape(1, bins, 1, 1)).sum(axis=1)
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32) + 0.5,
                         np.arange(h, dtype=np.float32) + 0.5)
    stride = size / h
    boxes = np.stack([gx - dist[0], gy - dist[1], gx + dist[2], gy + dist[3]], axis=-1) * stride
    return boxes.reshape(-1, 4)


def nms(boxes, scores, iou_threshold):
    """Indices of the boxes to keep, best first."""
    order = np.argsort(-scores)
    area = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
    keep = []
    while order.size:
        i = order[0]
        keep.append(int(i))
        rest = order[1:]
        w = np.maximum(0.0, np.minimum(boxes[i, 2], boxes[rest, 2]) - np.maximum(boxes[i, 0], boxes[rest, 0]))
        h = np.maximum(0.0, np.minimum(boxes[i, 3], boxes[rest, 3]) - np.maximum(boxes[i, 1], boxes[rest, 1]))
        inter = w * h
        iou = inter / (area[i] + area[rest] - inter + 1e-9)
        order = rest[iou <= iou_threshold]
    return keep


def postprocess(outputs, size, params, conf=0.35, iou=0.45, max_detections=50):
    """Model outputs -> list of (x1, y1, x2, y2, score, class index) in original image pixels."""
    # Three tensors per scale if the model also returns a one-channel score-sum, else two.
    has_sum = len(outputs) >= 3 and np.asarray(outputs[2]).shape[1] == 1
    per_scale = 3 if has_sum else 2
    if not outputs or len(outputs) % per_scale != 0:
        raise ValueError("Unexpected number of model outputs: %d" % len(outputs))
    boxes, scores, classes = [], [], []
    for i in range(0, len(outputs), per_scale):
        box, cls = np.asarray(outputs[i]), np.asarray(outputs[i + 1])
        n_classes = cls.shape[1]
        cls = cls.reshape(n_classes, -1).T                    # (H*W, classes)
        best = cls.argmax(axis=1)
        best_score = cls[np.arange(cls.shape[0]), best]
        mask = best_score >= conf
        if mask.any():
            boxes.append(_decode_boxes(box, size)[mask])
            scores.append(best_score[mask])
            classes.append(best[mask])
    if not boxes:
        return []
    boxes, scores, classes = np.concatenate(boxes), np.concatenate(scores), np.concatenate(classes)

    keep = []
    for c in np.unique(classes):
        idx = np.nonzero(classes == c)[0]
        keep += [int(idx[k]) for k in nms(boxes[idx], scores[idx], iou)]
    keep.sort(key=lambda k: -scores[k])

    scale, new_w, new_h, left, top = params
    width, height = new_w / scale, new_h / scale
    result = []
    for k in keep[:max_detections]:
        x1, y1, x2, y2 = boxes[k]
        result.append((float(np.clip((x1 - left) / scale, 0, width)),
                       float(np.clip((y1 - top) / scale, 0, height)),
                       float(np.clip((x2 - left) / scale, 0, width)),
                       float(np.clip((y2 - top) / scale, 0, height)),
                       float(scores[k]), int(classes[k])))
    return result


def anything_ahead(detections, image_width, image_height, watch, centre_fraction=0.5,
                   min_height_fraction=0.45):
    """True if a watched class fills much of the middle of the view, i.e. is close and ahead.

    This is a coarse cue from box size, not a distance measurement.
    """
    lo = image_width * (0.5 - centre_fraction / 2.0)
    hi = image_width * (0.5 + centre_fraction / 2.0)
    for x1, y1, x2, y2, _score, cls in detections:
        if cls in watch and x2 > lo and x1 < hi and (y2 - y1) >= min_height_fraction * image_height:
            return True
    return False
