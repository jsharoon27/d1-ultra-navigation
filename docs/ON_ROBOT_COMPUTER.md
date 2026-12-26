# Running on the robot's own computer

How to install and run this project's software on the computer built into the AGIBOT D1
Ultra, without adding a second board. It expands section 13 of
[INSTALL_RK3588.md](INSTALL_RK3588.md) into a full procedure.

**Read this first.**

- **Nothing here has been tried on a robot.** The facts about the robot's computer come
  from AGIBOT's own SDK documentation (stored in `third_party/agibot_sdk/docs/`). The
  procedure is my design around those facts. Where I am inferring, the text says so.
- **AGIBOT advises against it.** Their FAQ recommends a separate compute board wired to the
  robot. The built-in computer runs the motion controller that keeps the robot balanced;
  anything that starves it of CPU or memory can make the robot fall.
- **There is no public recovery image.** If the system on the robot is damaged, only AGIBOT
  can restore it. Every step below is chosen to be small and reversible, and the guide
  tells you to stop at several points.
- **It may affect your warranty or support.** Ask AGIBOT before you start if that matters.

If you can add a companion board, do that instead and follow
[INSTALL_RK3588.md](INSTALL_RK3588.md).

## 1. What is on that computer

From AGIBOT's deployment guide and FAQ:

| Item | Value |
| --- | --- |
| Operating system | Ubuntu 22.04 is the SDK's stated environment |
| Login | SSH; the user name and default password are in `third_party/agibot_sdk/docs/deploy.md`, section 2.1 |
| Wi-Fi | The robot is an access point. Its address is `192.168.234.1`; your laptop gets an address automatically |
| Ethernet | `192.168.168.168`, no automatic addresses |
| Motion controller | `mc_ctrl`, in `/opt/export/mc/bin`, started by `/opt/app_launch/start_motion_control.sh` with `taskset -c 7` (pinned to CPU core 7) |
| What starts it | The systemd service `robot-launch.service` (runs as root, logs under `/userdata/log`) |
| SDK settings | `/opt/export/config/sdk_config.yaml` (`target_ip`, `target_port`) |
| Controller's own port | 43997 (AGIBOT's FAQ checks it with `lsof`) |
| Camera | An RTSP video stream on port 8554 |

Things AGIBOT warns about, all of which matter more when you work on this computer:

- Deleting or commenting out the address in `sdk_config.yaml` stops the motion controller
  from starting.
- Firmware or controller updates reset these settings.
- While any SDK program runs, the handheld remote does not control the robot.
- If the controller receives no SDK data for 3 seconds it drops the robot into damping.
- Under SDK control there is no low-battery protection.

What I do not know: the exact board, how much memory is free, what else AGIBOT runs on it,
and whether ROS is already installed. Section 3 finds out.

## 2. Rules

1. **Look before you change.** Section 3 changes nothing.
2. **Back up every file before editing it**, and copy the backups off the robot.
3. **Never run `apt upgrade`, `apt full-upgrade`, `do-release-upgrade` or a kernel update.**
4. **Never let `apt` remove a package.** Check what it will do first (section 6).
5. **Stay off CPU cores 6 and 7** and below normal priority. Section 9 enforces this.
6. **Never compile while the robot is standing.**
7. **Leave AGIBOT's files alone**, apart from the one setting in section 8:
   everything under `/opt/export`, `/opt/app_launch`, and `robot-launch.service`.
8. **Do not change the network set-up permanently.** No new default routes, no Wi-Fi
   client configuration, no firewall.
9. **One SDK client at a time.** Stop the bridge before running any other SDK program.
10. **Stop at the first sign of trouble** (section 10 lists the signs).

## 3. Survey: look, change nothing

Robot lying down, on charge or well charged. Connect your laptop to the robot's Wi-Fi (the
network name and password are on the label on the robot's side) and log in:

```bash
ssh <user>@192.168.234.1
```

Copy the check script from your laptop and run it. It only reads:

```bash
scp scripts/check_robot.sh <user>@192.168.234.1:~/
ssh <user>@192.168.234.1 'bash ~/check_robot.sh' | tee robot-survey.txt
```

Then, on the robot:

```bash
lsb_release -ds; uname -r; python3 --version
df -h                                   # free space on each partition
ls /opt/ros 2>/dev/null                 # is a ROS already here?
which docker colcon cmake g++ 2>/dev/null
systemctl list-units --type=service --state=running | head -40
ps -eo pid,psr,pri,ni,pcpu,pmem,comm --sort=-pcpu | head -15   # psr = core in use
sudo lsof -i -P -n | grep -E "43988|43997|8554"
cat /opt/export/config/sdk_config.yaml
```

