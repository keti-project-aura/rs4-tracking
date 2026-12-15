#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
cd /home/ubicomp/person_tracking
exec .venv/bin/python web_server.py
