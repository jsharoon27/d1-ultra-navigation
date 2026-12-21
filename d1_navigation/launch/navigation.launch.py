"""Navigate on a saved map: robot bridge + Nav2 (AMCL localisation, planner, controller).
Start your LiDAR driver separately.

    ros2 launch d1_navigation navigation.launch.py map:=/home/you/maps/office.yaml
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, IncludeLaunchDescription, LogInfo,
                            OpaqueFunction)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

from d1_navigation.params import write_merged


def start_nav2(context):
    nav2 = get_package_share_directory("nav2_bringup")
    params, unknown = write_merged(
        os.path.join(nav2, "params", "nav2_params.yaml"),
        LaunchConfiguration("overrides").perform(context))
    actions = [LogInfo(msg="Nav2 parameters written to " + params)]
    if unknown:
        actions.append(LogInfo(
            msg="WARNING: these override keys are not in Nav2's defaults (typo, or a different "
                "Nav2 version?): " + ", ".join(unknown)))
    actions.append(IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(nav2, "launch", "bringup_launch.py")),
        launch_arguments={
            "map": LaunchConfiguration("map"),
            "params_file": params,
            "use_sim_time": "false",
            "slam": "False",
        }.items()))
    return actions


def generate_launch_description():
    here = get_package_share_directory("d1_navigation")
    return LaunchDescription([
        DeclareLaunchArgument("map", description="Full path to the saved map's .yaml file"),
        DeclareLaunchArgument(
            "overrides", default_value=os.path.join(here, "config", "nav2_overrides.yaml")),
        # Launch arguments (use_mock, laser_x, ...) are passed through to robot.launch.py.
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(here, "launch", "robot.launch.py"))),
        OpaqueFunction(function=start_nav2),
    ])
