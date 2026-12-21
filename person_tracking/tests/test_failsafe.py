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
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from rs4_person_tracker.node import PersonTracker
from rs4_person_tracker.control import Servo

class FailSafeTests(unittest.TestCase):
    def node(self):
        return SimpleNamespace(enabled=True,fault=None,lock=threading.Lock(),
            result=({'target_visible':True,'confirmed':True,'error_x':.5,'error_y':0.,'target_id':1},object(),0),
            frame_age=lambda *a:.1,param=lambda k:.6,gimbal=Mock(),servo=Servo(0,0),
            fx_ratio=.8,fy_ratio=1.1,control_pub=Mock(),get_logger=lambda:Mock(),motion_active=False,control_target_id=1)
    def test_stale_image_never_moves(self):
        n=self.node();n.frame_age=lambda *a:1.
        PersonTracker.control(n);n.gimbal.position.assert_not_called();n.gimbal.attitude.assert_not_called()
    def test_no_target_never_moves(self):
        n=self.node();n.result[0]['target_visible']=False
        PersonTracker.control(n);n.gimbal.position.assert_not_called()
    def test_unconfirmed_id_never_moves(self):
        n=self.node();n.result[0]['confirmed']=False
        PersonTracker.control(n);n.gimbal.position.assert_not_called()
    def test_disabled_never_moves(self):
        n=self.node();n.enabled=False
        PersonTracker.control(n);n.gimbal.position.assert_not_called()
    def test_can_error_latches_disabled(self):
        n=self.node();n.gimbal.attitude.side_effect=RuntimeError('timeout')
        PersonTracker.control(n);self.assertFalse(n.enabled);self.assertEqual(n.fault,'timeout')
    def test_frame_ages_during_feedback(self):
        n=self.node();n.gimbal.attitude.return_value=(0.,0.,0.)
        n.frame_age=Mock(side_effect=[.1,.9])
        PersonTracker.control(n);n.gimbal.position.assert_not_called()
    def test_normal_tracking_moves_bounded(self):
        n=self.node();n.gimbal.attitude.return_value=(0.,0.,0.)
        PersonTracker.control(n);n.gimbal.position.assert_called_once()
        yaw,pitch=n.gimbal.position.call_args.args
        self.assertGreater(yaw,0);self.assertLessEqual(yaw,.8);self.assertEqual(pitch,0)
    def test_external_motion_outside_envelope_stops(self):
        n=self.node();n.gimbal.attitude.return_value=(80.,0.,0.)
        PersonTracker.control(n);self.assertFalse(n.enabled);n.gimbal.position.assert_not_called()

if __name__=='__main__':unittest.main()
