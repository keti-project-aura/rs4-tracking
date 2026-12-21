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
# can0 진단: 짐벌 신호(0x426)가 보일 때만 자세 조회(읽기 전용)를 보내고 에러 종류를 기록
# 사용: bash diag_can.sh   (sudo 비밀번호 1회)
# 레포의 gimbal_can/ 폴더 기준으로 실행
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
LOG="$PWD/diag.log"
# python-can이 설치된 파이썬: 기본은 person_tracking/.venv, 없으면 PY 환경변수 또는 python3
PY="${PY:-$(ls ../person_tracking/.venv/bin/python 2>/dev/null || echo python3)}"
: > "$LOG"
sudo -v || exit 1   # 비밀번호 1회 입력 후 캐시

restart() {  # can0 재시작 + 샘플 포인트 + 버스 에러 기록 켜기
  sudo ip link set can0 down
  # 버스 에러 기록은 어댑터가 지원할 때만 켬 (미지원이면 기본 설정)
  sudo ip link set can0 type can bitrate 1000000 sample-point "$1" berr-reporting on 2>/dev/null || sudo ip link set can0 type can bitrate 1000000 sample-point "$1" || return 1
  sudo ip link set can0 up || { echo "can0 켜기 실패: 어댑터 USB를 다시 꽂아주세요" | tee -a "$LOG"; exit 2; }
  sleep 0.3
}

summary() {  # candump 파일에서 에러 종류 요약
  grep -A6 ERRORFRAME "$1" | grep -vE "ERRORFRAME|^--|^ *can0" | sed 's/^[ \t]*//' | sort | uniq -c | sort -rn | head -6 | sed 's/^/      /'
}

for sp in 0.875 0.75; do
  for i in 1 2 3; do
    restart "$sp" || { echo "SP=$sp 설정 실패" | tee -a "$LOG"; continue; }
    # 1) 듣기만 2초: 짐벌이 버스에 있는지 확인 (송신 없음 -> 에러 안 쌓임)
    timeout 2 candump -e can0 > /tmp/listen.txt 2>&1
    g=$(grep -c " 426 " /tmp/listen.txt); le=$(grep -c ERRORFRAME /tmp/listen.txt)
    if [ "$g" -eq 0 ]; then
      echo "SP=$sp #$i | 짐벌 신호 없음 (2초 수신 0개, 수신 에러 $le개) -> 조회 생략" | tee -a "$LOG"
      summary /tmp/listen.txt | tee -a "$LOG"
      sleep 1; continue
    fi
    # 2) 짐벌이 보이면 자세 조회
    timeout 5 candump -e can0 > /tmp/cd.txt 2>&1 &
    sleep 0.3
    timeout 6 "$PY" gimbal_check.py > /tmp/gc.txt 2>&1
    wait
    att=$(grep -m1 ATTITUDE /tmp/gc.txt || echo "응답 없음")
    r=$(grep -c " 222 " /tmp/cd.txt); e=$(grep -c ERRORFRAME /tmp/cd.txt)
    st=$(ip -details link show can0 | grep -oE "can state [A-Z-]+" | cut -d" " -f3)
    echo "SP=$sp #$i | 짐벌신호 $g개 | $att | 응답0x222:$r | 상태:$st | 에러 $e개" | tee -a "$LOG"
    summary /tmp/cd.txt | tee -a "$LOG"
    # 에러가 쌓였으면 재시작 시 어댑터가 멈추므로 여기서 종료
    if [ "$st" != "ERROR-ACTIVE" ]; then echo "== can0 에러 상태 -> 진단 중단 (어댑터 보호)" | tee -a "$LOG"; exit 0; fi
  done
done
echo "== 완료" | tee -a "$LOG"
