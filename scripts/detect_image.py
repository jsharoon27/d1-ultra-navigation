#!/usr/bin/env python3
"""Run a YOLOv8 model on one image file, without ROS. Use it to prove that a model and the
NPU runtime work before starting any nodes.

On the board (NPU):
    python3 scripts/detect_image.py --model yolov8.rknn --image bus.jpg --out result.jpg

On a PC, to check the ONNX file the .rknn was converted from (needs `pip install onnxruntime`):
    python3 scripts/detect_image.py --model yolov8n.onnx --image bus.jpg --out result.jpg

The model must be in Rockchip's rknn_model_zoo layout (see docs/NPU_OBJECT_DETECTION.md).
"""
import argparse
import os
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "d1_detection"))

from d1_detection import core  # noqa: E402

NPU_MASKS = ("auto", "0", "1", "2", "0_1", "0_1_2")


def rknn_backend(model_path, npu_cores):
    """Returns (infer, release). infer takes a size x size RGB uint8 image."""
    from rknnlite.api import RKNNLite
    rknn = RKNNLite()
    if rknn.load_rknn(model_path) != 0:
        raise RuntimeError("Could not load model: %s" % model_path)
    mask = {"auto": RKNNLite.NPU_CORE_AUTO, "0": RKNNLite.NPU_CORE_0, "1": RKNNLite.NPU_CORE_1,
            "2": RKNNLite.NPU_CORE_2, "0_1": RKNNLite.NPU_CORE_0_1,
            "0_1_2": RKNNLite.NPU_CORE_0_1_2}[npu_cores]
    if rknn.init_runtime(core_mask=mask) != 0:
        raise RuntimeError("Could not start the NPU runtime (is librknnrt.so installed?)")
    return (lambda rgb: rknn.inference(inputs=[np.expand_dims(rgb, 0)])), rknn.release


def onnx_backend(model_path):
    """The same model before conversion, on the CPU. Input is float, 0-1, channels first."""
    import onnxruntime
    session = onnxruntime.InferenceSession(model_path, providers=["CPUExecutionProvider"])
    name = session.get_inputs()[0].name

    def infer(rgb):
        blob = np.expand_dims(rgb.transpose(2, 0, 1), 0).astype(np.float32) / 255.0
        return session.run(None, {name: blob})
    return infer, (lambda: None)


def detect(image_bgr, infer, size=640, conf=0.35, iou=0.45, repeat=1):
    """Returns (detections in image pixels, average seconds per model call)."""
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    padded, params = core.letterbox(rgb, size, cv2.resize)
    outputs = infer(padded)                       # first call includes warm-up
    if outputs is None:
        raise RuntimeError("The model returned nothing")
    seconds = 0.0
    for _ in range(max(0, repeat - 1)):
        started = time.monotonic()
        outputs = infer(padded)
        seconds += time.monotonic() - started
    average = seconds / (repeat - 1) if repeat > 1 else float("nan")
    return core.postprocess(outputs, size, params, conf, iou), average


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", required=True, help=".rknn (board) or .onnx (PC) model file")
    ap.add_argument("--image", required=True)
    ap.add_argument("--out", default="", help="write the image with boxes drawn to this file")
    ap.add_argument("--labels", default="", help="class names, one per line (default: COCO)")
    ap.add_argument("--size", type=int, default=640, help="model input size")
    ap.add_argument("--conf", type=float, default=0.35)
    ap.add_argument("--iou", type=float, default=0.45)
    ap.add_argument("--npu-cores", default="0_1_2", choices=NPU_MASKS)
    ap.add_argument("--repeat", type=int, default=20, help="model calls to time")
    args = ap.parse_args(argv)

    image = cv2.imread(args.image)
    if image is None:
        sys.exit("Could not read image: %s" % args.image)
    labels = core.load_labels(args.labels) if args.labels else core.COCO_CLASSES
    if args.model.endswith(".onnx"):
        infer, release = onnx_backend(args.model)
    else:
        infer, release = rknn_backend(args.model, args.npu_cores)
    try:
        dets, seconds = detect(image, infer, args.size, args.conf, args.iou, args.repeat)
    finally:
        release()

    print("%d detections" % len(dets))
    for x1, y1, x2, y2, score, cls in dets:
        print("  %-16s %.2f   box %4d %4d %4d %4d" % (core.label_of(cls, labels), score,
                                                      x1, y1, x2, y2))
    if args.repeat > 1:
        print("model call: %.1f ms on average over %d runs (%.0f per second), "
              "excluding image preparation and decoding" % (
                  seconds * 1000, args.repeat - 1, 1.0 / seconds if seconds > 0 else 0))
    if args.out:
        cv2.imwrite(args.out, core.draw(image, dets, labels, cv2))
        print("wrote", args.out)
    return dets


if __name__ == "__main__":
    main()
