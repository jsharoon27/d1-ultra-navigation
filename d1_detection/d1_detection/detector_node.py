"""Object detection on the RK3588's NPU.

Subscribes   image_raw (bgr8 or rgb8)
Publishes    detections (vision_msgs/Detection2DArray), object_ahead (std_msgs/Bool),
             detections_image (bgr8, only when publish_debug_image is true)

Needs Rockchip's runtime on the board: the `rknn_toolkit_lite2` Python package and
librknnrt.so, plus a YOLOv8 model converted to .rknn for RK3588. See docs/third_party.
"""
import time

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import Bool
from vision_msgs.msg import Detection2D, Detection2DArray, ObjectHypothesisWithPose

from d1_detection import core


class Detector(Node):
    def __init__(self):
        super().__init__("d1_detector")
        p = self.declare_parameter
        p("model_path", "")
        p("input_size", 640)
        p("confidence", 0.35)
        p("iou", 0.45)
        p("npu_cores", "0_1_2")           # "auto", "0", "1", "2", "0_1" or "0_1_2"
        p("watch_classes", ["person"])    # classes that raise object_ahead
        p("ahead_min_height", 0.45)       # box height / image height counted as "close"
        p("labels_file", "")              # one class name per line; empty = the 80 COCO names
        p("publish_debug_image", False)   # also publish the image with boxes drawn on it
        g = lambda name: self.get_parameter(name).value  # noqa: E731

        if not g("model_path"):
            raise RuntimeError("Set the model_path parameter to a YOLOv8 .rknn file")
        from rknnlite.api import RKNNLite     # imported here so the package installs anywhere
        self.rknn = RKNNLite()
        if self.rknn.load_rknn(g("model_path")) != 0:
            raise RuntimeError("Could not load model: %s" % g("model_path"))
        mask = {"auto": RKNNLite.NPU_CORE_AUTO, "0": RKNNLite.NPU_CORE_0,
                "1": RKNNLite.NPU_CORE_1, "2": RKNNLite.NPU_CORE_2,
                "0_1": RKNNLite.NPU_CORE_0_1, "0_1_2": RKNNLite.NPU_CORE_0_1_2}[g("npu_cores")]
        if self.rknn.init_runtime(core_mask=mask) != 0:
            raise RuntimeError("Could not start the NPU runtime (is librknnrt.so installed?)")

        self.size, self.conf, self.iou = g("input_size"), g("confidence"), g("iou")
        self.labels = core.load_labels(g("labels_file")) if g("labels_file") else core.COCO_CLASSES
        unknown = [n for n in g("watch_classes") if n not in self.labels]
        if unknown:
            self.get_logger().warn("watch_classes not in the model's class list: %s" % unknown)
        self.watch = {self.labels.index(n) for n in g("watch_classes") if n in self.labels}
        self.min_height = g("ahead_min_height")
        self.busy = False
        self.det_pub = self.create_publisher(Detection2DArray, "detections", 10)
        self.ahead_pub = self.create_publisher(Bool, "object_ahead", 10)
        self.debug_pub = (self.create_publisher(Image, "detections_image", qos_profile_sensor_data)
                          if g("publish_debug_image") else None)
        self.frames, self.npu_seconds, self.window_start = 0, 0.0, time.monotonic()
        self.create_subscription(Image, "image_raw", self.on_image, qos_profile_sensor_data)
        self.get_logger().info("Detector ready: %s" % g("model_path"))

    def on_image(self, msg):
        if self.busy or msg.encoding not in ("bgr8", "rgb8"):
            return
        self.busy = True
        try:
            frame = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.step)
            frame = frame[:, :msg.width * 3].reshape(msg.height, msg.width, 3)
            rgb = frame if msg.encoding == "rgb8" else cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            padded, params = core.letterbox(rgb, self.size, cv2.resize)
            started = time.monotonic()
            outputs = self.rknn.inference(inputs=[np.expand_dims(padded, 0)])
            self.npu_seconds += time.monotonic() - started
            self.frames += 1
            if outputs is None:
                self.get_logger().warn("NPU inference failed", throttle_duration_sec=5.0)
                return
            dets = core.postprocess(outputs, self.size, params, self.conf, self.iou)
        finally:
            self.busy = False

        out = Detection2DArray()
        out.header = msg.header
        for x1, y1, x2, y2, score, cls in dets:
            det = Detection2D()
            det.header = msg.header
            det.bbox.center.position.x = (x1 + x2) / 2.0
            det.bbox.center.position.y = (y1 + y2) / 2.0
            det.bbox.size_x, det.bbox.size_y = x2 - x1, y2 - y1
            hyp = ObjectHypothesisWithPose()
            hyp.hypothesis.class_id = core.label_of(cls, self.labels)
            hyp.hypothesis.score = score
            det.results.append(hyp)
            out.detections.append(det)
        self.det_pub.publish(out)
        self.ahead_pub.publish(Bool(data=core.anything_ahead(
            dets, msg.width, msg.height, self.watch, min_height_fraction=self.min_height)))

        if self.debug_pub is not None:
            bgr = frame.copy() if msg.encoding == "bgr8" else cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            core.draw(bgr, dets, self.labels, cv2)
            img = Image()
            img.header, img.height, img.width = msg.header, msg.height, msg.width
            img.encoding, img.step, img.data = "bgr8", msg.width * 3, bgr.tobytes()
            self.debug_pub.publish(img)

        elapsed = time.monotonic() - self.window_start
        if elapsed >= 10.0 and self.frames:
            self.get_logger().info("%.1f frames/s processed, NPU call %.0f ms on average" % (
                self.frames / elapsed, 1000.0 * self.npu_seconds / self.frames))
            self.frames, self.npu_seconds, self.window_start = 0, 0.0, time.monotonic()

    def destroy_node(self):
        self.rknn.release()
        super().destroy_node()


def main():
    rclpy.init()
    node = Detector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
