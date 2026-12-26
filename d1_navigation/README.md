# d1_navigation

LiDAR driver, mapping (slam_toolbox), navigation (Nav2) and a safety stop for the AGIBOT D1
Ultra with a 2D LiDAR. Needs `d1_bridge`. Parts, installation and step-by-step use are in
[SETUP.md](../SETUP.md).

**Status: unit-tested and checked against the upstream Humble defaults; not yet run under
ROS 2 or on the robot.**

| File | What it does |
| --- | --- |
| `launch/robot.launch.py` | Bridge, LiDAR driver, LiDAR position transform, safety stop |
| `launch/mapping.launch.py` | The above plus slam_toolbox |
| `launch/navigation.launch.py` | The above plus Nav2 on a saved map |
| `config/slam_overrides.yaml` | Changes to slam_toolbox's defaults |
| `config/nav2_overrides.yaml` | Changes to Nav2's defaults (speeds, robot outline, frames) |
| `config/collision_monitor.yaml` | Stop and slow-down zones |

`navigation.launch.py` takes the Nav2 default parameters installed on your machine and
applies `nav2_overrides.yaml` on top, so the override file stays short. It warns at start-up
if an override key is not in the defaults.

Velocity commands flow: Nav2 or keyboard -> `cmd_vel` -> safety stop -> `cmd_vel_safe` ->
bridge -> robot. With `safety:=false` the bridge listens to `cmd_vel` directly.

Tests: `python3 -m pytest test`

## Full guide

[docs/LIDAR_NAVIGATION.md](../docs/LIDAR_NAVIGATION.md) covers mounting, LiDAR checks, mapping,
navigation, obstacle avoidance and tuning. `config/nav2_overrides_legged.yaml` is an optional,
gentler set of Nav2 settings for a walking robot (untested starting points).
