"""
用户认证模块

基于 Session Token 的简单认证方案。
用户数据存储在 data/users.json，密码 SHA256 哈希。
"""
import hashlib
import secrets
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from .model import LoginRequest, UserInfo

# 用户数据文件
_USERS_FILE = Path(__file__).parent.parent.parent / "data" / "users.json"
_USERS_FILE.parent.mkdir(parents=True, exist_ok=True)

# 默认管理员
DEFAULT_USERS = {
    "admin": {
        "password_hash": hashlib.sha256("admin123".encode()).hexdigest(),
        "display_name": "管理员",
        "role": "admin",
        "created_at": "2025-01-01T00:00:00",
    }
}

# 会话存储: token → {username, display_name, expires}
_active_sessions: Dict[str, Dict[str, Any]] = {}
SESSION_TIMEOUT = 3600 * 8  # 8 小时


def _load_users() -> Dict[str, Any]:
    """从文件加载用户"""
    if not _USERS_FILE.exists():
        _save_users(DEFAULT_USERS)
        return dict(DEFAULT_USERS)
    import json
    with open(_USERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_users(users: Dict[str, Any]):
    """保存用户到文件"""
    import json
    with open(_USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def authenticate(username: str, password: str) -> Optional[str]:
    """
    验证用户，返回 session token 或 None
    """
    users = _load_users()
    user = users.get(username)
    if not user:
        return None
    if user["password_hash"] != hash_password(password):
        return None

    token = secrets.token_hex(32)
    _active_sessions[token] = {
        "username": username,
        "display_name": user.get("display_name", username),
        "role": user.get("role", "user"),
        "expires": time.time() + SESSION_TIMEOUT,
        "created_at": datetime.now().isoformat(),
    }

    # 清理过期会话
    _clean_expired()

    return token


def get_session(token: Optional[str]) -> Optional[Dict[str, Any]]:
    """获取会话信息"""
    if not token:
        return None
    sess = _active_sessions.get(token)
    if not sess:
        return None
    if time.time() > sess["expires"]:
        _active_sessions.pop(token, None)
        return None
    # 续期
    sess["expires"] = time.time() + SESSION_TIMEOUT
    return sess


def logout(token: str):
    """登出"""
    _active_sessions.pop(token, None)


def register(username: str, password: str, display_name: str = "") -> Optional[str]:
    """注册新用户，返回 token"""
    users = _load_users()
    if username in users:
        return None  # 用户已存在

    users[username] = {
        "password_hash": hash_password(password),
        "display_name": display_name or username,
        "role": "user",
        "created_at": datetime.now().isoformat(),
    }
    _save_users(users)

    # 自动登录
    token = secrets.token_hex(32)
    _active_sessions[token] = {
        "username": username,
        "display_name": display_name or username,
        "role": "user",
        "expires": time.time() + SESSION_TIMEOUT,
        "created_at": datetime.now().isoformat(),
    }
    return token


def _clean_expired():
    """清理过期会话"""
    now = time.time()
    expired = [t for t, s in _active_sessions.items() if now > s["expires"]]
    for t in expired:
        _active_sessions.pop(t, None)
