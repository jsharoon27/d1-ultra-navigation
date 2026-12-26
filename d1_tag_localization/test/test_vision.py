"""End-to-end check on rendered pictures: draw a tag where a robot at a known place would
see it, then recover the robot's place from the picture alone."""
import math
import os
import sys

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
if not hasattr(cv2, "aruco"):
    pytest.skip("OpenCV without the aruco module", allow_module_level=True)

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

from d1_tag_localization import core, vision  # noqa: E402
from render import render  # noqa: E402

W, H = 640, 360
K = np.array([[420.0, 0.0, 318.0], [0.0, 420.0, 182.0], [0.0, 0.0, 1.0]])
D = np.zeros(5)
SIZE = 0.16


def camera_view(T_map_base, T_map_tag, T_base_cam):
    return core.inverse(T_base_cam) @ core.inverse(T_map_base) @ T_map_tag


def test_tag_image_round_trip():
    detect = vision.make_detector()
    for tag_id in (0, 7, 586):
        picture = np.full((400, 400), 255, dtype=np.uint8)
        picture[60:340, 60:340] = vision.tag_image(tag_id, 280)
        _corners, ids = detect(picture)
        assert ids is not None and ids.flatten().tolist() == [tag_id]
    with pytest.raises(ValueError):
        vision.tag_image(587, 80)


def yaw_error_deg(T, yaw_deg):
    d = core.yaw_of(T) - math.radians(yaw_deg)
    return math.degrees(abs(math.atan2(math.sin(d), math.cos(d))))


def picture_of(tags, truth, T_base_cam):
    """What the camera sees: every tag in `tags` ({id: T_map_tag}) drawn into one picture."""
    picture = np.full((H, W), 128, dtype=np.uint8)
    for tag_id, T_map_tag in tags.items():
        one = render(tag_id, SIZE, camera_view(truth, T_map_tag, T_base_cam), K, W, H)
        mask = np.abs(one.astype(int) - 128) > 1
        picture[mask] = one[mask]
    return picture


@pytest.mark.parametrize("x, y, yaw_deg, facing_deg, tag_xy", [
    (1.3, 2.0, 180.0, 0.0, (0.0, 2.0)),        # square-on to a tag on the x = 0 wall
    (1.1, 2.7, -150.0, 0.0, (0.0, 2.0)),       # off to one side, turned towards it
    (3.2, 2.5, 85.0, -90.0, (3.0, 4.0)),       # tag on the y = 4 wall, facing -y
    (4.9, 1.6, 15.0, 180.0, (6.0, 2.0)),       # tag on the x = 6 wall, facing -x
])
def test_recovers_robot_pose_from_one_tag(x, y, yaw_deg, facing_deg, tag_xy):
    T_base_cam = core.base_to_camera(0.30, 0.0, 0.05)
    tags = {3: core.wall_tag_pose(tag_xy[0], tag_xy[1], 0.40, math.radians(facing_deg))}
    truth = core.pose_2d(x, y, math.radians(yaw_deg))
    truth[2, 3] = 0.35                                    # body height when standing
    found = vision.find_tags(picture_of(tags, truth, T_base_cam), K, D, SIZE,
                             vision.make_detector())
    assert list(found) == [3] and found[3]["width"] >= 45
    # The robot's own belief is 20 cm and 10 degrees out; the fix must not depend on it.
    result = vision.locate(found, tags, SIZE, K, D, T_base_cam,
                           prior=(x + 0.15, y - 0.15, math.radians(yaw_deg + 10)))
    assert result is not None and result["ids"] == [3]
    got = result["T_map_base"]
    assert abs(got[0, 3] - x) < 0.04 and abs(got[1, 3] - y) < 0.04
    assert yaw_error_deg(got, yaw_deg) < 3.0


def test_two_tags_are_solved_together_and_reach_further():
    T_base_cam = core.base_to_camera(0.30, 0.0, 0.05)
    tags = {1: core.wall_tag_pose(0.0, 1.7, 0.40, 0.0), 2: core.wall_tag_pose(0.0, 2.3, 0.40, 0.0)}
    x, y, yaw_deg = 2.2, 2.4, 172.0
    truth = core.pose_2d(x, y, math.radians(yaw_deg))
    truth[2, 3] = 0.35
    found = vision.find_tags(picture_of(tags, truth, T_base_cam), K, D, SIZE,
                             vision.make_detector())
    assert sorted(found) == [1, 2]
    assert vision.locate(found, tags, SIZE, K, D, T_base_cam) is None       # too small: 45 px rule
    result = vision.locate(found, tags, SIZE, K, D, T_base_cam, min_pixels=25)
    assert result["method"] == "several tags" and sorted(result["ids"]) == [1, 2]
    got = result["T_map_base"]
    assert abs(got[0, 3] - x) < 0.06 and abs(got[1, 3] - y) < 0.06
    assert yaw_error_deg(got, yaw_deg) < 3.0


def test_small_or_unknown_tags_are_ignored():
    T_base_cam = core.base_to_camera(0.30, 0.0, 0.05)
    tags = {3: core.wall_tag_pose(0.0, 2.0, 0.40, 0.0)}
    truth = core.pose_2d(3.4, 2.0, math.pi)
    truth[2, 3] = 0.35
    found = vision.find_tags(picture_of(tags, truth, T_base_cam), K, D, SIZE,
                             vision.make_detector())
    assert 3 in found and found[3]["width"] < 45                 # seen, but only ~22 px wide
    assert vision.locate(found, tags, SIZE, K, D, T_base_cam, prior=(3.4, 2.0, math.pi)) is None
    assert vision.locate(found, {9: tags[3]}, SIZE, K, D, T_base_cam, min_pixels=0) is None


def test_nothing_found_in_an_empty_picture():
    assert vision.find_tags(np.full((H, W), 128, np.uint8), K, D, SIZE,
                            vision.make_detector()) == {}
