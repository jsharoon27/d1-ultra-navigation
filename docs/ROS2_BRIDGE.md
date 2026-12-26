# The ROS 2 bridge: guide for the AGIBOT D1 Ultra

How to install, connect, run and build on `d1_bridge`, the node that lets ROS 2 drive the
D1 Ultra and read its sensors. Everything else in this repository (camera route, tag
localisation, LiDAR mapping and navigation) sits on top of it.

**Status.**

- **Tested on a PC:** the command logic (speed caps, dead band, timeouts, emergency stop,
  battery cut-off, stand and lie sequences), as 12 unit tests against a fake robot.
- **Not tested:** the node has never run under ROS 2, and never against a real robot. Its
  calls to AGIBOT's SDK were written from AGIBOT's documentation and demo programs.
- **Do the first runs with the robot on a stand or held by its handle**, feet off the
  ground, and leave the speed caps low.

## 1. What it is

AGIBOT ships a software kit (SDK) for the D1 Ultra, with no ROS interface. The bridge is a
small ROS 2 node that wraps it:

```
your ROS 2 nodes                  d1_bridge                      robot
----------------                  ---------                      -----
/cmd_vel  ------------------->  caps, timeout,   -- move() -->   motion
/e_stop   ------------------->  safety rules     -- passive() -> controller
stand_up, lie_down services ->                   -- standUp() -> (mc_ctrl)
/odom /imu/data /joint_states <-  50 times a second  <-- getters --
/battery_state /ctrl_mode     <-  once a second
```

It uses the SDK's **high-level** mode: you send a speed (forward, sideways, turning) and
the robot's own controller does the walking and balancing. It does not use low-level motor
control; the two modes cannot be used together
([ETHERCAT_LEG_MOTOR_MANUAL.md](ETHERCAT_LEG_MOTOR_MANUAL.md) covers the low-level side).

It deliberately leaves out the SDK's stunts (jump, front jump, backflip, two-leg stand,
handshake) and the body-pose command. Section 12 shows where to add one if you need it.

## 2. Before you start

| Need | Detail |
| --- | --- |
| A computer for the bridge | Ubuntu 22.04, ROS 2 Humble, Python 3.10. AGIBOT's Python module is built for 3.10 only |
| Processor type | 64-bit ARM (`aarch64`, for example an RK3588 or Jetson) or 64-bit Intel/AMD (`x86_64`). The SDK ships libraries for both |
| A link to the robot | Ethernet is recommended by AGIBOT. Wi-Fi works for a first try |
| Login to the robot | SSH access as AGIBOT's deployment guide describes, to change one setting |
| A safe place | Robot on a stand for first runs; then 2 m clear on every side |

Full system installation is in [INSTALL_RK3588.md](INSTALL_RK3588.md). This guide repeats
only the bridge's part.

## 3. Install

```bash
sudo apt install -y libboost-all-dev libeigen3-dev ros-humble-teleop-twist-keyboard
mkdir -p ~/d1_ws/src && cd ~/d1_ws/src
git clone https://github.com/jsharoon27/d1-ultra-navigation.git
cd d1-ultra-navigation
ln -s "$(pwd)/third_party/agibot_sdk" ~/agibot_D1_Edu-Ultra     # where the bridge looks
cd ~/d1_ws
colcon build --symlink-install --packages-select d1_bridge
source install/setup.bash
```

AGIBOT's SDK is stored in this repository at `third_party/agibot_sdk`. The bridge loads
its Python module from `lib/zsl-1/<processor type>/` under the folder named by the
`sdk_lib_path` setting.

**Try it with no robot:**

```bash
ros2 launch d1_bridge bridge.launch.py use_mock:=true
```

In a second terminal:

```bash
ros2 service call /stand_up std_srvs/srv/Trigger
ros2 run teleop_twist_keyboard teleop_twist_keyboard
ros2 topic echo /odom --field pose.pose.position
```

The fake robot turns speed commands into a moving position on flat ground. It is not a
physics simulation: it never falls, slips or refuses. It is for checking your own nodes
and launch files.

## 4. Connect to the robot

Two addresses matter, and they must agree on both sides.

