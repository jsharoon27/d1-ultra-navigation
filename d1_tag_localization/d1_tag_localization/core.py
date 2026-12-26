"""Pose maths for AprilTag localisation. numpy only, no ROS or OpenCV imports.

Frames
  map     fixed room frame, z up
  base    robot body: x forward, y left, z up
  cam     camera optical frame: z forward (out of the lens), x right, y down
  tag     as OpenCV's aruco module reports it: origin at the tag centre, x to the tag's
          right, y to the tag's top, z out of the printed face towards the viewer

A 4x4 matrix T_a_b gives the pose of frame b expressed in frame a.
"""
import math

import numpy as np
import yaml


def rodrigues(rvec):
    """Rotation vector (axis * angle) to a 3x3 rotation matrix."""
    rvec = np.asarray(rvec, dtype=float).reshape(3)
    angle = float(np.linalg.norm(rvec))
    if angle < 1e-12:
        return np.eye(3)
    x, y, z = rvec / angle
    k = np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])
    return np.eye(3) + math.sin(angle) * k + (1.0 - math.cos(angle)) * (k @ k)


def make_T(rotation, translation):
    T = np.eye(4)
    T[:3, :3] = rotation
    T[:3, 3] = np.asarray(translation, dtype=float).reshape(3)
    return T


def inverse(T):
    R, t = T[:3, :3], T[:3, 3]
    return make_T(R.T, -R.T @ t)


