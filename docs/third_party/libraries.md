# Libraries the third-party projects depend on

Each outside project in this repository needs its own libraries. This page lists them per
project and says how to get each one. Their sources are in this repository under
`third_party/libs/` (and `ORB_SLAM3/Thirdparty/` for Eigen, OpenCV and Pangolin).

Two ways to get a working system:

- **From packages (fastest).** On Ubuntu 22.04 with ROS 2 Humble almost all of these come
  from `apt` or `rosdep` in minutes, already built for the RK3588.
- **From the copies in this repository**, with nothing downloaded:

```bash
scripts/build_third_party.sh                 # eigen gflags glog ceres yaml-cpp nlohmann-json xtl xsimd xtensor
scripts/build_third_party.sh slam            # opencv pangolin g2o fbow orbslam3 stella_vslam
scripts/build_third_party.sh nav             # behaviortree ompl apriltag
```

  Results go to `third_party/_install`; pass `-DCMAKE_PREFIX_PATH=<repo>/third_party/_install`
  to other CMake projects. The script's header lists the few system packages each target
  still needs. **Tested:** see "What has been built" at the end of this page.

Versions here are release tags chosen to match what Ubuntu 22.04 and Humble ship, as far as
I know; `apt show <package>` on your board is the authority. Dependency lists come from
each project's build files at the commit stored in this repository.

## Per project

| Project | Needs | Already in this repository |
| --- | --- | --- |
| ORB-SLAM3 | Eigen, OpenCV, Pangolin, Boost.Serialization, OpenSSL; bundles DBoW2, g2o, Sophus | Yes: `ORB_SLAM3/Thirdparty/`, with [guides](../../ORB_SLAM3/Thirdparty/guides) |
| OpenVINS | Eigen, OpenCV 3 or 4, Boost (system, filesystem, thread, date_time), Ceres Solver; ROS 1 or ROS 2 optional | Eigen and OpenCV; Ceres linked below |
| VINS-Mono | ROS 1 (catkin), Eigen, OpenCV, Ceres Solver; bundles DBoW, DUtils, DVision | Eigen and OpenCV; Ceres linked below |
| stella_vslam | Eigen 3.3+, OpenCV 3.3.1+ or 4, yaml-cpp, g2o, SQLite3, OpenMP, FBoW and tinycolormap (copied into its `3rd/` folder); bundles spdlog and nlohmann-json | Eigen and OpenCV; the rest linked below |
| RKNN Model Zoo | RKNN Toolkit2 (PC) or its runtime (board); bundles OpenCV, librga, libjpeg-turbo, stb_image and others in its `3rdparty/`; Rockchip's YOLOv8 fork to export models | Runtime library in the Model Zoo's `3rdparty/rknpu2`; the Toolkit itself is a link (licence); fork below |
| ViNT / NoMaD | PyTorch + torchvision with CUDA, diffusion_policy, diffusers 0.11.1, efficientnet-pytorch, vit-pytorch, warmup-scheduler, plus ROS 1 for its deployment scripts | Linked below, except PyTorch |
| Nav2 (Humble) | ROS 2 Humble, BehaviorTree.CPP v3, OMPL, Ceres Solver, Eigen, xtensor and xsimd, nlohmann-json | Linked below |
| AgiBot_D1_Controller_ROS2 | ROS 2 only (`rclcpp`, `geometry_msgs`, `nav_msgs`, `std_msgs`, `tf2`); bundles the AGIBOT SDK libraries | Nothing more needed |

## Each library

### Ceres Solver

Non-linear least-squares optimiser from Google. OpenVINS uses it for initialisation,
VINS-Mono for its sliding-window optimisation, Nav2 for the constrained smoother.

- Install: `sudo apt install libceres-dev`
- Source: `third_party/libs/ceres-solver`, tag `2.0.0`. Licence: BSD-3-Clause.
- From source: `cmake -B build -DBUILD_TESTING=OFF -DBUILD_EXAMPLES=OFF && cmake --build build -j2 && sudo cmake --install build`.
  Needs `libeigen3-dev libgoogle-glog-dev libgflags-dev libsuitesparse-dev`.
