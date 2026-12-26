"""ROS 2 bridge for the AGIBOT D1 Ultra / D1 Edu (SDK model ZSL-1), high-level mode.

Subscribes   cmd_vel (geometry_msgs/Twist), e_stop (std_msgs/Bool)
Publishes    imu/data, odom, joint_states, battery_state, ctrl_mode, bridge_state,
             tf odom->base_link
Services     stand_up, lie_down (std_srvs/Trigger)
"""
import importlib
import os
import platform
import sys
import time

import rclpy
from geometry_msgs.msg import TransformStamped, Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import BatteryState, Imu, JointState
from std_msgs.msg import Bool, String, UInt32
from std_srvs.srv import Trigger
from tf2_ros import TransformBroadcaster

from d1_bridge.core import ACTIVE, BridgeLogic, CTRL_MODES, Limits, describe_code

LEGS = ("FR", "FL", "RR", "RL")  # the SDK's leg order


def load_sdk(lib_path, use_mock):
    if use_mock:
        from d1_bridge.mock_sdk import MockHighLevel
        return MockHighLevel()
    arch = platform.machine().replace("amd64", "x86_64").replace("arm64", "aarch64")
    path = os.path.join(os.path.expanduser(lib_path), "zsl-1", arch)
    if not os.path.isdir(path):
        raise RuntimeError("SDK library folder not found: %s (set the sdk_lib_path parameter "
                           "to the 'lib' folder of agibot_D1_Edu-Ultra)" % path)
    sys.path.insert(0, path)
    return importlib.import_module("mc_sdk_zsl_1_py").HighLevel()


