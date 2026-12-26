# AprilTag localisation guide for the AGIBOT D1 Ultra

How to make the robot know where it is, in metres, using only its built-in camera and
printed tags fixed to the walls, with this repository's `d1_tag_localization` package.

**Status: untested on hardware.** What has been checked, on a PC:

- The whole chain from picture to robot position, on **computer-drawn pictures**: a tag is
  drawn as a camera at a known place would see it, and the position recovered from the
  picture alone is compared with the known one. This runs as unit tests, on current OpenCV
  and on the older version Ubuntu 22.04 ships.
- The accuracy figures in section 11 come from the same kind of drawn pictures, with mild
  blur and noise added. They are a best case. Real pictures have motion blur, uneven light,
  compression and calibration error, and will be worse.
- The tag printer, the map checker and the picture test tool pass unit tests.

What has not been checked: anything with the robot's real camera, under ROS 2, or walking.

Before this guide: install the software ([INSTALL_RK3588.md](INSTALL_RK3588.md), sections 1
to 8), get the camera publishing ([CAMERA_ROUTE.md](CAMERA_ROUTE.md), section 3) and
**calibrate the camera** ([CAMERA_CALIBRATION.md](CAMERA_CALIBRATION.md)). Without a
calibration every position will be wrong, with no warning.

## 1. What you get, and what you do not

| You get | You do not get |
| --- | --- |
| The robot's position and heading in a room, in real metres | Anything in a room without tags |
| No drift: every sighting corrects the position | A map of the room, or any knowledge of obstacles |
| Works with the camera the robot already has | Long range: with the default settings a 16 cm tag is used out to roughly 1.5 m (section 3) |
| Light enough for the robot's own computer | Accuracy while turning or walking fast (section 11) |
| The standard `map -> odom` transform, like any other localiser | Navigation by itself: something still has to plan paths and see obstacles |

## 2. How it works

```
 camera --> d1_camera --/image_raw, /camera_info--> d1_tag_localizer --> TF map -> odom
                                                         ^                /tag_pose, /tag_id
 robot --> d1_bridge --TF odom -> base_link--------------'
```

1. **Find tags.** Each tag is a black square with a pattern that encodes a number. The
   detector returns each tag's number and the pixel positions of its four corners.
2. **Measure.** You tell the node the tag's real width. From the corners, the width and
   the camera calibration it computes where the camera is relative to the tag.
3. **Place.** You tell the node where each tag is in the room (the tag map) and where the
   camera sits on the robot. Together these give the robot's position in the room.
4. **Carry on between sightings.** The result is published as the offset between the room
   (`map`) and the robot's own step-counting position (`odom`). When no tag is in view the
   offset is kept, so the leg odometry carries the position until the next sighting.

**The left-or-right problem.** A small flat square seen from the front looks almost the
same whether the camera stands a little to its left or a little to its right. The maths
gives two answers, and from the picture alone the wrong one sometimes fits slightly better.
A wrong pick puts the robot on the other side of the tag's centre line, tens of
centimetres to metres away. The node handles this in three ways:

- **Tags too small in the picture are ignored** (`min_tag_pixels`). Small tags are where
  the problem lives.
- **When one answer fits clearly better, it is used.** Otherwise the answer nearer to where
  the robot already believes it is, is used. With no belief yet (just started), an unclear
  sighting is skipped.
- **When two or more tags are in view, they are solved together.** Corners spread over a
  wide area leave no doubt. This is the most effective cure; see section 3.

**Timing.** Each picture is matched with the newest odometry, not the odometry from the
moment the picture was taken. The video stream has some delay (I have not measured it;
tenths of a second is typical for this kind of stream). At 0.4 m/s, 0.2 s is 8 cm; while
turning at 0.8 rad/s it is 9 degrees. Fixes are therefore best when the robot stands or
moves slowly, and the node smooths them (`smoothing`).

## 3. Plan the layout

**The rule that decides everything: tag width in pixels.** Accuracy depends on how many
pixels wide the tag appears, not on metres:

```
width in pixels = fx * tag width in metres / distance in metres
```

`fx` is the first number of `camera_matrix` in your calibration file. The node ignores tags
narrower than `min_tag_pixels` (45), so:

```
usable distance = fx * tag width / 45
```

| Tag (black square) | Paper | Usable distance at fx = 420 | at fx = 840 |
| --- | --- | --- | --- |
| 10 cm | A4 | 0.9 m | 1.9 m |
| 16 cm | A4 | 1.5 m | 3.0 m |
| 19 cm (largest on A4) | A4 | 1.8 m | 3.5 m |
| 27 cm (largest on A3) | A3 | 2.5 m | 5.0 m |

I do not know your camera's `fx`; 420 is an example for a wide lens at 640x360. Work out
your own row. To reach further:

- **print bigger**, or
- **raise the camera resolution**: `width` and `height` in `d1_camera.yaml`. Doubling them
  doubles `fx` and the distance, and roughly quadruples the processing per picture, or
- **use pairs** and lower `min_tag_pixels` to about 30 (section 11 shows what that costs).

**Use pairs.** Put two tags on the same wall, 0.5 to 1 m apart, at every place where
position matters (a dock, a doorway, a corner where the robot turns). When both are in
view they are solved as one large target.

**Where to put them.**

- At the height of the camera (about 0.3 to 0.5 m), so the robot sees them level.
- Where the robot will face them: at the ends of corridors, opposite doorways, by the
  charging spot. A tag on a wall the robot walks alongside is seen too edge-on to use
  (beyond 60 degrees off square it is ignored).
- So that one is in view at least every few metres of travel. How far the robot can go
  without one depends on its leg odometry; measure that
  ([LIDAR_NAVIGATION.md](LIDAR_NAVIGATION.md), section 5).
- In even light. Not behind glass, not where a lamp or window reflects off the paper.
- Each number once only. The same number in two places will send the robot to the wrong
  one.

## 4. Print the tags

```bash
pip3 install --user reportlab          # once; python3-opencv is already installed
python3 scripts/make_apriltags.py --ids 0-5 --size 0.16 --out tags.pdf
```

This makes one page per tag (family 36h11, numbers 0 to 586 exist). `--paper a3` or
`letter` are available.

1. Print at **100%, "actual size"**. Turn off "fit to page".
2. Measure the check line at the bottom: it must be 100 mm. Measure the black square.
3. Write the **measured** width of the black square down; it goes in the tag map as
   `tag_size`. A 2% error in this number is a 2% error in every distance.
4. Use matt paper. Glossy paper and lamination reflect light and hide the pattern.
5. Keep the white paper round the black square. The detector needs that border; do not
   trim it and do not fix the tag on a dark surface edge to edge.

All tags in one map must be the same size.

The tags come from OpenCV's copy of the 36h11 family, which the node also uses to read
them, so the two always agree. They should carry the same numbers as tags printed from the
AprilTag project's own images, but I have not compared them; print with this script to be
sure.

## 5. Fix the tags

- **Flat.** Glue each sheet to stiff card or foam board first. A curled or bulging tag
  gives a wrong position.
- **Upright**, with the caption at the bottom, not rotated. The tag map assumes this.
- **Vertical**, flat against the wall, not leaning.
- **Rigid.** A tag that moves after you measured it is worse than no tag.

## 6. Measure the tags and write the tag map

**Choose the map's origin and axes.** A corner of the room is easiest: `x` along one wall,
`y` along the other, `z` up. If you also have a LiDAR map of the same room and want the two
to agree, see section 12.

**For each tag, measure:**

| Value | What |
| --- | --- |
| `x`, `y` | Position of the tag's **centre** on the floor plan, metres |
| `z` | Height of the tag's centre above the floor, metres |
| `facing_yaw_deg` | The direction the printed face points, out of the wall into the room, as an angle from the map's x axis |

| The tag faces along | `facing_yaw_deg` |
| --- | --- |
| +x | 0 |
| +y | 90 |
| -x | 180 |
| -y | -90 |

