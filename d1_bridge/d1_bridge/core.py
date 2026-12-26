"""Command logic for the AGIBOT D1 bridge. No ROS imports, so it can be tested anywhere.

The SDK object passed in must look like ``mc_sdk_zsl_1_py.HighLevel``:
standUp(), lieDown(), passive(), move(vx, vy, yaw_rate), each returning 0 on success.
"""
import math
import time
from dataclasses import dataclass

# getCurrentCtrlmode() values, from the SDK API reference.
CTRL_MODES = {
    0: "damping",
    1: "standing",
    10: "free",
    18: "moving",
    21: "action",
    51: "lying",
}

# Return codes shared by standUp / lieDown / passive / move.
ERROR_CODES = {
    0x3007: "state machine switch failed",
    0x3009: "motor angle out of range",
    0x3010: "motor disabled",
    0x3011: "motor fault",
    0x3012: "motor data lost",
    0x3013: "velocity command too large",
}


def describe_code(code):
    if code == 0:
        return "ok"
    return ERROR_CODES.get(code, "unknown error") + " (0x%04X)" % code


@dataclass
class Limits:
    """Velocity limits. The max_* values are ours and deliberately conservative
    (the robot accepts up to 3 m/s, 1 m/s, 3 rad/s). The min_* values are the
    robot's own: it ignores commands smaller than these."""
    max_vx: float = 0.6
    max_vy: float = 0.3
    max_yaw: float = 1.0
    min_vx: float = 0.05
    min_vy: float = 0.1
    min_yaw: float = 0.02


def shape_axis(value, vmax, vmin):
    """Clamp to +-vmax, and handle the robot's dead band.

    Below half the robot's minimum we send 0; between half and the minimum we
    round up to the minimum, so slow planner commands still move the robot.
    """
    if not math.isfinite(value) or vmax < vmin:
        return 0.0
    value = max(-vmax, min(vmax, value))
    mag = abs(value)
    if mag < 0.5 * vmin:
        return 0.0
    if mag < vmin:
        return math.copysign(vmin, value)
    return value


IDLE = "idle"            # not under bridge control (lying, damping, or never stood up)
SETTLING = "settling"    # standUp() sent, waiting for the robot to finish rising
ACTIVE = "active"        # standing; velocity commands are forwarded
STOPPING = "stopping"    # sending zeros before lieDown()


class BridgeLogic:
    def __init__(self, sdk, limits=None, cmd_timeout=0.5, settle_time=3.0,
                 stop_hold=0.5, critical_battery_pct=10, idle_keepalive=False,
                 now=time.monotonic):
        self.sdk = sdk
        self.limits = limits or Limits()
        self.cmd_timeout = cmd_timeout
        self.settle_time = settle_time
        self.stop_hold = stop_hold
        self.critical_battery_pct = critical_battery_pct
        # True: keep sending move(0, 0, 0) while standing with nothing to do, for a robot
        # that lies down when it hears nothing from the SDK. False: go quiet.
        self.idle_keepalive = idle_keepalive
        self._now = now

        self.state = IDLE
        self.estop = False
        self.battery_pct = None
        self.last_error = 0
        self._cmd = (0.0, 0.0, 0.0)
        self._cmd_time = None
        self._until = 0.0
        self._zeros_until = 0.0
        self._moving = False

    # ---- inputs -------------------------------------------------------------

    def set_cmd(self, vx, vy, yaw):
        self._cmd = (vx, vy, yaw)
        self._cmd_time = self._now()

    def set_battery(self, pct):
        self.battery_pct = pct

    def battery_critical(self):
        return self.battery_pct is not None and self.battery_pct <= self.critical_battery_pct

    def set_estop(self, active):
        """Emergency stop. Engaging it puts the robot in damping mode at once:
        it drops to the ground. Releasing it does not stand the robot back up."""
        if active and not self.estop:
            self.estop = True
            self.state = IDLE
            self.last_error = self.sdk.passive()
        elif not active:
            self.estop = False

    def stand_up(self):
        if self.estop:
            return False, "emergency stop is engaged"
        if self.battery_critical():
            return False, "battery at %d%%, too low to stand" % self.battery_pct
        if self.state != IDLE:
            return False, "already %s" % self.state
        code = self.sdk.standUp()
        self.last_error = code
        if code != 0:
            return False, describe_code(code)
        self.state = SETTLING
        self._until = self._now() + self.settle_time
        self._cmd_time = None  # drop any command that arrived before standing
        return True, "standing up"

    def lie_down(self):
        if self.estop:
            return False, "emergency stop is engaged"
        if self.state == STOPPING:
            return True, "already lying down"
        # The robot refuses lieDown() while walking, so stop first.
        self.state = STOPPING
        self._until = self._now() + self.stop_hold
        return True, "stopping, then lying down"

    # ---- periodic -----------------------------------------------------------

    def target(self):
        """The shaped velocity to send now; zeros if the last command is stale."""
        if self._cmd_time is None or self._now() - self._cmd_time > self.cmd_timeout:
            return (0.0, 0.0, 0.0)
        lim = self.limits
        return (shape_axis(self._cmd[0], lim.max_vx, lim.min_vx),
                shape_axis(self._cmd[1], lim.max_vy, lim.min_vy),
                shape_axis(self._cmd[2], lim.max_yaw, lim.min_yaw))

    def tick(self):
        """Call at the command rate. Returns the (vx, vy, yaw) sent, or None."""
        now = self._now()

        if self.state == ACTIVE and self.battery_critical():
            self.lie_down()

        if self.state == SETTLING:
            if now >= self._until:
                self.state = ACTIVE
            return None

        if self.state == STOPPING:
            if now < self._until:
                return self._send((0.0, 0.0, 0.0))
            self.last_error = self.sdk.lieDown()
            self.state = IDLE
            return None

        if self.state != ACTIVE:
            return None

        cmd = self.target()
        if any(cmd):
            self._moving = True
            return self._send(cmd)
        if self._moving:
            self._moving = False
            self._zeros_until = now + self.stop_hold
        # Command is zero or stale: send explicit zeros for a moment so the
        # robot stops, then go quiet and let it stand.
        if self.idle_keepalive or now < self._zeros_until:
            return self._send(cmd)
        return None

    def status(self):
        """One word for people and other nodes: what the bridge is doing now."""
        return "estop" if self.estop else self.state

    def _send(self, cmd):
        self.last_error = self.sdk.move(*cmd)
        return cmd
