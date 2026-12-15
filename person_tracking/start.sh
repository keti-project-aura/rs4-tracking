#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
# 스크립트가 있는 폴더(레포의 person_tracking/) 기준으로 실행
cd "$(dirname "$(readlink -f "$0")")"
export OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1
export PYTHONUNBUFFERED=1
exec .venv/bin/python -m rs4_person_tracker.node "$@"
