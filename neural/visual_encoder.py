"""
视觉神经编码器
将摄像头图像转换为视觉皮层（V1）的神经刺激模式

基于视觉皮层的拓扑映射（retinotopic mapping）和神经编码原理
参考：Fei-Fei Li et al. (1997) 视觉皮层响应研究
"""

import numpy as np
import logging
from typing import Tuple, List, Optional

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    logging.warning("OpenCV未安装，部分功能可能受限")

logger = logging.getLogger(__name__)


class RetinotopicMapper:
    """
    视网膜拓扑映射器
    将图像像素位置映射到视觉皮层（V1）的神经元位置
    
    视觉皮层具有拓扑映射特性：
    - 中央视野（fovea）占据更大的皮层区域
    - 周边视野压缩映射
    - 使用对数极坐标变换
    """
    
    def __init__(self, image_shape: Tuple[int, int], 
                 cortex_shape: Tuple[int, int] = (64, 64),
                 fovea_radius: float = 0.3):
        """
        初始化拓扑映射器
        
        Args:
            image_shape: 输入图像尺寸 (height, width)
            cortex_shape: 视觉皮层表示尺寸 (height, width)
            fovea_radius: 中央视野半径比例（0-1）
        """
        self.image_shape = image_shape
        self.cortex_shape = cortex_shape
        self.fovea_radius = fovea_radius
        
        # 创建映射表：从皮层坐标到图像坐标
        self._build_mapping()
    
    def _build_mapping(self):
        """构建视网膜到皮层的映射关系"""
        img_h, img_w = self.image_shape
        cortex_h, cortex_w = self.cortex_shape
        
        # 图像中心
        img_center = np.array([img_h / 2, img_w / 2])
        
        # 创建皮层坐标网格
        cortex_coords = np.meshgrid(
            np.linspace(-1, 1, cortex_w),
            np.linspace(-1, 1, cortex_h)
        )
        
        # 对数极坐标变换（模拟视觉皮层的压缩映射）
        # 中央视野放大，周边视野压缩
        r = np.sqrt(cortex_coords[0]**2 + cortex_coords[1]**2)
        theta = np.arctan2(cortex_coords[1], cortex_coords[0])
        
        # 应用对数压缩（中央视野占据更多空间）
        # 使用双曲正切函数实现平滑压缩
        r_mapped = np.tanh(r * 2) * max(img_h, img_w) / 2
        
        # 转换回笛卡尔坐标
        x = r_mapped * np.cos(theta) + img_center[1]
        y = r_mapped * np.sin(theta) + img_center[0]
        
        # 限制在图像范围内
        x = np.clip(x, 0, img_w - 1)
        y = np.clip(y, 0, img_h - 1)
        
        self.mapping_x = x.astype(int)
        self.mapping_y = y.astype(int)
    
    def map_to_cortex(self, image: np.ndarray) -> np.ndarray:
        """
        将图像映射到视觉皮层表示
        
        Args:
            image: 输入图像（灰度或RGB）
            
        Returns:
            皮层表示（与cortex_shape相同尺寸）
        """
        if len(image.shape) == 3:
            # RGB图像，转换为灰度
            if CV2_AVAILABLE:
                image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                # 手动转换
                image = np.mean(image, axis=2).astype(np.uint8)
        
        # 使用映射表进行采样
        cortex_representation = image[self.mapping_y, self.mapping_x]
        
        return cortex_representation.astype(np.float32)


