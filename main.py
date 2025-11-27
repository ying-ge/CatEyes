#!/usr/bin/env python3
"""
CatEyes 主控制程序
整合所有模块，实现盲猫视觉辅助系统
"""

import time
import logging
import signal
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from utils.config_loader import load_config
from utils.camera import Camera
from vision.obstacle_detector import ObstacleDetector
from sensors.ultrasonic import UltrasonicSensor, MultiDirectionUltrasonic
from sensors.tof_sensor import TOFSensor
from feedback.feedback_controller import FeedbackController

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CatEyesSystem:
    """CatEyes 主系统"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """初始化系统"""
        logger.info("初始化 CatEyes 系统...")
        
        # 加载配置
        self.config = load_config(config_path)
        if not self.config:
            logger.error("配置加载失败，使用默认配置")
            self.config = self._get_default_config()
        
        # 初始化组件
        self.camera = None
        self.obstacle_detector = None
        self.ultrasonic_sensors = None
        self.tof_sensor = None
        self.feedback_controller = None
        
        self.running = False
        self._initialize_components()
        
        # 注册信号处理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _get_default_config(self) -> dict:
        """获取默认配置"""
        return {
            'camera': {'device_id': 0, 'width': 640, 'height': 480, 'fps': 30},
            'ultrasonic': {'trigger_pin': 18, 'echo_pin': 24, 'max_distance': 200},
            'feedback': {
                'vibration': {'enabled': True, 'pin': 23, 'intensity_levels': 3},
                'buzzer': {'enabled': True, 'pin': 25, 'frequency_range': [200, 2000]},
                'thresholds': {'danger': 20, 'warning': 50, 'safe': 100}
            },
            'vision': {
                'obstacle_detection': {'enabled': True},
                'edge_detection': {'enabled': True, 'canny_low': 50, 'canny_high': 150}
            },
            'system': {'update_rate': 10}
        }
    
    def _initialize_components(self):
        """初始化所有组件"""
        try:
            # 初始化摄像头
            camera_config = self.config.get('camera', {})
            self.camera = Camera(camera_config)
            
            # 初始化视觉检测器
            vision_config = self.config.get('vision', {})
            self.obstacle_detector = ObstacleDetector(vision_config)
            
            # 初始化超声波传感器
            ultrasonic_config = self.config.get('ultrasonic', {})
            if ultrasonic_config:
                self.ultrasonic_sensors = UltrasonicSensor(
                    ultrasonic_config.get('trigger_pin', 18),
                    ultrasonic_config.get('echo_pin', 24),
                    ultrasonic_config.get('max_distance', 200)
                )
            
            # 初始化TOF传感器（可选）
            tof_config = self.config.get('tof_sensor', {})
            if tof_config.get('enabled', False):
                self.tof_sensor = TOFSensor(tof_config.get('i2c_address', 0x29))
            
            # 初始化反馈控制器
            feedback_config = self.config.get('feedback', {})
            self.feedback_controller = FeedbackController(feedback_config)
            
            logger.info("所有组件初始化完成")
            
        except Exception as e:
            logger.error(f"组件初始化失败: {e}")
            raise
    
    def _signal_handler(self, signum, frame):
        """信号处理函数"""
        logger.info("收到停止信号，正在关闭系统...")
        self.stop()
        sys.exit(0)
    
    def run(self):
        """运行主循环"""
        logger.info("启动 CatEyes 系统...")
        self.running = True
        
        update_rate = self.config.get('system', {}).get('update_rate', 10)
        frame_time = 1.0 / update_rate
        
        try:
            while self.running:
                loop_start = time.time()
                
                # 1. 读取摄像头图像
                frame = self.camera.read_frame()
                if frame is None:
                    time.sleep(0.1)
                    continue
                
                # 2. 视觉检测障碍物
                obstacles = []
                vision_distance = None
                if self.obstacle_detector:
                    obstacles = self.obstacle_detector.detect_obstacles(frame)
                    if obstacles:
                        # 获取最近的障碍物距离估计
                        _, _, vision_distance = min(obstacles, key=lambda x: x[2])
                
                # 3. 读取传感器数据
                ultrasonic_distance = -1
                if self.ultrasonic_sensors:
                    ultrasonic_distance = self.ultrasonic_sensors.read_multiple(3)
                
                tof_distance = -1
                if self.tof_sensor:
                    tof_distance = self.tof_sensor.read_multiple(3)
                
                # 4. 传感器融合 - 选择最可靠的距离数据
                final_distance = -1
                if tof_distance > 0:
                    final_distance = tof_distance  # TOF最精确
                elif ultrasonic_distance > 0:
                    final_distance = ultrasonic_distance
                elif vision_distance is not None:
                    # 将视觉距离估计转换为厘米（粗略）
                    final_distance = (100 - vision_distance) * 2
                
                # 5. 生成反馈
                if self.feedback_controller:
                    if final_distance > 0:
                        # 使用传感器距离
                        self.feedback_controller.process_distance(final_distance)
                    elif obstacles:
                        # 使用视觉检测结果
                        self.feedback_controller.process_obstacles(obstacles, vision_distance)
                    else:
                        # 无障碍物，停止反馈
                        self.feedback_controller._stop_feedback()
                
                # 6. 日志输出（可选）
                if obstacles or final_distance > 0:
                    logger.debug(f"检测到障碍物: 视觉={len(obstacles)}, "
                               f"超声波={ultrasonic_distance:.1f}cm, "
                               f"TOF={tof_distance:.1f}cm, "
                               f"最终距离={final_distance:.1f}cm")
                
                # 控制循环频率
                elapsed = time.time() - loop_start
                sleep_time = max(0, frame_time - elapsed)
                if sleep_time > 0:
                    time.sleep(sleep_time)
                
        except KeyboardInterrupt:
            logger.info("用户中断")
        except Exception as e:
            logger.error(f"运行错误: {e}", exc_info=True)
        finally:
            self.stop()
    
    def stop(self):
        """停止系统"""
        logger.info("正在停止系统...")
        self.running = False
        
        # 停止反馈
        if self.feedback_controller:
            self.feedback_controller.cleanup()
        
        # 释放摄像头
        if self.camera:
            self.camera.release()
        
        # 清理传感器
        if self.ultrasonic_sensors:
            self.ultrasonic_sensors.cleanup()
        
        logger.info("系统已停止")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='CatEyes 盲猫视觉辅助系统')
    parser.add_argument('--config', type=str, default='config/config.yaml',
                       help='配置文件路径')
    parser.add_argument('--debug', action='store_true',
                       help='启用调试模式')
    
    args = parser.parse_args()
    
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # 创建并运行系统
    system = CatEyesSystem(args.config)
    system.run()


if __name__ == '__main__':
    main()

