# RKNN Toolkit2 and RKNN Model Zoo

**Sources.** <https://github.com/airockchip/rknn-toolkit2> at `third_party/rknn-toolkit2`,
and <https://github.com/airockchip/rknn_model_zoo> at `third_party/rknn_model_zoo`. See each
repository's LICENSE.

**Full guide for this project:** [../NPU_OBJECT_DETECTION.md](../NPU_OBJECT_DETECTION.md).

**What they are.** Rockchip's tools for running neural networks on the NPU in chips such as
the RK3588 (three cores, about 6 TOPS in total).
- **RKNN Toolkit2** runs on a PC and converts a trained model (ONNX and others) to the
  `.rknn` format, usually with 8-bit quantisation.
- **RKNN Toolkit Lite2** and the **runtime library** (`librknnrt.so`) run on the board and
  execute `.rknn` models.
- **Model Zoo** has ready conversion scripts and example code for common models, including
  YOLOv8.

**What this repository uses.** `d1_detection` runs a YOLOv8 `.rknn` model through
`rknn_toolkit_lite2` and decodes the output format the Model Zoo's YOLOv8 export produces.

## Step 1, on a PC (x86-64 Linux): convert the model

```bash
pip install rknn-toolkit2
cd third_party/rknn_model_zoo/examples/yolov8/model && bash download_model.sh
cd ../python && python convert.py ../model/yolov8n.onnx rk3588
# result: ../model/yolov8.rknn  -> copy it to the board
```

Use the ONNX file from the Model Zoo's download script. A YOLOv8 model exported the ordinary
Ultralytics way has a different output layout and will not decode correctly.

## Step 2, on the board: install the runtime

```bash
pip install rknn-toolkit-lite2
sudo cp third_party/rknn_model_zoo/3rdparty/rknpu2/Linux/aarch64/librknnrt.so /usr/lib/   # stored in this repository
sudo cat /sys/kernel/debug/rknpu/version      # the kernel's NPU driver
```

Then run `d1_detection` with `model_path:=/path/to/yolov8.rknn`.

**Common problems.**
- *Version mismatch errors when loading the model*: the Toolkit2 version that converted the
  model and the runtime on the board should be the same release. Take both from the same
  commit of `rknn-toolkit2`.
- *`init_runtime` fails*: `librknnrt.so` is missing, or the kernel's NPU driver is too old
  for the runtime. Updating the driver means updating the board's kernel image.
- *Detections are nonsense*: the model was not exported with the Model Zoo's layout, or
  `input_size` does not match the size it was converted with.
- *Slow*: check `sudo cat /sys/kernel/debug/rknpu/load`. If it stays at 0% the model is
  running on the CPU.

**Expectation.** YOLOv8n at 640x640 on an RK3588 NPU typically runs at tens of frames per
second, far faster than the 15 the camera node publishes. Not measured here.

**What is and is not stored in this repository.** The RKNN Model Zoo is copied in at
`third_party/rknn_model_zoo`, including the NPU runtime library and headers under its
`3rdparty/rknpu2`. RKNN Toolkit2 itself (the converter, the `rknn-toolkit-lite2` Python
package and Rockchip's PDF guides) is only linked: its licence does not grant the right to
redistribute it. Get it with `pip` as above, or
`git submodule update --init --depth 1 third_party/rknn-toolkit2`.
