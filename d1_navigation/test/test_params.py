import os
import sys

import yaml

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)

from d1_navigation.params import deep_merge, unknown_keys, write_merged  # noqa: E402

# The parts of Nav2 Humble's default nav2_params.yaml that our overrides touch.
HUMBLE_DEFAULTS = """
amcl:
  ros__parameters:
    base_frame_id: "base_footprint"
    robot_model_type: "nav2_amcl::DifferentialMotionModel"
controller_server:
  ros__parameters:
    controller_plugins: ["FollowPath"]
    FollowPath:
      plugin: "dwb_core::DWBLocalPlanner"
      max_vel_x: 0.26
      max_vel_y: 0.0
      max_vel_theta: 1.0
      max_speed_xy: 0.26
local_costmap:
  local_costmap:
    ros__parameters:
      robot_base_frame: base_link
      robot_radius: 0.22
global_costmap:
  global_costmap:
    ros__parameters:
      robot_base_frame: base_link
      robot_radius: 0.22
velocity_smoother:
  ros__parameters:
    max_velocity: [0.26, 0.0, 1.0]
    min_velocity: [-0.26, 0.0, -1.0]
"""
OVERRIDES = os.path.join(ROOT, "config", "nav2_overrides.yaml")


def test_deep_merge_keeps_untouched_keys():
    base = {"a": {"b": 1, "c": 2}, "d": [1, 2]}
    assert deep_merge(base, {"a": {"b": 9}, "d": [3]}) == {"a": {"b": 9, "c": 2}, "d": [3]}
    assert base == {"a": {"b": 1, "c": 2}, "d": [1, 2]}


def test_unknown_keys():
    assert unknown_keys({"a": {"b": 1}}, {"a": {"x": 1}, "z": 2}) == ["a.x", "z"]


def test_overrides_apply_to_humble_defaults(tmp_path):
    default = tmp_path / "nav2_params.yaml"
    default.write_text(HUMBLE_DEFAULTS, encoding="utf-8")
    path, unknown = write_merged(str(default), OVERRIDES)
    with open(path, encoding="utf-8") as f:
        merged = yaml.safe_load(f)
    os.remove(path)
    # footprint is a new key by design; everything else must already exist in the defaults.
    assert all(k.endswith(".footprint") for k in unknown), unknown
    follow = merged["controller_server"]["ros__parameters"]["FollowPath"]
    assert follow["max_vel_x"] == 0.4 and follow["plugin"] == "dwb_core::DWBLocalPlanner"
    assert merged["amcl"]["ros__parameters"]["base_frame_id"] == "base_link"
    assert merged["velocity_smoother"]["ros__parameters"]["max_velocity"] == [0.4, 0.0, 0.8]
    costmap = merged["local_costmap"]["local_costmap"]["ros__parameters"]
    assert costmap["footprint"].startswith("[[0.35") and costmap["robot_base_frame"] == "base_link"


def test_nav_speeds_fit_inside_bridge_caps():
    with open(OVERRIDES, encoding="utf-8") as f:
        nav = yaml.safe_load(f)
    with open(os.path.join(ROOT, "..", "d1_bridge", "config", "d1_bridge.yaml"),
              encoding="utf-8") as f:
        bridge = yaml.safe_load(f)["d1_bridge"]["ros__parameters"]
    follow = nav["controller_server"]["ros__parameters"]["FollowPath"]
    assert follow["max_vel_x"] <= bridge["max_vx"]
    assert follow["max_vel_theta"] <= bridge["max_yaw"]


def test_slam_overrides_parse():
    with open(os.path.join(ROOT, "config", "slam_overrides.yaml"), encoding="utf-8") as f:
        p = yaml.safe_load(f)["slam_toolbox"]["ros__parameters"]
    assert p["base_frame"] == "base_link"


def test_collision_monitor_config():
    with open(os.path.join(ROOT, "config", "collision_monitor.yaml"), encoding="utf-8") as f:
        p = yaml.safe_load(f)["collision_monitor"]["ros__parameters"]
    assert p["cmd_vel_in_topic"] != p["cmd_vel_out_topic"]
    assert p["base_frame_id"] == "base_link"
    for name in p["polygons"]:
        pts = p[name]["points"]
        assert len(pts) % 2 == 0 and len(pts) >= 6, name
    stop_x = max(p["PolygonStop"]["points"][0::2])
    slow_x = max(p["PolygonSlow"]["points"][0::2])
    assert 0.35 < stop_x < slow_x      # stop zone starts ahead of the nose, inside the slow zone


# --- checks against the real upstream defaults stored in this repository -----------------

REPO = os.path.join(ROOT, "..")
NAV2_DEFAULTS = os.path.join(REPO, "third_party", "navigation2", "nav2_bringup", "params",
                             "nav2_params.yaml")
SLAM_DEFAULTS = os.path.join(REPO, "third_party", "slam_toolbox", "config",
                             "mapper_params_online_async.yaml")


def _load(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _check_overrides(defaults_path, overrides_name, allowed_new):
    import pytest
    if not os.path.exists(defaults_path):
        pytest.skip("upstream defaults not present (sparse clone)")
    unknown = unknown_keys(_load(defaults_path), _load(os.path.join(ROOT, "config", overrides_name)))
    unexpected = [k for k in unknown if not any(k.endswith(a) for a in allowed_new)]
    assert unexpected == [], "override keys that do not exist upstream (typo?): %s" % unexpected


def test_nav2_overrides_match_upstream_keys():
    # "footprint" replaces upstream's robot_radius, so it is the one key allowed to be new.
    _check_overrides(NAV2_DEFAULTS, "nav2_overrides.yaml", ["footprint"])


def test_legged_overrides_match_upstream_keys():
    _check_overrides(NAV2_DEFAULTS, "nav2_overrides_legged.yaml", ["footprint"])


def test_slam_overrides_match_upstream_keys():
    _check_overrides(SLAM_DEFAULTS, "slam_overrides.yaml", [])


def test_legged_speeds_within_bridge_caps():
    legged = _load(os.path.join(ROOT, "config", "nav2_overrides_legged.yaml"))
    bridge = _load(os.path.join(REPO, "d1_bridge", "config", "d1_bridge.yaml"))["d1_bridge"]["ros__parameters"]
    follow = legged["controller_server"]["ros__parameters"]["FollowPath"]
    assert follow["max_vel_x"] <= bridge["max_vx"]
    assert follow["max_vel_theta"] <= bridge["max_yaw"]
    assert follow["min_speed_theta"] >= 0.02        # the robot's turn dead band
