# DJI RS4 CAN protocol support derived from ArduPilot
# Copyright (C) ArduPilot Development Team
# Copyright (C) 2025-2026 Jeongwon Choi, KETI
#
# SPDX-License-Identifier: GPL-3.0-or-later
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.
"""Bounded RS4 test using CAN-RS4 CRC functions and ArduPilot packet format."""
import argparse
import struct
import time
import can
from Gimbal.CAN_Send import calc_crc16, calc_crc32

seq = 0

def packet(cmd, payload):
    global seq
    seq += 1
    msg = bytearray(struct.pack('<BHBBBBBHHBB', 0xAA, 18 + len(payload), 3, 0, 0, 0, 0, seq, 0, 0x0E, cmd))
    struct.pack_into('<H', msg, 10, calc_crc16(msg[:10]))
    msg.extend(payload)
    msg.extend(struct.pack('<I', calc_crc32(msg)))
    return msg

def exchange(bus, cmd, payload, timeout=3):
    msg = packet(cmd, payload)
    print('TX', msg.hex(' '), flush=True)
    for i in range(0, len(msg), 8):
        bus.send(can.Message(arbitration_id=0x223, is_extended_id=False, data=msg[i:i+8]), timeout=0.2)
        time.sleep(0.005)
    buffers = {}
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        frame = bus.recv(timeout=0.2)
        if frame is None: continue
        print(f'RX {frame.arbitration_id:03X} {frame.data.hex(" ")}', flush=True)
        if frame.is_error_frame: continue
        buf = buffers.setdefault(frame.arbitration_id, bytearray())
        buf.extend(frame.data)
        while buf:
            if buf[0] != 0xAA:
                del buf[0]
                continue
            if len(buf) < 12: break
            size = int.from_bytes(buf[1:3], 'little') & 0x3FF
            if not 16 <= size <= 256 or calc_crc16(buf[:10]) != int.from_bytes(buf[10:12], 'little'):
                del buf[0]
                continue
            if len(buf) < size: break
            reply = bytes(buf[:size]); del buf[:size]
            if calc_crc32(reply[:-4]) != int.from_bytes(reply[-4:], 'little'): continue
            if reply[3] & 0x20 and reply[8:10] == msg[8:10]:
                print('Valid reply:', reply.hex(' '), flush=True)
                return reply
    return None

def attitude(bus):
    reply = exchange(bus, 2, b'\x01')
    if reply is None or len(reply) < 24:
        raise RuntimeError('No valid attitude reply; movement skipped.')
    if len(reply) >= 26:
        code = reply[14]; yaw, roll, pitch = struct.unpack_from('<hhh', reply, 16)
    else:
        code = reply[12]; yaw, pitch, roll = struct.unpack_from('<hhh', reply, 14)
    if code:
        raise RuntimeError(f'Attitude request failed: {code}')
    print(f'ATTITUDE yaw={yaw/10:.1f} roll={roll/10:.1f} pitch={pitch/10:.1f}', flush=True)
    return yaw / 10

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--nudge', type=float, default=0, help='Relative yaw degrees, maximum 3')
    args = ap.parse_args()
    if abs(args.nudge) > 3: ap.error('Maximum relative yaw is 3 degrees')
    with can.Bus(interface='socketcan', channel='can0') as bus:
        before = attitude(bus)
        if args.nudge:
            reply = exchange(bus, 0, struct.pack('<hhhBB', round(args.nudge*10), 0, 0, 0x0C, 20))
            if reply:
                code = reply[14] if len(reply) >= 19 else reply[12]
                print('Position command return code:', code, flush=True)
            else:
                print('Position command sent; acknowledgement missing.', flush=True)
            time.sleep(2.5)
            after = attitude(bus)
            print(f'Observed yaw change: {after-before:.1f} degrees', flush=True)
