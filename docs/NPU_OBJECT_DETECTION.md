# Object detection on the NPU: guide for the AGIBOT D1 Ultra

How to recognise people and objects in the robot's camera image using the neural
accelerator (NPU) in an RK3588, with this repository's `d1_detection` package and
Rockchip's RKNN tools.

**Status: untested on hardware.** What has been checked, on a PC:

- The code that turns the model's raw output into boxes gives the same boxes, classes and
  scores as Rockchip's own reference decoder (stored in `third_party/rknn_model_zoo`), on
  random test data. This is a unit test.
- The image preparation, labels, drawing and the stand-alone test script pass unit tests
  with a stand-in for the model.

What has not been checked: anything on an NPU, on a real model file, under ROS 2 or on the
robot. Speed figures quoted from Rockchip are theirs, not measured here.

Before this guide: install the software ([INSTALL_RK3588.md](INSTALL_RK3588.md), sections 1
to 8) and get the camera publishing ([CAMERA_ROUTE.md](CAMERA_ROUTE.md), section 3).

## 1. What you get, and what you do not

| You get | You do not get |
| --- | --- |
| A list of objects in each camera image: name, confidence, box in pixels | Distance to anything. One camera cannot measure it |
| 80 everyday classes out of the box (people, chairs, bottles, dogs, ...) | Objects the model was not trained on. A cardboard box, a cable, a wall and a stair edge are invisible to it |
| Your own classes, after training a model (section 10) | Obstacle avoidance. Use the LiDAR for that ([LIDAR_NAVIGATION.md](LIDAR_NAVIGATION.md)) |
| A coarse "something is close ahead" flag for chosen classes | A safety function. Never use it as one |
| Fast inference with almost no CPU load from the network itself | Free image preparation: resizing and decoding the result still use the CPU |

## 2. How it works

```
 camera --> d1_camera --/image_raw--> d1_detector
                                         |  1. fit the image into a 640x640 square (CPU)
                                         |  2. run the network (NPU)
                                         |  3. decode boxes, drop duplicates (CPU)
                                         v
                    /detections   /object_ahead   /detections_image (optional)
```

**The parts of Rockchip's RKNN system:**

| Part | Runs on | What it is | Where it comes from |
| --- | --- | --- | --- |
| NPU driver | Board, in the kernel | Talks to the hardware | Part of the board's operating system image |
| Runtime library, `librknnrt.so` | Board | Executes `.rknn` models | Stored here: `third_party/rknn_model_zoo/3rdparty/rknpu2/Linux/aarch64/` (version 2.5.0) |
| RKNN Toolkit Lite2, `rknnlite` | Board | Python interface to the runtime | `pip install rknn-toolkit-lite2` |
| RKNN Toolkit2, `rknn` | A PC (64-bit Intel/AMD Linux) | Converts a trained model to `.rknn` | `pip install rknn-toolkit2` |
| RKNN Model Zoo | PC and board | Conversion scripts and examples | Stored here: `third_party/rknn_model_zoo` |

Toolkit2 and Toolkit Lite2 are not stored in this repository because Rockchip's licence
does not grant redistribution; `pip` fetches them from Rockchip's releases.

**Why the model must be converted.** The NPU runs only Rockchip's `.rknn` format. During
conversion the network's numbers are usually reduced from 32-bit floating point to 8-bit
integers ("quantisation", shown as INT8 or `i8`), which is what makes it fast. To do this
well the converter is shown a few sample images, the "calibration set".

**Why an ordinary YOLOv8 file will not do.** Rockchip exports YOLOv8 with the last decoding
steps cut off, because those steps quantise badly and run slowly on the NPU. The result has
a different output layout: for each of three grid sizes (80x80, 40x40 and 20x20 for a 640
input) one box tensor with 64 channels, one class-score tensor, and one score-sum tensor.
`d1_detection` decodes exactly that layout. A model exported the standard Ultralytics way
has a single combined output and gives nonsense here.

