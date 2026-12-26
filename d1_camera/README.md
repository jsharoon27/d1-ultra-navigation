# d1_camera

Publishes the robot's built-in camera (an H.264 RTSP stream) as `image_raw` and `camera_info`, and turns a calibration file into an ORB-SLAM3 settings file.

**Full guide: [docs/CAMERA_NODE.md](../docs/CAMERA_NODE.md)** ([PDF](../docs/pdf/CAMERA_NODE.pdf)). The whole camera-only set-up in order is in [docs/CAMERA_ROUTE.md](../docs/CAMERA_ROUTE.md).

```bash
python3 scripts/check_camera.py --url rtsp://192.168.168.168:8554/test   # stream check, no ROS
ros2 launch d1_camera camera.launch.py calibration_file:=$HOME/d1_camera_calibration.yaml
```

| Topic | Type | Notes |
| --- | --- | --- |
| `image_raw` | `sensor_msgs/Image` | `bgr8`, 640x360 at 15 per second by default, best-effort delivery |
| `camera_info` | `sensor_msgs/CameraInfo` | From your calibration file; a logged guess without one |
| `image_raw/compressed` | `sensor_msgs/CompressedImage` | JPEG, only with `publish_compressed: true` |

The node reconnects when the stream drops, logs its stream and publishing rates every 10 seconds, and warns when the stream stalls. Settings are in `config/d1_camera.yaml` with comments: address, size, frame rate, TCP or UDP, software or RK3588 hardware decoding.

Commands: `camera` (the node) and `calib_to_orbslam <calibration.yaml> <width> <height> <fps>`.

**Status: not yet run under ROS 2 or on the robot.** The ROS-free parts pass 11 unit tests.