Measure the controller's normal load. Stand the robot with the **handheld remote** and walk
it for a minute while this runs in the SSH session:

```bash
top -b -d 2 -n 30 -p "$(pgrep -x mc_ctrl)" | grep mc_ctrl
```

Write down the typical `%CPU`. This is your baseline; section 10 compares against it.

**Decide.**

| What you found | Decision |
| --- | --- |
| Not Ubuntu 22.04, or Python is not 3.10 | Stop. This guide does not apply |
| Under 1 GB of memory available | Stop. Use a companion board |
| Under 4 GB of free disk | Use the small clone in section 7, or stop |
| A ROS version other than Humble in `/opt/ros` | Stop and ask AGIBOT. Do not install a second one |
| ROS 2 Humble already in `/opt/ros` | Skip section 6's install; use what is there |
| `mc_ctrl` not on core 7 | Set `CORES` in section 9 to exclude the core it is on |
| Load average already near the number of cores | Stop. There is no room |

## 4. Back up

On the robot:

```bash
mkdir -p ~/d1-backup
sudo cp -a /opt/export/config/sdk_config.yaml ~/d1-backup/
sudo cp -a /opt/app_launch/start_motion_control.sh ~/d1-backup/
sudo cp -a /etc/systemd/system/robot-launch.service ~/d1-backup/
dpkg -l > ~/d1-backup/packages-before.txt
apt-mark showmanual > ~/d1-backup/manual-before.txt
systemctl list-unit-files > ~/d1-backup/units-before.txt
cp ~/.bashrc ~/d1-backup/bashrc-before
```

On the laptop, copy them off the robot and keep them:

```bash
scp -r <user>@192.168.234.1:~/d1-backup ./d1-backup-$(date +%Y%m%d)
```

This backs up settings, not the system. It lets you undo your own edits; it cannot rebuild
a broken installation.

## 5. Getting packages onto the robot

The robot's Wi-Fi is its own access point, not an internet connection, and AGIBOT's FAQ
notes that joining another Wi-Fi network conflicts with it. Three ways to install packages,
safest first:

| Method | How | Trade-off |
| --- | --- | --- |
| **A. Temporary internet through your laptop** | Wire the laptop to the robot's Ethernet, share the laptop's internet, add a temporary route on the robot | Nothing permanent; lost on reboot. Needs connection sharing on the laptop |
| **B. Offline packages** | Download the `.deb` files on another 64-bit ARM Ubuntu 22.04 machine, copy them over, install with `dpkg` | No network change at all; slow to prepare |
| **C. A USB network adapter with internet** | Plug in, let it get an address | Adds a network interface AGIBOT did not plan for; remove it afterwards |

Method A, on the laptop (Ubuntu shown): give the wired port the address
`192.168.168.100/24` and enable sharing of your internet connection to it. On the robot,
for this session only:

```bash
sudo ip route add default via 192.168.168.100     # gone after a reboot
ping -c 2 192.168.168.100
ping -c 2 packages.ros.org                        # if names do not resolve, see below
```

If names do not resolve, check how the robot resolves them before touching anything:
`resolvectl status | head` and `ls -l /etc/resolv.conf`. Use
`sudo resolvectl dns <ethernet-port> 1.1.1.1` (temporary), not an edit to a file.

When you finish installing: `sudo ip route del default via 192.168.168.100`, or reboot.

I have not tested these network steps against the robot's configuration. If the robot
already has a default route (`ip route`), do not add another; use method B.

## 6. Install ROS 2, minimally

Skip this if Humble is already present.

Add the ROS repository as in section 3 of [INSTALL_RK3588.md](INSTALL_RK3588.md), up to and
including `sudo apt update`. **Do not run any upgrade.**

Then look before installing. `-s` simulates and changes nothing:

```bash
PKGS="ros-humble-ros-base python3-colcon-common-extensions ros-humble-vision-msgs \
ros-humble-cv-bridge python3-opencv python3-numpy python3-yaml gstreamer1.0-plugins-good \
gstreamer1.0-plugins-bad gstreamer1.0-libav"
apt-get -s install --no-install-recommends $PKGS > ~/apt-plan.txt
grep -c "^Inst" ~/apt-plan.txt                    # how many packages would be installed
grep "^Remv" ~/apt-plan.txt                       # MUST print nothing
grep -E "^Inst .*\[" ~/apt-plan.txt | head -30    # packages that would be UPGRADED
```

