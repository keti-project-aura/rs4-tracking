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
# MAVLink 짐벌 브리지 실행 (PX4 ↔ RS4). 추가 인자는 ROS 파라미터로 전달
#   기본: 파이 GPIO UART(/dev/ttyAMA0, 921600)
#   배선 없이 시험: ./start-bridge.sh --ros-args -p mavlink_url:=udpin:127.0.0.1:14560
set -eo pipefail
source /opt/ros/jazzy/setup.bash
# 스크립트가 있는 폴더(레포의 person_tracking/) 기준으로 실행
cd "$(dirname "$(readlink -f "$0")")"
export PYTHONUNBUFFERED=1
exec .venv/bin/python -m rs4_person_tracker.mavlink_bridge "$@"
