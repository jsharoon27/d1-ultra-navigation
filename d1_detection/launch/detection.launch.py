import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    default_cfg = os.path.join(
        get_package_share_directory("d1_detection"), "config", "d1_detection.yaml")
    return LaunchDescription([
        DeclareLaunchArgument("config", default_value=default_cfg),
        DeclareLaunchArgument("model_path", description="Full path to the .rknn model"),
        Node(
            package="d1_detection", executable="detector", name="d1_detector", output="screen",
            parameters=[LaunchConfiguration("config"),
                        {"model_path": LaunchConfiguration("model_path")}]),
    ])
