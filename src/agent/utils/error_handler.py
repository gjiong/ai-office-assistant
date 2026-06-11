"""
工具错误处理和重试管理器

提供统一的错误处理、重试机制和日志记录功能。
与 exceptions 模块集成，提供从底层异常到用户友好的降级响应。
"""
import time
import traceback
from datetime import datetime
from typing import Any, Dict, Optional, Callable, List
from functools import wraps
from dataclasses import dataclass

from ..config import get_config
from ..exceptions import (
    AgentException, ToolException, ToolTimeoutError,
    ToolNotFoundError, ToolExecutionError,
)
from .log_utils import get_logger

logger = get_logger(__name__)


@dataclass
class RetryConfig:
    """重试配置"""
    max_retries: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    backoff_factor: float = 2.0
    retryable_exceptions: tuple = (
        ConnectionError,
        TimeoutError,
        PermissionError,
        OSError,
        IOError
    )


@dataclass
class ToolError:
    """工具错误信息"""
    tool_name: str
    error_type: str
    error_message: str
    timestamp: datetime
    retry_count: int
    stack_trace: Optional[str] = None


class ToolErrorHandler:
    """工具错误处理器"""

    def __init__(self):
        self.config = get_config()
        self.retry_config = RetryConfig(
            max_retries=self.config.max_retries,
            base_delay=self.config.retry_delay,
            max_delay=60.0,
            backoff_factor=2.0
        )
        self.error_history: List[ToolError] = []

    def should_retry(self, error: Exception) -> bool:
        """
        判断是否应该重试

        Args:
            error: 发生的错误

        Returns:
            是否应该重试
        """
        return isinstance(error, self.retry_config.retryable_exceptions)

    def calculate_delay(self, retry_count: int) -> float:
        """
        计算重试延迟时间

        Args:
            retry_count: 当前重试次数

        Returns:
            延迟时间（秒）
        """
        delay = self.retry_config.base_delay * (
            self.retry_config.backoff_factor ** retry_count
        )
        return min(delay, self.retry_config.max_delay)

    def record_error(self, tool_name: str, error: Exception, retry_count: int = 0):
        """
        记录错误信息

        Args:
            tool_name: 工具名称
            error: 错误对象
            retry_count: 重试次数
        """
        tool_error = ToolError(
            tool_name=tool_name,
            error_type=type(error).__name__,
            error_message=str(error),
            timestamp=datetime.now(),
            retry_count=retry_count,
            stack_trace=traceback.format_exc()
        )
        self.error_history.append(tool_error)

        # 限制历史记录数量
        if len(self.error_history) > 100:
            self.error_history = self.error_history[-100:]

    def get_error_stats(self) -> Dict[str, Any]:
        """
        获取错误统计信息

        Returns:
            错误统计信息
        """
        if not self.error_history:
            return {
                "total_errors": 0,
                "errors_by_tool": {},
                "recent_errors": []
            }

        # 按工具分组
        errors_by_tool = {}
        for error in self.error_history:
            if error.tool_name not in errors_by_tool:
                errors_by_tool[error.tool_name] = []
            errors_by_tool[error.tool_name].append(error)

        # 最近10个错误
        recent_errors = [
            {
                "tool": error.tool_name,
                "type": error.error_type,
                "message": error.error_message,
                "time": error.timestamp.strftime("%Y-%m-%d %H:%M:%S")
            }
            for error in self.error_history[-10:]
        ]

        return {
            "total_errors": len(self.error_history),
            "errors_by_tool": {
                tool: len(errors) for tool, errors in errors_by_tool.items()
            },
            "recent_errors": recent_errors
        }


