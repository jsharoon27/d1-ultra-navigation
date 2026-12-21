#!/usr/bin/env bash
# Read-only health check for the computer you plan to run SLAM / detection on.
# Run it on that computer (over SSH for the robot's own board). It changes nothing.
#
#   bash check_robot.sh
#
# Share the output when asking for help choosing a configuration.

section() { printf '\n== %s ==\n' "$1"; }

section "Board and OS"
tr -d '\0' < /proc/device-tree/compatible 2>/dev/null | head -c 200; echo
grep -E '^(PRETTY_NAME|VERSION_ID)=' /etc/os-release 2>/dev/null
uname -m -r

section "CPU"
echo "cores: $(nproc)"
uptime

section "Memory"
free -h

section "What is using the CPU now"
top -b -n 1 | head -15

section "Motion controller"
# AGIBOT's start script pins the controller (mc_ctrl) to one core. Keep clear of it.
if pgrep -x mc_ctrl > /dev/null; then
  for pid in $(pgrep -x mc_ctrl); do
    echo "mc_ctrl pid $pid runs on cores: $(taskset -cp "$pid" 2>/dev/null | sed 's/.*: //')"
  done
else
  echo "mc_ctrl is not running here (this is not the robot's own computer, or it is stopped)"
fi

section "Temperature"
for z in /sys/class/thermal/thermal_zone*/temp; do
  [ -r "$z" ] && echo "$(cat "$(dirname "$z")/type" 2>/dev/null): $(( $(cat "$z") / 1000 )) C"
done

section "NPU"
cat /sys/kernel/debug/rknpu/version 2>/dev/null || echo "NPU driver version: not readable (try sudo)"
cat /sys/kernel/debug/rknpu/load 2>/dev/null || echo "NPU load: not readable (try sudo)"
ls /usr/lib/librknnrt.so 2>/dev/null || echo "librknnrt.so: not installed in /usr/lib"

section "Cameras"
ls /dev/video* 2>/dev/null || echo "no /dev/video devices (the built-in camera is an RTSP stream)"

section "ROS"
ls /opt/ros/ 2>/dev/null || echo "no ROS installation in /opt/ros"

section "Disk"
df -h / | tail -1

section "Reading the result"
free_mb=$(free -m | awk '/^Mem:/ {print $7}')
echo "available memory: ${free_mb} MB"
if   [ "$free_mb" -lt 1000 ]; then echo "-> under 1 GB free: run everything on a separate computer"
elif [ "$free_mb" -lt 2000 ]; then echo "-> 1-2 GB free: bridge + camera + AprilTag localisation"
elif [ "$free_mb" -lt 4000 ]; then echo "-> 2-4 GB free: the above + NPU object detection"
else                               echo "-> 4 GB+ free: the above; ORB-SLAM3 is worth trying"
fi
echo "These thresholds are rules of thumb, not measured limits. See docs/CAMERA_ROUTE.md."
