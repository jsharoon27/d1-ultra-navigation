# AGIBOT D1 Ultra: perception, localisation and navigation

ROS 2 Humble software for the AGIBOT D1 Ultra robot dog, with guides for every library it
builds on.

**Status: 40 unit tests pass offline. Nothing here has yet been run under ROS 2, on an
RK3588, or on a robot, and the C++ package has not been compiled.** Treat first runs as
testing, with the robot held or on a stand.

## Start here

| You have | Read |
| --- | --- |
| An RK3588 to set up from scratch | [docs/INSTALL_RK3588.md](docs/INSTALL_RK3588.md) ([PDF](docs/pdf/INSTALL_RK3588.pdf)) |
| The robot as shipped (built-in camera and IMU) | [docs/CAMERA_ROUTE.md](docs/CAMERA_ROUTE.md) |
| A 2D LiDAR and a companion board | [SETUP.md](SETUP.md) for parts, then [docs/LIDAR_NAVIGATION.md](docs/LIDAR_NAVIGATION.md) |
| Neither yet, and want to know what is possible | [docs/PROJECTS.md](docs/PROJECTS.md) |

## Outside projects, their libraries and papers

| What | Where |
| --- | --- |
| Every outside project, and whether it fits this robot | [docs/PROJECTS.md](docs/PROJECTS.md) |
| A guide per project | [docs/third_party](docs/third_party) |
| The libraries those projects depend on | [docs/third_party/libraries.md](docs/third_party/libraries.md) |
| Papers behind them | [docs/PUBLICATIONS.md](docs/PUBLICATIONS.md) |
| Sources, versions and licences | [THIRD_PARTY.md](THIRD_PARTY.md) |

## Manuals

| Manual | Read online | PDF |
| --- | --- | --- |
| Build and install on an RK3588 | [docs/INSTALL_RK3588.md](docs/INSTALL_RK3588.md) | [PDF](docs/pdf/INSTALL_RK3588.pdf) |
| Running on the robot's own computer | [docs/ON_ROBOT_COMPUTER.md](docs/ON_ROBOT_COMPUTER.md) | [PDF](docs/pdf/ON_ROBOT_COMPUTER.pdf) |
| 2D LiDAR mapping and navigation | [docs/LIDAR_NAVIGATION.md](docs/LIDAR_NAVIGATION.md) | [PDF](docs/pdf/LIDAR_NAVIGATION.pdf) |
| Object detection on the NPU | [docs/NPU_OBJECT_DETECTION.md](docs/NPU_OBJECT_DETECTION.md) | [PDF](docs/pdf/NPU_OBJECT_DETECTION.pdf) |
| AprilTag localisation | [docs/APRILTAG_LOCALISATION.md](docs/APRILTAG_LOCALISATION.md) | [PDF](docs/pdf/APRILTAG_LOCALISATION.pdf) |
| The ROS 2 bridge | [docs/ROS2_BRIDGE.md](docs/ROS2_BRIDGE.md) | [PDF](docs/pdf/ROS2_BRIDGE.pdf) |
| The camera node | [docs/CAMERA_NODE.md](docs/CAMERA_NODE.md) | [PDF](docs/pdf/CAMERA_NODE.pdf) |
| ORB-SLAM3 on the robot camera | [docs/ORBSLAM3_CAMERA.md](docs/ORBSLAM3_CAMERA.md) | [PDF](docs/pdf/ORBSLAM3_CAMERA.pdf) |
| Camera calibration | [docs/CAMERA_CALIBRATION.md](docs/CAMERA_CALIBRATION.md) | [PDF](docs/pdf/CAMERA_CALIBRATION.pdf) |
| RK3588 working manual | [docs/RK3588_MANUAL.md](docs/RK3588_MANUAL.md) | [PDF](docs/pdf/RK3588_MANUAL.pdf) |
| Leg motor control and EtherCAT | [docs/ETHERCAT_LEG_MOTOR_MANUAL.md](docs/ETHERCAT_LEG_MOTOR_MANUAL.md) | [PDF](docs/pdf/ETHERCAT_LEG_MOTOR_MANUAL.pdf) |

These are written for this project. They are not the vendors' datasheets or the EtherCAT
specification, which are their owners' copyright; each manual ends with where to get those.
Regenerate the PDFs with `python3 scripts/make_pdfs.py` (needs `reportlab`).

## What is here

| Folder | What it is |
| --- | --- |
| [d1_bridge](d1_bridge) | ROS 2 interface to the robot through AGIBOT's SDK |
| [d1_camera](d1_camera) | Built-in camera to ROS 2 images, with calibration |
| [d1_tag_localization](d1_tag_localization) | Position in metres from AprilTags on walls |
| [d1_detection](d1_detection) | Object detection on the RK3588 NPU |
| [d1_orbslam3](d1_orbslam3) | ROS 2 node around ORB-SLAM3 (experimental) |
| [d1_navigation](d1_navigation) | 2D LiDAR mapping, Nav2 navigation, safety stop |
| [d1_bringup](d1_bringup) | One-command start for the camera route |
| [scripts](scripts) | Resource check for the robot's computer, CPU-limited launcher, test runner |
| [docs](docs) | Guides, project catalogue, official references |
| [docs/third_party](docs/third_party) | A guide for each linked third-party project |
| [ORB_SLAM3](ORB_SLAM3) | ORB-SLAM3 v1.0 with Pangolin, OpenCV and Eigen sources, and their guides |
| [third_party](third_party) | Twelve outside projects and 19 libraries they depend on (`third_party/libs`), copied in at pinned versions. One more, Rockchip's toolkit, is a link because its licence does not allow copying |
| [docs/papers](docs/papers) | Nine openly licensed papers; the rest are linked from [docs/PUBLICATIONS.md](docs/PUBLICATIONS.md) |
| [THIRD_PARTY.md](THIRD_PARTY.md) | Sources, exact versions and licences of all outside code |

## Get the code

```bash
git clone https://github.com/jsharoon27/d1-ultra-navigation.git
cd d1-ultra-navigation
```

All third-party source is in the clone (about 1.6 GB), apart from Rockchip's RKNN Toolkit2,
whose licence does not allow it to be copied here:

```bash
git submodule update --init --depth 1 third_party/rknn-toolkit2    # optional, over 2 GB
```

Build the stored libraries from the stored sources, with nothing downloaded:

```bash
scripts/build_third_party.sh            # core set; see the script's header for the others
```

A compiler, CMake, ROS 2 Humble, Boost, SuiteSparse, SQLite, OpenGL and PyTorch still come
from the operating system or `pip`; they are not stored here.

## Test

```bash
scripts/run_tests.sh      # needs python3 with pytest, numpy and pyyaml; no ROS, no robot
```

## What the stock robot can and cannot do

With only its built-in camera and IMU the robot can be driven from ROS 2, can know its
position in a space prepared with printed tags, and can recognise objects. It **cannot**
avoid arbitrary obstacles or navigate autonomously, because one camera does not measure
distance. That needs a range sensor; the 2D LiDAR build in SETUP.md is the cheapest.

## Safety

- Under SDK control the handheld remote does not work, the robot has no low-battery
  protection, and it lies down if commands stop for 3 seconds.
- `ros2 topic pub --once /e_stop std_msgs/msg/Bool "{data: true}"` drops the robot at once.
- Do not load the robot's own computer without reading "Decide where the software runs" in
  docs/CAMERA_ROUTE.md.

## Licences

The `d1_*` packages are BSD-3-Clause, except `d1_orbslam3`, which links ORB-SLAM3 and is
GPLv3. Outside code keeps its own licences; see THIRD_PARTY.md.
