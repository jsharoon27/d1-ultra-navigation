# RK3588 working manual for the AGIBOT D1 Ultra project

A practical manual for the Rockchip RK3588: what is in the chip, how to inspect and tune a
board that uses it, and how to use it safely on or beside the robot.

**What this is and is not.** This is an original working guide written for this project. It
is not Rockchip's datasheet, which is Rockchip's copyright and is not reproduced here;
section 14 says where to get the official documents. Figures in section 2 are from Rockchip's
published specifications as I know them; check the datasheet before designing hardware
around any of them. Paths in the command sections are those of Rockchip's vendor Linux
kernels (5.10 and 6.1), which is what board makers ship; a few differ on mainline kernels.
None of the commands were run on a board for this guide.

## 1. The RK3588 and this robot

The D1's own computer very probably uses an RK3588: AGIBOT's deployment guide logs in as
user `firefly` (Firefly makes RK3588 boards), and its start script pins the motion
controller to CPU core 7, the last of eight. AGIBOT does not publish the board model. To
confirm on your robot:

```bash
tr -d '\0' < /proc/device-tree/compatible; echo
nproc; free -h
```

Two roles for an RK3588 in this project:

| Role | Notes |
| --- | --- |
| The robot's own computer | Runs the motion controller that balances the robot. Extra load here is a fall risk. See section 5. |
| A companion board you add | Free to use fully. Connect it to the robot by Ethernet. The recommended place for SLAM, Nav2 and detection. |

There is also the RK3588S, a smaller-package variant with fewer high-speed interfaces
(one PCIe 2.0 lane instead of PCIe 3.0 x4, one Ethernet controller). Software is the same.

## 2. What is in the chip

| Block | Specification |
| --- | --- |
| Process | 8 nm |
| CPU | 4x Cortex-A76 (up to about 2.4 GHz) + 4x Cortex-A55 (up to about 1.8 GHz), 64-bit ARMv8.2 |
| GPU | Arm Mali-G610 MP4; OpenGL ES 3.2, OpenCL 2.2, Vulkan 1.2 |
| NPU | 3 cores, about 6 TOPS in total; INT4 / INT8 / INT16 / FP16 |
| Memory | LPDDR4 / LPDDR4X / LPDDR5, up to 32 GB |
| Video decode | H.265, VP9, AVS2 to 8K60; H.264 to 8K30; AV1 to 4K60 |
| Video encode | H.265 and H.264 to 8K30 |
| Camera | 48 MP ISP; MIPI CSI-2 inputs |
| Display | HDMI 2.1 / eDP outputs, DisplayPort, MIPI DSI; HDMI input |
| Storage | eMMC 5.1, SD 3.0, SATA 3.0, NVMe through PCIe |
| High-speed I/O | PCIe 3.0 (4 lanes), PCIe 2.0, USB 3.1 Gen 1, 2x Gigabit Ethernet MAC |
| Low-speed I/O | UART, SPI, I2C, PWM, CAN, GPIO, ADC |

What matters here: eight CPU cores for SLAM and Nav2, the NPU for object detection, hardware
H.264 decoding for the robot's camera stream, and Gigabit Ethernet to the robot.

What it lacks: **no CUDA.** Software written for NVIDIA GPUs (MASt3R-SLAM, DROID-SLAM, ViNT
as published) does not run on it.

## 3. CPU layout

Linux numbers the cores so that the slow ones come first:

| Linux CPUs | Core type | Frequency policy | Use for |
| --- | --- | --- | --- |
| 0-3 | Cortex-A55 (efficient) | `policy0` | Drivers, logging, light nodes |
| 4-5 | Cortex-A76 (fast) | `policy4` | SLAM, Nav2 |
| 6-7 | Cortex-A76 (fast) | `policy6` | On the robot's own computer: leave for the motion controller |

A76 cores are roughly three times as fast as A55 cores per thread. A program pinned to
cores 0-3 only will be slow; one allowed on 0-5 gets two fast cores.

```bash
lscpu -e                                                       # cores and max frequency
cat /sys/devices/system/cpu/cpufreq/policy*/scaling_cur_freq   # current frequency, kHz
cat /sys/devices/system/cpu/cpufreq/policy*/scaling_governor
```

**Governor.** Boards usually default to `ondemand` or `schedutil`, which lower the frequency
when idle. For steady timing on a companion board, set `performance`:

```bash
for p in /sys/devices/system/cpu/cpufreq/policy*; do
  echo performance | sudo tee $p/scaling_governor
done
```

This raises temperature and power draw. Do not change governors on the robot's own computer.

## 4. Pinning and priorities

```bash
taskset -c 0-5 nice -n 10 <command>     # run on cores 0-5 at low priority
taskset -cp <pid>                       # show which cores a process may use
sudo chrt -f 50 <command>               # real-time priority; companion board only
```

`scripts/run_limited.sh` wraps the first line. `scripts/check_robot.sh` reports which core
the motion controller (`mc_ctrl`) is pinned to.

