
# AgiBot_D1_Controller_ROS2

适用于智元四足机器人 **agibot_D1_Edu** 版本的 ROS2 架构 SDK 驱动。

## Build (构建与运行)

在 ROS2 环境下构建即可。

### 1. 解决网络干扰问题 (重要)
首先解决“ROS 2 默认会扫描所有网卡并发送组播信号，导致 DDS 流量淹没 SDK 小 UDP 包”的问题。

你需要在你打开的**每个终端**都运行以下命令（配置 FastRTPS 使用共享内存模式）：

```bash
# 注意：请将下面的路径换成你自己的绝对路径，仓库里包含了这个 shm_only.xml 文件
export FASTRTPS_DEFAULT_PROFILES_FILE=/home/juchunyu/dog_ws/shm_only.xml
```

### 2. 启动节点

**启动驱动模块：**
```bash
./build/dog_controller/dog_driver_node
# 或者推荐使用 ros2 run 方式：
# ros2 run dog_controller dog_driver_node
```

**启动遥控节点：**
```bash
./build/dog_controller/dog_keyboard_node
# 或者推荐使用 ros2 run 方式：
# ros2 run dog_controller dog_keyboard_node
```

### 3. 可视化与控制

启动 RViz2：
```bash
rviz2
```

> **注意：**
> *   RViz2 需要监听话题 `run_path`，才能看到视频中演示的实际红色移动轨迹。
> *   一切就绪后，就可以用键盘模拟 ROS2 架构下的上层指令控制机器人移动了。

---


## 其他信息

*   **智元机器人 SDK 仓库**：[AgibotTech/agibot_D1_Edu-Ultra](https://github.com/AgibotTech/agibot_D1_Edu-Ultra)
*   **致谢**：感谢智元机器人提供的硬件 **agibot_D1_Edu** 以及技术支持，让我能顺利完成 C++ 代码开发和实机调试。

## 更多信息

请访问我的微信公众号：**机器人规划与控制研究所**

文章链接：[点击跳转](https://mp.weixin.qq.com/s/ehTY0wM_2-Huk2j2ftLPgg)