**Three NPU cores.** The RK3588's NPU has three cores. A model can be bound to one, two or
all three (`npu_cores`). Rockchip's speed table is for one core.

## 3. Versions must match

Most first-time failures are version mismatches. There are four versions:

| Version of | How to read it | Should match |
| --- | --- | --- |
| NPU driver | `sudo cat /sys/kernel/debug/rknpu/version` | New enough for the runtime (see below) |
| Runtime library | Printed when a model starts: `librknnrt version: 2.5.0 (...)`. Or `strings /usr/lib/librknnrt.so \| grep "librknnrt version"` | Toolkit Lite2 |
| Toolkit Lite2 | `pip3 show rknn-toolkit-lite2` | The runtime library |
| Toolkit2 that converted the model | `pip show rknn-toolkit2` on the PC; also printed when the model loads on the board | The runtime library |

Rules:

- Keep the runtime library, Toolkit Lite2 and Toolkit2 on the **same release**. The
  library stored here is 2.5.0, so: `pip install rknn-toolkit-lite2==2.5.0` on the board
  and `pip install rknn-toolkit2==2.5.0` on the PC. If `pip` has no 2.5.0 for your Python
  version, pick one release that all three offer and take `librknnrt.so` for that release
  from Rockchip's `rknn-toolkit2` repository.
- A model converted with a **newer** Toolkit2 than the runtime usually fails to load. A
  model from an older one usually loads, with a warning.
- The **driver** comes with the kernel. If the runtime reports that the driver is too old,
  the fix is a newer operating system image for the board, not a package. On the robot's
  own computer you cannot change it; use the runtime version that matches what AGIBOT
  installed (section 4).

I do not know the minimum driver version for runtime 2.5.0. The runtime prints both
versions when a model starts, and Rockchip's release notes state the requirement.

## 4. Set up the board

```bash
sudo cat /sys/kernel/debug/rknpu/version          # the driver; must print a version
ls -l /usr/lib/librknnrt.so 2>/dev/null           # is a runtime already installed?
```

**On a companion board** (your own RK3588 board):

```bash
cd ~/d1_ws/src/d1-ultra-navigation
sudo cp third_party/rknn_model_zoo/3rdparty/rknpu2/Linux/aarch64/librknnrt.so /usr/lib/
sudo ldconfig
pip3 install --user rknn-toolkit-lite2==2.5.0
python3 -c "from rknnlite.api import RKNNLite; print('ok')"
```

**On the robot's own computer:** if `librknnrt.so` is already there, do not overwrite it.
AGIBOT's software may use it. Read its version (section 3), install the Toolkit Lite2 of
that same version, and convert your model with the Toolkit2 of that same version. See
[ON_ROBOT_COMPUTER.md](ON_ROBOT_COMPUTER.md) before installing anything there.

`rknn-toolkit-lite2` needs `numpy`; this project also needs OpenCV for Python
(`python3-opencv`), installed in the main install guide.

## 5. Get a model

Do this on a PC with 64-bit Intel/AMD Linux (Ubuntu 22.04 is fine; Ubuntu under WSL on
Windows should work, though I have not tried it). It cannot be done on the board.

```bash
python3 -m venv ~/rknn-env && source ~/rknn-env/bin/activate
pip install rknn-toolkit2==2.5.0
git clone --depth 1 https://github.com/jsharoon27/d1-ultra-navigation.git
cd d1-ultra-navigation/third_party/rknn_model_zoo/examples/yolov8
(cd model && bash download_model.sh)              # Rockchip's ready-made yolov8n.onnx
cd python
python convert.py ../model/yolov8n.onnx rk3588 i8 ../model/yolov8n_rk3588.rknn
```

- `rk3588` is the target chip. A model converted for another chip will not run.
- `i8` quantises to 8-bit, using the 20 sample images stored in
  `third_party/rknn_model_zoo/datasets/COCO/subset`. `fp` keeps floating point: more
  accurate, much slower. Use `fp` only to test whether quantisation is hurting accuracy.
