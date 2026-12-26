# AGIBOT D1 SDK

**Source.** <https://github.com/AgibotTech/agibot_D1_Edu-Ultra>, linked at
`third_party/agibot_sdk`. BSD-3-Clause.

**What it is.** AGIBOT's official library for the D1 Edu, D1 Ultra (`ZSL-1`), D1 Ultra-W
(`ZSL-1w`) and D1 Max (`ZSM-1w`). It ships as pre-built libraries for x86-64 and ARM64, with
C++ headers and a Python 3.10 module. The source of the library itself is not published.

**What this repository uses.** `d1_bridge` loads `lib/zsl-1/<arch>/mc_sdk_zsl_1_py` and uses
the high-level class: `initRobot`, `standUp`, `lieDown`, `passive`, `move`, and the state
getters (`getQuaternion`, `getBodyGyro`, `getBodyAcc`, `getPosition`, `getBodyVelocity`,
joint angles / speeds / torques, `getBatteryPower`, `getCurrentCtrlmode`).

**Set-up.** Point the bridge at it with the `sdk_lib_path` parameter:

```bash
# the SDK is already in this repository at third_party/agibot_sdk
# then in d1_bridge.yaml:  sdk_lib_path: "<repo>/third_party/agibot_sdk/lib"
```

Requirements: Ubuntu 22.04, Python 3.10, Boost 1.74 (`libboost-all-dev`), Eigen3.

**On the robot.** Two settings must match your computer's address, both described in the
SDK's `docs/deploy.md`: `target_ip` in `/opt/export/config/sdk_config.yaml`, and
`SDK_CLIENT_IP` when not using the robot's Wi-Fi. Reboot after changing them.

**Read these SDK documents first.**
- `docs/deploy.md`: network and robot-side configuration.
- `docs/faq.md`: the safety-relevant behaviour (3-second watchdog, remote disabled under SDK
  control, no low-battery protection).
- `docs/api_zsl-1.md`: every function, its ranges and return codes.
- `docs/architecture.md`: the state machine. Commands sent in the wrong state can make the
  robot fall.
- `docs/video.md`: the camera stream.

**Common problems.**
- *`connect time out`*: `target_ip` on the robot does not match your computer.
- *Program hangs in `initRobot`*: wrong Boost version; the SDK needs 1.74.
- *Python cannot import the module*: Python is not 3.10, or the `lib/zsl-1/<arch>` folder is
  not on the path.
- *Remote stops working after setting `SDK_CLIENT_IP`*: see "运控绑定IP失败" in the FAQ.
