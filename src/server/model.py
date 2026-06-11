"""
Web 层请求/响应 Pydantic 模型

定义 FastAPI 的输入输出结构
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# --- 请求模型 ---

class ChatRequest(BaseModel):
    """聊天请求 — 提交自然语言任务"""
    message: str = Field(..., min_length=1, max_length=5000,
                         description="用户的自然语言任务描述")
    context: Optional[Dict[str, Any]] = Field(
        default=None, description="可选的上下文信息")


# --- 响应模型 ---

class ChatResponse(BaseModel):
    """提交任务后的即时响应"""
    task_id: str
    status: str = "accepted"
    message: str = "任务已提交，正在执行中"


class SubtaskInfo(BaseModel):
    """子任务信息"""
    task_id: str
    title: str
    description: str
    tool_type: str
    status: str
    error: Optional[str] = None
    result: Optional[Any] = None


class QualityInfo(BaseModel):
    """质量评估信息"""
    completeness: float
    accuracy: float
    timeliness: float
    overall_score: float


class TaskStatusResponse(BaseModel):
    """任务状态查询响应"""
    task_id: str
    status: str                    # pending | running | completed | failed
    progress: float                # 0.0 - 1.0
    user_input: str
    final_output: Optional[str] = None
    quality_score: Optional[float] = None
    quality: Optional[QualityInfo] = None
    subtasks: List[SubtaskInfo] = Field(default_factory=list)
    error: Optional[str] = None
    execution_time: Optional[float] = None
    created_at: Optional[str] = None
    completed_at: Optional[str] = None


class TaskListItem(BaseModel):
    """任务列表项"""
    task_id: str
    user_input: str
    status: str
    quality_score: Optional[float] = None
    execution_time: Optional[float] = None
    completed_at: Optional[str] = None


class TaskListResponse(BaseModel):
    """任务列表响应"""
    total: int
    tasks: List[TaskListItem]


# --- WebSocket 消息模型 ---

class WSMessage(BaseModel):
    """WebSocket 消息"""
    type: str   # status | progress | result | error
    data: Dict[str, Any] = Field(default_factory=dict)


# --- 健康检查 ---

class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = "ok"
    version: str = "1.0.0"
    agent_ready: bool = True
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


# --- 认证 ---

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=4, max_length=100)


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=4, max_length=100)
    display_name: str = Field(default="", max_length=50)


class UserInfo(BaseModel):
    username: str
    display_name: str
    role: str


# --- 文件 ---

class FileInfo(BaseModel):
    name: str
    size: int
    type: str  # word | excel | other
    created: str
    path: str
