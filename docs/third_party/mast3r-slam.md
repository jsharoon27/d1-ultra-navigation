# MASt3R-SLAM

**Source.** <https://github.com/rmurai0610/MASt3R-SLAM> at `third_party/MASt3R-SLAM`. See
its LICENSE; it builds on MASt3R, which is released for non-commercial use.

**What it is.** A dense camera SLAM system built on the MASt3R 3D-reconstruction network.
From ordinary video it produces a dense 3D model and camera path, and it does not need the
camera to be calibrated beforehand.

**Fit for this robot: offline only.** It needs a large NVIDIA GPU (the authors report
real-time results on a desktop RTX 4090). It cannot run on an RK3588, and a Jetson Orin NX
is well below what it was demonstrated on.

**How it can still be useful.** Record the robot's camera while walking a space, copy the
recording to a GPU PC, and run MASt3R-SLAM on it to get a dense 3D model of the space:

```bash
ros2 bag record /image_raw            # on the robot's companion computer
# convert the bag to a video or image folder, then on the GPU PC follow the project's README
```

As with any single-camera method the result has no guaranteed real-world scale.

**Paper.** Murai, Dexheimer and Davison, CVPR 2025, <https://arxiv.org/abs/2412.12392>.