- The download comes from Rockchip's file server, at the address in `download_model.sh`.

Copy the result to the board:

```bash
scp ../model/yolov8n_rk3588.rknn <user>@<board-address>:~/models/
```

**Which size.** Rockchip's own figures for the network alone, one NPU core, 640x640, 8-bit
(from `third_party/rknn_model_zoo/README.md`):

| Model | Frames per second on RK3588 | Use |
| --- | --- | --- |
| yolov8n | 76.3 | Start here. Fast and light |
| yolov8s | 38.6 | Noticeably more accurate, still faster than the camera |
| yolov8m | 16.3 | Most accurate of the three; about the camera's frame rate |

The camera node publishes at most 15 frames per second, and this project's node adds image
preparation and decoding in Python, so real throughput will be lower than these numbers and
is capped by the camera. To get `yolov8s` or `yolov8m`, edit the file name in the address
inside `download_model.sh`; Rockchip's model list is in the Model Zoo's `README.md`.

## 6. Test the model without ROS

Prove the model and runtime work before starting any nodes. On the board:

```bash
cd ~/d1_ws/src/d1-ultra-navigation
python3 scripts/detect_image.py --model ~/models/yolov8n_rk3588.rknn \
    --image third_party/rknn_model_zoo/examples/yolov8/model/bus.jpg --out ~/bus_result.jpg
```

It prints each detection and the average time of one model call, and writes the picture
with boxes drawn. The test picture is a street scene with a bus and several people; expect
one `bus` and several `person` lines with scores well above 0.5. Copy `bus_result.jpg` to
your laptop and look at it: boxes should sit tightly on the objects.

While it runs, in another terminal:

```bash
sudo cat /sys/kernel/debug/rknpu/load             # should be above 0% during the run
```

The same script accepts the `.onnx` file on the PC (`pip install onnxruntime
opencv-python`). Use it to tell a bad model from a bad conversion: if the ONNX result is
right and the `.rknn` result is wrong, conversion or versions are at fault.

| Result | Meaning |
| --- | --- |
| Sensible boxes and names | Model, runtime and versions are good |
| "Could not load model" | Wrong file, wrong target chip, or model newer than the runtime |
| "Could not start the NPU runtime" | `librknnrt.so` missing, or driver too old |
| Hundreds of boxes, or boxes nowhere near objects | Not Rockchip's export layout, or wrong `--size` |
| Right objects, scores much lower than the ONNX run | Quantisation loss; see section 9 |

## 7. Run it under ROS 2

Detection alone, with the camera already running:

```bash
ros2 launch d1_detection detection.launch.py model_path:=$HOME/models/yolov8n_rk3588.rknn
```

Or everything for the camera route in one command:

```bash
ros2 launch d1_bringup camera_route.launch.py \
     calibration_file:=$HOME/d1_camera_calibration.yaml \
     model_path:=$HOME/models/yolov8n_rk3588.rknn
```

`model_path` must be a full path. Every 10 seconds the node logs how many frames per second
it processed and the average time of the NPU call.

| Topic | Type | Content |
| --- | --- | --- |
| `/image_raw` (input) | `sensor_msgs/Image`, `bgr8` or `rgb8` | From `d1_camera` |
| `/detections` | `vision_msgs/Detection2DArray` | One entry per object |
| `/object_ahead` | `std_msgs/Bool` | True when a watched class is large and central |
| `/detections_image` | `sensor_msgs/Image`, `bgr8` | The picture with boxes; only if `publish_debug_image` is true |

Each entry in `/detections` holds:

- `bbox.center.position.x`, `.y`: box centre in pixels of the camera image;
- `bbox.size_x`, `.size_y`: box width and height in pixels;
- `results[0].hypothesis.class_id`: the name, for example `person`;
- `results[0].hypothesis.score`: confidence from 0 to 1.

