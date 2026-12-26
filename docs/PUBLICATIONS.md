# Publications behind the projects

The papers each project asks you to cite, plus the papers its main methods come from.
Nine of them are stored in [papers](papers), because their authors published them under
Creative Commons licences that allow copying. The rest are linked: I checked each one's
licence, and it does not let anyone but the publisher re-distribute the PDF. Every arXiv
link is free to read, and `python3 scripts/fetch_papers.py` downloads them all for your
own use.

**How this list was checked.** Every arXiv number below was looked up on arXiv and its
title and authors matched. Entries without an arXiv link (venue, volume, pages, year) are
written from memory and should be checked against the publisher before you cite them.

## ORB-SLAM3

| Paper | Where |
| --- | --- |
| C. Campos, R. Elvira, J. J. Gómez Rodríguez, J. M. M. Montiel, J. D. Tardós. "ORB-SLAM3: An Accurate Open-Source Library for Visual, Visual-Inertial and Multi-Map SLAM." IEEE Transactions on Robotics, 2021. | <https://arxiv.org/abs/2007.11898> |
| R. Mur-Artal, J. D. Tardós. "ORB-SLAM2: an Open-Source SLAM System for Monocular, Stereo and RGB-D Cameras." IEEE Transactions on Robotics, 2017. | <https://arxiv.org/abs/1610.06475> |
| R. Mur-Artal, J. M. M. Montiel, J. D. Tardós. "ORB-SLAM: a Versatile and Accurate Monocular SLAM System." IEEE Transactions on Robotics, 2015. | <https://arxiv.org/abs/1502.00956> |
| D. Gálvez-López, J. D. Tardós. "Bags of Binary Words for Fast Place Recognition in Image Sequences." IEEE Transactions on Robotics, 2012. (DBoW2) | IEEE Xplore |
| R. Kümmerle, G. Grisetti, H. Strasdat, K. Konolige, W. Burgard. "g2o: A General Framework for Graph Optimization." ICRA 2011. | IEEE Xplore |
| E. Rublee, V. Rabaud, K. Konolige, G. Bradski. "ORB: an efficient alternative to SIFT or SURF." ICCV 2011. | IEEE Xplore |
| J. Kannala, S. Brandt. "A Generic Camera Model and Calibration Method for Conventional, Wide-Angle, and Fish-Eye Lenses." IEEE PAMI, 2006. (the fisheye model) | IEEE Xplore |

## OpenVINS

| Paper | Where |
| --- | --- |
| P. Geneva, K. Eckenhoff, W. Lee, Y. Yang, G. Huang. "OpenVINS: A Research Platform for Visual-Inertial Estimation." ICRA 2020. | <https://docs.openvins.com> (project site lists the PDF) |
| A. I. Mourikis, S. I. Roumeliotis. "A Multi-State Constraint Kalman Filter for Vision-aided Inertial Navigation." ICRA 2007. (the MSCKF it implements) | IEEE Xplore |

## VINS-Mono

| Paper | Where |
| --- | --- |
| T. Qin, P. Li, S. Shen. "VINS-Mono: A Robust and Versatile Monocular Visual-Inertial State Estimator." IEEE Transactions on Robotics, 2018. | <https://arxiv.org/abs/1708.03852> |
| C. Forster, L. Carlone, F. Dellaert, D. Scaramuzza. "On-Manifold Preintegration for Real-Time Visual-Inertial Odometry." IEEE Transactions on Robotics, 2017. (IMU preintegration) | <https://arxiv.org/abs/1512.02363> |

## stella_vslam

stella_vslam is the community continuation of OpenVSLAM.

| Paper | Where |
| --- | --- |
| S. Sumikura, M. Shibuya, K. Sakurada. "OpenVSLAM: A Versatile Visual SLAM Framework." ACM Multimedia 2019. | <https://arxiv.org/abs/1910.01122> |

## ViNT and NoMaD

| Paper | Where |
| --- | --- |
| D. Shah, A. Sridhar, N. Dashora, K. Stachowicz, K. Black, N. Hirose, S. Levine. "ViNT: A Foundation Model for Visual Navigation." CoRL 2023. | <https://arxiv.org/abs/2306.14846> |
| A. Sridhar, D. Shah, C. Glossop, S. Levine. "NoMaD: Goal Masked Diffusion Policies for Navigation and Exploration." ICRA 2024. | <https://arxiv.org/abs/2310.07896> |
| D. Shah, A. Sridhar, A. Bhorkar, N. Hirose, S. Levine. "GNM: A General Navigation Model to Drive Any Robot." ICRA 2023. | <https://arxiv.org/abs/2210.03370> |
| C. Chi et al. "Diffusion Policy: Visuomotor Policy Learning via Action Diffusion." RSS 2023. | <https://arxiv.org/abs/2303.04137> |
| M. Tan, Q. V. Le. "EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks." ICML 2019. | <https://arxiv.org/abs/1905.11946> |
| A. Dosovitskiy et al. "An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale." ICLR 2021. | <https://arxiv.org/abs/2010.11929> |