- Watch for: Ceres must be built against the same Eigen as the program using it, or it
  crashes at start-up. On 8 GB, build with `-j2`.

### g2o

Graph optimiser. stella_vslam needs it installed (ORB-SLAM3 carries its own modified copy,
which is not interchangeable).

- Source: `third_party/libs/g2o`, tag `20230223_git`. Licence: BSD-2-Clause for the core;
  a few optional parts carry LGPL or GPL.
- Install: build from source; stella_vslam's installation page names the commit it is
  tested with, which may differ from the tag linked here. Use theirs if the build
  complains.
- Typical build: `cmake -B build -DBUILD_SHARED_LIBS=ON -DG2O_USE_CSPARSE=ON -DG2O_USE_OPENGL=OFF -DG2O_BUILD_APPS=OFF -DG2O_BUILD_EXAMPLES=OFF`.
  Needs `libsuitesparse-dev`.

### FBoW

Fast bag-of-words for recognising places already seen. stella_vslam's replacement for
DBoW2; its vocabulary file is in FBoW's format, not ORB-SLAM3's.

- Source: `third_party/libs/FBoW` (stella-cv's fork), the commit stella_vslam pins.
  Licence: MIT.
- Install: built as part of stella_vslam from `third_party/stella_vslam/3rd/FBoW`; no separate step.

### tinycolormap

Header-only colour maps, used by stella_vslam's viewers.

- Source: `third_party/libs/tinycolormap`, the commit stella_vslam pins. Licence: MIT.
- Install: none; stella_vslam uses the copy in its `3rd/` folder.

### yaml-cpp

YAML reader for C++. stella_vslam reads its configuration with it.

- Install: `sudo apt install libyaml-cpp-dev`
- Source: `third_party/libs/yaml-cpp`, tag `yaml-cpp-0.7.0`. Licence: MIT.

### BehaviorTree.CPP (version 3)

Behaviour-tree engine. Nav2's navigator is a behaviour tree: the XML files that decide when
to plan, follow, recover and retry are run by this library.

- Install: `sudo apt install ros-humble-behaviortree-cpp-v3`
- Source: `third_party/libs/BehaviorTree.CPP`, tag `3.8.7`. Licence: MIT.
- Watch for: Humble's Nav2 needs version 3. Version 4 has a different API and package name.

### OMPL

Open Motion Planning Library. Nav2's Smac planners use its state spaces (Dubins and
Reeds-Shepp curves).

- Install: `sudo apt install libompl-dev` (rosdep does this)
- Source: `third_party/libs/ompl`, tag `1.5.2`. Licence: BSD-3-Clause.

### xtensor (and xsimd)

NumPy-style arrays for C++. Nav2's MPPI controller is written with it.

- Install: `sudo apt install libxtensor-dev libxsimd-dev`
- Source: `third_party/libs/xtensor` (tag `0.23.10`), with `third_party/libs/xtl` (0.7.4)
  and `third_party/libs/xsimd` (7.6.0), which it needs. Licence: BSD-3-Clause.
- Watch for: only needed if you use the MPPI controller. `d1_navigation` uses DWB.

### diffusion_policy

Diffusion models for robot action generation. NoMaD (in the ViNT repository) uses its
network building blocks.

- Source: `third_party/libs/diffusion_policy`. Licence: MIT.
- Install, per ViNT's README: `pip install -e third_party/libs/diffusion_policy`

### diffusers

Hugging Face's diffusion library. NoMaD uses its noise schedulers.

- Install: `pip install diffusers==0.11.1` (the version ViNT pins)
- Source: `third_party/libs/diffusers`, tag `v0.11.1`. Licence: Apache-2.0.

### EfficientNet-PyTorch

The image encoder ViNT and NoMaD build on.

- Install: `pip install efficientnet-pytorch`
- Source: `third_party/libs/EfficientNet-PyTorch`. Licence: Apache-2.0.

### vit-pytorch

