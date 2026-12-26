#!/usr/bin/env bash
# Build the libraries that are stored in this repository, from the copies in this repository,
# into third_party/_install. Nothing is downloaded.
#
#   scripts/build_third_party.sh                 # the "core" set (see below)
#   scripts/build_third_party.sh ceres g2o       # only these, in the order given
#   scripts/build_third_party.sh all             # everything, including OpenCV (about an hour on an RK3588)
#   JOBS=2 scripts/build_third_party.sh orbslam3 # limit parallel jobs on an 8 GB board
#
# Sets:
#   core      eigen gflags glog ceres yaml-cpp nlohmann-json xtl xsimd xtensor
#   slam      opencv pangolin g2o fbow orbslam3 stella_vslam
#   nav       behaviortree ompl apriltag
#
# Still needed from the operating system (not stored here): a C++ compiler, CMake 3.16+,
# and for some targets:
#   pangolin      libgl1-mesa-dev libglew-dev libepoxy-dev
#   g2o           libsuitesparse-dev
#   orbslam3      libboost-serialization-dev libssl-dev
#   stella_vslam  libsqlite3-dev
#   ompl          libboost-all-dev
#   opencv        libgtk-3-dev libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev (for windows and RTSP)
#
# To use the result from another CMake project:
#   cmake -DCMAKE_PREFIX_PATH=<repo>/third_party/_install ...
#   export LD_LIBRARY_PATH=<repo>/third_party/_install/lib:$LD_LIBRARY_PATH
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PREFIX="${PREFIX:-$ROOT/third_party/_install}"
BUILD="${BUILD:-$ROOT/third_party/_build}"
JOBS="${JOBS:-2}"
LIBS="$ROOT/third_party/libs"
ORB="$ROOT/ORB_SLAM3"

cm() {  # cm <name> <source dir> [cmake options...]
  local name="$1" src="$2"; shift 2
  echo "=== $name"
  cmake -S "$src" -B "$BUILD/$name" -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX="$PREFIX" -DCMAKE_PREFIX_PATH="$PREFIX" "$@"
  cmake --build "$BUILD/$name" -j"$JOBS"
  cmake --install "$BUILD/$name"
}

