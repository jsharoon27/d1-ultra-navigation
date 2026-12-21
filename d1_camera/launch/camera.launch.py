import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    default_cfg = os.path.join(
        get_package_share_directory("d1_camera"), "config", "d1_camera.yaml")
    return LaunchDescription([
        DeclareLaunchArgument("config", default_value=default_cfg),
        DeclareLaunchArgument("calibration_file", default_value=""),
        Node(
            package="d1_camera", executable="camera", name="d1_camera", output="screen",
            parameters=[LaunchConfiguration("config"),
                        {"calibration_file": LaunchConfiguration("calibration_file")}]),
    ])
