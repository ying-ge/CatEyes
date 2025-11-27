"""
安全监控系统
监测神经刺激的安全性，防止过度刺激
"""

import time
import logging
from typing import Dict, List, Optional
from collections import deque
import numpy as np

logger = logging.getLogger(__name__)


class SafetyMonitor:
    """
    安全监控器
    实时监测刺激参数，确保在安全范围内
    """
    
    def __init__(self, config: Dict):
        """
        初始化安全监控器
        
        Args:
            config: 安全配置字典
        """
        self.config = config
        
        # 安全限制
        self.limits = {
            'max_current_per_electrode': config.get('max_current_per_electrode', 5.0),  # 微安
            'max_total_current': config.get('max_total_current', 50.0),  # 微安
            'max_stimulation_rate': config.get('max_stimulation_rate', 200),  # Hz
            'max_duty_cycle': config.get('max_duty_cycle', 0.5),  # 50%
            'cooldown_period': config.get('cooldown_period', 1.0),  # 秒
        }
        
        # 监测数据
        self.stimulation_history = deque(maxlen=1000)  # 最近1000次刺激记录
        self.total_stimulation_time = 0.0
        self.last_stimulation_time = 0.0
        
        # 状态
        self.is_safe = True
        self.warnings = []
        self.errors = []
    
    def check_stimulation_safety(self, 
                                 pattern: List[Dict],
                                 timestamp: float):
        """
        检查刺激模式的安全性
        
        Args:
            pattern: 刺激模式列表
            timestamp: 时间戳
            
        Returns:
            tuple: (是否安全, 警告/错误消息列表)
        """
        warnings = []
        errors = []
        
        # 1. 检查单个电极电流
        for stim in pattern:
            if stim['current'] > self.limits['max_current_per_electrode']:
                errors.append(
                    f"电极 {stim['electrode_id']} 电流过大: "
                    f"{stim['current']:.2f} μA > {self.limits['max_current_per_electrode']} μA"
                )
        
        # 2. 检查总电流
        total_current = sum(s['current'] for s in pattern)
        if total_current > self.limits['max_total_current']:
            errors.append(
                f"总电流过大: {total_current:.2f} μA > "
                f"{self.limits['max_total_current']} μA"
            )
        
        # 3. 检查刺激频率
        if len(self.stimulation_history) > 0:
            time_since_last = timestamp - self.last_stimulation_time
            if time_since_last > 0:
                current_rate = 1.0 / time_since_last
                if current_rate > self.limits['max_stimulation_rate']:
                    warnings.append(
                        f"刺激频率过高: {current_rate:.1f} Hz > "
                        f"{self.limits['max_stimulation_rate']} Hz"
                    )
        
        # 4. 检查占空比（最近一段时间内的刺激时间比例）
        recent_stim_time = self._calculate_recent_duty_cycle(timestamp)
        if recent_stim_time > self.limits['max_duty_cycle']:
            warnings.append(
                f"占空比过高: {recent_stim_time:.2%} > "
                f"{self.limits['max_duty_cycle']:.2%}"
            )
        
        # 5. 检查冷却期
        if timestamp - self.last_stimulation_time < self.limits['cooldown_period']:
            warnings.append("刺激间隔过短，建议等待冷却期")
        
        # 判断是否安全
        is_safe = len(errors) == 0
        
        if errors:
            logger.error(f"安全检查失败: {errors}")
        if warnings:
            logger.warning(f"安全警告: {warnings}")
        
        return is_safe, errors + warnings
    
    def _calculate_recent_duty_cycle(self, current_time: float, window: float = 1.0) -> float:
        """
        计算最近时间窗口内的占空比
        
        Args:
            current_time: 当前时间
            window: 时间窗口（秒）
            
        Returns:
            占空比（0-1）
        """
        if len(self.stimulation_history) == 0:
            return 0.0
        
        # 计算窗口内的刺激时间
        window_start = current_time - window
        stim_time_in_window = 0.0
        
        for stim in self.stimulation_history:
            if stim['timestamp'] >= window_start:
                stim_time_in_window += stim.get('duration', 0.0)
        
        return min(stim_time_in_window / window, 1.0)
    
    def record_stimulation(self, pattern: List[Dict], timestamp: float):
        """
        记录刺激事件
        
        Args:
            pattern: 刺激模式
            timestamp: 时间戳
        """
        for stim in pattern:
            self.stimulation_history.append({
                'electrode_id': stim['electrode_id'],
                'current': stim['current'],
                'timestamp': timestamp,
                'duration': stim.get('duration', 0.0)
            })
        
        self.last_stimulation_time = timestamp
        self.total_stimulation_time += sum(s.get('duration', 0.0) for s in pattern)
    
    def get_statistics(self) -> Dict:
        """
        获取统计信息
        
        Returns:
            统计字典
        """
        if len(self.stimulation_history) == 0:
            return {
                'total_stimulations': 0,
                'total_stimulation_time': 0.0,
                'average_current': 0.0,
                'max_current': 0.0
            }
        
        currents = [s['current'] for s in self.stimulation_history]
        
        return {
            'total_stimulations': len(self.stimulation_history),
            'total_stimulation_time': self.total_stimulation_time,
            'average_current': np.mean(currents),
            'max_current': np.max(currents),
            'min_current': np.min(currents),
            'recent_duty_cycle': self._calculate_recent_duty_cycle(time.time())
        }
    
    def reset(self):
        """重置监控器"""
        self.stimulation_history.clear()
        self.total_stimulation_time = 0.0
        self.last_stimulation_time = 0.0
        self.warnings.clear()
        self.errors.clear()
        logger.info("安全监控器已重置")