| | Ethernet (recommended) | Wi-Fi |
| --- | --- | --- |
| Robot's address | `192.168.168.168` | `192.168.234.1` |
| Your computer's address | Set by hand, for example `192.168.168.100` | Given by the robot, `192.168.234.x` |
| Extra step on the robot | `SDK_CLIENT_IP`, see below | None |

**On your computer (Ethernet).** The robot gives out no addresses on its wired port:

```bash
ip -br link                                   # find the port name
sudo nmcli con add type ethernet ifname <port-name> con-name robot ip4 192.168.168.100/24
sudo nmcli con up robot
ping -c 3 192.168.168.168
```

**On the robot.** Log in over SSH as described in `third_party/agibot_sdk/docs/deploy.md`,
then:

1. In `/opt/export/config/sdk_config.yaml`, set `target_ip` to your computer's address.
   The robot sends its data to that one address only.
2. For Ethernet only: in `/opt/app_launch/start_motion_control.sh`, add
   `export SDK_CLIENT_IP="192.168.168.168"` where AGIBOT's guide shows.
3. Reboot the robot.

AGIBOT warns that step 2 can leave the handheld remote unusable if the network is not up
when the robot boots, and that a firmware update resets both settings. Their FAQ
(`third_party/agibot_sdk/docs/faq.md`) has the repair.

**In the bridge's settings**, `d1_bridge/config/d1_bridge.yaml`:

| Setting | Must be |
| --- | --- |
| `local_ip` | Your computer's address; the same value as the robot's `target_ip` |
| `robot_ip` | The robot's address on that link |
| `local_port` | `43988`, AGIBOT's default. Change it only if something else on your computer uses it |

The defaults match the Ethernet values above.

**How to tell it is connected.** `/battery_state` and `/ctrl_mode` are published only
while the SDK reports a connection, so:

```bash
ros2 topic echo /battery_state --field percentage --once
```

A number means connected. If nothing comes and the bridge prints "No connection to the
robot", the addresses do not agree; see section 14.

## 5. First run on the robot

Robot on a stand, feet clear. One person at the keyboard, ready to stop.

```bash
ros2 launch d1_bridge bridge.launch.py
```

Then, in a second terminal, in this order. Do not go on if a step fails.

| Step | Command | Expect |
| --- | --- | --- |
| 1. Connected | `ros2 topic echo /battery_state --field percentage --once` | A value between 0 and 1 |
| 2. State | `ros2 topic echo /bridge_state --once` | `idle` |
| 3. Emergency stop works | `ros2 topic pub --once /e_stop std_msgs/msg/Bool "{data: true}"` then the same with `false` | Bridge prints "EMERGENCY STOP"; state `estop`, then `idle` |
| 4. Stand | `ros2 service call /stand_up std_srvs/srv/Trigger` | Legs extend; state `settling`, then `active` after 3 s |
| 5. Idle | Wait 20 s without sending anything | Robot stays standing. If it lies down, section 8 |
| 6. Move | `ros2 run teleop_twist_keyboard teleop_twist_keyboard`, press `i` briefly | Legs walk forward, slowly |
| 7. Timeout | Hold `i`, then close the keyboard terminal | Legs stop within about half a second |
| 8. Lie down | `ros2 service call /lie_down std_srvs/srv/Trigger` | Robot lowers itself; state `idle` |
| 9. Clean exit | Stand again, then Ctrl+C in the bridge's terminal | Robot lies down before the bridge exits |

Only then put the robot on the floor, and repeat steps 4 to 8 there.

**The handheld remote does not work while the bridge is running.** AGIBOT gives the SDK
priority over the remote. Your stop is `/e_stop`. Keep that command typed and ready in a
terminal, or bind it to a key or a joystick button.

## 6. Topics and services