def rot_z(yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def rot_y(pitch):
    c, s = math.cos(pitch), math.sin(pitch)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def yaw_of(T):
    return math.atan2(T[1, 0], T[0, 0])


def pose_2d(x, y, yaw):
    return make_T(rot_z(yaw), [x, y, 0.0])


def wall_tag_pose(x, y, z, facing_yaw):
    """Pose in the map of a tag fixed upright on a wall.

    (x, y, z) is the tag centre. facing_yaw is the map direction the printed face points
    towards, i.e. out of the wall into the room, in radians.
    """
    c, s = math.cos(facing_yaw), math.sin(facing_yaw)
    R = np.column_stack(([-s, c, 0.0],      # tag x: to the tag's right, seen from the front
                         [0.0, 0.0, 1.0],   # tag y: up
                         [c, s, 0.0]))      # tag z: out of the wall
    return make_T(R, [x, y, z])


def base_to_camera(x, y, z, pitch_down=0.0, yaw=0.0):
    """Pose of the camera optical frame in the robot body frame.

    (x, y, z) is the lens position. pitch_down tilts the view towards the floor and yaw turns
    it left, both in radians. Zero for both means looking straight ahead.
    """
    level = np.column_stack(([0.0, -1.0, 0.0],    # optical x = body right
                             [0.0, 0.0, -1.0],    # optical y = body down
                             [1.0, 0.0, 0.0]))    # optical z = body forward
    return make_T(rot_z(yaw) @ rot_y(pitch_down) @ level, [x, y, z])


def load_tag_map(path):
    """Read tag poses. Returns (tag size in metres, {tag id: T_map_tag})."""
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    tags = {}
    for tag_id, t in (raw.get("tags") or {}).items():
        tags[int(tag_id)] = wall_tag_pose(float(t["x"]), float(t["y"]), float(t["z"]),
                                          math.radians(float(t["facing_yaw_deg"])))
    return float(raw["tag_size"]), tags


def robot_in_map(T_map_tag, T_cam_tag, T_base_cam):
    """Where the robot body is in the map, from one tag sighting."""
    return T_map_tag @ inverse(T_cam_tag) @ inverse(T_base_cam)


def view_quality(T_cam_tag):
    """(distance to the tag in metres, angle in radians between the tag's facing direction
    and the line to the camera). Zero angle means the camera is square-on."""
    t = T_cam_tag[:3, 3]
    dist = float(np.linalg.norm(t))
    if dist < 1e-9:
        return 0.0, 0.0
    cos_angle = float(np.clip(T_cam_tag[:3, 2] @ (-t / dist), -1.0, 1.0))
    return dist, math.acos(cos_angle)


def choose_tag(sightings, tag_map, max_range, max_angle):
    """Pick the nearest usable tag. sightings is {tag id: T_cam_tag}. Returns an id or None."""
    best, best_dist = None, None
    for tag_id, T in sightings.items():
        if tag_id not in tag_map:
            continue
        dist, angle = view_quality(T)
        if dist > max_range or angle > max_angle:
            continue
        if best is None or dist < best_dist:
            best, best_dist = tag_id, dist
    return best


def map_to_odom_2d(T_map_base, T_odom_base):
    """(x, y, yaw) of the odom frame in the map, treating the floor as flat."""
    T = pose_2d(T_map_base[0, 3], T_map_base[1, 3], yaw_of(T_map_base)) @ inverse(
        pose_2d(T_odom_base[0, 3], T_odom_base[1, 3], yaw_of(T_odom_base)))
    return float(T[0, 3]), float(T[1, 3]), yaw_of(T)


def blend_2d(previous, new, alpha):
    """Move a fraction alpha from previous towards new; both are (x, y, yaw)."""
    if previous is None:
        return new
    dyaw = math.atan2(math.sin(new[2] - previous[2]), math.cos(new[2] - previous[2]))
    return (previous[0] + alpha * (new[0] - previous[0]),
            previous[1] + alpha * (new[1] - previous[1]),
            math.atan2(math.sin(previous[2] + alpha * dyaw), math.cos(previous[2] + alpha * dyaw)))


def quaternion_from_yaw(yaw):
    """(x, y, z, w)."""
    return 0.0, 0.0, math.sin(yaw / 2.0), math.cos(yaw / 2.0)


# --- choosing between the two readings of one tag ---------------------------------------------
#
# Four corners of a small flat square can be explained almost equally well by two poses: the
# tag slanted one way, or the mirror-image slant. For the robot that means standing to the
# left or to the right of the tag's centre line. The detector returns both with their fit
# errors. When one fits clearly better it is taken; otherwise the one nearer to where the
# robot already believes it is; and with no such belief the sighting is skipped.

def pose_distance(T, prior, metres_per_radian=0.5):
    """How far pose T (4x4) is from prior (x, y, yaw), with heading counted as distance."""
    dyaw = yaw_of(T) - prior[2]
    dyaw = math.atan2(math.sin(dyaw), math.cos(dyaw))
    return math.hypot(T[0, 3] - prior[0], T[1, 3] - prior[1]) + metres_per_radian * abs(dyaw)


def pick_solution(candidates, prior=None, ratio=2.0, margin_px=0.2):
    """candidates: [(T_map_base, fit error in pixels), ...]. prior: (x, y, yaw) or None.
    Returns (T_map_base, how it was chosen) or (None, "ambiguous")."""
    if not candidates:
        return None, "ambiguous"
    ordered = sorted(candidates, key=lambda c: c[1])
    if len(ordered) == 1 or ordered[1][1] > ratio * ordered[0][1] + margin_px:
        return ordered[0][0], "clear"
    if prior is None:
        return None, "ambiguous"
    return min(ordered[:2], key=lambda c: pose_distance(c[0], prior))[0], "prior"


def usable_tags(sightings, tag_map, max_range, max_angle, min_pixels):
    """Ids of sighted tags that are in the map, large enough in the picture, near enough and
    not too edge-on, nearest first. sightings: {id: (T_cam_tag, width in pixels)}."""
    keep = []
    for tag_id, (T, width) in sightings.items():
        if tag_id not in tag_map or width < min_pixels:
            continue
        dist, angle = view_quality(T)
        if dist <= max_range and angle <= max_angle:
            keep.append((dist, tag_id))
    return [tag_id for _dist, tag_id in sorted(keep)]
