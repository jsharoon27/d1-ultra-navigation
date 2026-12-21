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
