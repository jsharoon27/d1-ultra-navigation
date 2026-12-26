"""Publishes the robot's built-in camera as image_raw (bgr8) and camera_info.

The camera is an H.264 RTSP stream (rtsp://<robot-ip>:8554/test). Frames are stamped with
the time they are decoded here, so they lag reality by the stream delay (typically 0.1-0.3 s).
"""
import os
import threading

import cv2
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, CompressedImage, Image

from d1_camera.core import (Backoff, RateLimiter, StreamStats, aspect_mismatch,
                            default_calibration, ffmpeg_options, gstreamer_pipeline,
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
        p("transport", "auto")           # "auto", "tcp" (steadier over Wi-Fi) or "udp"
        p("gstreamer_decoder", "avdec_h264")  # "mppvideodec" = RK3588 hardware decoding
        p("latency_ms", 0)               # GStreamer jitter buffer; raise if the picture breaks up
        p("publish_compressed", False)   # also publish image_raw/compressed (JPEG)
        p("jpeg_quality", 80)
        p("stall_timeout", 5.0)          # warn when no frame has arrived for this long
        g = lambda name: self.get_parameter(name).value  # noqa: E731

        self.url, self.backend = g("url"), g("backend")
        self.size = (g("width"), g("height"))
        self.frame_id = g("frame_id")
        self.limiter = RateLimiter(g("max_fps"))
        self.transport, self.decoder = g("transport"), g("gstreamer_decoder")
        self.latency_ms = int(g("latency_ms"))
        self.jpeg_quality = int(g("jpeg_quality"))
        self.stall_timeout = float(g("stall_timeout"))
        self.stats = StreamStats()
        self._stalled = False

        if g("calibration_file"):
            loaded = load_calibration(g("calibration_file"))
            if aspect_mismatch(loaded, *self.size):
                self.get_logger().error(
                    "Calibration is for %dx%d but width x height is %dx%d, a different shape. "
                    "camera_info will be wrong: publish at the calibrated shape or recalibrate."
                    % (loaded["width"], loaded["height"], self.size[0], self.size[1]))
            cal = scale_calibration(loaded, *self.size)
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
        self.compressed_pub = None
        if g("publish_compressed"):
            self.compressed_pub = self.create_publisher(
                CompressedImage, "image_raw/compressed", qos_profile_sensor_data)
        self.create_timer(1.0, self._check_stall)
        self.create_timer(10.0, self._log_rates)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _open(self):
        if self.backend == "gstreamer":
            pipeline = gstreamer_pipeline(self.url, self.latency_ms, self.decoder, self.transport)
            return cv2.VideoCapture(pipeline, cv2.CAP_GSTREAMER)
        options = ffmpeg_options(self.transport)
        if options:
            os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = options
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
                self.stats.on_read(frame.shape[1], frame.shape[0])
                if self.limiter.accept():
                    self._publish(frame)
                    self.stats.on_publish()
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
        if self.compressed_pub is not None:
            ok, jpeg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality])
            if ok:
                small = CompressedImage()
                small.header = msg.header
                small.format = "bgr8; jpeg compressed bgr8"
                small.data = jpeg.tobytes()
                self.compressed_pub.publish(small)

    def _check_stall(self):
        age = self.stats.age()
        stalled = age is not None and age > self.stall_timeout
        if stalled and not self._stalled:
            self.get_logger().warn("No camera frame for %.0f s; the stream has stalled" % age)
        elif self._stalled and not stalled:
            self.get_logger().info("Camera frames are arriving again")
        self._stalled = stalled

    def _log_rates(self):
        stream_fps, published_fps = self.stats.report()
        if self.stats.source_size is not None:
            self.get_logger().info("stream %dx%d at %.1f fps, publishing %dx%d at %.1f fps" % (
                self.stats.source_size + (stream_fps,) + tuple(self.size) + (published_fps,)))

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
