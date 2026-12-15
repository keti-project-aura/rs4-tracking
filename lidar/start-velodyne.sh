#!/usr/bin/env bash
# Velodyne Puck LITE 드라이버 실행 (라이다 192.168.10.201 <-> eth0 192.168.10.100)
# 토픽: /velodyne_packets, /velodyne_points (PointCloud2, 10Hz), /scan (LaserScan)
set -eo pipefail
source /opt/ros/jazzy/setup.bash
# 이 스크립트와 같은 폴더(레포의 lidar/)의 launch 파일 사용
exec ros2 launch "$(dirname "$(readlink -f "$0")")/vlp16-launch.py" "$@"
