"""
飞行时间传感器模块 (VL53L0X)
提供更精确的距离测量
"""

import logging
try:
    import board
    import busio
    import adafruit_vl53l0x
    TOF_AVAILABLE = True
except ImportError:
    TOF_AVAILABLE = False
    logging.warning("VL53L0X 库未安装，将使用模拟模式")

logger = logging.getLogger(__name__)


class TOFSensor:
    """VL53L0X 飞行时间传感器"""
    
    def __init__(self, i2c_address: int = 0x29):
        """
        初始化TOF传感器
        
        Args:
            i2c_address: I2C地址
        """
        self.i2c_address = i2c_address
        self.sensor = None
        
        if TOF_AVAILABLE:
            try:
                i2c = busio.I2C(board.SCL, board.SDA)
                self.sensor = adafruit_vl53l0x.VL53L0X(i2c, address=i2c_address)
                # 设置测量模式为长距离
                self.sensor.measurement_timing_budget = 200000  # 200ms
            except Exception as e:
                logger.error(f"初始化TOF传感器失败: {e}")
                self.sensor = None
        else:
            logger.warning("运行在模拟模式")
    
    def read_distance(self) -> float:
        """
        读取距离
        
        Returns:
            距离（毫米），如果检测失败返回 -1
        """
        if not TOF_AVAILABLE or self.sensor is None:
            # 模拟模式
            import random
            return random.uniform(50, 2000)  # 毫米
        
        try:
            distance_mm = self.sensor.range
            # 转换为厘米
            return distance_mm / 10.0
        except Exception as e:
            logger.error(f"读取TOF传感器错误: {e}")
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
        
        if not distances:
            return -1
        
        return sum(distances) / len(distances)

