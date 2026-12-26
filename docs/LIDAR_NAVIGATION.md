# 2D LiDAR mapping and navigation guide for the AGIBOT D1 Ultra

How to go from a 2D LiDAR bolted to the robot to a saved map, autonomous point-to-point
navigation and obstacle avoidance, using this repository's `d1_navigation` package with
slam_toolbox and Nav2.

**Status: untested on hardware.** The package's settings are checked by unit tests against
the stock Nav2 and slam_toolbox settings stored in this repository, so there are no
misspelt parameters. Nothing here has been run under ROS 2 or on a robot. Numbers described
as starting points are exactly that. Keep the robot on a stand or held for first runs.

Before this guide: install the software ([INSTALL_RK3588.md](INSTALL_RK3588.md), sections 1
to 8) and pass its five first-run tests. Parts and prices are in [SETUP.md](../SETUP.md).

## 1. What you get, and what you do not

| You get | You do not get |
| --- | --- |
| A 2D floor-plan map of an indoor space | Stairs, ramps, kerbs or drop-offs: the LiDAR cannot see them |
| The robot knowing where it is on that map | Obstacles below or above the LiDAR's height: table tops, low boxes, cables, chair legs under a seat |
| Walking to a goal you click, planning around walls | Reliable detection of glass, mirrors and shiny black surfaces |
| Stopping and re-planning for people and objects at LiDAR height | Outdoor use on uneven ground |
| A safety stop independent of the planner | Side-stepping: the robot is driven forward, back and turning only |

## 2. How it fits together

```
 LiDAR --USB--> sllidar_node --/scan--> slam_toolbox (mapping)  --> /map, TF map->odom
                                   |--> AMCL (navigation)       --> TF map->odom
                                   |--> Nav2 cost maps
                                   '--> collision_monitor (safety)

 RViz goal --> Nav2 planner --> Nav2 controller --> velocity_smoother --/cmd_vel-->
               collision_monitor --/cmd_vel_safe--> d1_bridge --SDK--> robot

 robot --SDK--> d1_bridge --> /odom, TF odom->base_link, /imu/data
```

Coordinate frames, which every part depends on:

| Frame | Meaning | Published by |
| --- | --- | --- |
| `map` | The saved map; fixed | slam_toolbox while mapping, AMCL while navigating |
| `odom` | Where the robot thinks it started; drifts slowly | `d1_bridge`, from the robot's leg odometry |
| `base_link` | Centre of the robot's body; x forward, y left, z up | `d1_bridge` |
| `laser` | The LiDAR | A fixed transform from your `laser_x/y/z/yaw` values |

The LiDAR corrects the drift of the leg odometry. The worse the odometry, the harder that
job, which is why section 5 measures it first.

Three launch files:

| Launch file | Starts |
| --- | --- |
| `robot.launch.py` | Bridge, LiDAR driver, LiDAR position, safety stop. Included by the other two |
| `mapping.launch.py` | The above plus slam_toolbox |
| `navigation.launch.py` | The above plus Nav2 with AMCL on a saved map |

## 3. Mount the LiDAR

This decides map quality more than any setting.

- **Level.** The scan plane must be parallel to the floor when the robot stands. A LiDAR
  tilted 2 degrees hits the floor 4 m away if it is 15 cm up.
- **High and clear.** On top of the body, with nothing taller in its plane. Anything that
  blocks part of the circle (a handle, an antenna, another sensor) shows up as a permanent
  obstacle; section 4 shows how to ignore near returns.
- **Rigid.** A bracket that wobbles blurs the map.
- **Upright.** The launch files handle a rotated LiDAR (`laser_yaw`) but not an
  upside-down one.
- **Cable** strain-relieved, clear of the legs.

Measure, with the robot standing, from the centre of the body to the centre of the LiDAR:

| Value | Direction | Example |
| --- | --- | --- |
| `laser_x` | Forward (negative if behind centre) | 0.10 |
| `laser_y` | Left (negative if right) | 0.0 |
| `laser_z` | Up | 0.15 |
| `laser_yaw` | Rotation about vertical, radians. 0 when the LiDAR's forward mark points forward; 3.1416 if it points backward | 0.0 |

An error of a few centimetres in x or y matters little. An error in yaw matters a lot: 3
degrees wrong and walls bend as the robot turns.