build_one() {
  case "$1" in
    eigen)         cm eigen "$ORB/Thirdparty/eigen" -DBUILD_TESTING=OFF -DEIGEN_BUILD_DOC=OFF ;;
    gflags)        cm gflags "$LIBS/gflags" -DBUILD_SHARED_LIBS=ON -DBUILD_TESTING=OFF ;;
    glog)          cm glog "$LIBS/glog" -DBUILD_SHARED_LIBS=ON -DBUILD_TESTING=OFF -DWITH_GTEST=OFF -DWITH_UNWIND=OFF ;;
    ceres)         cm ceres "$LIBS/ceres-solver" -DBUILD_SHARED_LIBS=ON -DBUILD_TESTING=OFF -DBUILD_EXAMPLES=OFF \
                      -DBUILD_BENCHMARKS=OFF -DSUITESPARSE=OFF -DCXSPARSE=OFF -DLAPACK=OFF -DEIGENSPARSE=ON ;;
    yaml-cpp)      cm yaml-cpp "$LIBS/yaml-cpp" -DYAML_BUILD_SHARED_LIBS=ON -DYAML_CPP_BUILD_TESTS=OFF -DYAML_CPP_BUILD_TOOLS=OFF ;;
    nlohmann-json) cm nlohmann-json "$LIBS/nlohmann-json" -DJSON_BuildTests=OFF ;;
    xtl)           cm xtl "$LIBS/xtl" ;;
    xsimd)         cm xsimd "$LIBS/xsimd" ;;
    xtensor)       cm xtensor "$LIBS/xtensor" ;;
    opencv)        cm opencv "$ORB/Thirdparty/opencv" -DBUILD_TESTS=OFF -DBUILD_PERF_TESTS=OFF -DBUILD_EXAMPLES=OFF \
                      -DBUILD_opencv_python2=OFF -DBUILD_opencv_python3=OFF -DBUILD_JAVA=OFF -DWITH_GSTREAMER=ON \
                      -DBUILD_LIST=core,imgproc,imgcodecs,highgui,videoio,video,calib3d,features2d,flann ;;
    pangolin)      cm pangolin "$ORB/Thirdparty/Pangolin" -DBUILD_EXAMPLES=OFF -DBUILD_TOOLS=OFF -DBUILD_PANGOLIN_PYTHON=OFF ;;
    g2o)           cm g2o "$LIBS/g2o" -DBUILD_SHARED_LIBS=ON -DG2O_USE_OPENGL=OFF -DG2O_BUILD_APPS=OFF \
                      -DG2O_BUILD_EXAMPLES=OFF -DG2O_USE_CSPARSE=ON -DG2O_USE_CHOLMOD=OFF ;;
    fbow)          cm fbow "$ROOT/third_party/stella_vslam/3rd/FBoW" -DBUILD_UTILS=OFF -DBUILD_TESTS=OFF ;;
    behaviortree)  cm behaviortree "$LIBS/BehaviorTree.CPP" -DBUILD_EXAMPLES=OFF -DBUILD_UNIT_TESTS=OFF -DBUILD_TOOLS=OFF ;;
    ompl)          cm ompl "$LIBS/ompl" -DOMPL_BUILD_DEMOS=OFF -DOMPL_BUILD_TESTS=OFF -DOMPL_BUILD_PYBINDINGS=OFF \
                      -DOMPL_REGISTRATION=OFF ;;
    apriltag)      cm apriltag "$ROOT/third_party/apriltag" -DBUILD_EXAMPLES=OFF -DBUILD_PYTHON_WRAPPER=OFF ;;
    stella_vslam)  cm stella_vslam "$ROOT/third_party/stella_vslam" -DBUILD_TESTS=OFF ;;
    orbslam3)
      # ORB-SLAM3 builds in its own folder and is used from there (d1_orbslam3 expects ORB_SLAM3/lib).
      for sub in DBoW2 g2o Sophus; do
        echo "=== ORB_SLAM3/Thirdparty/$sub"
        cmake -S "$ORB/Thirdparty/$sub" -B "$ORB/Thirdparty/$sub/build" -DCMAKE_BUILD_TYPE=Release \
              -DCMAKE_PREFIX_PATH="$PREFIX" -DBUILD_TESTS=OFF -DBUILD_EXAMPLES=OFF
        cmake --build "$ORB/Thirdparty/$sub/build" -j"$JOBS"
      done
      [ -f "$ORB/Vocabulary/ORBvoc.txt" ] || tar -xf "$ORB/Vocabulary/ORBvoc.txt.tar.gz" -C "$ORB/Vocabulary"
      echo "=== ORB_SLAM3"
      cmake -S "$ORB" -B "$ORB/build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="$PREFIX"
      cmake --build "$ORB/build" -j"$JOBS"
      ;;
    *) echo "unknown target: $1" >&2; exit 2 ;;
  esac
}

CORE="eigen gflags glog ceres yaml-cpp nlohmann-json xtl xsimd xtensor"
SLAM="opencv pangolin g2o fbow orbslam3 stella_vslam"
NAV="behaviortree ompl apriltag"

targets=("$@")
[ ${#targets[@]} -eq 0 ] && targets=(core)
mkdir -p "$PREFIX" "$BUILD"
for t in "${targets[@]}"; do
  case "$t" in
    core) for x in $CORE; do build_one "$x"; done ;;
    slam) for x in $SLAM; do build_one "$x"; done ;;
    nav)  for x in $NAV; do build_one "$x"; done ;;
    all)  for x in $CORE $SLAM $NAV; do build_one "$x"; done ;;
    *)    build_one "$t" ;;
  esac
done
echo "Done. Installed under $PREFIX"