The header is copied from the image, so each result carries the time the picture was taken.

**Check it.**

```bash
ros2 topic hz /detections
ros2 topic echo /detections --once
ros2 topic echo /object_ahead
```

**See it.** Turn the picture output on in a copy of the settings file (it costs CPU; turn
it off again afterwards):

```bash
cp ~/d1_ws/src/d1-ultra-navigation/d1_detection/config/d1_detection.yaml ~/my_detection.yaml
sed -i 's/publish_debug_image: false/publish_debug_image: true/' ~/my_detection.yaml
ros2 launch d1_detection detection.launch.py config:=$HOME/my_detection.yaml \
     model_path:=$HOME/models/yolov8n_rk3588.rknn
```

Then, on a laptop on the same ROS 2 network (`sudo apt install ros-humble-rqt-image-view`):

```bash
ros2 run rqt_image_view rqt_image_view /detections_image
```

Uncompressed pictures over Wi-Fi are heavy (about 0.7 MB each at 640x360). Expect a low
frame rate in the viewer; that is the network, not the detector.

## 8. Settings

In `d1_detection/config/d1_detection.yaml`:

| Setting | Default | Meaning | Change it when |
| --- | --- | --- | --- |
| `model_path` | none | The `.rknn` file | Always set |
| `input_size` | 640 | The square size the model was exported with | Only if you exported another size |
| `confidence` | 0.35 | Drop detections below this score | Raise (0.5) against false alarms; lower (0.25) if objects are missed |
| `iou` | 0.45 | How much two boxes of one class may overlap before the weaker is dropped | Lower if one object gets two boxes; raise if neighbours in a crowd merge |
| `npu_cores` | `0_1_2` | NPU cores to use: `auto`, `0`, `1`, `2`, `0_1`, `0_1_2` | Use `0` to leave cores free for a second model |
| `labels_file` | empty | Text file of class names, one per line, in the model's order | Needed for your own model. Empty means the 80 standard names |
| `watch_classes` | `["person"]` | Classes that can raise `/object_ahead` | Add names from the class list |
| `ahead_min_height` | 0.45 | A watched box at least this tall, as a fraction of image height, counts as close | Tune by standing at the distance you care about and reading the box height |
| `publish_debug_image` | false | Also publish the picture with boxes | For checking only |

The node skips frames while it is busy, so a slow model lowers the output rate instead of
building a backlog.

## 9. Getting good results

**Camera view.** The robot's camera sits low and looks forward. The standard model was
trained mostly on pictures taken at human eye height, so expect it to do worse on people
seen from knee height at close range (legs only) than the test picture suggests. A model
trained on pictures from the robot itself fixes this (section 10).

**Motion blur.** A walking robot shakes the camera. Detection is best while standing or
walking slowly, and in good light, which shortens the exposure.

**Confidence.** Watch `/detections_image` in your real space for a few minutes. Note the
scores of true and false detections and set `confidence` between them.

**Quantisation loss.** Convert the same model twice, with `i8` and with `fp`, and run
`detect_image.py` on the same pictures. If `fp` is clearly better:

- give the converter better calibration pictures: 50 to 200 images from the robot's own
  camera, in the lighting you will use, listed one path per line in a text file, and set
  `DATASET_PATH` at the top of `convert.py` to that file;
- Toolkit2 also offers mixed precision, where the worst layers stay floating point. That is
  described in Rockchip's user guide in their `rknn-toolkit2` repository; I have not used it.

**`/object_ahead`.** It is true when a watched class has a box overlapping the middle half
of the image and at least `ahead_min_height` tall. Size in the picture is only loosely
related to distance: a child close up and an adult further away look the same. Treat it as
a hint for behaviour (slow down, look, announce), not for safety.

**Using the results in your own node.** A minimal listener:

