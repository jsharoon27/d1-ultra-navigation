# Build and install guide: AGIBOT D1 Ultra with an RK3588

One document that takes an RK3588 computer from a bare operating system to the robot
driving, seeing, localising and (with a LiDAR) mapping and navigating. It replaces nothing:
[SETUP.md](../SETUP.md) and [CAMERA_ROUTE.md](CAMERA_ROUTE.md) explain each feature in more
depth, and this guide links to them.

**Status: untested on hardware.** The Python packages pass their 43 unit tests on a PC and
part of the library build script was run on a PC. Nothing in this guide has been run on an
RK3588, under ROS 2, or on the robot. Treat your first pass through it as testing, keep the
robot on a stand, and expect to fix small things.

## 0. Choose where the software runs

| Option | When | Notes |
| --- | --- | --- |
| **A. A companion RK3588 board** on the robot, wired by Ethernet | Recommended | Full use of the board. AGIBOT recommends this. |
| **B. The robot's own RK3588 computer** | Only the lighter pieces, with care | It runs the motion controller that keeps the robot balanced. Read section 13 before doing anything on it. |

Everything from section 1 onward is written for option A. For option B, do sections 2 to 6
on the robot over SSH with the changes listed in section 13, and skip the network section.

What you get depends on the sensors:

| Sensors | Result | Sections |
| --- | --- | --- |
| Stock camera and IMU only | Drive from ROS 2, AprilTag localisation, object detection, experimental camera SLAM. No obstacle avoidance | 1-10, 12 |
| Add a 2D LiDAR | Mapping, autonomous navigation, obstacle avoidance on flat floors | 1-8, 11 |

## 1. What you need

