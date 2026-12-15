#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
# 스크립트가 있는 폴더(레포의 person_tracking/) 기준으로 실행
cd "$(dirname "$(readlink -f "$0")")"
exec .venv/bin/python web_server.py
