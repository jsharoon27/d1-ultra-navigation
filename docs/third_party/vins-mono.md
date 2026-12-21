# VINS-Mono

**Source.** <https://github.com/HKUST-Aerial-Robotics/VINS-Mono> at
`third_party/VINS-Mono`. GPLv3.

**What it is.** A widely cited monocular visual-inertial SLAM system: one camera plus an
IMU, optimisation-based, with loop closure. It recovers real-world scale from the IMU.

**Fit for this robot: reference only.**
- It is written for **ROS 1** (Kinetic / Melodic). It does not build on ROS 2 Humble
  without a port; community ROS 2 ports exist but are not maintained by the authors.
- It needs the same fast, synchronised IMU that the stock D1 cannot provide (see
  [open_vins.md](open_vins.md)).

**If you want this approach** with added hardware, prefer OpenVINS (native ROS 2), or the
authors' successor VINS-Fusion. The value of VINS-Mono today is its paper and code as a
clear explanation of visual-inertial initialisation and sliding-window optimisation.

**Paper.** Qin, Li and Shen, IEEE Transactions on Robotics 2018,
<https://arxiv.org/abs/1708.03852>.
