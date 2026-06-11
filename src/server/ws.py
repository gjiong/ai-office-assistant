"""
WebSocket 端点 — 实时任务进度推送

协议（Server → Client JSON）:
  {"type": "phase",    "data": {"phase": "start", "message": "..."}}
  {"type": "complete", "data": {"success": true, "final_output": "..."}}
  {"type": "error",    "data": {"message": "..."}}
"""
import asyncio
import json
from typing import Dict, Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from agent.utils.log_utils import get_logger

from .agent_service import get_agent_service

logger = get_logger(__name__)

router = APIRouter()

# task_id → {WebSocket, ...} 多客户端支持
_active_connections: Dict[str, Set[WebSocket]] = {}

_service = get_agent_service()


@router.websocket("/ws/{task_id}")
async def websocket_endpoint(ws: WebSocket, task_id: str):
    """WebSocket 端点：实时推送指定任务的进度"""
    await ws.accept()
    logger.info(f"WS 已连接: {task_id}")

    # 注册连接
    if task_id not in _active_connections:
        _active_connections[task_id] = set()
    _active_connections[task_id].add(ws)

    try:
        # 发送确认
        await ws.send_json({
            "type": "connected",
            "data": {"task_id": task_id}
        })

        # 获取进度队列
        q = _service.get_queue(task_id)
        if q is None:
            # 检查任务是否已有结果（已完成）
            status = _service.get_status(task_id)
            if status:
                await ws.send_json({
                    "type": "complete",
                    "data": {
                        "success": status.status == "completed",
                        "final_output": status.final_output,
                        "quality_score": status.quality_score,
                    }
                })
            else:
                await ws.send_json({
                    "type": "error",
                    "data": {"message": "任务不存在"}
                })
            return

        # 持续读取进度事件
        while True:
            try:
                evt = await asyncio.wait_for(q.get(), timeout=2.0)
                await ws.send_json(evt.to_dict())

                # 任务完成或出错后退出
                if evt.type in ("complete", "error"):
                    break

            except asyncio.TimeoutError:
                # 发心跳保持连接
                try:
                    await ws.send_json({"type": "heartbeat", "data": {}})
                except Exception:
                    break

    except WebSocketDisconnect:
        logger.info(f"WS 已断开: {task_id}")
    except Exception as e:
        logger.error(f"WS 异常: {e}")
        try:
            await ws.send_json({
                "type": "error",
                "data": {"message": str(e)}
            })
        except Exception:
            pass
    finally:
        # 清理连接
        conns = _active_connections.get(task_id, set())
        conns.discard(ws)
        if not conns:
            _active_connections.pop(task_id, None)
            # 队列无监���者时清理
            await _service.cleanup_task(task_id)
