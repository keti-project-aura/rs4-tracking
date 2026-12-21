# onAI-Gimbal
Gimbal 제어 코드

# D455 기반 차량 자동 추적 짐벌 (DJI RS4 + Raspberry Pi 5)

OnAI 프로젝트의 드론 탑재용 짐벌 제어 코드입니다.  
Intel RealSense D455 카메라 영상에서 YOLOv8n으로 차량(승용차·오토바이·버스·트럭)을 검출·추적하고,
CAN 통신으로 DJI RS4 짐벌을 회전시켜 대상을 화면 중앙에 유지합니다.

---

## 프로젝트 개요

- DJI RS4 짐벌을 CAN 통신(SocketCAN)으로 제어
- D455 RGB 영상 + YOLOv8n(NCNN) + ByteTrack으로 차량 검출 및 ID 추적
- 차량 위치 오차 → 각속도 → 0.2초 단위 위치 명령으로 변환해 부드럽게 회전
- 웹 화면에서 추적 영상 확인, 자동 추적 시작/중지, 수동 조정
- GPIO 버튼으로 현장에서 추적 시작/중지, 부저로 상태 알림
- PX4 드론과 ROS 2(uXRCE-DDS)로 통신하는 테스트 패키지 포함

---

## 시스템 구성

```
D455 ──USB──▶ Raspberry Pi 5 ──CAN(1Mbps)──▶ DJI RS4 짐벌
              (Ubuntu 24.04, ROS 2 Jazzy)
                 │  ├─ GPIO17: 시작/중지 버튼
                 │  └─ GPIO27: 부저
                 └──uXRCE-DDS──▶ PX4 비행 컨트롤러
```

| 구성 요소           | 설명                                        |
|---------------------|---------------------------------------------|
| 컴퓨터              | Raspberry Pi 5, Ubuntu 24.04, ROS 2 Jazzy   |
| 카메라              | Intel RealSense D455 (RGB/Depth 640x480, 30fps) |
| 짐벌                | DJI RS4                                     |
| USB-CAN Adapter     | CANable Nano v1.0 (gs_usb, `can0`)          |
| 종단 저항           | 120Ω 2개                                    |
| 짐벌 커넥터         | 3D 프린팅 자작 커넥터 + Pogo Pin (`gimbal_can/hardware/`) |
| 버튼 / 부저         | GPIO17(핀 11)–GND(핀 9) / GPIO27(핀 13)–GND(핀 14) |

<img src="gimbal_can/docs/HW_Config.png" width="500"/>

---

## 폴더 구성

```
rs4-tracking/
├── gimbal_can/                  # DJI RS4 CAN 제어 (기반: Jungoari/CAN-RS4)
│   ├── Gimbal/CAN_Send.py       # 짐벌 각도 명령 송신, DJI CRC16/CRC32
│   ├── gimbal_check.py          # 자세 조회, 소각도(±3도) 이동 테스트
│   ├── setup-can.sh             # can0 1Mbps 활성화
│   ├── tools/diag_can.sh        # CAN 버스 진단
│   ├── ardupilot-reference.lua  # 참고: ArduPilot DJI RS2 드라이버
│   ├── docs/                    # 프로토콜·배선 사진
│   └── hardware/                # 자작 커넥터 STL
├── person_tracking/             # D455 차량 추적 + 짐벌 자동 제어 (ROS 2 노드)
│   ├── rs4_person_tracker/
│   │   ├── node.py              # 메인 노드: 검출 → 추적 → 짐벌 명령
│   │   ├── control.py           # 오차 → 속도 제어 (가속도·속도 제한)
│   │   ├── gimbal.py            # 짐벌 CAN 인터페이스 (응답 CRC 검증)
│   │   ├── mavlink_bridge.py    # PX4 ↔ RS4 MAVLink 짐벌 브리지 (Gimbal Protocol v2)
│   │   ├── bridge_gimbal.py     # 추적 노드가 브리지를 거쳐 짐벌을 쓰는 어댑터
│   │   └── dji_protocol.py      # DJI 패킷/CRC
│   ├── web_server.py, web/      # 실시간 웹 화면 (8080 포트)
│   ├── gpio_button.py           # GPIO 버튼으로 추적 시작/중지
│   ├── buzzer.py                # 부저 알림
│   ├── start-bridge.sh          # MAVLink 짐벌 브리지 실행
│   ├── tools/fake_px4.py        # 배선 없이 브리지를 시험하는 PX4 흉내
│   ├── systemd/                 # 부팅 시 버튼 서비스·can0 자동 활성화
│   ├── tests/                   # 제어·안전장치 테스트
│   └── README.md                # 추적 노드 상세 설명 (파라미터, 토픽)
├── camera/                      # D455 ROS 2 카메라 실행·점검
├── lidar/                       # Velodyne VLP-16(Puck LITE) 드라이버 실행
└── drone/
    ├── px4_ros2_interface/      # PX4 ↔ ROS 2 구독·Offboard 테스트 패키지
    └── params/mav.parm          # 기체 PX4 파라미터 백업 (Hexa X, 12S)
```