- If any line starts with `Remv`, **stop**. Something AGIBOT installed would be removed.
- Lines with a version in square brackets are upgrades of packages already present. A few
  small libraries are normal. If you see Boost, the C library (`libc6`), the kernel,
  anything with `rockchip`, `firefly`, `mali` or `gstreamer1.0-rockchip` in its name,
  **stop** and use a companion board, or use Docker (below).

If the plan is clean:

```bash
sudo apt-get install --no-install-recommends $PKGS
dpkg -l > ~/d1-backup/packages-after.txt
```

Do not add `source /opt/ros/humble/setup.bash` to `.bashrc` on this computer: AGIBOT's own
software may be started from shells that read it. Use the wrapper in section 9 instead.

**Alternative: Docker**, if `docker` is already installed (do not install it for this). A
`ros:humble-ros-base` container started with `--network host` keeps every ROS package out
of the robot's system. It costs some memory and the first download is large. I have not
written this route up; it is the cleanest way to protect the system if you are comfortable
with containers.

## 7. Get the code

Choose a place with space (`df -h`). The home folder is used below.

**Full copy**, about 1.7 GB:

```bash
mkdir -p ~/d1_ws/src && cd ~/d1_ws/src
git clone --depth 1 https://github.com/jsharoon27/d1-ultra-navigation.git
```

**Small copy**, only what this computer needs (roughly 100 MB):

```bash
mkdir -p ~/d1_ws/src && cd ~/d1_ws/src
git clone --depth 1 --filter=blob:none --sparse https://github.com/jsharoon27/d1-ultra-navigation.git
cd d1-ultra-navigation
git sparse-checkout set d1_bridge d1_camera d1_tag_localization d1_detection d1_bringup \
    scripts docs third_party/agibot_sdk third_party/rknn_model_zoo/3rdparty/rknpu2
```

The AGIBOT SDK libraries are also likely on the robot already, but use the copy in this
repository so the version matches the bridge:

```bash
ln -s ~/d1_ws/src/d1-ultra-navigation/third_party/agibot_sdk ~/agibot_D1_Edu-Ultra
ls ~/agibot_D1_Edu-Ultra/lib/zsl-1/aarch64
```

If the robot's controller is older than this SDK copy expects, the bridge will fail to
connect; AGIBOT's deployment guide lists the minimum versions at its top.

## 8. Settings

**The robot's SDK address.** Check, and change only if needed:

```bash
cat /opt/export/config/sdk_config.yaml
```

For a program running on the robot itself, AGIBOT's demos use the loopback address on both
ends, and the example in their guide shows `target_ip: "127.0.0.1"`. If yours already says
that, change nothing. If it holds another address (because the SDK was used from a laptop
before), set it back to `"127.0.0.1"`, keep the line present, and reboot the robot. Leave
`SDK_CLIENT_IP` in the start script as it is.

**The bridge.** In `~/d1_ws/src/d1-ultra-navigation/d1_bridge/config/d1_bridge.yaml`:

```yaml
    local_ip: "127.0.0.1"
    local_port: 43988
    robot_ip: "127.0.0.1"
    cmd_rate: 30.0          # was 50; AGIBOT says 20-50 Hz is enough
    state_rate: 25.0        # was 50; halves the bridge's work
    max_vx: 0.4             # keep speeds low while testing
```

**The camera.** In `d1_camera/config/d1_camera.yaml`, point `url` at the robot itself and
lower the load:

```yaml
    url: "rtsp://127.0.0.1:8554/test"
    max_fps: 10.0
```

I expect the stream to answer on the loopback address but have not confirmed it. If it does
not, use `192.168.234.1`. `python3 scripts/check_camera.py --url rtsp://127.0.0.1:8554/test`
answers the question in ten seconds; see [CAMERA_NODE.md](CAMERA_NODE.md), section 4.

**Keep ROS 2 traffic on this computer.** The controller's start script sets up multicast on
the loopback interface, which suggests it uses it for its own messaging. To stay out of its
way, use a separate ROS domain and keep ROS 2 off the network. Section 9's wrapper does
this.

## 9. Build and run, limited

Create one wrapper that loads ROS, confines everything to cores 0-5 at low priority, and
keeps ROS 2 local. On the robot:

```bash
cat > ~/d1run <<'SH'
#!/usr/bin/env bash
# Run a ROS 2 command on the robot's own computer without disturbing the motion controller.
CORES="${CORES:-0-5}"
source /opt/ros/humble/setup.bash
[ -f "$HOME/d1_ws/install/setup.bash" ] && source "$HOME/d1_ws/install/setup.bash"
export ROS_DOMAIN_ID=42 ROS_LOCALHOST_ONLY=1
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
exec taskset -c "$CORES" nice -n 10 ionice -c 3 "$@"
SH
chmod +x ~/d1run
```

