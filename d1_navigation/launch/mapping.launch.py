"""Build a map: robot bridge + slam_toolbox. Start your LiDAR driver separately."""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    here = get_package_share_directory("d1_navigation")
    slam_defaults = os.path.join(
        get_package_share_directory("slam_toolbox"), "config", "mapper_params_online_async.yaml")
    return LaunchDescription([
        # Launch arguments (use_mock, laser_x, ...) are passed through to robot.launch.py.
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(here, "launch", "robot.launch.py"))),
        Node(
            package="slam_toolbox",
            executable="async_slam_toolbox_node",
            name="slam_toolbox",
            output="screen",
            # Later files win, so our overrides replace the defaults.
            parameters=[slam_defaults, os.path.join(here, "config", "slam_overrides.yaml")]),
    ])