class OrientationDetector:
    """
    方向选择性检测器
    模拟V1神经元的朝向选择性（orientation selectivity）
    
    V1神经元对特定方向的边缘敏感，这是视觉处理的基础
    """
    
    def __init__(self, num_orientations: int = 8):
        """
        初始化方向检测器
        
        Args:
            num_orientations: 检测的方向数量（通常8个方向：0°, 45°, 90°, ...）
        """
        self.num_orientations = num_orientations
        self.orientations = np.linspace(0, 180, num_orientations, endpoint=False)
        
        # 创建Gabor滤波器组（模拟V1简单细胞的感受野）
        self.filters = self._create_gabor_filters()
    
    def _create_gabor_filters(self) -> List[np.ndarray]:
        """创建Gabor滤波器组"""
        if not CV2_AVAILABLE:
            logger.warning("OpenCV未安装，使用简化的方向检测")
            return []
        
        filters = []
        kernel_size = 15
        sigma = 3.0
        lambda_param = 5.0  # 波长
        gamma = 0.5  # 纵横比
        
        for theta in self.orientations:
            # 转换为弧度
            theta_rad = np.deg2rad(theta)
            
            # 创建Gabor核
            kernel = cv2.getGaborKernel(
                (kernel_size, kernel_size),
                sigma,
                theta_rad,
                lambda_param,
                gamma,
                0,
                ktype=cv2.CV_32F
            )
            filters.append(kernel)
        
        return filters
    
    def detect_orientations(self, image: np.ndarray) -> np.ndarray:
        """
        检测图像中的方向特征
        
        Args:
            image: 输入图像（灰度）
            
        Returns:
            方向响应图 (height, width, num_orientations)
        """
        if len(image.shape) == 3:
            if CV2_AVAILABLE:
                image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                image = np.mean(image, axis=2).astype(np.uint8)
        
        if not self.filters:
            # 如果没有Gabor滤波器，使用简单的边缘检测
            if CV2_AVAILABLE:
                edges = cv2.Canny(image, 50, 150)
                # 创建多个方向的响应（简化）
                responses = [edges] * self.num_orientations
            else:
                # 使用Sobel算子
                from scipy import ndimage
                sobel_x = ndimage.sobel(image, axis=1)
                sobel_y = ndimage.sobel(image, axis=0)
                edges = np.sqrt(sobel_x**2 + sobel_y**2)
                responses = [edges] * self.num_orientations
            
            orientation_map = np.stack(responses, axis=-1)
            return orientation_map
        
        responses = []
        for kernel in self.filters:
            filtered = cv2.filter2D(image, cv2.CV_8UC3, kernel)
            responses.append(filtered)
        
        # 堆叠所有方向的响应
        orientation_map = np.stack(responses, axis=-1)
        
        return orientation_map


class NeuralEncoder:
    """
    神经编码器
    将视觉信息编码为神经刺激模式
    """
    
    def __init__(self, 
                 image_shape: Tuple[int, int] = (480, 640),
                 cortex_shape: Tuple[int, int] = (64, 64),
                 num_electrodes: int = 256):
        """
        初始化神经编码器
        
        Args:
            image_shape: 输入图像尺寸
            cortex_shape: 视觉皮层表示尺寸
            num_electrodes: 电极数量（假设使用微电极阵列）
        """
        self.image_shape = image_shape
        self.cortex_shape = cortex_shape
        self.num_electrodes = num_electrodes
        
        # 初始化组件
        self.retinotopic_mapper = RetinotopicMapper(image_shape, cortex_shape)
        self.orientation_detector = OrientationDetector(num_orientations=8)
        
        # 电极位置（在皮层空间中的分布）
        self.electrode_positions = self._generate_electrode_positions()
        
        # 刺激参数
        self.base_amplitude = 1.0  # 基础刺激幅度（微安）
        self.max_amplitude = 10.0  # 最大刺激幅度（微安）
        self.frequency = 200  # 刺激频率（Hz）
    
    def _generate_electrode_positions(self) -> np.ndarray:
        """
        生成电极位置
        
        假设电极阵列均匀分布在视觉皮层区域
        实际应用中需要根据手术植入位置确定
        """
        h, w = self.cortex_shape
        n = self.num_electrodes
        
        # 计算网格尺寸
        grid_h = int(np.sqrt(n * h / w))
        grid_w = int(np.sqrt(n * w / h))
        
        # 生成均匀网格
        y_positions = np.linspace(0, h - 1, grid_h)
        x_positions = np.linspace(0, w - 1, grid_w)
        
        xx, yy = np.meshgrid(x_positions, y_positions)
        positions = np.column_stack([yy.ravel(), xx.ravel()])
        
        # 如果电极数量多于网格点，随机添加
        if len(positions) < n:
            additional = n - len(positions)
            random_positions = np.random.rand(additional, 2) * [h, w]
            positions = np.vstack([positions, random_positions])
        
        return positions[:n].astype(int)
    
    def encode_image(self, image: np.ndarray) -> np.ndarray:
        """
        将图像编码为神经刺激模式
        
        Args:
            image: 输入图像（BGR格式）
            
        Returns:
            刺激模式数组 (num_electrodes,)
            每个值表示该电极的刺激强度（归一化到0-1）
        """
        # 1. 预处理图像
        if len(image.shape) == 3:
            if CV2_AVAILABLE:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = np.mean(image, axis=2).astype(np.uint8)
        else:
            gray = image
        
        # 调整图像尺寸
        if CV2_AVAILABLE and gray.shape[:2] != self.image_shape:
            gray = cv2.resize(gray, (self.image_shape[1], self.image_shape[0]))
        elif not CV2_AVAILABLE and gray.shape[:2] != self.image_shape:
            from scipy.ndimage import zoom
            zoom_factors = (self.image_shape[0] / gray.shape[0], 
                          self.image_shape[1] / gray.shape[1])
            gray = zoom(gray, zoom_factors)
        
        # 2. 映射到视觉皮层
        cortex_rep = self.retinotopic_mapper.map_to_cortex(gray)
        
        # 3. 检测方向特征（模拟V1的朝向选择性）
        orientation_responses = self.orientation_detector.detect_orientations(cortex_rep)
        
        # 4. 计算每个电极位置的刺激强度
        # 使用局部能量（local energy）作为刺激强度
        local_energy = np.max(orientation_responses, axis=-1)
        
        # 5. 为每个电极分配刺激强度
        # 使用双线性插值从皮层表示中采样
        electrode_stimuli = np.zeros(self.num_electrodes)
        
        for i, (y, x) in enumerate(self.electrode_positions):
            # 限制在有效范围内
            y = int(np.clip(y, 0, local_energy.shape[0] - 1))
            x = int(np.clip(x, 0, local_energy.shape[1] - 1))
            
            # 获取局部区域的能量（考虑感受野）
            y_start = max(0, y - 2)
            y_end = min(local_energy.shape[0], y + 3)
            x_start = max(0, x - 2)
            x_end = min(local_energy.shape[1], x + 3)
            
            local_region = local_energy[y_start:y_end, x_start:x_end]
            electrode_stimuli[i] = np.mean(local_region)
        
        # 6. 归一化到0-1范围
        if electrode_stimuli.max() > 0:
            electrode_stimuli = electrode_stimuli / electrode_stimuli.max()
        
        return electrode_stimuli
    
    def encode_with_temporal_dynamics(self, 
                                     image: np.ndarray,
                                     previous_stimuli: Optional[np.ndarray] = None,
                                     adaptation_rate: float = 0.3) -> np.ndarray:
        """
        编码图像，考虑时间动态和神经适应
        
        Args:
            image: 输入图像
            previous_stimuli: 上一帧的刺激模式
            adaptation_rate: 适应率（0-1），控制对变化的敏感度
            
        Returns:
            当前帧的刺激模式
        """
        current_stimuli = self.encode_image(image)
        
        if previous_stimuli is not None:
            # 应用时间平滑和适应
            # 模拟神经元的适应机制
            adapted_stimuli = (1 - adaptation_rate) * previous_stimuli + \
                            adaptation_rate * current_stimuli
            return adapted_stimuli
        
        return current_stimuli


