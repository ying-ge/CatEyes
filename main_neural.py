#!/usr/bin/env python3
"""
CatEyes 神经接口主控制程序
将摄像头图像转换为视觉皮层刺激，让盲猫真正"看见"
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
from neural import (
    NeuralEncoder,
    VisualCortexStimulator,
    StimulatorFactory,
    SafetyMonitor
)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CatEyesNeuralSystem:
    """CatEyes 神经接口系统"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """初始化系统"""
        logger.info("初始化 CatEyes 神经接口系统...")
        
        # 加载配置
        self.config = load_config(config_path)
        if not self.config:
            logger.error("配置加载失败")
            sys.exit(1)
        
        # 检查是否启用神经接口
        neural_config = self.config.get('neural_interface', {})
        if not neural_config.get('enabled', False):
            logger.error("神经接口未启用，请检查配置文件")
            sys.exit(1)
        
        # 初始化组件
        self.camera = None
        self.neural_encoder = None
        self.stimulator = None
        self.safety_monitor = None
        self.visual_stimulator = None
        
        self.running = False
        self.previous_stimuli = None
        
        self._initialize_components()
        
        # 注册信号处理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _initialize_components(self):
        """初始化所有组件"""
        try:
            # 1. 初始化摄像头
            camera_config = self.config.get('camera', {})
            self.camera = Camera(camera_config)
            logger.info("摄像头初始化完成")
            
            # 2. 初始化神经编码器
            encoder_config = self.config['neural_interface']['encoder']
            self.neural_encoder = NeuralEncoder(
                image_shape=tuple(encoder_config['image_shape']),
                cortex_shape=tuple(encoder_config['cortex_shape']),
                num_electrodes=encoder_config['num_electrodes']
            )
            logger.info("神经编码器初始化完成")
            
            # 3. 初始化视觉皮层刺激器
            stim_config = self.config['neural_interface']['stimulator']
            self.visual_stimulator = VisualCortexStimulator(
                num_electrodes=encoder_config['num_electrodes'],
                max_current=stim_config['max_current'],
                frequency=stim_config['frequency'],
                pulse_width=stim_config['pulse_width']
            )
            logger.info("视觉皮层刺激器初始化完成")
            
            # 4. 初始化硬件刺激器
            stimulator_type = stim_config['type']
            stimulator_port = stim_config.get('port')
            
            self.stimulator = StimulatorFactory.create_stimulator(
                stimulator_type,
                port=stimulator_port,
                num_electrodes=encoder_config['num_electrodes']
            )
            logger.info(f"硬件刺激器初始化完成: {stimulator_type}")
            
            # 5. 初始化安全监控器
            safety_config = self.config['neural_interface']['safety']
            self.safety_monitor = SafetyMonitor(safety_config)
            logger.info("安全监控器初始化完成")
            
            logger.info("所有组件初始化完成，系统就绪")
            
        except Exception as e:
            logger.error(f"组件初始化失败: {e}", exc_info=True)
            raise
    
    def _signal_handler(self, signum, frame):
        """信号处理函数"""
        logger.info("收到停止信号，正在安全关闭系统...")
        self.stop()
        sys.exit(0)
    
    def run(self):
        """运行主循环"""
        logger.info("启动 CatEyes 神经接口系统...")
        logger.info("系统将实时将视觉图像转换为神经刺激信号")
        
        self.running = True
        
        update_rate = self.config.get('system', {}).get('update_rate', 30)
        frame_time = 1.0 / update_rate
        
        adaptation_rate = self.config['neural_interface']['encoder'].get('adaptation_rate', 0.3)
        
        frame_count = 0
        start_time = time.time()
        
        try:
            while self.running:
                loop_start = time.time()
                timestamp = time.time()
                
                # 1. 读取摄像头图像
                frame = self.camera.read_frame()
                if frame is None:
                    time.sleep(0.01)
                    continue
                
                # 2. 将图像编码为神经刺激模式
                stimuli = self.neural_encoder.encode_with_temporal_dynamics(
                    frame,
                    previous_stimuli=self.previous_stimuli,
                    adaptation_rate=adaptation_rate
                )
                self.previous_stimuli = stimuli.copy()
                
                # 3. 生成刺激模式
                stimulation_pattern = self.visual_stimulator.generate_stimulation_pattern(
                    stimuli,
                    timestamp
                )
                
                # 4. 安全检查
                is_safe, safety_messages = self.safety_monitor.check_stimulation_safety(
                    stimulation_pattern,
                    timestamp
                )
                
                if not is_safe:
                    logger.error("刺激模式不安全，跳过本次刺激")
                    logger.error(f"错误信息: {safety_messages}")
                    # 可以选择降低刺激强度或完全停止
                    continue
                
                if safety_messages:
                    logger.warning(f"安全警告: {safety_messages}")
                
                # 5. 发送刺激到硬件
                if len(stimulation_pattern) > 0:
                    success = self.stimulator.send_stimulation(stimulation_pattern)
                    if success:
                        # 记录刺激事件
                        self.safety_monitor.record_stimulation(stimulation_pattern, timestamp)
                        
                        # 统计信息
                        active_electrodes = len(stimulation_pattern)
                        total_current = sum(s['current'] for s in stimulation_pattern)
                        
                        if frame_count % 30 == 0:  # 每30帧输出一次
                            logger.debug(
                                f"刺激发送成功: {active_electrodes} 个电极, "
                                f"总电流: {total_current:.2f} μA"
                            )
                
                # 6. 性能统计
                frame_count += 1
                if frame_count % 100 == 0:
                    elapsed = time.time() - start_time
                    fps = frame_count / elapsed
                    stats = self.safety_monitor.get_statistics()
                    logger.info(
                        f"运行统计: FPS={fps:.1f}, "
                        f"总刺激次数={stats['total_stimulations']}, "
                        f"平均电流={stats['average_current']:.2f} μA"
                    )
                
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
        """安全停止系统"""
        logger.info("正在安全停止系统...")
        self.running = False
        
        # 停止所有刺激
        if self.stimulator:
            # 发送零刺激模式
            zero_pattern = []
            self.stimulator.send_stimulation(zero_pattern)
            self.stimulator.close()
        
        # 释放摄像头
        if self.camera:
            self.camera.release()
        
        # 输出最终统计
        if self.safety_monitor:
            stats = self.safety_monitor.get_statistics()
            logger.info(f"最终统计: {stats}")
        
        logger.info("系统已安全停止")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='CatEyes 神经接口系统 - 让盲猫真正"看见"'
    )
    parser.add_argument('--config', type=str, default='config/config.yaml',
                       help='配置文件路径')
    parser.add_argument('--debug', action='store_true',
                       help='启用调试模式')
    
    args = parser.parse_args()
    
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # 创建并运行系统
    try:
        system = CatEyesNeuralSystem(args.config)
        system.run()
    except Exception as e:
        logger.error(f"系统启动失败: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()

