#!/usr/bin/env bash
set -euo pipefail
sudo apt-get install -y can-utils
sudo ip link set can0 down
sudo ip link set can0 type can bitrate 1000000
sudo ip link set can0 up
ip -details -statistics link show can0
