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
"""ROS 2 annotated MJPEG + local web dashboard, no video recording."""
import collections
import glob
import json
import os
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CompressedImage, PointCloud2
from std_msgs.msg import String
from std_srvs.srv import SetBool

class Bridge(Node):
    def __init__(self):
        super().__init__('person_tracker_web')
        self.condition=threading.Condition();self.jpeg=None;self.version=0;self.image_time=None
        self.tracks={};self.gimbal={};self.times=collections.deque(maxlen=60)
        self.create_subscription(CompressedImage,'/person_tracker/annotated/compressed',self.image,1)
        self.create_subscription(String,'/person_tracker/tracks',self.track,10)
        self.create_subscription(String,'/person_tracker/gimbal_status',self.state,10)
        self.client=self.create_client(SetBool,'/person_tracker/enable_gimbal')
        self.manual_pub=self.create_publisher(String,'/person_tracker/manual_cmd',10)
        # 라이다: 최신 포인트클라우드만 보관, 브라우저가 요청할 때만 변환 (보는 사람 없으면 CPU 사용 거의 없음)
        self.cloud=None;self.cloud_time=None;self.cloud_version=0;self.cloud_cache=(None,b'')
        # 라이다 구독은 브라우저가 요청할 때만: 마지막 요청 후 3초 지나면 해제 (보는 사람 없으면 수신·변환 부담 0)
        self.cloud_sub=None;self.cloud_wanted=0.
        self.create_timer(0.5,self.lidar_watch)
    def image(self,msg):
        with self.condition:
            self.jpeg=bytes(msg.data);self.image_time=time.monotonic();self.version+=1
            self.times.append(self.image_time);self.condition.notify_all()
    def track(self,msg):
        with self.condition:self.tracks=json.loads(msg.data)
    def state(self,msg):
        with self.condition:self.gimbal=json.loads(msg.data)
    def lidar_watch(self):
        want=time.monotonic()-self.cloud_wanted<3.0
        if want and self.cloud_sub is None:
            self.cloud_sub=self.create_subscription(PointCloud2,'/velodyne_points',self.lidar,qos_profile_sensor_data)
        elif not want and self.cloud_sub is not None:
            self.destroy_subscription(self.cloud_sub);self.cloud_sub=None
            with self.condition:self.cloud=None;self.cloud_cache=(None,b'')
    def lidar(self,msg):
        with self.condition:self.cloud=msg;self.cloud_time=time.monotonic();self.cloud_version+=1
    def lidar_bin(self,max_points=6000):
        """탑뷰용 이진 데이터: 헤더 float32[전체 점 수, 데이터 나이(초), 보낸 점 수, 0] + 점마다 float32[x,y,z,intensity]"""
        self.cloud_wanted=time.monotonic()
        with self.condition:msg=self.cloud;stamp=self.cloud_time;version=self.cloud_version
        if msg is None:return None
        age=time.monotonic()-stamp
        if self.cloud_cache[0]!=version:
            off={f.name:f.offset for f in msg.fields}
            raw=np.frombuffer(msg.data,np.uint8).reshape(-1,msg.point_step)
            col=lambda k:raw[:,off[k]:off[k]+4].copy().view('<f4').ravel()
            pts=np.stack([col('x'),col('y'),col('z'),col('intensity') if 'intensity' in off else np.zeros(len(raw),'<f4')],1)
            pts=pts[np.isfinite(pts).all(1)&((pts[:,0]!=0)|(pts[:,1]!=0))]
            total=len(pts)
            if total>max_points:pts=pts[::int(np.ceil(total/max_points))]
            self.cloud_cache=(version,(total,pts.astype('<f4').tobytes(),len(pts)))
        total,body,count=self.cloud_cache[1]
        return np.array([total,age,count,0],'<f4').tobytes()+body
    def snapshot(self):
        with self.condition:
            fps=(len(self.times)-1)/(self.times[-1]-self.times[0]) if len(self.times)>1 else 0
            age=time.monotonic()-self.image_time if self.image_time is not None else None
            snap={'tracks':self.tracks,'gimbal':self.gimbal,'image_age_s':age,'output_fps':fps if age is not None and age<2 else 0}
        snap['system']=system_stats();return snap
    def enable(self,enabled):
        if not self.client.wait_for_service(timeout_sec=.3):return {'success':False,'message':'추적 노드가 실행되지 않았습니다.'}
        request=SetBool.Request();request.data=enabled;done=threading.Event()
        future=self.client.call_async(request);future.add_done_callback(lambda _:done.set())
        if not done.wait(2):return {'success':False,'message':'제어 응답 시간 초과. 상태를 확인하세요.'}
        result=future.result();return {'success':result.success,'message':result.message}