## Nav2 and ROS 2

| Paper | Where |
| --- | --- |
| S. Macenski, F. Martín, R. White, J. Ginés Clavero. "The Marathon 2: A Navigation System." IROS 2020. | <https://arxiv.org/abs/2003.00368> |
| S. Macenski, T. Moore, D. Lu, A. Merzlyakov, M. Ferguson. "From the Desks of ROS Maintainers: A Survey of Modern & Capable Mobile Robotics Algorithms in the Robot Operating System 2." Robotics and Autonomous Systems, 2023. | <https://arxiv.org/abs/2307.15236> |
| S. Macenski, M. Booker, J. Wallace, T. Fischer. "Open-Source, Cost-Aware Kinematically Feasible Planning for Mobile and Surface Robotics." (the Smac planners) | <https://arxiv.org/abs/2401.13078> |
| S. Macenski, S. Singh, F. Martín, J. Ginés. "Regulated Pure Pursuit for Robot Path Tracking." Autonomous Robots, 2023. | <https://arxiv.org/abs/2305.20026> |
| S. Macenski, T. Foote, B. Gerkey, C. Lalancette, W. Woodall. "Robot Operating System 2: Design, Architecture, and Uses In The Wild." Science Robotics, 2022. | <https://arxiv.org/abs/2211.07752> |
| M. Colledanchise, P. Ögren. "Behavior Trees in Robotics and AI: An Introduction." CRC Press, 2018. | <https://arxiv.org/abs/1709.00084> |
| D. Fox, W. Burgard, S. Thrun. "The Dynamic Window Approach to Collision Avoidance." IEEE Robotics & Automation Magazine, 1997. (the idea behind the DWB controller) | IEEE Xplore |
| D. Fox. "KLD-Sampling: Adaptive Particle Filters." NIPS 2001. (used by AMCL) | NeurIPS proceedings |
| I. A. Şucan, M. Moll, L. E. Kavraki. "The Open Motion Planning Library." IEEE Robotics & Automation Magazine, 2012. | <https://ompl.kavrakilab.org> |
| S. Thrun, W. Burgard, D. Fox. "Probabilistic Robotics." MIT Press, 2005. (book; localisation and mapping background) | Publisher |

## slam_toolbox (used by `d1_navigation`)

| Paper | Where |
| --- | --- |
| S. Macenski, I. Jambrecic. "SLAM Toolbox: SLAM for the dynamic world." Journal of Open Source Software, 2021. | <https://joss.theoj.org> (open access) |

## AprilTag (used by `d1_tag_localization`)

| Paper | Where |
| --- | --- |
| E. Olson. "AprilTag: A robust and flexible visual fiducial system." ICRA 2011. | <https://april.eecs.umich.edu/papers> |
| J. Wang, E. Olson. "AprilTag 2: Efficient and robust fiducial detection." IROS 2016. | <https://april.eecs.umich.edu/papers> |
| M. Krogius, A. Haggenmiller, E. Olson. "Flexible Layouts for Fiducial Tags." IROS 2019. | <https://april.eecs.umich.edu/papers> |

## Camera calibration

| Paper | Where |
| --- | --- |
| Z. Zhang. "A Flexible New Technique for Camera Calibration." IEEE PAMI, 2000. | Microsoft Research technical report MSR-TR-98-71 (free) |

## MASt3R-SLAM (linked in this repository, not in the list above)

| Paper | Where |
| --- | --- |
| R. Murai, E. Dexheimer, A. J. Davison. "MASt3R-SLAM: Real-Time Dense SLAM with 3D Reconstruction Priors." CVPR 2025. | <https://arxiv.org/abs/2412.12392> |

## More on ORB-SLAM3's parts

| Paper | Where |
| --- | --- |
| Raul Mur-Artal, Juan D. Tardos. "Visual-Inertial Monocular SLAM with Map Reuse." | <https://arxiv.org/abs/1610.05949> |
| Carlos Campos, José M. M. Montiel, Juan D. Tardós. "Inertial-Only Optimization for Visual-Inertial Initialization." | <https://arxiv.org/abs/2003.05766> |
| Richard Elvira, Juan D. Tardós, J. M. M. Montiel. "ORBSLAM-Atlas: a robust and accurate multi-map system." | <https://arxiv.org/abs/1908.11585> |

## Mathematics and proofs behind state estimation