- An RK3588 board with 8 GB RAM or more, a heatsink and preferably a fan.
- Storage: 64 GB or more. eMMC or NVMe is better than microSD.
- Power for the board (check its voltage before using the robot's 12 V or 24 V output).
- A short Ethernet cable from the board to the robot.
- Wi-Fi on the board for your own SSH access (built in or a USB adapter).
- A laptop on the same Wi-Fi. Ubuntu 22.04 with ROS 2 Humble on it lets you use RViz.
- For the LiDAR route: a 2D LiDAR (the launch files default to Slamtec RPLIDAR C1).
- A stand or sling for the robot, and something soft under it for the emergency-stop test.

Disk and time on the board:

| Item | Disk | Time |
| --- | --- | --- |
| ROS 2 Humble base and Nav2 packages | about 3 GB | 15 min |
| This repository (shallow clone) | about 1.7 GB | depends on the link |
| Building the project's own packages | small | 2-5 min |
| ORB-SLAM3 with Pangolin (optional) | about 2 GB | 30-60 min |
| OpenCV from source (optional, not needed) | about 6 GB | about 1 hour |

These are estimates, not measurements.

## 2. Operating system

Ubuntu **22.04** (Jammy), 64-bit ARM. It must be 22.04: ROS 2 Humble targets it, and the
AGIBOT SDK's Python module is built for Python 3.10, which is 22.04's default.

1. Flash your board maker's Ubuntu 22.04 image, or the community Ubuntu 22.04 image for
   Rockchip boards. Prefer an image with the vendor kernel (5.10 or 6.1): the NPU and
   hardware video decoding work out of the box. Follow the board maker's flashing steps.
2. First boot: create a user, connect Wi-Fi, then:

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y git curl nano htop net-tools openssh-server python3-pip
sudo timedatectl set-ntp true
```

3. Check what you have:

```bash
lsb_release -ds                                   # Ubuntu 22.04.x LTS
uname -m                                          # aarch64
python3 --version                                 # Python 3.10.x
tr -d '\0' < /proc/device-tree/compatible; echo   # ...rockchip,rk3588
nproc; free -h; df -h /
```

4. Add swap. Compiling can exceed 8 GB:

```bash
sudo fallocate -l 4G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

5. Optional, companion board only: steadier timing at the cost of heat.

```bash
for p in /sys/devices/system/cpu/cpufreq/policy*; do echo performance | sudo tee $p/scaling_governor; done
```

More on the chip, cores, temperature and the NPU: [RK3588_MANUAL.md](RK3588_MANUAL.md).

## 3. ROS 2 Humble

The official instructions are at
<https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html>; if a command below
fails, follow that page, since the repository set-up step has changed over time.

```bash
sudo apt install -y software-properties-common
sudo add-apt-repository -y universe
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
     -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] \
http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" \
     | sudo tee /etc/apt/sources.list.d/ros2.list
sudo apt update
sudo apt install -y ros-humble-ros-base ros-dev-tools python3-colcon-common-extensions
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc && source ~/.bashrc
ros2 --help | head -3                             # confirms the install
```

`ros-humble-ros-base` has no graphical tools. Use RViz on the laptop, not on the board.

## 4. Packages this project needs

```bash
# every route
sudo apt install -y ros-humble-teleop-twist-keyboard ros-humble-tf2-ros python3-numpy python3-yaml \
     libboost-all-dev libeigen3-dev

# camera route
sudo apt install -y ros-humble-vision-msgs ros-humble-cv-bridge ros-humble-camera-calibration \
     ros-humble-image-proc python3-opencv gstreamer1.0-tools gstreamer1.0-plugins-good \
     gstreamer1.0-plugins-bad gstreamer1.0-libav

# LiDAR route
sudo apt install -y ros-humble-navigation2 ros-humble-nav2-bringup ros-humble-slam-toolbox
sudo usermod -aG dialout $USER                    # LiDAR serial port; log out and in again
```

## 5. Get the code

```bash
mkdir -p ~/d1_ws/src && cd ~/d1_ws/src
git clone --depth 1 https://github.com/jsharoon27/d1-ultra-navigation.git
cd d1-ultra-navigation
```

All third-party source is inside the clone. `third_party/` and `ORB_SLAM3/` carry a
`COLCON_IGNORE` file, so `colcon` builds only this project's packages unless you link
something in, as the next step does.

```bash
# LiDAR driver: build it as part of the workspace
ln -s "$(pwd)/third_party/sllidar_ros2" ~/d1_ws/src/sllidar_ros2
# AGIBOT SDK: the bridge looks for it here by default (sdk_lib_path in d1_bridge.yaml)
ln -s "$(pwd)/third_party/agibot_sdk" ~/agibot_D1_Edu-Ultra
ls ~/agibot_D1_Edu-Ultra/lib/zsl-1/aarch64        # two .so files
```

## 6. Build

```bash
cd ~/d1_ws
export MAKEFLAGS=-j2                              # keeps memory use down
colcon build --symlink-install --packages-skip d1_orbslam3
echo "source ~/d1_ws/install/setup.bash" >> ~/.bashrc && source ~/.bashrc
ros2 pkg list | grep d1_                          # d1_bridge d1_bringup d1_camera ...
```

`d1_orbslam3` is skipped because it needs ORB-SLAM3 built first (section 12). If you have
no LiDAR and did not install the LiDAR packages, also skip `d1_navigation` and
`sllidar_ros2`:

```bash
colcon build --symlink-install --packages-skip d1_orbslam3 d1_navigation sllidar_ros2
```

Run the unit tests (no robot needed):

```bash
cd ~/d1_ws/src/d1-ultra-navigation && pip3 install --user pytest && bash scripts/run_tests.sh
```

Check the build without the robot:

```bash
ros2 launch d1_bridge bridge.launch.py use_mock:=true
# second terminal:
ros2 service call /stand_up std_srvs/srv/Trigger
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2}}"
ros2 topic echo /odom --once                      # position should be increasing
```

## 7. Network

The robot's wired address is `192.168.168.168`. It gives out no addresses, so set one on
the board.

**On the board.** Find the Ethernet port name with `ip -br link`, then:

```bash
sudo nmcli con add type ethernet ifname <port-name> con-name robot ip4 192.168.168.100/24
sudo nmcli con up robot
ping -c 3 192.168.168.168
```

**On the robot.** Log in over SSH as AGIBOT's deployment guide describes
(`third_party/agibot_sdk/docs/deploy.md`), then:

1. In `/opt/export/config/sdk_config.yaml` set `target_ip: "192.168.168.100"`.
2. In `/opt/app_launch/start_motion_control.sh` add `export SDK_CLIENT_IP="192.168.168.168"`
   where the guide shows.
3. Reboot the robot.

AGIBOT warns that step 2 can stop the handheld remote working if the network is not up at
boot, and that firmware updates reset both settings. Their FAQ
(`third_party/agibot_sdk/docs/faq.md`) has the fix.

**Check the bridge's addresses** in `d1_bridge/config/d1_bridge.yaml`: `local_ip` must equal
the robot's `target_ip`, and `robot_ip` must be `192.168.168.168`. The defaults already
match the values above.

**Keep ROS 2 traffic off the robot link.** A community driver's author reports that ROS 2
discovery traffic can drown the SDK's packets. If the robot ignores commands or drops into
damping while ROS 2 runs, see "Network note" in
[third_party/agibot-controller-ros2.md](third_party/agibot-controller-ros2.md).

## 8. First run with the robot

The bridge has its own guide with every topic, setting and safety rule:
[ROS2_BRIDGE.md](ROS2_BRIDGE.md).

Robot on a stand or held by its handle. The handheld remote does not work while the bridge
runs; the `e_stop` topic is your stop.

```bash
ros2 launch d1_bridge bridge.launch.py
```

In a second terminal:

```bash
ros2 topic echo /battery_state --once             # a percentage means the link works
ros2 topic hz /imu/data                           # about 50
ros2 service call /stand_up std_srvs/srv/Trigger  # wait 3 s
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

Then, in order:

1. **Emergency stop**, over something soft, because it drops the robot:
   `ros2 topic pub --once /e_stop std_msgs/msg/Bool "{data: true}"`
2. **Idle test.** Stand the robot and leave it 30 s. It should stay standing.
3. **Timeout test.** Hold a movement key, then kill the keyboard program. The robot should
   stop within about half a second.
4. **Odometry test.** Walk a measured 2 m line and compare with
   `ros2 topic echo /odom --once`. More than about 10% off will hurt mapping.
5. **Lie down:** `ros2 service call /lie_down std_srvs/srv/Trigger`

Do not go further until all five behave.

## 9. Camera

```bash
ros2 launch d1_camera camera.launch.py
ros2 topic hz /image_raw                          # about 15
```

- The stream is `rtsp://192.168.168.168:8554/test`. For Wi-Fi change `url` in
  `d1_camera/config/d1_camera.yaml` to use `192.168.234.1`.
- The full guide to this node is [CAMERA_NODE.md](CAMERA_NODE.md).
- If it will not open, test the stream alone:
  `gst-launch-1.0 rtspsrc location=rtsp://192.168.168.168:8554/test ! fakesink`
  then try `backend: "ffmpeg"` in the config.
- **Calibrate before using tags or SLAM.** Follow
  [CAMERA_CALIBRATION.md](CAMERA_CALIBRATION.md); the no-screen method works on the board:

```bash
cd ~/d1_ws/src/d1-ultra-navigation
python3 scripts/calibrate_camera.py capture --url rtsp://192.168.168.168:8554/test --out ~/shots
python3 scripts/calibrate_camera.py solve --images ~/shots --cols 8 --rows 6 --square 0.025 \
        --out ~/d1_camera_calibration.yaml
```

**AprilTag localisation.** Print tags, fix them to walls, measure where they are, and write
them into a copy of `d1_tag_localization/config/tags_example.yaml`. Details:
[CAMERA_ROUTE.md](CAMERA_ROUTE.md), section 5. Then:

```bash
ros2 launch d1_bringup camera_route.launch.py \
     calibration_file:=$HOME/d1_camera_calibration.yaml tag_map_file:=$HOME/tags.yaml \
     camera_x:=0.30 camera_z:=0.10                 # measure these on your robot
ros2 topic echo /tag_pose
```

## 10. Object detection on the NPU

Short version. The full procedure, including version matching, model conversion, a
no-ROS test, training your own classes and troubleshooting, is in
[NPU_OBJECT_DETECTION.md](NPU_OBJECT_DETECTION.md).

1. Check the NPU driver and install the runtime library, which is stored in this repository:

```bash
sudo cat /sys/kernel/debug/rknpu/version
sudo cp ~/d1_ws/src/d1-ultra-navigation/third_party/rknn_model_zoo/3rdparty/rknpu2/Linux/aarch64/librknnrt.so /usr/lib/
sudo ldconfig
```

2. Install Rockchip's Python runtime. It is not stored here because Rockchip's licence does
   not allow redistribution:

```bash
pip3 install --user rknn-toolkit-lite2
python3 -c "from rknnlite.api import RKNNLite; print('ok')"
```

3. Get a YOLOv8 model in `.rknn` format for RK3588. Conversion is done on an x86 PC, not on
   the board: [third_party/rknn.md](third_party/rknn.md). The runtime library, the
   `rknn-toolkit-lite2` package and the toolkit that converted the model should be the same
   version.
4. Run:

```bash
ros2 launch d1_bringup camera_route.launch.py \
     calibration_file:=$HOME/d1_camera_calibration.yaml model_path:=$HOME/models/yolov8n.rknn
ros2 topic echo /object_ahead
sudo cat /sys/kernel/debug/rknpu/load              # above 0% while it runs
```

`object_ahead` reports that a watched class (people, by default) is in the middle of the
view. It is a hint, not obstacle avoidance: a camera alone does not measure distance.

## 11. 2D LiDAR: mapping, navigation, obstacle avoidance

Mount the LiDAR level, high and unobstructed, and measure its position from the centre of
the body (forward, left, up). Full details, parts and limits: [SETUP.md](../SETUP.md).

```bash
ls -l /dev/ttyUSB0                                # the LiDAR's USB adapter
# if it is missing:  sudo apt remove brltty   then replug

ros2 launch d1_navigation mapping.launch.py laser_x:=0.10 laser_z:=0.15
ros2 topic hz /scan                               # about 10
ros2 service call /stand_up std_srvs/srv/Trigger
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

On the laptop: `ros2 launch nav2_bringup rviz_launch.py`. Walk slowly, finish where you
started, then on the board:

```bash
mkdir -p ~/maps && ros2 run nav2_map_server map_saver_cli -f ~/maps/home
```

Navigate on the saved map:

```bash
ros2 launch d1_navigation navigation.launch.py map:=$HOME/maps/home.yaml laser_x:=0.10 laser_z:=0.15
ros2 service call /stand_up std_srvs/srv/Trigger
```

In RViz: **2D Pose Estimate** where the robot is, then **Nav2 Goal**. A safety layer stops
the robot when something is within about 0.3 m ahead, and slows it in a wider zone.

For another LiDAR brand, run its own driver so that it publishes `/scan`, and add
`lidar_driver:=none`. A Slamtec model other than the C1 needs `serial_baudrate:=<its rate>`.

## 12. Optional: ORB-SLAM3 camera SLAM

Short version; the full guide is [ORBSLAM3_CAMERA.md](ORBSLAM3_CAMERA.md).

Experimental. One camera gives a map with no real-world scale, and tracking is fragile on a
walking robot. It needs about 4 GB of free RAM.

1. System libraries (fast; uses Ubuntu's OpenCV 4.5.4 and Eigen 3.4.0, the same versions
   stored in this repository):

```bash
sudo apt install -y libopencv-dev libeigen3-dev libboost-serialization-dev libssl-dev \
     libgl1-mesa-dev libglew-dev libepoxy-dev cmake build-essential
```

2. Build Pangolin and ORB-SLAM3 from the copies in this repository:

```bash
cd ~/d1_ws/src/d1-ultra-navigation
JOBS=2 scripts/build_third_party.sh pangolin orbslam3
ls ORB_SLAM3/lib/libORB_SLAM3.so ORB_SLAM3/Vocabulary/ORBvoc.txt
```

3. Build the ROS 2 node against it:

```bash
cd ~/d1_ws
colcon build --symlink-install --packages-select d1_orbslam3 \
     --cmake-args -DCMAKE_PREFIX_PATH=$HOME/d1_ws/src/d1-ultra-navigation/third_party/_install
R=$HOME/d1_ws/src/d1-ultra-navigation
echo "export LD_LIBRARY_PATH=$R/third_party/_install/lib:$R/ORB_SLAM3/lib:$R/ORB_SLAM3/Thirdparty/DBoW2/lib:$R/ORB_SLAM3/Thirdparty/g2o/lib:\$LD_LIBRARY_PATH" >> ~/.bashrc
source ~/.bashrc
```

4. Make the settings file from your calibration, and run:

```bash
ros2 run d1_camera calib_to_orbslam ~/d1_camera_calibration.yaml 640 360 15 > ~/D1_camera.yaml
ros2 launch d1_bringup camera_route.launch.py calibration_file:=$HOME/d1_camera_calibration.yaml \
     vocabulary_file:=$R/ORB_SLAM3/Vocabulary/ORBvoc.txt orbslam_settings_file:=$HOME/D1_camera.yaml
ros2 topic echo /orb_state                         # 2 means tracking
```

To build every stored library from source instead of using `apt`, see
[third_party/libraries.md](third_party/libraries.md). It is slower and not needed.

## 13. Running on the robot's own computer (option B)

AGIBOT advises against this. The full procedure, with survey, backups, limits, staged
tests and undo steps, is in [ON_ROBOT_COMPUTER.md](ON_ROBOT_COMPUTER.md). In short:

1. **Look before changing anything.** Copy `scripts/check_robot.sh` to the robot and run it.
   It only reads. Note the free memory, the Ubuntu version, and which core `mc_ctrl` uses.
2. **Do not upgrade or reflash.** Skip `apt full-upgrade` in section 2, skip the governor
   change, and do not add swap unless free disk is plentiful. There is no public copy of
   the robot's image to restore from. Before installing anything, save the list of what is
   installed: `dpkg -l > ~/packages-before.txt`.
3. **Check that ROS 2 is not already installed:** `ls /opt/ros`. If a different ROS version
   is there, stop and ask AGIBOT; do not install a second one beside it.
4. **Install the minimum.** `ros-humble-ros-base` and the packages for the features you
   will use, nothing more. Watch what `apt` proposes to remove or replace before agreeing.
5. **Addresses.** The bridge talks to the robot's own controller on the same machine.
   AGIBOT's demo programs and the example in its deployment guide use the loopback address,
   so in `d1_bridge.yaml` set `local_ip: "127.0.0.1"` and `robot_ip: "127.0.0.1"`, and keep
   `target_ip: "127.0.0.1"` in `/opt/export/config/sdk_config.yaml`. Skip the rest of
   section 7. I have not confirmed this on a robot; if no battery value arrives, read
   sections 2.2 to 2.4 of `third_party/agibot_sdk/docs/deploy.md`.
6. **Start everything through the limiter**, which keeps your programs on cores 0-5 at low
   priority:

```bash
scripts/run_limited.sh ros2 launch d1_bringup camera_route.launch.py
```

7. **Build with one or two jobs** (`MAKEFLAGS=-j2`) and never while the robot is standing.
8. **Watch `htop` while the robot walks.** If `mc_ctrl` is not getting its core, or the
   robot becomes unsteady, stop your software.

Guide to what fits, by free memory (rules of thumb, not measurements):

| Free RAM | Run |
| --- | --- |
| Under 1 GB | Nothing extra |
| 1-2 GB | Bridge, camera, AprilTag localisation |
| 2-4 GB | Add NPU object detection |
| 4 GB or more | ORB-SLAM3 is worth trying |

Nav2 and slam_toolbox are better on a companion board.

## 14. Start at boot (optional)

Only after everything works by hand. The bridge does not stand the robot up by itself; you
still call `stand_up`.

```bash
mkdir -p ~/.config/systemd/user
cat > ~/.config/systemd/user/d1-bridge.service <<'UNIT'
[Unit]
Description=AGIBOT D1 ROS 2 bridge
After=network-online.target

[Service]
ExecStart=/bin/bash -lc 'source /opt/ros/humble/setup.bash && source $HOME/d1_ws/install/setup.bash && ros2 launch d1_bridge bridge.launch.py'
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
UNIT
systemctl --user daemon-reload
systemctl --user enable --now d1-bridge.service
sudo loginctl enable-linger $USER                  # run without anyone logged in
journalctl --user -u d1-bridge -f                  # logs
```

Remember that the handheld remote stops working whenever the bridge is running. To get the
remote back: `systemctl --user stop d1-bridge`.

## 15. Update and remove

```bash
# update
cd ~/d1_ws/src/d1-ultra-navigation && git pull
cd ~/d1_ws && colcon build --symlink-install --packages-skip d1_orbslam3

# remove
systemctl --user disable --now d1-bridge.service 2>/dev/null
rm -rf ~/d1_ws ~/agibot_D1_Edu-Ultra
sed -i '/d1_ws/d' ~/.bashrc
```

On the robot, also set `target_ip` and `SDK_CLIENT_IP` back as AGIBOT's guide describes.

## 16. Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `ros2: command not found` | Environment not loaded | `source /opt/ros/humble/setup.bash` |
| `Package 'd1_bridge' not found` | Workspace not loaded | `source ~/d1_ws/install/setup.bash` |
| `colcon build` fails in `sllidar_ros2` or `d1_navigation` | LiDAR packages not installed | Install section 4's LiDAR line, or skip those packages |
| Bridge: cannot import `mc_sdk_zsl_1_py` | SDK path, or Python is not 3.10 | Check `sdk_lib_path` and `python3 --version` |
| Bridge runs, no battery value, robot ignores commands | Addresses do not match | Section 7: `ping`, `target_ip`, `local_ip` |
| Robot drops into damping after a few seconds | No commands for 3 s (watchdog), or packets lost | Check the bridge is running; see the network note in section 7 |
| Remote does not work | The bridge is running | Stop the bridge |
| `cmd_vel` ignored | Robot not stood up through the bridge, or still in the 3 s settle time | Call `stand_up`, wait |
| Robot will not move at low speed | Command below the robot's minimum | Normal; the bridge rounds small commands to zero |
| Camera will not open | Wrong address, or GStreamer plugins missing | Section 9 |
| Tag positions wrong | No calibration, or tag size or position entered wrongly | [CAMERA_CALIBRATION.md](CAMERA_CALIBRATION.md) |
| NPU load stays 0% | Model running on CPU, or version mismatch | Section 10, step 3 |
| `/dev/ttyUSB0` missing | `brltty` took the adapter | `sudo apt remove brltty`, replug |
| Robot will not move in navigation | Safety layer sees something close, or no pose set | Set the pose in RViz; `safety:=false` to drive out |
| Out of memory while compiling | Too many parallel jobs | `MAKEFLAGS=-j2`, add swap |
| Everything slows after a few minutes | Overheating | `RK3588_MANUAL.md`, section 6 |
| `libORB_SLAM3.so: cannot open shared object file` | Library path not set | Section 12, step 3 |

## 17. Checklist

- [ ] Ubuntu 22.04, `aarch64`, Python 3.10
- [ ] ROS 2 Humble installed; `ros2` runs
- [ ] Workspace builds; unit tests pass
- [ ] Mock bridge works
- [ ] Board pings `192.168.168.168`; robot's `target_ip` set
- [ ] Battery value arrives; robot stands, walks, stops, lies down
- [ ] Emergency stop, idle and timeout tests pass
- [ ] Odometry within about 10% over 2 m
- [ ] Camera publishes; calibration done and checked
- [ ] Tags or LiDAR localise the robot
- [ ] (LiDAR) map saved; navigation reaches a goal; safety stop works