---

## CAN 프로토콜 형식

<img src="gimbal_can/docs/CAN_Protocol.png" width="500"/>

| 항목               | 값                           |
|--------------------|------------------------------|
| CAN ID (송신)      | `0x223`                      |
| CAN ID (응답)      | `0x222`                      |
| 전송 속도          | `1 Mbps`                     |
| 오류 검출 방식     | DJI 자체 CRC16 / CRC32       |
| 데이터 전송 구조   | 8바이트 분할 전송            |

---

## 설치

Raspberry Pi 5 + Ubuntu 24.04 + ROS 2 Jazzy가 설치된 상태를 기준으로 합니다.
저장소는 어느 위치에 받아도 동작합니다. 모든 스크립트가 저장소 안의 상대 경로를 사용합니다.

```bash
# 0. 저장소 받기
git clone https://github.com/keti-project-aura/rs4-tracking.git
cd rs4-tracking

# 1. 시스템 패키지: D455·라이다 ROS 드라이버, CAN 도구
sudo apt install ros-jazzy-realsense2-camera ros-jazzy-velodyne can-utils

# 2. CAN 어댑터 활성화 (1Mbps)
bash gimbal_can/setup-can.sh

# 3. Python 환경 (ROS의 rclpy·numpy를 함께 쓰도록 --system-site-packages)
cd person_tracking
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements-lock.txt

# 4. YOLOv8n 모델을 models/yolov8n.pt 로 내려받은 뒤 NCNN 변환 → models/yolov8n_ncnn_model/
mkdir -p models
curl -L -o models/yolov8n.pt https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n.pt
.venv/bin/python export_model.py
cd ..

# 5. (선택) 부팅 시 버튼 서비스 + can0 자동 활성화, 웹 화면 전원 끄기 버튼 권한
sudo bash person_tracking/systemd/install.sh
sudo bash person_tracking/systemd/install-poweroff.sh
```

> 모델 파일(`*.pt`, NCNN 변환본)은 용량 문제로 저장소에 포함하지 않습니다.  
> 5번 설치 스크립트는 `sudo`를 실행한 계정과 현재 저장소 위치를 자동으로 서비스에 적용합니다.
> 저장소 위치를 옮겼다면 다시 실행하세요.  
> 라이다는 `eth0`을 `192.168.10.100/24`로 두고 라이다 IP `192.168.10.201`을 기준으로 설정되어 있습니다
> (`lidar/VLP16-driver-params.yaml`).

---

## 실행 방법

모든 명령은 저장소 최상위 폴더(`rs4-tracking/`)에서 실행합니다.

1. 짐벌 연결 확인 (자세 조회만, 움직이지 않음 / `--nudge 3` 을 붙이면 yaw만 3도 이동)
   ```bash
   person_tracking/.venv/bin/python gimbal_can/gimbal_check.py
   ```
2. D455 카메라 노드 실행
   ```bash
   bash camera/start-ros2-camera.sh
   bash lidar/start-velodyne.sh        # 라이다 사용 시 (웹 화면 3D 표시)
   ```
3. 차량 추적 + 짐벌 자동 제어
   ```bash
   person_tracking/start.sh --ros-args -p enable_gimbal:=true
   ```
4. 웹 화면: `person_tracking/start-web.sh` 실행 후 `http://<라즈베리파이 IP>:8080` 접속
5. 실행 중 짐벌 제어 끄기/켜기
   ```bash
   ros2 service call /person_tracker/enable_gimbal std_srvs/srv/SetBool '{data: false}'
   ```

버튼으로 사용할 경우 설치 5번을 한 번 실행하면 부팅 시 버튼 대기 서비스가 자동으로 켜집니다.
짧게 누르면 카메라·라이다·추적기·웹 화면을 켜고 추적을 시작하고, 2초 이상 누르면 중지합니다.
로그는 `~/runlogs/`에 남습니다.

세부 파라미터(속도, 이득, 이동 범위)와 ROS 토픽은 [`person_tracking/README.md`](person_tracking/README.md)를 참고하세요.

---

## 드론 연동 (PX4)

```bash
# ros2 워크스페이스 src/ 에 px4_msgs 와 함께 배치 후
colcon build --packages-select px4_ros2_interface
ros2 run px4_ros2_interface px4_subscriber   # 자세·위치·상태 구독
ros2 run px4_ros2_interface offboard_test    # Offboard 위치 명령 테스트
```