**Build.** Robot lying down, nobody driving it:

```bash
cd ~/d1_ws
MAKEFLAGS=-j1 ~/d1run colcon build --symlink-install --executor sequential \
    --packages-select d1_bridge d1_camera d1_tag_localization d1_detection d1_bringup
```

These are Python packages; the build takes a minute or two and little memory. Do not build
`d1_orbslam3`, ORB-SLAM3, OpenCV or any C++ library on this computer.

**Run.** Always through the wrapper:

```bash
~/d1run ros2 launch d1_bridge bridge.launch.py use_mock:=true     # first: no robot involved
~/d1run ros2 launch d1_bridge bridge.launch.py                    # then: the real robot
```

In a second SSH session:

```bash
~/d1run ros2 topic echo /battery_state --once
~/d1run ros2 service call /stand_up std_srvs/srv/Trigger
~/d1run ros2 run teleop_twist_keyboard teleop_twist_keyboard      # needs ros-humble-teleop-twist-keyboard
```

Check that the limits took effect:

```bash
for p in $(pgrep -f "ros2|python3.*d1_"); do taskset -cp $p; done   # every line: 0-5
ps -eo pid,psr,ni,pcpu,comm --sort=-pcpu | head                    # psr of mc_ctrl: 7
```

Because ROS 2 is kept local, RViz on a laptop cannot see these topics. Inspect them over
SSH with `ros2 topic echo`, or record a bag and view it elsewhere.

## 10. Test in stages, and when to stop

Add one thing at a time. At each stage watch a third SSH session:

```bash
watch -n 2 'uptime; free -m | sed -n 2p; top -b -n 1 -p "$(pgrep -x mc_ctrl)" | tail -1; \
for z in /sys/class/thermal/thermal_zone*/temp; do printf "%d " $(( $(cat $z) / 1000 )); done; echo'
```

| Stage | Robot | Add | Run for |
| --- | --- | --- | --- |
| 1 | Lying down | Bridge | 5 min |
| 2 | Standing, on a stand or held | Bridge | 5 min |
| 3 | Walking slowly, clear area | Bridge | 5 min |
| 4 | Lying down, then standing, then walking | Camera | 5 min each |
| 5 | Same three steps | Tag localisation | 5 min each |
| 6 | Same three steps | Object detection on the NPU | 5 min each |

**Stop your software at once if:**

- the robot shakes, sags, stumbles or reacts late;
- `mc_ctrl`'s `%CPU` moves well away from the baseline you wrote down, in either direction;
- available memory falls under about 500 MB, or swap starts being used;
- any temperature passes about 80 C;
- the load average stays above 6.

To stop: `Ctrl+C` in the launch session, or `pkill -f "ros2 launch"`. The robot then goes
to damping after 3 seconds and lies down; hold it or have it on a stand the first time.

## 11. What fits

Rules of thumb, not measurements:

| Feature | On this computer? | Notes |
| --- | --- | --- |
| Bridge | Yes | Light. Lower the rates as in section 8 |
| Camera node | Yes, with care | Video decoding is the main CPU cost. 640x360 at 10 frames per second |
| AprilTag localisation | Yes | Light at this image size |
| Object detection | Probably | The network runs on the NPU, not the CPU; preparing images still uses some CPU. Needs about 1 GB free |
| ORB-SLAM3 | Not advised | Several threads at full load and gigabytes of memory |
| slam_toolbox, Nav2 | Not advised | Use a companion board |
| Compiling C++ | No | Build elsewhere |

Free-memory guide from the survey: under 1 GB, nothing; 1-2 GB, bridge, camera and tags;
2-4 GB, add detection.

For detection, install the NPU runtime as in section 10 of
[INSTALL_RK3588.md](INSTALL_RK3588.md), but first check whether AGIBOT already installed
one: `ls -l /usr/lib/librknnrt.so`. **If it is there, do not overwrite it**; their software
may depend on that version. Convert your model with the matching toolkit version instead.

## 12. Start at boot (optional)

Only after stage 6 passes. AGIBOT's FAQ says a service that must start after the robot's
own software should name `robot-launch` in `After=`. systemd can also enforce the limits,
which is stronger than the wrapper:

```bash
sudo tee /etc/systemd/system/d1-bridge.service > /dev/null <<'UNIT'
[Unit]
Description=D1 ROS 2 bridge (this project)
After=robot-launch.service
Wants=robot-launch.service

[Service]
User=<user>
Environment=CORES=0-5
ExecStartPre=/bin/sleep 20
ExecStart=/home/<user>/d1run ros2 launch d1_bridge bridge.launch.py
Restart=on-failure
RestartSec=10
CPUAffinity=0-5
Nice=10
CPUQuota=200%
MemoryMax=1G

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now d1-bridge.service
journalctl -u d1-bridge -f
```

