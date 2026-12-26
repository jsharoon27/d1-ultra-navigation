# d1_tag_localization

Works out where the robot is, in metres, from AprilTags (family 36h11) fixed on walls and seen by the built-in camera. Publishes `map -> odom`, `tag_pose` and `tag_id`.

Full guide: [docs/APRILTAG_LOCALISATION.md](../docs/APRILTAG_LOCALISATION.md). Helper scripts in
`scripts/`: `make_apriltags.py` (print tags), `check_tag_map.py` (check and draw a tag map),
`detect_tags.py` (read one picture without ROS). Settings are in `config/` with comments.

**Status: not yet run under ROS 2 or on the robot.** Unit tests recover a known robot position
from computer-drawn pictures of tags, with one tag and with a pair.