Walls that are not square to the axes get the angle in between. Measure carefully: a tag
recorded 5 cm from where it is moves the robot 5 cm whenever that tag is used, and a tag
recorded 3 degrees off moves the robot 5 cm for every metre it stands from the tag.

**Write the file.** Copy `d1_tag_localization/config/tags_example.yaml`:

```yaml
tag_size: 0.158          # measured width of the black square, metres
tags:
  0: {x: 0.00, y: 1.70, z: 0.40, facing_yaw_deg: 0}
  1: {x: 0.00, y: 2.30, z: 0.40, facing_yaw_deg: 0}      # a pair with tag 0
  2: {x: 3.00, y: 4.00, z: 0.40, facing_yaw_deg: -90}
```

**Check it.**

```bash
python3 scripts/check_tag_map.py ~/tags.yaml --fx 420 --out ~/tags_map.png
```

Use your own `fx`. It reports mistakes it can detect (missing values, a size given in
centimetres, two tags in one place, numbers out of range), tells you the usable distance,
and draws the room from above with an arrow out of each tag. Look at the drawing: every
arrow must point into the room. An arrow pointing into the wall is the most common mistake
and puts the robot outside the building.

## 7. Measure the camera's position on the robot

With the robot standing, from the centre of the body to the centre of the camera lens:

| Setting | Direction | Default |
| --- | --- | --- |
| `camera_x` | Forward | 0.30 |
| `camera_y` | Left | 0.0 |
| `camera_z` | Up | 0.05 |
| `camera_pitch_down_deg` | Tilt towards the floor; 0 if it looks straight ahead | 0.0 |

The defaults are placeholders, not measurements of your robot. An error here shifts every
position by the same amount in the robot's own direction, so the robot will be consistently
a little ahead of or behind where it thinks it is. The node has no setting for a camera
that looks sideways.

## 8. Test one picture before running anything

This proves the calibration, the tag size and the tag map with a tape measure.

1. Stand the robot at a spot you have measured in the map, facing a tag, well inside the
   usable distance.
2. Take one picture from the camera stream:

```bash
python3 scripts/calibrate_camera.py capture --url rtsp://192.168.168.168:8554/test \
    --out ~/tagshot --width 640 --height 360 --count 1 --interval 1
```

3. Read it:

```bash
python3 scripts/detect_tags.py --image ~/tagshot/<the file it saved> \
    --calibration ~/d1_camera_calibration.yaml --map ~/tags.yaml \
    --camera-x 0.30 --camera-z 0.05 --out ~/tagshot_marked.jpg
```

It prints, for each tag, its number, width in pixels, distance, how far off square it is
seen, and notes such as "too small to use"; then the robot's position.

| Compare | Should agree within | If not |
| --- | --- | --- |
| Distance to the tag with a tape measure, lens to tag centre | 2 to 3% | `tag_size` or the calibration is wrong |
| Robot position with the measured spot | A few centimetres | The tag map, or the camera position on the robot |
| Position mirrored to the other side of the tag | - | The left-or-right problem: use a pair or go closer |
| Position on the wrong side of the wall | - | `facing_yaw_deg` is 180 degrees out |

Repeat from two or three spots, including one off to the side of the tag.

## 9. Run it

Everything for the camera route in one command:

```bash
ros2 launch d1_bringup camera_route.launch.py \
     calibration_file:=$HOME/d1_camera_calibration.yaml \
     tag_map_file:=$HOME/tags.yaml camera_x:=0.30 camera_z:=0.05
ros2 service call /stand_up std_srvs/srv/Trigger
```

Or the localiser alone, with the bridge and camera already running:

```bash
ros2 launch d1_tag_localization tag_localization.launch.py tag_map_file:=$HOME/tags.yaml
```

With the second form, camera position and other settings come from the settings file; pass
your own copy with `config:=`.

| Output | Type | Content |
| --- | --- | --- |
| TF `map -> odom` | transform | Published 20 times a second once the first fix has been made |
| `/tag_pose` | `geometry_msgs/PoseWithCovarianceStamped` | The robot's position in the map at each fix |
| `/tag_id` | `std_msgs/Int32` | The nearest tag used for that fix |

