"""
反馈控制系统
根据环境信息生成触觉和声音反馈
"""

import time
import logging
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except ImportError:
    GPIO_AVAILABLE = False
    logging.warning("RPi.GPIO 未安装，将使用模拟模式")

logger = logging.getLogger(__name__)


class VibrationMotor:
    """振动马达控制器"""
    
    def __init__(self, pin: int, intensity_levels: int = 3):
        """
        初始化振动马达
        
        Args:
            pin: 控制引脚
            intensity_levels: 强度等级数量
        """
        self.pin = pin
        self.intensity_levels = intensity_levels
        self.current_intensity = 0
        
        if GPIO_AVAILABLE:
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.pin, GPIO.OUT)
            # 使用PWM控制强度
            self.pwm = GPIO.PWM(self.pin, 100)  # 100Hz
            self.pwm.start(0)
        else:
            self.pwm = None
            logger.warning("振动马达运行在模拟模式")
    
    def set_intensity(self, level: int):
        """
        设置振动强度
        
        Args:
            level: 强度等级 (0-intensity_levels)
        """
        if level < 0:
            level = 0
        elif level > self.intensity_levels:
            level = self.intensity_levels
        
        self.current_intensity = level
        
        if GPIO_AVAILABLE and self.pwm:
            # 将强度等级转换为PWM占空比
            duty_cycle = (level / self.intensity_levels) * 100
            self.pwm.ChangeDutyCycle(duty_cycle)
        else:
            logger.debug(f"振动强度设置为: {level}/{self.intensity_levels}")
    
    def vibrate(self, duration: float, intensity: int = None):
        """
        振动指定时间
        
        Args:
            duration: 持续时间（秒）
            intensity: 强度等级，如果为None则使用当前强度
        """
        if intensity is not None:
            self.set_intensity(intensity)
        
        if self.current_intensity > 0:
            time.sleep(duration)
            self.set_intensity(0)
    
    def stop(self):
        """停止振动"""
        self.set_intensity(0)
    
    def cleanup(self):
        """清理资源"""
        if GPIO_AVAILABLE and self.pwm:
            self.pwm.stop()
            GPIO.cleanup([self.pin])


class Buzzer:
    """蜂鸣器控制器"""
    
    def __init__(self, pin: int, frequency_range: tuple = (200, 2000)):
        """
        初始化蜂鸣器
        
        Args:
            pin: 控制引脚
            frequency_range: 频率范围 (min, max) Hz
        """
        self.pin = pin
        self.freq_min, self.freq_max = frequency_range
        self.current_frequency = 0
        
        if GPIO_AVAILABLE:
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.pin, GPIO.OUT)
            self.pwm = GPIO.PWM(self.pin, self.freq_min)
            self.pwm.start(0)
        else:
            self.pwm = None
            logger.warning("蜂鸣器运行在模拟模式")
    
    def set_frequency(self, frequency: int):
        """
        设置频率
        
        Args:
            frequency: 频率（Hz）
        """
        if frequency < self.freq_min:
            frequency = self.freq_min
        elif frequency > self.freq_max:
            frequency = self.freq_max
        
        self.current_frequency = frequency
        
        if GPIO_AVAILABLE and self.pwm:
            self.pwm.ChangeFrequency(frequency)
            self.pwm.ChangeDutyCycle(50)  # 50%占空比
        else:
            logger.debug(f"蜂鸣器频率设置为: {frequency} Hz")
    
    def beep(self, duration: float, frequency: int = None):
        """
        发出声音
        
        Args:
            duration: 持续时间（秒）
            frequency: 频率，如果为None则使用当前频率
        """
        if frequency is not None:
            self.set_frequency(frequency)
        
        if self.current_frequency > 0:
            time.sleep(duration)
            self.stop()
    
    def beep_pattern(self, pattern: list):
        """
        播放声音模式
        
        Args:
            pattern: 模式列表，每个元素为 (频率, 持续时间)
        """
        for freq, duration in pattern:
            self.beep(duration, freq)
            time.sleep(0.1)  # 短暂间隔
    
    def stop(self):
        """停止声音"""
        if GPIO_AVAILABLE and self.pwm:
            self.pwm.ChangeDutyCycle(0)
        self.current_frequency = 0
    
    def cleanup(self):
        """清理资源"""
        if GPIO_AVAILABLE and self.pwm:
            self.pwm.stop()
            GPIO.cleanup([self.pin])


