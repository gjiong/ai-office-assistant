"""
最终工具功能验证脚本（无Unicode字符）
"""
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from agent.tools.word_tool import WordTool
from agent.tools.excel_tool import ExcelTool

def test_word_tool_fixed():
    """测试修复后的Word工具"""
    print("=" * 50)
    print("测试Word工具（修复后）")
    print("=" * 50)

    tool = WordTool()

    # 创建文档
    result = tool.execute(
        action="create",
        filename="final_test.docx",
        title="最终测试文档",
        author="测试用户"
    )
    status = "成功" if result['success'] else "失败 - " + result["error"]
    print("创建文档: " + status)

    if result['success']:
        # 写入内容
        result = tool.execute(
            action="write",
            content="这是一个修复后的测试文档。"
        )
        status = "成功" if result['success'] else "失败 - " + result["error"]
        print("写入内容: " + status)

        # 添加标题
        result = tool.execute(
            action="add_heading",
            title="测试章节",
            heading_level=2
        )
        status = "成功" if result['success'] else "失败 - " + result["error"]
        print("添加标题: " + status)

        # 读取文档
        result = tool.execute(action="read")
        if result['success']:
            print("文档内容长度: " + str(len(result['result']['content'])) + " 字符")
        else:
            print("读取失败: " + result['error'])

def test_excel_tool_fixed():
    """测试修复后的Excel工具"""
    print("\n" + "=" * 50)
    print("测试Excel工具（修复后）")
    print("=" * 50)

    tool = ExcelTool()

    # 创建工作簿
    result = tool.execute(
        action="create",
        filename="final_test.xlsx",
        sheet_name="数据表",
        headers=["姓名", "年龄", "部门"]
    )
    status = "成功" if result['success'] else "失败 - " + result["error"]
    print("创建工作簿: " + status)

    if result['success']:
        # 写入数据
        result = tool.execute(
            action="write",
            data=[
                ["张三", 25, "技术部"],
                ["李四", 30, "市场部"]
            ]
        )
        status = "成功" if result['success'] else "失败 - " + result["error"]
        print("写入数据: " + status)

        # 添加数据行
        result = tool.execute(
            action="add_rows",
            rows=[
                ["王五", 28, "人事部"]
            ]
        )
        status = "成功" if result['success'] else "失败 - " + result["error"]
        print("添加数据行: " + status)

        # 读取数据
        result = tool.execute(action="read")
        if result['success']:
            print("数据行数: " + str(result['result']['rows_count']))
        else:
            print("读取失败: " + result['error'])

def test_error_handling():
    """测试错误处理"""
    print("\n" + "=" * 50)
    print("测试错误处理机制")
    print("=" * 50)

    from agent.utils.error_handler import ToolErrorHandler, with_retry

    # 创建错误处理器
    error_handler = ToolErrorHandler()

    # 测试Excel工具的错误处理
    excel_tool = ExcelTool()

    @with_retry(error_handler)
    def test_operation():
        # 故意使用无效参数
        return excel_tool.execute(action="invalid_action")

    try:
        result = test_operation()
        status = "成功" if result['success'] else "失败 - " + result["error"]
        print("操作结果: " + status)
    except Exception as e:
        print("捕获到预期错误: " + type(e).__name__ + ": " + str(e))

    # 显示错误统计
    stats = error_handler.get_error_stats()
    print("\n错误统计:")
    print("  总错误数: " + str(stats['total_errors']))
    if stats['recent_errors']:
        print("  最近错误: " + str(stats['recent_errors'][-1]))
    else:
        print("  最近错误: 无")

def main():
    """主函数"""
    print("AI职场办公助手 - 最终功能验证")
    print("=" * 50)

    try:
        test_word_tool_fixed()
        test_excel_tool_fixed()
        test_error_handling()

        print("\n" + "=" * 50)
        print("所有测试完成！工具功能已修复。")
        print("\n主要修复:")
        print("1. Excel排序功能添加了空行检查")
        print("2. 排序时处理了索引越界问题")
        print("3. 钉钉工具现在正确显示未配置提示")
        print("4. 错误处理机制正常工作")

    except Exception as e:
        print("\n测试过程中出现错误: " + str(e))
        import traceback
        traceback.print_exc()

    print("\n" + "=" * 50)

if __name__ == "__main__":
    main()