# stella_vslam

**Source.** <https://github.com/stella-cv/stella_vslam> at `third_party/stella_vslam`.
BSD-2-Clause. Documentation: <https://stella-cv.readthedocs.io/>.

**What it is.** A camera SLAM system (the community continuation of OpenVSLAM) for
monocular, stereo and RGB-D cameras, including fisheye and 360-degree lenses. Like
ORB-SLAM3 it tracks ORB features, but it is built to **save a map and later localise in
it**, and it has a maintained ROS 2 wrapper (`stella_vslam_ros`).

**Compared with ORB-SLAM3 for this robot.**

| | ORB-SLAM3 | stella_vslam |
| --- | --- | --- |
| Licence | GPLv3 | BSD-2-Clause |
| ROS 2 support | None upstream | Official wrapper |
| Save map, localise later | Limited | Core feature |
| Camera + IMU modes | Yes | No |
| Single camera has no scale | Yes | Yes |

For the stock D1 (single camera, no usable IMU pairing) the two face the same limits. If
you want to map a space once and localise in it on later runs, or need a permissive
licence, stella_vslam is the better fit. This repository's wrapper targets ORB-SLAM3
because that is what was asked for first.

**Build outline** (Ubuntu 22.04): install Eigen, OpenCV, yaml-cpp, g2o and FBoW as its
documentation describes, then build with CMake, then build `stella_vslam_ros` in a ROS 2
workspace. Download its FBoW vocabulary file (`orb_vocab.fbow`). Follow
<https://stella-cv.readthedocs.io/en/latest/installation.html>; the steps change between
releases.

**Camera settings.** It needs the same calibration as ORB-SLAM3, in its own YAML layout.
Use the values from your `d1_camera` calibration file.
