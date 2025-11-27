"""
配置文件加载器
"""

import yaml
import os
import logging

logger = logging.getLogger(__name__)


def load_config(config_path: str = "config/config.yaml") -> dict:
    """
    加载YAML配置文件
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        配置字典
    """
    try:
        # 获取项目根目录
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        full_path = os.path.join(project_root, config_path)
        
        with open(full_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        logger.info(f"成功加载配置文件: {full_path}")
        return config
        
    except FileNotFoundError:
        logger.error(f"配置文件未找到: {config_path}")
        return {}
    except Exception as e:
        logger.error(f"加载配置文件错误: {e}")
        return {}

