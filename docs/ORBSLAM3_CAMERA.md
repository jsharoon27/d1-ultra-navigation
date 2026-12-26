# ORB-SLAM3 on the robot's camera: guide for the AGIBOT D1 Ultra

How to build ORB-SLAM3, feed it the D1 Ultra's built-in camera, get it tracking, and find
out how good the result is, using the copy of ORB-SLAM3 in this repository and the
`d1_orbslam3` ROS 2 node.

**Status: experimental, and the least tested part of this repository.**

- **ORB-SLAM3 has not been built from this repository on any machine.** This PC lacks the
  system libraries it needs. The build steps are the standard ones, adjusted for the
  libraries stored here.
- **The `d1_orbslam3` node (C++) has never been compiled.** I wrote it against ORB-SLAM3's
  header files, and checked the function names it calls against them, but a compiler has
  not seen it. Expect to fix small errors on the first build.
- **Tested on a PC:** the settings-file generator, the sequence recorder and the path
  comparison tool, as unit tests.
- **Nothing has run with the robot's camera.**

Read section 1 before investing time. For this robot, with one camera, ORB-SLAM3 is an
experiment and a learning tool, not a route to autonomous navigation.

Before this guide: a working camera ([CAMERA_ROUTE.md](CAMERA_ROUTE.md), section 3) and a
**good calibration** ([CAMERA_CALIBRATION.md](CAMERA_CALIBRATION.md)). ORB-SLAM3 with a
guessed calibration will not hold tracking.

## 1. What you get, and what you do not

| You get | You do not get |
| --- | --- |
| The camera's path through a room, computed from the video alone | Real distances. One camera cannot tell a small room from a large one; positions come in an arbitrary unit |
| A sparse cloud of points it has seen (corners, edges of objects) | A map you can navigate on. The points are not walls or floors, and there are gaps wherever surfaces are plain |
| Recognition of places it has visited before, which removes drift | Obstacle detection of any kind |
| A check on the leg odometry, once the scale is found (section 9) | Reliability on a walking robot: it loses track on fast turns, blank walls and blurred pictures |
| Experience with camera SLAM that carries over to better sensors | A stable unit: after every loss and restart the scale and the starting point change |

**Why not the camera-plus-IMU mode, which does give real distances?** It needs an IMU
sampled at a few hundred times a second with timestamps aligned to the pictures to within
a few thousandths of a second. This robot offers its IMU at 50 times a second through the
high-level interface, the video arrives over a network stream with an unknown delay, and
the two clocks are unrelated. The same reason rules out OpenVINS and VINS-Mono
([PROJECTS.md](PROJECTS.md)).

**What does work for position on this robot:** AprilTags
([APRILTAG_LOCALISATION.md](APRILTAG_LOCALISATION.md)) with the stock camera, or a 2D LiDAR
([LIDAR_NAVIGATION.md](LIDAR_NAVIGATION.md)).

## 2. How it works

ORB-SLAM3 runs three jobs at once:

| Job | What it does | Load |
| --- | --- | --- |
| Tracking | In every picture, finds about a thousand distinctive corners ("ORB features"), matches them to known points, and computes where the camera is | Every frame; one core, busy |
| Local mapping | Adds new points from selected pictures ("keyframes") and refines the recent part of the map | In bursts; one core |
| Loop closing | Recognises a place seen before, using a dictionary of visual words (the "vocabulary"), and corrects the accumulated drift | Occasional; heavy when it fires |

**Starting up ("initialisation").** With one camera it needs to see the same points from
two positions that are some distance apart sideways. Until then it reports "not
initialised". Turning on the spot does not help; the camera has to move across the scene
(section 7).

**Losing track.** When too few points can be matched it is "recently lost", then "lost".
ORB-SLAM3 then starts a new map from scratch, with a new unit and a new origin, and keeps
the old one stored. If it later recognises a place from the old map it joins the two.

**States**, as published on `/orb_state`:

| Value | Meaning |
| --- | --- |
| -1 | Starting up |
| 0 | No pictures yet |
| 1 | Not initialised: needs sideways motion in front of a textured scene |
| 2 | Tracking. `/orb_pose` is published only in this state |
| 3 | Recently lost; may recover |
| 4 | Lost; a new map will start |