| Direction | Name | Type | Rate | Content |
| --- | --- | --- | --- | --- |
| in | `/cmd_vel` | `geometry_msgs/Twist` | any | `linear.x` forward, `linear.y` to the left, `angular.z` turning left. Metres and radians per second. Other fields are ignored |
| in | `/e_stop` | `std_msgs/Bool` | any | `true`: the robot goes limp at once and drops. `false`: releases the stop |
| out | `/odom` | `nav_msgs/Odometry` | 50 | Position and heading from the robot's own leg odometry |
| out | `/imu/data` | `sensor_msgs/Imu` | 50 | Orientation, turn rate, acceleration |
| out | `/joint_states` | `sensor_msgs/JointState` | 50 | 12 joints: angle, speed, torque |
| out | `/battery_state` | `sensor_msgs/BatteryState` | 1 | `percentage` from 0 to 1 |
| out | `/ctrl_mode` | `std_msgs/UInt32` | 1 | The robot's own mode number, table below |
| out | `/bridge_state` | `std_msgs/String` | 1 | What the bridge is doing: `idle`, `settling`, `active`, `stopping`, `estop` |
| out | TF `odom -> base_link` | transform | 50 | The same pose as `/odom` |
| service | `/stand_up` | `std_srvs/Trigger` | | Stand, then accept speed commands after `settle_time` |
| service | `/lie_down` | `std_srvs/Trigger` | | Stop, then lie down |

**Robot mode numbers** on `/ctrl_mode`, from AGIBOT's reference:

| Value | Meaning |
| --- | --- |
| 0 | Lying, motors damped (limp but braked) |
| 1 | Standing |
| 10 | Lying, motors about to go free |
| 18 | Moving |
| 21 | Doing an action (pose, jump, two-leg stand) |
| 51 | Lying down |

AGIBOT notes that this is the last mode the robot was told to enter, not a live reading:
after walking, it keeps saying 18 while the robot stands still.

**About the data.**

- **`/odom` starts at zero where the robot was switched on**, x forward, y left, z up. It
  drifts as the robot walks. Its speed is in the robot's own frame, as ROS expects.
- **Time stamps are the bridge's clock when it read the value**, not when the robot
  measured it. The delay is unknown and probably a few hundredths of a second.
- **50 times a second is the ceiling** for the high-level interface. That is too slow for
  camera-plus-IMU SLAM, which is why this repository does not use that method.
- **No uncertainty values are filled in.** The covariance fields are zero. AMCL and
  slam_toolbox do not need them; `robot_localization` would, and you would have to set
  them yourself.
- **Joint order** is front-right, front-left, rear-right, rear-left; for each leg the
  sideways hip ("abad"), the forward hip, the knee. The names (`FR_abad_joint` and so on)
  are placeholders to match to a robot model file.
- **`imu_link` has no transform.** The bridge labels IMU data with that frame but does not
  say where it is. If a node needs it, publish a fixed transform from `base_link`.

## 7. What the bridge does for safety

| Rule | Default | Why |
| --- | --- | --- |
| Ignores `/cmd_vel` until `stand_up` has been called and 3 s have passed | `settle_time` | The robot refuses to walk before it stands; a command queued earlier must not fire as it rises |
| Caps speed at 0.6 m/s forward, 0.3 m/s sideways, 1.0 rad/s turning | `max_vx`, `max_vy`, `max_yaw` | The robot accepts 3.0 / 1.0 / 3.0. That is far too fast for testing |
| Rounds very small commands up to the robot's minimum, or down to zero | fixed | Section 9 |
| Stops the robot when `/cmd_vel` goes silent for 0.5 s | `cmd_timeout` | A crashed or disconnected sender must not leave the robot walking |
| Ignores commands that are not numbers | fixed | A faulty node cannot send "infinity" |
| Warns at 20% battery; at 10% stops, lies down and refuses to stand | `low_battery_pct`, `critical_battery_pct` | Under SDK control the robot has no low-battery protection and can cut power while standing |
| Emergency stop drops the robot at once and blocks stand-up until released | - | The only stop you have while the remote is disabled |
| Stops before lying down | fixed, 0.5 s | The robot refuses to lie down while walking |
| Lies the robot down when the bridge is stopped with Ctrl+C | `lie_down_on_shutdown` | Otherwise the robot would drop when the SDK link ends |

**What it does not protect against.**

- **Obstacles.** The bridge sends whatever speed it is given. Obstacle stops are the
  safety layer in the LiDAR route ([LIDAR_NAVIGATION.md](LIDAR_NAVIGATION.md)).