`MemoryMax` and `CPUQuota` need a kernel with the unified control-group layout; if
`systemctl show d1-bridge -p MemoryMax` reports `infinity`, they are not applied and only
the core and priority limits hold.

**Consequence:** with this enabled, the handheld remote will not control the robot after
boot, because an SDK program is always running. To use the remote:
`sudo systemctl stop d1-bridge`. Think about whether you want that before enabling it; a
safer habit is to leave it disabled and start it by hand.

## 13. Undo

**Get the remote back:** stop every SDK program.

```bash
pkill -f "ros2 launch"; sudo systemctl disable --now d1-bridge.service 2>/dev/null
```

**Remove this project:**

```bash
sudo rm -f /etc/systemd/system/d1-bridge.service && sudo systemctl daemon-reload
rm -rf ~/d1_ws ~/agibot_D1_Edu-Ultra ~/d1run ~/apt-plan.txt
```

**Restore a setting you edited:**

```bash
sudo cp -a ~/d1-backup/sdk_config.yaml /opt/export/config/sdk_config.yaml && sudo reboot
```

**Remove the ROS packages** (optional; they do nothing when not running). Compare
`packages-before.txt` and `packages-after.txt` and remove only what was added:

```bash
comm -13 <(awk '/^ii/{print $2}' ~/d1-backup/packages-before.txt | sort) \
         <(awk '/^ii/{print $2}' ~/d1-backup/packages-after.txt | sort) > ~/added.txt
wc -l ~/added.txt
apt-get -s remove $(cat ~/added.txt) | grep "^Remv" | wc -l     # should equal the count above
sudo apt-get remove $(cat ~/added.txt)
sudo rm /etc/apt/sources.list.d/ros2.list /usr/share/keyrings/ros-archive-keyring.gpg
```

**If the robot's own software will not start or the remote stays dead** after all SDK
programs are stopped: AGIBOT's FAQ (`third_party/agibot_sdk/docs/faq.md`) covers the known
causes, which are the `sdk_config.yaml` address line missing, `SDK_CLIENT_IP` naming an
address the robot does not have, and `ROBOT_NET_INTERFACES` naming a port with no address.
Restore the three backed-up files, reboot, and if that does not fix it contact AGIBOT.

## 14. Troubleshooting

| Symptom | Likely cause | What to do |
| --- | --- | --- |
| `connect time out` from the bridge | `target_ip` is not `127.0.0.1`, or another SDK program holds the port | Section 8; list open ports with `sudo lsof -i -P -n` and look for 43988 |
| Bridge connects, robot ignores commands | Controller version older than the SDK copy, or not stood up through the bridge | Deployment guide's version note; call `stand_up` |
| Robot lies down by itself | No command for 3 s: the bridge stopped or was starved | Check the bridge is running and its `%CPU` |
| Remote does not work | An SDK program is running | Section 13 |
| Robot does "push-ups" when told to stand by remote | `SDK_CLIENT_IP` names an address that does not exist (AGIBOT FAQ) | Restore the start script from backup |
| Camera will not open on `127.0.0.1` | Stream bound to another address | Use `192.168.234.1` |
| `ros2` topics invisible from the laptop | ROS 2 is kept local on purpose | Inspect over SSH |
| Robot unsteady only when the camera node runs | Video decoding load | Lower `max_fps`, or try hardware decoding ([RK3588_MANUAL.md](RK3588_MANUAL.md), section 9) |
| `apt` wants to remove packages | Dependency conflict with AGIBOT's system | Do not proceed; companion board or Docker |
| Everything gone after a firmware update | Updates reset the system's settings, possibly more | Redo sections 3, 4 and 8 |

## 15. Checklist

- [ ] Survey saved; decision table says go
- [ ] Controller baseline `%CPU` written down
- [ ] Three files and the package list backed up and copied to the laptop
- [ ] `apt` plan showed no removals and no risky upgrades
- [ ] Code cloned; SDK link in place
- [ ] `sdk_config.yaml` says `127.0.0.1` and the line is present
- [ ] Bridge and camera settings changed for on-robot use
- [ ] `~/d1run` created; processes confirmed on cores 0-5
- [ ] Mock bridge works
- [ ] Stages 1 to 3 pass with the bridge
- [ ] Each added feature passes lying, standing and walking
- [ ] You know how to get the remote back
