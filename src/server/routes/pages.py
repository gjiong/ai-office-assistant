"""
前端页面路由 — Jinja2 模板渲染
"""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from jinja2 import Environment, FileSystemLoader
from pathlib import Path

from ..auth import authenticate, register, get_session, logout as do_logout

router = APIRouter(tags=["pages"])

TEMPLATES_DIR = Path(__file__).parent.parent / "templates"
env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=True,
)


def _render(name: str, **ctx) -> HTMLResponse:
    """渲染模板并返回 HTMLResponse"""
    template = env.get_template(name)
    html = template.render(**ctx)
    return HTMLResponse(html)


def _get_user(request: Request):
    """从 Cookie 中获取当前用户"""
    token = request.cookies.get("session_token")
    return get_session(token)


# ---- 页面路由 ----

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, error: str = ""):
    user = _get_user(request)
    if user:
        return RedirectResponse(url="/chat")
    return _render("login.html", error=error, title="登录")


@router.get("/chat", response_class=HTMLResponse)
async def chat_page(request: Request):
    user = _get_user(request)
    if not user:
        return RedirectResponse(url="/login")
    return _render("chat.html", user=user, title="对话")


@router.get("/history", response_class=HTMLResponse)
async def history_page(request: Request):
    user = _get_user(request)
    if not user:
        return RedirectResponse(url="/login")
    return _render("history.html", user=user, title="历史")


@router.get("/", response_class=HTMLResponse)
async def index():
    return RedirectResponse(url="/chat")


# ---- 认证 API（表单提交） ----

@router.post("/api/auth/login")
async def api_login(request: Request):
    body = await request.form()
    username = body.get("username", "")
    password = body.get("password", "")
    token = authenticate(username, password)
    if not token:
        return _render("login.html", error="用户名或密码错误",
                       username=username)
    resp = RedirectResponse(url="/chat", status_code=303)
    resp.set_cookie("session_token", token, httponly=True, max_age=86400)
    return resp


@router.post("/api/auth/register")
async def api_register(request: Request):
    body = await request.form()
    username = body.get("username", "")
    password = body.get("password", "")
    display_name = body.get("display_name", "")
    token = register(username, password, display_name)
    if not token:
        return _render("login.html", error="用户名已存在",
                       username=username)
    resp = RedirectResponse(url="/chat", status_code=303)
    resp.set_cookie("session_token", token, httponly=True, max_age=86400)
    return resp


@router.get("/api/auth/logout")
async def api_logout(request: Request):
    token = request.cookies.get("session_token")
    if token:
        do_logout(token)
    resp = RedirectResponse(url="/login")
    resp.delete_cookie("session_token")
    return resp
