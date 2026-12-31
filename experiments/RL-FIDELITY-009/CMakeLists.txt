cmake_minimum_required(VERSION 3.16)
project(op3_response LANGUAGES CXX)
find_package(gz_sim_vendor REQUIRED)
find_package(gz-sim8 REQUIRED)
find_package(gz_ros2_control REQUIRED)
find_package(pluginlib REQUIRED)
find_package(gz-plugin2 REQUIRED COMPONENTS register)
add_library(response SHARED response.cpp)
target_compile_features(response PRIVATE cxx_std_17)
target_link_libraries(response PRIVATE gz_ros2_control::gz_hardware_plugins
  gz-plugin2::register pluginlib::pluginlib)
find_path(GZ_CONTROL_HEADERS gz_ros2_control/gz_system_interface.hpp
  HINTS "${gz_ros2_control_DIR}/../../../include/gz_ros2_control" REQUIRED)
target_include_directories(response PRIVATE ${GZ_CONTROL_HEADERS})
