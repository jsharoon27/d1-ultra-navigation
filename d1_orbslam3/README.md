# d1_orbslam3

A ROS 2 node around ORB-SLAM3's monocular mode. Publishes `orb_pose` (unscaled) and `orb_state`. C++, GPLv3, **not yet compiled**; build ORB-SLAM3 first.

Full guide: [docs/ORBSLAM3_CAMERA.md](../docs/ORBSLAM3_CAMERA.md). Helper scripts in `scripts/`:
`record_sequence.py` (record video for a no-ROS test), `record_ros_trajectories.py` and
`align_trajectory.py` (find the real scale and compare with odometry). Settings are in `config/` with comments.

**Status: not yet run under ROS 2 or on the robot.**
