"""
文件服务路由 — 生成文件列表与下载

端点:
  GET  /api/v1/files             文件列表
  GET  /api/v1/files/download    文件下载
"""
from datetime import datetime
from pathlib import Path
from typing import List

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import FileResponse

from agent.utils.log_utils import get_logger

from ..model import FileInfo
from ..auth import get_session

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1/files", tags=["files"])

# 扫描目录
_OUTPUT_DIR = Path(__file__).parent.parent.parent.parent  # 项目根

FILE_TYPE_MAP = {
    ".docx": "word",
    ".doc": "word",
    ".xlsx": "excel",
    ".xls": "excel",
    ".csv": "excel",
}


def _scan_files() -> List[FileInfo]:
    """扫描项目根目录下的办公文件"""
    files = []
    for p in _OUTPUT_DIR.iterdir():
        if p.is_file() and p.suffix.lower() in FILE_TYPE_MAP:
            stat = p.stat()
            files.append(FileInfo(
                name=p.name,
                size=stat.st_size,
                type=FILE_TYPE_MAP.get(p.suffix.lower(), "other"),
                created=datetime.fromtimestamp(stat.st_ctime).isoformat(),
                path=p.name,
            ))
    files.sort(key=lambda f: f.created, reverse=True)
    return files


@router.get("", response_model=List[FileInfo],
            summary="获取生成的文件列表")
async def list_files(request: Request):
    _check_auth(request)
    return _scan_files()


@router.get("/download", summary="下载文件")
async def download_file(request: Request, name: str = Query(...)):
    _check_auth(request)
    file_path = _OUTPUT_DIR / name
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(
        path=str(file_path),
        filename=name,
        media_type="application/octet-stream",
    )


def _check_auth(request: Request):
    token = request.cookies.get("session_token")
    if not get_session(token):
        raise HTTPException(status_code=401, detail="请先登录")