## 5. Rules for the robot's own computer

AGIBOT advises against extra workloads there and recommends a separate board. If you still
run things on it:

1. **Never use cores 6-7.** Start everything through `scripts/run_limited.sh`.
2. **Never raise priority** above normal, and never use real-time priority.
3. **Watch memory.** If the system starts swapping, the controller stalls.
   `free -h`; keep at least 1 GB available.
4. **Watch temperature.** When the chip throttles, every core slows, including the
   controller's.
5. **Do not change** governors, the kernel, system packages the controller depends on, or
   anything under `/opt/export` and `/opt/app_launch` beyond the two settings AGIBOT's guide
   describes.
6. **Test with the robot lying down** first, then standing on a stand, then walking.
7. **Do not reflash it.** The image contains AGIBOT's software; there is no public copy.

## 6. Temperature

```bash
for z in /sys/class/thermal/thermal_zone*; do
  echo "$(cat $z/type): $(( $(cat $z/temp) / 1000 )) C"
done
```

Zones on vendor kernels: `soc-thermal`, `bigcore0-thermal`, `bigcore1-thermal`,
`littlecore-thermal`, `center-thermal`, `gpu-thermal`, `npu-thermal`.

| Reading | Meaning |
| --- | --- |
| Under 70 C | Fine |
| 70-85 C | Hot; improve cooling before long runs |
| About 85 C and above | The kernel reduces CPU frequency (throttling) |
| About 115 C | Emergency shutdown |

Exact trip points are set in each board's device tree:
`cat /sys/class/thermal/thermal_zone0/trip_point_*_temp`.

A bare RK3588 under sustained full load needs a heatsink and, in an enclosure, a fan. Inside
a robot body with little airflow, sustained SLAM load will throttle without one.

## 7. The NPU

Three cores, used through Rockchip's RKNN software. Full steps are in
[third_party/rknn.md](third_party/rknn.md).

```bash
sudo cat /sys/kernel/debug/rknpu/version     # kernel driver version
sudo cat /sys/kernel/debug/rknpu/load        # per-core load while a model runs
ls /usr/lib/librknnrt.so                     # runtime library
```

- Models are converted to `.rknn` on a PC with RKNN Toolkit2, normally quantised to 8-bit.
- On the board, `rknn_toolkit_lite2` (Python) or the C API runs them.
- `core_mask` chooses cores: one core, or all three for batch throughput. A single small
  model does not always run faster on three cores.
- The toolkit version that converted the model should match the runtime on the board.
- The NPU cannot run arbitrary PyTorch code. Each operator must be supported; unsupported
  ones fall back to the CPU or fail to convert.
- Load stuck at 0% while "running" means the model is executing on the CPU.

## 8. GPU

Mali-G610. Two driver options, set by the board's image:

| Driver | Gives you | Notes |
| --- | --- | --- |
| Rockchip `libmali` (closed) | OpenGL ES, OpenCL, Vulkan | On vendor images |
| Mesa Panfrost / Panthor (open) | OpenGL ES, desktop OpenGL | On newer mainline-based images |

For this project the GPU matters only for RViz and the ORB-SLAM3 viewer. Run those on a
laptop instead and the GPU is irrelevant.

## 9. Hardware video decoding (useful for the robot's camera)

The camera is an H.264 stream. Decoding it in software costs a noticeable share of a core;
the RK3588 can do it in hardware through Rockchip's MPP library.

```bash
gst-inspect-1.0 | grep -i mpp          # is the Rockchip plugin installed?
```

If `mppvideodec` is listed, a hardware-decoded pipeline is:

```
rtspsrc location=rtsp://192.168.168.168:8554/test latency=0 ! rtph264depay ! h264parse !
mppvideodec ! videoconvert ! video/x-raw,format=BGR ! appsink sync=false drop=true max-buffers=1
```

`d1_camera` uses the software decoder `avdec_h264` so that it works everywhere. To use
hardware decoding, set `gstreamer_decoder: "mppvideodec"` in
`d1_camera/config/d1_camera.yaml`. This is untested; [CAMERA_NODE.md](CAMERA_NODE.md),
section 13, shows how to try it safely first.

## 10. Memory and storage

```bash
free -h
cat /proc/meminfo | grep -E "MemTotal|MemAvailable|CmaTotal|Swap"
lsblk
```

- 8 GB is comfortable for Nav2 + slam_toolbox + detection. ORB-SLAM3 loads a large
  vocabulary and grows with the map; watch it on long runs.
- **Compiling** is what runs out of memory. Use `make -j2` for ORB-SLAM3 and OpenCV, and
  add swap on a companion board:

```bash
sudo fallocate -l 4G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
```

- eMMC or NVMe is far more durable than a microSD card for a workspace that is compiled and
  logged to. `ros2 bag` recordings of images fill storage quickly.

## 11. Interfaces you may use

