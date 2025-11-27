"""
超声波传感器模块 (HC-SR04)
用于检测障碍物距离
"""

import time
import logging
from typing import Tuple
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except ImportError:
    GPIO_AVAILABLE = False
    logging.warning("RPi.GPIO 未安装，将使用模拟模式")

logger = logging.getLogger(__name__)


class UltrasonicSensor:
    """HC-SR04 超声波传感器"""
    
    def __init__(self, trigger_pin: int, echo_pin: int, max_distance: int = 200):
        """
        初始化超声波传感器
        
        Args:
            trigger_pin: 触发引脚
            echo_pin: 回波引脚
            max_distance: 最大检测距离（厘米）
        """
        self.trigger_pin = trigger_pin
        self.echo_pin = echo_pin
        self.max_distance = max_distance
        self.speed_of_sound = 34300  # 声速，单位：厘米/秒
        
        if GPIO_AVAILABLE:
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.trigger_pin, GPIO.OUT)
            GPIO.setup(self.echo_pin, GPIO.IN)
            GPIO.output(self.trigger_pin, False)
            time.sleep(0.5)  # 初始化等待
        else:
            logger.warning("运行在模拟模式，传感器数据将随机生成")
    
    def read_distance(self) -> float:
        """
        读取距离
        
        Returns:
            距离（厘米），如果检测失败返回 -1
        """
        if not GPIO_AVAILABLE:
            # 模拟模式：返回随机距离用于测试
            import random
            return random.uniform(10, 150)
        
        try:
            # 发送触发信号
            GPIO.output(self.trigger_pin, True)
            time.sleep(0.00001)  # 10微秒
            GPIO.output(self.trigger_pin, False)
            
            # 等待回波信号
            start_time = time.time()
            timeout = time.time() + 0.1  # 100ms超时
            
            # 等待echo引脚变为高电平
            while GPIO.input(self.echo_pin) == 0:
                if time.time() > timeout:
                    return -1
                start_time = time.time()
            
            # 记录回波开始时间
            pulse_start = time.time()
            timeout = time.time() + 0.1
            
            # 等待echo引脚变为低电平
            while GPIO.input(self.echo_pin) == 1:
                if time.time() > timeout:
                    return -1
                pulse_end = time.time()
            
            # 计算距离
            pulse_duration = pulse_end - pulse_start
            distance = (pulse_duration * self.speed_of_sound) / 2
            
            # 限制在有效范围内
            if distance < 2 or distance > self.max_distance:
                return -1
            
            return round(distance, 2)
            
        except Exception as e:
            logger.error(f"读取超声波传感器错误: {e}")
            return -1
    
    def read_multiple(self, samples: int = 5) -> float:
        """
        多次采样并返回平均值
        
        Args:
            samples: 采样次数
            
        Returns:
            平均距离（厘米）
        """
        distances = []
        for _ in range(samples):
            dist = self.read_distance()
            if dist > 0:
                distances.append(dist)
            time.sleep(0.01)  # 短暂延迟
        
        if not distances:
            return -1
        
        # 去除异常值并计算平均值
        distances.sort()
        # 去除最大和最小值
        if len(distances) > 2:
            distances = distances[1:-1]
        
        return sum(distances) / len(distances)
    
    def cleanup(self):
        """清理GPIO资源"""
        if GPIO_AVAILABLE:
            GPIO.cleanup([self.trigger_pin, self.echo_pin])


class MultiDirectionUltrasonic:
    """多方向超声波传感器阵列"""
    
    def __init__(self, sensors_config: list):
        """
        初始化多方向传感器
        
        Args:
            sensors_config: 传感器配置列表
                每个元素为 {'trigger': pin, 'echo': pin, 'direction': 'front/left/right'}
        """
        self.sensors = {}
        for config in sensors_config:
            direction = config['direction']
            sensor = UltrasonicSensor(
                config['trigger'],
                config['echo'],
                config.get('max_distance', 200)
            )
            self.sensors[direction] = sensor
    
    def read_all(self) -> dict:
        """
        读取所有方向的距离
        
        Returns:
            字典，键为方向，值为距离（厘米）
        """
        results = {}
        for direction, sensor in self.sensors.items():
            results[direction] = sensor.read_multiple(3)
        return results
    
    def get_nearest_obstacle(self) -> Tuple[str, float]:
        """
        获取最近的障碍物方向和距离
        
        Returns:
            (方向, 距离) 元组
        """
        distances = self.read_all()
        valid_distances = {k: v for k, v in distances.items() if v > 0}
        
        if not valid_distances:
            return None, -1
        
        nearest_direction = min(valid_distances, key=valid_distances.get)
        nearest_distance = valid_distances[nearest_direction]
        
        return nearest_direction, nearest_distance
    
    def cleanup(self):
        """清理所有传感器"""
        for sensor in self.sensors.values():
            sensor.cleanup()