## 4. Bring up the LiDAR

```bash
ls -l /dev/ttyUSB*                       # the LiDAR's USB adapter
groups | grep dialout                    # your user must be in this group
```

Give the port a fixed name so it does not change when other USB devices are plugged in:

```bash
udevadm info -a -n /dev/ttyUSB0 | grep -E '{idVendor}|{idProduct}' | head -2
echo 'KERNEL=="ttyUSB*", ATTRS{idVendor}=="<vendor>", ATTRS{idProduct}=="<product>", MODE="0666", SYMLINK+="rplidar"' \
     | sudo tee /etc/udev/rules.d/99-rplidar.rules
sudo udevadm control --reload && sudo udevadm trigger
ls -l /dev/rplidar
```

Start the robot side only, robot lying down:

```bash
ros2 launch d1_navigation robot.launch.py serial_port:=/dev/rplidar \
     laser_x:=0.10 laser_z:=0.15
ros2 topic hz /scan                      # about 10 for the RPLIDAR C1
ros2 topic echo /scan --once | head -20
```

| Option | Default | Use |
| --- | --- | --- |
| `serial_port` | `/dev/ttyUSB0` | The LiDAR's port |
| `serial_baudrate` | `460800` (RPLIDAR C1) | Other Slamtec models use other rates; see `third_party/sllidar_ros2/launch/` for each model's value |
| `lidar_driver` | `sllidar` | `none` if you start another brand's driver yourself; it must publish `/scan` in frame `laser` |
| `safety` | `true` | `false` turns the safety stop off |
| `use_mock` | `false` | `true` runs without the robot (there is no fake LiDAR) |

**Look at the scan.** On the laptop (same network, ROS 2 Humble, same `ROS_DOMAIN_ID`):

```bash
rviz2
```

Set **Fixed Frame** to `base_link`, add a **LaserScan** display on `/scan`, and add **TF**.
Check three things:

1. **Direction.** Stand in front of the robot: your legs must appear on the +x side (the
   red axis of `base_link`). If they appear behind, `laser_yaw` is off by 3.1416; to one
   side, by 1.5708.
2. **Left and right.** Hold something out to the robot's left: it must appear on +y
   (green axis). If mirrored, the LiDAR is upside down.
3. **Self-hits.** Points that stay fixed close to the centre are the robot's own body or
   mounts. Note their distance; `min_laser_range` in `slam_overrides.yaml` (0.25 m) must
   be larger. The safety box in section 6 must not contain them either.

## 5. Check the odometry

slam_toolbox starts each scan match from where the leg odometry says the robot is.

```bash
ros2 service call /stand_up std_srvs/srv/Trigger
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

| Test | How | Good | Poor |
| --- | --- | --- | --- |
| Straight | Tape 2.00 m on the floor, walk it, read `ros2 topic echo /odom --once` before and after | Within 10% | Over 20% |
| Turn | Mark the heading, turn one full circle on the spot, compare the yaw | Within 15 degrees | Over 30 degrees |
| Square | Walk a 2 m square back to the start | Ends within 0.3 m | Over 0.6 m |

If it is poor: walk slower, on a floor with grip, and turn in gentle arcs. In mapping,
lower `minimum_travel_distance` and `minimum_travel_heading` (section 8) so the LiDAR
corrects more often.

## 6. Test the safety stop before anything autonomous

The safety layer (`collision_monitor`) reads `/scan` directly and edits the velocity
command on its way to the robot. It applies to keyboard driving too.

| Zone | Shape, in metres from the body centre | Effect |
| --- | --- | --- |
| Stop | x from 0 to 0.62, y within 0.24 either side: about 0.3 m ahead of the nose | Command becomes zero |
| Slow | x from -0.45 to 1.0, y within 0.40 either side | Speed cut to 40% |
| Data lost | No `/scan` for 2 s | Command becomes zero |

Test, robot standing on the floor, keyboard driving at low speed:

1. Walk toward a cardboard box. It should slow about 0.7 m away and stop about 0.3 m away.
2. Remove the box: it should move again.
3. Unplug the LiDAR while walking slowly in open space: it should stop within about 2 s.

To see the zones in RViz, add **Polygon** displays on `/polygon_stop` and
`/polygon_slowdown`.

Notes:

- The stop zone only looks **forward**. Reversing is not protected.
- Up to 3 stray points inside a zone are ignored (`max_points`), so a thin chair leg may
  not trigger it.
- If the robot refuses to move in open space, something on the robot is inside the stop
  zone; check section 4, step 3.
- Boxed in? Relaunch with `safety:=false` and drive out by hand.
- Zones are set in `d1_navigation/config/collision_monitor.yaml`.

## 7. Build a map

**Prepare the space.** Close doors you do not want mapped through. Remove clutter at LiDAR
height. Ask people to stay out or stand still: a person standing in one place becomes a
pillar on the map.

**Start.**

```bash
ros2 launch d1_navigation mapping.launch.py serial_port:=/dev/rplidar \
     laser_x:=0.10 laser_z:=0.15