Vision Transformer building blocks, used in ViNT's training code.

- Install: `pip install vit-pytorch`
- Source: `third_party/libs/vit-pytorch`. Licence: MIT.

### pytorch-gradual-warmup-lr

Learning-rate warm-up scheduler, used when training ViNT.

- Install: `pip install git+https://github.com/ildoonet/pytorch-gradual-warmup-lr.git`
- Source: `third_party/libs/pytorch-gradual-warmup-lr`. Licence: MIT.

### ultralytics_yolov8 (Rockchip's fork)

Rockchip's fork of Ultralytics YOLOv8 that exports models in the layout the RKNN Model Zoo
and `d1_detection` expect. Used on a PC, not on the robot.

- Source: `third_party/libs/ultralytics_yolov8`. Licence: **AGPL-3.0**; models you train
  or export with it carry Ultralytics' licence terms, which matters for commercial use.
- Use: follow `third_party/rknn_model_zoo/examples/yolov8/README.md`, then convert the
  exported ONNX with RKNN Toolkit2 ([rknn.md](rknn.md)).

### glog and gflags

Google's logging and command-line flag libraries. Ceres needs both.

- Install: `sudo apt install libgoogle-glog-dev libgflags-dev`
- Source: `third_party/libs/glog` (v0.6.0), `third_party/libs/gflags` (v2.2.2). Licence: BSD-3-Clause.

### nlohmann-json

Header-only JSON for C++. Nav2's Smac planner reads its lattice files with it.

- Install: `sudo apt install nlohmann-json3-dev`
- Source: `third_party/libs/nlohmann-json`, tag `v3.10.5`. Licence: MIT.

## Not stored here: install from packages

| Library | Used by | Install |
| --- | --- | --- |
| Boost | OpenVINS, ORB-SLAM3 | `sudo apt install libboost-all-dev` |
| SQLite3 | stella_vslam (map database) | `sudo apt install libsqlite3-dev` |
| SuiteSparse / CXSparse | g2o, Ceres | `sudo apt install libsuitesparse-dev` |
| OpenSSL | ORB-SLAM3 | `sudo apt install libssl-dev` |
| PyTorch, torchvision | ViNT / NoMaD | From pytorch.org for your CUDA version; not usable on the RK3588's GPU |
| ROS 1 (Noetic) | VINS-Mono, ViNT deployment scripts | Needs Ubuntu 20.04, or Docker on 22.04 |
| ROS 2 Humble | Nav2, the controller, this repository's packages | `sudo apt install ros-humble-desktop` or `ros-humble-ros-base` |

## What has been built

`scripts/build_third_party.sh` was run once, on a development PC, against the copies in
this repository with nothing downloaded. That PC runs a much newer toolchain than the
robot's Ubuntu 22.04 (GCC 15 and CMake 4 instead of GCC 11 and CMake 3.22), so this shows
the sources are complete and the script's steps are right, not that the result is
identical on the RK3588.

| Target | Result |
| --- | --- |
| eigen, gflags, glog, ceres, nlohmann-json, xtl, xsimd, xtensor | Built and installed |
| g2o | Built and installed, without CSparse (SuiteSparse was not on that PC). stella_vslam needs the CSparse parts: install `libsuitesparse-dev` first |
| apriltag, behaviortree | Built and installed |
| yaml-cpp 0.7.0 | **Failed on GCC 15**: `uint16_t was not declared` in `src/emitterutils.cpp`. This release predates GCC 13's stricter headers; it is the version Ubuntu 22.04 ships and is expected to build with its GCC 11. On a newer compiler, add `-DCMAKE_CXX_FLAGS="-include cstdint"` |
| opencv, pangolin, fbow, ompl, orbslam3, stella_vslam | **Not built.** They need system packages (OpenGL, Boost, SQLite) that were not on that PC, and OpenCV takes about an hour |

On CMake 4 or newer, old projects also need `export CMAKE_POLICY_VERSION_MINIMUM=3.5`.
Nothing here has been built on an RK3588 or under ROS 2.