The two papers by Solà are stored in [papers](papers); they derive the rotation, Lie-group
and error-state Kalman filter mathematics that every SLAM system above relies on, with
full proofs.

| Paper | Where |
| --- | --- |
| Joan Solà. "Quaternion kinematics for the error-state Kalman filter." (stored) | <https://arxiv.org/abs/1711.02508> |
| Joan Solà, Jeremie Deray, Dinesh Atchuthan. "A micro Lie theory for state estimation in robotics." (stored) | <https://arxiv.org/abs/1812.01537> |
| Cesar Cadena, Luca Carlone, Henry Carrillo et al.. "Past, Present, and Future of Simultaneous Localization And Mapping: Towards the Robust-Perception Age." | <https://arxiv.org/abs/1606.05830> |

## Other SLAM and odometry systems mentioned in this project

| Paper | Where |
| --- | --- |
| Zachary Teed, Jia Deng. "DROID-SLAM: Deep Visual SLAM for Monocular, Stereo, and RGB-D Cameras." | <https://arxiv.org/abs/2108.10869> |
| Zachary Teed, Lahav Lipson, Jia Deng. "Deep Patch Visual Odometry." | <https://arxiv.org/abs/2208.04726> |
| Vincent Leroy, Yohann Cabon, Jérôme Revaud. "Grounding Image Matching in 3D with MASt3R." | <https://arxiv.org/abs/2406.09756> |
| Shuzhe Wang, Vincent Leroy, Yohann Cabon, Boris Chidlovskii, Jerome Revaud. "DUSt3R: Geometric 3D Vision Made Easy." | <https://arxiv.org/abs/2312.14132> |
| Tong Qin, Jie Pan, Shaozu Cao, Shaojie Shen. "A General Optimization-based Framework for Local Odometry Estimation with Multiple Sensors." | <https://arxiv.org/abs/1901.03638> |
| Antoni Rosinol, Marcus Abate, Yun Chang, Luca Carlone. "Kimera: an Open-Source Library for Real-Time Metric-Semantic Localization and Mapping." | <https://arxiv.org/abs/1910.02490> |
| Jakob Engel, Vladlen Koltun, Daniel Cremers. "Direct Sparse Odometry." | <https://arxiv.org/abs/1607.02565> |
| Daniel DeTone, Tomasz Malisiewicz, Andrew Rabinovich. "SuperPoint: Self-Supervised Interest Point Detection and Description." | <https://arxiv.org/abs/1712.07629> |
| Ignacio Vizzo, Tiziano Guadagnino, Benedikt Mersch et al.. "KISS-ICP: In Defense of Point-to-Point ICP -- Simple, Accurate, and Robust Registration If Done the Right Way." | <https://arxiv.org/abs/2209.15397> |
| Wei Xu, Yixi Cai, Dongjiao He, Jiarong Lin, Fu Zhang. "FAST-LIO2: Fast Direct LiDAR-inertial Odometry." | <https://arxiv.org/abs/2107.06829> |
| Tixiao Shan, Brendan Englot, Drew Meyers et al.. "LIO-SAM: Tightly-coupled Lidar Inertial Odometry via Smoothing and Mapping." | <https://arxiv.org/abs/2007.00258> |

## Legged robots: control, learning and state estimation

| Paper | Where |
| --- | --- |
| Donghyun Kim, Jared Di Carlo, Benjamin Katz, Gerardo Bledt, Sangbae Kim. "Highly Dynamic Quadruped Locomotion via Whole-Body Impulse Control and Model Predictive Control." | <https://arxiv.org/abs/1909.06586> |
| Nikita Rudin, David Hoeller, Philipp Reist, Marco Hutter. "Learning to Walk in Minutes Using Massively Parallel Deep Reinforcement Learning." | <https://arxiv.org/abs/2109.11978> |
| Joonho Lee, Jemin Hwangbo, Lorenz Wellhausen, Vladlen Koltun, Marco Hutter. "Learning Quadrupedal Locomotion over Challenging Terrain." | <https://arxiv.org/abs/2010.11251> |
| Ashish Kumar, Zipeng Fu, Deepak Pathak, Jitendra Malik. "RMA: Rapid Motor Adaptation for Legged Robots." | <https://arxiv.org/abs/2107.04034> |
| Gabriel B Margolis, Pulkit Agrawal. "Walk These Ways: Tuning Robot Control for Generalization with Multiplicity of Behavior." (stored) | <https://arxiv.org/abs/2212.03238> |
| Ross Hartley, Maani Ghaffari, Ryan M. Eustice, Jessy W. Grizzle. "Contact-Aided Invariant Extended Kalman Filtering for Robot State Estimation." | <https://arxiv.org/abs/1904.09251> |
| Ross Hartley, Josh Mangelson, Lu Gan et al.. "Legged Robot State-Estimation Through Combined Forward Kinematic and Preintegrated Contact Factors." | <https://arxiv.org/abs/1712.05873> |

