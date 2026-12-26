import math
import os
import sys

import numpy as np
import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)

from d1_tag_localization import core  # noqa: E402


def close(a, b, tol=1e-9):
    return np.allclose(a, b, atol=tol)


def test_rodrigues():
    assert close(core.rodrigues([0, 0, 0]), np.eye(3))
    assert close(core.rodrigues([0, 0, math.pi / 2]), core.rot_z(math.pi / 2))
    R = core.rodrigues([0.3, -0.2, 0.9])
    assert close(R @ R.T, np.eye(3)) and np.linalg.det(R) == pytest.approx(1.0)


def test_inverse():
    T = core.make_T(core.rodrigues([0.1, 0.2, 0.3]), [1, 2, 3])
    assert close(T @ core.inverse(T), np.eye(4))


def test_wall_tag_axes():
    T = core.wall_tag_pose(1, 2, 0.4, 0.0)            # face points along +x
    assert close(T[:3, 2], [1, 0, 0]) and close(T[:3, 1], [0, 0, 1])
    assert close(T[:3, 0], [0, 1, 0])                 # viewer at +x looking back: tag's right is +y
    assert np.linalg.det(T[:3, :3]) == pytest.approx(1.0)
    assert close(core.wall_tag_pose(0, 0, 0, math.pi / 2)[:3, 2], [0, 1, 0])


def test_camera_frame():
    T = core.base_to_camera(0.3, 0.0, 0.05)
    assert close(T[:3, 2], [1, 0, 0])                 # looks forward
    assert close(T[:3, 0], [0, -1, 0]) and close(T[:3, 1], [0, 0, -1])
    down = core.base_to_camera(0.3, 0.0, 0.05, pitch_down=math.radians(30))
    assert down[2, 2] == pytest.approx(-0.5)          # optical axis now points 30 deg down


def sight(T_map_base, T_map_tag, T_base_cam):
    """What the camera would measure for this robot pose."""
    return core.inverse(T_base_cam) @ core.inverse(T_map_base) @ T_map_tag


def test_robot_pose_round_trip():
    T_base_cam = core.base_to_camera(0.3, 0.02, 0.05, pitch_down=0.1)
    T_map_tag = core.wall_tag_pose(4.0, 1.0, 0.4, math.pi)       # on the far wall, facing -x
    truth = core.pose_2d(1.5, 0.7, 0.25)
    T_cam_tag = sight(truth, T_map_tag, T_base_cam)
    assert T_cam_tag[2, 3] > 0                                    # tag is in front of the lens
    assert close(core.robot_in_map(T_map_tag, T_cam_tag, T_base_cam), truth)


def test_view_quality_and_choice():
    T_base_cam = core.base_to_camera(0.3, 0, 0.4)
    tag_map = {0: core.wall_tag_pose(3.0, 0.0, 0.4, math.pi),     # 2.7 m ahead, square-on
               1: core.wall_tag_pose(1.5, 0.0, 0.4, math.pi),     # 1.2 m ahead
               2: core.wall_tag_pose(2.5, 0.5, 0.4, -math.pi / 2)}  # side wall, edge-on view
    robot = core.pose_2d(0, 0, 0)
    seen = {i: sight(robot, T, T_base_cam) for i, T in tag_map.items()}
    dist, angle = core.view_quality(seen[0])
    assert dist == pytest.approx(2.7) and angle == pytest.approx(0.0, abs=1e-6)
    assert core.view_quality(seen[2])[1] > math.radians(60)
    assert core.choose_tag(seen, tag_map, 3.0, math.radians(60)) == 1    # nearest usable
    assert core.choose_tag({0: seen[0]}, tag_map, 2.0, math.radians(60)) is None   # too far
    assert core.choose_tag({2: seen[2]}, tag_map, 3.0, math.radians(60)) is None   # too edge-on
    assert core.choose_tag({9: seen[1]}, tag_map, 3.0, math.radians(60)) is None   # unknown id


def test_map_to_odom():
    T_map_base = core.pose_2d(5.0, 2.0, math.pi / 2)
    T_odom_base = core.pose_2d(1.0, 0.0, 0.0)
    x, y, yaw = core.map_to_odom_2d(T_map_base, T_odom_base)
    assert close(core.pose_2d(x, y, yaw) @ T_odom_base, T_map_base)


def test_blend_wraps_angle():
    assert core.blend_2d(None, (1, 2, 3), 0.3) == (1, 2, 3)
    x, y, yaw = core.blend_2d((0, 0, math.radians(170)), (1, 0, math.radians(-170)), 0.5)
    assert x == 0.5 and abs(abs(yaw) - math.pi) < 1e-9            # goes through 180, not 0


def test_tag_map_file():
    size, tags = core.load_tag_map(os.path.join(ROOT, "config", "tags_example.yaml"))
    assert size == 0.16 and sorted(tags) == [0, 1, 2]
    assert close(tags[2][:3, 2], [-1, 0, 0])


def test_pick_solution():
    a, b = core.pose_2d(1.0, 2.0, 0.0), core.pose_2d(1.0, 3.0, 0.4)     # the two mirror readings
    T, how = core.pick_solution([(a, 0.1), (b, 0.9)])
    assert how == "clear" and T is a                     # one fits far better
    T, how = core.pick_solution([(b, 0.9), (a, 0.1)])
    assert T is a                                        # order does not matter
    assert core.pick_solution([(a, 0.30), (b, 0.35)]) == (None, "ambiguous")
    T, how = core.pick_solution([(a, 0.30), (b, 0.35)], prior=(1.1, 2.9, 0.3))
    assert how == "prior" and T is b                     # nearer to where the robot thinks it is
    T, how = core.pick_solution([(a, 0.30), (b, 0.35)], prior=(1.0, 2.1, 0.0))
    assert T is a
    assert core.pick_solution([(a, 5.0)])[0] is a        # a single reading is taken as it is
    assert core.pick_solution([]) == (None, "ambiguous")


def test_pose_distance_counts_heading():
    T = core.pose_2d(1.0, 0.0, math.pi - 0.1)
    assert core.pose_distance(T, (1.0, 0.0, -math.pi + 0.1)) == pytest.approx(0.1)   # wraps


def test_usable_tags():
    def at(distance, slant=0.0):             # a tag `distance` ahead, turned `slant` away
        R = core.rot_y(slant) @ np.diag([1.0, -1.0, -1.0])
        return core.make_T(R, [0.0, 0.0, distance])
    tag_map = {1: np.eye(4), 2: np.eye(4), 3: np.eye(4), 4: np.eye(4)}
    sightings = {1: (at(2.0), 60.0), 2: (at(1.0), 90.0), 3: (at(1.5), 30.0),
                 4: (at(1.2, math.radians(70)), 80.0), 9: (at(0.5), 200.0)}
    assert core.usable_tags(sightings, tag_map, 3.0, math.radians(60), 45.0) == [2, 1]
    assert core.usable_tags(sightings, tag_map, 1.5, math.radians(60), 20.0) == [2, 3]
    assert core.usable_tags({}, tag_map, 3.0, 1.0, 45.0) == []
