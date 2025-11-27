"""
摄像头模块
"""

import cv2
import logging
import numpy as np

logger = logging.getLogger(__name__)


class Camera:
    """摄像头控制器"""
    
    def __init__(self, config: dict):
        """
        初始化摄像头
        
        Args:
            config: 摄像头配置
        """
        self.config = config
        self.device_id = config.get('device_id', 0)
        self.width = config.get('width', 640)
        self.height = config.get('height', 480)
        self.fps = config.get('fps', 30)
        
        self.cap = None
        self._initialize()
    
    def _initialize(self):
        """初始化摄像头"""
        try:
            # 尝试使用树莓派摄像头
            self.cap = cv2.VideoCapture(self.device_id)
            
            if not self.cap.isOpened():
                raise Exception("无法打开摄像头")
            
            # 设置分辨率
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            self.cap.set(cv2.CAP_PROP_FPS, self.fps)
            
            logger.info(f"摄像头初始化成功: {self.width}x{self.height} @ {self.fps}fps")
            
        except Exception as e:
            logger.error(f"摄像头初始化失败: {e}")
            self.cap = None
    
    def read_frame(self) -> np.ndarray:
        """
        读取一帧图像
        
        Returns:
            BGR格式的图像，如果失败返回None
        """
        if self.cap is None:
            return None
        
        ret, frame = self.cap.read()
        if not ret:
            logger.warning("读取摄像头帧失败")
            return None
        
        return frame
    
    def release(self):
        """释放摄像头资源"""
        if self.cap is not None:
            self.cap.release()
            logger.info("摄像头资源已释放")