class D1Bridge(Node):
    def __init__(self):
        super().__init__("d1_bridge")
        p = self.declare_parameter
        p("use_mock", False)
        p("sdk_lib_path", "~/agibot_D1_Edu-Ultra/lib")
        p("local_ip", "192.168.168.100")
        p("local_port", 43988)
        p("robot_ip", "192.168.168.168")
        p("cmd_rate", 50.0)
        p("state_rate", 50.0)
        p("cmd_timeout", 0.5)
        p("settle_time", 3.0)
        p("idle_keepalive", False)
        p("max_vx", 0.6)
        p("max_vy", 0.3)
        p("max_yaw", 1.0)
        p("low_battery_pct", 20)
        p("critical_battery_pct", 10)
        p("odom_frame", "odom")
        p("base_frame", "base_link")
        p("imu_frame", "imu_link")
        p("publish_odom_tf", True)
        p("joint_suffixes", ["_abad_joint", "_hip_joint", "_knee_joint"])
        p("lie_down_on_shutdown", True)
        g = lambda name: self.get_parameter(name).value  # noqa: E731

        self.sdk = load_sdk(g("sdk_lib_path"), g("use_mock"))
        self.sdk.initRobot(g("local_ip"), g("local_port"), g("robot_ip"))
        self.logic = BridgeLogic(
            self.sdk,
            Limits(max_vx=g("max_vx"), max_vy=g("max_vy"), max_yaw=g("max_yaw")),
            cmd_timeout=g("cmd_timeout"), settle_time=g("settle_time"),
            critical_battery_pct=g("critical_battery_pct"),
            idle_keepalive=g("idle_keepalive"))

        self.odom_frame, self.base_frame, self.imu_frame = (
            g("odom_frame"), g("base_frame"), g("imu_frame"))
        self.low_battery = g("low_battery_pct")
        suffixes = g("joint_suffixes")
        self.joint_names = [leg + s for leg in LEGS for s in suffixes]
        self._reported_error = 0

        self.imu_pub = self.create_publisher(Imu, "imu/data", 10)
        self.odom_pub = self.create_publisher(Odometry, "odom", 10)
        self.joint_pub = self.create_publisher(JointState, "joint_states", 10)
        self.batt_pub = self.create_publisher(BatteryState, "battery_state", 10)
        self.mode_pub = self.create_publisher(UInt32, "ctrl_mode", 10)
        self.state_pub = self.create_publisher(String, "bridge_state", 10)
        self.tf = TransformBroadcaster(self) if g("publish_odom_tf") else None

        self.create_subscription(Twist, "cmd_vel", self.on_cmd, 10)
        self.create_subscription(Bool, "e_stop", self.on_estop, 10)
        self.create_service(Trigger, "stand_up", self.on_stand_up)
        self.create_service(Trigger, "lie_down", self.on_lie_down)

        self.create_timer(1.0 / g("cmd_rate"), self.on_cmd_timer)
        self.create_timer(1.0 / g("state_rate"), self.on_state_timer)
        self.create_timer(1.0, self.on_slow_timer)
        self.get_logger().info(
            "D1 bridge ready (%s). Call the stand_up service before sending cmd_vel."
            % ("MOCK robot" if g("use_mock") else "robot at %s" % g("robot_ip")))

    # ---- commands -----------------------------------------------------------

    def on_cmd(self, msg):
        self.logic.set_cmd(msg.linear.x, msg.linear.y, msg.angular.z)

    def on_estop(self, msg):
        if msg.data and not self.logic.estop:
            self.get_logger().error("EMERGENCY STOP: robot set to damping mode")
        self.logic.set_estop(msg.data)

    def on_stand_up(self, _req, res):
        res.success, res.message = self.logic.stand_up()
        return res

    def on_lie_down(self, _req, res):
        res.success, res.message = self.logic.lie_down()
        return res

    def on_cmd_timer(self):
        self.logic.tick()
        err = self.logic.last_error
        if err != self._reported_error:
            if err:
                self.get_logger().error("Robot rejected a command: " + describe_code(err))
            self._reported_error = err

    # ---- state --------------------------------------------------------------

    def on_state_timer(self):
        sdk, stamp = self.sdk, self.get_clock().now().to_msg()
        try:
            quat = sdk.getQuaternion()          # w, x, y, z
            gyro, acc = sdk.getBodyGyro(), sdk.getBodyAcc()
            pos, vel = sdk.getPosition(), sdk.getBodyVelocity()
            q = list(sdk.getLegAbadJoint()), list(sdk.getLegHipJoint()), list(sdk.getLegKneeJoint())
            qd = (list(sdk.getLegAbadJointVel()), list(sdk.getLegHipJointVel()),
                  list(sdk.getLegKneeJointVel()))
            tau = (list(sdk.getLegAbadJointTorque()), list(sdk.getLegHipJointTorque()),
                   list(sdk.getLegKneeJointTorque()))
        except Exception as exc:  # keep the command loop alive if a read fails
            self.get_logger().warn("State read failed: %s" % exc, throttle_duration_sec=2.0)
            return
        if len(quat) != 4 or abs(sum(c * c for c in quat) - 1.0) > 0.1:
            return  # no valid data from the robot yet

        imu = Imu()
        imu.header.stamp, imu.header.frame_id = stamp, self.imu_frame
        o = imu.orientation
        o.w, o.x, o.y, o.z = (float(c) for c in quat)
        w = imu.angular_velocity
        w.x, w.y, w.z = (float(c) for c in gyro)
        a = imu.linear_acceleration
        a.x, a.y, a.z = (float(c) for c in acc)
        self.imu_pub.publish(imu)

        odom = Odometry()
        odom.header.stamp, odom.header.frame_id = stamp, self.odom_frame
        odom.child_frame_id = self.base_frame
        pp = odom.pose.pose.position
        pp.x, pp.y, pp.z = (float(c) for c in pos)
        odom.pose.pose.orientation = imu.orientation
        tl = odom.twist.twist.linear
        tl.x, tl.y, tl.z = (float(c) for c in vel)
        odom.twist.twist.angular = imu.angular_velocity
        self.odom_pub.publish(odom)

        if self.tf is not None:
            t = TransformStamped()
            t.header = odom.header
            t.child_frame_id = self.base_frame
            tt = t.transform.translation
            tt.x, tt.y, tt.z = pp.x, pp.y, pp.z
            t.transform.rotation = imu.orientation
            self.tf.sendTransform(t)

        js = JointState()
        js.header.stamp = stamp
        js.name = self.joint_names
        for leg in range(4):
            for joint in range(3):
                js.position.append(float(q[joint][leg]))
                js.velocity.append(float(qd[joint][leg]))
                js.effort.append(float(tau[joint][leg]))
        self.joint_pub.publish(js)

    def on_slow_timer(self):
        self.state_pub.publish(String(data=self.logic.status()))
        try:
            pct, mode = int(self.sdk.getBatteryPower()), int(self.sdk.getCurrentCtrlmode())
            connected = bool(self.sdk.checkConnect())
        except Exception as exc:
            self.get_logger().warn("Status read failed: %s" % exc, throttle_duration_sec=5.0)
            return
        if not connected:
            self.get_logger().warn(
                "No connection to the robot. Check target_ip in the robot's sdk_config.yaml "
                "and the local_ip / robot_ip parameters.", throttle_duration_sec=5.0)
            return
        self.logic.set_battery(pct)
        batt = BatteryState()
        batt.header.stamp = self.get_clock().now().to_msg()
        batt.percentage = pct / 100.0
        batt.present = True
        self.batt_pub.publish(batt)
        self.mode_pub.publish(UInt32(data=mode))
        if pct <= self.low_battery:
            self.get_logger().warn(
                "Battery at %d%%. The robot has no low-battery protection under SDK control; "
                "the bridge lies it down at %d%%." % (pct, self.logic.critical_battery_pct),
                throttle_duration_sec=30.0)
        self.get_logger().debug("mode=%s battery=%d%%" % (CTRL_MODES.get(mode, mode), pct))

    def shutdown(self):
        if self.logic.state != ACTIVE or not self.get_parameter("lie_down_on_shutdown").value:
            return
        end = time.monotonic() + 0.5
        while time.monotonic() < end:
            self.sdk.move(0.0, 0.0, 0.0)
            time.sleep(0.02)
        self.sdk.lieDown()


def main():
    rclpy.init()
    node = D1Bridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.shutdown()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
