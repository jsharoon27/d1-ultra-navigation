"""Publishes the robot's built-in camera as image_raw (bgr8) and camera_info.

The camera is an H.264 RTSP stream (rtsp://<robot-ip>:8554/test). Frames are stamped with
the time they are decoded here, so they lag reality by the stream delay (typically 0.1-0.3 s).
"""
import threading

import cv2
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, Image

from d1_camera.core import (Backoff, RateLimiter, default_calibration, gstreamer_pipeline,
                            load_calibration, projection_matrix, scale_calibration)


class D1Camera(Node):
    def __init__(self):
        super().__init__("d1_camera")
        p = self.declare_parameter
        p("url", "rtsp://192.168.168.168:8554/test")
        p("backend", "gstreamer")        # "gstreamer" (low delay) or "ffmpeg"
        p("width", 640)                  # published size; the stream is resized to this
        p("height", 360)
        p("max_fps", 15.0)
        p("frame_id", "camera_optical_frame")
        p("calibration_file", "")        # YAML from ROS camera_calibration; empty = rough guess
        p("guess_hfov_deg", 90.0)
        g = lambda name: self.get_parameter(name).value  # noqa: E731

        self.url, self.backend = g("url"), g("backend")
        self.size = (g("width"), g("height"))
        self.frame_id = g("frame_id")
        self.limiter = RateLimiter(g("max_fps"))

        if g("calibration_file"):
            cal = scale_calibration(load_calibration(g("calibration_file")), *self.size)
        else:
            cal = default_calibration(*self.size, hfov_deg=g("guess_hfov_deg"))
            self.get_logger().warn(
                "No calibration_file given: publishing a GUESSED camera_info. Calibrate the "
                "camera before using SLAM or tag localisation (see docs/CAMERA_ROUTE.md).")
        self.info = CameraInfo()
        self.info.header.frame_id = self.frame_id
        self.info.width, self.info.height = self.size
        self.info.distortion_model = cal["model"]
        self.info.d = cal["d"]
        self.info.k = cal["k"]
        self.info.r = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
        self.info.p = projection_matrix(cal)

        self.image_pub = self.create_publisher(Image, "image_raw", qos_profile_sensor_data)
        self.info_pub = self.create_publisher(CameraInfo, "camera_info", qos_profile_sensor_data)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _open(self):
        if self.backend == "gstreamer":
            return cv2.VideoCapture(gstreamer_pipeline(self.url), cv2.CAP_GSTREAMER)
        cap = cv2.VideoCapture(self.url, cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

    def _run(self):
        backoff = Backoff()
        while not self._stop.is_set():
            cap = self._open()
            if not cap.isOpened():
                delay = backoff.delay()
                self.get_logger().warn("Cannot open %s, retrying in %.0f s" % (self.url, delay))
                self._stop.wait(delay)
                continue
            self.get_logger().info("Camera stream open: %s" % self.url)
            backoff.reset()
            while not self._stop.is_set():
                ok, frame = cap.read()
                if not ok:
                    self.get_logger().warn("Camera stream lost, reconnecting")
                    break
                if self.limiter.accept():
                    self._publish(frame)
            cap.release()

    def _publish(self, frame):
        if (frame.shape[1], frame.shape[0]) != self.size:
            frame = cv2.resize(frame, self.size, interpolation=cv2.INTER_AREA)
        stamp = self.get_clock().now().to_msg()
        msg = Image()
        msg.header.stamp, msg.header.frame_id = stamp, self.frame_id
        msg.height, msg.width = frame.shape[0], frame.shape[1]
        msg.encoding, msg.is_bigendian, msg.step = "bgr8", 0, frame.shape[1] * 3
        msg.data = frame.tobytes()
        self.info.header.stamp = stamp
        self.image_pub.publish(msg)
        self.info_pub.publish(self.info)

    def destroy_node(self):
        self._stop.set()
        self._thread.join(timeout=3.0)
        super().destroy_node()


def main():
    rclpy.init()
    node = D1Camera()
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
