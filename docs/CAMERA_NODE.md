# The camera node: guide for the AGIBOT D1 Ultra

How to check, run, tune and build on `d1_camera`, the node that turns the robot's built-in
camera into ROS 2 images. Tag localisation, object detection and ORB-SLAM3 all read its
output.

**Status.**

- **Tested on a PC:** the parts with no ROS in them (frame-rate limiting, reconnect delays,
  calibration loading and rescaling, the video pipeline text, the health counters, the
  stream check tool's arithmetic), as 14 unit tests.
- **Not tested:** the node has never run under ROS 2, and has never opened the robot's
  real camera stream. The way it opens the stream follows AGIBOT's own video guide.
- **Not measured:** the camera's native picture size, frame rate, field of view and delay.
  Section 4 shows how to find the first two in a minute; sections 8 and 11 cover the others.

## 1. What it is

The robot does not expose its camera as a device. It serves a compressed video stream over
the network, and this node decodes it and republishes it as ROS 2 messages:

```
robot                          d1_camera                         your ROS 2 nodes
-----                          ---------                         ----------------
camera -> H.264 video   --->   decode, resize,     --->  /image_raw            (pictures)
rtsp://<robot>:8554/test       limit frame rate    --->  /camera_info          (lens numbers)
                               add calibration     --->  /image_raw/compressed (optional JPEG)
```

It also reconnects by itself when the stream drops, reports its frame rates every 10
seconds, and warns when the stream stalls.

It ships one extra command, `calib_to_orbslam`, which turns a calibration file into an
ORB-SLAM3 settings file. That is covered in [ORBSLAM3_CAMERA.md](ORBSLAM3_CAMERA.md).

## 2. What is known about the camera

From AGIBOT's video guide (`third_party/agibot_sdk/docs/video.md`):

| Fact | Value |
| --- | --- |
| Stream address | `rtsp://<robot-ip>:8554/test` |
| Robot address | `192.168.168.168` over Ethernet, `192.168.234.1` over the robot's Wi-Fi |
| Compression | H.264 |
| Pictures | One colour camera. No depth, no second lens |

What AGIBOT does not publish, and I have not measured: the native picture size, the frame
rate, the field of view, the lens distortion, and the delay. AGIBOT's examples resize the
picture to 1280x720, which suggests the native size is at least that.

Two consequences for everything built on this node:

- **One camera cannot measure distance.** It gives direction only. Distances come from
  things of known size (AprilTags) or from another sensor.
- **The picture is always a little old.** Compressing, sending and decoding takes time, so
  every picture shows the world a fraction of a second ago (section 11).

## 3. Before you start

On the computer that will run the node (a separate RK3588 board, a laptop, or the robot's
own computer; see [INSTALL_RK3588.md](INSTALL_RK3588.md) and
[ON_ROBOT_COMPUTER.md](ON_ROBOT_COMPUTER.md)):

```bash
sudo apt install -y python3-opencv python3-numpy python3-yaml \
     gstreamer1.0-tools gstreamer1.0-plugins-good gstreamer1.0-plugins-bad gstreamer1.0-libav
```

- The network link to the robot must already work: `ping 192.168.168.168` (Ethernet) or
  `ping 192.168.234.1` (Wi-Fi).
- The camera stream does not need the bridge. You can run the camera node with the robot
  lying down and nothing else started.
- Ubuntu 22.04's `python3-opencv` is built with GStreamer support, which the default
  settings rely on. An OpenCV installed with `pip` usually is not; see section 18.

## 4. Check the stream without ROS

Do this first. It separates "the stream is not arriving" from "the node is set up wrong".

**Step 1. Raw stream.** This plays the stream into nothing and prints errors if there are
any. Stop it with Ctrl+C after a few seconds.

```bash
gst-launch-1.0 rtspsrc location=rtsp://192.168.168.168:8554/test latency=0 ! fakesink
```

If it reaches `Setting pipeline to PLAYING` and stays there, the stream is arriving.

**Step 2. The check tool.** It opens the stream the same way the node does, measures it for
10 seconds, and saves one picture:

```bash
cd ~/d1_ws/src/d1-ultra-navigation
python3 scripts/check_camera.py --url rtsp://192.168.168.168:8554/test --save ~/frame.png
```

It prints something like this (the numbers here are made up):

```
Stream open. Measuring for 10 s ...
size        1280 x 720
frames      298
frame rate  29.8 per second
gaps        median 33 ms, worst 61 ms
saved       /home/you/frame.png
OK: the stream looks healthy.
```

| Line | What it tells you |
| --- | --- |
| `size` | The camera's native picture size. Write it down; section 9 uses it |
| `frame rate` | The camera's native frame rate. `max_fps` cannot exceed it |
| `gaps` | Time between pictures. A worst gap over 0.5 s means the picture freezes |
| `saved` | Copy the picture to a laptop and look: is it sharp, the right way up, unobstructed? |

Useful options: `--backend ffmpeg`, `--transport tcp`, `--decoder mppvideodec`,
`--seconds 30`. They match the node's settings of the same names, so whatever works here
goes straight into the settings file. With a wrong address the FFmpeg backend waits about
30 seconds before giving up.

## 5. Install and first run

Build the package (the full build is in [INSTALL_RK3588.md](INSTALL_RK3588.md), section 6):

```bash
cd ~/d1_ws
colcon build --symlink-install --packages-select d1_camera
source install/setup.bash
```

Start it:

```bash
ros2 launch d1_camera camera.launch.py
```

Within a few seconds the log should show, in order:

1. A warning that no calibration file was given. That is expected for now.
2. `Camera stream open: rtsp://...`
3. After 10 seconds, and every 10 seconds from then on, a health line such as
   `stream 1280x720 at 29.8 fps, publishing 640x360 at 15.0 fps`.

In a second terminal:

```bash
ros2 topic hz /image_raw                  # about 15
ros2 topic echo /camera_info --once       # width 640, height 360, and the lens numbers
```

To change one setting for one run, without editing a file:

```bash
ros2 run d1_camera camera --ros-args -p url:=rtsp://192.168.234.1:8554/test -p max_fps:=10.0
```

For lasting changes, copy `d1_camera/config/d1_camera.yaml` somewhere of your own, edit the
copy, and pass it with `config:=/path/to/your.yaml`.

## 6. What it publishes

| Topic | Type | Contents |
| --- | --- | --- |
| `/image_raw` | `sensor_msgs/Image` | The picture, uncompressed, encoding `bgr8` |
| `/camera_info` | `sensor_msgs/CameraInfo` | Picture size, focal lengths, centre, distortion; same time stamp as the picture |
| `/image_raw/compressed` | `sensor_msgs/CompressedImage` | The same picture as JPEG. Only when `publish_compressed` is true |

Things to know when you subscribe:

- **Frame name:** `camera_optical_frame`. This follows the ROS convention for cameras: z
  points forward out of the lens, x to the right, y down.
- **Delivery is "best effort".** All three topics use the ROS 2 sensor-data setting, which
  drops a picture rather than queue it when a subscriber falls behind. A subscriber that
  asks for "reliable" delivery receives nothing at all. This is the usual reason a viewer
  stays blank; see section 10.
- **The picture is not corrected for lens distortion.** `image_raw` is what the lens saw.
  The tag localiser and ORB-SLAM3 apply the correction themselves from `camera_info`.
- **No services, no subscriptions.** The node only publishes.

## 7. Settings

All in `d1_camera/config/d1_camera.yaml`.

| Setting | Default | Meaning |
| --- | --- | --- |
| `url` | `rtsp://192.168.168.168:8554/test` | Stream address. Use `192.168.234.1` over Wi-Fi, `127.0.0.1` on the robot's own computer |
| `backend` | `gstreamer` | How OpenCV opens the stream. `ffmpeg` is the fallback |
| `width`, `height` | `640`, `360` | Published picture size. The stream is resized to this |
| `max_fps` | `15.0` | Most pictures published per second. `0` publishes every one |
| `frame_id` | `camera_optical_frame` | Frame name written into the messages |
| `calibration_file` | empty | Your calibration. Empty publishes a guess (section 8) |
| `guess_hfov_deg` | `90.0` | Field of view used for the guess |
| `transport` | `auto` | `tcp`, `udp`, or `auto` (section 12) |
| `gstreamer_decoder` | `avdec_h264` | Decoder. `mppvideodec` is the RK3588's hardware decoder (section 13) |
| `latency_ms` | `0` | GStreamer's waiting buffer (section 12) |
| `publish_compressed` | `false` | Also publish JPEG pictures (section 10) |
| `jpeg_quality` | `80` | 1 to 100. Lower is smaller and blockier |
| `stall_timeout` | `5.0` | Seconds without a picture before a warning |

`calibration_file` can also be given on the command line: `calibration_file:=$HOME/d1_camera_calibration.yaml`.

## 8. Calibration and camera_info

`camera_info` carries the numbers that turn a pixel into a direction: the focal lengths,
the picture centre and the lens distortion. Anything that measures with the camera needs
them to be right.

**Without a calibration file** the node invents these numbers from a 90 degree field of
view, zero distortion, and a centre in the middle of the picture. That is enough to look at
the picture and to run object detection. It is not enough for tag localisation or
ORB-SLAM3: distances and positions will be wrong by an unknown amount. The node logs a
warning at start so that this is never silent.

**With a calibration file** the node uses your measured numbers. Making one takes about
half an hour and is covered step by step in
[CAMERA_CALIBRATION.md](CAMERA_CALIBRATION.md). Then:

```bash
ros2 launch d1_camera camera.launch.py calibration_file:=$HOME/d1_camera_calibration.yaml
```

Two rules:

- **You may calibrate at one size and publish at another.** The node rescales the numbers,
  so a calibration made at 1280x720 works at 640x360.
- **The two sizes must have the same shape.** 1280x720 and 640x360 are both 16:9. Publishing
  640x480 from that calibration would stretch the picture, and no rescaling describes a
  stretched lens correctly. The node logs an error at start if the shapes differ by more
  than 2 percent. It keeps running, so read the first lines of the log.

To see a corrected picture, run the standard ROS tool beside the node. It publishes
`image_rect`:

```bash
sudo apt install -y ros-humble-image-proc
ros2 run image_proc image_proc --ros-args -r image:=/image_raw -r camera_info:=/camera_info
```

Straight edges in the room should look straight in `image_rect`. If they bend more than in
`image_raw`, the calibration is bad.

## 9. Choosing picture size and frame rate

The defaults (640x360, 15 per second) are a compromise for an RK3588. The trade-offs:

| | Larger or faster | Smaller or slower |
| --- | --- | --- |
| Tags | Seen from further away | Shorter range |
| ORB-SLAM3 | More detail, more processor time | Loses track sooner in fast motion |
| Object detection | No gain; the model shrinks pictures to 640 anyway | No loss down to 640 wide |
| Processor and memory traffic | Higher | Lower |

Uncompressed pictures are large. Each one is width x height x 3 bytes:

| Size and rate | Data per second |
| --- | --- |
| 320x180 at 15 | 2.6 MB |
| 640x360 at 10 | 6.9 MB |
| 640x360 at 15 | 10.4 MB |
| 1280x720 at 15 | 41.5 MB |

Between nodes on one computer that is fine. Over Wi-Fi to a laptop it is not; use the
compressed topic for that (section 10).

Three points that are easy to get wrong:

- **Lowering `max_fps` does not lower the decoding work.** Every picture in the stream is
  still decoded; the limit only stops the extra ones from being resized and published. It
  does lower the work of everything that subscribes. To cut decoding work itself, use
  hardware decoding (section 13).
- **`max_fps` cannot raise the rate** above what the camera sends. The health line shows
  both rates.
- **Changing `width` and `height` changes the lens numbers in `camera_info`**, and the node
  handles that. But the ORB-SLAM3 settings file has the size written into it, so regenerate
  it with `calib_to_orbslam` whenever you change the size.

For tag range, the rule from [APRILTAG_LOCALISATION.md](APRILTAG_LOCALISATION.md) is:
usable distance = focal length in pixels x tag width / 45. Doubling the picture width
doubles the focal length in pixels, and so doubles the range.

## 10. Viewing the picture from a laptop

The laptop needs ROS 2 Humble, the same `ROS_DOMAIN_ID` as the robot-side computer, and to
be on the same network.

**Turn on the compressed topic** in your settings file:

```yaml
    publish_compressed: true
    jpeg_quality: 80
```

At 640x360 a JPEG picture is typically a few tens of kilobytes, so 15 a second is in the
region of 1 MB per second instead of 10. That figure is an estimate and depends on the
scene. Compressing costs some processor time on the robot side, so leave it off when
nobody is watching.

**View it:**

```bash
sudo apt install -y ros-humble-rqt-image-view ros-humble-image-transport-plugins
ros2 run rqt_image_view rqt_image_view
```

Pick `/image_raw/compressed` from the list. In RViz, add an Image display, set its topic,
and set **Reliability Policy** to **Best Effort**.

If the viewer stays blank while `ros2 topic hz /image_raw` on the robot side shows
pictures:

```bash
ros2 topic info -v /image_raw        # compare "Reliability" of publisher and subscriber
ros2 topic hz /image_raw             # run on the laptop: do the pictures cross the network?
```

- Publisher `BEST_EFFORT` with subscriber `RELIABLE` never connects. Change the viewer.
- If the topic is not listed on the laptop at all, it is a ROS 2 network matter:
  `ROS_DOMAIN_ID` differs, `ROS_LOCALHOST_ONLY=1` is set on the robot side (the on-robot
  guide sets it on purpose), or the network blocks multicast.

## 11. Delay and time stamps

Each picture is stamped with the time the node decoded it, not the time the camera took
it. The difference is the stream delay: compressing on the robot, the network, and
decoding. With the low-delay settings used here I expect 0.1 to 0.3 seconds, but I have not
measured it on this robot.

Why it matters: at 0.5 m/s, a 0.2 s delay is 10 cm of travel. During a turn at 1 rad/s it
is over 11 degrees. Anything that combines the camera with odometry sees that as error.

Two ways to measure it:

- **Stopwatch method.** Put a phone showing a stopwatch with hundredths of a second in
  front of the robot's camera. Show the camera picture on a laptop beside the phone
  (section 10). Photograph both together with another phone. The difference between the two
  readings is the delay from camera to screen, which includes the ROS network hop and the
  viewer, so it slightly overstates the node's own delay. Take five photographs and average.
- **Motion method.** Record a walk with ORB-SLAM3 or AprilTags and odometry, then run
  `scripts/align_trajectory.py --search-offset`. Its `time offset` is the delay between the
  camera and the odometry. See [ORBSLAM3_CAMERA.md](ORBSLAM3_CAMERA.md), section 9.

What to do about it: move slowly, and turn slowly in particular. The node does not subtract
the delay from its time stamps, because the value is not known. If you measure a steady
figure and want it applied, that is a two-line change in `_publish`.

## 12. Network transport, and a picture that breaks up

RTSP video can travel in two ways:

- **UDP** has the least delay, but lost packets are simply gone. A lost packet shows as
  grey or smeared blocks that last until the next complete picture.
- **TCP** resends lost packets. The picture stays clean, but it can pause briefly and the
  delay grows when the link is poor.

`transport: "auto"` lets the video library choose, which normally means UDP first. Over the
Ethernet cable keep it. Over Wi-Fi, if the picture smears:

1. Set `transport: "tcp"`.
2. If it still breaks up or stutters, set `latency_ms` to `100` or `200`. This makes
   GStreamer wait that long to put packets back in order, and adds that much delay.
3. Move closer, or use the cable.

AGIBOT's own playback example uses TCP. Their low-delay GStreamer example uses the default.

Smeared pictures do real harm: the tag detector misses tags, and ORB-SLAM3 can lose its
place. Fix this before tuning anything else.

## 13. Hardware decoding on the RK3588

By default the video is decoded in software (`avdec_h264`), which works on any computer.
The RK3588 has a hardware decoder, reached through Rockchip's GStreamer plugin. Check for
it:

```bash
gst-inspect-1.0 mppvideodec | head -3
```

If that prints the plugin's details, try it with the check tool before changing the node:

```bash
python3 scripts/check_camera.py --url rtsp://192.168.168.168:8554/test --decoder mppvideodec
```

If that reports a healthy stream, set it in the settings file:

```yaml
    gstreamer_decoder: "mppvideodec"
```

- **This is untested.** The plugin's output format varies between board images; if the
  stream opens but no pictures arrive, go back to `avdec_h264`.
- The plugin comes with the board maker's Ubuntu image. If it is missing, installing it by
  hand is board-specific; see [RK3588_MANUAL.md](RK3588_MANUAL.md), section 9.
- On the robot's own computer, do not install Rockchip packages; use what is already there.
- To see whether it helps, compare the node's processor use in `top` with each decoder.

## 14. Where the camera sits on the robot

The node says pictures are in `camera_optical_frame`, but it does not say where that frame
is on the robot. That is a separate, fixed transform from `base_link` (the body centre).

`d1_bringup`'s `camera_route.launch.py` publishes it from three launch arguments:

| Argument | Default | Meaning |
| --- | --- | --- |
| `camera_x` | `0.30` | Metres forward of the body centre |
| `camera_y` | `0.0` | Metres to the left |
| `camera_z` | `0.05` | Metres up |

These defaults are placeholders, and the launch file assumes the camera looks straight
ahead and level. Measure your robot with a tape and pass your own values. A 5 cm error here
becomes a 5 cm error in every position worked out from the camera.

If you start `camera.launch.py` by itself, no such transform is published. That is fine for
viewing and for object detection. Tag localisation needs it.

## 15. Using the pictures in your own node

A minimal subscriber that turns each message into an OpenCV picture. I have not run it.

```python
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image


class Watcher(Node):
    def __init__(self):
        super().__init__("watcher")
        # qos_profile_sensor_data is required: the camera publishes "best effort".
        self.create_subscription(Image, "image_raw", self.on_image, qos_profile_sensor_data)

    def on_image(self, msg):
        picture = np.frombuffer(msg.data, np.uint8).reshape(msg.height, msg.width, 3)
        # picture is BGR, the order OpenCV uses. It is read-only; copy it before drawing.
        brightness = float(picture.mean())
        self.get_logger().info("%dx%d, mean brightness %.0f" % (msg.width, msg.height, brightness))


def main():
    rclpy.init()
    rclpy.spin(Watcher())


if __name__ == "__main__":
    main()
```

- **Keep the callback fast.** If it takes longer than the time between pictures, pictures
  are dropped, which is the right behaviour for a robot: the next one is newer.
- **Need the lens numbers?** Subscribe to `camera_info` the same way. `msg.k` holds
  `[fx, 0, cx, 0, fy, cy, 0, 0, 1]` and `msg.d` the five distortion numbers.
- `d1_detection` and `d1_tag_localization` are complete examples of this pattern.

## 16. Recording

| Goal | How |
| --- | --- |
| A numbered picture sequence for ORB-SLAM3's example program | `scripts/record_sequence.py`, no ROS needed |
| Pictures for calibration | `scripts/calibrate_camera.py capture`, no ROS needed |
| Replay through ROS nodes later | `ros2 bag record /image_raw /camera_info` |

A bag of `/image_raw` grows by about 10 MB per second at the defaults, which is 37 GB per
hour. Record a minute or two, or record `/image_raw/compressed` instead for viewing only.
JPEG compression damages fine detail, so do not use compressed recordings for calibration
or SLAM tests.

## 17. How it is built, and extending it

Two files:

- `d1_camera/core.py` has no ROS in it: the pipeline text, the frame-rate limiter, the
  reconnect delays, calibration loading and rescaling, and the health counters. The unit
  tests cover this file.
- `d1_camera/camera_node.py` is the ROS part. A background thread reads the stream so that
  a stalled camera cannot freeze the node; two timers print the health line and the stall
  warning.

What happens to each picture:

```
read from stream -> count it -> rate limit says no -> dropped
                             -> rate limit says yes -> resize -> stamp -> publish
                                                              (-> JPEG -> publish)
stream read fails -> "Camera stream lost" -> reconnect after 1, 2, 4 ... up to 10 s
```

Changes people ask for:

- **Black and white output** to save traffic: convert in `_publish` and set the encoding
  to `mono8`. The tag localiser and ORB-SLAM3 convert to grey themselves, so they lose
  nothing; object detection needs colour.
- **Flipped picture** for a camera mounted upside down: `cv2.rotate` in `_publish`, before
  the resize. Recalibrate afterwards.
- **A second camera** (a USB camera, for example): `cv2.VideoCapture(0)` in `_open` works
  with the rest of the node unchanged. Give the second node a different name, namespace
  and `frame_id`.

Run the tests after any change:

```bash
python3 -m pytest -q d1_camera/test scripts/test/test_camera_check.py
```

## 18. Troubleshooting

| Symptom | Likely cause | What to do |
| --- | --- | --- |
| `Cannot open rtsp://...`, retrying | Wrong address, or no link to the robot | `ping` the robot; fix `url`; run section 4 |
| Cannot open, but `gst-launch-1.0` in section 4 works | OpenCV has no GStreamer support | Run `python3 -c "import cv2; print(cv2.getBuildInformation())"` and find the GStreamer line; it should say `YES`. If not, set `backend: "ffmpeg"`, or remove the `pip` OpenCV and use `python3-opencv` |
| `gst-launch-1.0` says no element `rtspsrc` or `avdec_h264` | GStreamer plugins missing | Install the packages in section 3 |
| Stream opens, then `Camera stream lost` every few seconds | Weak Wi-Fi, or another program is also pulling the stream | Use the cable; set `transport: "tcp"`; close other viewers |
| Grey or smeared blocks | Lost packets | Section 12 |
| Health line shows a publishing rate well under `max_fps` | The computer cannot keep up, or the stream is slow | Compare with the stream rate on the same line; try hardware decoding; reduce other load |
| `No camera frame for 5 s; the stream has stalled` | The robot stopped sending, or the link dropped without closing | Check the link. If it does not recover, restart the node |
| Viewer blank, `ros2 topic hz` shows pictures | Viewer asks for reliable delivery | Section 10 |
| Picture delayed by a second or more | Buffering in the FFmpeg backend, or a large `latency_ms` | Use `backend: "gstreamer"` with `latency_ms: 0` |
| Error at start about a different shape | Calibrated and published sizes have different proportions | Section 8 |
| Warning at start about a guessed `camera_info` | No calibration file given | Calibrate, then pass `calibration_file` |
| Tags or SLAM give wrong distances after changing `width` | ORB-SLAM3 settings file not regenerated, or the shape changed | Section 9 |
| Robot unsteady only while the camera node runs (on the robot's own computer) | Decoding competes with the motion controller | Start it through `scripts/run_limited.sh`; try hardware decoding; see [ON_ROBOT_COMPUTER.md](ON_ROBOT_COMPUTER.md) |
| Node gets nothing while another viewer is open | Whether the stream serves several viewers at once is unconfirmed | Close the other viewer and try again |

## 19. Checklist

- [ ] `check_camera.py` reports a healthy stream, and you wrote down its size and rate
- [ ] The saved picture is sharp and the right way up
- [ ] The node's health line shows the stream rate and the publishing rate you expect
- [ ] `ros2 topic hz /image_raw` matches `max_fps`
- [ ] No smeared blocks in the picture while the robot walks
- [ ] The camera is calibrated and `calibration_file` is passed at every start
- [ ] No "guessed" warning and no "different shape" error in the first lines of the log
- [ ] `camera_x`, `camera_y`, `camera_z` are measured values, not the defaults
- [ ] You have a figure for the delay, or you are moving slowly enough not to need one

## References

- AGIBOT's camera stream guide: `third_party/agibot_sdk/docs/video.md` (in Chinese)
- [CAMERA_CALIBRATION.md](CAMERA_CALIBRATION.md): making the calibration file
- [CAMERA_ROUTE.md](CAMERA_ROUTE.md): the whole camera-only set-up in order
- [APRILTAG_LOCALISATION.md](APRILTAG_LOCALISATION.md), [NPU_OBJECT_DETECTION.md](NPU_OBJECT_DETECTION.md), [ORBSLAM3_CAMERA.md](ORBSLAM3_CAMERA.md): what reads the pictures
- [RK3588_MANUAL.md](RK3588_MANUAL.md), section 9: hardware video decoding
- ROS REP 103 and REP 105: frame conventions. `sensor_msgs/CameraInfo`: meaning of each field
