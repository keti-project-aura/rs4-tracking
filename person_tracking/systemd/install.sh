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
# 설치: sudo bash person_tracking/systemd/install.sh   (서비스를 실행할 계정으로 로그인한 상태에서 sudo)
set -euo pipefail
DIR=$(cd "$(dirname "$0")" && pwd)
install -m 644 "$DIR/80-can0.rules" /etc/udev/rules.d/80-can0.rules
# 서비스 실행 계정과 경로: sudo를 실행한 사용자, 이 레포의 person_tracking/ 폴더
RUN_USER="${SUDO_USER:-$(id -un)}"
RUN_HOME=$(getent passwd "$RUN_USER" | cut -d: -f6)
TRACKING=$(cd "$DIR/.." && pwd)
sed -e "s|@USER@|$RUN_USER|g" -e "s|@HOME@|$RUN_HOME|g" -e "s|@TRACKING@|$TRACKING|g" \
  "$DIR/rs4-button.service" > /etc/systemd/system/rs4-button.service
chmod 644 /etc/systemd/system/rs4-button.service
udevadm control --reload-rules
systemctl daemon-reload
systemctl enable --now rs4-button.service
# 지금 연결된 can0도 바로 켜기 (이미 켜져 있으면 그대로)
if ip link show can0 >/dev/null 2>&1 && ! ip link show can0 | grep -q "state UP\|,UP"; then
  ip link set can0 type can bitrate 1000000 && ip link set can0 up
fi
systemctl --no-pager status rs4-button.service | head -5
echo "설치 완료: 버튼 로그는 ~/runlogs/button.log"
