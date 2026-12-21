# Camera calibration guide for the AGIBOT D1 Ultra

How to calibrate the robot's built-in camera, check the result, and use it. Tag localisation
and SLAM give wrong positions without this, however good the rest of the set-up is.

**Status.** The offline tool in this guide (`scripts/calibrate_camera.py`) is tested on
rendered checkerboard images, where it recovers a known camera to within 2%. It has not been
run on the robot's real camera. The lens type and field of view of the D1's camera are not
published, so section 8 covers what to do if it turns out to be a very wide lens.

## 1. What calibration is

A camera maps a 3D point in front of it to a pixel. Calibration measures the numbers in that
mapping for your particular lens and sensor.

For a point at (X, Y, Z) in the camera's frame (Z forward, X right, Y down):

```
x = X / Z                  y = Y / Z                  (ideal, before the lens bends it)
r2 = x*x + y*y
xd = x*(1 + k1*r2 + k2*r2^2 + k3*r2^3) + 2*p1*x*y + p2*(r2 + 2*x*x)
yd = y*(1 + k1*r2 + k2*r2^2 + k3*r2^3) + p1*(r2 + 2*y*y) + 2*p2*x*y
u = fx*xd + cx             v = fy*yd + cy             (pixel coordinates)
```

| Number | Meaning | Typical value at 640x360 |
| --- | --- | --- |
| fx, fy | Focal length in pixels, horizontal and vertical | 250-500, nearly equal |
| cx, cy | Where the lens axis meets the image | near 320, 180 |
| k1, k2, k3 | Radial distortion (straight lines bowing) | k1 negative for wide lenses |
| p1, p2 | Tangential distortion (lens not parallel to sensor) | close to 0 |

These nine numbers are the **intrinsics**. They belong to the camera and the image size, not
to where the camera is mounted. Where the camera sits on the robot is the **extrinsics**,
covered in section 10.

## 2. Before you start

- **Fix the image size first.** Calibrate at the size you will use: 640x360 by default. The
  numbers scale if you later resize to the same shape (1280x720), but not if the shape
  changes (640x480 from a 16:9 stream is a crop or a stretch, and needs its own calibration).
- **Clean the lens.**
- **Use even, bright light.** Bright light shortens exposure and reduces blur.
- **Keep the robot still**, lying down or on a stand. Move the board, not the robot.
- **Check the stream is healthy:** `ros2 topic hz /image_raw` should be steady.
- **Remember the delay.** The image trails reality by 0.1-0.3 s and is compressed. Hold the
  board still for a second at each position; frames taken while it moves are blurred and
  smeared by the video compression.

## 3. The target

Use a checkerboard. Recommended: **9 x 7 squares of 25 mm**, which has **8 x 6 inner
corners**. The software counts inner corners, where four squares meet.

1. Print it at 100% scale, no "fit to page".
2. **Measure a square with a ruler** and use that figure. Printers often rescale by 1-3%,
   and that error goes straight into every distance the robot later measures.
3. Glue it to something rigid and flat: foam board, glass, an offcut of MDF. A sheet of paper
   held in the hand bends, and a bent board gives a wrong calibration that looks plausible.
4. Leave a white border at least one square wide.

A larger board (A3) is better if the camera is wide-angle, because it can fill more of the
view from a distance where it is still in focus.

## 4. Method A: the ROS calibrator (needs a screen)

Run this on a laptop with ROS 2 Humble on the same network as the camera node.

```bash
sudo apt install ros-humble-camera-calibration
ros2 launch d1_camera camera.launch.py                      # on the robot-side computer
ros2 run camera_calibration cameracalibrator --size 8x6 --square 0.025 \
     --no-service-check --ros-args -r image:=/image_raw      # on the laptop
```

A window shows the image with the detected corners coloured in. On the right are four bars:

| Bar | Fills when the board has been seen... |
| --- | --- |
| X | at the left and right edges of the image |
| Y | at the top and bottom edges |
| Size | both near (filling the view) and far (small) |
| Skew | tilted towards and away from the camera, both ways |

