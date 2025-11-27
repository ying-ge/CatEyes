#!/usr/bin/env python3
"""
CatEyes 2025年最新版本
整合最新研究成果：TeNWNs视网膜假体、高分辨率接口等
"""

import time
import logging
import signal
import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from utils.config_loader import load_config
from utils.camera import Camera

# 尝试导入最新技术
try:
    from neural import (
        TeNWNRetinalProsthesis,
        HighResolutionInterface,
        AdaptiveEncoder,
        NonInvasiveStimulator
    )
    LATEST_TECH = True
except ImportError:
    LATEST_TECH = False
    logging.warning("最新技术模块未完全加载，使用传统方案")

from neural import SafetyMonitor

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CatEyes2025System:
    """CatEyes 2025年最新版本系统"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """初始化系统"""
        logger.info("=" * 60)
        logger.info("CatEyes 2025年最新版本 - 整合最新研究成果")
        logger.info("=" * 60)
        
        # 加载配置
        self.config = load_config(config_path)
        if not self.config:
            logger.error("配置加载失败")
            sys.exit(1)
        
        neural_config = self.config.get('neural_interface', {})
        if not neural_config.get('enabled', False):
            logger.error("神经接口未启用")
            sys.exit(1)
        
        # 确定使用的方案
        self.solution_type = neural_config.get('solution_type', 'traditional')
        logger.info(f"使用方案: {self.solution_type}")
        
        # 初始化组件
        self.camera = None
        self.prosthesis = None
        self.high_res_interface = None
        self.adaptive_encoder = None
        self.safety_monitor = None
        
        self.running = False
        self._initialize_components()
        
        # 信号处理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _initialize_components(self):
        """初始化所有组件"""
        try:
            # 1. 摄像头
            camera_config = self.config.get('camera', {})
            self.camera = Camera(camera_config)
            logger.info("✓ 摄像头初始化完成")
            
            # 2. 根据方案类型初始化
            neural_config = self.config['neural_interface']
            
            if self.solution_type == 'retinal_prosthesis' and LATEST_TECH:
                # TeNWNs视网膜假体（2025年最新，推荐）
                prosthesis_config = neural_config.get('retinal_prosthesis', {})
                self.prosthesis = TeNWNRetinalProsthesis(
                    port=prosthesis_config.get('port'),
                    resolution=tuple(prosthesis_config.get('resolution', [256, 256])),
                    spectral_range=tuple(prosthesis_config.get('spectral_range', [470, 1550]))
                )
                
                # 启用红外视觉（超视觉功能）
                if prosthesis_config.get('infrared_vision', True):
                    self.prosthesis.enable_infrared_vision(True)
                    logger.info("✓ 启用超视觉功能（红外感知）")
                
                logger.info("✓ TeNWNs视网膜假体初始化完成（2025年最新技术）")
                
            elif self.solution_type == 'high_res_bci' and LATEST_TECH:
                # 高分辨率脑机接口
                bci_config = neural_config.get('high_res_bci', {})
                self.high_res_interface = HighResolutionInterface(
                    num_electrodes=bci_config.get('num_electrodes', 1024)
                )
                logger.info("✓ 高分辨率脑机接口初始化完成（1024+通道）")
                
            else:
                # 传统方案
                logger.warning("使用传统方案，建议升级到最新技术")
                from neural import NeuralEncoder, VisualCortexStimulator
                encoder_config = neural_config.get('encoder', {})
                self.encoder = NeuralEncoder(
                    image_shape=tuple(encoder_config.get('image_shape', [480, 640])),
                    cortex_shape=tuple(encoder_config.get('cortex_shape', [64, 64])),
                    num_electrodes=encoder_config.get('num_electrodes', 256)
                )
            
            # 3. 自适应编码器（如果启用）
            if neural_config.get('encoder', {}).get('use_adaptive', False) and LATEST_TECH:
                self.adaptive_encoder = AdaptiveEncoder()
                logger.info("✓ 自适应编码器初始化完成")
            
            # 4. 安全监控
            safety_config = neural_config.get('safety', {})
            self.safety_monitor = SafetyMonitor(safety_config)
            logger.info("✓ 安全监控系统初始化完成")
            
            logger.info("=" * 60)
            logger.info("所有组件初始化完成，系统就绪")
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error(f"组件初始化失败: {e}", exc_info=True)
            raise
    
    def _signal_handler(self, signum, frame):
        """信号处理"""
        logger.info("收到停止信号，正在安全关闭...")
        self.stop()
        sys.exit(0)
    
    def run(self):
        """运行主循环"""
        logger.info("启动 CatEyes 2025 系统...")
        self.running = True
        
        update_rate = self.config.get('system', {}).get('update_rate', 30)
        frame_time = 1.0 / update_rate
        
        frame_count = 0
        start_time = time.time()
        
        try:
            while self.running:
                loop_start = time.time()
                timestamp = time.time()
                
                # 读取图像
                frame = self.camera.read_frame()
                if frame is None:
                    time.sleep(0.01)
                    continue
                
                # 根据方案类型处理
                if self.prosthesis:
                    # TeNWNs视网膜假体：直接刺激视网膜
                    success = self.prosthesis.stimulate_retina(frame)
                    if success:
                        logger.debug("视网膜假体刺激成功")
                
                elif self.high_res_interface:
                    # 高分辨率接口
                    stimulation = self.high_res_interface.generate_high_res_stimulation(frame)
                    logger.debug(f"生成高分辨率刺激: {len(stimulation)} 通道")
                
                else:
                    # 传统方案
                    logger.debug("使用传统编码方案")
                
                # 自适应学习（如果启用）
                if self.adaptive_encoder and frame_count % 30 == 0:
                    # 这里可以收集行为反馈并调整
                    pass
                
                # 性能统计
                frame_count += 1
                if frame_count % 100 == 0:
                    elapsed = time.time() - start_time
                    fps = frame_count / elapsed
                    logger.info(f"运行统计: FPS={fps:.1f}, 帧数={frame_count}")
                    
                    if self.prosthesis:
                        status = self.prosthesis.get_status()
                        logger.info(f"假体状态: {status}")
                
                # 控制频率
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
        
        if self.prosthesis:
            self.prosthesis.close()
        
        if self.camera:
            self.camera.release()
        
        logger.info("系统已停止")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='CatEyes 2025 - 整合最新研究成果的视觉恢复系统'
    )
    parser.add_argument('--config', type=str, default='config/config.yaml',
                       help='配置文件路径')
    parser.add_argument('--debug', action='store_true',
                       help='启用调试模式')
    
    args = parser.parse_args()
    
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        system = CatEyes2025System(args.config)
        system.run()
    except Exception as e:
        logger.error(f"系统启动失败: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()