**Its coordinate frame.** The map's axes are those of the camera at the moment it
initialised: x to the right, y **down**, z forward. It is not a floor-level frame, so in
RViz the path looks tipped over. Section 9 converts it.

## 3. Where to run it

| Place | Verdict |
| --- | --- |
| **A Linux PC, on recorded video** | Start here. It has a screen for ORB-SLAM3's viewer, builds in minutes, and lets you repeat the same recording while you change settings |
| **A companion RK3588 board on the robot** | Possible once it works on the PC. Keep the viewer off |
| **The robot's own computer** | No. Three busy threads and a long compile next to the balance controller ([ON_ROBOT_COMPUTER.md](ON_ROBOT_COMPUTER.md)) |

Resources, none measured here:

- **Build:** allow 30 to 60 minutes on an RK3588 with two parallel jobs, and a few
  gigabytes of disk. Compiling needs up to about 2 GB of memory per job; on an 8 GB board
  use two jobs and have swap enabled.
- **Run:** the vocabulary file is about 145 MB of text and takes many seconds to load on
  an ARM board. Allow 2 to 4 GB of free memory; the map grows as long as it runs.
- **Speed:** I expect 640x360 at 15 pictures a second to be within reach of an RK3588's
  fast cores, but have not measured it. The node drops pictures it cannot keep up with.

## 4. Build

The same steps work on an Ubuntu 22.04 PC and on an RK3588 board.

1. System libraries. Ubuntu 22.04's OpenCV (4.5.4) and Eigen (3.4.0) are the versions
   ORB-SLAM3 needs, so they do not have to be built:

```bash
sudo apt install -y build-essential cmake libopencv-dev libeigen3-dev \
     libboost-serialization-dev libssl-dev libgl1-mesa-dev libglew-dev libepoxy-dev
```

2. Pangolin (the viewer library) and ORB-SLAM3, from the copies in this repository:

```bash
cd ~/d1_ws/src/d1-ultra-navigation            # or wherever you cloned it
JOBS=2 scripts/build_third_party.sh pangolin orbslam3
ls ORB_SLAM3/lib/libORB_SLAM3.so ORB_SLAM3/Vocabulary/ORBvoc.txt \
   ORB_SLAM3/Examples/Monocular/mono_tum
```

   On a PC with 16 GB or more, `JOBS=6` is faster. The script builds the three libraries
   bundled with ORB-SLAM3 (DBoW2, g2o, Sophus), unpacks the vocabulary, and builds
   ORB-SLAM3 with its example programs.

3. Tell the system where the libraries are:

```bash
R=$HOME/d1_ws/src/d1-ultra-navigation
echo "export LD_LIBRARY_PATH=$R/third_party/_install/lib:$R/ORB_SLAM3/lib:$R/ORB_SLAM3/Thirdparty/DBoW2/lib:$R/ORB_SLAM3/Thirdparty/g2o/lib:\$LD_LIBRARY_PATH" >> ~/.bashrc
source ~/.bashrc
```

4. The ROS 2 node (only on a machine with ROS 2 Humble; not needed for section 6):

```bash
sudo apt install -y ros-humble-cv-bridge
cd ~/d1_ws
colcon build --symlink-install --packages-select d1_orbslam3 \
     --cmake-args -DCMAKE_PREFIX_PATH=$R/third_party/_install
source install/setup.bash
```

**Things to know about this build:**

- **One line of ORB-SLAM3 was changed here.** Its build file asked for the C++11 language
  standard; Pangolin 0.8 needs C++14, so it now asks for C++14. Without that it does not
  compile.
- **Built for the machine it is built on.** ORB-SLAM3 compiles with `-march=native`. A
  library built on one computer may crash on another; build on each machine.
- **Everything that links to it must match.** The node is compiled with the same
  `-march=native` for that reason. Mixing Eigen versions or flags between ORB-SLAM3 and
  the node gives crashes at start-up, not error messages.

