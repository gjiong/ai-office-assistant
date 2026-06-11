"""
Loguru 日志管理模块

为 AI 职场办公助手提供统一的日志记录能力：
- 控制台彩色输出 (DEBUG 级别)
- 文件日志按天轮转 (INFO 级别，保留 30 天)
- 错误日志单独文件 (ERROR 级别)
- 模块级 logger 获取函数
"""
import os
import sys
from pathlib import Path

from loguru import logger

# ---- 路径配置 ----
_project_root = Path(__file__).parent.parent  # src/agent/
_log_dir = _project_root / "logs"

# ---- 清空默认 handler ----
logger.remove()

# ---- 控制台输出 ----
# 开发模式下 DEBUG 级别，彩色格式
_console_format = (
    "<green>{time:HH:mm:ss.SSS}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
    "<level>{message}</level>"
)

logger.add(
    sys.stdout,
    level="DEBUG",
    format=_console_format,
    colorize=True,
    backtrace=True,
    diagnose=True,
)

# ---- 常规日志文件（所有 INFO 及以上） ----
_log_dir.mkdir(parents=True, exist_ok=True)

_file_format = (
    "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
    "{level: <8} | "
    "{process.name}:{thread.name} | "
    "{name}:{function}:{line} | "
    "{message}"
)

logger.add(
    _log_dir / "agent_{time:YYYY-MM-DD}.log",
    level="INFO",
    format=_file_format,
    rotation="00:00",          # 每天零时轮转
    retention="30 days",       # 保留 30 天
    compression="gz",          # 压缩旧日志
    encoding="utf-8",
    enqueue=True,              # 多进程安全
    backtrace=True,
)

# ---- 错误日志单独文件 ----
logger.add(
    _log_dir / "error_{time:YYYY-MM-DD}.log",
    level="ERROR",
    format=_file_format,
    rotation="00:00",
    retention="90 days",       # 错误日志保留更久
    compression="gz",
    encoding="utf-8",
    enqueue=True,
    backtrace=True,
    diagnose=True,
)


def get_logger(name: str = None):
    """
    获取模块级 logger（带模块名绑定）

    Args:
        name: 模块名称，通常传 __name__

    Returns:
        绑定了模块名的 logger 实例

    Usage:
        from agent.utils.log_utils import get_logger
        logger = get_logger(__name__)
        logger.info("hello")
    """
    if name:
        return logger.bind(name=name)
    return logger


# 简洁别名 — 无需模块名的场景直接 import
log = logger

# 可选：运行时动态调整控制台级别
def set_console_level(level: str):
    """动态设置控制台日志级别，如 'INFO' / 'WARNING'"""
    logger.remove(0)  # 移除第一个 handler（控制台）
    logger.add(
        sys.stdout,
        level=level.upper(),
        format=_console_format,
        colorize=True,
    )


def enable_debug():
    """开启 DEBUG 模式"""
    set_console_level("DEBUG")


def enable_production():
    """切换到生产模式（控制台仅 WARNING+）"""
    set_console_level("WARNING")
