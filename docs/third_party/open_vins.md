# OpenVINS

**Source.** <https://github.com/rpng/open_vins> at `third_party/open_vins`. GPLv3.
Documentation: <https://docs.openvins.com/>.

**What it is.** A visual-inertial odometry system: it fuses camera images with IMU readings
in a filter (MSCKF) to estimate motion **in real metres**, and estimates the camera-IMU
timing offset and calibration as it runs. It supports ROS 1 and ROS 2, runs on CPU, and is
light enough for an RK3588.

**Fit for the stock D1 Ultra: not usable.** It needs IMU data at a few hundred Hz closely
time-aligned with the images. The D1 gives 50 Hz IMU data while walking, and its camera
arrives as a compressed stream with variable delay and no capture timestamps. See
"Why not visual-inertial SLAM" in [PROJECTS.md](../PROJECTS.md).

**When it becomes the right tool.** Add a unit with its own synchronised camera and IMU
(RealSense D435i, OAK-D, or a global-shutter camera with a hardware-triggered IMU). Then
OpenVINS gives metric odometry that can replace leg odometry as Nav2's `odom` source.

**Build outline** (ROS 2 Humble): install Eigen, OpenCV, Boost and Ceres
(`libceres-dev`), link the repository into a workspace and `colcon build`. Then calibrate
the camera-IMU pair with Kalibr and put the results in its config files. Follow
<https://docs.openvins.com/gs-installing.html>.

**What good input looks like.** Global shutter; 20-30 images per second; IMU at 200 Hz or
more; timestamps from the sensor, not from arrival time; camera-IMU extrinsics from Kalibr.
