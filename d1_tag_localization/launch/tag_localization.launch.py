import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    default_cfg = os.path.join(
        get_package_share_directory("d1_tag_localization"), "config", "d1_tag_localization.yaml")
    return LaunchDescription([
        DeclareLaunchArgument("config", default_value=default_cfg),
        DeclareLaunchArgument("tag_map_file", description="Full path to your tag map YAML"),
        Node(
            package="d1_tag_localization", executable="tag_localizer",
            name="d1_tag_localizer", output="screen",
            parameters=[LaunchConfiguration("config"),
                        {"tag_map_file": LaunchConfiguration("tag_map_file")}]),
    ])
