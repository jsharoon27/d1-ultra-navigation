import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from d1_bridge.core import ACTIVE, IDLE, SETTLING, BridgeLogic, Limits, shape_axis  # noqa: E402
from d1_bridge.mock_sdk import MockHighLevel  # noqa: E402


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def make(**kw):
    clock = Clock()
    sdk = MockHighLevel(now=clock)
    return BridgeLogic(sdk, Limits(), now=clock, **kw), sdk, clock


def standing():
    logic, sdk, clock = make()
    assert logic.stand_up()[0]
    clock.t += 3.1
    logic.tick()
    assert logic.state == ACTIVE
    return logic, sdk, clock


def moves(sdk):
    return [c for c in sdk.calls if c[0] == "move"]


def test_shape_axis():
    assert shape_axis(5.0, 0.6, 0.05) == 0.6
    assert shape_axis(-5.0, 0.6, 0.05) == -0.6
    assert shape_axis(0.01, 0.6, 0.05) == 0.0       # below half the dead band
    assert shape_axis(0.03, 0.6, 0.05) == 0.05      # rounded up to the minimum
    assert shape_axis(-0.07, 0.3, 0.1) == -0.1
    assert shape_axis(float("nan"), 0.6, 0.05) == 0.0
    assert shape_axis(float("inf"), 0.6, 0.05) == 0.0
    assert shape_axis(0.5, 0.04, 0.05) == 0.0       # cap below the robot's minimum


def test_no_motion_before_stand_up():
    logic, sdk, _ = make()
    logic.set_cmd(0.3, 0.0, 0.0)
    assert logic.tick() is None
    assert not moves(sdk)


def test_settling_blocks_commands_and_drops_old_ones():
    logic, sdk, clock = make()
    logic.set_cmd(0.3, 0.0, 0.0)
    logic.stand_up()
    assert logic.state == SETTLING
    clock.t += 1.0
    assert logic.tick() is None
    clock.t += 2.5
    logic.tick()
    assert logic.state == ACTIVE
    assert logic.tick() is None          # the pre-stand command was discarded
    assert not moves(sdk)


def test_forwards_clamped_command():
    logic, sdk, _ = standing()
    logic.set_cmd(2.0, 0.0, -9.0)
    assert logic.tick() == (0.6, 0.0, -1.0)
    assert moves(sdk)[-1] == ("move", 0.6, 0.0, -1.0)


def test_stale_command_stops_then_goes_quiet():
    logic, sdk, clock = standing()
    logic.set_cmd(0.3, 0.0, 0.0)
    logic.tick()
    clock.t += 0.6                        # past cmd_timeout
    assert logic.tick() == (0.0, 0.0, 0.0)
    clock.t += 0.6                        # past stop_hold
    assert logic.tick() is None


def test_estop_goes_passive_and_latches():
    logic, sdk, _ = standing()
    logic.set_estop(True)
    logic.set_estop(True)
    assert [c for c in sdk.calls if c[0] == "passive"] == [("passive",)]
    assert logic.state == IDLE
    logic.set_cmd(0.3, 0.0, 0.0)
    assert logic.tick() is None
    assert not logic.stand_up()[0]
    logic.set_estop(False)
    assert logic.tick() is None           # release alone does not resume
    assert logic.stand_up()[0]


def test_lie_down_stops_first():
    logic, sdk, clock = standing()
    logic.set_cmd(0.3, 0.0, 0.0)
    logic.tick()
    assert logic.lie_down()[0]
    assert logic.tick() == (0.0, 0.0, 0.0)
    assert ("lieDown",) not in sdk.calls
    clock.t += 0.6
    logic.tick()
    assert sdk.calls[-1] == ("lieDown",)
    assert logic.state == IDLE


def test_critical_battery():
    logic, sdk, clock = standing()
    logic.set_battery(9)
    logic.set_cmd(0.3, 0.0, 0.0)
    assert logic.tick() == (0.0, 0.0, 0.0)
    clock.t += 0.6
    logic.tick()
    assert sdk.calls[-1] == ("lieDown",)
    assert not logic.stand_up()[0]


def test_rejected_stand_up_reports_error():
    logic, sdk, _ = make()
    sdk.standUp = lambda: 0x3011
    ok, msg = logic.stand_up()
    assert not ok and "motor fault" in msg
    assert logic.state == IDLE


def test_mock_integrates_pose():
    logic, sdk, clock = standing()
    logic.set_cmd(0.5, 0.0, 0.0)
    logic.tick()
    clock.t += 0.4
    assert abs(sdk.getPosition()[0] - 0.2) < 1e-6


def test_idle_keepalive_keeps_sending_zeros():
    clock = Clock()
    sdk = MockHighLevel(now=clock)
    logic = BridgeLogic(sdk, idle_keepalive=True, now=clock)
    logic.stand_up()
    clock.t += 3.1
    logic.tick()
    clock.t += 5.0                                  # long after any command
    assert logic.tick() == (0.0, 0.0, 0.0)
    assert moves(sdk)[-1] == ("move", 0.0, 0.0, 0.0)


def test_status_word():
    logic, _, clock = make()
    assert logic.status() == "idle"
    logic.stand_up()
    assert logic.status() == "settling"
    clock.t += 3.1
    logic.tick()
    assert logic.status() == "active"
    logic.set_estop(True)
    assert logic.status() == "estop"
    logic.set_estop(False)
    assert logic.status() == "idle"