ros2 service call /stand_up std_srvs/srv/Trigger
ros2 run teleop_twist_keyboard teleop_twist_keyboard      # set speed to about 0.2-0.3 m/s
```

On the laptop: `ros2 launch nav2_bringup rviz_launch.py`, or plain `rviz2` with Fixed
Frame `map` and displays for **Map** (`/map`), **LaserScan** and **TF**. The map redraws
every 5 seconds.

**Drive well.**

1. Stand still for 5 seconds at the start so the first scans are clean.
2. Walk slowly. Turn in wide arcs; turning on the spot is where a walking robot's odometry
   is worst.
3. Follow the walls of a room once, then cross the middle.
4. **Close loops.** Return to places you have already mapped, approaching from the same
   direction. When slam_toolbox recognises the place, the map visibly snaps straight.
5. In long corridors, go slowly and keep doorways or furniture in view: a featureless
   corridor gives the LiDAR nothing to measure forward motion with.
6. Finish where you started.

**Watch for trouble while mapping.**

| You see | Meaning | Do |
| --- | --- | --- |
| A wall drawn twice, slightly apart | Odometry drift not yet corrected | Walk back to a known area to close the loop |
| A room rotated against its neighbour | A bad turn | Revisit the doorway slowly; if it stays, restart |
| Dots that follow the robot | Self-hits | Raise `min_laser_range` |
| Walls thicker each pass | LiDAR not level, or body sway | Slow down; re-level the mount |
| Map stops growing | `/scan` or `/odom` stopped | `ros2 topic hz /scan /odom` |

**Save.** Before stopping the launch:

```bash
mkdir -p ~/maps
ros2 run nav2_map_server map_saver_cli -f ~/maps/home
ros2 service call /slam_toolbox/serialize_map slam_toolbox/srv/SerializePoseGraph \
     "{filename: '$HOME/maps/home_graph'}"
ls ~/maps        # home.pgm home.yaml home_graph.data home_graph.posegraph
```

- `home.pgm` and `home.yaml` are what navigation uses.
- The `home_graph` files are slam_toolbox's own format; keep them if you might extend the
  map later.

**Check and clean the map.** `home.pgm` is an image: white is free, black is occupied,
grey is unknown. Open it in any image editor.

- Erase blobs left by people or moved objects (paint white).
- Draw black lines across places the robot must not go that the LiDAR cannot see: the top
  of stairs, a glass wall, a low table.
- Do not resize, rotate or crop the image.

`home.yaml` holds `resolution` (0.05 m per pixel), `origin`, and thresholds. Leave it as
written. If you move the files, the `image:` line must still point at the `.pgm`.

## 8. Mapping settings

In `d1_navigation/config/slam_overrides.yaml`, applied over slam_toolbox's defaults
(`third_party/slam_toolbox/config/mapper_params_online_async.yaml`):

| Setting | Here | Stock | Change it when |
| --- | --- | --- | --- |
| `base_frame` | `base_link` | `base_footprint` | Never; it must match the bridge |
| `min_laser_range` | 0.25 m | 0.0 | Raise if the robot's own parts appear in the map |
| `minimum_travel_distance` | 0.3 m | 0.5 | Lower (0.2) if odometry is poor; raise for large spaces to save CPU |
| `minimum_travel_heading` | 0.3 rad | 0.5 | Lower (0.2) if turns smear the map |

Stock values worth knowing; add them to the file to change them:

| Setting | Stock | Meaning |
| --- | --- | --- |
| `resolution` | 0.05 | Map cell size in metres. 0.05 suits rooms and corridors |
| `max_laser_range` | 20.0 | Set to your LiDAR's real range (12.0 for the C1) |
| `map_update_interval` | 5.0 | Seconds between map redraws |
| `do_loop_closing` | true | Leave on |
| `loop_search_maximum_distance` | 3.0 | How far apart two visits can be and still be matched |
| `transform_timeout` | 0.2 | Raise to 0.5 if you see "transform timeout" warnings |

## 9. Navigate

```bash
ros2 launch d1_navigation navigation.launch.py map:=$HOME/maps/home.yaml \
     serial_port:=/dev/rplidar laser_x:=0.10 laser_z:=0.15