```python
import rclpy
from rclpy.node import Node
from vision_msgs.msg import Detection2DArray


class PeopleCounter(Node):
    def __init__(self):
        super().__init__("people_counter")
        self.create_subscription(Detection2DArray, "detections", self.on_detections, 10)

    def on_detections(self, msg):
        people = [d for d in msg.detections
                  if d.results and d.results[0].hypothesis.class_id == "person"]
        if people:
            widest = max(people, key=lambda d: d.bbox.size_x)
            self.get_logger().info("%d people; largest box centred at x=%.0f px" % (
                len(people), widest.bbox.center.position.x))


rclpy.init()
rclpy.spin(PeopleCounter())
```

I have not run this listener. To turn a pixel position into a direction, use the camera
calibration: the angle to the left or right of straight ahead is
`atan((x - cx) / fx)`, with `cx` and `fx` from the calibration file
([CAMERA_CALIBRATION.md](CAMERA_CALIBRATION.md)).

## 10. Your own classes

To detect things the standard model does not know (a charging dock, a door handle, a
specific tool), train a model. Training needs a PC with an NVIDIA graphics card, or a
rented cloud GPU; it cannot be done on the RK3588.

1. **Collect pictures** from the robot's camera, in the places and lighting it will work
   in. A few hundred per class is a reasonable start; more variety beats more copies.
   Record with `ros2 bag record /image_raw` and extract frames, or save frames directly
   (`sudo apt install ros-humble-image-view`):

```bash
ros2 run image_view image_saver --ros-args -r image:=/image_raw -p filename_format:="img_%04d.jpg"
```

2. **Label them**: draw a box round every object and name it, in a labelling tool that
   exports "YOLO format" (CVAT, Label Studio and labelImg all do). You get one `.txt` file
   per picture and a `data.yaml` listing the class names in order. Keep about one picture
   in five aside for validation.
3. **Train** with Rockchip's fork of Ultralytics YOLOv8, stored at
   `third_party/libs/ultralytics_yolov8`, on the GPU PC:

```bash
cd third_party/libs/ultralytics_yolov8
pip install -e .
yolo detect train data=/path/to/data.yaml model=yolov8n.pt imgsz=640 epochs=100
```

   The result is a file named `best.pt` under `runs/detect/`. These are the standard
   Ultralytics commands from memory; that project's own documentation is the reference.
4. **Export in Rockchip's layout.** In `ultralytics/cfg/default.yaml`, set `model:` to the
   path of your `best.pt`, then, as that fork's `RKOPT_README.md` says:

```bash
export PYTHONPATH=./
python ./ultralytics/engine/exporter.py           # writes best.onnx beside best.pt
```

5. **Convert** as in section 5, with your own calibration list (section 9):

```bash
cd ../../rknn_model_zoo/examples/yolov8/python
python convert.py /path/to/best.onnx rk3588 i8 /path/to/my_model_rk3588.rknn
```

6. **Write the labels file**: the class names, one per line, in the same order as
   `data.yaml`. Then check with the stand-alone script and run the node:

```bash
python3 scripts/detect_image.py --model my_model_rk3588.rknn --labels my_labels.txt \
    --image sample.jpg --out result.jpg
```

   and set `labels_file`, `model_path` and `watch_classes` in your copy of the settings file.

The node reads the number of classes from the model itself, so any class count works.

**Licence.** Ultralytics YOLOv8, including Rockchip's fork, is under AGPL-3.0, and
Ultralytics sells separate licences for commercial use. Read their terms before using a
model trained with it in a product. The standard model's 80 classes come from the COCO
dataset, which has its own terms for its images.

## 11. Speed, load and heat

- **Measure** with the node's 10-second log line and `ros2 topic hz /detections`.
- **NPU load:** `sudo cat /sys/kernel/debug/rknpu/load` shows each core. 0% while the node
  runs means the model is not on the NPU.
