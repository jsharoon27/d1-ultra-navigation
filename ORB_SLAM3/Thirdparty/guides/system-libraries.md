# Libraries taken from the operating system

These are linked by ORB-SLAM3 but are large, standard system components. Cloning their
sources adds nothing, so they are installed as packages.

## Boost.Serialization (required)

**Used for.** Saving a map to a file and loading it again (the "Atlas" save/load feature).
Linked as `-lboost_serialization` in `CMakeLists.txt`.

```bash
sudo apt install libboost-serialization-dev
```

*Problem:* a saved map only loads with the same Boost version and the same ORB-SLAM3 build
that wrote it. Do not expect map files to move between machines with different versions.

## OpenSSL, libcrypto (required)

**Used for.** An MD5 checksum of the vocabulary file, stored with saved maps so a map is not
loaded with the wrong vocabulary. Linked as `-lcrypto`.

```bash
sudo apt install libssl-dev
```

*Problem:* on OpenSSL 3 (Ubuntu 22.04) the build prints deprecation warnings about MD5
functions. They are warnings only.

## librealsense2 (optional)

**Used for.** Only the example programs for Intel RealSense cameras (D435i, T265).
`CMakeLists.txt` calls `find_package(realsense2)` without `REQUIRED`: if the library is
absent those examples are skipped and everything else builds.

Not needed for the AGIBOT D1's built-in camera. Install it from Intel's instructions at
<https://github.com/IntelRealSense/librealsense> only if you add a RealSense camera.

## ROS (optional, ROS 1 only)

**Used for.** The example nodes in `Examples_old/ROS`, built separately with
`build_ros.sh`. They use the old ROS 1 build system and the packages `roscpp`, `tf`,
`sensor_msgs`, `image_transport` and `cv_bridge`.

These do **not** work with ROS 2 Humble, which the D1 bridge uses. For ROS 2 you need a
separate wrapper node around the `ORB_SLAM3::System` class.

## Python (optional)

**Used for.** The trajectory evaluation scripts in `evaluation/` and the calibration
helpers in `Examples/Calibration/python_scripts`. They need `numpy` and `matplotlib`. Not
needed to build or run ORB-SLAM3.
