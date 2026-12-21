# g2o

**What it is.** "General Graph Optimization": a solver for problems written as a graph,
where nodes are unknowns (camera poses, 3D points) and edges are measurements linking them.

**What ORB-SLAM3 uses it for.** All of its optimisation:
- refining each new camera pose;
- local bundle adjustment (jointly refining recent poses and nearby map points);
- correcting the whole map after a loop closure;
- combining camera and IMU measurements in the inertial modes.

**Where.** `Thirdparty/g2o`. A cut-down, modified copy of
<https://github.com/RainerKuemmerle/g2o>, BSD licensed. Keep this copy: the upstream API has
changed and will not compile with ORB-SLAM3.

**Needs.** Eigen.

**Build.** `build.sh` does it. By hand:

```bash
cd Thirdparty/g2o && mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release && make -j2
```

Result: `Thirdparty/g2o/lib/libg2o.so`, linked by that exact path.

**Common problems.**
- *Crash (segmentation fault) as soon as optimisation starts*: g2o and ORB-SLAM3 were built
  against different Eigen versions or with different flags. Both use `-march=native`; delete
  both `build` folders and rebuild them together after any Eigen change.
- *Out of memory while compiling*: use `make -j2` or `make -j1`.

**Learn more.** Kümmerle et al., "g2o: A General Framework for Graph Optimization",
ICRA 2011.
