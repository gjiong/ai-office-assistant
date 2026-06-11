"""
FastAPI 入口 — AI 职场办公助手 Web 服务

完整功能:
  - 用户认证 (Session-based)
  - REST API (会话隔离的任务提交/查询/列表)
  - WebSocket 实时进度
  - 文件下载
  - 前端页面 (Jinja2 模板)
  - 静态资源挂载

启动: uvicorn src.server.app:app --reload --host 127.0.0.1 --port 8080
"""
import sys
from pathlib import Path

# 确保 src 在 sys.path 中
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .routes.tasks import router as tasks_router, health_router
from .routes.pages import router as pages_router
from .routes.files import router as files_router
from .ws import router as ws_router

# ---- 静态资源目录 ----
STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

# ---- 创建应用 ----
app = FastAPI(
    title="AI 职场办公助手",
    description="自然语言驱动的办公自动化 Agent",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# ---- CORS ----
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- 挂载静态资源 ----
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# ---- 注册路由 ----
app.include_router(pages_router)    # 前端页面 / /chat /history /login
app.include_router(tasks_router)    # REST API /api/v1/tasks/*
app.include_router(files_router)    # 文件服务 /api/v1/files/*
app.include_router(health_router)   # 健康检查 /health
app.include_router(ws_router)       # WebSocket /ws/{task_id}
