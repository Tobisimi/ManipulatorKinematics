# manipulator_ros2

A ROS 2 Jazzy C++ simulation and 3D digital twin for a 2-DOF planar robotic manipulator ($L_1 = 0.30\text{ m}$, $L_2 = 0.25\text{ m}$).

![ROS 2 rqt_graph and RViz2 Simulation](media/sim_rqt_rviz.png)

Watch the live ROS 2 RViz2 simulation demo here:

https://github.com/user-attachments/assets/a35852b3-abaf-4919-bf79-1c3fd7afa6df


## Architecture

- **URDF Model (`urdf/two_link_arm.urdf`)**: Defines `base_link`, `shoulder_joint`, `link_1`, `elbow_joint`, `link_2`, and `end_effector`.
- **C++ Kinematics Node (`src/kinematics_node.cpp`)**: 50 Hz `rclcpp` node solving closed-form 2-link analytical IK and FK verification with workspace clamping ($0.055\text{ m} \le r \le 0.545\text{ m}$).
- **RViz2 Visualization (`launch/sim.launch.py`)**: Launches `robot_state_publisher`, `kinematics_node`, and `rviz2` with `/end_effector_trail` and `/target_marker`.

## Build and Run

    cd ~/ros2_ws
    colcon build --packages-select manipulator_ros2
    source install/setup.bash
    ros2 launch manipulator_ros2 sim.launch.py

## Live Target Commands

Move to a target $(x, y)$ coordinate in meters:

    ros2 topic pub --once /target_point geometry_msgs/msg/Point "{x: 0.20, y: 0.35, z: 0.0}"

Resume autonomous circular trajectory:

    ros2 topic pub --once /target_point geometry_msgs/msg/Point "{x: 0.0, y: 0.0, z: -1.0}"
