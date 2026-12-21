# OpenCV

**What it is.** The standard open-source computer vision library.

**What ORB-SLAM3 uses it for.**
- Loading and resizing images, and reading the `.yaml` settings files.
- FAST corner detection and image pyramids inside its ORB feature extractor
  (`src/ORBextractor.cc` is itself adapted from OpenCV's `orb.cpp`).
- Undistorting points and stereo rectification.

**Where.** `Thirdparty/opencv`, cloned from <https://github.com/opencv/opencv> at tag
`4.5.4`. ORB-SLAM3 does not bundle it; I added it. ORB-SLAM3 asks for
`find_package(OpenCV 4.4)`, so any 4.4 or newer 4.x works. Licence: Apache 2.0 for 4.5 and
later (earlier versions were BSD).

**Recommended: do not build it. Install the package.** Ubuntu 22.04 ships the same 4.5.4:

```bash
sudo apt install libopencv-dev
```

Use the source copy here for reading the code, or if you need a build option the package
lacks.

**Building from source, if you must.** Expect 30-90 minutes on an ARM board.

```bash
cd Thirdparty/opencv
cmake -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTS=OFF -DBUILD_PERF_TESTS=OFF \
      -DBUILD_EXAMPLES=OFF -DBUILD_LIST=core,imgproc,imgcodecs,highgui,calib3d,features2d,videoio
cmake --build build -j4
sudo cmake --install build && sudo ldconfig
```

**Common problems.**
- *Two OpenCV versions on one machine* (a source build in `/usr/local` and the `apt` one in
  `/usr`). ORB-SLAM3, DBoW2 and, on a ROS machine, `cv_bridge` must all use the same one or
  the program crashes when images pass between them. Keep one version; on a ROS 2 Humble
  machine keep the `apt` 4.5.4.
- *`OpenCV > 4.4 not found`*: an older OpenCV 3 or 4.2 is installed. Install 4.4 or newer,
  or point CMake at it with `-DOpenCV_DIR=...`.
- *Reading the robot's camera stream*: the `videoio` module needs FFmpeg or GStreamer
  support to open `rtsp://` addresses. The `apt` package has it.

**Learn more.** <https://docs.opencv.org/4.5.4/>, especially the camera calibration
tutorial, which you need before running ORB-SLAM3 on your own camera.
