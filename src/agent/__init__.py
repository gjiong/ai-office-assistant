"""
AI职场办公助手

基于 LangChain 和 DeepSeek 模型，提供任务自动拆解、办公软件对接、
执行效果分析与策略自优化闭环的智能办公助手系统。
"""

__version__ = "1.0.0"
__author__ = "leileiZheng"

from .config import Config
from .models import TaskRequest, SubTask, TaskResult, QualityScore
from .parser import TaskParser
from .agent import OfficeAssistantAgent
from .orchestrator import TaskOrchestrator
from .evaluator import QualityEvaluator
from .optimizer import SelfOptimizer

__all__ = [
    "Config",
    "TaskRequest",
    "SubTask",
    "TaskResult",
    "QualityScore",
    "TaskParser",
    "OfficeAssistantAgent",
    "TaskOrchestrator",
    "QualityEvaluator",
    "SelfOptimizer",
]