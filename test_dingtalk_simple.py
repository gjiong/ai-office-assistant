"""
简单的钉钉工具测试
"""
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from agent.tools.dingtalk_tool import DingTalkTool

def test_dingtalk():
    """测试钉钉工具"""
    tool = DingTalkTool()

    print("测试钉钉工具基本功能...")

    # 测试1：文本消息
    print("\n1. 测试文本消息")
    result = tool.execute(
        message_type="text",
        content="这是一个测试消息"
    )
    print(f"结果: {result}")

    # 测试2：Markdown消息
    print("\n2. 测试Markdown消息")
    result = tool.execute(
        message_type="markdown",
        title="测试通知",
        content="## 测试标题\n\n这是一条测试消息"
    )
    print(f"结果: {result}")

    # 测试3：ActionCard消息
    print("\n3. 测试ActionCard消息")
    result = tool.execute(
        message_type="action_card",
        title="任务提醒",
        content="您有新的任务需要处理",
        single_title="查看详情",
        single_url="https://example.com"
    )
    print(f"结果: {result}")

    print("\n测试完成")

if __name__ == "__main__":
    test_dingtalk()