class FeedbackController:
    """反馈控制器 - 整合振动和声音反馈"""
    
    def __init__(self, config: dict):
        """
        初始化反馈控制器
        
        Args:
            config: 配置字典
        """
        self.config = config
        
        # 初始化振动马达
        vibration_config = config.get('vibration', {})
        if vibration_config.get('enabled', True):
            self.vibration = VibrationMotor(
                vibration_config['pin'],
                vibration_config.get('intensity_levels', 3)
            )
        else:
            self.vibration = None
        
        # 初始化蜂鸣器
        buzzer_config = config.get('buzzer', {})
        if buzzer_config.get('enabled', True):
            self.buzzer = Buzzer(
                buzzer_config['pin'],
                tuple(buzzer_config.get('frequency_range', [200, 2000]))
            )
        else:
            self.buzzer = None
        
        # 反馈阈值
        thresholds = config.get('thresholds', {})
        self.danger_threshold = thresholds.get('danger', 20)  # 厘米
        self.warning_threshold = thresholds.get('warning', 50)
        self.safe_threshold = thresholds.get('safe', 100)
    
    def process_distance(self, distance: float, direction: str = None):
        """
        根据距离生成反馈
        
        Args:
            distance: 距离（厘米），-1表示无效
            direction: 障碍物方向（可选）
        """
        if distance < 0:
            # 无效距离，不反馈
            return
        
        if distance < self.danger_threshold:
            # 危险距离 - 强烈反馈
            self._danger_feedback(direction)
        elif distance < self.warning_threshold:
            # 警告距离 - 中等反馈
            self._warning_feedback(direction)
        elif distance < self.safe_threshold:
            # 安全距离 - 轻微反馈
            self._safe_feedback(direction)
        else:
            # 安全，停止反馈
            self._stop_feedback()
    
    def _danger_feedback(self, direction: str = None):
        """危险反馈 - 强烈振动 + 高频声音"""
        if self.vibration:
            self.vibration.set_intensity(3)  # 最高强度
        
        if self.buzzer:
            self.buzzer.set_frequency(1500)  # 高频警告
    
    def _warning_feedback(self, direction: str = None):
        """警告反馈 - 中等振动 + 中频声音"""
        if self.vibration:
            self.vibration.set_intensity(2)  # 中等强度
        
        if self.buzzer:
            self.buzzer.set_frequency(1000)  # 中频
    
    def _safe_feedback(self, direction: str = None):
        """安全反馈 - 轻微振动 + 低频声音"""
        if self.vibration:
            self.vibration.set_intensity(1)  # 低强度
        
        if self.buzzer:
            self.buzzer.set_frequency(500)  # 低频
    
    def _stop_feedback(self):
        """停止所有反馈"""
        if self.vibration:
            self.vibration.stop()
        if self.buzzer:
            self.buzzer.stop()
    
    def process_obstacles(self, obstacles: list, vision_distance: int = None):
        """
        根据视觉检测的障碍物生成反馈
        
        Args:
            obstacles: 障碍物列表
            vision_distance: 视觉估计的距离（0-100）
        """
        if not obstacles:
            self._stop_feedback()
            return
        
        # 找到最近的障碍物
        if vision_distance is not None:
            # 将视觉距离估计转换为厘米（粗略估计）
            estimated_cm = (100 - vision_distance) * 2  # 简单映射
            self.process_distance(estimated_cm)
        else:
            # 有障碍物但无距离信息，使用警告级别
            self._warning_feedback()
    
    def cleanup(self):
        """清理所有资源"""
        if self.vibration:
            self.vibration.cleanup()
        if self.buzzer:
            self.buzzer.cleanup()

