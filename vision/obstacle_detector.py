"""
障碍物检测模块
使用计算机视觉技术检测环境中的障碍物
"""

import cv2
import numpy as np
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class ObstacleDetector:
    """障碍物检测器"""
    
    def __init__(self, config: dict):
        """
        初始化障碍物检测器
        
        Args:
            config: 配置字典，包含检测参数
        """
        self.config = config
        self.enabled = config.get('enabled', True)
        
        # 边缘检测参数
        edge_config = config.get('edge_detection', {})
        self.canny_low = edge_config.get('canny_low', 50)
        self.canny_high = edge_config.get('canny_high', 150)
        
        # 障碍物检测参数
        self.min_contour_area = 500  # 最小轮廓面积
        self.max_obstacle_distance = 300  # 最大检测距离（像素）
        
    def detect_obstacles(self, frame: np.ndarray) -> List[Tuple[int, int, int]]:
        """
        检测图像中的障碍物
        
        Args:
            frame: 输入图像 (BGR格式)
            
        Returns:
            障碍物列表，每个元素为 (x, y, distance_estimate)
            distance_estimate 是相对距离估计（0-100，越小越近）
        """
        if not self.enabled:
            return []
        
        try:
            # 转换为灰度图
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # 高斯模糊降噪
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # 边缘检测
            edges = cv2.Canny(blurred, self.canny_low, self.canny_high)
            
            # 形态学操作，连接边缘
            kernel = np.ones((3, 3), np.uint8)
            edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)
            
            # 查找轮廓
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            obstacles = []
            height, width = frame.shape[:2]
            
            for contour in contours:
                area = cv2.contourArea(contour)
                
                # 过滤小轮廓
                if area < self.min_contour_area:
                    continue
                
                # 计算轮廓的边界框
                x, y, w, h = cv2.boundingRect(contour)
                
                # 计算障碍物中心点
                center_x = x + w // 2
                center_y = y + h // 2
                
                # 估计相对距离（基于轮廓大小和位置）
                # 轮廓越大，距离越近
                distance_estimate = self._estimate_distance(area, height, width, center_y)
                
                # 只关注前方和下方的障碍物（猫咪主要关注这些区域）
                if center_y > height * 0.3:  # 忽略图像上方30%的区域
                    obstacles.append((center_x, center_y, distance_estimate))
            
            return obstacles
            
        except Exception as e:
            logger.error(f"障碍物检测错误: {e}")
            return []
    
    def _estimate_distance(self, area: float, img_height: int, img_width: int, y_pos: int) -> int:
        """
        估计障碍物的相对距离
        
        Args:
            area: 轮廓面积
            img_height: 图像高度
            img_width: 图像宽度
            y_pos: 障碍物Y坐标
            
        Returns:
            距离估计值 (0-100)
        """
        # 归一化面积
        normalized_area = area / (img_height * img_width)
        
        # 基于面积和位置估计距离
        # 面积越大，距离越近
        # Y坐标越大（越靠下），距离越近
        area_factor = min(normalized_area * 10000, 100)
        position_factor = (y_pos / img_height) * 50
        
        # 综合估计
        distance = max(0, 100 - (area_factor * 0.6 + position_factor * 0.4))
        
        return int(distance)
    
    def draw_obstacles(self, frame: np.ndarray, obstacles: List[Tuple[int, int, int]]) -> np.ndarray:
        """
        在图像上绘制检测到的障碍物
        
        Args:
            frame: 输入图像
            obstacles: 障碍物列表
            
        Returns:
            绘制了障碍物的图像
        """
        result = frame.copy()
        
        for x, y, distance in obstacles:
            # 根据距离选择颜色
            if distance < 30:
                color = (0, 0, 255)  # 红色 - 很近
            elif distance < 60:
                color = (0, 165, 255)  # 橙色 - 中等
            else:
                color = (0, 255, 0)  # 绿色 - 较远
            
            # 绘制标记
            cv2.circle(result, (x, y), 10, color, -1)
            cv2.putText(result, f"{distance}", (x-20, y-15), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        return result


class DepthEstimator:
    """简单的深度估计器（基于单目视觉）"""
    
    def __init__(self, config: dict):
        self.config = config
        self.enabled = config.get('enabled', False)
        
    def estimate_depth(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """
        估计深度图（简化版本）
        
        注意：单目视觉的深度估计不够准确，
        建议使用立体视觉或深度传感器
        """
        if not self.enabled:
            return None
        
        # 这里可以实现基于单目视觉的深度估计
        # 例如使用深度学习模型或传统方法
        # 目前返回None，表示未实现
        return None

