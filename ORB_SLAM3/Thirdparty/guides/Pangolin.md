# Pangolin

**What it is.** A lightweight library for OpenGL windows, 3D views and simple on-screen
controls.

**What ORB-SLAM3 uses it for.** Only the viewer: the window showing the camera path, map
points and the current image. The SLAM itself does not depend on it at run time, but the
build does (`find_package(Pangolin REQUIRED)`).

**Where.** `Thirdparty/Pangolin`, cloned from <https://github.com/stevenlovegrove/Pangolin>
at tag `v0.8`. MIT licensed. ORB-SLAM3 does not bundle it; I added it.

**Needs.** OpenGL development files, libepoxy, and a C++17 compiler. Its own script lists
the packages:

```bash
cd Thirdparty/Pangolin
./scripts/install_prerequisites.sh recommended
```

**Build and install.**

```bash
cmake -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_EXAMPLES=OFF -DBUILD_TOOLS=OFF
cmake --build build -j4
sudo cmake --install build && sudo ldconfig
```

**Required change in ORB-SLAM3.** Pangolin 0.8's headers need C++14 or newer, and
ORB-SLAM3's CMake files ask for C++11. In the ORB-SLAM3 folder:

```bash
sed -i 's/++11/++14/g' CMakeLists.txt
```

**Common problems.**
- *`libpango_*.so: cannot open shared object file`* when running: run `sudo ldconfig`.
- *Compile errors inside Pangolin headers* while building ORB-SLAM3: the C++14 change above
  was not applied.
- *No display* (a board with no monitor, or over SSH): the viewer cannot open. The examples
  create the system with the viewer on; in your own program pass `false` as the fourth
  argument (`bUseViewer`) of `ORB_SLAM3::System(...)` to run without it.
- *Slow or blank viewer on an RK3588 board*: its Mali GPU depends on the image's OpenGL
  driver. Running without the viewer avoids the issue.

**Learn more.** The upstream README and its `examples/` folder.
