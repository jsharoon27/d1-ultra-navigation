# slam_toolbox

**Source.** <https://github.com/SteveMacenski/slam_toolbox>, branch `humble`, at
`third_party/slam_toolbox`. LGPL-2.1.

**What it is.** 2D LiDAR SLAM for ROS 2: builds an occupancy-grid map while tracking the
robot in it, closes loops, and can save a map and continue or localise in it later.

**What this repository uses.** `d1_navigation/launch/mapping.launch.py` runs its
asynchronous mapping node with `config/slam_overrides.yaml` applied over its defaults.

**Install the packaged version.**

```bash
sudo apt install ros-humble-slam-toolbox
```

**What it needs.** A 2D `LaserScan` on `/scan`, odometry (`odom -> base_link`), and the
fixed transform from the body to the LiDAR.

**Getting a good map with a legged robot.**
- Walk slowly and turn gently; body tilt tips the scan plane.
- Return to the start to close the loop before saving.
- If walls appear doubled, the LiDAR position or rotation given to the launch file is wrong,
  or the odometry is drifting badly.
- Save with `ros2 run nav2_map_server map_saver_cli -f ~/maps/name`.

**Common problems.**
- *"Message filter dropping message"*: the transform to the LiDAR frame is missing or its
  name does not match the scan's `frame_id`.
- *Map does not grow*: the robot has not moved far enough since the last scan was added
  (`minimum_travel_distance` and `minimum_travel_heading`).
