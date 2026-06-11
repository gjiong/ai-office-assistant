#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI职场办公助手 - Web前端界面（简化版）

基于Streamlit构建的Web应用，提供用户登录、任务执行等功能
"""

import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime
from pathlib import Path
import hashlib
import uuid
import time

# 页面配置
st.set_page_config(
    page_title="AI职场办公助手",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 添加src目录到路径
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from agent import OfficeAssistantAgent
from agent.config import get_config

# 初始化配置
config = get_config()

# 用户数据存储
USER_DATA_FILE = Path(config.data_dir) / "users.json"
if not USER_DATA_FILE.parent.exists():
    USER_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

# 确保用户数据文件存在
if not USER_DATA_FILE.exists():
    with open(USER_DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump({}, f, ensure_ascii=False, indent=2)

def load_users():
    """加载用户数据"""
    try:
        with open(USER_DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {}

def save_users(users):
    """保存用户数据"""
    with open(USER_DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

def hash_password(password):
    """密码哈希"""
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(username, password):
    """注册用户"""
    users = load_users()
    if username in users:
        return False, "用户名已存在"

    users[username] = {
        'password': hash_password(password),
        'created_at': datetime.now().isoformat(),
        'login_count': 0,
        'last_login': None
    }
    save_users(users)
    return True, "注册成功"

def authenticate_user(username, password):
    """认证用户"""
    users = load_users()
    if username not in users:
        return False

    if users[username]['password'] == hash_password(password):
        # 更新登录信息
        users[username]['login_count'] += 1
        users[username]['last_login'] = datetime.now().isoformat()
        save_users(users)
        return True

    return False

# 初始化会话状态
def init_session_state():
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    if 'username' not in st.session_state:
        st.session_state.username = ""
    if 'agent' not in st.session_state:
        st.session_state.agent = None
    if 'history' not in st.session_state:
        st.session_state.history = []

# 登录页面
def show_login():
    st.markdown("# 🏢 AI职场办公助手")
    st.markdown("### 欢迎使用智能办公助手系统")

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("##### 🔐 用户登录")
        username = st.text_input("用户名")
        password = st.text_input("密码", type="password")

        if st.button("登录", type="primary"):
            if authenticate_user(username, password):
                st.session_state.logged_in = True
                st.session_state.username = username
                st.success("登录成功！")
                time.sleep(1)
                st.rerun()
            else:
                st.error("用户名或密码错误")

    with col2:
        st.markdown("##### 📝 用户注册")
        reg_username = st.text_input("新用户名", key="reg_user")
        reg_password = st.text_input("新密码", type="password", key="reg_pass")
        confirm_password = st.text_input("确认密码", type="password", key="confirm_pass")

        if st.button("注册"):
            if not reg_username or not reg_password:
                st.error("请填写完整信息")
            elif reg_password != confirm_password:
                st.error("两次密码不一致")
            else:
                success, msg = register_user(reg_username, reg_password)
                st.success(msg) if success else st.error(msg)

# 主界面
def show_main():
    # 侧边栏
    with st.sidebar:
        st.markdown(f"### 👤 欢迎, {st.session_state.username}")

        if st.button("🏠 首页"):
            st.session_state.page = "home"
        if st.button("📄 Word文档"):
            st.session_state.page = "word"
        if st.button("📊 Excel表格"):
            st.session_state.page = "excel"
        if st.button("📋 历史记录"):
            st.session_state.page = "history"

        if st.button("🚪 退出登录"):
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.rerun()

    # 主内容区
    if 'page' not in st.session_state:
        st.session_state.page = "home"

    if st.session_state.page == "home":
        show_home()
    elif st.session_state.page == "word":
        show_word()
    elif st.session_state.page == "excel":
        show_excel()
    elif st.session_state.page == "history":
        show_history()

def show_home():
    st.markdown("# 🏠 AI职场办公助手")
    st.markdown("### 您的智能办公伙伴")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.info("📄 **文档处理**")
        st.write("创建和编辑Word文档")
        st.write("- 自动生成报告")
        st.write("- 会议纪要")
        st.write("- 工作计划")

    with col2:
        st.info("📊 **数据处理**")
        st.write("Excel表格处理")
        st.write("- 数据分析")
        st.write("- 图表生成")
        st.write("- 公式计算")

    with col3:
        st.info("📤 **消息推送**")
        st.write("钉钉消息发送")
        st.write("- 通知提醒")
        st.write("- 工作汇报")
        st.write("- 团队协作")

    st.markdown("\n### 💡 使用示例")
    examples = [
        "创建一个销售报表，包含产品名称、销量、单价",
        "生成周报文档，总结本周工作成果",
        "制作员工信息表，包含姓名、部门、职位",
        "发送会议通知给团队成员"
    ]

    for i, example in enumerate(examples, 1):
        st.markdown(f"{i}. **{example}**")

def show_word():
    st.markdown("# 📄 Word文档生成")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.markdown("#### 📝 输入您的需求")
        task_input = st.text_area(
            "请描述您要创建的Word文档：",
            height=150,
            placeholder="例如：创建一个月度工作总结，包含本月完成的工作、遇到的问题、下月计划等..."
        )

        doc_title = st.text_input("文档标题", value="工作总结")

        if st.button("🚀 生成文档", type="primary", use_container_width=True):
            if not task_input.strip():
                st.error("请输入您的需求")
            else:
                with st.spinner("正在生成文档..."):
                    try:
                        # 初始化Agent
                        if st.session_state.agent is None:
                            st.session_state.agent = OfficeAssistantAgent()

                        result = st.session_state.agent.invoke(task_input)

                        if result.get("success"):
                            st.success("文档生成成功！")

                            # 保存到历史
                            history_item = {
                                'type': 'word',
                                'task': task_input,
                                'result': result,
                                'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                            }
                            st.session_state.history.append(history_item)

                            # 显示下载链接
                            st.markdown("#### 📥 下载文档")
                            st.info("文档已生成，请在本地查看生成的文件")

                        else:
                            st.error(f"生成失败: {result.get('error', '未知错误')}")

                    except Exception as e:
                        st.error(f"执行错误: {str(e)}")

    with col2:
        st.markdown("#### 📋 快速模板")

        templates = {
            "工作周报": """创建工作周报，包含：
