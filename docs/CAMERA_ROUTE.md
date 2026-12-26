# Camera route: what the robot can do as shipped

For a D1 Ultra with only its built-in camera and IMU, and an RK3588 with 8 GB of RAM running
Ubuntu 22.04. No LiDAR needed. For the LiDAR build see [SETUP.md](../SETUP.md).

**Status: the maths and logic are unit-tested (40 tests). Nothing has been run under ROS 2,
on an RK3588 or on the robot. The C++ ORB-SLAM3 node has not been compiled.**

## What each piece gives you

| Capability | Package | Works with stock sensors? |
| --- | --- | --- |
| Drive from ROS 2, read IMU / odometry / battery | `d1_bridge` | Yes |
| Camera images in ROS 2 | `d1_camera` | Yes |
| Know where the robot is, in metres | `d1_tag_localization` | Yes, wherever printed tags are in view now and then |
| Recognise people and objects | `d1_detection` | Yes, on the RK3588's NPU |
| Camera SLAM | `d1_orbslam3` | Experimental: no real-world scale, loses tracking easily |
| Avoid obstacles | - | **No.** One camera cannot measure distance. `object_ahead` from `d1_detection` is a coarse cue for known object types only |
| Plan paths round obstacles (Nav2) | `d1_navigation` | **No**, needs a LiDAR or depth camera |

Honest summary: with stock sensors you get reliable **positioning in a prepared space** and
**object recognition**. Autonomous navigation that avoids arbitrary obstacles needs a range
sensor; the 2D LiDAR build in SETUP.md is the cheapest way to get it.

## 1. Decide where the software runs

AGIBOT advises against extra workloads on the robot's own computer, and its FAQ recommends
a separate board connected by Ethernet. The motion controller that keeps the robot balanced
runs there; starving it of CPU can make the robot fall.

- **Preferred:** a second board (an RK3588 board works) wired to the robot. Follow sections
  3 and 4 of SETUP.md for its software and network.
- **On the robot's own computer:** possible for the lighter pieces if you are careful.
  1. Copy `scripts/check_robot.sh` to the robot and run it. It only reads; it changes
     nothing. It reports free memory, which core the motion controller uses, and NPU state.
  2. Start everything through `scripts/run_limited.sh`, which keeps your programs on cores
     0-5 at low priority, away from the controller.
  3. Watch `top` while the robot walks. If `mc_ctrl` cannot get its core, stop.

Rules of thumb for free memory (not measured limits):

| Free RAM | Run |
| --- | --- |
| Under 1 GB | Nothing extra on that computer |
| 1-2 GB | Bridge, camera, AprilTag localisation |
| 2-4 GB | Add NPU object detection |
| 4 GB+ | ORB-SLAM3 is worth trying |

## 2. Install

On Ubuntu 22.04 with ROS 2 Humble (SETUP.md section 3 covers the base install):

```bash
sudo apt install ros-humble-vision-msgs ros-humble-cv-bridge ros-humble-camera-calibration \
     python3-opencv python3-numpy python3-yaml gstreamer1.0-plugins-good \
     gstreamer1.0-plugins-bad gstreamer1.0-libav
cd ~/d1_ws && colcon build --symlink-install \
     --packages-select d1_bridge d1_camera d1_tag_localization d1_detection d1_bringup
source install/setup.bash
```

`d1_orbslam3` is left out on purpose; build it later if you want the experiment (section 7).

## 3. See the camera

```bash
ros2 launch d1_camera camera.launch.py
ros2 topic hz /image_raw          # expect about 15
```

The stream is `rtsp://<robot-ip>:8554/test` (H.264). The default address assumes Ethernet;
change `url` in `d1_camera/config/d1_camera.yaml` for Wi-Fi (`192.168.234.1`). If it will
not open, set `backend: "ffmpeg"`.

Images are published at 640x360 and 15 frames per second to keep the load down. They are
stamped when decoded, so they trail reality by the stream delay (typically 0.1-0.3 s).

The full guide to this node, with a stream check that needs no ROS, every setting, viewing
from a laptop and troubleshooting, is [CAMERA_NODE.md](CAMERA_NODE.md).

## 4. Calibrate the camera (required for tags and SLAM)

Without this the node publishes a guessed calibration and positions will be wrong. This is
the short version; [CAMERA_CALIBRATION.md](CAMERA_CALIBRATION.md) has the full method, a
no-screen alternative, and how to check the result.

1. Print a checkerboard (for example 9x7 squares, 25 mm each) and glue it to something flat.
2. Run the calibrator and move the board around the whole view, near and far, tilted:

   ```bash
   ros2 run camera_calibration cameracalibrator --size 8x6 --square 0.025 \
        --no-service-check --ros-args -r image:=/image_raw
   ```

   `--size` counts inner corners (one less than the squares in each direction).
