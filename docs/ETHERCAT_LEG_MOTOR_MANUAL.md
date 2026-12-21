# Leg motor control and EtherCAT manual for the AGIBOT D1 Ultra project

Two things in one document: how the D1's leg motors can actually be controlled today, and a
working reference for the EtherCAT protocol and its motor-drive profile (CiA 402).

**What this is and is not.** This is an original manual written for this project. It is not
the EtherCAT specification, which belongs to the EtherCAT Technology Group (ETG) and the IEC
and is not reproduced here; section 15 lists the official documents and where to get them.

## 1. Read this first: what is known about the D1's motor bus

- **AGIBOT does not publish how the D1's leg motors are wired or what protocol they use.**
  I found no document confirming EtherCAT, CAN or anything else for the D1.
- AGIBOT's open-source X1 humanoid uses an EtherCAT master in the main controller, with
  interface boards that convert to CAN-FD for the joint actuators. The D1 may be built
  the same way, but that is an inference, not a documented fact.
- **The only supported way to command the D1's leg motors is the SDK's low-level
  interface**, which talks to AGIBOT's motion controller over the network. The controller
  talks to the motors. Part A covers this.
- Connecting your own EtherCAT master or CAN adapter to the robot's internal bus is not
  supported, would compete with the motion controller for the motors, and can damage the
  actuators or hurt someone. Do not do it without AGIBOT's documentation and agreement.

So: **Part A is what you can use on the D1 now. Part B is general EtherCAT knowledge**, for
understanding how robots of this kind are built, for talking to AGIBOT, and for building
your own actuator rig on a companion board.

# Part A: Controlling the D1's leg motors through the SDK

## 2. The joints

Twelve motors, three per leg.

| Joint | Short name | Moves the leg... |
| --- | --- | --- |
| Hip abduction/adduction | abad (A) | sideways, away from or towards the body |
| Hip flexion/extension | hip (H) | forward and back from the hip |
| Knee | knee (K) | bends the lower leg |

