#!/usr/bin/env bash
# rs4-tracking: D455 vehicle tracking and DJI RS4 gimbal control
# Copyright (C) 2025-2026 KETI
#
# SPDX-License-Identifier: AGPL-3.0-only
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, version 3.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.
# Velodyne Puck LITE 드라이버 실행 (라이다 192.168.10.201 <-> eth0 192.168.10.100)
# 토픽: /velodyne_packets, /velodyne_points (PointCloud2, 10Hz), /scan (LaserScan)
set -eo pipefail
source /opt/ros/jazzy/setup.bash
# 이 스크립트와 같은 폴더(레포의 lidar/)의 launch 파일 사용
exec ros2 launch "$(dirname "$(readlink -f "$0")")/vlp16-launch.py" "$@"