ros2 service call /stand_up std_srvs/srv/Trigger
```

`map` must be a full path. The launch prints where it wrote the merged settings, and warns
if a setting in your overrides file does not exist in Nav2's defaults.

On the laptop: `ros2 launch nav2_bringup rviz_launch.py`.

1. **Tell it where the robot is.** Click **2D Pose Estimate**, click the robot's position
   on the map and drag in the direction it faces. The scan (coloured dots) should now lie
   on the map's walls. If it is off, do it again.
2. **Let it settle.** Drive a metre or turn a little by keyboard; the cloud of arrows
   (AMCL's guesses) should shrink.
3. **Send a goal.** Click **Nav2 Goal**, click the destination and drag for the final
   heading. A path appears and the robot walks it.
4. **Stop.** The **Cancel** button in the Nav2 panel, or publish the emergency stop:
   `ros2 topic pub --once /e_stop std_msgs/msg/Bool "{data: true}"` (this drops the robot).

**First goals:** 1 to 2 m away in open space, with your hand near the keyboard. Then
around a corner. Then through a doorway. Then with an obstacle placed on the path.

**Without RViz**, from a terminal (position in metres on the map, `w: 1.0` faces along +x):

```bash
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
 "{pose: {header: {frame_id: map}, pose: {position: {x: 2.0, y: 0.5}, orientation: {w: 1.0}}}}"
```

**Several stops in a row.** In RViz's Nav2 panel, switch to waypoint mode, click several
goals, and start. Or from a script, with `sudo apt install ros-humble-nav2-simple-commander`:

```python
import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator

def pose(nav, x, y, w=1.0, z=0.0):
    p = PoseStamped()
    p.header.frame_id = "map"
    p.header.stamp = nav.get_clock().now().to_msg()
    p.pose.position.x, p.pose.position.y = x, y
    p.pose.orientation.w, p.pose.orientation.z = w, z
    return p

rclpy.init()
nav = BasicNavigator()
nav.waitUntilNav2Active()                 # the initial pose must already be set
route = [pose(nav, 2.0, 0.5), pose(nav, 4.0, 2.0), pose(nav, 0.0, 0.0)]
for lap in range(3):                      # patrol three times
    nav.followWaypoints(route)
    while not nav.isTaskComplete():       # this call also processes messages
        pass
    print("lap", lap + 1, nav.getResult())
rclpy.shutdown()
```

I have not run this script. Read coordinates for your own map from RViz's **Publish Point**
tool (`ros2 topic echo /clicked_point`).

**If the robot is lost** (scan no longer on the walls): set the pose again with **2D Pose
Estimate**. To make AMCL search the whole map instead:
`ros2 service call /reinitialize_global_localization std_srvs/srv/Empty`, then turn slowly
on the spot.

## 10. How obstacle avoidance works

Two layers, both fed by the LiDAR.

**Layer 1: Nav2's cost maps.**

- The **global cost map** is the saved map plus what the LiDAR sees now. The planner finds
  a route through it.
- The **local cost map** is a 3 m by 3 m window that moves with the robot. The controller
  steers within it 20 times a second.
- Each obstacle is surrounded by a zone of rising cost, 0.55 m wide by default
  (`inflation_radius`), so paths keep away from walls instead of brushing them.
- An obstacle that was not on the map (a person, a box) appears when the LiDAR sees it
  within 2.5 m, and the robot re-plans around it. It is cleared when the LiDAR sees
  through that spot again.
- If the way is blocked, Nav2 tries recovery moves: wait, back up, spin, re-plan.

**Layer 2: the safety stop** of section 6. It knows nothing about plans. Anything in the
box ahead stops the robot, whatever the planner decided.

**The robot's outline** is set to 0.70 m by 0.40 m (`footprint`), a margin over the body.
Enlarge it if you mount anything that sticks out.

**What neither layer can do:** see anything outside the LiDAR's single horizontal slice.
Mark such places on the map by hand (section 7) and keep cables and low objects off the
floor.

## 11. Tuning for a walking robot

Nav2's defaults assume a small wheeled robot. `nav2_overrides.yaml` changes only what is
needed to run: frame name, speed limits and outline. A second file,
`nav2_overrides_legged.yaml`, holds gentler starting points:

```bash
ros2 launch d1_navigation navigation.launch.py map:=$HOME/maps/home.yaml \
     overrides:=$(ros2 pkg prefix d1_navigation)/share/d1_navigation/config/nav2_overrides_legged.yaml \
     serial_port:=/dev/rplidar laser_x:=0.10 laser_z:=0.15
