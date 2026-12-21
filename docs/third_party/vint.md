# ViNT / NoMaD (visualnav-transformer)

**Source.** <https://github.com/robodhruv/visualnav-transformer> at
`third_party/visualnav-transformer`. See its LICENSE.

**What it is.** Learned camera-only navigation from Berkeley: the GNM, ViNT and NoMaD
models. Instead of building a geometric map, the robot is driven once along a route to
record a chain of images; afterwards a neural network looks at the live image and outputs
short-range motion towards the next image in the chain. NoMaD adds exploration and some
learned obstacle avoidance.

**Fit for this robot: not on the RK3588.**
- The models run with PyTorch on an NVIDIA GPU; the authors deploy on Jetson Orin boards.
  The RK3588's NPU cannot run them as published.
- The deployment scripts are written for ROS 1.
- The avoidance is learned behaviour, not a measured guarantee. It should sit behind a real
  range-based safety stop.

**When it becomes relevant.** If a Jetson Orin is added, this is the most direct route to
navigation with only the built-in camera: output velocities go to `d1_bridge` on `cmd_vel`.
It would need a ROS 2 adaptation of the deployment code and testing at low speed.

**Paper.** Shah et al., "ViNT: A Foundation Model for Visual Navigation", CoRL 2023,
<https://arxiv.org/abs/2306.14846>.
