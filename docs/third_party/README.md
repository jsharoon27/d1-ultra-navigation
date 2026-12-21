# Third-party project guides

One guide per outside project linked under `third_party/` at the top of the repository.
Guides for ORB-SLAM3 and its own libraries (DBoW2, g2o, Sophus, Pangolin, OpenCV, Eigen)
are in [ORB_SLAM3/Thirdparty/guides](../../ORB_SLAM3/Thirdparty/guides).

Fetch the sources (they are git submodules, pinned to exact commits):

```bash
git submodule update --init --depth 1                       # all of them
git submodule update --init --depth 1 third_party/sllidar_ros2   # or just one
```

`rknn-toolkit2` is large (well over 1 GB); fetch it only if you need it.

| Guide | Project | Needed for |
| --- | --- | --- |
| [agibot-sdk.md](agibot-sdk.md) | AGIBOT D1 SDK | Everything |
| [rknn.md](rknn.md) | RKNN Toolkit2 and Model Zoo | `d1_detection` |
| [apriltag.md](apriltag.md) | AprilTag | `d1_tag_localization` (reference) |
| [navigation2.md](navigation2.md) | Nav2 | `d1_navigation` |
| [slam_toolbox.md](slam_toolbox.md) | slam_toolbox | `d1_navigation` |
| [sllidar_ros2.md](sllidar_ros2.md) | Slamtec LiDAR driver | `d1_navigation` |
| [stella_vslam.md](stella_vslam.md) | stella_vslam | Alternative camera SLAM |
| [open_vins.md](open_vins.md) | OpenVINS | Camera + IMU odometry, with added hardware |
| [vins-mono.md](vins-mono.md) | VINS-Mono | Reference only |
| [vint.md](vint.md) | ViNT / NoMaD | Reference only (needs a GPU) |
| [mast3r-slam.md](mast3r-slam.md) | MASt3R-SLAM | Offline, on a GPU PC |
| [agibot-controller-ros2.md](agibot-controller-ros2.md) | AgiBot_D1_Controller_ROS2 | An alternative to `d1_bridge` |
| [libraries.md](libraries.md) | The libraries these projects depend on (`third_party/libs/`) | Building any of the above from source |

Papers for all of them are in [../PUBLICATIONS.md](../PUBLICATIONS.md).

Licences are stated as I understand them; each project's own LICENSE file is the authority.
