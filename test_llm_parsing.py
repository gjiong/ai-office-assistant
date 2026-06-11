#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试LLM解析能力
"""
import asyncio
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from agent.parser import TaskParser
from agent.models import TaskRequest


async def test_parsing():
    """测试不同输入的解析能力"""
    print("=== 测试LLM解析能力 ===\n")

    parser = TaskParser()

    # 测试不同的用户输入
    test_cases = [
        "创建一个Excel表格，包含姓名、年龄、部门三列，并添加3行数据",
        "帮我制作一个销售报表，包含产品名称、销量、单价，并添加一些示例数据",
        "生成一个Word文档，标题是'会议纪要'，内容是'今天开会讨论了项目进度'",
        "创建一个员工信息表，包含工号、姓名、工资，并添加5名员工的信息",
        "制作一个产品库存表，包含产品编号、产品名称、库存数量、单价"
    ]

    for i, user_input in enumerate(test_cases, 1):
        print(f"--- 测试案例 {i}: {user_input} ---")

        # 创建任务请求
        task_request = TaskRequest(
            user_input=user_input,
            priority=5
        )

        try:
            # 解析任务
            subtasks = await parser.parse(task_request)

            print(f"解析成功，生成 {len(subtasks)} 个子任务:")
            for task in subtasks:
                print(f"  - [{task.tool_type.value}] {task.title}")
                print(f"    参数: {task.parameters}")
                if task.dependencies:
                    print(f"    依赖: {task.dependencies}")
                print()

        except Exception as e:
            print(f"解析失败: {e}\n")

        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_parsing())