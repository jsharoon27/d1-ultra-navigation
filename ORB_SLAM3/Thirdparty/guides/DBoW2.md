# DBoW2

**What it is.** A "bag of words" library for images. It turns the visual features in an
image into a short signature, so two images of the same place get similar signatures.

**What ORB-SLAM3 uses it for.**
- Loop closing: noticing the camera has returned to a place already mapped.
- Relocalisation: finding where the camera is after tracking is lost.
- Speeding up feature matching between frames.

**Where.** `Thirdparty/DBoW2`. It is a cut-down, modified copy of
<https://github.com/dorian3d/DBoW2> plus parts of DLib (`DUtils`), BSD licensed. Do not
replace it with the upstream version; ORB-SLAM3 relies on the modifications.

**Needs.** OpenCV (looks for version 4, then 3).

**Build.** `build.sh` does it. By hand:

```bash
cd Thirdparty/DBoW2 && mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release && make -j2
```

Result: `Thirdparty/DBoW2/lib/libDBoW2.so`, which ORB-SLAM3 links by that exact path.

**The vocabulary file.** DBoW2 needs a pre-trained vocabulary. It ships compressed as
`Vocabulary/ORBvoc.txt.tar.gz` (about 40 MB); `build.sh` unpacks it to `ORBvoc.txt` (about
145 MB). Loading it takes several seconds at every start; that pause is normal.

**Common problems.**
- *"Wrong path to vocabulary"* at start-up: the file was not unpacked. Run
  `tar -xf ORBvoc.txt.tar.gz` in `Vocabulary/`.
- *OpenCV not found*: install `libopencv-dev`, or pass `-DOpenCV_DIR=...` to `cmake`.

**Learn more.** Gálvez-López and Tardós, "Bags of Binary Words for Fast Place Recognition
in Image Sequences", IEEE Transactions on Robotics, 2012.