| Build error | Cause | Fix |
| --- | --- | --- |
| Compiler killed, or the board freezes | Out of memory | `JOBS=1`, add swap ([INSTALL_RK3588.md](INSTALL_RK3588.md), section 2) |
| `Could not find Pangolin` | Pangolin not built, or prefix path not given | Run step 2; keep `-DCMAKE_PREFIX_PATH` in step 4 |
| `GL/glew.h` or `epoxy` not found | Viewer libraries missing | Step 1 |
| `OpenCV > 4.4 not found` | No `libopencv-dev` | Step 1 |
| Errors about `std::` features in Pangolin headers | The C++14 change is missing | Use this repository's `ORB_SLAM3/CMakeLists.txt` |
| `libORB_SLAM3.so not found` when building the node | ORB-SLAM3 not built, or in another folder | Step 2, or `-DORB_SLAM3_ROOT=/path/to/ORB_SLAM3` |
| Errors inside `mono_node.cpp` | The node has never been compiled | Read the message; the calls it makes are listed in `ORB_SLAM3/include/System.h` |

More on each library: [ORB_SLAM3/Thirdparty/guides/README.md](../ORB_SLAM3/Thirdparty/guides/README.md).

## 5. The settings file

ORB-SLAM3 reads the camera's calibration and its own tuning from one file. Make it from
your calibration:

```bash
ros2 run d1_camera calib_to_orbslam ~/d1_camera_calibration.yaml 640 360 15 > ~/D1_camera.yaml
```

The three numbers are the picture width, height and frame rate you will feed it. They must
match what the camera node publishes (or what you record in section 6). The converter
rescales the lens values if the calibration was made at another picture size.

On a PC without ROS, the same converter runs straight from the repository:

```bash
cd ~/d1_ws/src/d1-ultra-navigation/d1_camera
python3 -c "from d1_camera.core import calib_to_orbslam_main as m; raise SystemExit(m())" \
    ~/d1_camera_calibration.yaml 640 360 15 > ~/D1_camera.yaml
```

| Setting | Value written | Meaning |
| --- | --- | --- |
| `Camera1.fx`, `fy`, `cx`, `cy` | From your calibration | The lens |
| `Camera1.k1`, `k2`, `p1`, `p2`, `k3` | From your calibration | Lens distortion |
| `Camera.width`, `Camera.height` | 640, 360 | Picture size. Must match the pictures |
| `Camera.fps` | 15 | Frame rate. Also sets how often keyframes may be added |
| `ORBextractor.nFeatures` | 1000 | Corners looked for in each picture |
| `ORBextractor.scaleFactor`, `nLevels` | 1.2, 8 | The picture is searched at 8 sizes, each 1.2 times smaller |
| `ORBextractor.iniThFAST`, `minThFAST` | 20, 7 | How strong a corner must be; the second is the fallback in dull areas |
| `Viewer.*` | - | Only the look of the viewer window |

The shipped `D1_camera_UNCALIBRATED.yaml` holds guessed lens values. It exists so the node
can start; do not judge ORB-SLAM3 by it.

**Very wide lenses.** The generated file uses the ordinary lens model ("PinHole"). If your
calibration needed a fisheye model ([CAMERA_CALIBRATION.md](CAMERA_CALIBRATION.md), section
8), ORB-SLAM3 has one (`Camera.type: "KannalaBrandt8"`), but this repository does not
generate a file for it.

## 6. First test: recorded video, no ROS, on a PC

This separates "does ORB-SLAM3 work on this camera" from every ROS and robot question.

1. **Record** about a minute while the robot is carried or driven as section 7 describes.
   On any computer that can reach the camera:

```bash
python3 scripts/record_sequence.py --url rtsp://192.168.168.168:8554/test \
    --out ~/seq1 --seconds 60 --fps 15 --width 640 --height 360
```

   It writes numbered pictures and an index file in the layout of the TUM dataset, which
   ORB-SLAM3's example program reads. One minute is about 900 pictures and a few hundred
   megabytes.

2. **Replay** on the PC where ORB-SLAM3 is built:

```bash
cd ~/d1_ws/src/d1-ultra-navigation/ORB_SLAM3
./Examples/Monocular/mono_tum Vocabulary/ORBvoc.txt ~/D1_camera.yaml ~/seq1
```

   A window shows the current picture with the tracked corners in green, and a second
   window shows the camera's path and the map points. When the sequence ends it writes
   `KeyFrameTrajectory.txt` in the current folder.