- **CPU load:** the network costs almost none. Resizing the picture, decoding about 8400
  candidate boxes in Python, and receiving uncompressed images each cost some. If the CPU
  is the limit, lower the camera's `max_fps` rather than the model size.
- **What caps the rate:** the camera node (15 frames per second by default), then CPU-side
  work, then the model. With `yolov8n` the model is not the bottleneck.
- **Heat:** the NPU adds to the chip's temperature. Check as in
  [RK3588_MANUAL.md](RK3588_MANUAL.md), section 6. A heatsink is required; a fan helps.
- **Memory:** a `yolov8n` model file is a few megabytes; allow a few hundred megabytes for
  the node with its libraries.
- **On the robot's own computer:** run the node through the wrapper in
  [ON_ROBOT_COMPUTER.md](ON_ROBOT_COMPUTER.md), section 9, which keeps it off the motion
  controller's CPU cores. I do not know whether AGIBOT's own software uses the NPU; check
  the load readout before starting, and if it is not zero, bind this node to one core with
  `npu_cores`.

## 12. Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `No module named rknnlite` | Toolkit Lite2 not installed for this Python | Section 4. ROS 2 Humble uses the system Python 3.10, so install with `pip3 install --user`, not inside a virtual environment |
| "Set the model_path parameter" | No model given | Pass `model_path:=` with a full path |
| "Could not load model" | Wrong path, wrong chip, or version mismatch | Section 3; reconvert for `rk3588` |
| "Could not start the NPU runtime" | `librknnrt.so` missing, or driver too old | Section 4; read the runtime's own message |
| Version warning at start, results fine | Small mismatch between toolkit and runtime | Harmless; align versions when convenient |
| Nonsense boxes | Standard Ultralytics export, or wrong `input_size` | Use Rockchip's export (sections 5 and 10) |
| "Unexpected number of model outputs" | Not a detection model in Rockchip's layout (for example a pose or segmentation model) | Use a detection model |
| Names are wrong but boxes are right | Custom model with the standard names | Set `labels_file` |
| "watch_classes not in the model's class list" | A watched name is not in the labels | Fix the spelling or the labels file |
| No `/detections` at all | No `/image_raw`, or its encoding is not `bgr8`/`rgb8` | `ros2 topic hz /image_raw`; check the camera node |
| Low frame rate, NPU load low | CPU-side work or the camera is the limit | Section 11 |
| NPU load 0% | Model not on the NPU | Check the start-up messages for errors |
| Good on the test picture, poor on the robot | Low viewpoint, blur, lighting | Section 9; train on the robot's own pictures |
| Scores much lower than on the PC | Quantisation loss | Section 9 |
| `/object_ahead` flickers | Box height near the threshold | Adjust `ahead_min_height`, or smooth it in your own node over a few frames |

## 13. Checklist

- [ ] Driver version reads; runtime library installed (or AGIBOT's left in place)
- [ ] Runtime, Toolkit Lite2 and Toolkit2 on the same release
- [ ] Model converted for `rk3588` from Rockchip's export layout
- [ ] `detect_image.py` finds the bus and the people; NPU load above 0%
- [ ] Node starts; `/detections` publishes; the 10-second log shows a sensible rate
- [ ] Boxes checked by eye on `/detections_image`, then the picture output turned off
- [ ] `confidence` set from real observations in your space
- [ ] Nobody is relying on `/object_ahead` for safety

## References

- Rockchip's YOLOv8 example: `third_party/rknn_model_zoo/examples/yolov8/README.md`
- Rockchip's model list and speed table: `third_party/rknn_model_zoo/README.md`
- Rockchip's export changes: `third_party/libs/ultralytics_yolov8/RKOPT_README.md`
- RKNN Toolkit2 and its user guides: <https://github.com/airockchip/rknn-toolkit2>
- Short notes on these projects: [third_party/rknn.md](third_party/rknn.md)
- The chip and its NPU: [RK3588_MANUAL.md](RK3588_MANUAL.md)
