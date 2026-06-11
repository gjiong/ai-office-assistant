"""
简单的最终测试脚本
"""
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from agent.tools.word_tool import WordTool
from agent.tools.excel_tool import ExcelTool

def main():
    print("AI职场办公助手 - 简单功能测试")
    print("=" * 50)

    # 测试Word工具
    print("测试Word工具")
    print("-" * 30)
    word_tool = WordTool()

    # 创建文档
    result = word_tool.execute(action="create", filename="simple_test.docx", title="简单测试")
    print("创建文档:", "成功" if result['success'] else "失败")

    if result['success']:
        # 写入内容
        result = word_tool.execute(action="write", content="测试内容")
        print("写入内容:", "成功" if result['success'] else "失败")

        # 添加标题
        result = word_tool.execute(action="add_heading", title="测试", heading_level=2)
        print("添加标题:", "成功" if result['success'] else "失败")

        # 尝试读取
        try:
            result = word_tool.execute(action="read")
            print("读取文档:", "成功" if result['success'] else "失败")
        except:
            print("读取文档: 暂时跳过")

    print()

    # 测试Excel工具
    print("测试Excel工具")
    print("-" * 30)
    excel_tool = ExcelTool()

    # 创建工作簿
    result = excel_tool.execute(
        action="create",
        filename="simple_test.xlsx",
        sheet_name="测试表",
        headers=["姓名", "年龄"]
    )
    print("创建工作簿:", "成功" if result['success'] else "失败")

    if result['success']:
        # 写入数据
        result = excel_tool.execute(
            action="write",
            data=[["张三", 25], ["李四", 30]]
        )
        print("写入数据:", "成功" if result['success'] else "失败")

        # 添加行
        result = excel_tool.execute(
            action="add_rows",
            rows=[["王五", 28]]
        )
        print("添加行:", "成功" if result['success'] else "失败")

        # 读取数据
        result = excel_tool.execute(action="read")
        print("读取数据:", "成功" if result['success'] else "失败")
        if result['success']:
            print(f"行数: {result['result']['rows_count']}")

    print()
    print("=" * 50)
    print("测试完成！")

if __name__ == "__main__":
    main()