def with_retry(error_handler: ToolErrorHandler, retry_config: Optional[RetryConfig] = None):
    """
    重试装饰器

    Args:
        error_handler: 错误处理器实例
        retry_config: 重试配置

    Returns:
        装饰器函数
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            current_config = retry_config or error_handler.retry_config
            last_error = None

            for attempt in range(current_config.max_retries + 1):
                try:
                    # 执行函数
                    result = func(*args, **kwargs)

                    # 业务失败不重试，直接返回
                    return result

                except Exception as e:
                    last_error = e

                    # 记录错误
                    tool_name = func.__name__.replace("_", "")
                    if args and len(args) > 0 and hasattr(args[0], 'tool_name'):
                        tool_name = args[0].tool_name
                    error_handler.record_error(tool_name, e, attempt)

                    # 判断是否应该重试
                    if not error_handler.should_retry(e) or attempt >= current_config.max_retries:
                        break

                    # 计算延迟
                    delay = error_handler.calculate_delay(attempt)
                    time.sleep(delay)

            # 所有重试都失败
            raise last_error

        return wrapper
    return decorator


def with_circuit_breaker(threshold: int = 5, timeout: int = 60):
    """
    熔断器装饰器

    Args:
        threshold: 失败阈值
        timeout: 熔断时间（秒）

    Returns:
        装饰器函数
    """
    def decorator(func: Callable) -> Callable:
        # 简单的熔断器状态
        state = {
            "failure_count": 0,
            "last_failure_time": None,
            "is_open": False
        }

        @wraps(func)
        def wrapper(*args, **kwargs):
            nonlocal state

            # 检查熔断器状态
            current_time = time.time()
            if state["is_open"]:
                if current_time - state["last_failure_time"] < timeout:
                    raise Exception("服务熔断中，请稍后再试")
                else:
                    # 重置熔断器
                    state["is_open"] = False
                    state["failure_count"] = 0

            try:
                # 执行函数
                result = func(*args, **kwargs)

                # 成功，重置失败计数
                state["failure_count"] = 0
                return result

            except Exception as e:
                # 失败计数增加
                state["failure_count"] += 1
                state["last_failure_time"] = current_time

                # 检查是否需要熔断
                if state["failure_count"] >= threshold:
                    state["is_open"] = True

                raise e

        return wrapper
    return decorator


def log_execution(func: Callable) -> Callable:
    """
    执行日志装饰器

    Args:
        func: 被装饰的函数

    Returns:
        装饰后的函数
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        tool_name = func.__name__.replace("_", "")

        try:
            result = func(*args, **kwargs)
            execution_time = time.time() - start_time
            logger.debug(f"{tool_name} 执行成功，耗时: {execution_time:.2f}s")
            return result

        except Exception as e:
            execution_time = time.time() - start_time
            logger.opt(exception=True).error(
                f"{tool_name} 执行失败: {e}，耗时: {execution_time:.2f}s")
            raise e

    return wrapper


def safe_result(callback: Callable, *args,
                default_error: str = "操作失败",
                **kwargs) -> Dict[str, Any]:
    """
    安全执行回调，始终返回 dict 结果（永不抛出异常）

    Args:
        callback: 要执行的回调函数
        default_error: 默认错误消息
        *args, **kwargs: 传递给回调的参数

    Returns:
        {"success": bool, "result": Any, "error": str}
    """
    try:
        result = callback(*args, **kwargs)
        if isinstance(result, dict):
            return result
        return {"success": True, "result": result, "error": None}
    except ToolNotFoundError as e:
        return {"success": False, "result": None, "error": str(e)}
    except ToolTimeoutError as e:
        return {"success": False, "result": None, "error": str(e)}
    except ToolExecutionError as e:
        return {"success": False, "result": None, "error": str(e)}
    except AgentException as e:
        return {"success": False, "result": None, "error": str(e)}
    except Exception as e:
        logger.opt(exception=True).error(
            f"{default_error}: {type(e).__name__}: {str(e)}")
        return {"success": False, "result": None,
                "error": f"{default_error}: {type(e).__name__}: {str(e)}"}


def exception_to_result(e: Exception,
                        tool_name: str = "") -> Dict[str, Any]:
    """
    将任意异常转换为标准化的 dict 结果

    Args:
        e: 异常对象
        tool_name: 关联的工具名称

    Returns:
        {"success": False, "result": None, "error": str}
    """
    if isinstance(e, AgentException):
        return {"success": False, "result": None,
                "error": str(e), "code": e.code}
    error_msg = f"{type(e).__name__}: {str(e)}"
    if tool_name:
        error_msg = f"[{tool_name}] {error_msg}"
    return {"success": False, "result": None, "error": error_msg}