_cpu_prev=None;_cpu_lock=threading.Lock()
def system_stats():
    """라즈베리파이 부하: CPU 사용률(직전 호출 대비), 평균 부하, 온도, 메모리, 팬 속도"""
    global _cpu_prev
    out={'cores':os.cpu_count()}
    try:
        with open('/proc/stat') as f:v=[int(x) for x in f.readline().split()[1:]]
        idle=v[3]+v[4];total=sum(v)
        with _cpu_lock:
            if _cpu_prev and total>_cpu_prev[0]:out['cpu']=round(100*(1-(idle-_cpu_prev[1])/(total-_cpu_prev[0])),1)
            _cpu_prev=(total,idle)
    except Exception:pass
    out['load']=[round(x,2) for x in os.getloadavg()]
    try:
        with open('/sys/class/thermal/thermal_zone0/temp') as f:out['temp']=round(int(f.read())/1000,1)
    except Exception:pass
    try:
        m={}
        with open('/proc/meminfo') as f:
            for line in f:k,v=line.split(':');m[k]=int(v.split()[0])
        out['mem']=round(100*(1-m['MemAvailable']/m['MemTotal']),1);out['mem_total_gb']=round(m['MemTotal']/1048576,1)
    except Exception:pass
    for fan in glob.glob('/sys/devices/platform/cooling_fan/hwmon/*/fan1_input'):
        try:
            with open(fan) as f:out['fan_rpm']=int(f.read())
        except Exception:pass
    return out

