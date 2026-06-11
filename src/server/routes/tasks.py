"""
REST API 路由 — 任务管理

端点:
  POST   /api/v1/tasks/chat      提交自然语言任务
  GET    /api/v1/tasks/{task_id} 查询任务状态
  GET    /api/v1/tasks           获取最近任务列表
  GET    /health                 健康检查
"""
import traceback
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from agent.utils.log_utils import get_logger

from ..model import (
    ChatRequest, ChatResponse,
    TaskStatusResponse, TaskListResponse,
    HealthResponse,
)
from ..agent_service import get_agent_service

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])

_service = get_agent_service()


@router.post("/chat", response_model=ChatResponse,
             summary="提交自然语言任务",
             description="提交一个自然语言描述的任务，返回 task_id 用于后续查询")
async def chat(request: ChatRequest):
    if not request.message.strip():
        raise HTTPException(status_code=422, detail="message 不能为空")

    try:
        task_id = await _service.submit(
            request.message,
            context=request.context,
        )
        logger.info(f"新任务已提交: {task_id[:8]} -> {request.message[:60]}")

        return ChatResponse(
            task_id=task_id,
            message=f"任务已提交 ({len(request.message)} 字符)"
        )
    except Exception as e:
        logger.opt(exception=True).error(f"提交任务失败: {e}")
        raise HTTPException(status_code=500, detail=f"提交失败: {e}")


@router.get("/{task_id}", response_model=TaskStatusResponse,
            summary="查询任务状态",
            description="根据 task_id 获取任务的当前执行状态和结果")
async def get_task_status(task_id: str):
    status = _service.get_status(task_id)
    if status is None:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id}")
    return status


@router.get("", response_model=TaskListResponse,
            summary="获取任务列表",
            description="获取最近提交的任务列表，按时间倒序")
async def list_tasks(limit: int = Query(default=20, ge=1, le=100)):
    tasks = _service.get_history(limit=limit)
    return TaskListResponse(total=len(tasks), tasks=tasks)


# ---- 健康检查 ----

health_router = APIRouter(tags=["health"])


@health_router.get("/health", response_model=HealthResponse,
                   summary="健康检查")
async def health():
    try:
        svc = get_agent_service()
        agent = svc.instance
        return HealthResponse(
            agent_ready=agent is not None,
        )
    except Exception as e:
        return HealthResponse(
            status="degraded",
            agent_ready=False,
        )
