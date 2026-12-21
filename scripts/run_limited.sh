#!/usr/bin/env bash
# Run a command at low priority on CPU cores 0-5 only.
#
# Use this for anything you start on the robot's OWN computer. AGIBOT's start script pins
# the motion controller to core 7; this keeps your program off cores 6 and 7 and below the
# controller's priority, so it cannot starve the software that keeps the robot balanced.
#
#   scripts/run_limited.sh ros2 launch d1_bringup camera_route.launch.py
#
# Change CORES if `scripts/check_robot.sh` shows mc_ctrl on a different core.
CORES="${CORES:-0-5}"
exec taskset -c "$CORES" nice -n 10 "$@"
