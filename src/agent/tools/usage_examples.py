"""
工具使用示例文档

展示如何使用各种办公软件工具
"""
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from agent.tools.word_tool import WordTool
from agent.tools.excel_tool import ExcelTool
from agent.tools.dingtalk_tool import DingTalkTool
from agent.utils.error_handler import ToolErrorHandler, with_retry, log_execution


def example_word_operations():
    """Word工具使用示例"""
    try:
        print("📝 Word工具使用示例")
    except UnicodeEncodeError:
        print("Word工具使用示例")

    word_tool = WordTool()

    # 示例1：创建文档
    result = word_tool.execute(
        action="create",
        filename="周报_2025.docx",
        title="2025年第1周工作周报",
        author="张三",
        company="ABC公司"
    )
    print(f"创建文档: {result}")

    # 示例2：写入内容
    result = word_tool.execute(
        action="write",
        content="本周工作总结：\n1. 完成了项目需求分析\n2. 参与了技术评审会议\n3. 编写了技术文档"
    )
    print(f"写入内容: {result}")

    # 示例3：添加标题
    result = word_tool.execute(
        action="add_heading",
        title="工作计划",
        heading_level=2
    )
    print(f"添加标题: {result}")

    # 示例4：插入表格
    result = word_tool.execute(
        action="insert_table",
        rows=4,
        cols=2,
        headers=["任务", "状态"]
    )
    print(f"插入表格: {result}")

    # 示例5：追加内容
    result = word_tool.execute(
        action="append",
        content="下周计划：\n1. 开始代码开发\n2. 进行单元测试"
    )
    print(f"追加内容: {result}")

    # 示例6：读取文档
    result = word_tool.execute(action="read")
    print(f"读取文档: {result}")


def example_excel_operations():
    """Excel工具使用示例"""
    print("\n📊 Excel工具使用示例")

    excel_tool = ExcelTool()

    # 示例1：创建工作簿
    result = excel_tool.execute(
        action="create",
        filename="员工信息表.xlsx",
        sheet_name="员工数据",
        headers=["姓名", "部门", "年龄", "入职日期", "薪资"]
    )
    print(f"创建工作簿: {result}")

    # 示例2：写入数据
    result = excel_tool.execute(
        action="write",
        data=[
            ["张三", "技术部", 25, "2023-01-01", 8000],
            ["李四", "市场部", 30, "2022-06-15", 9000],
            ["王五", "人事部", 28, "2023-03-10", 7500]
        ]
    )
    print(f"写入数据: {result}")

    # 示例3：添加更多数据行
    result = excel_tool.execute(
        action="add_rows",
        rows=[
            ["赵六", "财务部", 35, "2020-05-20", 10000],
            ["钱七", "销售部", 22, "2023-09-01", 6000]
        ]
    )
    print(f"添加数据行: {result}")

    # 示例4：数据分析
    result = excel_tool.execute(
        action="analyze",
        analysis_type="summary"
    )
    print(f"数据分析: {result}")

    # 示例5：排序
    result = excel_tool.execute(
        action="sort",
        sort_key="D",  # 按入职日期列排序
        sort_order="desc"  # 降序
    )
    print(f"排序数据: {result}")

    # 示例6：合并单元格
    result = excel_tool.execute(
        action="merge_cells",
        merge_range="A1:E1"
    )
    print(f"合并单元格: {result}")

    # 示例7：冻结窗格
    result = excel_tool.execute(
        action="freeze_panes",
        freeze_rows=1
    )
    print(f"冻结窗格: {result}")


def example_dingtalk_operations():
    """钉钉工具使用示例"""
    print("\n📱 钉钉工具使用示例")

    dingtalk_tool = DingTalkTool()

    # 示例1：发送文本消息
    result = dingtalk_tool.execute(
        message_type="text",
        content="📢 提醒：下午3点有部门会议，请准时参加。\n\n地点：3楼会议室",
        at_mobiles=["13800138000"],
        is_at_all=False
    )
    print(f"发送文本消息: {result}")

    # 示例2：发送Markdown消息
    result = dingtalk_tool.execute(
        message_type="markdown",
        title="📋 周报提醒",
        content="""
## 📋 本周工作总结

### 已完成
- ✅ 需求分析文档
- ✅ 技术评审会议
- ✅ 代码开发

### 下周计划
- 📅 开始项目实施
- 📅 准备演示材料

**负责人：** 张三
**截止日期：** 2025-01-10
        """
    )
    print(f"发送Markdown消息: {result}")

    # 示例3：发送ActionCard消息
    result = dingtalk_tool.execute(
        message_type="action_card",
        title="🚀 任务通知",
        content="新任务已分配给您，请查看详情并确认。",
        btn_orientation=0,
        single_title="查看任务",
        single_url="https://example.com/task/123"
    )
    print(f"发送ActionCard消息: {result}")

    # 示例4：发送LinkCard消息
    result = dingtalk_tool.execute(
        message_type="link_card",
        title="🔗 重要链接",
        text="点击查看项目文档",
        message_url="https://example.com/docs/project",
        pic_url="https://example.com/logo.png"
    )
    print(f"发送LinkCard消息: {result}")


def example_with_error_handling():
    """带错误处理的工具使用示例"""
    print("\n🛡️ 带错误处理的工具使用示例")

    # 创建错误处理器
    error_handler = ToolErrorHandler()

    # 创建工具实例
    excel_tool = ExcelTool()

    # 使用重试装饰器
    @with_retry(error_handler, max_retries=5)
    def safe_excel_operation(**kwargs):
        return excel_tool.execute(**kwargs)

    try:
        # 执行可能失败的操作
        result = safe_excel_operation(
            action="create",
            filename="test.xlsx"
        )
        print(f"操作结果: {result}")

    except Exception as e:
        print(f"操作失败: {e}")
        # 记录错误到日志系统
        print("错误已记录，可以查看错误统计")


def example_batch_operations():
    """批量操作示例"""
    print("\n🔄 批量操作示例")

    dingtalk_tool = DingTalkTool()

    # 批量发送消息
    messages = [
        {
            "message_type": "text",
            "content": "消息1：系统维护通知"
        },
        {
            "message_type": "markdown",
            "title": "消息2：日报模板",
            "content": "## 📊 今日工作日报"
        },
        {
            "message_type": "action_card",
            "title": "消息3：任务提醒",
            "content": "您有新的任务",
            "single_title": "查看",
            "single_url": "https://example.com"
        }
    ]

    # 批量发送
    result = dingtalk_tool.batch_send_messages(messages)
    print(f"批量发送结果: {result}")


def main():
    """主函数"""
    try:
        print("🎯 AI职场办公助手 - 工具使用示例")
        print("=" * 60)
    except UnicodeEncodeError:
        print("AI职场办公助手 - 工具使用示例")
        print("=" * 60)

    # 运行所有示例
    example_word_operations()
    example_excel_operations()
    example_dingtalk_operations()
    example_with_error_handling()
    example_batch_operations()

    print("\n" + "=" * 60)
    print("✅ 所有示例运行完成")
    print("\n💡 提示：")
    print("1. 使用前请确保相关库已安装")
    print("2. 钉钉工具需要配置Webhook地址")
    print("3. 可以根据需要扩展更多功能")


if __name__ == "__main__":
    main()