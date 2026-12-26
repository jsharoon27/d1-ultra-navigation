# ORB-SLAM3 third-party libraries: index and build order

ORB-SLAM3 (cloned at commit `4452a3c`, v1.0) depends on ten outside pieces. Three ship inside
the repository, three are separate libraries I cloned next to them, and four come from the
operating system.

| Library | Used for | Where it is | Version here | Guide |
| --- | --- | --- | --- | --- |
| DBoW2 | Recognising places seen before | `Thirdparty/DBoW2` (bundled, modified) | bundled | [DBoW2.md](DBoW2.md) |
| g2o | Optimising the map and trajectory | `Thirdparty/g2o` (bundled, modified) | bundled | [g2o.md](g2o.md) |
| Sophus | Rotation and pose maths | `Thirdparty/Sophus` (bundled, modified) | bundled | [Sophus.md](Sophus.md) |
| Pangolin | The 3D viewer window | `Thirdparty/Pangolin` (added) | v0.8 | [Pangolin.md](Pangolin.md) |
| OpenCV | Reading images, finding features | `Thirdparty/opencv` (added) | 4.5.4 | [OpenCV.md](OpenCV.md) |
| Eigen | Matrix maths under everything | `Thirdparty/eigen` (added) | 3.4.0 | [Eigen.md](Eigen.md) |
| Boost.Serialization, OpenSSL, librealsense2, ROS | Saving maps, checksums, RealSense cameras, ROS 1 examples | operating system packages (not cloned) | from `apt` | [system-libraries.md](system-libraries.md) |

The added libraries are shallow clones at fixed release tags. The versions match what
Ubuntu 22.04 installs from `apt` (OpenCV 4.5.4, Eigen 3.4.0), so the source here and the
packaged binaries behave the same.

**Status: everything is downloaded and verified complete. Nothing has been compiled; this
machine is Windows and ORB-SLAM3 builds on Linux. The build steps below are the standard
ones for Ubuntu 22.04 and are untested here.**

## Shortest route to a working build (Ubuntu 22.04, x86 or ARM)

Use the packaged OpenCV, Eigen and system libraries, and build only Pangolin and ORB-SLAM3.
This avoids an hour-long OpenCV build.

```bash
# 1. System packages
sudo apt update
sudo apt install build-essential cmake git libopencv-dev libeigen3-dev \
     libboost-serialization-dev libssl-dev libepoxy-dev libgl1-mesa-dev libglew-dev

# 2. Pangolin (from this folder's copy)
cd ORB_SLAM3/Thirdparty/Pangolin
cmake -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_EXAMPLES=OFF -DBUILD_TOOLS=OFF
cmake --build build -j4 && sudo cmake --install build && sudo ldconfig

# 3. ORB-SLAM3 needs C++14 with Pangolin 0.8; its CMake files ask for C++11
cd ../..
sed -i 's/++11/++14/g' CMakeLists.txt

# 4. Build DBoW2, g2o, Sophus and ORB-SLAM3 (the repository's own script)
chmod +x build.sh && ./build.sh
```

On a board with 8 GB of RAM or less (an RK3588 board, for example), `build.sh` can run out
of memory because it uses `make -j`. Change the `make -j` lines in `build.sh` to `make -j2`
first, and add swap if it still fails.

## Check that it works

Download one TUM RGB-D sequence (for example `fr1/xyz`) and run the monocular example:

```bash
./Examples/Monocular/mono_tum Vocabulary/ORBvoc.txt Examples/Monocular/TUM1.yaml PATH_TO/rgbd_dataset_freiburg1_xyz
```

A viewer window should open and show the camera path and map points.

## Build order and why

1. **Eigen** first: every other library is built on it.
2. **OpenCV**: DBoW2 and ORB-SLAM3 need it.
3. **Pangolin**: needs Eigen (optional) and OpenGL.
4. **DBoW2, g2o, Sophus**: built by `build.sh`.
5. **ORB-SLAM3** last.

One rule matters throughout: **build every library against the same Eigen and with the same
compiler flags.** ORB-SLAM3, DBoW2 and g2o all compile with `-march=native`. Mixing an Eigen
or flag set between them is the usual cause of crashes at start-up.

## For the AGIBOT D1 project

- The repository has **no ROS 2 interface**. `Examples_old/ROS` is ROS 1 only. Using it with
  the bridge means writing a small ROS 2 node around the `ORB_SLAM3::System` class, or
  using a community ROS 2 wrapper.
- The examples read image files from disk. Running on the robot's camera stream
  (`rtsp://<robot-ip>:8554/test`) needs a small program that feeds live frames in.
- The camera must be calibrated first, and the values put in a settings file like
  `Examples/Monocular/TUM1.yaml`. `Calibration_Tutorial.pdf` in the repository covers this.
- A single camera gives a map with no real-world scale, and tracking on a walking robot's
  compressed video will be fragile. Treat it as an experiment beside the LiDAR build, not a
  replacement for it.

## Using ORB-SLAM3 on the robot

See [docs/ORBSLAM3_CAMERA.md](../../../docs/ORBSLAM3_CAMERA.md) for building, running on the
D1 Ultra's camera, and measuring the result.