class VisualCortexStimulator:
    """
    视觉皮层刺激器接口
    将编码后的神经模式转换为实际的电刺激信号
    """
    
    def __init__(self, 
                 num_electrodes: int = 256,
                 max_current: float = 10.0,  # 微安
                 frequency: int = 200,  # Hz
                 pulse_width: float = 0.1):  # 毫秒
        """
        初始化刺激器
        
        Args:
            num_electrodes: 电极数量
            max_current: 最大刺激电流（微安）
            frequency: 刺激频率（Hz）
            pulse_width: 脉冲宽度（毫秒）
        """
        self.num_electrodes = num_electrodes
        self.max_current = max_current
        self.frequency = frequency
        self.pulse_width = pulse_width
        
        # 安全限制
        self.safety_limits = {
            'max_current_per_electrode': 5.0,  # 微安
            'max_total_current': 50.0,  # 微安
            'min_interval': 1.0 / frequency  # 秒
        }
    
    def generate_stimulation_pattern(self, 
                                    stimuli: np.ndarray,
                                    timestamp: float) -> List[dict]:
        """
        生成刺激模式
        
        Args:
            stimuli: 刺激强度数组 (num_electrodes,)
            timestamp: 时间戳
            
        Returns:
            刺激模式列表，每个元素为 {
                'electrode_id': int,
                'current': float,  # 微安
                'frequency': int,   # Hz
                'duration': float,  # 秒
                'timestamp': float
            }
        """
        # 应用安全限制
        safe_stimuli = self._apply_safety_limits(stimuli)
        
        # 生成刺激模式
        stimulation_pattern = []
        
        for electrode_id, intensity in enumerate(safe_stimuli):
            if intensity > 0.01:  # 阈值，忽略过小的刺激
                current = intensity * self.max_current
                
                # 限制单个电极的最大电流
                current = min(current, self.safety_limits['max_current_per_electrode'])
                
                stimulation_pattern.append({
                    'electrode_id': electrode_id,
                    'current': current,
                    'frequency': self.frequency,
                    'duration': self.pulse_width / 1000.0,  # 转换为秒
                    'timestamp': timestamp
                })
        
        return stimulation_pattern
    
    def _apply_safety_limits(self, stimuli: np.ndarray) -> np.ndarray:
        """应用安全限制"""
        # 限制总电流
        total_current = np.sum(stimuli) * self.max_current
        if total_current > self.safety_limits['max_total_current']:
            scale_factor = self.safety_limits['max_total_current'] / total_current
            stimuli = stimuli * scale_factor
        
        # 限制单个电极
        max_per_electrode = self.safety_limits['max_current_per_electrode'] / self.max_current
        stimuli = np.clip(stimuli, 0, max_per_electrode)
        
        return stimuli
