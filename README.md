# AGIBOT D1 Ultra: mapping and navigation

ROS 2 Humble packages for 2D LiDAR mapping, autonomous navigation and obstacle avoidance on
the AGIBOT D1 Ultra robot dog, plus a copy of ORB-SLAM3 and its libraries for camera SLAM
experiments.

**Status: unit-tested offline only. Nothing here has yet been run under ROS 2 or on a
robot.** Start with [SETUP.md](SETUP.md).

| Folder | What it is |
| --- | --- |
| [SETUP.md](SETUP.md) | Parts list, installation and step-by-step use |
| [d1_bridge](d1_bridge) | ROS 2 bridge to the robot through AGIBOT's SDK |
| [d1_navigation](d1_navigation) | LiDAR driver, slam_toolbox mapping, Nav2 navigation, safety stop |
| [ORB_SLAM3](ORB_SLAM3) | ORB-SLAM3 v1.0 with Pangolin, OpenCV and Eigen sources added |
| [ORB_SLAM3/Thirdparty/guides](ORB_SLAM3/Thirdparty/guides) | A guide for each third-party library |
| [THIRD_PARTY.md](THIRD_PARTY.md) | Where the third-party code came from, and its licences |

Tests for the robot packages:

```bash
python3 -m pytest d1_bridge/test d1_navigation/test
```