```

| Setting | Stock | Basic file | Legged file | Why |
| --- | --- | --- | --- | --- |
| `max_vel_x` | 0.26 m/s | 0.4 | 0.4 | Walking pace. Must not exceed `max_vx` in `d1_bridge.yaml` |
| `max_vel_theta` | 1.0 rad/s | 0.8 | 0.8 | Must not exceed `max_yaw` in `d1_bridge.yaml` |
| `acc_lim_x` / `decel_lim_x` | 2.5 / -2.5 | stock | 1.0 / -1.5 | A walking robot cannot change speed that fast |
| `acc_lim_theta` / `decel_lim_theta` | 3.2 / -3.2 | stock | 1.5 / -2.0 | Same, for turning |
| `min_speed_theta` | 0.0 | stock | 0.1 | The robot ignores turn commands under 0.02 rad/s; avoids commands it cannot execute |
| `xy_goal_tolerance` | 0.25 m | stock | 0.30 | Stops shuffling at the goal |
| `yaw_goal_tolerance` | 0.25 rad | stock | 0.35 | Same, for the final heading |
| `movement_time_allowance` | 10 s | stock | 15 | Walking starts slowly; avoids false "stuck" recoveries |
| `sim_time` | 1.7 s | stock | 2.0 | Looks a little further ahead |
| `inflation_radius` | 0.55 m | stock | 0.60 | Room for body sway |
| AMCL `alpha1` to `alpha4` | 0.2 | stock | 0.3 | Trusts leg odometry less |
| AMCL `update_min_d` / `update_min_a` | 0.25 m / 0.2 rad | stock | 0.15 / 0.15 | Corrects position more often |
| AMCL `laser_max_range` | 100 | stock | 12.0 | The C1's real range |

To change more, copy either file, edit it, and pass it as `overrides:=`. The launch warns
about any setting name that Nav2 does not have.

**Symptoms and what to adjust:**

| Symptom | Try |
| --- | --- |
| Shuffles back and forth at the goal | Larger goal tolerances |
| Hugs or clips corners | Larger `inflation_radius`, or a larger `footprint` |
| Will not go through a doorway it fits | Smaller `inflation_radius` (not below about 0.35), check `footprint` |
| Jerky starts and stops | Lower acceleration limits |
| Stops and "recovers" for no reason | Longer `movement_time_allowance` |
| Position on the map jumps | Lower AMCL `alpha` values slightly; check the map matches the room |
| Position drifts off the walls | Higher AMCL `alpha` values; smaller `update_min_d` |
| Oscillates left and right in corridors | Lower `max_vel_theta`; longer `sim_time` |

**Speed limits live in two places.** Nav2's limits must be at or below the bridge's
(`max_vx`, `max_yaw` in `d1_bridge.yaml`), which cap whatever arrives. The robot also has
minimum speeds (0.05 m/s forward, 0.02 rad/s turning); the bridge rounds smaller commands
up to the minimum or down to zero.

## 12. Day-to-day use

- **Start order:** robot on, board on, launch navigation, stand up, set the pose.
- **Same start spot.** If the robot always starts from the same marked spot and heading,
  you can set the pose from a script instead of clicking:

```bash
ros2 topic pub --once /initialpose geometry_msgs/msg/PoseWithCovarianceStamped \
 "{header: {frame_id: map}, pose: {pose: {position: {x: 0.0, y: 0.0}, orientation: {w: 1.0}}}}"