**Check it.**

```bash
ros2 topic echo /tag_id                          # prints while a usable tag is in view
ros2 topic echo /tag_pose --field pose.pose.position
ros2 run tf2_ros tf2_echo map base_link          # the robot's position at any time
```

Nothing is published until the first clear sighting. At start-up, face a tag from close
by, or face a pair.

**Walk the test.** Drive by keyboard to three measured spots and compare `tf2_echo` with
the tape measure at each. Then walk away from all tags for a few metres and come back:
the position should jump only slightly when a tag comes into view again. A large jump
means the odometry drifted a lot (walk slower, add tags) or a tag is recorded in the wrong
place (the jump then happens at the same tag every time).

**See it.** In RViz on a laptop, set Fixed Frame to `map` and add TF and a Pose display on
`/tag_pose`.

## 10. Settings

In `d1_tag_localization/config/d1_tag_localization.yaml`:

| Setting | Default | Meaning | Change it when |
| --- | --- | --- | --- |
| `tag_map_file` | none | Your tag map | Always set |
| `camera_x`, `camera_y`, `camera_z` | 0.30, 0, 0.05 | Lens position on the body, metres | Always: measure them |
| `camera_pitch_down_deg` | 0 | Camera tilt towards the floor | If the camera does not look level |
| `min_tag_pixels` | 45 | Ignore tags narrower than this in the picture | Lower to about 30 only where tags are in pairs; raise to 60 for best accuracy |
| `max_range` | 3.0 m | Ignore tags further than this | Rarely; the pixel rule usually decides first |
| `max_view_angle_deg` | 60 | Ignore tags seen more edge-on than this | Lower (45) if side views give poor fixes |
| `max_fit_error_px` | 2.0 | Drop a several-tag fix whose corners disagree by more than this | Raise slightly if pairs are never used; a large value usually means a tag is recorded in the wrong place |
| `smoothing` | 0.3 | How far each new fix moves the estimate: 1.0 jumps straight to it | Lower (0.1) for steadier output; higher if the odometry drifts fast |
| `tf_rate` | 20 | How often `map -> odom` is published | Rarely |
| `map_frame`, `odom_frame`, `base_frame` | `map`, `odom`, `base_link` | Frame names | Only to match another system |

## 11. Accuracy to expect

These are from computer-drawn pictures (640x360, fx = 420, mild blur and noise, perfect
calibration and tag map, robot standing, tag seen from random directions up to 55 degrees
off square). **Treat them as the best possible, not as a promise.**

One tag, position error:

| Tag width in the picture | Typical | Worst seen in 60 tries |
| --- | --- | --- |
| 90 px or more | under 1 cm | 2 to 8 cm |
| 50 to 65 px | about 1 cm | 3 to 10 cm |
| 35 to 45 px | 2 to 7 cm | 10 to 40 cm |
| under 30 px | 8 to 20 cm | 0.4 to 1 m |

The last two rows are why the default ignores tags under 45 px. In these runs the robot's
own belief of its position, used to settle unclear sightings, was 15 cm and 8 degrees out.

Two tags 0.6 m apart, solved together (16 cm tags):

| Distance | Each tag's width | Typical | Worst seen in 60 tries |
| --- | --- | --- | --- |
| 1.5 m | 52 px | under 1 cm | 1.3 cm |
| 2.0 m | 36 px | 2 cm | 6 cm |
| 2.5 m | 28 px | 6 cm | 12 cm |
| 3.0 m | 23 px | 9 cm | 16 cm |

At 2.5 m a pair is as good as, and far more dependable than, a single tag at the same
distance, which is why `min_tag_pixels` can be lowered where every tag has a partner.

**What makes real results worse than these:**

- a camera calibration that is slightly off (affects everything, most at the picture edges);
- motion blur and video delay while walking or turning;
- tags not flat, not vertical, or not where the map says;
- an error in `tag_size`;
- uneven light, reflections, video compression.

