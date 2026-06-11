"""
工具基类

定义所有办公软件工具的通用接口、参数验证和异常处理
"""
import time
import traceback
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from ..exceptions import (
    ToolException, ToolValidationError,
    ToolDependencyError, ToolTimeoutError,
)
from ..utils.log_utils import get_logger

logger = get_logger(__name__)


class BaseTool(ABC):
    """
    办公软件工具基类

    所有具体工具类都应该继承这个基类并实现execute方法。
    提供了参数验证、重试、统计和异常处理。
    """

    # 子类应该覆盖这个常量
    REQUIRED_DEPENDENCIES: List[str] = []

    def __init__(self):
        """初始化工具"""
        self.tool_name = self.__class__.__name__
        self.execution_count = 0
        self.success_count = 0
        self.error_count = 0
        self.max_param_length = 5000  # 参数值最大长度

    def check_dependencies(self) -> List[str]:
        """检查依赖是否安装，返回缺失列表"""
        missing = []
        for dep in self.REQUIRED_DEPENDENCIES:
            try:
                __import__(dep)
            except ImportError:
                missing.append(dep)
        if missing:
            logger.warning(f"{self.tool_name}: 缺少依赖 {missing}")
        return missing

    def validate_params(self, **kwargs) -> Dict[str, Any]:
        """
        验证参数（子类可覆盖添加自定义验证）

        Args:
            **kwargs: 工具参数

        Returns:
            清理后的参数

        Raises:
            ToolValidationError: 参数无效
        """
        errors = []
        cleaned = {}

        for key, value in kwargs.items():
            if value is None:
                continue
            if isinstance(value, str) and len(value) > self.max_param_length:
                value = value[:self.max_param_length]
                logger.debug(f"{self.tool_name}: 参数 '{key}' 过长已截断")
            cleaned[key] = value

        if errors:
            raise ToolValidationError(
                f"参数验证失败: {'; '.join(errors)}",
                tool_name=self.tool_name,
                validation_errors=errors)

        return cleaned

    @abstractmethod
    def execute(self, **kwargs) -> Dict[str, Any]:
        """
        执行工具操作

        Args:
            **kwargs: 工具参数

        Returns:
            {
                "success": bool,
                "result": Any,
                "error": str or None,
                "message": str
            }
        """
        pass

    def execute_with_retry(self, max_retries: int = 3,
                           retry_delay: float = 1.0,
                           **kwargs) -> Dict[str, Any]:
        """
        带重试机制的执行（改进版，增强异常处理）
        保证永不抛出异常，始终返回 dict。

        Args:
            max_retries: 最大重试次数
            retry_delay: 重试延迟(秒)
            **kwargs: 工具参数

        Returns:
            执行结果字典
        """
        # 1. 检查依赖
        missing = self.check_dependencies()
        if missing:
            return {
                "success": False,
                "result": None,
                "error": (f"工具 '{self.tool_name}' 缺少依赖: "
                          f"{', '.join(missing)}. "
                          f"请运行: pip install {' '.join(missing)}")
            }

        # 2. 验证参数
        try:
            cleaned_kwargs = self.validate_params(**kwargs)
        except ToolValidationError as e:
            logger.warning(f"{self.tool_name}: 参数验证失败 — {e}")
            return {
                "success": False,
                "result": None,
                "error": str(e)
            }

        logger.debug(f"{self.tool_name}: 调用参数={cleaned_kwargs}")

        # 3. 重试循环
        last_error = None

        for attempt in range(max_retries + 1):
            try:
                self.execution_count += 1
                result = self.execute(**cleaned_kwargs)

                if result.get("success", False):
                    self.success_count += 1
                    logger.debug(f"{self.tool_name}: 执行成功")
                    return result
                else:
                    last_error = result.get("error", "未知错误")
                    logger.info(f"{self.tool_name}: 业务失败 — {last_error}")
                    return result

            except ToolValidationError as e:
                self.error_count += 1
                logger.warning(f"{self.tool_name}: 参数错误不重试 — {e}")
                return {
                    "success": False,
                    "result": None,
                    "error": str(e)
                }

            except TimeoutError as e:
                last_error = f"超时: {str(e)}"
                logger.warning(f"{self.tool_name}: 第{attempt+1}次超时")

            except (ConnectionError, IOError, OSError) as e:
                last_error = f"连接/IO错误: {str(e)}"
                logger.warning(f"{self.tool_name}: 第{attempt+1}次: {e}")

            except Exception as e:
                last_error = f"{type(e).__name__}: {str(e)}"
                logger.error(f"{self.tool_name}: 第{attempt+1}次异常: {e}")

            # 等待后重试
            if attempt < max_retries:
                delay = retry_delay * (2 ** attempt)
                logger.debug(f"{self.tool_name}: 等待 {min(delay, 30)}s 后重试...")
                time.sleep(min(delay, 30))

        # 所有重试都失败
        self.error_count += 1
        logger.error(f"{self.tool_name}: 重试{max_retries}次后仍然失败 — {last_error}")
        return {
            "success": False,
            "result": None,
            "error": f"重试{max_retries}次后仍然失败: {last_error}"
        }

    def get_stats(self) -> Dict[str, any]:
        """获取工具执行统计信息"""
        total = self.execution_count
        return {
            "tool_name": self.tool_name,
            "execution_count": total,
            "success_count": self.success_count,
            "error_count": self.error_count,
            "success_rate": (self.success_count / total if total > 0 else 0.0)
        }

    def reset_stats(self):
        """重置统计信息"""
        self.execution_count = 0
        self.success_count = 0
        self.error_count = 0

    @property
    def description(self) -> str:
        return f"{self.tool_name}: 办公软件工具"

    @property
    def parameters_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {},
            "required": []
        }
