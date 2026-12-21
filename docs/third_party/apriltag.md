# AprilTag

**Source.** <https://github.com/AprilRobotics/apriltag> at `third_party/apriltag`.
BSD-2-Clause. Printable tags: <https://github.com/AprilRobotics/apriltag-imgs>.

**What it is.** A family of square black-and-white markers and the detector for them. From
one sighting of a tag of known size, a calibrated camera can compute its own position and
orientation relative to the tag, in metres.

**What this repository uses.** `d1_tag_localization` detects the **36h11** family with the
detector built into OpenCV (`cv2.aruco`), so this library does not need to be built. It is
linked as the reference implementation and for its documentation.

**Why it suits this robot.** It gives true-scale position from a single camera, which
camera SLAM cannot. It is light enough for the robot's own computer, and it does not drift.
The cost is preparing the space: tags must be printed, fixed and surveyed.

**Getting good results.**
- Print at least 16 cm wide for use out to about 3 m; larger for longer range.
- Measure the black square after printing; printers rescale.
- Mount tags flat and rigid. A curled tag gives a wrong pose.
- Leave the white border around the tag.
- Accuracy drops with distance and with shallow viewing angles; the node rejects tags
  beyond 3 m or more than 60 degrees off square.
- Calibrate the camera first. An uncalibrated camera gives confidently wrong positions.

**If you want the native library instead.** `sudo apt install ros-humble-apriltag-ros`
provides a ROS 2 node built on it.
