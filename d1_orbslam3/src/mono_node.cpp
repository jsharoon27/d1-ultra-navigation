// ROS 2 node around ORB-SLAM3's monocular mode.
//
// Subscribes  image_raw (sensor_msgs/Image)
// Publishes   orb_pose (geometry_msgs/PoseStamped): camera pose in ORB-SLAM3's own map frame
//             orb_state (std_msgs/Int32): -1 not ready, 0 no images, 1 not initialised,
//                                         2 tracking, 3 recently lost, 4 lost
//             tf orb_map -> orb_camera (optional)
//
// A single camera cannot measure real distances, so positions are in an arbitrary unit that
// changes every time the map is initialised. Do not feed orb_pose to Nav2 as metres.

#include <memory>
#include <string>

#include <cv_bridge/cv_bridge.h>
#include <geometry_msgs/msg/pose_stamped.hpp>
#include <geometry_msgs/msg/transform_stamped.hpp>
#include <rclcpp/rclcpp.hpp>
#include <sensor_msgs/msg/image.hpp>
#include <std_msgs/msg/int32.hpp>
#include <tf2_ros/transform_broadcaster.h>

#include <System.h>

class MonoNode : public rclcpp::Node
{
public:
  MonoNode()
  : Node("d1_orbslam3")
  {
    const auto vocabulary = declare_parameter<std::string>("vocabulary_file", "");
    const auto settings = declare_parameter<std::string>("settings_file", "");
    const bool viewer = declare_parameter<bool>("use_viewer", false);
    map_frame_ = declare_parameter<std::string>("map_frame", "orb_map");
    camera_frame_ = declare_parameter<std::string>("camera_frame", "orb_camera");
    publish_tf_ = declare_parameter<bool>("publish_tf", true);
    trajectory_file_ = declare_parameter<std::string>("save_trajectory_file", "");

    if (vocabulary.empty() || settings.empty()) {
      throw std::runtime_error("Set the vocabulary_file and settings_file parameters");
    }
    RCLCPP_INFO(get_logger(), "Loading the ORB vocabulary; this takes several seconds...");
    slam_ = std::make_unique<ORB_SLAM3::System>(
      vocabulary, settings, ORB_SLAM3::System::MONOCULAR, viewer);

    pose_pub_ = create_publisher<geometry_msgs::msg::PoseStamped>("orb_pose", 10);
    state_pub_ = create_publisher<std_msgs::msg::Int32>("orb_state", 10);
    tf_pub_ = std::make_unique<tf2_ros::TransformBroadcaster>(*this);
    // Keep only the newest frame: if tracking is slower than the camera, old frames are dropped.
    image_sub_ = create_subscription<sensor_msgs::msg::Image>(
      "image_raw", rclcpp::SensorDataQoS().keep_last(1),
      [this](sensor_msgs::msg::Image::ConstSharedPtr msg) {on_image(msg);});
    RCLCPP_INFO(get_logger(), "ORB-SLAM3 ready, waiting for images");
  }

  ~MonoNode() override
  {
    if (!slam_) {
      return;
    }
    slam_->Shutdown();
    if (!trajectory_file_.empty()) {
      slam_->SaveKeyFrameTrajectoryTUM(trajectory_file_);
    }
  }

private:
  void on_image(const sensor_msgs::msg::Image::ConstSharedPtr & msg)
  {
    cv_bridge::CvImageConstPtr image;
    try {
      image = cv_bridge::toCvShare(msg, "mono8");
    } catch (const cv_bridge::Exception & e) {
      RCLCPP_WARN_THROTTLE(get_logger(), *get_clock(), 5000, "Image conversion failed: %s", e.what());
      return;
    }
    const double stamp = rclcpp::Time(msg->header.stamp).seconds();
    const Sophus::SE3f camera_from_world = slam_->TrackMonocular(image->image, stamp);

    std_msgs::msg::Int32 state;
    state.data = slam_->GetTrackingState();
    state_pub_->publish(state);
    if (state.data != 2) {   // 2 = Tracking::OK
      return;
    }

    const Sophus::SE3f world_from_camera = camera_from_world.inverse();
    const Eigen::Vector3f t = world_from_camera.translation();
    const Eigen::Quaternionf q = world_from_camera.unit_quaternion();

    geometry_msgs::msg::PoseStamped pose;
    pose.header.stamp = msg->header.stamp;
    pose.header.frame_id = map_frame_;
    pose.pose.position.x = t.x();
    pose.pose.position.y = t.y();
    pose.pose.position.z = t.z();
    pose.pose.orientation.x = q.x();
    pose.pose.orientation.y = q.y();
    pose.pose.orientation.z = q.z();
    pose.pose.orientation.w = q.w();
    pose_pub_->publish(pose);

    if (publish_tf_) {
      geometry_msgs::msg::TransformStamped tf;
      tf.header = pose.header;
      tf.child_frame_id = camera_frame_;
      tf.transform.translation.x = t.x();
      tf.transform.translation.y = t.y();
      tf.transform.translation.z = t.z();
      tf.transform.rotation = pose.pose.orientation;
      tf_pub_->sendTransform(tf);
    }
  }

  std::unique_ptr<ORB_SLAM3::System> slam_;
  std::string map_frame_, camera_frame_, trajectory_file_;
  bool publish_tf_{true};
  rclcpp::Publisher<geometry_msgs::msg::PoseStamped>::SharedPtr pose_pub_;
  rclcpp::Publisher<std_msgs::msg::Int32>::SharedPtr state_pub_;
  std::unique_ptr<tf2_ros::TransformBroadcaster> tf_pub_;
  rclcpp::Subscription<sensor_msgs::msg::Image>::SharedPtr image_sub_;
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<MonoNode>());
  rclcpp::shutdown();
  return 0;
}
