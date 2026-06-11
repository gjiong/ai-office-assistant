"""
统一异常类体系

为 AI 职场办公助手提供层级化、可追溯的异常类型
"""
from typing import Any, Dict, Optional


class AgentException(Exception):
    """Agent 系统基础异常"""
    def __init__(self, message: str, code: str = "AGENT_ERROR",
                 details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error": self.message,
            "code": self.code,
            "details": self.details,
            "type": self.__class__.__name__
        }


# ---- 工具层异常 ----
class ToolException(AgentException):
    """工具层基础异常"""
    def __init__(self, message: str, tool_name: str = "",
                 **kwargs):
        # 允许子类覆盖 code，默认 TOOL_ERROR
        code = kwargs.pop("code", "TOOL_ERROR")
        super().__init__(message, code=code, **kwargs)
        self.tool_name = tool_name
        self.details["tool_name"] = tool_name


class ToolNotFoundError(ToolException):
    """工具未找到"""
    def __init__(self, tool_type: str, **kwargs):
        kwargs.setdefault("code", "TOOL_NOT_FOUND")
        super().__init__(
            f"工具 '{tool_type}' 未注册, 可用的工具: word, excel, dingtalk",
            tool_name=tool_type, **kwargs)


class ToolExecutionError(ToolException):
    """工具执行失败"""
    def __init__(self, message: str, tool_name: str = "",
                 params: Optional[Dict] = None, **kwargs):
        kwargs.setdefault("code", "TOOL_EXECUTION_ERROR")
        super().__init__(message, tool_name=tool_name, **kwargs)
        if params:
            self.details["params"] = {k: str(v)[:100] for k, v in params.items()}


class ToolTimeoutError(ToolException):
    """工具执行超时"""
    def __init__(self, tool_name: str = "", timeout: int = 0, **kwargs):
        kwargs.setdefault("code", "TOOL_TIMEOUT")
        super().__init__(
            f"工具 '{tool_name}' 执行超时 ({timeout}s)",
            tool_name=tool_name, **kwargs)
        self.details["timeout"] = timeout


class ToolValidationError(ToolException):
    """工具参数验证失败"""
    def __init__(self, message: str, tool_name: str = "",
                 validation_errors: Optional[list] = None, **kwargs):
        kwargs.setdefault("code", "TOOL_VALIDATION_ERROR")
        super().__init__(message, tool_name=tool_name, **kwargs)
        if validation_errors:
            self.details["validation_errors"] = validation_errors


class ToolDependencyError(ToolException):
    """工具依赖缺失"""
    def __init__(self, tool_name: str = "", dependency: str = "", **kwargs):
        kwargs.setdefault("code", "TOOL_DEPENDENCY_MISSING")
        super().__init__(
            f"工具 '{tool_name}' 缺少依赖: {dependency}. 请运行: pip install {dependency}",
            tool_name=tool_name, **kwargs)
        self.details["missing_dependency"] = dependency


# ---- 编排层异常 ----
class OrchestrationError(AgentException):
    """编排层基础异常"""
    def __init__(self, message: str, **kwargs):
        kwargs.setdefault("code", "ORCHESTRATION_ERROR")
        super().__init__(message, **kwargs)


class CircularDependencyError(OrchestrationError):
    """循环依赖"""
    def __init__(self, tasks: list, **kwargs):
        kwargs.setdefault("code", "CIRCULAR_DEPENDENCY")
        super().__init__(
            f"检测到循环依赖: {tasks}", **kwargs)
        self.details["cyclic_tasks"] = tasks


class TaskCancelledError(OrchestrationError):
    """任务被取消"""
    def __init__(self, task_id: str, **kwargs):
        kwargs.setdefault("code", "TASK_CANCELLED")
        super().__init__(f"任务已取消: {task_id}", **kwargs)


class AllTasksFailedError(OrchestrationError):
    """所有子任务都失败"""
    def __init__(self, count: int, **kwargs):
        kwargs.setdefault("code", "ALL_TASKS_FAILED")
        super().__init__(f"所有 {count} 个子任务都失败了", **kwargs)


# ---- 解析层异常 ----
class ParserError(AgentException):
    """解析器基础异常"""
    def __init__(self, message: str, **kwargs):
        kwargs.setdefault("code", "PARSER_ERROR")
        super().__init__(message, **kwargs)


class LLMCallError(ParserError):
    """LLM 调用失败"""
    def __init__(self, message: str, model: str = "",
                 retries: int = 0, **kwargs):
        kwargs.setdefault("code", "LLM_CALL_ERROR")
        super().__init__(message, **kwargs)
        self.details["model"] = model
        self.details["retries"] = retries


class ParseResultError(ParserError):
    """解析结果无效"""
    def __init__(self, message: str, raw_output: str = "", **kwargs):
        kwargs.setdefault("code", "PARSE_RESULT_ERROR")
        super().__init__(message, **kwargs)
        self.details["raw_output"] = (raw_output[:200] + "..."
                                      if len(raw_output) > 200 else raw_output)


# ---- 评估层异常 ----
class EvaluationError(AgentException):
    """评估器基础异常"""
    def __init__(self, message: str, **kwargs):
        kwargs.setdefault("code", "EVALUATION_ERROR")
        super().__init__(message, **kwargs)


# ---- 优化器/存储层异常 ----
class StorageError(AgentException):
    """存储层基础异常"""
    def __init__(self, message: str, **kwargs):
        kwargs.setdefault("code", "STORAGE_ERROR")
        super().__init__(message, **kwargs)


class DatabaseError(StorageError):
    """数据库操作失败"""
    def __init__(self, message: str, operation: str = "", **kwargs):
        kwargs.setdefault("code", "DATABASE_ERROR")
        super().__init__(message, **kwargs)
        self.details["operation"] = operation


# ---- 配置层异常 ----
class ConfigError(AgentException):
    """配置错误"""
    def __init__(self, message: str, **kwargs):
        kwargs.setdefault("code", "CONFIG_ERROR")
        super().__init__(message, **kwargs)


class MissingAPIKeyError(ConfigError):
    """API Key 缺失"""
    def __init__(self, key_name: str, **kwargs):
        kwargs.setdefault("code", "MISSING_API_KEY")
        super().__init__(
            f"缺少必需的环境变量: {key_name}. 请在 .env 文件中设置", **kwargs)
        self.details["key_name"] = key_name
