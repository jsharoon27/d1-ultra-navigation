import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    here = get_package_share_directory("d1_orbslam3")
    return LaunchDescription([
        DeclareLaunchArgument(
            "vocabulary_file", description="Full path to ORB_SLAM3/Vocabulary/ORBvoc.txt"),
        DeclareLaunchArgument(
            "settings_file",
            default_value=os.path.join(here, "config", "D1_camera_UNCALIBRATED.yaml"),
            description="ORB-SLAM3 camera settings; make yours with d1_camera calib_to_orbslam"),
        DeclareLaunchArgument("use_viewer", default_value="false"),
        DeclareLaunchArgument("save_trajectory_file", default_value=""),
        Node(
            package="d1_orbslam3", executable="mono_node", name="d1_orbslam3", output="screen",
            parameters=[{
                "vocabulary_file": LaunchConfiguration("vocabulary_file"),
                "settings_file": LaunchConfiguration("settings_file"),
                "use_viewer": ParameterValue(LaunchConfiguration("use_viewer"), value_type=bool),
                "save_trajectory_file": LaunchConfiguration("save_trajectory_file"),
            }]),
    ])