| Interface | Use in this project | Check |
| --- | --- | --- |
| Gigabit Ethernet | Link to the robot (`192.168.168.x`, static address) | `ip -br link`, `ethtool <port>` |
| USB 3 | LiDAR (serial adapter), depth camera, Wi-Fi adapter | `lsusb -t` |
| UART | Serial sensors, debug console (commonly 1,500,000 baud on RK3588 boards) | `ls /dev/ttyS* /dev/ttyFIQ*` |
| CAN | Motor or sensor buses on a companion board, if the board brings the pins out | `ip -details link show type can` |
| I2C / SPI | Small sensors | `ls /dev/i2c-* /dev/spidev*` |
| GPIO | Buttons, relays, an emergency-stop input | `gpioinfo` (package `gpiod`) |
| PCIe / M.2 | NVMe storage, Wi-Fi card | `lspci` |

GPIO numbering: pin `GPIOn_Xm` is Linux line `n*32 + (X - A)*8 + m`, with A=0, B=1, C=2,
D=3. Example: `GPIO3_B5` is 3*32 + 1*8 + 5 = 109. Logic level is 3.3 V on most pins and 1.8 V
on some; check the board's pinout before connecting anything.

Which interfaces actually reach a connector is decided by the board, not the chip. Use the
board maker's pinout.

## 12. Operating system and kernel

| Choice | Good for | Notes |
| --- | --- | --- |
| Board maker's Ubuntu 22.04 image (vendor kernel 5.10 or 6.1) | This project | NPU, MPP and GPU drivers work out of the box |
| Community Ubuntu 22.04 for Rockchip boards | This project | Also vendor-kernel based |
| Armbian, mainline kernel | General use | Check NPU and video decode support for your board first |

ROS 2 Humble needs Ubuntu 22.04, and the AGIBOT SDK's Python module needs Python 3.10, which
is 22.04's default. Avoid 24.04 for this project.

**Real-time.** Running an EtherCAT master or a 1 kHz control loop on a companion board needs
a kernel built with `PREEMPT_RT`, one isolated core (`isolcpus=` on the kernel command line)
and the `performance` governor. Stock images are not real-time. Check with
`uname -v | grep -i preempt`.

**Flashing a companion board.** Images are written to a microSD card with any imaging tool,
or to eMMC over USB with the board in "MaskROM" mode using Rockchip's `rkdeveloptool`. Follow
your board maker's instructions; the button sequence differs per board.

## 13. Power

- Typical draw: about 3 W idle, 8-12 W with all cores and the NPU busy, more with USB devices
  and an NVMe drive attached. These are typical figures, not measurements.
- Most boards take 5 V at 4 A or more over USB-C, or 12 V on a barrel jack. Some accept
  9-20 V through USB-C Power Delivery. Check before connecting to the robot's 12 V or 24 V
  output; a 5 V board needs a DC-DC converter rated for at least 5 A.
- An undersized supply shows up as random resets under load, USB devices dropping out, and
  storage corruption.

## 14. Troubleshooting

| Symptom | Likely cause | What to do |
| --- | --- | --- |
| Slow, though `top` shows spare CPU | Pinned to A55 cores, or throttling | Check affinity and temperature |
| Performance drops after a few minutes | Thermal throttling | Add a heatsink and fan |
| Random resets under load | Power supply sags | Higher-current supply, shorter cable |
| NPU `init_runtime` fails | `librknnrt.so` missing or driver too old | Section 7 |
| Camera stream stutters | Software decode starved of CPU, or Wi-Fi | Use Ethernet; consider section 9 |
| Out of memory while compiling | Too many parallel jobs | `make -j2`, add swap |
| Robot unsteady while your software runs | You are loading the controller's computer | Stop; move the load to a companion board |
| `/dev/ttyUSB0` missing | `brltty` grabbed the adapter | `sudo apt remove brltty` |

## 15. Official documents

Rockchip's documents are its copyright. Obtain them from the sources below.

| Document | What it covers | Where |
| --- | --- | --- |
| RK3588 Datasheet | Electrical limits, pin list, package, feature summary | Rockchip (<https://www.rock-chips.com>) and board makers' download pages |
| RK3588 Technical Reference Manual (two parts) | Every register and peripheral, over 2,000 pages | Board makers' download pages |
| RKNN Toolkit2 user guide and API reference | NPU | <https://github.com/airockchip/rknn-toolkit2>, folder `doc/` (linked at `third_party/rknn-toolkit2`) |
| Rockchip MPP developer guide | Hardware video | <https://github.com/rockchip-linux/mpp>, folder `doc/` |
| Your board's manual, schematic and pinout | What is actually wired | The board maker (Firefly: <https://wiki.t-firefly.com>; Radxa: <https://docs.radxa.com>; Orange Pi: <http://www.orangepi.org>) |

For the robot's own board, ask AGIBOT which Firefly module it is; the matching Firefly wiki
page then gives the pinout and image notes.