> `offboard_test`는 실제 기체에 위치 명령을 보냅니다. 반드시 프로펠러를 제거하거나 시뮬레이터에서 먼저 확인하세요.

---

## PX4 MAVLink 짐벌 연동 (개발 중)

RS4를 PX4 표준 짐벌(MAVLink Gimbal Protocol v2)로 등록합니다. 파이의 `mavlink_bridge.py`가
**짐벌 장치**(compid 154) 역할로 PX4 짐벌 매니저의 명령을 CAN으로 바꾸고, 차량 추적기는
**매니저 클라이언트**(compid 191)로 PX4에 각도를 요청합니다. QGC·조종기·미션·추적기가 PX4 한 곳에서 조정됩니다.

```
QGC·조종기·미션 ─▶ PX4 짐벌 매니저 ─UART MAVLink─▶ 파이 mavlink_bridge ─CAN─▶ RS4
차량 추적 노드 ─ROS 2─▶ mavlink_bridge ─(GIMBAL_MANAGER_SET_PITCHYAW)─▶ PX4
```

| 단계 | 내용 |
|------|------|
| 배선 | 파이 핀 8(TX) → 픽스호크 TELEM RX, 핀 10(RX) ← TELEM TX, GND 공통 (둘 다 3.3V) |
| 파이 UART | `/boot/firmware/config.txt`에 `dtparam=uart0=on` 추가 후 재부팅 → `/dev/ttyAMA0` |
| PX4 파라미터 | `MNT_MODE_IN=4`(Gimbal v2), `MNT_MODE_OUT=2`(Gimbal v2), 해당 TELEM의 `MAV_x_CONFIG`·`MAV_x_MODE=Onboard`·`SER_TELx_BAUD=921600`, 재부팅 |
| 브리지 실행 | `person_tracking/start-bridge.sh` (부팅 자동 실행: `sudo bash person_tracking/systemd/install-bridge.sh`) |
| 추적 노드 | `person_tracking/start.sh --ros-args -p enable_gimbal:=true -p gimbal_backend:=mavlink` |

- 브리지가 CAN을 독점합니다. 브리지를 쓰는 동안 추적 노드는 반드시 `gimbal_backend:=mavlink`로 실행하세요(기본값 `can`은 직접 제어).
- 각도 기준: 기체 기준(yaw 0 = 기체 앞). 브리지 시작 시 RS4 yaw를 정면으로 잡습니다(`yaw_zero_deg`로 고정 가능). 방향이 반대면 `yaw_sign`/`pitch_sign`을 바꾸세요.
- 배선 없이 시험: `start-bridge.sh --ros-args -p mavlink_url:=udpin:127.0.0.1:14560` 실행 후 `python3 person_tracking/tools/fake_px4.py --sequence`
- 실기 점검: QGC MAVLink 콘솔에서 `gimbal status`, QGC 짐벌 조작 화면

---

## 기술 스택

- **Physical Layer**: CANable Nano, 120Ω 종단저항, D455 (USB 3)
- **Kernel Layer**: SocketCAN, Linux GPIO v2 uAPI
- **Middleware**: ROS 2 Jazzy, realsense2_camera, px4_msgs / uXRCE-DDS
- **Application Layer**: Python, `python-can`, Ultralytics YOLOv8n (NCNN), ByteTrack

---

# Contributors

- Jeongwon Choi, Ubicomp Lab, SCH Univ.

---

# License

이 저장소의 결합 저작물은 **GNU Affero General Public License v3.0 (AGPL-3.0)** 으로 배포합니다.
Ultralytics YOLOv8 코드와 모델을 사용하므로, 배포하거나 네트워크로 제공할 때 전체 대응 소스를 AGPL-3.0으로 제공해야 합니다.

- 전문: [`LICENSE`](LICENSE)
- 구성 요소별 고지: [`NOTICE`](NOTICE)
- 소스: https://github.com/keti-project-aura/rs4-tracking

짐벌 CAN 프로토콜 코드는 ArduPilot GPLv3 드라이버를 기반으로 하며, 해당 파일은 GPL-3.0-or-later를 유지합니다.
AGPL-3.0 제13조에 따라 AGPL 저작물과 GPLv3 저작물을 결합해 배포할 수 있습니다.

- [Jungoari/CAN-RS4](https://github.com/Jungoari/CAN-RS4)
- [ArduPilot mount-djirs2-driver.lua](https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_Scripting/drivers/mount-djirs2-driver.lua)
- GPL 전문: [`COPYING`](COPYING)

Ultralytics YOLOv8 코드/모델과 Ultralytics ByteTrack 구현은 AGPL-3.0을 따릅니다.
웹 화면(8080 포트)을 네트워크로 제공하는 경우, 원격 사용자가 대응 소스를 받을 수 있어야 합니다.
