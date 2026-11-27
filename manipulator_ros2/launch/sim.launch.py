import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    pkg_share = get_package_share_directory('manipulator_ros2')
    urdf_path = os.path.join(pkg_share, 'urdf', 'two_link_arm.urdf')
    with open(urdf_path, 'r') as infp:
        robot_desc = infp.read()
    return LaunchDescription([
        Node(package='robot_state_publisher', executable='robot_state_publisher', parameters=[{'robot_description': robot_desc}]),
        Node(package='manipulator_ros2', executable='kinematics_node', output='screen'),
        Node(package='rviz2', executable='rviz2')
    ])
