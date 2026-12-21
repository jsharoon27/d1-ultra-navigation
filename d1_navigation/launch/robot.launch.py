"""Everything below SLAM and Nav2: robot bridge, LiDAR driver, LiDAR position, safety stop."""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    here = get_package_share_directory("d1_navigation")
    bridge_launch = os.path.join(
        get_package_share_directory("d1_bridge"), "launch", "bridge.launch.py")
    cfg = LaunchConfiguration
    safety_on = PythonExpression(["'", cfg("safety"), "'.lower() == 'true'"])
    lidar_on = PythonExpression(["'", cfg("lidar_driver"), "' == 'sllidar'"])

    return LaunchDescription([
        DeclareLaunchArgument("use_mock", default_value="false"),

        # --- LiDAR driver ---------------------------------------------------------------
        # "sllidar" starts Slamtec's driver (RPLIDAR C1, A-series, S-series).
        # "none" starts no driver: run your own, publishing LaserScan on /scan.
        DeclareLaunchArgument("lidar_driver", default_value="sllidar"),
        DeclareLaunchArgument("serial_port", default_value="/dev/ttyUSB0"),
        # C1: 460800. A1: 115200. A2M12 / A3 / S1: 256000. S2 / S3: 1000000.
        DeclareLaunchArgument("serial_baudrate", default_value="460800"),

        # --- LiDAR position ---------------------------------------------------------------
        # Where the LiDAR sits relative to the centre of the robot's body, in metres and
        # radians: x forward, y left, z up, yaw = rotation of the LiDAR's zero direction.
        # MEASURE THESE ON YOUR ROBOT. Wrong values give a skewed map.
        DeclareLaunchArgument("laser_x", default_value="0.0"),
        DeclareLaunchArgument("laser_y", default_value="0.0"),
        DeclareLaunchArgument("laser_z", default_value="0.15"),
        DeclareLaunchArgument("laser_yaw", default_value="0.0"),
        DeclareLaunchArgument("laser_frame", default_value="laser"),

        # --- Safety stop ----------------------------------------------------------------
        # true: commands pass through the collision monitor before reaching the robot.
        # false: commands go straight to the robot (use to back out if it is boxed in).
        DeclareLaunchArgument("safety", default_value="true"),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(bridge_launch),
            launch_arguments={
                "use_mock": cfg("use_mock"),
                "cmd_vel_topic": PythonExpression(
                    ["'cmd_vel_safe' if ", safety_on, " else 'cmd_vel'"]),
            }.items()),

        Node(
            package="sllidar_ros2",
            executable="sllidar_node",
            name="sllidar_node",
            output="screen",
            condition=IfCondition(lidar_on),
            parameters=[{
                "channel_type": "serial",
                "serial_port": cfg("serial_port"),
                "serial_baudrate": ParameterValue(cfg("serial_baudrate"), value_type=int),
                "frame_id": cfg("laser_frame"),
                "inverted": False,
                "angle_compensate": True,
                "scan_mode": "Standard",
            }]),

        Node(
            package="tf2_ros",
            executable="static_transform_publisher",
            name="base_to_laser",
            arguments=[
                "--x", cfg("laser_x"), "--y", cfg("laser_y"), "--z", cfg("laser_z"),
                "--yaw", cfg("laser_yaw"),
                "--frame-id", "base_link", "--child-frame-id", cfg("laser_frame"),
            ]),

        Node(
            package="nav2_collision_monitor",
            executable="collision_monitor",
            name="collision_monitor",
            output="screen",
            condition=IfCondition(safety_on),
            parameters=[os.path.join(here, "config", "collision_monitor.yaml")]),
        Node(
            package="nav2_lifecycle_manager",
            executable="lifecycle_manager",
            name="lifecycle_manager_safety",
            output="screen",
            condition=IfCondition(safety_on),
            parameters=[{"autostart": True, "node_names": ["collision_monitor"]}]),
    ])