```

- **Several maps:** save each under its own name and pass the one you need as `map:=`.
- **The room changed.** Moved furniture is tolerated. If walls of clutter changed a lot
  and localisation becomes unreliable, map again.
- **Battery.** The bridge lies the robot down at 10%. Watch
  `ros2 topic echo /battery_state --once` on long runs.
- **Handheld remote.** It does not work while the bridge runs.

## 13. Limits and safety

- Flat indoor floors only.
- Nobody should rely on the safety stop to protect people; it is a convenience layer with
  one sensor at one height, and it does not cover reversing.
- Supervise every run. Keep the emergency stop command ready in a terminal.
- Keep children, pets, stairs and glass doors out of the operating area, or mark them on
  the map.
- Start slow (0.2 to 0.3 m/s) and raise limits only after many clean runs.

## 14. Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| No `/scan` | Port, permissions or baud rate | Section 4; `serial_baudrate` for your model |
| `/scan` present, nothing in RViz | Fixed Frame wrong, or laptop on another ROS domain | Set Fixed Frame; match `ROS_DOMAIN_ID` |
| Scan appears rotated or mirrored | `laser_yaw` wrong, or LiDAR upside down | Section 4 |
| slam_toolbox: "transform timeout" or drops scans | Bridge not running, or clocks differ between machines | `ros2 topic hz /odom`; set `transform_timeout: 0.5` |
| Map smears when turning | Odometry poor in turns, or `laser_yaw` slightly off | Section 5; re-measure yaw; wide arcs |
| Map never closes loops | Too few revisits, or too little overlap | Section 7's driving steps |
| Nav2 will not start: "map file not found" | `map:=` not a full path, or `image:` line wrong | Use `$HOME/maps/home.yaml` |
| Nav2 waits for ever at start | No initial pose yet | **2D Pose Estimate** |
| "Robot is out of bounds of the costmap" | Initial pose set outside the map | Set it again |
| Goal rejected or "no valid path" | Goal inside an obstacle or its inflation zone, or unknown space | Choose a goal in white space, away from walls |
| Robot plans but does not move | Safety stop active, or robot not stood up | `ros2 topic echo /cmd_vel_safe`; section 6 |
| Robot moves under keyboard but not Nav2 | Commands below the robot's minimum speed | Use the legged file (section 11) |
| Robot spins in place for ever | Localisation lost | Set the pose again |
| Robot stops in open space | Self-hit inside the stop zone | Section 4, step 3 |
| Drives into something low | Below the scan plane | Mark it on the map |
| Everything slows after minutes | Board overheating | [RK3588_MANUAL.md](RK3588_MANUAL.md), section 6 |

Useful checks:

```bash
ros2 topic hz /scan /odom /cmd_vel /cmd_vel_safe
ros2 run tf2_ros tf2_echo map base_link          # where Nav2 thinks the robot is
ros2 run tf2_tools view_frames                   # draws the frame tree to a PDF
ros2 lifecycle get /controller_server            # should be "active"
```

## 15. Checklist

- [ ] LiDAR level, rigid, clear all round; position measured
- [ ] `/scan` at the expected rate; direction and left-right correct in RViz
- [ ] No self-hits beyond `min_laser_range` or inside the stop zone
- [ ] Odometry tests pass
- [ ] Safety stop: slows, stops, resumes, and stops on lost LiDAR
- [ ] Map built with closed loops; saved; cleaned; no-go places drawn in
- [ ] Initial pose set; scan sits on the map's walls
- [ ] Short goal, corner goal, doorway goal, obstacle-on-path goal all succeed
- [ ] Emergency stop command ready in a terminal

## References

- Nav2 documentation: <https://docs.nav2.org>
- slam_toolbox: `third_party/slam_toolbox/README.md`
- Nav2's stock settings: `third_party/navigation2/nav2_bringup/params/nav2_params.yaml`
- Papers: [PUBLICATIONS.md](PUBLICATIONS.md), sections "Nav2 and ROS 2" and "slam_toolbox"