3. **Judge it.**

| You see | Meaning |
| --- | --- |
| "New Map created with N points" in the terminal | Initialised |
| Many green marks spread over the picture, path growing smoothly | Tracking well |
| Few marks, clustered in one area | Not enough texture, or thresholds too strict (section 10) |
| "Fail to track local map!" and "Creation of new map" | Lost; it starts again with a new unit |
| Never initialises | Not enough sideways motion, or the calibration is wrong |
| The path drawn is bent where the robot walked straight | Calibration, usually the distortion values |

This example program always opens windows, so it needs a screen. On a board without one,
`sudo apt install xvfb` and prefix the command with `xvfb-run -a` to give it an invisible
screen; I have not tried that on an RK3588.

Repeat the replay as often as you like while changing `~/D1_camera.yaml`. This is the
quickest way to tune.

## 7. How to move so that it works

One camera is fussy about motion. On this robot:

- **Start with sideways steps.** The D1 can side-step. In `teleop_twist_keyboard`, hold
  Shift and press `J` or `L` to move sideways without turning. Half a metre each way, in
  front of a cluttered scene 1 to 3 m away, is what initialisation wants.
- **Never turn on the spot.** A pure turn shows the camera new scenery without telling it
  how far away anything is. Turn while walking, in wide arcs.
- **Go slowly.** 0.2 to 0.3 m/s, and slower in turns. Walking shakes the camera; blurred
  pictures have no corners to find.
- **Look at things.** Shelves, posters, furniture, door frames. A plain wall, a bare
  floor or a window with daylight behind it gives nothing to track.
- **Light the room.** More light means shorter exposures and sharper pictures.
- **Come back.** Returning to a place seen earlier, facing the same way, lets it close
  the loop and remove drift.
- **Keep the scene still.** People walking through the picture are tracked as if they were
  walls.

The camera sits low. Much of its view is floor, which is often plain. If the lens can be
tilted up slightly, more of the picture is useful.

## 8. Run it under ROS 2

On the machine with the node built, with the camera node running:

```bash
ros2 launch d1_orbslam3 orbslam3_mono.launch.py \
     vocabulary_file:=$R/ORB_SLAM3/Vocabulary/ORBvoc.txt \
     settings_file:=$HOME/D1_camera.yaml \
     save_trajectory_file:=$HOME/orb_keyframes.txt
ros2 topic echo /orb_state
```

Or with everything else on the camera route:

```bash
ros2 launch d1_bringup camera_route.launch.py \
     calibration_file:=$HOME/d1_camera_calibration.yaml \
     vocabulary_file:=$R/ORB_SLAM3/Vocabulary/ORBvoc.txt \
     orbslam_settings_file:=$HOME/D1_camera.yaml
```

| Launch option (first form) | Default | Meaning |
| --- | --- | --- |
| `vocabulary_file` | none | Full path to `ORBvoc.txt` |
| `settings_file` | the uncalibrated placeholder | Your file from section 5 |
| `use_viewer` | false | Open ORB-SLAM3's windows. Needs a screen on that machine |
| `save_trajectory_file` | empty | Where to write the keyframe path when the node is stopped with Ctrl+C |

| Topic | Type | Content |
| --- | --- | --- |
| `/image_raw` (input) | `sensor_msgs/Image` | From `d1_camera` |
| `/orb_state` | `std_msgs/Int32` | The state table in section 2 |
| `/orb_pose` | `geometry_msgs/PoseStamped` | Camera pose in `orb_map`, arbitrary unit, only while tracking |
| TF `orb_map -> orb_camera` | transform | The same pose. Deliberately not connected to `map`, `odom` or `base_link` |

Start-up takes a while: "Loading the ORB vocabulary" is printed first, then "ORB-SLAM3
ready". The state stays at 1 until the robot has made its sideways steps.

**Do not feed `/orb_pose` to Nav2 or treat it as metres.** The unit is arbitrary and
changes after every loss.

**Replay under ROS** instead of driving each time:

```bash
ros2 bag record /image_raw /camera_info /odom /tf -o ~/run1      # about 10 MB per second
ros2 bag play ~/run1
```