REPO=Path(__file__).resolve().parents[1]
SOURCE_PAGE='''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>소스 및 라이선스</title>
<body style="font-family:system-ui,sans-serif;max-width:720px;margin:40px auto;padding:0 20px;line-height:1.7;background:#0b1017;color:#e6edf5">
<h1>소스 및 라이선스</h1>
<p>Copyright (C) 2025-2026 KETI</p>
<p>이 프로그램은 GNU Affero General Public License version 3에 따라 배포되는 자유 소프트웨어입니다. 보증은 제공하지 않습니다.</p>
<p>원격 사용자는 아래 저장소에서 대응 소스(Corresponding Source)를 받을 수 있습니다.</p>
<p><a href="https://github.com/keti-project-aura/rs4-tracking" style="color:#9ec1e6">https://github.com/keti-project-aura/rs4-tracking</a></p>
<p>라이선스 전문: <a href="/LICENSE" style="color:#9ec1e6">AGPL-3.0</a> · <a href="/COPYING" style="color:#9ec1e6">GPL-3.0</a> · <a href="/NOTICE" style="color:#9ec1e6">NOTICE</a></p>
<p><a href="/" style="color:#9ec1e6">추적 화면으로 돌아가기</a></p>
</body></html>'''.encode()
bridge=None
class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*args):pass
    def send(self,data,mime,status=200):
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(data)
    def do_GET(self):
        path=self.path.split('?')[0]
        try:
            if path=='/':return self.send((Path(__file__).parent/'web/index.html').read_bytes(),'text/html; charset=utf-8')
            if path=='/source':return self.send(SOURCE_PAGE,'text/html; charset=utf-8')
            if path in ('/LICENSE','/COPYING','/NOTICE'):
                return self.send((REPO/path[1:]).read_bytes(),'text/plain; charset=utf-8')
            if path=='/api/state':return self.send(json.dumps(bridge.snapshot()).encode(),'application/json')
            if path=='/api/lidar.bin':
                data=bridge.lidar_bin()
                return self.send(data or b'No lidar','application/octet-stream' if data else 'text/plain',200 if data else 503)
            if path=='/snapshot.jpg':
                with bridge.condition:image=bridge.jpeg
                return self.send(image or b'No image','image/jpeg' if image else 'text/plain',200 if image else 503)
            if path=='/stream.mjpg':
                self.connection.settimeout(5)
                self.send_response(200);self.send_header('Content-Type','multipart/x-mixed-replace; boundary=frame')
                self.send_header('Cache-Control','no-store');self.send_header('Connection','close');self.end_headers()
                version=-1
                while rclpy.ok():
                    with bridge.condition:
                        bridge.condition.wait_for(lambda:bridge.version!=version,timeout=1)
                        if bridge.jpeg is None or bridge.version==version:continue
                        image=bridge.jpeg;version=bridge.version
                    self.wfile.write(b'--frame\r\nContent-Type: image/jpeg\r\nContent-Length: '+str(len(image)).encode()+b'\r\n\r\n'+image+b'\r\n');self.wfile.flush()
                return
            self.send(b'Not found','text/plain',404)
        except (BrokenPipeError,ConnectionResetError,TimeoutError):pass
    def do_POST(self):
        if self.path not in ('/api/control','/api/manual','/api/power'):return self.send(b'Not found','text/plain',404)
        origin=self.headers.get('Origin')
        if origin and origin!='http://'+self.headers.get('Host',''):
            return self.send(b'Origin rejected','text/plain',403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=256:raise ValueError('Invalid request length')
            data=json.loads(self.rfile.read(size))
            if self.path=='/api/power':
                # 전원 끄기: 짐벌 자동 추적을 먼저 멈춘 뒤 systemctl poweroff (sudoers 규칙 필요, 비밀번호 입력 불가)
                if data.get('action')!='poweroff':raise ValueError('action must be poweroff')
                bridge.enable(False)
                r=subprocess.run(['sudo','-n','/usr/bin/systemctl','poweroff'],capture_output=True,text=True,timeout=10)
                if r.returncode!=0:
                    msg='전원 끄기 권한이 설정되지 않았습니다. sudo bash person_tracking/systemd/install-poweroff.sh 를 한 번 실행하세요.'
                    return self.send(json.dumps({'success':False,'message':msg}).encode(),'application/json',403)
                return self.send(json.dumps({'success':True,'message':'전원을 끄는 중입니다.'}).encode(),'application/json')
            if self.path=='/api/manual':
                # 수동 조정 명령: jog(상대 이동, 축당 최대 10도) / home(기준점 복귀) / set_home(현재 위치를 기준점으로)
                cmd=data.get('cmd')
                if cmd not in ('jog','home','set_home'):raise ValueError('cmd must be jog, home or set_home')
                out={'cmd':cmd}
                if cmd=='jog':
                    for k in ('yaw','pitch'):
                        v=data.get(k,0)
                        if type(v) not in (int,float) or not -10<=v<=10:raise ValueError(f'{k} must be a number in -10..10')
                        out[k]=float(v)
                msg=String();msg.data=json.dumps(out);bridge.manual_pub.publish(msg)
                return self.send(json.dumps({'success':True,'message':'명령을 보냈습니다.'}).encode(),'application/json')
            if type(data.get('enabled')) is not bool:raise ValueError('enabled must be boolean')
            result=bridge.enable(data['enabled']);self.send(json.dumps(result).encode(),'application/json')
        except (ValueError,KeyError) as exc:self.send(json.dumps({'success':False,'message':str(exc)}).encode(),'application/json',400)
        except Exception as exc:self.send(json.dumps({'success':False,'message':str(exc)}).encode(),'application/json',503)

def main():
    global bridge
    rclpy.init();bridge=Bridge();thread=threading.Thread(target=rclpy.spin,args=(bridge,),daemon=True);thread.start()
    server=ThreadingHTTPServer(('0.0.0.0',8080),Handler);server.daemon_threads=True
    # 접속 주소 안내: 이 기기의 IP 주소들 (hostname -I)
    ips=subprocess.run(['hostname','-I'],capture_output=True,text=True).stdout.split() or ['<라즈베리파이 IP>']
    print('Live camera: '+', '.join(f'http://{ip}:8080' for ip in ips if ':' not in ip),flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close();rclpy.shutdown();thread.join(timeout=2);bridge.destroy_node()
if __name__=='__main__':main()
