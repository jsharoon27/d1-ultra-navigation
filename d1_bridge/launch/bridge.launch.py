import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    default_cfg = os.path.join(
        get_package_share_directory("d1_bridge"), "config", "d1_bridge.yaml")
    return LaunchDescription([
        DeclareLaunchArgument("config", default_value=default_cfg),
        DeclareLaunchArgument("use_mock", default_value="false"),
        # Topic the bridge listens to for velocity commands.
        DeclareLaunchArgument("cmd_vel_topic", default_value="cmd_vel"),
        Node(
            package="d1_bridge",
            executable="bridge",
            name="d1_bridge",
            output="screen",
            remappings=[("cmd_vel", LaunchConfiguration("cmd_vel_topic"))],
            parameters=[
                LaunchConfiguration("config"),
                {"use_mock": ParameterValue(LaunchConfiguration("use_mock"), value_type=bool)},
            ],
        ),
    ])
