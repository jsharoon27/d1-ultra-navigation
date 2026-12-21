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

The robot packages (`d1_bridge`, `d1_navigation`) use, but do not include, AGIBOT's SDK:
https://github.com/AgibotTech/agibot_D1_Edu-Ultra (BSD-3-Clause).