Move the board to fill all four bars. A good sequence:

1. Centre, facing the camera square-on, at about 0.5 m.
2. Each of the four corners of the image, square-on.
3. Each of the four edges.
4. Centre again, tilted about 30 degrees left, right, up, down.
5. Near (board fills most of the view) and far (board about a fifth of the view).
6. A few with the board rotated in its own plane.

Aim for 40-60 accepted samples. When the **CALIBRATE** button lights up, click it and wait;
it can take a minute or more and the window freezes meanwhile. Then click **SAVE**.

The result is written to `/tmp/calibrationdata.tar.gz`. Unpack it and keep `ost.yaml`:

```bash
mkdir -p ~/calib && tar -xzf /tmp/calibrationdata.tar.gz -C ~/calib
cp ~/calib/ost.yaml ~/d1_camera_calibration.yaml
```

## 5. Method B: the offline tool (no screen, no ROS)

Use this on a headless board, or when the calibrator window is too slow over the network.
It needs only `python3-opencv`.

**Collect images.** This saves one frame every 1.5 s. Move the board between saves and hold
it still when each save is due.

```bash
python3 scripts/calibrate_camera.py capture --url rtsp://192.168.168.168:8554/test \
        --out shots --width 640 --height 360 --count 60 --interval 1.5
```

Follow the same sequence of positions as in section 4.

**Solve.**

```bash
python3 scripts/calibrate_camera.py solve --images shots --cols 8 --rows 6 --square 0.025 \
        --out ~/d1_camera_calibration.yaml
```

It prints a report like this (the numbers here are an illustration, not a measurement):

```
Images used: 47   dropped: 3
RMS reprojection error: 0.31 px
Image coverage: 94%
fx 412.6  fy 411.9  cx 318.2  cy 181.7
distortion k1 k2 p1 p2 k3: -0.3121 0.1043 0.0004 -0.0011 -0.0152
Verdict: good
Worst images: shot_012.png (0.88 px), shot_040.png (0.71 px), shot_003.png (0.64 px)
```

Images where the board is not found are skipped. Images whose error is above 1.5 pixels are
dropped and the solve is repeated; change that with `--max-error`.

## 6. Is the calibration good?

Check all of these, not just the first.

| Check | Good | Suspect |
| --- | --- | --- |
| RMS reprojection error | under 0.5 px | over 1.0 px |
| Image coverage | over 80% | board stayed in the middle |
| cx, cy | within about 10% of the image centre | far from centre |
| fx against fy | within 2-3% | differ by more than 5% |
| Number of images | 40 or more | under 20 |

A low error with poor coverage is the classic trap: the model fits the middle of the image
well and is wrong at the edges, where it was never tested.

**Practical test 1: straight lines.** Point the camera at a door frame or shelf edge near the
edge of the view. After undistortion it should be straight:

```bash
ros2 run image_proc image_proc --ros-args -r image:=/image_raw -r camera_info:=/camera_info
ros2 run rqt_image_view rqt_image_view /image_rect
```

**Practical test 2: a known distance.** This is the test that matters for localisation.
Fix one AprilTag on a wall, measure 1.000 m from the lens to the tag with a tape, and run
tag localisation. The reported distance should be within 2-3 cm. Repeat at 2 m and with the
tag near the edge of the view. An error that grows towards the edge means poor edge coverage
during calibration. An error that is the same percentage everywhere means the square size
or the tag size was entered wrongly.

## 7. Using the result

```bash
# Camera node: publishes the calibration on /camera_info
ros2 launch d1_bringup camera_route.launch.py calibration_file:=$HOME/d1_camera_calibration.yaml

# ORB-SLAM3 settings file from the same calibration
ros2 run d1_camera calib_to_orbslam ~/d1_camera_calibration.yaml 640 360 15 > ~/D1_camera.yaml
```

