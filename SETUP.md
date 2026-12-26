# AGIBOT D1 Ultra: 2D LiDAR mapping and navigation, budget build

This guide covers the 2D LiDAR build: parts, mounting and a short run-through. The full
mapping, navigation and tuning procedure is in
[docs/LIDAR_NAVIGATION.md](docs/LIDAR_NAVIGATION.md). For the robot as shipped, with no LiDAR, see
[docs/CAMERA_ROUTE.md](docs/CAMERA_ROUTE.md).

- `d1_bridge`: connects ROS 2 to the robot through AGIBOT's SDK.
- `d1_navigation`: LiDAR driver, mapping (slam_toolbox), navigation (Nav2) and a safety stop.

**Status: the unit tests pass and the settings were checked against the upstream Humble
defaults, but none of this has been run under ROS 2 or on a robot. Treat the first runs as
testing, with the robot held or on a stand.**

## 1. Parts

Prices are rough; check current listings.

| Part | Suggested | Why | Rough price |
| --- | --- | --- | --- |
| 2D LiDAR | Slamtec RPLIDAR C1 | 12 m range, USB, supported by the driver configured here | $70-100 |
| Computer | RK3588 board with 8 GB+ RAM (Orange Pi 5 Plus, Radxa Rock 5B) | Enough CPU for slam_toolbox and Nav2; matches the SDK's `aarch64` libraries | $120-180 |
| Storage | 64 GB+ fast microSD, or eMMC / NVMe | OS, ROS and maps | $10-40 |
| Power | 12 V to 5 V DC converter rated 5 A or more, if your board needs 5 V | Feeds the board from the robot | $10 |
| Wi-Fi | USB Wi-Fi adapter, or a board with Wi-Fi built in | Lets your laptop see the robot's map in RViz | $10-20 |
| Mounting | Flat plate or 3D-printed bracket, short Ethernet cable | LiDAR must sit level with a clear view all round | $10-20 |

Other Slamtec models (A1, A2, A3, S1, S2, S3) work by changing `serial_baudrate`. Other
brands work with `lidar_driver:=none` and their own driver.

**Confirm with AGIBOT before wiring power:** the robot is listed with 12 V and 24 V outputs,
but I could not find the connector type or current limit. A battery pack for the board is a
safe way to start.

## 2. Mounting