## Object detection and diffusion models

| Paper | Where |
| --- | --- |
| Joseph Redmon, Santosh Divvala, Ross Girshick, Ali Farhadi. "You Only Look Once: Unified, Real-Time Object Detection." | <https://arxiv.org/abs/1506.02640> |
| Joseph Redmon, Ali Farhadi. "YOLOv3: An Incremental Improvement." | <https://arxiv.org/abs/1804.02767> |
| Alexey Bochkovskiy, Chien-Yao Wang, Hong-Yuan Mark Liao. "YOLOv4: Optimal Speed and Accuracy of Object Detection." | <https://arxiv.org/abs/2004.10934> |
| Jonathan Ho, Ajay Jain, Pieter Abbeel. "Denoising Diffusion Probabilistic Models." | <https://arxiv.org/abs/2006.11239> |

## Theses

Linked only: universities let you read and download these, not re-publish them.

| Thesis | Where | Checked |
| --- | --- | --- |
| B. G. Katz. "A low cost modular actuator for dynamic robots." S.M. thesis, MIT, 2018. The actuator design and the position / velocity / kp / kd / torque command that robot-dog motors use. | <https://dspace.mit.edu/handle/1721.1/118671> | Record found |
| D. Gálvez-López. "Place and Object Recognition for Real-time Visual Mapping." PhD thesis, Universidad de Zaragoza, 2013. (DBoW2) | <https://zaguan.unizar.es/record/10463> | Record found |
| R. Mur-Artal. PhD thesis on ORB-SLAM, Universidad de Zaragoza, 2017. | Search <https://zaguan.unizar.es> | Not found in my search; title not confirmed |
| M. Bloesch. PhD thesis on state estimation for legged robots, ETH Zurich. | Search <https://www.research-collection.ethz.ch> | From memory, not checked |
| E. Olson. PhD thesis on robust robotic mapping, MIT, 2008. | Search <https://dspace.mit.edu> | From memory, not checked |

## Projects with no paper

| Project | Cite as |
| --- | --- |
| RKNN Toolkit2 and RKNN Model Zoo | Software, Rockchip; cite the repository |
| YOLOv8 | Software, Ultralytics (G. Jocher et al., 2023); it has no paper, so cite the repository |
| Ceres Solver | Software: S. Agarwal, K. Mierle and the Ceres Solver Team, <http://ceres-solver.org> |
| AgiBot_D1_Controller_ROS2 | Software; cite the repository |
| AGIBOT D1 SDK | Software, AGIBOT; cite the repository |
| Pangolin, Sophus, FBoW, yaml-cpp, BehaviorTree.CPP | Software; cite the repositories |

## Manufacturer guides

| Guide | Where | Stored here? |
| --- | --- | --- |
| AGIBOT D1 SDK documentation (API, deployment, FAQ, camera stream) | `third_party/agibot_sdk/docs/` | Yes, with the SDK (BSD-3-Clause) |
| RKNN Model Zoo guides and per-model READMEs | `third_party/rknn_model_zoo/` | Yes (Apache-2.0) |
| Ceres, g2o, OMPL, BehaviorTree.CPP, OpenCV, Eigen, Nav2 documentation sources | In each project's `doc` or `docs` folder | Yes, with each project |
| RKNN Toolkit2 user guide and API reference PDFs | `third_party/rknn-toolkit2/doc/` after fetching the link | No: Rockchip's licence limits them to internal use |
| RK3588 datasheet and Technical Reference Manual | See [RK3588_MANUAL.md](RK3588_MANUAL.md), section 15 | No: Rockchip's copyright |
| EtherCAT brochure, protocol poster, ETG.1000, ETG.6010 | See [ETHERCAT_LEG_MOTOR_MANUAL.md](ETHERCAT_LEG_MOTOR_MANUAL.md), section 15 | No: EtherCAT Technology Group's copyright |
| CiA 402 drive profile | <https://www.can-cia.org> | No: CAN in Automation's copyright |

## Reading order for this robot

1. "The Marathon 2" and the ROS 2 survey: how the navigation stack fits together.
2. "SLAM Toolbox": the mapping used in the 2D LiDAR build.
3. ORB-SLAM (2015), then ORB-SLAM3: camera SLAM and why a single camera has no scale.
4. VINS-Mono or OpenVINS: what a synchronised camera-IMU unit would add.
5. ViNT and NoMaD: where learned, map-free navigation is heading; needs a GPU.
