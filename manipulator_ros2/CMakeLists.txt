cmake_minimum_required(VERSION 3.8)
project(manipulator_ros2)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(visualization_msgs REQUIRED)
add_executable(kinematics_node src/kinematics_node.cpp)
ament_target_dependencies(kinematics_node rclcpp sensor_msgs geometry_msgs visualization_msgs)

install(TARGETS kinematics_node DESTINATION lib/${PROJECT_NAME})
install(DIRECTORY urdf launch DESTINATION share/${PROJECT_NAME})

ament_package()