**The saved path** holds the keyframes of the map that was active when the node stopped.
If tracking was lost on the way and a new map started, the earlier part is not in it.

## 9. Real scale, and how good is it?

ORB-SLAM3's path has the right shape but no unit. The robot's leg odometry has a unit but
drifts. Laying one over the other gives the scale and a measure of how well they agree.

1. While ORB-SLAM3 runs and the robot walks a loop of at least a few metres, record both:

```bash
python3 scripts/record_ros_trajectories.py --out ~/run1
```

   Stop it with Ctrl+C. It writes `odom.txt`, `orb_pose.txt`, and `tag_pose.txt` if the
   AprilTag node is running.

2. Compare:

```bash
python3 scripts/align_trajectory.py --slam ~/run1/orb_pose.txt --reference ~/run1/odom.txt \
    --search-offset --out ~/run1/orb_in_metres.txt --plot ~/run1/paths.png
```

It prints:

| Line | Meaning |
| --- | --- |
| `scale` | Metres per ORB-SLAM3 unit, for this map only |
| `error` | How far apart the two paths stay after the best scaling, turning and shifting. Root mean square, and worst case |
| `= N% of the distance travelled` | The same, relative to the path length |
| `time offset` | With `--search-offset`: the shift in time that fits best. This is the video delay, which the AprilTag guide could not state |

Open `paths.png`: grey is the odometry, orange is ORB-SLAM3 laid over it.

ORB-SLAM3 reports where the camera is, and the odometry reports the centre of the body, a
hand's length behind it. The tool moves the odometry path to the camera's position before
comparing; tell it where your camera is with `--camera <forward> <left> <up>` in metres
(default `0.30 0 0.05`, the same placeholder as elsewhere). Ignoring this would make the
scale wrong by several percent on a path with turns.

**Reading the result.**

- The error mixes the faults of both. A small error means they agree. A large one does not
  say which is wrong; walk a measured path, or use AprilTag fixes as the reference
  (`--reference ~/run1/tag_pose.txt`), which do not drift.
- The scale is valid only for that map. After a loss and restart it is different. Record
  runs without a loss (`/orb_state` at 2 throughout) for a meaningful number.
- Under about 2 m of travel the scale is not trustworthy, and the tool says so.
- The comparison also turns the tipped-over ORB-SLAM3 frame into the odometry's
  floor-level one, so `orb_in_metres.txt` is in the odometry's axes.

I tested this tool on made-up paths with a known scale, turn and delay, which it recovers.
It has not been run on a real recording.

## 10. Tuning

Change one thing, replay the same recording (section 6), compare.

| Symptom | Try | Cost |
| --- | --- | --- |
| Few corners found; loses track on plain surfaces | `ORBextractor.iniThFAST: 12`, `minThFAST: 5` | More weak corners, a little more noise |
| Still too few corners | `ORBextractor.nFeatures: 1500` or `2000` | Slower in proportion |
| Too slow; pictures dropped | `nFeatures: 800`; or lower the camera node's `max_fps` to 10 and `Camera.fps` to match | Loses track more easily in fast motion |
| Loses track in turns | Turn slower; raise the frame rate if the computer keeps up | - |
| Will not initialise | More sideways motion; check the calibration; a closer, more cluttered scene | - |
| Straight walks come out curved | Recalibrate; check `k1`, `k2` are not zero for a wide lens | - |
| Works on the PC, not on the board | The board is dropping pictures | Lower `nFeatures` or the frame rate |
| Distant points clutter the map | `System.thFarPoints: 20.0` (ignore points beyond 20 units) | - |

Raising the picture size helps accuracy and hurts speed. If you change it, regenerate the
settings file with the new width and height; the converter rescales the lens values.

On a companion board, keep ORB-SLAM3 on the fast cores:

```bash
taskset -c 4-7 ros2 launch d1_orbslam3 orbslam3_mono.launch.py ...
```

## 11. Saving and reusing a map

ORB-SLAM3 can write its maps to a file when it shuts down and read them at start, through
two lines in the settings file:

```yaml
System.SaveAtlasToFile: "d1_map"
System.LoadAtlasFromFile: "d1_map"
```

It adds the extension `.osa` and uses the folder the program was started from. With a
loaded map it tries to recognise where it is and continues in the old map's unit.

