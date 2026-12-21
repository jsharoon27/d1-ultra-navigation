# Third-party code in this repository

Everything under `ORB_SLAM3/` is other projects' code, copied unmodified from the sources
below. Each keeps its own licence, found in its folder. The only additions are the guide
files in `ORB_SLAM3/Thirdparty/guides/`.

| Folder | Upstream | Version | Commit | Licence |
| --- | --- | --- | --- | --- |
| `ORB_SLAM3/` | https://github.com/UZ-SLAMLab/ORB_SLAM3 | v1.0 (master) | `4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4` | GPLv3 |
| `ORB_SLAM3/Thirdparty/DBoW2` | bundled with ORB-SLAM3 (modified DBoW2 / DLib) | - | - | BSD |
| `ORB_SLAM3/Thirdparty/g2o` | bundled with ORB-SLAM3 (modified g2o) | - | - | BSD |
| `ORB_SLAM3/Thirdparty/Sophus` | bundled with ORB-SLAM3 (modified Sophus) | - | - | MIT |
| `ORB_SLAM3/Thirdparty/Pangolin` | https://github.com/stevenlovegrove/Pangolin | v0.8 | `aff6883c83f3fd7e8268a9715e84266c42e2efe3` | MIT |
| `ORB_SLAM3/Thirdparty/eigen` | https://gitlab.com/libeigen/eigen | 3.4.0 | `3147391d946bb4b6c68edd901f2add6ac1f31f8c` | MPL2 |
| `ORB_SLAM3/Thirdparty/opencv` | https://github.com/opencv/opencv | 4.5.4 | `4223495e6cd67011f86b8ecd9be1fa105018f3b1` | Apache 2.0 |

## Linked as git submodules

These are not copied into this repository. Each is a pointer to an exact commit of the
upstream project, fetched with `git submodule update --init --depth 1 <path>`. Licences are
as I understand them; each project's LICENSE file is the authority.

| Folder | Upstream | Branch | Commit | Licence |
| --- | --- | --- | --- | --- |
| `third_party/agibot_sdk` | https://github.com/AgibotTech/agibot_D1_Edu-Ultra | main | `b5fe0a8` | BSD-3-Clause |
| `third_party/rknn-toolkit2` | https://github.com/airockchip/rknn-toolkit2 | master | `2c72317` | see repository |
| `third_party/rknn_model_zoo` | https://github.com/airockchip/rknn_model_zoo | main | `837db8e` | see repository |
| `third_party/apriltag` | https://github.com/AprilRobotics/apriltag | master | `8948f95` | BSD-2-Clause |
| `third_party/navigation2` | https://github.com/ros-navigation/navigation2 | humble | `c8962f0` | Apache-2.0 and others |
| `third_party/slam_toolbox` | https://github.com/SteveMacenski/slam_toolbox | humble | `dccc5d1` | LGPL-2.1 |
| `third_party/sllidar_ros2` | https://github.com/Slamtec/sllidar_ros2 | main | `3430009` | BSD-2-Clause |
| `third_party/stella_vslam` | https://github.com/stella-cv/stella_vslam | main | `e445b54` | BSD-2-Clause |
| `third_party/open_vins` | https://github.com/rpng/open_vins | master | `6948812` | GPLv3 |
| `third_party/VINS-Mono` | https://github.com/HKUST-Aerial-Robotics/VINS-Mono | master | `90dabb5` | GPLv3 |
| `third_party/visualnav-transformer` | https://github.com/robodhruv/visualnav-transformer | main | `dca7981` | see repository |
| `third_party/MASt3R-SLAM` | https://github.com/rmurai0610/MASt3R-SLAM | main | `e6f4e3d` | see repository (non-commercial) |

Guides for each are in `docs/third_party/`.
