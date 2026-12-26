# d1_bridge

ROS 2 Humble bridge for the AGIBOT D1 Ultra / D1 Edu (SDK model `ZSL-1`), using the
high-level interface of the official SDK
(<https://github.com/AgibotTech/agibot_D1_Edu-Ultra>).

**Status: the command logic is unit-tested against a mock robot. The node has not been run
under ROS 2 or against a real robot.** Do the first run with the robot on a stand or held
by its handle, with the caps in `config/d1_bridge.yaml` left low.

**Full guide: [docs/ROS2_BRIDGE.md](../docs/ROS2_BRIDGE.md)** ([PDF](../docs/pdf/ROS2_BRIDGE.pdf)).

## Interface

| Direction | Name | Type | Notes |
| --- | --- | --- | --- |
| in | `cmd_vel` | `geometry_msgs/Twist` | `linear.x`, `linear.y`, `angular.z` |
| in | `e_stop` | `std_msgs/Bool` | `true` puts the robot in damping mode: it drops |
| out | `imu/data` | `sensor_msgs/Imu` | robot's body IMU, raw |
| out | `odom` | `nav_msgs/Odometry` | robot's own leg odometry, origin at power-on |
| out | `joint_states` | `sensor_msgs/JointState` | 12 joints, order FR, FL, RR, RL |
| out | `battery_state` | `sensor_msgs/BatteryState` | 1 Hz |
| out | `ctrl_mode` | `std_msgs/UInt32` | 0 damping, 1 standing, 18 moving, 21 action, 51 lying |
| out | `bridge_state` | `std_msgs/String` | `idle`, `settling`, `active`, `stopping`, `estop`; 1 Hz |
| out | tf `odom` -> `base_link` | | turn off with `publish_odom_tf: false` |
| service | `stand_up`, `lie_down` | `std_srvs/Trigger` | |

## Behaviour you should know

- `cmd_vel` is ignored until `stand_up` has been called and the robot has had 3 s to rise.
- Speeds are capped at 0.6 m/s, 0.3 m/s and 1.0 rad/s by default.
- The robot ignores very small commands (below 0.05 m/s forward, 0.1 m/s sideways,
  0.02 rad/s). The bridge rounds small commands up to that minimum, or to zero if they are
  under half of it. Set your Nav2 controller's minimum speeds accordingly.
- If `cmd_vel` stops arriving for 0.5 s the robot is stopped.
- At 10% battery the bridge stops the robot and lies it down. Under SDK control the robot
  has no protection of its own and can cut power while standing.
- While the bridge is running, the handheld remote does not work. `e_stop` is your stop.
- Releasing `e_stop` does not stand the robot up; call `stand_up` again.

## Set up

1. On the robot (`ssh` in as described in AGIBOT's deployment guide), set `target_ip` in
   `/opt/export/config/sdk_config.yaml` to your computer's IP. For Ethernet, also set
   `SDK_CLIENT_IP` as the guide describes. Reboot the robot. Firmware updates reset both.
2. On your computer (Ubuntu 22.04, ROS 2 Humble, Python 3.10):

   ```bash
   sudo apt install libboost-all-dev libeigen3-dev
   ln -s "$(pwd)/third_party/agibot_sdk" ~/agibot_D1_Edu-Ultra   # the SDK copy stored in this repository
   mkdir -p ~/d1_ws/src && cp -r d1_bridge ~/d1_ws/src/   # see ../SETUP.md for the full install
   cd ~/d1_ws && colcon build --symlink-install && source install/setup.bash
   ```

3. Edit `local_ip` and `robot_ip` in `config/d1_bridge.yaml`.

## Run

Without a robot (fake robot that integrates commands into a pose):

```bash
ros2 launch d1_bridge bridge.launch.py use_mock:=true
```

With the robot:

```bash
ros2 launch d1_bridge bridge.launch.py
ros2 service call /stand_up std_srvs/srv/Trigger
ros2 run teleop_twist_keyboard teleop_twist_keyboard
ros2 service call /lie_down std_srvs/srv/Trigger
```

Emergency stop:

```bash
ros2 topic pub --once /e_stop std_msgs/msg/Bool "{data: true}"
```

If the SDK module fails to import with a missing `libmc_sdk_zsl_1_*.so`, add the library
folder to the loader path before launching, for example
`export LD_LIBRARY_PATH=~/agibot_D1_Edu-Ultra/lib/zsl-1/aarch64:$LD_LIBRARY_PATH`.

## Things to check on the real robot

- **Idle behaviour.** When the command is zero the bridge sends `move(0, 0, 0)` for 0.5 s
  and then sends nothing. AGIBOT's FAQ says the robot lies down if it gets no SDK data for
  3 s, but their interactive demo stands idle without sending anything, so this is expected
  to be fine. If the robot lies down while idle, set `idle_keepalive: true`, which keeps
  sending zero speed.
- **Odometry quality.** `odom` is whatever the robot's `getPosition()` reports. Measure its
  drift before relying on it.
- **IMU frame.** `imu_link` is assumed to coincide with the body frame (x forward, y left,
  z up). Add a static transform `base_link` -> `imu_link` to match your URDF.
- **Joint names.** They are `FR_abad_joint` ... `RL_knee_joint`; change `joint_suffixes` to
  match your URDF.

## Tests

```bash
python3 -m pytest test
```
