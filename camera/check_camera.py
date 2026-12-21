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
import pyrealsense2 as rs
ctx = rs.context()
devices = ctx.query_devices()
if len(devices) == 0:
    raise SystemExit('No accessible RealSense device. Install udev rules and reconnect USB.')
for dev in devices:
    for key in [rs.camera_info.name, rs.camera_info.serial_number, rs.camera_info.firmware_version, rs.camera_info.usb_type_descriptor]:
        if dev.supports(key):
            print(f'{key}: {dev.get_info(key)}')
pipeline = rs.pipeline(ctx)
config = rs.config()
config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 15)
try:
    pipeline.start(config)
    for _ in range(15):
        frames = pipeline.wait_for_frames(10000)
    depth = frames.get_depth_frame()
    print(f'Depth streaming OK: {depth.get_width()}x{depth.get_height()}, frame={depth.get_frame_number()}')
finally:
    try:
        pipeline.stop()
    except RuntimeError:
        pass
