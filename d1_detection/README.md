# d1_detection

Runs a YOLOv8 model on the RK3588 NPU and publishes `detections` and a coarse `object_ahead` flag.

Full guide: [docs/NPU_OBJECT_DETECTION.md](../docs/NPU_OBJECT_DETECTION.md). To test a model
without ROS, use `scripts/detect_image.py`. Settings are in `config/` with comments.

**Status: not yet run under ROS 2, on an NPU or on the robot.** A unit test checks the box
decoder against Rockchip's reference decoder stored in `third_party/rknn_model_zoo`.
