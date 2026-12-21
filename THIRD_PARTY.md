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
| `third_party/AgiBot_D1_Controller_ROS2` | https://github.com/JackJu-HIT/AgiBot_D1_Controller_ROS2 | master | `905049c` | MIT |

Guides for each are in `docs/third_party/`.

## Libraries those projects depend on (git submodules under `third_party/libs/`)

Linked for reference; install from `apt` or `pip` for a working system. See
`docs/third_party/libraries.md`.

| Path | Source | Version | Commit | Licence | Needed by |
| --- | --- | --- | --- | --- | --- |
| `third_party/libs/ceres-solver` | https://github.com/ceres-solver/ceres-solver | 2.0.0 | `399cda7` | BSD-3-Clause | OpenVINS, VINS-Mono, Nav2 |
| `third_party/libs/g2o` | https://github.com/RainerKuemmerle/g2o | 20230223_git | `e8df200` | BSD-2-Clause core; some parts LGPL/GPL | stella_vslam |
| `third_party/libs/FBoW` | https://github.com/stella-cv/FBoW | stella_vslam's pin | `c6e3c29` | MIT | stella_vslam |
| `third_party/libs/tinycolormap` | https://github.com/yuki-koyama/tinycolormap | stella_vslam's pin | `67198d2` | MIT | stella_vslam |
| `third_party/libs/yaml-cpp` | https://github.com/jbeder/yaml-cpp | 0.7.0 | `0579ae3` | MIT | stella_vslam |
| `third_party/libs/BehaviorTree.CPP` | https://github.com/BehaviorTree/BehaviorTree.CPP | 3.8.7 | `669392a` | MIT | Nav2 |
| `third_party/libs/ompl` | https://github.com/ompl/ompl | 1.5.2 | `76bf8c9` | BSD-3-Clause | Nav2 |
| `third_party/libs/xtensor` | https://github.com/xtensor-stack/xtensor | 0.23.10 | `f3c11b2` | BSD-3-Clause | Nav2 (MPPI) |
| `third_party/libs/diffusion_policy` | https://github.com/real-stanford/diffusion_policy | main | `5ba07ac` | MIT | ViNT / NoMaD |
| `third_party/libs/diffusers` | https://github.com/huggingface/diffusers | v0.11.1 | `f7bb9ca` | Apache-2.0 | ViNT / NoMaD |
| `third_party/libs/EfficientNet-PyTorch` | https://github.com/lukemelas/EfficientNet-PyTorch | master | `7e8b0d3` | Apache-2.0 | ViNT / NoMaD |
| `third_party/libs/vit-pytorch` | https://github.com/lucidrains/vit-pytorch | main | `8b81f69` | MIT | ViNT |
| `third_party/libs/pytorch-gradual-warmup-lr` | https://github.com/ildoonet/pytorch-gradual-warmup-lr | master | `7021d63` | MIT | ViNT (training) |
| `third_party/libs/ultralytics_yolov8` | https://github.com/airockchip/ultralytics_yolov8 | main | `4674fe6` | AGPL-3.0 | RKNN Model Zoo |
