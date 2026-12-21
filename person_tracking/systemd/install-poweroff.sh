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
# 설치: sudo bash person_tracking/systemd/install-poweroff.sh   (웹 서버를 실행할 계정으로 로그인한 상태에서 sudo)
# 웹 화면 「전원 끄기」 버튼이 동작하도록 systemctl poweroff 하나만 비밀번호 없이 허용
set -euo pipefail
DIR=$(cd "$(dirname "$0")" && pwd)
RUN_USER="${SUDO_USER:-$(id -un)}"
TMP=$(mktemp)
sed "s|@USER@|$RUN_USER|g" "$DIR/rs4-poweroff.sudoers" > "$TMP"
visudo -cf "$TMP"   # 문법 검사 통과한 경우에만 설치
install -m 440 -o root -g root "$TMP" /etc/sudoers.d/rs4-poweroff
rm -f "$TMP"
visudo -c
echo "설치 완료: 웹 화면의 전원 끄기 버튼을 쓸 수 있어요."
