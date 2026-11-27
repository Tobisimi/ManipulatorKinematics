# ManipulatorKinematics

A two-stage robotics kinematics and simulation suite built from first principles:

1. **Desktop Kinematics Simulator (`simulator_app.py`)**: A 3-tab Python/Tkinter desktop application backed by compiled C++ numerical engines (`arm.exe`, `kinematics.exe`, `kinematics3d.exe`) and Matplotlib trajectory viewers.
2. **ROS 2 Jazzy 3D Digital Twin (`manipulator_ros2/`)**: A real-time 50 Hz C++ (`rclcpp`) inverse kinematics node, URDF robot model, and RViz2 telemetry visualizer.

## 1. Desktop Kinematics Suite (Windows)

![Desktop Kinematics Simulator](media/desktop_sim.png)

- **Two-Link Planar Manipulator (`arm.cpp` / `visualise_arm.py`)**: Computes forward kinematics and joint-space interpolation for a 2-DOF arm.
- **2D Homogeneous Transformations (`kinematics.cpp` / `visualise.py`)**: Executes translation, pivot rotation, and composite $SE(2)$ transformations.
- **3D Homogeneous Transformations (`kinematics3d.cpp` / `visualise3d.py`)**: Executes 3D translations and Roll-Pitch-Yaw ($R_x, R_y, R_z$) rotations about arbitrary pivots in $SE(3)$.

### Run Locally

    python simulator_app.py

## 2. ROS 2 Jazzy Digital Twin (`manipulator_ros2/`)

![ROS 2 rqt_graph and RViz2 Simulation](manipulator_ros2/media/sim_rqt_rviz.png)

Watch the live ROS 2 RViz2 simulation demo here:

https://github.com/user-attachments/assets/a35852b3-abaf-4919-bf79-1c3fd7afa6df


See [`manipulator_ros2/README.md`](manipulator_ros2/README.md) for full build instructions, node architecture, and live `/target_point` ROS 2 topic commands.
