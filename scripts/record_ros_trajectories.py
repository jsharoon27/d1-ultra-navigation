#!/usr/bin/env python3
"""Write ROS 2 pose topics to "TUM" trajectory files, for scripts/align_trajectory.py.

    python3 scripts/record_ros_trajectories.py --out ~/run1

Records, while it runs (stop with Ctrl+C):
    /odom       -> <out>/odom.txt        the robot's leg odometry, metres
    /orb_pose   -> <out>/orb_pose.txt    ORB-SLAM3's camera pose, no real scale
    /tag_pose   -> <out>/tag_pose.txt    AprilTag fixes, metres (only if that node runs)

Each line is: time x y z qx qy qz qw. Needs ROS 2 (rclpy).
"""
import argparse
import os


def tum_line(stamp_sec, stamp_nanosec, position, orientation):
    return "%d.%09d %.6f %.6f %.6f %.6f %.6f %.6f %.6f\n" % (
        stamp_sec, stamp_nanosec, position.x, position.y, position.z,
        orientation.x, orientation.y, orientation.z, orientation.w)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True, help="folder for the files")
    args = ap.parse_args(argv)

    import rclpy
    from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
    from nav_msgs.msg import Odometry
    from rclpy.node import Node

    os.makedirs(args.out, exist_ok=True)
    rclpy.init()
    node = Node("trajectory_recorder")
    files, counts = {}, {}

    def writer(name, get_pose):
        files[name] = open(os.path.join(args.out, name + ".txt"), "w", encoding="utf-8")
        counts[name] = 0

        def on_message(msg):
            pose = get_pose(msg)
            files[name].write(tum_line(msg.header.stamp.sec, msg.header.stamp.nanosec,
                                       pose.position, pose.orientation))
            counts[name] += 1
        return on_message

    node.create_subscription(Odometry, "odom", writer("odom", lambda m: m.pose.pose), 50)
    node.create_subscription(PoseStamped, "orb_pose", writer("orb_pose", lambda m: m.pose), 50)
    node.create_subscription(PoseWithCovarianceStamped, "tag_pose",
                             writer("tag_pose", lambda m: m.pose.pose), 50)
    node.create_timer(5.0, lambda: node.get_logger().info(
        "  ".join("%s %d" % item for item in sorted(counts.items()))))
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        for f in files.values():
            f.close()
        print("wrote", ", ".join("%s (%d)" % (n + ".txt", c) for n, c in sorted(counts.items())))
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
