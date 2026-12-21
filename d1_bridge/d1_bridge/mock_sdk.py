"""A stand-in for mc_sdk_zsl_1_py.HighLevel, for running the bridge without a robot.

It integrates velocity commands into a flat-ground pose so RViz and Nav2 have
something to look at. It is not a physics simulation.
"""
import math
import time


class MockHighLevel:
    def __init__(self, now=time.monotonic):
        self._now = now
        self._t = now()
        self._mode = 51
        self._cmd = (0.0, 0.0, 0.0)
        self._x = self._y = self._yaw = 0.0
        self.calls = []

    def _step(self):
        now = self._now()
        dt, self._t = now - self._t, now
        vx, vy, wz = self._cmd
        self._x += (vx * math.cos(self._yaw) - vy * math.sin(self._yaw)) * dt
        self._y += (vx * math.sin(self._yaw) + vy * math.cos(self._yaw)) * dt
        self._yaw += wz * dt

    def initRobot(self, local_ip, local_port, dog_ip="192.168.234.1"):
        self.calls.append(("initRobot", local_ip, local_port, dog_ip))

    def checkConnect(self):
        return True

    def standUp(self):
        self._step()
        self.calls.append(("standUp",))
        self._mode, self._cmd = 1, (0.0, 0.0, 0.0)
        return 0

    def lieDown(self):
        self._step()
        self.calls.append(("lieDown",))
        self._mode, self._cmd = 51, (0.0, 0.0, 0.0)
        return 0

    def passive(self):
        self._step()
        self.calls.append(("passive",))
        self._mode, self._cmd = 0, (0.0, 0.0, 0.0)
        return 0

    def move(self, vx, vy, yaw_rate):
        self._step()
        self.calls.append(("move", vx, vy, yaw_rate))
        if self._mode not in (1, 18):
            return 0x3007
        self._mode, self._cmd = 18, (vx, vy, yaw_rate)
        return 0

    def getQuaternion(self):  # w, x, y, z
        self._step()
        return [math.cos(self._yaw / 2), 0.0, 0.0, math.sin(self._yaw / 2)]

    def getRPY(self):
        self._step()
        return [0.0, 0.0, self._yaw]

    def getBodyAcc(self):
        return [0.0, 0.0, 9.81]

    def getBodyGyro(self):
        return [0.0, 0.0, self._cmd[2]]

    def getPosition(self):
        self._step()
        return [self._x, self._y, 0.3 if self._mode in (1, 18) else 0.1]

    def getBodyVelocity(self):
        return [self._cmd[0], self._cmd[1], 0.0]

    def getWorldVelocity(self):
        vx, vy, _ = self._cmd
        return [vx * math.cos(self._yaw) - vy * math.sin(self._yaw),
                vx * math.sin(self._yaw) + vy * math.cos(self._yaw), 0.0]

    def getBatteryPower(self):
        return 80

    def getCurrentCtrlmode(self):
        return self._mode

    def _zeros(self):
        return [0.0, 0.0, 0.0, 0.0]

    getLegAbadJoint = getLegHipJoint = getLegKneeJoint = _zeros
    getLegAbadJointVel = getLegHipJointVel = getLegKneeJointVel = _zeros
    getLegAbadJointTorque = getLegHipJointTorque = getLegKneeJointTorque = _zeros
