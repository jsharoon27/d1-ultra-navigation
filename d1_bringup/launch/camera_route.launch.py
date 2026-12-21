"""Start-up for the robot as shipped: built-in camera and IMU, no LiDAR.

Always starts the bridge and the camera. Each extra is started only when you give its file:

    tag_map_file:=/path/tags.yaml         AprilTag localisation (map -> odom)
    model_path:=/path/yolov8n.rknn        object detection on the NPU
    vocabulary_file:=/path/ORBvoc.txt     ORB-SLAM3 monocular (experimental)
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def share(package, *parts):
    return os.path.join(get_package_share_directory(package), *parts)


def given(name):
    return IfCondition(PythonExpression(["'", LaunchConfiguration(name), "' != ''"]))


def generate_launch_description():
    cfg = LaunchConfiguration
    actions = [
        DeclareLaunchArgument("use_mock", default_value="false"),
        DeclareLaunchArgument("calibration_file", default_value=""),
        DeclareLaunchArgument("tag_map_file", default_value=""),
        DeclareLaunchArgument("model_path", default_value=""),
        DeclareLaunchArgument("vocabulary_file", default_value=""),
        DeclareLaunchArgument("orbslam_settings_file", default_value=""),
        # Lens position relative to the centre of the body, metres. MEASURE THESE.
        DeclareLaunchArgument("camera_x", default_value="0.30"),
        DeclareLaunchArgument("camera_y", default_value="0.0"),
        DeclareLaunchArgument("camera_z", default_value="0.05"),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(share("d1_bridge", "launch", "bridge.launch.py")),
            launch_arguments={"use_mock": cfg("use_mock")}.items()),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(share("d1_camera", "launch", "camera.launch.py")),
            launch_arguments={"calibration_file": cfg("calibration_file")}.items()),
        # Body frame (x forward, z up) to camera optical frame (z forward, y down), level.
        Node(
            package="tf2_ros", executable="static_transform_publisher", name="base_to_camera",
            arguments=["--x", cfg("camera_x"), "--y", cfg("camera_y"), "--z", cfg("camera_z"),
                       "--roll", "-1.5707963", "--pitch", "0", "--yaw", "-1.5707963",
                       "--frame-id", "base_link", "--child-frame-id", "camera_optical_frame"]),

        Node(
            package="d1_tag_localization", executable="tag_localizer", name="d1_tag_localizer",
            output="screen", condition=given("tag_map_file"),
            parameters=[share("d1_tag_localization", "config", "d1_tag_localization.yaml"),
                        {"tag_map_file": cfg("tag_map_file"),
                         "camera_x": ParameterValue(cfg("camera_x"), value_type=float),
                         "camera_y": ParameterValue(cfg("camera_y"), value_type=float),
                         "camera_z": ParameterValue(cfg("camera_z"), value_type=float)}]),
        Node(
            package="d1_detection", executable="detector", name="d1_detector",
            output="screen", condition=given("model_path"),
            parameters=[share("d1_detection", "config", "d1_detection.yaml"),
                        {"model_path": cfg("model_path")}]),
    ]
    # d1_orbslam3 is optional (it needs ORB-SLAM3 built), so only refer to it if installed.
    try:
        default_settings = share("d1_orbslam3", "config", "D1_camera_UNCALIBRATED.yaml")
    except Exception:
        default_settings = None
    if default_settings:
        settings = PythonExpression([
            "'", cfg("orbslam_settings_file"), "' or '", default_settings, "'"])
        actions.append(Node(
            package="d1_orbslam3", executable="mono_node", name="d1_orbslam3",
            output="screen", condition=given("vocabulary_file"),
            parameters=[{"vocabulary_file": cfg("vocabulary_file"),
                         "settings_file": settings, "use_viewer": False}]))
    return LaunchDescription(actions)
