# sllidar_ros2

**Source.** <https://github.com/Slamtec/sllidar_ros2> at `third_party/sllidar_ros2`.
BSD-2-Clause.

**What it is.** Slamtec's ROS 2 driver for RPLIDAR scanners (A-series, S-series, C1). It
reads the scanner over USB serial and publishes `sensor_msgs/LaserScan` on `/scan`.

**What this repository uses.** `d1_navigation/launch/robot.launch.py` starts its
`sllidar_node` with settings for the RPLIDAR C1.

**Build.** It is not packaged for `apt`, so build it in your workspace:

```bash
# the driver is already in this repository at third_party/sllidar_ros2
ln -s "$(pwd)/third_party/sllidar_ros2" ~/d1_ws/src/sllidar_ros2
cd ~/d1_ws && colcon build --packages-select sllidar_ros2
sudo usermod -aG dialout $USER     # then log out and in
```

**Baud rate by model** (the `serial_baudrate` launch option): C1 460800; A1 115200;
A2M12, A3, S1 256000; S2, S3 1000000.

**Common problems.**
- *"Operation timeout" or cannot bind to the port*: wrong baud rate for the model, or wrong
  port. `ls /dev/ttyUSB*` shows the port.
- *Permission denied on `/dev/ttyUSB0`*: you are not in the `dialout` group yet.
- *The port disappears on Ubuntu 22.04*: the `brltty` service can grab USB serial adapters.
  `sudo apt remove brltty` frees them.
- *Scan appears rotated*: set `laser_yaw` in the launch options to the scanner's mounting
  rotation.