1. 本周工作总结
2. 遇到的问题
3. 下周计划
4. 需要协助的事项""",

            "会议纪要": """创建会议纪要，包含：
1. 会议基本信息
2. 参会人员
3. 会议议题
4. 决议事项
5. 行动计划""",

            "项目报告": """创建项目报告，包含：
1. 项目概况
2. 进度说明
3. 风险评估
4. 下阶段计划"""
        }

        selected = st.selectbox("选择模板", list(templates.keys()))
        if selected:
            st.text_area("模板内容", templates[selected], height=150, disabled=True)
            if st.button("使用模板"):
                st.session_state.task_input = templates[selected]
                st.rerun()

def show_excel():
    st.markdown("# 📊 Excel表格生成")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.markdown("#### 📝 输入您的需求")
        task_input = st.text_area(
            "请描述您要创建的Excel表格：",
            height=150,
            placeholder="例如：创建一个员工信息表，包含姓名、年龄、部门、工资等列..."
        )

        excel_filename = st.text_input("文件名", value="数据表格.xlsx")

        if st.button("🚀 生成表格", type="primary", use_container_width=True):
            if not task_input.strip():
                st.error("请输入您的需求")
            else:
                with st.spinner("正在生成表格..."):
                    try:
                        # 初始化Agent
                        if st.session_state.agent is None:
                            st.session_state.agent = OfficeAssistantAgent()

                        result = st.session_state.agent.invoke(task_input)

                        if result.get("success"):
                            st.success("表格生成成功！")

                            # 保存到历史
                            history_item = {
                                'type': 'excel',
                                'task': task_input,
                                'result': result,
                                'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                            }
                            st.session_state.history.append(history_item)

                            # 显示预览
                            st.markdown("#### 📋 表格预览")
                            st.info("表格已生成，请查看生成的Excel文件")

                        else:
                            st.error(f"生成失败: {result.get('error', '未知错误')}")

                    except Exception as e:
                        st.error(f"执行错误: {str(e)}")

    with col2:
        st.markdown("#### 📊 常用表格模板")

        templates = {
            "员工信息表": """列名：工号、姓名、年龄、部门、职位、入职日期、工资
数据：5-10名员工的基本信息""",

            "销售报表": """列名：产品名称、销量、单价、销售额、日期
数据：3-5个产品的销售数据""",

            "库存管理": """列名：产品编号、产品名称、库存数量、单价、总价值
数据：5-8个产品的库存信息"""
        }

        selected = st.selectbox("选择模板", list(templates.keys()))
        if selected:
            st.text_area("模板说明", templates[selected], height=150, disabled=True)
            if st.button("使用模板"):
                task_input = f"帮我创建一个{templates[selected]}"
                st.session_state.task_input = task_input
                st.rerun()

def show_history():
    st.markdown("# 📋 执行历史")

    if not st.session_state.history:
        st.info("暂无执行历史")
        return

    # 按时间倒序显示
    for i, record in enumerate(reversed(st.session_state.history)):
        with st.expander(f"任务 {i+1} - {record['time']}"):
            st.markdown(f"**类型**: {record['type']}")
            st.markdown(f"**需求**: {record['task']}")

            if record['result'].get('success'):
                st.markdown("**状态**: ✅ 成功")

                # 显示子任务
                subtasks = record['result'].get('details', {}).get('subtasks', [])
                if subtasks:
                    st.markdown("**子任务**:")
                    for task in subtasks:
                        st.write(f"- [{task.get('tool_type', 'unknown')}] {task.get('title', '无标题')}")

                # 显示质量评分
                quality_score = record['result'].get('quality_score', 0)
                st.markdown(f"**质量评分**: {quality_score*100:.1f}/100")
            else:
                st.markdown("**状态**: ❌ 失败")
                st.markdown(f"**错误信息**: {record['result'].get('error', '未知错误')}")

def main():
    init_session_state()

    if not st.session_state.logged_in:
        show_login()
    else:
        show_main()

if __name__ == "__main__":
    main()