This is ORB-SLAM3's own feature and I have not tried it. It is known among users to be
fragile: the file is tied to the exact build and vocabulary, and recognition needs the same
viewpoint and similar lighting. For a system meant to be reused day after day, stella_vslam
(stored at `third_party/stella_vslam`, [third_party/stella_vslam.md](third_party/stella_vslam.md))
treats saving a map and localising in it as a main feature and has a more permissive
licence.

## 12. What to use it for

Realistic uses on this robot with its one camera:

- **Learning** how camera SLAM behaves, on your own recordings.
- **Checking the leg odometry** over a loop, using section 9.
- **Measuring the video delay**, using section 9.
- **A base for later hardware.** With a stereo or depth camera ORB-SLAM3 gives real
  distances and is far more robust; the build, the settings file and the tools here carry
  over. The node would need its stereo or depth mode added.

Not realistic: navigation, obstacle avoidance, or a position to steer by.

## 13. Licence

ORB-SLAM3 is under GPLv3. The `d1_orbslam3` node links to it, so the node is GPLv3 too, and
so is any program you build on it and distribute. The rest of this repository's own
packages do not link to it. Its authors ask for their papers to be cited in academic work;
see [PUBLICATIONS.md](PUBLICATIONS.md).

## 14. Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| "Set the vocabulary_file and settings_file parameters" | Missing launch options | Give both, as full paths |
| `libORB_SLAM3.so: cannot open shared object file` | Library path not set in this terminal | Section 4, step 3 |
| Crash right after "Loading the ORB vocabulary" | Vocabulary not unpacked, wrong path, or out of memory | `ls -l ORB_SLAM3/Vocabulary/ORBvoc.txt` (about 145 MB); `free -h` |
| Crash at start with no message | Libraries built with different flags or Eigen versions | Rebuild everything on this machine with the same script |
| "Failed to open settings file" or a missing-parameter message | Wrong path, or an old-format settings file | Regenerate it (section 5); the first line must be `%YAML:1.0` |
| Window errors with `use_viewer:=true` | No screen | `use_viewer:=false`, or run on a PC |
| `/orb_state` stays 0 | No pictures arriving | `ros2 topic hz /image_raw` |
| `/orb_state` stays 1 | No sideways motion, or nothing to look at | Section 7 |
| Goes to 2, then 3 and 4 within seconds | Blur, fast turn, plain scene, or bad calibration | Sections 7 and 10 |
| `/orb_pose` jumps to a new place and size | A new map started after a loss | Expected; section 2 |
| Path looks tipped over in RViz | The map's axes are the first camera's | Section 9 converts it |
| `align_trajectory.py`: "Fewer than 3 poses overlap" | The two files were not recorded together | Record both with `record_ros_trajectories.py` in one run |
| Scale differs between runs | Every map has its own unit | Expected |
| Robot unsteady while it runs on the robot's own computer | CPU taken from the balance controller | Stop it; use another computer |

## 15. Checklist

- [ ] Camera calibrated; settings file generated for the picture size and rate in use
- [ ] ORB-SLAM3 built; `libORB_SLAM3.so`, `ORBvoc.txt` and `mono_tum` exist
- [ ] A recorded sequence initialises and tracks in `mono_tum` on a PC
- [ ] Settings tuned on that recording
- [ ] Node built; `/orb_state` reaches 2 after sideways steps
- [ ] A loop walked without loss; scale and error read from `align_trajectory.py`
- [ ] Nobody is using `/orb_pose` for steering

## References

- ORB-SLAM3's own documentation: `ORB_SLAM3/README.md`, `ORB_SLAM3/Calibration_Tutorial.pdf`
- Its libraries, one guide each: [ORB_SLAM3/Thirdparty/guides/README.md](../ORB_SLAM3/Thirdparty/guides/README.md)
- The programming interface the node uses: `ORB_SLAM3/include/System.h`
- Papers (ORB-SLAM, ORB-SLAM2, ORB-SLAM3, the vocabulary method): [PUBLICATIONS.md](PUBLICATIONS.md)
- Trajectory alignment: S. Umeyama, "Least-squares estimation of transformation parameters between two point patterns", IEEE PAMI 1991
