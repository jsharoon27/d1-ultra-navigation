# Nav2 (navigation2)

**Source.** <https://github.com/ros-navigation/navigation2>, branch `humble`, at
`third_party/navigation2`. Mostly Apache-2.0, with some BSD and LGPL packages.

**What it is.** The standard ROS 2 navigation system: global path planning, local control,
cost maps built from sensors, recovery behaviours, localisation (AMCL) and a behaviour tree
that ties them together.

**What this repository uses.** `d1_navigation` runs Nav2's standard bring-up on a saved
map, with a short override file (`config/nav2_overrides.yaml`) on top of Nav2's default
parameters, plus the Collision Monitor as an independent safety stop.

**Install the packaged version; do not build this source.**

```bash
sudo apt install ros-humble-navigation2 ros-humble-nav2-bringup
```

The linked source is for reading: the default parameter file is
`nav2_bringup/params/nav2_params.yaml`, and every parameter is documented at
<https://docs.nav2.org/configuration/>.

**What it needs from the robot.**
- A range sensor publishing `LaserScan` or `PointCloud2`. A camera alone is not enough.
- Odometry and the `odom -> base_link` transform (from `d1_bridge`).
- A `map -> odom` transform (from AMCL, slam_toolbox, or `d1_tag_localization`).
- A `cmd_vel` consumer (`d1_bridge`).

**Settings that matter for a legged robot.**
- The D1 ignores small commands (below 0.05 m/s forward, 0.02 rad/s). `d1_bridge` rounds
  them, but goal tolerances tighter than about 0.1 m will make it shuffle.
- The body sways, so inflate the footprint a little.
- It can side-step, but this configuration drives it like a two-wheeled base. Enabling
  side-stepping means setting `max_vel_y` and the omni motion model.

**Common problems.**
- *"Timed out waiting for transform"*: a frame is missing. `ros2 run tf2_tools view_frames`
  shows the tree; it must connect `map -> odom -> base_link -> laser`.
- *Robot will not move, no error*: check `/cmd_vel` is being published and that the
  collision monitor is not holding it (see `polygon_stop` in RViz).
- *Parameters appear to be ignored*: a misspelt key is silently dropped.
  `navigation.launch.py` prints a warning for override keys that are not in the defaults.
