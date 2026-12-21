# AgiBot_D1_Controller_ROS2

A community ROS 2 driver for the AGIBOT D1, written in C++ by JackJu-HIT. It does the same
job as this repository's `d1_bridge`, so use one or the other, never both at once: two
programs sending `move()` to the robot will fight.

| | |
| --- | --- |
| Source | <https://github.com/JackJu-HIT/AgiBot_D1_Controller_ROS2> |
| Linked at | `third_party/AgiBot_D1_Controller_ROS2`, commit `905049c` |
| Licence | MIT |
| Language | C++, ROS 2 (`ament_cmake`), package name `dog_control` |
| Written for | D1 Edu. The D1 Ultra uses the same `ZSL-1` SDK, so it should work, but I have not run it |

I read its source for this guide. I have not built or run it.

## What it contains

- `dog_driver_node`: connects to the robot with the SDK's high-level interface.
- `dog_keyboard_node`: keyboard teleoperation.
- A copy of the AGIBOT SDK header and libraries (`x86_64` and `aarch64`), so it builds
  without the SDK repository.
- `shm_only.xml`: a Fast DDS profile (see "Network note" below).

## Interface

| Direction | Topic | Type | Meaning |
| --- | --- | --- | --- |
| in | `cmd_vel` | `geometry_msgs/Twist` | Velocity command |
| in | `cmd_action` | `std_msgs/String` | `stand_up`, `lie_down`, `passive`, `jump`, `front_jump`, `backflip`, `shake_hand`, `two_leg_stand`, `cancel_two_leg`, `attitude_demo` |
| out | `odom` | `nav_msgs/Odometry` | Position and heading from the robot's leg odometry, `odom` -> `base_link` |
| out | `robot_mode` | `std_msgs/UInt32` | The SDK's control-mode number |
| out | `run_path` | `nav_msgs/Path` | Trail of where the robot has been, for RViz |

Parameters: `client_ip` (default `192.168.234.10`), `client_port` (43988), `dog_ip`
(`192.168.234.1`). The defaults are the robot's Wi-Fi addresses.

Keyboard node keys: `w s` forward/back at 0.5 m/s, `a d` sideways at 0.1 m/s, `q e` turn at
0.3 rad/s, `c` stop, `0` passive, `1` lie down, `2` stand up, and further keys for the
actions above.

## Build and run

```bash
mkdir -p ~/dog_ws/src && cd ~/dog_ws/src
cp -r <this repo>/third_party/AgiBot_D1_Controller_ROS2/dog_control .
cd ~/dog_ws && colcon build --packages-select dog_control && source install/setup.bash
ros2 run dog_control dog_driver_node --ros-args -p client_ip:=192.168.168.100 -p dog_ip:=192.168.168.168
ros2 run dog_control dog_keyboard_node          # second terminal
```

Its README names the package `dog_controller` in places; the package manifest and its
`read.txt` say `dog_control`.

## How it differs from `d1_bridge`

| | `dog_control` (this project) | `d1_bridge` (this repository) |
| --- | --- | --- |
| Language | C++ | Python |
| Command timeout | 100 ms, then sends zero | 500 ms, then sends zero |
| Speed limits | None; passes `cmd_vel` straight through | Capped (0.6 m/s, 0.3 m/s, 1.0 rad/s by default) |
| Dead-band handling | None | Rounds small commands up or to zero |
| Low-battery action | None | Lies the robot down at 10% |
| Emergency stop | `passive` action | `e_stop` topic |
| Tricks (jump, backflip, shake hand) | Yes | No |
| IMU, joint states, battery topics | No | Yes |
| TF `odom` -> `base_link` | Apparently not: it publishes the odometry message and does not link `tf2_ros` | Yes |
| Tested on a robot | Yes, by its author on a D1 Edu | No |

Its strongest point is that it has run on real hardware. Its weakest for navigation is the
missing speed cap and IMU topic. **`jump`, `front_jump` and `backflip` are one keypress
away in the keyboard node (`3`, `4`, `6`)**: clear the area or remove those lines before
anyone else uses it.

## Network note (useful with `d1_bridge` too)

The author reports that ROS 2's default discovery traffic on every network interface
drowned the SDK's small UDP packets, and fixed it by making Fast DDS use shared memory
only:

```bash
export FASTRTPS_DEFAULT_PROFILES_FILE=/path/to/shm_only.xml     # in every terminal
```

With that profile, ROS 2 nodes can only talk to nodes **on the same computer**. RViz on a
laptop will no longer see the robot's topics. If you see the robot drop into damping or
ignore commands while ROS 2 is running, try this first; a gentler alternative is to keep
ROS 2 off the robot link with `ROS_LOCALHOST_ONLY=1` or a Fast DDS interface whitelist.
I have not reproduced the problem or tested either fix.
