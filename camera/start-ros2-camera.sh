#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
# Use the SDK shipped with the ROS package.
export LD_LIBRARY_PATH=/opt/ros/jazzy/lib/aarch64-linux-gnu:/opt/ros/jazzy/lib
exec ros2 launch realsense2_camera rs_launch.py \
  enable_depth:=true enable_color:=true \
  depth_module.depth_profile:=640x480x30 \
  rgb_camera.color_profile:=640x480x30 \
  "$@"
