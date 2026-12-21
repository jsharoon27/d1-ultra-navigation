cmake_minimum_required(VERSION 3.8)
project(d1_orbslam3)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

# Where ORB-SLAM3 was built (the folder holding lib/libORB_SLAM3.so). Build it first with
# its own build.sh; see ORB_SLAM3/Thirdparty/guides/README.md.
set(ORB_SLAM3_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../ORB_SLAM3" CACHE PATH "ORB-SLAM3 folder")
get_filename_component(ORB_SLAM3_ROOT "${ORB_SLAM3_ROOT}" REALPATH)
set(ORB_SLAM3_LIB "${ORB_SLAM3_ROOT}/lib/libORB_SLAM3.so")
if(NOT EXISTS "${ORB_SLAM3_LIB}")
  message(FATAL_ERROR
    "ORB-SLAM3 is not built: ${ORB_SLAM3_LIB} not found.\n"
    "Build it with ORB_SLAM3/build.sh, or pass -DORB_SLAM3_ROOT=/path/to/ORB_SLAM3.")
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(std_msgs REQUIRED)
find_package(cv_bridge REQUIRED)
find_package(tf2_ros REQUIRED)
find_package(OpenCV 4.4 REQUIRED)
find_package(Eigen3 3.1.0 REQUIRED)
find_package(Pangolin REQUIRED)

add_executable(mono_node src/mono_node.cpp)
target_include_directories(mono_node PRIVATE
  ${ORB_SLAM3_ROOT}
  ${ORB_SLAM3_ROOT}/include
  ${ORB_SLAM3_ROOT}/include/CameraModels
  ${ORB_SLAM3_ROOT}/Thirdparty/Sophus
  ${EIGEN3_INCLUDE_DIR}
  ${Pangolin_INCLUDE_DIRS}
  ${OpenCV_INCLUDE_DIRS})
target_link_libraries(mono_node
  ${ORB_SLAM3_LIB}
  ${ORB_SLAM3_ROOT}/Thirdparty/DBoW2/lib/libDBoW2.so
  ${ORB_SLAM3_ROOT}/Thirdparty/g2o/lib/libg2o.so
  ${OpenCV_LIBS}
  ${Pangolin_LIBRARIES}
  -lboost_serialization
  -lcrypto)
# ORB-SLAM3 is compiled with -march=native; match it so Eigen types have the same layout.
target_compile_options(mono_node PRIVATE -march=native -Wno-deprecated-declarations)
ament_target_dependencies(mono_node
  rclcpp sensor_msgs geometry_msgs std_msgs cv_bridge tf2_ros)

install(TARGETS mono_node DESTINATION lib/${PROJECT_NAME})
install(DIRECTORY launch config DESTINATION share/${PROJECT_NAME})

ament_package()
