# Project catalogue

Everything in this repository, what it is for, and how far it has been tested.

## Written for this robot

| Package | Purpose | Language | Tested |
| --- | --- | --- | --- |
| `d1_bridge` | ROS 2 interface to the robot: velocity commands in; IMU, odometry, joints, battery out; stand, lie down, emergency stop | Python | 10 unit tests with a mock robot |
| `d1_camera` | Built-in camera (RTSP) to ROS 2 images; calibration handling; ORB-SLAM3 settings generator | Python | 7 unit tests |
| `d1_tag_localization` | Metric position from AprilTags on walls; publishes `map -> odom` | Python | 9 unit tests of the pose maths |
| `d1_detection` | YOLOv8 object detection on the RK3588 NPU | Python | 8 unit tests of the pre/post-processing |
| `d1_orbslam3` | ROS 2 node around ORB-SLAM3 monocular | C++ | **Not compiled** |
| `d1_navigation` | 2D LiDAR driver, slam_toolbox mapping, Nav2 navigation, collision monitor | Python launch + YAML | 6 unit tests of configuration |
| `d1_bringup` | One-command start for the camera route | Python launch | Syntax only |

None of it has been run under ROS 2 or on the robot. Run the tests with
`scripts/run_tests.sh`.

## Which to use

| You have | Use | Guide |
| --- | --- | --- |
| Robot as shipped (camera + IMU) | `d1_bridge`, `d1_camera`, `d1_tag_localization`, `d1_detection` | [CAMERA_ROUTE.md](CAMERA_ROUTE.md) |
| A 2D LiDAR and a companion board | The above plus `d1_navigation` | [SETUP.md](../SETUP.md) |
| A 3D LiDAR (Livox MID-360) and a Jetson | `d1_bridge` + FAST-LIO2 + Nav2 (not written yet) | - |
| A PC with a large NVIDIA GPU, off the robot | MASt3R-SLAM on recorded video | [third_party/mast3r-slam.md](third_party/mast3r-slam.md) |

## Third-party projects, and whether they fit this robot

Sources are linked under `third_party/` (see [THIRD_PARTY.md](../THIRD_PARTY.md)); each has
a guide in [docs/third_party](third_party). The libraries they depend on are in
[third_party/libraries.md](third_party/libraries.md), and their papers in
[PUBLICATIONS.md](PUBLICATIONS.md).

| Project | What it does | Fits the stock D1 Ultra on an RK3588? |
| --- | --- | --- |
| AGIBOT SDK | Official robot control library | Required; `d1_bridge` wraps it |
| AgiBot_D1_Controller_ROS2 | Community C++ ROS 2 driver for the D1 | Yes; an alternative to `d1_bridge`, tested by its author on a D1 Edu. No speed caps |
| ORB-SLAM3 | Camera SLAM | Runs on CPU; monocular only, so no scale and fragile on a walking robot |
| stella_vslam | Camera SLAM with map save / localise mode | Same sensor limits as ORB-SLAM3; friendlier licence and ROS 2 wrapper |
| OpenVINS | Camera + IMU odometry | **No** with stock sensors: needs a fast, time-synchronised IMU. Yes with an added camera-IMU unit |
| VINS-Mono | Camera + IMU odometry | **No**: same sensor problem, and it is ROS 1 only |
| RKNN Toolkit2 / Model Zoo | Running neural networks on the NPU | Yes; `d1_detection` uses them |
| AprilTag | Fiducial markers | Yes; `d1_tag_localization` uses OpenCV's implementation |
| Nav2 | Path planning and control | Needs a range sensor; used by `d1_navigation` |
| slam_toolbox | 2D LiDAR mapping | Needs a 2D LiDAR; used by `d1_navigation` |
| sllidar_ros2 | Slamtec LiDAR driver | Needs a Slamtec LiDAR; used by `d1_navigation` |
| ViNT / NoMaD | Learned camera-only navigation | **No** on RK3588: needs an NVIDIA GPU |
| MASt3R-SLAM | Dense camera SLAM | **No** on the robot: needs a large NVIDIA GPU |

## Why not visual-inertial SLAM on the stock robot

Visual-inertial methods (OpenVINS, VINS-Mono, ORB-SLAM3's inertial modes) are the usual
answer to "one camera has no scale". They need three things the stock D1 does not provide:

1. **IMU data at 200 Hz or more.** While walking under the high-level SDK the robot
   delivers IMU data at 50 Hz. The 500 Hz low-level mode cannot be used at the same time.
2. **Camera and IMU clocks tied together to a few milliseconds.** The camera arrives as a
   compressed network stream with a variable delay of a tenth of a second or more, and no
   capture timestamps.
3. **An uncompressed, global-shutter image** ideally. The stream is H.264.

An add-on unit with its own synchronised camera and IMU (for example a RealSense D435i or
an OAK-D) would make these methods usable.
