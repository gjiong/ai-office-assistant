"""
Agent 异步服务封装

提供任务提交、状态跟踪、进度广播。将同步 Agent 包装为异步后台任务。
"""
import asyncio
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from agent.agent import OfficeAssistantAgent
from agent.models import TaskStatus as AgentTaskStatus
from agent.utils.log_utils import get_logger

logger = get_logger(__name__)

from .model import (
    SubtaskInfo,
    QualityInfo,
    TaskStatusResponse,
    TaskListItem,
)

# ---- 进度事件 ----

class ProgressEvent:
    """任务进度事件"""
    def __init__(self, task_id: str, event_type: str, data: Dict[str, Any]):
        self.task_id = task_id
        self.type = event_type   # phase / subtask / complete / error
        self.data = data
        self.timestamp = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "data": self.data,
            "task_id": self.task_id,
            "timestamp": self.timestamp.isoformat(),
        }


# ---- Agent 服务 ----

class AgentService:
    """
    Agent 异步服务

    单例模式，管理所有任务的生命周期。
    每个任务有独立的状态字典和进度事件队列。
    """

    def __init__(self):
        self.agent = OfficeAssistantAgent()
        # task_id → 状态字典
        self._tasks: Dict[str, Dict[str, Any]] = {}
        # task_id → asyncio.Queue[ProgressEvent] 用于 WS 推送
        self._queues: Dict[str, asyncio.Queue] = {}
        # 锁
        self._lock = asyncio.Lock()

    def _now(self) -> str:
        return datetime.now().isoformat()

    async def submit(self, message: str,
                     context: Optional[Dict] = None) -> str:
        """提交任务，返回 task_id"""
        task_id = str(uuid.uuid4())

        async with self._lock:
            self._tasks[task_id] = {
                "task_id": task_id,
                "status": "pending",
                "progress": 0.0,
                "user_input": message,
                "final_output": None,
                "quality_score": None,
                "quality": None,
                "subtasks": [],
                "error": None,
                "execution_time": None,
                "created_at": self._now(),
                "completed_at": None,
            }
            self._queues[task_id] = asyncio.Queue()

        # 启动后台任务
        asyncio.create_task(self._run(task_id, message, context))

        return task_id

    async def _run(self, task_id: str, message: str,
                   context: Optional[Dict]):
        """后台执行 Agent.invoke()"""
        state = self._tasks.get(task_id)
        if not state:
            return

        state["status"] = "running"
        await self._emit(task_id, "phase", {
            "phase": "start", "message": "任务开始执行"})

        try:
            # 在独立线程中执行同步 invoke（避免阻塞事件循环）
            result: Dict[str, Any] = await asyncio.to_thread(
                self.agent.invoke, message, context)

            state["progress"] = 1.0
            state["status"] = "completed" if result.get("success") else "failed"
            state["final_output"] = result.get("final_output", "")
            state["quality_score"] = result.get("quality_score")
            state["execution_time"] = result.get("execution_time")
            state["error"] = result.get("error")
            state["completed_at"] = self._now()

            # 提取质量详情
            details = result.get("details", {})
            quality_data = details.get("quality", {})
            if quality_data:
                state["quality"] = QualityInfo(
                    completeness=quality_data.get("completeness", 0),
                    accuracy=quality_data.get("accuracy", 0),
                    timeliness=quality_data.get("timeliness", 0),
                    overall_score=quality_data.get("overall_score", 0),
                )

            # 提取子任务
            subtask_list = details.get("subtasks", [])
            state["subtasks"] = [
                SubtaskInfo(
                    task_id=st.get("task_id", ""),
                    title=st.get("title", ""),
                    description=st.get("description", ""),
                    tool_type=str(st.get("tool_type", "")),
                    status=st.get("status", "pending"),
                    error=st.get("error"),
                    result=st.get("result"),
                )
                for st in subtask_list
            ]

            await self._emit(task_id, "complete", {
                "success": result.get("success", False),
                "final_output": state["final_output"],
                "quality_score": state["quality_score"],
            })

        except Exception as e:
            state["status"] = "failed"
            state["error"] = str(e)
            state["completed_at"] = self._now()
            await self._emit(task_id, "error", {"message": str(e)})

    async def _emit(self, task_id: str, event_type: str,
                    data: Dict[str, Any]):
        """向该任务的 WS 队列发送进度事件"""
        q = self._queues.get(task_id)
        if q:
            try:
                evt = ProgressEvent(task_id, event_type, data)
                await asyncio.wait_for(q.put(evt), timeout=1.0)
            except asyncio.TimeoutError:
                pass

    # ---- 查询接口 ----

    def get_status(self, task_id: str) -> Optional[TaskStatusResponse]:
        """获取任务当前状态"""
        state = self._tasks.get(task_id)
        if not state:
            return None
        return TaskStatusResponse(**state)

    def get_history(self, limit: int = 20) -> List[TaskListItem]:
        """获取最近 N 个任务"""
        tasks = sorted(
            self._tasks.values(),
            key=lambda t: t.get("created_at", ""),
            reverse=True,
        )
        return [
            TaskListItem(
                task_id=t["task_id"],
                user_input=t["user_input"],
                status=t["status"],
                quality_score=t.get("quality_score"),
                execution_time=t.get("execution_time"),
                completed_at=t.get("completed_at"),
            )
            for t in tasks[:limit]
        ]

    def get_queue(self, task_id: str) -> Optional[asyncio.Queue]:
        """获取任务的进度事件队列（供 WS 使用）"""
        return self._queues.get(task_id)

    async def cleanup_task(self, task_id: str):
        """清理已完成的任务队列"""
        async with self._lock:
            self._queues.pop(task_id, None)

    @property
    def instance(self) -> OfficeAssistantAgent:
        return self.agent


# 全局单例
_agent_service: Optional[AgentService] = None


def get_agent_service() -> AgentService:
    global _agent_service
    if _agent_service is None:
        _agent_service = AgentService()
    return _agent_service
