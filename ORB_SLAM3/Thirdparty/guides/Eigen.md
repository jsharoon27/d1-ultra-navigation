# Eigen

**What it is.** A header-only C++ library for matrices, vectors and linear algebra. Nothing
is compiled or linked; programs include its headers.

**What ORB-SLAM3 uses it for.** All the numerical work: poses, 3D points, covariance
matrices, IMU integration. g2o and Sophus are built on it too.

**Where.** `Thirdparty/eigen`, cloned from <https://gitlab.com/libeigen/eigen> at tag
`3.4.0`. ORB-SLAM3 does not bundle it; I added it. ORB-SLAM3 needs 3.1.0 or newer and
Sophus needs 3.3.0 or newer. Licence: MPL2.

**Recommended: install the package.** Ubuntu 22.04 ships the same 3.4.0:

```bash
sudo apt install libeigen3-dev
```

**Installing from this copy instead.** It only copies headers:

```bash
cd Thirdparty/eigen
cmake -B build && sudo cmake --install build
```

**The one rule.** Every library in the chain (g2o, Sophus, DBoW2, Pangolin, ORB-SLAM3) must
be compiled against the **same** Eigen version with the **same** vector-instruction flags.
Eigen lays out its data differently depending on those flags, so a mismatch compiles
cleanly and then crashes at run time.

**Common problems.**
- *Segmentation fault at start-up or at the first optimisation*: an Eigen or flag mismatch.
  Make sure only one Eigen is installed (`/usr/include/eigen3` or `/usr/local/include/eigen3`,
  not both), delete every `build` folder and rebuild all of it.
- *Crashes only on one machine after copying binaries from another*: `-march=native` builds
  for the exact CPU it was compiled on. Build on the machine that will run it.

**Learn more.** <https://eigen.tuxfamily.org/dox/>, particularly the pages "Getting
started" and "Alignment issues".