- **A bridge that is killed or a cable pulled.** The robot's own watchdog then acts: after
  3 s without SDK data it goes limp and drops. That is a fall onto its belly from standing
  height, not a gentle lie-down.
- **Falls, stairs, slopes.** It knows nothing about the ground.
- **Emergency stop is a drop.** It is the right action when something is about to be hit.
  For a calm stop, stop sending commands or call `lie_down`.

## 8. The idle question

When there is nothing to do, the bridge by default sends "zero speed" for half a second
and then sends nothing, so the robot stands quietly.

AGIBOT's FAQ says the robot drops if it receives no SDK data for 3 s. Their own
interactive demo stands idle without sending commands, so the link itself seems to count
as data. I could not confirm that without a robot. Step 5 of the first run tests it.

**If the robot lies down or goes limp while idle**, turn on the keep-alive:

```yaml
    idle_keepalive: true
```

The bridge then keeps sending "zero speed" 50 times a second while standing. The possible
cost, also unconfirmed: the robot may treat that as "moving at zero speed" and keep
stepping on the spot instead of standing still.

## 9. Small speeds and the dead band

The robot ignores speed commands below a minimum:

| Direction | Robot's minimum | Bridge sends zero below | Bridge rounds up between |
| --- | --- | --- | --- |
| Forward and back | 0.05 m/s | 0.025 m/s | 0.025 and 0.05 m/s |
| Sideways | 0.1 m/s | 0.05 m/s | 0.05 and 0.1 m/s |
| Turning | 0.02 rad/s | 0.01 rad/s | 0.01 and 0.02 rad/s |

Without this, a planner creeping towards its goal at 0.03 m/s would be sending commands
the robot silently ignores, and would wait for ever.

What it means for a node that sends commands:

- The robot cannot move slower than those minimums. Fine positioning has a floor of about
  5 cm/s forward and, notably, 10 cm/s sideways.
- A controller that asks for less gets the rounding in the table. The Nav2 settings in
  `d1_navigation` leave the planner's own minimum speeds at zero and rely on this; if the
  robot hunts back and forth at a goal, raise the planner's minimums to match.
- Loosen goal tolerances accordingly; a robot that cannot crawl will overshoot a 2 cm
  target.

## 10. Settings

In `d1_bridge/config/d1_bridge.yaml`. With `--symlink-install`, edits take effect at the
next launch.

| Setting | Default | Meaning |
| --- | --- | --- |
| `use_mock` | false | true: fake robot, no hardware |
| `sdk_lib_path` | `~/agibot_D1_Edu-Ultra/lib` | The SDK's `lib` folder |
| `local_ip`, `local_port`, `robot_ip` | `192.168.168.100`, 43988, `192.168.168.168` | Section 4 |
| `max_vx`, `max_vy`, `max_yaw` | 0.6, 0.3, 1.0 | Speed caps. A cap below the robot's minimum disables that direction |
| `cmd_rate` | 50.0 | How often a command is sent to the robot, per second |
| `state_rate` | 50.0 | How often sensors are read and published. 50 is the maximum |
| `cmd_timeout` | 0.5 | Seconds without `/cmd_vel` before stopping |
| `settle_time` | 3.0 | Seconds after `stand_up` before commands are accepted |
| `idle_keepalive` | false | Section 8 |
| `low_battery_pct`, `critical_battery_pct` | 20, 10 | Warn; stop and lie down |
| `odom_frame`, `base_frame`, `imu_frame` | `odom`, `base_link`, `imu_link` | Frame names |
| `publish_odom_tf` | true | false only if another node publishes `odom -> base_link` |
| `joint_suffixes` | `_abad_joint`, `_hip_joint`, `_knee_joint` | Joint name endings |
| `lie_down_on_shutdown` | true | Lie down when stopped with Ctrl+C |

Launch options: `config:=<file>` to use your own copy of the settings, `use_mock:=true`,
and `cmd_vel_topic:=<name>` to listen on another topic. The LiDAR route uses the last one
to put its safety stop between the planner and the bridge.

**Raising the speed caps.** Raise one at a time, by small steps, on open floor. Walking
shakes the camera and tilts a 2D LiDAR; the mapping and tag guides assume slow motion.

## 11. Using it from your own node

