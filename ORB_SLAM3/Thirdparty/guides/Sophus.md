# Sophus

**What it is.** A small maths library for rotations and rigid-body poses (Lie groups SO(3),
SE(3), Sim(3)), built on Eigen. It is header-only: there is nothing to link.

**What ORB-SLAM3 uses it for.** Representing camera poses and the transforms between
frames, and the similarity transforms used when closing loops with a single camera.

**Where.** `Thirdparty/Sophus`. A modified copy of <https://github.com/strasdat/Sophus>, MIT
licensed.

**Needs.** Eigen 3.3 or newer.

**Build.** `build.sh` configures and builds it, but that only compiles Sophus's own tests
and examples. ORB-SLAM3 just includes the headers. By hand, skipping the tests:

```bash
cd Thirdparty/Sophus && mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTS=OFF -DBUILD_EXAMPLES=OFF && make
```

**Common problems.**
- *The Sophus step of `build.sh` fails with warnings reported as errors.* Its CMake file
  sets `-Werror`, and newer compilers raise warnings the code predates. Either build with the
  two `OFF` options above, or remove `-Werror` from `Thirdparty/Sophus/CMakeLists.txt`.
  ORB-SLAM3 itself is unaffected because it only uses the headers.

**Learn more.** The upstream README, and Solà et al., "A micro Lie theory for state
estimation in robotics", 2018, for the maths.
