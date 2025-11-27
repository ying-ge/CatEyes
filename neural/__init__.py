"""神经接口模块（2025年最新技术）"""

from .visual_encoder import NeuralEncoder, RetinotopicMapper, OrientationDetector
from .stimulator_interface import (
    MicroelectrodeArray,
    TranscranialStimulator,
    OptogeneticStimulator,
    StimulatorFactory
)
from .safety_monitor import SafetyMonitor

# 2025年最新技术
try:
    from .retinal_prosthesis import (
        TeNWNRetinalProsthesis,
        AdvancedNeuralEncoder,
        GeneTherapyInterface
    )
    from .advanced_encoder import (
        DeepVisionEncoder,
        AdaptiveEncoder,
        HighResolutionInterface,
        NonInvasiveStimulator
    )
    LATEST_TECH_AVAILABLE = True
except ImportError:
    LATEST_TECH_AVAILABLE = False

__all__ = [
    'NeuralEncoder',
    'RetinotopicMapper',
    'OrientationDetector',
    'MicroelectrodeArray',
    'TranscranialStimulator',
    'OptogeneticStimulator',
    'StimulatorFactory',
    'SafetyMonitor',
]

if LATEST_TECH_AVAILABLE:
    __all__.extend([
        'TeNWNRetinalProsthesis',
        'AdvancedNeuralEncoder',
        'GeneTherapyInterface',
        'DeepVisionEncoder',
        'AdaptiveEncoder',
        'HighResolutionInterface',
        'NonInvasiveStimulator',
    ])