Sending commands needs nothing special: publish `geometry_msgs/Twist` on `/cmd_vel` at 10
times a second or more, and stop publishing to stop.

```python
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from std_srvs.srv import Trigger


class Walk(Node):
    """Stand up, walk forward 5 seconds, lie down."""

    def __init__(self):
        super().__init__("walk_demo")
        self.pub = self.create_publisher(Twist, "cmd_vel", 10)
        self.stand = self.create_client(Trigger, "stand_up")
        self.lie = self.create_client(Trigger, "lie_down")

    def call(self, client):
        client.wait_for_service()
        future = client.call_async(Trigger.Request())
        rclpy.spin_until_future_complete(self, future)
        return future.result()

    def run(self):
        result = self.call(self.stand)
        if not result.success:
            self.get_logger().error(result.message)
            return
        end = self.get_clock().now().nanoseconds + int(8e9)     # 3 s to rise + 5 s
        msg = Twist()
        msg.linear.x = 0.2
        while rclpy.ok() and self.get_clock().now().nanoseconds < end:
            self.pub.publish(msg)                               # ignored while rising
            rclpy.spin_once(self, timeout_sec=0.05)
        self.call(self.lie)


def main():
    rclpy.init()
    node = Walk()
    node.run()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
```

This example was written against the bridge's interface and has not been run.

Points to keep:

- **Check the service reply.** `stand_up` answers `success: false` with a reason when the
  emergency stop is engaged, the battery is too low, the robot is already up, or the
  robot refused.
- **Watch `/bridge_state`** rather than guessing when the robot is ready: commands are
  forwarded only in `active`.
- **Keep publishing.** One message moves the robot for half a second.
- **A joystick** works through the standard `teleop_twist_joy` package, which publishes
  `/cmd_vel`. Map a button to `/e_stop` with your own small node.

## 12. How it is built, and extending it

| File | Role |
| --- | --- |
| `d1_bridge/core.py` | All the rules in section 7. No ROS in it, so it is tested on any computer |
| `d1_bridge/bridge_node.py` | The ROS 2 node: parameters, topics, timers, and the calls to the SDK's getters |
| `d1_bridge/mock_sdk.py` | The fake robot, with the same function names as the SDK |
| `config/d1_bridge.yaml`, `launch/bridge.launch.py` | Settings and start-up |
| `test/test_core.py` | The unit tests |

The bridge moves through five states:

```
idle --stand_up--> settling --3 s--> active --lie_down or low battery--> stopping --> idle
any state --e_stop true--> estop (robot limp) --e_stop false--> idle
```

**To add an SDK action**, for example the handshake (`shakeHand()` in AGIBOT's reference;
check the exact name in `third_party/agibot_sdk/docs/api_zsl-1.md`): add a method to
`BridgeLogic` in `core.py` that refuses unless the state is `active` and the stop is
clear, calls the SDK function and records its return code; add the same function to
`mock_sdk.py`; add a `Trigger` service in `bridge_node.py`; add a test. Think hard before
exposing jump or backflip as a service that any node on the network can call.

**Run the tests** after any change:

```bash
cd ~/d1_ws/src/d1-ultra-navigation/d1_bridge && python3 -m pytest test
```

## 13. Network and performance notes

- **ROS 2 chatter on the robot link.** The author of a community driver reports that
  ROS 2's discovery traffic drowned the SDK's small packets until ROS 2 was kept off that
  link. If the robot ignores commands or goes limp while ROS 2 is running, see "Network
  note" in [third_party/agibot-controller-ros2.md](third_party/agibot-controller-ros2.md).
  I have not reproduced the problem or the cure.
- **Wi-Fi** adds delay and dropouts. A dropout longer than 3 s drops the robot.
- **Load.** The bridge is light: one Python process doing about a hundred small calls a
  second. On the robot's own computer it still must be kept off the controller's processor
  core ([ON_ROBOT_COMPUTER.md](ON_ROBOT_COMPUTER.md)).
- **One SDK client at a time.** Do not run AGIBOT's demos, the community controller or a
  second bridge alongside; they would fight over the same port and the same robot.
