"""
数据模型定义

定义系统使用的所有Pydantic数据模型，确保数据结构的一致性和类型安全
"""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"           # 待处理
    PARSING = "parsing"           # 解析中
    SCHEDULED = "scheduled"       # 已调度
    RUNNING = "running"           # 执行中
    COMPLETED = "completed"       # 已完成
    FAILED = "failed"             # 失败
    RETRYING = "retrying"         # 重试中


class ToolType(str, Enum):
    """工具类型枚举"""
    WORD = "word"
    EXCEL = "excel"
    DINGTALK = "dingtalk"
    SEARCH = "search"
    CALCULATOR = "calculator"
    CUSTOM = "custom"


class TaskRequest(BaseModel):
    """
    用户任务请求数据模型

    这是用户输入的任务描述，将被解析器解析为结构化的子任务
    """
    user_input: str = Field(..., description="用户的自然语言输入")
    context: Optional[Dict[str, Any]] = Field(default=None, description="上下文信息")
    priority: int = Field(default=5, ge=1, le=10, description="任务优先级(1-10)")
    deadline: Optional[datetime] = Field(default=None, description="任务截止时间")

    @field_validator("user_input")
    @classmethod
    def validate_user_input(cls, v: str) -> str:
        """验证用户输入不为空"""
        v = v.strip()
        if not v:
            raise ValueError("用户输入不能为空")
        return v


class SubTask(BaseModel):
    """
    子任务数据模型

    任务拆解后生成的单个子任务
    """
    task_id: str = Field(..., description="任务唯一ID")
    title: str = Field(..., description="子任务标题")
    description: str = Field(..., description="子任务详细描述")
    tool_type: ToolType = Field(..., description="使用的工具类型")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="工具参数")
    dependencies: List[str] = Field(default_factory=list, description="依赖的任务ID列表")
    status: TaskStatus = Field(default=TaskStatus.PENDING, description="任务状态")
    result: Optional[Any] = Field(default=None, description="任务执行结果")
    error: Optional[str] = Field(default=None, description="错误信息")
    retry_count: int = Field(default=0, description="重试次数")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    started_at: Optional[datetime] = Field(default=None, description="开始时间")
    completed_at: Optional[datetime] = Field(default=None, description="完成时间")


class TaskResult(BaseModel):
    """
    任务执行结果数据模型

    完整任务执行后的返回结果
    """
    task_request: TaskRequest = Field(..., description="原始任务请求")
    subtasks: List[SubTask] = Field(..., description="所有子任务列表")
    final_output: str = Field(..., description="最终输出结果")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")
    status: TaskStatus = Field(default=TaskStatus.COMPLETED, description="整体状态")
    error: Optional[str] = Field(default=None, description="整体错误信息")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    completed_at: Optional[datetime] = Field(default=None, description="完成时间")

    @property
    def success(self) -> bool:
        """任务是否成功"""
        return self.status == TaskStatus.COMPLETED and self.error is None

    @property
    def progress(self) -> float:
        """任务进度(0.0-1.0)"""
        if not self.subtasks:
            return 1.0
        completed = sum(1 for t in self.subtasks if t.status in [TaskStatus.COMPLETED, TaskStatus.FAILED])
        return completed / len(self.subtasks)


class QualityScore(BaseModel):
    """
    质量评估分数数据模型

    对任务执行结果进行多维度评分
    """
    task_id: str = Field(..., description="任务ID")
    completeness: float = Field(..., ge=0.0, le=1.0, description="完整性分数(0-1)")
    accuracy: float = Field(..., ge=0.0, le=1.0, description="准确性分数(0-1)")
    timeliness: float = Field(..., ge=0.0, le=1.0, description="时效性分数(0-1)")
    overall_score: float = Field(..., ge=0.0, le=1.0, description="总体分数(0-1)")
    details: Dict[str, Any] = Field(default_factory=dict, description="详细评分信息")
    evaluated_at: datetime = Field(default_factory=datetime.now, description="评估时间")

    def __init__(self, **data):
        super().__init__(**data)
        # 自动计算总体分数（如果未提供）
        if "overall_score" not in data or data.get("overall_score") is None:
            from .config import get_config
            config = get_config()
            self.overall_score = (
                self.completeness * config.completeness_weight +
                self.accuracy * config.accuracy_weight +
                self.timeliness * config.timeliness_weight
            )


class PromptVersion(BaseModel):
    """
    Prompt版本数据模型

    用于Prompt版本管理和自优化
    """
    version: str = Field(..., description="版本号")
    type: str = Field(..., description="Prompt类型(parser/agent/evaluator等)")
    content: str = Field(..., description="Prompt内容")
    performance_score: Optional[float] = Field(default=None, description="性能评分")
    usage_count: int = Field(default=0, description="使用次数")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    is_active: bool = Field(default=False, description="是否为当前活跃版本")


class ExecutionLog(BaseModel):
    """
    执行日志数据模型

    记录任务执行的完整过程
    """
    log_id: str = Field(..., description="日志ID")
    task_id: str = Field(..., description="任务ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")
    level: str = Field(default="INFO", description="日志级别")
    component: str = Field(..., description="组件名称")
    message: str = Field(..., description="日志消息")
    data: Optional[Dict[str, Any]] = Field(default=None, description="附加数据")