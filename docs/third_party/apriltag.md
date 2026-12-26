# AprilTag

**Source.** <https://github.com/AprilRobotics/apriltag> at `third_party/apriltag`.
BSD-2-Clause. Printable tags: <https://github.com/AprilRobotics/apriltag-imgs>.

**Full guide for this project:** [../APRILTAG_LOCALISATION.md](../APRILTAG_LOCALISATION.md).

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
- What matters is how many pixels wide a tag appears. This project ignores tags under 45
  pixels wide, which for a 16 cm tag and a wide lens at 640x360 is about 1.5 m. Print larger,
  raise the camera resolution, or mount tags in pairs for more range.
- Measure the black square after printing; printers rescale.
- Mount tags flat and rigid. A curled tag gives a wrong pose.
- Leave the white border around the tag.
- Accuracy drops with distance and with shallow viewing angles; the node rejects tags
  too small in the picture or more than 60 degrees off square.
- Calibrate the camera first. An uncalibrated camera gives confidently wrong positions.

**If you want the native library instead.** `sudo apt install ros-humble-apriltag-ros`
provides a ROS 2 node built on it.
