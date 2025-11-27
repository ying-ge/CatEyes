"""
神经刺激器硬件接口
与实际神经刺激设备通信

支持多种刺激器：
- 侵入式微电极阵列
- 非侵入式经颅电刺激（tES）
- 光遗传学刺激（optogenetics）
"""

import time
import logging
import serial
from typing import List, Dict, Optional
import numpy as np

logger = logging.getLogger(__name__)


class MicroelectrodeArray:
    """
    微电极阵列接口
    用于侵入式视觉皮层刺激
    """
    
    def __init__(self, 
                 port: Optional[str] = None,
                 num_electrodes: int = 256,
                 baudrate: int = 115200):
        """
        初始化微电极阵列
        
        Args:
            port: 串口设备路径（如 '/dev/ttyUSB0'）
            num_electrodes: 电极数量
            baudrate: 串口波特率
        """
        self.num_electrodes = num_electrodes
        self.port = port
        self.serial_conn = None
        self.connected = False
        
        if port:
            try:
                self.serial_conn = serial.Serial(port, baudrate, timeout=1)
                self.connected = True
                logger.info(f"微电极阵列已连接: {port}")
            except Exception as e:
                logger.error(f"连接微电极阵列失败: {e}")
                self.connected = False
        else:
            logger.warning("未指定串口，运行在模拟模式")
    
    def send_stimulation(self, pattern: List[Dict]) -> bool:
        """
        发送刺激模式到硬件
        
        Args:
            pattern: 刺激模式列表
            
        Returns:
            是否成功发送
        """
        if not self.connected:
            # 模拟模式
            logger.debug(f"模拟模式: 发送 {len(pattern)} 个刺激脉冲")
            return True
        
        try:
            # 构建命令字符串
            # 格式: "STIM:electrode_id:current:frequency:duration\n"
            commands = []
            for stim in pattern:
                cmd = f"STIM:{stim['electrode_id']}:{stim['current']:.2f}:" \
                      f"{stim['frequency']}:{stim['duration']:.3f}\n"
                commands.append(cmd)
            
            # 发送所有命令
            for cmd in commands:
                self.serial_conn.write(cmd.encode())
                time.sleep(0.001)  # 短暂延迟
            
            return True
            
        except Exception as e:
            logger.error(f"发送刺激失败: {e}")
            return False
    
    def read_impedance(self, electrode_id: int) -> Optional[float]:
        """
        读取电极阻抗（用于监测电极状态）
        
        Args:
            electrode_id: 电极ID
            
        Returns:
            阻抗值（千欧），失败返回None
        """
        if not self.connected:
            return None
        
        try:
            cmd = f"IMP:{electrode_id}\n"
            self.serial_conn.write(cmd.encode())
            response = self.serial_conn.readline().decode().strip()
            
            if response.startswith("IMP:"):
                impedance = float(response.split(":")[1])
                return impedance
            return None
            
        except Exception as e:
            logger.error(f"读取阻抗失败: {e}")
            return None
    
    def close(self):
        """关闭连接"""
        if self.serial_conn:
            self.serial_conn.close()
            self.connected = False
            logger.info("微电极阵列连接已关闭")


class TranscranialStimulator:
    """
    经颅电刺激器接口（非侵入式）
    使用电极阵列在头皮上进行刺激
    """
    
    def __init__(self, 
                 port: Optional[str] = None,
                 num_channels: int = 32):
        """
        初始化经颅刺激器
        
        Args:
            port: 串口设备路径
            num_channels: 通道数量
        """
        self.num_channels = num_channels
        self.port = port
        self.serial_conn = None
        self.connected = False
        
        if port:
            try:
                self.serial_conn = serial.Serial(port, 115200, timeout=1)
                self.connected = True
                logger.info(f"经颅刺激器已连接: {port}")
            except Exception as e:
                logger.error(f"连接经颅刺激器失败: {e}")
        else:
            logger.warning("未指定串口，运行在模拟模式")
    
    def send_stimulation(self, pattern: List[Dict]) -> bool:
        """
        发送刺激模式
        
        注意：经颅刺激的电流通常更小（毫安级）
        """
        if not self.connected:
            logger.debug(f"模拟模式: 发送 {len(pattern)} 个刺激脉冲")
            return True
        
        try:
            # 经颅刺激通常使用不同的协议
            # 这里简化处理
            for stim in pattern:
                # 转换电流单位（从微安到毫安）
                current_ma = stim['current'] / 1000.0
                cmd = f"CH:{stim['electrode_id']}:{current_ma:.3f}\n"
                self.serial_conn.write(cmd.encode())
            
            return True
        except Exception as e:
            logger.error(f"发送刺激失败: {e}")
            return False
    
    def close(self):
        """关闭连接"""
        if self.serial_conn:
            self.serial_conn.close()
            self.connected = False


class OptogeneticStimulator:
    """
    光遗传学刺激器接口
    使用光刺激激活表达光敏蛋白的神经元
    """
    
    def __init__(self, 
                 port: Optional[str] = None,
                 num_fibers: int = 16):
        """
        初始化光遗传学刺激器
        
        Args:
            port: 串口设备路径
            num_fibers: 光纤数量
        """
        self.num_fibers = num_fibers
        self.port = port
        self.serial_conn = None
        self.connected = False
        
        # 光刺激参数
        self.wavelength = 470  # 纳米（蓝光，用于激活）
        self.max_power = 10.0  # 毫瓦
        
        if port:
            try:
                self.serial_conn = serial.Serial(port, 115200, timeout=1)
                self.connected = True
                logger.info(f"光遗传学刺激器已连接: {port}")
            except Exception as e:
                logger.error(f"连接光遗传学刺激器失败: {e}")
        else:
            logger.warning("未指定串口，运行在模拟模式")
    
    def send_stimulation(self, pattern: List[Dict]) -> bool:
        """
        发送光刺激模式
        
        将电流刺激转换为光功率
        """
        if not self.connected:
            logger.debug(f"模拟模式: 发送 {len(pattern)} 个光刺激脉冲")
            return True
        
        try:
            for stim in pattern:
                # 将刺激强度转换为光功率
                # 假设线性映射
                power = (stim['current'] / 10.0) * self.max_power
                power = min(power, self.max_power)
                
                cmd = f"FIBER:{stim['electrode_id']}:{power:.2f}:{self.wavelength}\n"
                self.serial_conn.write(cmd.encode())
            
            return True
        except Exception as e:
            logger.error(f"发送光刺激失败: {e}")
            return False
    
    def close(self):
        """关闭连接"""
        if self.serial_conn:
            self.serial_conn.close()
            self.connected = False


class StimulatorFactory:
    """刺激器工厂类"""
    
    @staticmethod
    def create_stimulator(stimulator_type: str, **kwargs):
        """
        创建刺激器实例
        
        Args:
            stimulator_type: 刺激器类型 ('microelectrode', 'transcranial', 'optogenetic')
            **kwargs: 其他参数
            
        Returns:
            刺激器实例
        """
        if stimulator_type == 'microelectrode':
            return MicroelectrodeArray(**kwargs)
        elif stimulator_type == 'transcranial':
            return TranscranialStimulator(**kwargs)
        elif stimulator_type == 'optogenetic':
            return OptogeneticStimulator(**kwargs)
        else:
            raise ValueError(f"未知的刺激器类型: {stimulator_type}")