- **"Push-ups" with the remote.** AGIBOT's FAQ says that if `SDK_CLIENT_IP` is set and
  that address does not exist when the robot boots (cable unplugged, network not up), the
  robot does a push-up on the spot when told to stand by the remote. Boot with the cable
  connected, or remove the setting.

## 14. Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| "SDK library folder not found" | `sdk_lib_path` wrong, or the link from section 3 missing | `ls ~/agibot_D1_Edu-Ultra/lib/zsl-1` |
| Cannot import `mc_sdk_zsl_1_py` | Python is not 3.10, or wrong processor type | `python3 --version`; `uname -m` |
| Import fails naming a missing `libmc_sdk_zsl_1_*.so` or a Boost library | Loader cannot find the SDK's library, or Boost not installed | `export LD_LIBRARY_PATH=~/agibot_D1_Edu-Ultra/lib/zsl-1/$(uname -m):$LD_LIBRARY_PATH`; `sudo apt install libboost-all-dev` |
| "No connection to the robot"; no `/battery_state` | Addresses disagree, or the robot was not rebooted after the change | `ping` the robot; compare `target_ip` with `local_ip`; reboot the robot |
| Connected over Wi-Fi, not over Ethernet | `SDK_CLIENT_IP` not set on the robot | Section 4, step 2 |
| It worked, then stopped after a firmware update | The update reset the robot's settings | Redo section 4 |
| `stand_up` answers "state machine switch failed (0x3007)" | The robot is not in a state it can stand from, or the remote took over | Lie it flat, legs folded; restart the bridge |
| `stand_up` answers "motor ..." (0x3009 to 0x3012) | A motor reports a fault, is out of range or disabled | Power the robot off, straighten the legs, power on; if it repeats, contact AGIBOT |
| "Robot rejected a command: velocity command too large (0x3013)" | A cap was raised past the robot's limit | Lower `max_vx`, `max_vy`, `max_yaw` |
| Stands, but ignores `/cmd_vel` | Still `settling`; stop engaged; nothing publishing; or the publisher uses another topic name | `ros2 topic echo /bridge_state`; `ros2 topic hz /cmd_vel` |
| Moves in bursts | Commands arrive less often than every 0.5 s | Publish at 10 per second or more |
| Will not move slowly, or jumps from still to a walk | The dead band | Section 9 |
| Lies down or goes limp when idle | The robot wants continuous data | `idle_keepalive: true`, section 8 |
| Steps on the spot when idle with keep-alive on | Zero-speed commands keep it in walking mode | `idle_keepalive: false` |
| Goes limp while ROS 2 runs, fine with AGIBOT's demo | ROS 2 traffic on the robot link | Section 13 |
| Lies down by itself and refuses to stand | Battery at or below 10% | Charge it |
| TF warnings about two publishers of `odom -> base_link` | Another node also publishes it | `publish_odom_tf: false` in one of them |
| `/odom` position jumps or runs away | Leg odometry slipping, or the robot was lifted | Measure it: [LIDAR_NAVIGATION.md](LIDAR_NAVIGATION.md), section 3 |
| Remote does nothing | The bridge is running | Stop the bridge; restart the robot if needed |

## 15. Checklist

- [ ] Fake-robot run works: stand, drive, `/odom` moves
- [ ] Computer pings the robot; robot's `target_ip` equals the bridge's `local_ip`
- [ ] `/battery_state` shows a value
- [ ] On a stand: emergency stop, stand, idle 20 s, move, timeout, lie down, clean exit
- [ ] The `/e_stop` command is ready in a terminal or on a button
- [ ] On the floor: the same again, speed caps still at their defaults
- [ ] Idle behaviour noted; `idle_keepalive` set if needed

## References

- AGIBOT's SDK documentation (stored here, in Chinese): `third_party/agibot_sdk/docs/`
  - `api_zsl-1.md`: every function, its limits and return codes
  - `deploy.md`: network set-up and login
  - `faq.md`: watchdog, battery, remote
- AGIBOT's demo programs: `third_party/agibot_sdk/demo/zsl-1/`
- A community ROS 2 driver for the same robot: [third_party/agibot-controller-ros2.md](third_party/agibot-controller-ros2.md)
- ROS conventions for frames and units: REP 103 and REP 105