Leg order in every array is **FR, FL, RR, RL**: front right, front left, rear right, rear
left. Index 0 is front right. Joint axes follow the body frame: x forward, y left, z up
(see the figure in the SDK's `docs/architecture.md`).

Wheeled models (D1 Ultra-W, `ZSL-1w`) have no low-level interface.

## 3. The command

One command sets all twelve joints. For each joint there are five numbers:

| Field (per leg, x4) | Unit | Meaning |
| --- | --- | --- |
| `q_des_abad`, `q_des_hip`, `q_des_knee` | rad | Target angle |
| `qd_des_abad`, `qd_des_hip`, `qd_des_knee` | rad/s | Target angular velocity |
| `kp_abad`, `kp_hip`, `kp_knee` | N m/rad | Position gain (stiffness) |
| `kd_abad`, `kd_hip`, `kd_knee` | N m s/rad | Velocity gain (damping) |
| `tau_abad_ff`, `tau_hip_ff`, `tau_knee_ff` | N m | Feed-forward torque |

These are the five quantities of the impedance control law used by most legged-robot
actuators:

```
torque = kp * (q_des - q) + kd * (qd_des - qd) + tau_ff
```

AGIBOT's documents list the fields but do not print this formula; the field names and the
demo's behaviour match it. Three useful special cases:

| Mode | Settings |
| --- | --- |
| Position hold | kp and kd set, tau_ff = 0 |
| Pure damping (safe, limp) | kp = 0, kd set, tau_ff = 0 |
| Pure torque | kp = 0, kd = 0, tau_ff set |

Feedback has the same layout: `q_*` (rad), `qd_*` (rad/s), `tau_*_fb` (N m).

## 4. Functions

| Function | Purpose |
| --- | --- |
| `initRobot(local_ip, local_port, robot_ip)` | Open the connection |
| `checkConnect()` | True while connected |
| `haveMotorData()` | True once motor feedback is arriving. Do not send commands before this |
| `getMotorState()` | Angles, speeds and torques of all twelve joints |
| `sendMotorCmd(cmd)` | Send one command. Returns 0 on success, -1 on failure |
| `getQuaternion()`, `getRPY()`, `getBodyAcc()`, `getBodyGyro()` | IMU |

## 5. Rules of the interface

- **Rate.** Feedback arrives at 500 Hz. Send commands every 2 ms (500 Hz).
- **Watchdog.** If the controller receives nothing for 3 seconds, it puts the robot into
  damping mode and it goes down.
- **One interface at a time.** High-level (`standUp`, `move`) and low-level cannot be used
  together. Leave a pause when switching so the robot's port is released.
- **The remote is disabled** while an SDK program runs.
- **No protection.** In low-level mode nothing stops you commanding a pose the robot cannot
  hold, a joint into its end stop, or a torque that throws the robot. There is no
  low-battery protection either.

## 6. A safe sequence

This is the pattern of AGIBOT's own low-level demo.

1. **Suspend the robot** from a stand or sling with its feet off the ground for all first
   tests.
2. Connect, then wait for `haveMotorData()`.
3. **Read the current joint angles and start from them.** Never jump to a target: a large
   error multiplied by kp is a violent motion.
4. **Ramp** from the current angles to the target over about 2 seconds, sending a command
   every 2 ms.
5. Hold or run your controller.
6. **On exit, switch to damping:** kp = 0, kd = 3, sent for about 3 seconds, so the robot
   sinks instead of dropping.

Gains used by AGIBOT's demo: **kp = 80, kd = 1** for all joints while moving between poses.
Its two poses are a folded pose (hip 1.4 rad, knee -2.4 rad) and a standing pose (hip 0.8
rad, knee -1.5 rad), both with abad 0.

## 7. Example

Python, following the SDK demo. Untested here.

```python
import sys, time
sys.path.insert(0, "third_party/agibot_sdk/lib/zsl-1/aarch64")   # or x86_64
import mc_sdk_zsl_1_py as sdk

DT, RAMP_S = 0.002, 2.0
STAND = {"abad": 0.0, "hip": 0.8, "knee": -1.5}

low = sdk.LowLevel()
low.initRobot("192.168.168.100", 43988, "192.168.168.168")   # your IP, port, robot IP
while not low.haveMotorData():
    time.sleep(0.01)

s = low.getMotorState()
start = {"abad": list(s.q_abad), "hip": list(s.q_hip), "knee": list(s.q_knee)}

def command(ratio, kp, kd):
    cmd = sdk.MotorCommand()
    for leg in range(4):                       # FR, FL, RR, RL
        cmd.q_des_abad[leg] = ratio * STAND["abad"] + (1 - ratio) * start["abad"][leg]
        cmd.q_des_hip[leg]  = ratio * STAND["hip"]  + (1 - ratio) * start["hip"][leg]
        cmd.q_des_knee[leg] = ratio * STAND["knee"] + (1 - ratio) * start["knee"][leg]
        cmd.kp_abad[leg] = cmd.kp_hip[leg] = cmd.kp_knee[leg] = kp
        cmd.kd_abad[leg] = cmd.kd_hip[leg] = cmd.kd_knee[leg] = kd
    return cmd

try:
    t = 0.0
    while True:                                # ramp up, then hold
        low.sendMotorCmd(command(min(1.0, t / RAMP_S), kp=80.0, kd=1.0))
        t += DT
        time.sleep(DT)
except KeyboardInterrupt:
    for _ in range(1500):                      # 3 s of pure damping
        low.sendMotorCmd(command(1.0, kp=0.0, kd=3.0))
        time.sleep(DT)
```

`time.sleep` on a general-purpose Linux is not precise; for real control work use a
fixed-rate loop on a real-time kernel, in C++.

## 8. Choosing gains

- Start low (kp 20, kd 0.5) with the robot suspended, and raise in steps.
- Too little kd, or too much kp: buzzing or shaking. Reduce kp or add kd.
- Too much kd: sluggish, and noise in the velocity estimate becomes audible.
- A standing robot needs feed-forward torque or high kp to carry its weight; without it the
  legs sag until the position error generates enough torque.
- Torque is limited by the actuators. AGIBOT's page for the D1 Pro / Edu lists a maximum
  joint torque of 48 N m; I did not find the figure for the Ultra.

# Part B: EtherCAT and motor drives

## 9. What EtherCAT is

EtherCAT (Ethernet for Control Automation Technology) is an industrial network that runs on
standard Ethernet cabling and hardware at 100 Mbit/s, standardised in IEC 61158 and
IEC 61784. One **master** (the controller) talks to a chain of **slaves** (drives, I/O).

Its defining idea is **processing on the fly**. The master sends one Ethernet frame. Each
slave reads its data out of the frame and writes its own data into it as the frame passes
through, with a delay of about a microsecond, then the last slave sends it back. One frame
serves every device, every cycle.

| Property | Typical value |
| --- | --- |
| Cycle time | 1 ms common; 250 us and faster possible |
| Synchronisation between devices | Better than 1 us with Distributed Clocks |
| Devices per network | Up to 65,535 |
| Cable | Standard Cat 5e, up to 100 m between devices |
| Master hardware | An ordinary Ethernet port; no special card |
| Slave hardware | A dedicated EtherCAT chip (ET1100, LAN9252 and others) |

Why legged robots use it: twelve or more joints must be commanded and read in the same
millisecond, in step with one another, over light cabling.

## 10. The frame

EtherCAT frames are Ethernet frames with EtherType **0x88A4**.

```
| Ethernet header (14) | EtherCAT header (2) | Datagram 1 | Datagram 2 | ... | FCS (4) |

Datagram:
| Cmd (1) | Idx (1) | Address (4) | Length+flags (2) | IRQ (2) | Data (n) | Working counter (2) |
```

- **Cmd** says what to do: read, write, or read-and-write, and how the address is meant.
- **Working counter (WKC)**: every slave that successfully handles the datagram adds to it.
  The master knows the value to expect. A wrong WKC is the first sign of a missing or
  failed device.

Three ways to address a slave:

| Addressing | Meaning | Used for |
| --- | --- | --- |
| Position (auto-increment) | "the n-th device on the wire" | Start-up, before addresses are assigned |
| Configured station address | An address the master assigned | Configuration, mailbox |
| Logical | A position in one shared 4 GB process image | Cyclic data: one datagram reaches all devices |

Common commands: `APRD/APWR` (position read/write), `FPRD/FPWR` (configured address),
`BRD/BWR` (broadcast), `LRD/LWR/LRW` (logical read / write / read-write).

## 11. Inside a slave

| Part | Job |
| --- | --- |
| EtherCAT slave controller (ESC) | The chip that handles frames on the fly |
| SyncManager (SM) | Guards a block of memory shared between the network and the device's processor, so neither sees half-written data |
| FMMU | Maps part of the logical process image onto the slave's memory |
| EEPROM (SII) | Identity: vendor, product code, default configuration |
| ESI file | An XML description of the device, supplied by its maker, used by configuration tools |

Usual SyncManager roles: SM0 mailbox out, SM1 mailbox in, SM2 process data out (master to
slave), SM3 process data in (slave to master).

## 12. States and data types

Every slave runs the **EtherCAT state machine**. The master steps it up at start-up:

| State | What works |
| --- | --- |
| Init | Nothing. Master assigns addresses |
| Pre-Operational | Mailbox (configuration) only |
| Safe-Operational | Inputs are valid; outputs are held in their safe state |
| Operational | Inputs and outputs both live |
| Bootstrap | Firmware update |

Two kinds of data:

| Kind | Carried in | Timing | Use |
| --- | --- | --- | --- |
| Process data (PDO) | Cyclic logical datagrams | Every cycle | Targets and feedback |
| Service data (SDO) | Mailbox | On request, slow | Configuration, diagnostics |

Mailbox protocols: **CoE** (CANopen over EtherCAT: the object dictionary, used by nearly all
drives), **FoE** (file transfer, firmware), **EoE** (Ethernet tunnelling), **SoE** (the
Sercos drive profile).

**Distributed Clocks (DC).** Each DC-capable slave has a clock. The master measures cable
delays, picks the first DC slave as the reference, and keeps the others aligned to it. Slaves
then act on a shared `SYNC0` pulse, so all joints apply their new targets at the same
instant, independent of where they sit on the cable. For coordinated legs this matters more
than raw cycle time.

## 13. Motor drives: the CiA 402 profile

Almost every EtherCAT servo drive presents the **CiA 402** drive profile (IEC 61800-7-201)
through CoE. It defines a state machine, a set of operating modes, and standard object
numbers.

### 13.1 Drive state machine

The master writes the **controlword** (object 0x6040); the drive reports the **statusword**
(0x6041).

| To move to | Write controlword | Statusword then reads (masked) |
| --- | --- | --- |
| Ready to switch on ("Shutdown" command) | 0x0006 | `& 0x006F` = 0x0021 |
| Switched on | 0x0007 | `& 0x006F` = 0x0023 |
| Operation enabled (motor powered) | 0x000F | `& 0x006F` = 0x0027 |
| Disable voltage | 0x0000 | `& 0x004F` = 0x0040 (switch on disabled) |
| Quick stop | 0x0002 | `& 0x006F` = 0x0007 |
| Out of a fault (fault reads `& 0x004F` = 0x0008) | 0x0080 (rising edge of bit 7) | `& 0x004F` = 0x0040 (switch on disabled) |

Start-up is therefore: clear fault if any, 0x0006, wait, 0x0007, wait, 0x000F. Check the
statusword after each step; do not send the sequence blind.

### 13.2 Operating modes (object 0x6060)

| Value | Mode | Who generates the trajectory |
| --- | --- | --- |
| 1 | Profile position | The drive |
| 3 | Profile velocity | The drive |
| 4 | Profile torque | The drive |
| 6 | Homing | The drive |
| 8 | Cyclic synchronous position (CSP) | The master, every cycle |
| 9 | Cyclic synchronous velocity (CSV) | The master |
| 10 | Cyclic synchronous torque (CST) | The master |

Legged robots use the **cyclic synchronous** modes, usually **CST**: the robot's controller
computes a torque for every joint each millisecond.

### 13.3 Objects you will meet

| Index | Name | Direction | Notes |
| --- | --- | --- | --- |
| 0x6040 | Controlword | to drive | |
| 0x6041 | Statusword | from drive | |
| 0x6060 | Modes of operation | to drive | |
| 0x6061 | Modes of operation display | from drive | Confirms the active mode |
| 0x607A | Target position | to drive | Encoder counts |
| 0x60FF | Target velocity | to drive | |
| 0x6071 | Target torque | to drive | In thousandths of rated torque |
| 0x6064 | Position actual value | from drive | |
| 0x606C | Velocity actual value | from drive | |
| 0x6077 | Torque actual value | from drive | In thousandths of rated torque |
| 0x60B1 | Velocity offset | to drive | Feed-forward in CSP |
| 0x60B2 | Torque offset | to drive | Feed-forward in CSP and CSV |
| 0x6072 | Max torque | to drive | Limit, thousandths of rated torque |
| 0x6076 | Motor rated torque | config | mN m; needed to convert 0x6071 and 0x6077 |
| 0x603F | Error code | from drive | Why the drive faulted |
| 0x1600.. | Receive PDO mapping | config | What the master sends cyclically |
| 0x1A00.. | Transmit PDO mapping | config | What the drive sends cyclically |
| 0x1C12 / 0x1C13 | PDO assignment for SM2 / SM3 | config | Which mappings are active |

**Units trap.** Target torque 0x6071 is not in newton metres. It is per-mille of the motor's
rated torque: `value = torque_Nm / rated_torque_Nm * 1000`. Position is in encoder counts
and must be divided by counts per revolution and the gear ratio.

### 13.4 A typical PDO mapping for a torque-controlled joint

| Master to drive | Size | Drive to master | Size |
| --- | --- | --- | --- |
| 0x6040 Controlword | 16 bit | 0x6041 Statusword | 16 bit |
| 0x6071 Target torque | 16 bit | 0x6064 Position actual | 32 bit |
| 0x6060 Mode of operation | 8 bit | 0x606C Velocity actual | 32 bit |
| | | 0x6077 Torque actual | 16 bit |
| | | 0x603F Error code | 16 bit |

### 13.5 How this relates to the kp / kd / torque command of Part A

Robot-dog actuators usually run the impedance law of section 3 inside the motor driver, at
tens of kilohertz, and take the five numbers (q, qd, kp, kd, torque) as their command. That
is not a standard CiA 402 mode. Robots that use EtherCAT with such actuators do one of:

1. **Bridge boards.** EtherCAT runs from the main computer to a few interface boards; each
   converts to CAN or CAN-FD for the actuators on one limb. AGIBOT's X1 humanoid works this
   way.
2. **Manufacturer-specific objects.** The drive exposes kp, kd and the targets as extra
   objects (indices 0x2000-0x5FFF are reserved for manufacturers) mapped into the PDOs.
3. **CST with the loop in the master.** The master computes
   `kp*(q_des-q) + kd*(qd_des-qd) + tau_ff` itself each cycle and sends only torque. Simple,
   but the loop then runs at the bus rate (1 kHz) rather than inside the drive.

## 14. Running an EtherCAT master on Linux (for your own rig)

| Master | Licence | Notes |
| --- | --- | --- |
| SOEM (Simple Open EtherCAT Master) | GPL; see its repository | A user-space library; easiest to start with |
| IgH EtherLab Master | GPLv2 / LGPLv2.1 | Kernel module; better timing; more set-up |
| ethercat_driver_ros2 | Apache-2.0 | ros2_control hardware interface built on IgH |

What the computer needs for a steady 1 kHz loop:

- A kernel with `PREEMPT_RT`.
- One CPU core isolated for the loop (`isolcpus=`), `performance` governor.
- The loop thread at real-time priority with its memory locked (`mlockall`).
- A dedicated Ethernet port for EtherCAT, with nothing else on it.

On an RK3588 companion board all of this is possible (it has two Gigabit Ethernet
controllers), but stock images are not real-time; see section 12 of
[RK3588_MANUAL.md](RK3588_MANUAL.md).

The flow of a master program, in outline (SOEM function names):

```
ec_init(port)                       open the network port
ec_config_init()                    find slaves; all go to Pre-Operational
  for each drive: SDO writes        set mode 0x6060, PDO mapping 0x1600/0x1A00, 0x1C12/0x1C13
ec_config_map(buffer)               build the process image
ec_configdc()                       measure delays, set up Distributed Clocks
request Safe-Operational, check
request Operational, check
every 1 ms:
    ec_send_processdata()
    wkc = ec_receive_processdata()  compare wkc with the expected value
    read statusword, position, velocity, torque
    step the CiA 402 state machine until "operation enabled"
    compute and write target torque
on exit: controlword 0x0006, request Init, ec_close()
```

**Diagnostics.**

| Symptom | Meaning |
| --- | --- |
| Working counter lower than expected | A slave did not answer: cable, power, or it left Operational |
| Slave stuck in Pre-Operational, AL status code 0x001D / 0x001E | PDO mapping or SyncManager size is wrong |
| AL status code 0x001B | Process-data watchdog expired: the master's cycle stalled |
| AL status code 0x001A or 0x002C-0x0036 | Distributed Clock synchronisation problem |
| Drive fault with 0x603F set | Look the code up in the drive's manual (over-current, over-voltage, following error, encoder) |

**Safety.** A drive's Safe Torque Off (STO) input is a hardware circuit that removes motor
power regardless of software; wire it to a physical emergency stop. Safety over EtherCAT
(FSoE) carries safety signals on the same cable but needs certified devices. Software stops
alone are not a safety system.

## 15. Official documents

These belong to their publishers and are not copied here.

| Document | Covers | Where |
| --- | --- | --- |
| "EtherCAT - the Ethernet Fieldbus" brochure | Overview of the technology | ETG: <https://www.ethercat.org/download/documents/ETG_Brochure_EN.pdf> |
| EtherCAT Device Protocol poster | Frame, datagram, state machine and registers on one page | ETG: <https://www.ethercat.org/download/documents/EtherCAT_Device_Protocol_Poster.pdf> |
| ETG.1000 series | The EtherCAT specification (also IEC 61158) | ETG members' download area, <https://www.ethercat.org>; or purchase from IEC |
| ETG.6010 | Implementation directive for the CiA 402 drive profile | ETG download area |
| CiA 402 series / IEC 61800-7-201 | The drive profile itself | CAN in Automation, <https://www.can-cia.org>; or IEC |
| SOEM | Open master and examples | <https://github.com/OpenEtherCATsociety/SOEM> |
| IgH EtherLab Master documentation | Open master | <https://docs.etherlab.org> |
| Your drive's manual and ESI file | Supported modes, object list, fault codes, units | The drive's manufacturer |
| AGIBOT D1 SDK low-level API | Part A of this manual | `third_party/agibot_sdk/docs/api_zsl-1.md` |
| AGIBOT X1 open-source documentation | An AGIBOT robot that documents its EtherCAT-to-CAN-FD design | <https://www.agibot.com> (X1 development guide) |

ETG membership is free for companies and gives access to the full specifications.