**Seen square-on is the weak direction.** A tag faced exactly head-on fixes the distance
well and the sideways position poorly. Seen 20 to 50 degrees off square, one tag does much
better. Pairs remove the difference.

## 12. Using it with the rest of the system

- **On its own** it gives position, which is enough to drive to coordinates by your own
  program, to return to a dock, or to log where the robot has been. It cannot see
  obstacles.
- **Only one source of `map -> odom` at a time.** AMCL (LiDAR navigation) and slam_toolbox
  publish the same transform. Do not run this node's transform alongside them; the frames
  will fight.
- **Helping LiDAR navigation start.** `/tag_pose` has the type AMCL expects for its
  starting position. If the tag map uses the same origin and axes as the LiDAR map, a tag
  by the charging spot could set the start position without clicking in RViz, by feeding
  `/tag_pose` to `/initialpose` once. This repository does not do that for you, it needs
  this node's transform switched off, and I have not tried it.
- **Making the two maps agree.** Build the LiDAR map first. In RViz, with Fixed Frame
  `map`, use **Publish Point** on the spots where the tags hang and read the coordinates
  from `ros2 topic echo /clicked_point`. Use those as `x` and `y` in the tag map.

## 13. Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| "Set the tag_map_file parameter" | No map given | Pass `tag_map_file:=` with a full path |
| Nothing on `/tag_id` | Tag too small in the picture, too edge-on, or not in the map | Run `detect_tags.py` on a picture; it says which |
| Nothing at all, even close up | No `/camera_info` (camera node not running), or the tag is not family 36h11, or its white border is missing | `ros2 topic hz /camera_info`; reprint with the script |
| "No odom -> base_link transform yet" | The bridge is not running | Start `d1_bridge` |
| Nothing at start-up, works after moving closer | First sighting was unclear and there is no belief yet | Start facing a pair, or closer |
| Position is the mirror image across the tag's centre line | The left-or-right problem | Use pairs; raise `min_tag_pixels` |
| Position is on the wrong side of the wall | `facing_yaw_deg` 180 degrees out | `check_tag_map.py` drawing |
| All distances a few percent long or short | `tag_size`, or calibration | Measure the black square; recalibrate |
| Good in the middle of the picture, poor at the edges | Calibration | Recalibrate with the board covering the edges |
| Jumps at one particular tag | That tag is recorded in the wrong place, or its number is used twice | Re-measure it |
| Jumps whenever any tag comes back into view | Odometry drift between tags | More tags, slower walking |
| Position lags or swings while turning | Video delay and blur | Turn slower; lower `smoothing` |
| Works by day, not by night | Light, reflections, long exposure | Even lighting; matt paper |
| RViz shows two `map -> odom` sources fighting | AMCL or slam_toolbox also running | Section 12 |

## 14. Checklist

- [ ] Camera calibrated; `fx` read from the calibration
- [ ] Usable distance worked out; tag size and spacing chosen; pairs at important places
- [ ] Tags printed at 100%; check line measures 100 mm; black square measured
- [ ] Tags flat, upright, vertical, rigid, at camera height, white border kept
- [ ] Each number used once; every tag measured; tag map written
- [ ] `check_tag_map.py` reports OK and every arrow points into the room
- [ ] Camera position on the robot measured
- [ ] `detect_tags.py` agrees with the tape measure from two or three spots
- [ ] Node running; `/tag_id` prints in front of a tag; `tf2_echo map base_link` matches measured spots
- [ ] Walk-away-and-return test gives only a small jump
- [ ] No other node is publishing `map -> odom`

## References

- AprilTag project and its papers: `third_party/apriltag`, [third_party/apriltag.md](third_party/apriltag.md), [PUBLICATIONS.md](PUBLICATIONS.md)
- Camera calibration: [CAMERA_CALIBRATION.md](CAMERA_CALIBRATION.md)
- The camera route as a whole: [CAMERA_ROUTE.md](CAMERA_ROUTE.md)
- The code: `d1_tag_localization/d1_tag_localization/core.py` (geometry) and `vision.py` (detection and solving)