`d1_camera` rescales the numbers if its `width` and `height` differ from the calibrated size
but have the same shape.

## 8. If the lens is very wide

The model in section 1 (called `plumb_bob`) works up to roughly 110-120 degrees of horizontal
view. Signs that the camera is wider than that:

- fx at 640 pixels wide comes out below about 250;
- the error stays above 1 pixel however carefully you collect images;
- straight lines stay curved near the edges after undistortion.

Options, in order of effort:

1. **Crop to the centre.** Publish only the middle of the image, where the simple model
   fits, and calibrate that. You lose field of view but everything in this repository keeps
   working. Cropping changes cx and cy, so calibrate after choosing the crop.
2. **Fisheye model.** OpenCV's `cv2.fisheye` module and ORB-SLAM3's `KannalaBrandt8` camera
   type handle very wide lenses. `d1_tag_localization` would need its pose solve switched to
   undistorted points. This is not implemented here.

## 9. What the video stream does to accuracy

- **Compression** softens corners. Expect a slightly higher error than with a raw camera;
  0.3-0.6 pixels is normal for this kind of stream.
- **Rolling shutter** (likely, for a camera of this type) skews the image during fast motion.
  It does not affect calibration with a still board, but it does affect SLAM while walking.
- **Resizing** from the stream's native size to 640x360 is done with area averaging, which is
  fine for calibration as long as the same size is used afterwards.
- **Delay** does not affect calibration. It affects localisation while moving: at 0.5 m/s a
  0.2 s delay is 10 cm of position error. Stop or slow down when a precise fix matters.

## 10. Where the camera is on the robot (extrinsics)

Tag localisation also needs the lens position relative to the centre of the robot's body.

**Measure.** With the robot standing level, measure from the body centre to the lens:
forward (`camera_x`), left (`camera_y`, usually 0), up (`camera_z`). If the camera looks
downward, estimate the tilt (`camera_pitch_down_deg`).

**Verify with a tag.** Place a tag on a wall at a surveyed spot. Stand the robot at a
measured position facing it, and compare `ros2 topic echo /tag_pose` with the tape measure:

| Error you see | Adjust |
| --- | --- |
| Robot reported too close to or too far from the wall by a fixed amount | `camera_x` |
| Reported position shifted sideways by a fixed amount | `camera_y` |
| Sideways shift that grows with distance | camera yaw; the lens does not point straight ahead |
| Distance error that grows with distance when the tag is above or below the lens | `camera_pitch_down_deg` |

## 11. When to recalibrate

- After changing the image shape, or cropping.
- After a knock to the camera, or a firmware update that changes the stream.
- If the known-distance test in section 6 starts failing.

Intrinsics do not change with temperature or time enough to matter for this use.

## 12. Troubleshooting

| Problem | Cause and fix |
| --- | --- |
| Board never detected | Wrong `--size` / `--cols` `--rows` (count inner corners); board too far, too tilted or partly out of view; glare on a glossy print |
| Detected only close up | Resolution too low for the square size: use bigger squares |
| Calibrator window freezes after CALIBRATE | Normal for a minute or two with many samples |
| `Waiting for service /camera/set_camera_info` | Add `--no-service-check` |
| Error above 1 px | Bent board, blurred frames, too few tilted views, or a very wide lens (section 8) |
| fx and fy very different | Images were stretched to a different shape before calibration |
| Good error, wrong distances | Square size or tag size entered wrongly; measure the prints |
| Distances right in the centre, wrong at the edges | Board never reached the edges during collection |

## References

- OpenCV camera calibration tutorial: <https://docs.opencv.org/4.5.4/dc/dbb/tutorial_py_calibration.html>
- ROS camera_calibration: <https://docs.ros.org/en/humble/p/camera_calibration/>
- Zhang, "A Flexible New Technique for Camera Calibration", IEEE PAMI 2000 (the method used)
- AGIBOT's camera stream guide: `third_party/agibot_sdk/docs/video.md`
