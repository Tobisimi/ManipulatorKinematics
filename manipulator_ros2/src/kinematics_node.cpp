#include <algorithm>
#include <chrono>
#include <cmath>
#include <deque>
#include <memory>
#include "geometry_msgs/msg/point.hpp"
#include "rclcpp/rclcpp.hpp"
#include "sensor_msgs/msg/joint_state.hpp"
#include "visualization_msgs/msg/marker.hpp"
using namespace std::chrono_literals;
class KinematicsNode : public rclcpp::Node {
public:
  KinematicsNode() : Node("kinematics_node") {
    joint_pub_ = create_publisher<sensor_msgs::msg::JointState>("/joint_states", 10);
    trail_pub_ = create_publisher<visualization_msgs::msg::Marker>("/end_effector_trail", 10);
    target_pub_ = create_publisher<visualization_msgs::msg::Marker>("/target_marker", 10);
    target_sub_ = create_subscription<geometry_msgs::msg::Point>(
      "/target_point", 10, std::bind(&KinematicsNode::on_target, this, std::placeholders::_1));
    timer_ = create_wall_timer(20ms, std::bind(&KinematicsNode::update, this));
    RCLCPP_INFO(get_logger(), "FK/IK + Trail + /target_point ready.");
  }
private:
  void on_target(const geometry_msgs::msg::Point::SharedPtr msg) {
    if (msg->z < 0.0) {
      auto_mode_ = true;
      trail_.clear();
      RCLCPP_INFO(get_logger(), "Resumed autonomous circle trajectory.");
      return;
    }
    double r = std::hypot(msg->x, msg->y);
    double clamped_r = std::clamp(r, 0.055, 0.545);
    double ang = (r > 1e-6) ? std::atan2(msg->y, msg->x) : 0.0;
    goal_x_ = clamped_r * std::cos(ang);
    goal_y_ = clamped_r * std::sin(ang);
    auto_mode_ = false;
    if (std::abs(r - clamped_r) > 1e-3)
      RCLCPP_WARN(get_logger(), "Clamped to workspace: (%.2f, %.2f)", goal_x_, goal_y_);
    else
      RCLCPP_INFO(get_logger(), "Moving to target: (%.2f, %.2f)", goal_x_, goal_y_);
  }

  void update() {
    if (auto_mode_) {
      cur_x_ = 0.32 + 0.12 * std::cos(t_);
      cur_y_ = 0.12 * std::sin(t_);
      t_ += 0.03;
    } else {
      cur_x_ += 0.08 * (goal_x_ - cur_x_);
      cur_y_ += 0.08 * (goal_y_ - cur_y_);
    }
    const double L1 = 0.30, L2 = 0.25;
    double r2 = cur_x_ * cur_x_ + cur_y_ * cur_y_;
    double c2 = std::clamp((r2 - L1 * L1 - L2 * L2) / (2.0 * L1 * L2), -1.0, 1.0);
    double th2 = std::atan2(std::sqrt(std::max(0.0, 1.0 - c2 * c2)), c2);
    double th1 = std::atan2(cur_y_, cur_x_) - std::atan2(L2 * std::sin(th2), L1 + L2 * std::cos(th2));
    double fk_x = L1 * std::cos(th1) + L2 * std::cos(th1 + th2);
    double fk_y = L1 * std::sin(th1) + L2 * std::sin(th1 + th2);
    auto now = get_clock()->now();
    sensor_msgs::msg::JointState js;
    js.header.stamp = now;
    js.name = {"shoulder_joint", "elbow_joint"};
    js.position = {th1, th2};
    joint_pub_->publish(js);

    geometry_msgs::msg::Point pt;
    pt.x = fk_x; pt.y = fk_y; pt.z = 0.05;
    trail_.push_back(pt);
    if (trail_.size() > 160) trail_.pop_front();
    visualization_msgs::msg::Marker line;
    line.header.frame_id = "base_link"; line.header.stamp = now;
    line.ns = "ee_trail"; line.id = 0;
    line.type = visualization_msgs::msg::Marker::LINE_STRIP;
    line.action = visualization_msgs::msg::Marker::ADD;
    line.scale.x = 0.008;
    line.color.r = 0.1f; line.color.g = 0.95f; line.color.b = 0.85f; line.color.a = 1.0f;
    line.points.assign(trail_.begin(), trail_.end());
    trail_pub_->publish(line);

    visualization_msgs::msg::Marker dot;
    dot.header.frame_id = "base_link"; dot.header.stamp = now;
    dot.ns = "target"; dot.id = 1;
    dot.type = visualization_msgs::msg::Marker::SPHERE;
    dot.action = visualization_msgs::msg::Marker::ADD;
    dot.pose.position.x = auto_mode_ ? cur_x_ : goal_x_;
    dot.pose.position.y = auto_mode_ ? cur_y_ : goal_y_;
    dot.pose.position.z = 0.05;
    dot.scale.x = 0.03; dot.scale.y = 0.03; dot.scale.z = 0.03;
    dot.color.r = 1.0f; dot.color.g = 0.2f; dot.color.b = 0.35f; dot.color.a = 1.0f;
    target_pub_->publish(dot);
  }
  rclcpp::Publisher<sensor_msgs::msg::JointState>::SharedPtr joint_pub_;
  rclcpp::Publisher<visualization_msgs::msg::Marker>::SharedPtr trail_pub_, target_pub_;
  rclcpp::Subscription<geometry_msgs::msg::Point>::SharedPtr target_sub_;
  rclcpp::TimerBase::SharedPtr timer_;
  std::deque<geometry_msgs::msg::Point> trail_;
  double t_{0.0}, cur_x_{0.44}, cur_y_{0.0}, goal_x_{0.44}, goal_y_{0.0};
  bool auto_mode_{true};
};
int main(int argc, char **argv) {
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<KinematicsNode>());
  rclcpp::shutdown();
  return 0;
}
