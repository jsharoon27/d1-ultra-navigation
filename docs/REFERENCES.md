# Official documents and references

Links to the primary sources. Vendor manuals and papers are linked rather than copied here
because they are their owners' copyright. AGIBOT's SDK documentation is the exception: it is
BSD-licensed and comes with the SDK under `third_party/agibot_sdk/docs`.

## The robot

| Document | Where |
| --- | --- |
| AGIBOT D1 Edu / Ultra SDK, with API reference, deployment guide, FAQ, camera stream guide | <https://github.com/AgibotTech/agibot_D1_Edu-Ultra> (`docs/`), also `third_party/agibot_sdk/docs` |
| D1 Ultra product page and downloads | <https://agibot.com/products/D1Ultra> |

Key facts taken from the SDK documents, with the file each comes from:

| Fact | Source file |
| --- | --- |
| D1 Ultra and D1 Edu are SDK model `ZSL-1`; high-level and low-level control | `docs/about.md` |
| Robot IP `192.168.234.1` on Wi-Fi, `192.168.168.168` on Ethernet (no DHCP) | `docs/deploy.md` |
| `target_ip` and `SDK_CLIENT_IP` settings on the robot; reset by firmware updates | `docs/deploy.md` |
| No ROS interface is provided | `docs/faq.md` |
| Robot lies down if it receives no SDK data for 3 s | `docs/faq.md` |
| SDK control overrides the handheld remote | `docs/faq.md` |
| No low-battery protection under SDK control | `docs/faq.md` |
| State at 50 Hz (high level) or 500 Hz (low level); the two cannot be used together | `docs/faq.md` |
| IMU data is raw; a better IMU is advised where accuracy matters | `docs/faq.md` |
| Velocity ranges and minimums of `move()`; return codes; control modes | `docs/api_zsl-1.md` |
| Camera stream `rtsp://<robot-ip>:8554/test`, H.264 | `docs/video.md` |

## ROS 2 and navigation

| Document | Where |
| --- | --- |
| ROS 2 Humble documentation | <https://docs.ros.org/en/humble/> |
| Nav2 documentation (concepts, configuration guide, tuning) | <https://docs.nav2.org/> |
| Nav2 Collision Monitor configuration | <https://docs.nav2.org/configuration/packages/configuring-collision-monitor.html> |
| slam_toolbox | <https://github.com/SteveMacenski/slam_toolbox> |
| Coordinate frame conventions (`map`, `odom`, `base_link`) | REP 105, <https://www.ros.org/reps/rep-0105.html> |
| Units and axis conventions | REP 103, <https://www.ros.org/reps/rep-0103.html> |
| Camera calibration tool | <https://docs.ros.org/en/humble/p/camera_calibration/> |

## RK3588 and the NPU

| Document | Where |
| --- | --- |
| RK3588 datasheet and Technical Reference Manual | Rockchip and board makers; see section 15 of [RK3588_MANUAL.md](RK3588_MANUAL.md) |
| RKNN Toolkit2 user guides and API reference (PDFs) | <https://github.com/airockchip/rknn-toolkit2> (`doc/`) |
| RKNN Model Zoo, YOLOv8 example | <https://github.com/airockchip/rknn_model_zoo> (`examples/yolov8`) |

## Leg motors and EtherCAT

AGIBOT does not publish the D1's internal motor bus. See
[ETHERCAT_LEG_MOTOR_MANUAL.md](ETHERCAT_LEG_MOTOR_MANUAL.md).

| Document | Where |
| --- | --- |
| AGIBOT D1 low-level (joint) API | `third_party/agibot_sdk/docs/api_zsl-1.md` |
| EtherCAT technology brochure (ETG) | <https://www.ethercat.org/download/documents/ETG_Brochure_EN.pdf> |
| EtherCAT Device Protocol poster (ETG) | <https://www.ethercat.org/download/documents/EtherCAT_Device_Protocol_Poster.pdf> |
| ETG.1000 specification, ETG.6010 CiA 402 directive | <https://www.ethercat.org> (download area) |
| CiA 402 drive profile | <https://www.can-cia.org> |
| SOEM open EtherCAT master | <https://github.com/OpenEtherCATsociety/SOEM> |

## Sensors

| Document | Where |
| --- | --- |
| Slamtec RPLIDAR ROS 2 driver | <https://github.com/Slamtec/sllidar_ros2> |
| AprilTag library and tag images | <https://github.com/AprilRobotics/apriltag>, <https://github.com/AprilRobotics/apriltag-imgs> |
| OpenCV camera calibration tutorial | <https://docs.opencv.org/4.5.4/dc/dbb/tutorial_py_calibration.html> |

## Papers behind the methods

| Method | Paper |
| --- | --- |
| ORB-SLAM3 | Campos et al., "ORB-SLAM3: An Accurate Open-Source Library for Visual, Visual-Inertial and Multi-Map SLAM", IEEE T-RO 2021, <https://arxiv.org/abs/2007.11898> |
| DBoW2 | Gálvez-López and Tardós, "Bags of Binary Words for Fast Place Recognition in Image Sequences", IEEE T-RO 2012 |
| g2o | Kümmerle et al., "g2o: A General Framework for Graph Optimization", ICRA 2011 |
| OpenVINS | Geneva et al., "OpenVINS: A Research Platform for Visual-Inertial Estimation", ICRA 2020; docs at <https://docs.openvins.com/> |
| VINS-Mono | Qin, Li and Shen, "VINS-Mono: A Robust and Versatile Monocular Visual-Inertial State Estimator", IEEE T-RO 2018, <https://arxiv.org/abs/1708.03852> |
| AprilTag | Olson, "AprilTag: A robust and flexible visual fiducial system", ICRA 2011 |
| slam_toolbox | Macenski and Jambrecic, "SLAM Toolbox: SLAM for the dynamic world", JOSS 2021 |
| Nav2 | Macenski et al., "The Marathon 2: A Navigation System", IROS 2020 |
| FAST-LIO2 | Xu et al., "FAST-LIO2: Fast Direct LiDAR-inertial Odometry", IEEE T-RO 2022, <https://arxiv.org/abs/2107.06829> |
| ViNT | Shah et al., "ViNT: A Foundation Model for Visual Navigation", CoRL 2023, <https://arxiv.org/abs/2306.14846> |
| MASt3R-SLAM | Murai, Dexheimer and Davison, "MASt3R-SLAM: Real-Time Dense SLAM with 3D Reconstruction Priors", CVPR 2025, <https://arxiv.org/abs/2412.12392> |