3. Click **Calibrate**, then **Save**. Unpack `/tmp/calibrationdata.tar.gz`; the file you
   need is `ost.yaml`. Keep it somewhere permanent, for example `~/d1_camera_calibration.yaml`.
4. Pass it from now on: `calibration_file:=$HOME/d1_camera_calibration.yaml`.

Calibrate at the published size (640x360). The node rescales the numbers if you later
publish a different size with the same shape.

## 5. Localise with AprilTags

Short version. Planning the layout, printing, measuring, testing, expected accuracy and
troubleshooting are in [APRILTAG_LOCALISATION.md](APRILTAG_LOCALISATION.md).

1. Print tags with `python3 scripts/make_apriltags.py --ids 0-5 --size 0.16 --out tags.pdf`
   at 100% scale. Measure the black square after printing.
2. Fix them flat on walls at about the camera's height, spread so one is usually in view.
3. Choose a map origin and write each tag's position in a copy of
   `d1_tag_localization/config/tags_example.yaml`. The comments there explain the angles.
4. Measure where the camera lens sits relative to the centre of the robot's body.
5. Run:

   ```bash
   ros2 launch d1_bringup camera_route.launch.py \
        calibration_file:=$HOME/d1_camera_calibration.yaml \
        tag_map_file:=$HOME/tags.yaml camera_x:=0.30 camera_z:=0.05
   ros2 service call /stand_up std_srvs/srv/Trigger
   ros2 topic echo /tag_pose
   ```

The node publishes the `map -> odom` transform, so the robot's pose in the map is available
through TF like with any other localiser. Between tag sightings the robot's leg odometry
carries the position; how far it can go without a tag depends on that odometry's drift,
which you should measure (SETUP.md section 5).

Tags that appear narrower than 45 pixels, or are seen more than 60 degrees off square, are
ignored, because position accuracy falls quickly beyond that. For a 16 cm tag that is about
`fx * 0.16 / 45` metres, where `fx` is the first number of `camera_matrix` in the
calibration: roughly 1.5 m for a wide lens at 640x360. Pairs of tags reach further.

## 6. Detect objects on the NPU

Full guide: [NPU_OBJECT_DETECTION.md](NPU_OBJECT_DETECTION.md).

Needs three things on the board; see [third_party/rknn.md](third_party/rknn.md):
Rockchip's runtime library, the `rknn_toolkit_lite2` Python package, and a YOLOv8 model
converted to `.rknn` for RK3588 (the conversion is done on a PC, not on the board).

```bash
ros2 launch d1_bringup camera_route.launch.py model_path:=$HOME/models/yolov8n.rknn
ros2 topic echo /detections
```

`/object_ahead` turns true when a watched class (people by default) fills much of the middle
of the view. It is a hint from box size, not a distance, and it sees only the object types
the model knows. Do not rely on it as a safety stop.

## 7. Experiment with ORB-SLAM3

Short version. Building, a no-ROS first test on recorded video, how to move the robot, real
scale, tuning and troubleshooting are in [ORBSLAM3_CAMERA.md](ORBSLAM3_CAMERA.md).

1. Build ORB-SLAM3: [ORB_SLAM3/Thirdparty/guides/README.md](../ORB_SLAM3/Thirdparty/guides/README.md).
2. Make a settings file from your calibration:

   ```bash
   ros2 run d1_camera calib_to_orbslam ~/d1_camera_calibration.yaml 640 360 15 > ~/D1_camera.yaml
   ```

3. Build and run the node:

   ```bash
   cd ~/d1_ws && colcon build --packages-select d1_orbslam3 && source install/setup.bash
   ros2 launch d1_bringup camera_route.launch.py \
        vocabulary_file:=$HOME/d1_ws/src/ORB_SLAM3/Vocabulary/ORBvoc.txt \
        orbslam_settings_file:=$HOME/D1_camera.yaml
   ros2 topic echo /orb_state        # 2 means tracking
   ```

Start by recording the camera while you carry or drive the robot, and replay the recording
(`ros2 bag record /image_raw`, then `ros2 bag play`). That tests tracking without risking the
robot. Expect: several seconds of sideways motion needed before it initialises, lost
tracking on fast turns and blank walls, and positions in arbitrary units rather than metres.

## Frames

```
map --(d1_tag_localization)--> odom --(d1_bridge)--> base_link --(static)--> camera_optical_frame
orb_map --(d1_orbslam3)--> orb_camera        (separate, unscaled; not connected to map)
```
