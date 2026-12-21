"""Localises the robot in a map from AprilTags (family 36h11) seen by its camera.

Subscribes   image_raw, camera_info
Uses TF      odom -> base_link (from d1_bridge)
Publishes    tf map -> odom, tag_pose (robot pose in the map at each sighting), tag_id

Between sightings the robot's own odometry carries the position, so tags only need to be in
view now and then.
"""
import math

import cv2
import numpy as np
import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped, TransformStamped
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import CameraInfo, Image
from std_msgs.msg import Int32
from tf2_ros import Buffer, TransformBroadcaster, TransformException, TransformListener

from d1_tag_localization import core


def make_detector():
    """Returns detect(gray) -> (corners, ids), for both old and new OpenCV aruco APIs."""
    aruco = cv2.aruco
    dictionary = aruco.getPredefinedDictionary(aruco.DICT_APRILTAG_36h11)
    if hasattr(aruco, "ArucoDetector"):                      # OpenCV 4.7+
        detector = aruco.ArucoDetector(dictionary, aruco.DetectorParameters())
        return lambda gray: detector.detectMarkers(gray)[:2]
    params = aruco.DetectorParameters_create()               # OpenCV 4.5 (Ubuntu 22.04)
    return lambda gray: aruco.detectMarkers(gray, dictionary, parameters=params)[:2]


class TagLocalizer(Node):
    def __init__(self):
        super().__init__("d1_tag_localizer")
        p = self.declare_parameter
        p("tag_map_file", "")
        p("map_frame", "map")
        p("odom_frame", "odom")
        p("base_frame", "base_link")
        p("camera_x", 0.30)             # lens position on the body, metres. MEASURE IT.
        p("camera_y", 0.0)
        p("camera_z", 0.05)
        p("camera_pitch_down_deg", 0.0)
        p("max_range", 3.0)             # ignore tags further than this, metres
        p("max_view_angle_deg", 60.0)   # ignore tags seen more edge-on than this
        p("smoothing", 0.3)             # 1.0 = jump straight to each new fix
        p("tf_rate", 20.0)
        p("transform_tolerance", 0.2)
        g = lambda name: self.get_parameter(name).value  # noqa: E731

        if not g("tag_map_file"):
            raise RuntimeError("Set the tag_map_file parameter (see config/tags_example.yaml)")
        self.tag_size, self.tag_map = core.load_tag_map(g("tag_map_file"))
        self.frames = g("map_frame"), g("odom_frame"), g("base_frame")
        self.T_base_cam = core.base_to_camera(
            g("camera_x"), g("camera_y"), g("camera_z"),
            math.radians(g("camera_pitch_down_deg")))
        self.max_range = g("max_range")
        self.max_angle = math.radians(g("max_view_angle_deg"))
        self.alpha = g("smoothing")
        self.tolerance = Duration(seconds=g("transform_tolerance"))

        half = self.tag_size / 2.0
        # Tag corners in the tag frame, in the order aruco returns them.
        self.object_points = np.array([[-half, half, 0.0], [half, half, 0.0],
                                       [half, -half, 0.0], [-half, -half, 0.0]])
        self.detect = make_detector()
        self.K = self.D = None
        self.map_to_odom = None

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.tf_pub = TransformBroadcaster(self)
        self.pose_pub = self.create_publisher(PoseWithCovarianceStamped, "tag_pose", 10)
        self.id_pub = self.create_publisher(Int32, "tag_id", 10)
        self.create_subscription(CameraInfo, "camera_info", self.on_info, qos_profile_sensor_data)
        self.create_subscription(Image, "image_raw", self.on_image, qos_profile_sensor_data)
        self.create_timer(1.0 / g("tf_rate"), self.publish_tf)
        self.get_logger().info("Tag localiser ready: %d tags in the map, %.3f m wide"
                               % (len(self.tag_map), self.tag_size))

    def on_info(self, msg):
        self.K = np.array(msg.k, dtype=float).reshape(3, 3)
        self.D = np.array(msg.d, dtype=float)

    def on_image(self, msg):
        if self.K is None:
            return
        if msg.encoding not in ("bgr8", "rgb8", "mono8"):
            self.get_logger().warn("Unsupported image encoding %s" % msg.encoding,
                                   throttle_duration_sec=5.0)
            return
        channels = 1 if msg.encoding == "mono8" else 3
        frame = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.step)
        frame = frame[:, :msg.width * channels].reshape(msg.height, msg.width, channels)
        gray = frame[:, :, 0] if channels == 1 else cv2.cvtColor(
            frame, cv2.COLOR_BGR2GRAY if msg.encoding == "bgr8" else cv2.COLOR_RGB2GRAY)

        corners, ids = self.detect(np.ascontiguousarray(gray))
        if ids is None:
            return
        sightings = {}
        for tag_corners, tag_id in zip(corners, ids.flatten()):
            ok, rvec, tvec = cv2.solvePnP(self.object_points, tag_corners.reshape(4, 2),
                                          self.K, self.D, flags=cv2.SOLVEPNP_IPPE_SQUARE)
            if ok:
                sightings[int(tag_id)] = core.make_T(core.rodrigues(rvec), tvec)
        tag_id = core.choose_tag(sightings, self.tag_map, self.max_range, self.max_angle)
        if tag_id is None:
            return

        T_map_base = core.robot_in_map(self.tag_map[tag_id], sightings[tag_id], self.T_base_cam)
        map_frame, odom_frame, base_frame = self.frames
        try:
            tf = self.tf_buffer.lookup_transform(odom_frame, base_frame, Time())
        except TransformException as exc:
            self.get_logger().warn("No %s -> %s transform yet: %s" % (odom_frame, base_frame, exc),
                                   throttle_duration_sec=5.0)
            return
        q, t = tf.transform.rotation, tf.transform.translation
        odom_yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        fix = core.map_to_odom_2d(T_map_base, core.pose_2d(t.x, t.y, odom_yaw))
        self.map_to_odom = core.blend_2d(self.map_to_odom, fix, self.alpha)

        pose = PoseWithCovarianceStamped()
        pose.header.stamp, pose.header.frame_id = msg.header.stamp, map_frame
        pose.pose.pose.position.x = float(T_map_base[0, 3])
        pose.pose.pose.position.y = float(T_map_base[1, 3])
        o = pose.pose.pose.orientation
        o.x, o.y, o.z, o.w = core.quaternion_from_yaw(core.yaw_of(T_map_base))
        dist, _ = core.view_quality(sightings[tag_id])
        sigma = 0.02 + 0.03 * dist          # rough: accuracy falls with distance
        pose.pose.covariance[0] = pose.pose.covariance[7] = sigma * sigma
        pose.pose.covariance[35] = (2.0 * sigma) ** 2
        self.pose_pub.publish(pose)
        self.id_pub.publish(Int32(data=tag_id))

    def publish_tf(self):
        if self.map_to_odom is None:
            return
        x, y, yaw = self.map_to_odom
        t = TransformStamped()
        t.header.stamp = (self.get_clock().now() + self.tolerance).to_msg()
        t.header.frame_id, t.child_frame_id = self.frames[0], self.frames[1]
        t.transform.translation.x, t.transform.translation.y = x, y
        r = t.transform.rotation
        r.x, r.y, r.z, r.w = core.quaternion_from_yaw(yaw)
        self.tf_pub.sendTransform(t)


def main():
    rclpy.init()
    node = TagLocalizer()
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
