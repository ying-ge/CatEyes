# 快速开始指南

## 前置要求

### 硬件要求
- 树莓派 4B (推荐) 或 Jetson Nano
- 树莓派摄像头模块或USB摄像头
- HC-SR04 超声波传感器
- 振动马达和蜂鸣器
- 必要的电阻和连接线

### 软件要求
- Python 3.7+
- Raspberry Pi OS 或 Ubuntu
- 已安装 pip

## 安装步骤

### 1. 克隆或下载项目

```bash
cd /path/to/CatEyes
```

### 2. 运行安装脚本

```bash
chmod +x install.sh
./install.sh
```

或手动安装：

```bash
# 创建虚拟环境（推荐）
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 配置硬件

按照 `docs/hardware_setup.md` 中的说明连接硬件。

### 4. 配置系统

编辑 `config/config.yaml` 根据你的硬件配置调整参数。

### 5. 运行系统

```bash
python3 main.py
```

## 基本使用

### 启动系统

```bash
# 正常模式
python3 main.py

# 调试模式（更详细的日志）
python3 main.py --debug

# 使用自定义配置文件
python3 main.py --config config/custom_config.yaml
```

### 停止系统

按 `Ctrl+C` 停止系统。

## 测试系统

### 1. 测试摄像头

```python
from utils.camera import Camera
import cv2

camera = Camera({'device_id': 0, 'width': 640, 'height': 480})
frame = camera.read_frame()
if frame is not None:
    cv2.imshow('Test', frame)
    cv2.waitKey(0)
camera.release()
```

### 2. 测试传感器

```python
from sensors.ultrasonic import UltrasonicSensor

sensor = UltrasonicSensor(trigger_pin=18, echo_pin=24)
distance = sensor.read_distance()
print(f"距离: {distance} cm")
sensor.cleanup()
```

### 3. 测试反馈系统

```python
from feedback.feedback_controller import FeedbackController

config = {
    'vibration': {'enabled': True, 'pin': 23, 'intensity_levels': 3},
    'buzzer': {'enabled': True, 'pin': 25, 'frequency_range': [200, 2000]},
    'thresholds': {'danger': 20, 'warning': 50, 'safe': 100}
}

feedback = FeedbackController(config)
feedback.process_distance(15)  # 测试危险距离反馈
time.sleep(2)
feedback.cleanup()
```

## 常见问题

### Q: 摄像头无法打开
A: 
- 检查摄像头连接
- 确认已启用摄像头接口: `sudo raspi-config`
- 尝试不同的设备ID

### Q: 传感器读数始终为-1
A:
- 检查GPIO连接
- 确认引脚配置正确
- 检查传感器是否损坏

### Q: 在非树莓派设备上运行
A: 系统会自动进入模拟模式，传感器会返回模拟数据用于测试。

## 下一步

- 阅读 `docs/hardware_setup.md` 了解详细硬件配置
- 阅读 `docs/implementation_guide.md` 了解系统原理
- 根据实际需求调整 `config/config.yaml` 中的参数

## 获取帮助

如果遇到问题，请检查：
1. 日志输出中的错误信息
2. 硬件连接是否正确
3. 配置文件参数是否匹配硬件