- LiDAR on top of the body, **level**, as high as practical, nothing blocking its view.
- Note which way its zero direction points (the C1's cable exits at the back).
- Measure from the centre of the robot's body to the centre of the LiDAR: forward, left, up.
  These become `laser_x`, `laser_y`, `laser_z`.
- Board connected to the robot's Ethernet port; LiDAR connected to the board by USB.

## 3. Board software

1. Install **Ubuntu 22.04** for your board (the vendor's Jammy image, or the community
   `ubuntu-rockchip` 22.04 image). It must be 22.04: the SDK's Python library is built for
   Python 3.10, and Humble targets 22.04.
2. Install ROS 2 Humble (`ros-humble-ros-base`) following
   <https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html>.
3. Install the rest:

   ```bash
   sudo apt install ros-humble-navigation2 ros-humble-nav2-bringup ros-humble-slam-toolbox \
        ros-humble-teleop-twist-keyboard python3-colcon-common-extensions \
        libboost-all-dev libeigen3-dev git
   sudo usermod -aG dialout $USER      # LiDAR serial port access; log out and in again
   ```

4. Fetch and build:

   ```bash
   mkdir -p ~/d1_ws/src && cd ~/d1_ws/src
   git clone https://github.com/jsharoon27/d1-ultra-navigation.git
   cd d1-ultra-navigation
   ln -s "$(pwd)/third_party/sllidar_ros2" ~/d1_ws/src/sllidar_ros2
   ln -s "$(pwd)/third_party/agibot_sdk" ~/agibot_D1_Edu-Ultra
   cd ~/d1_ws && source /opt/ros/humble/setup.bash
   colcon build --symlink-install --packages-skip d1_orbslam3
   echo "source ~/d1_ws/install/setup.bash" >> ~/.bashrc
   ```

## 4. Network

1. Give the board's Ethernet port a fixed address on the robot's wired network. Find the
   port name with `ip link`, then:

   ```bash
   sudo nmcli con add type ethernet ifname <port-name> con-name robot ip4 192.168.168.100/24
   ping 192.168.168.168
   ```

2. Tell the robot to talk to the board. Log in to the robot over SSH (see AGIBOT's
   deployment guide for the login) and:
   - set `target_ip: "192.168.168.100"` in `/opt/export/config/sdk_config.yaml`;
   - add `export SDK_CLIENT_IP="192.168.168.168"` to `/opt/app_launch/start_motion_control.sh`
     as the guide shows;
   - reboot the robot.

   AGIBOT warns that this second setting can stop the handheld remote working if the network
   is not up at boot, and that firmware updates reset both. Their FAQ has the fix.

## 5. First tests, in this order

Do each with the robot held by its handle or on a stand until you trust it.

1. **Bridge only, no robot** (checks the build):

   ```bash
   ros2 launch d1_bridge bridge.launch.py use_mock:=true
   ```

2. **Bridge with the robot** (checks the network and SDK):

   ```bash
   ros2 launch d1_bridge bridge.launch.py
   ros2 topic echo /battery_state --once
   ros2 service call /stand_up std_srvs/srv/Trigger
   ros2 run teleop_twist_keyboard teleop_twist_keyboard
   ```

   Test the emergency stop over something soft; it drops the robot:

   ```bash
   ros2 topic pub --once /e_stop std_msgs/msg/Bool "{data: true}"
   ```

3. **Leave the robot standing idle for 30 s.** If it lies down by itself, tell me: the
   bridge's idle behaviour needs changing.
4. **Odometry check.** Walk a measured 2 m straight line and compare with
   `ros2 topic echo /odom --once`. More than about 10% off will hurt mapping.
5. **LiDAR check.** `ros2 launch d1_navigation mapping.launch.py laser_x:=... laser_z:=...`
   then `ros2 topic hz /scan` should show about 10 Hz.

## 6. Build a map

```bash
ros2 launch d1_navigation mapping.launch.py laser_x:=0.10 laser_z:=0.15
ros2 service call /stand_up std_srvs/srv/Trigger
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

View it from a laptop on the same Wi-Fi with ROS 2 Humble installed:
`ros2 launch nav2_bringup rviz_launch.py`. Walk slowly, turn gently, finish where you
started, then save:

```bash
mkdir -p ~/maps && ros2 run nav2_map_server map_saver_cli -f ~/maps/home
```

## 7. Navigate

```bash
ros2 launch d1_navigation navigation.launch.py map:=$HOME/maps/home.yaml laser_x:=0.10 laser_z:=0.15
ros2 service call /stand_up std_srvs/srv/Trigger
```

In RViz: **2D Pose Estimate** to mark where the robot is, then **Nav2 Goal**.

## How obstacle avoidance works

Two layers, both from the LiDAR:

1. **Nav2 planning.** Obstacles seen by the LiDAR go into Nav2's cost maps and the robot
   plans around them, including ones that were not there when the map was made.
2. **Safety stop** (`config/collision_monitor.yaml`). Independent of the planner, and also
   applied to keyboard driving. Something within about 0.3 m ahead of the nose stops the
   robot; something within the wider box slows it to 40%. Losing LiDAR data for 2 s also
   stops it.

If the robot is boxed in and will not move, relaunch with `safety:=false` and drive it out
by keyboard.

## Limits of this build

- **Flat indoor floors only.** A 2D LiDAR sees one horizontal slice. It misses anything
  below or above that slice (table tops, low boxes, cables) and cannot see stairs or drops.
- **Body tilt.** The scan tilts as the robot walks. Slow speeds and a level mount help.
- **Glass and mirrors** are often invisible to LiDAR.
- **No side-stepping.** The robot is driven forward, back and turning only.

## Launch options

| Option | Default | Meaning |
| --- | --- | --- |
| `laser_x`, `laser_y`, `laser_z`, `laser_yaw` | 0, 0, 0.15, 0 | LiDAR position on the body |
| `lidar_driver` | `sllidar` | `none` to run your own driver |
| `serial_port` | `/dev/ttyUSB0` | LiDAR USB port |
| `serial_baudrate` | `460800` | C1 460800, A1 115200, A2M12/A3/S1 256000, S2/S3 1000000 |
| `safety` | `true` | `false` bypasses the safety stop |
| `use_mock` | `false` | fake robot, no hardware |
| `map` | (required for navigation) | path to the saved map's `.yaml` |
