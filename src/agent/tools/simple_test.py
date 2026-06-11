"""
简单的工具功能测试脚本

避免Unicode编码问题
"""
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from agent.tools.word_tool import WordTool
from agent.tools.excel_tool import ExcelTool
from agent.tools.dingtalk_tool import DingTalkTool
from agent.utils.error_handler import ToolErrorHandler, with_retry


def test_word_tool():
    """测试Word工具"""
    print("="*60)
    print("测试Word工具")
    print("="*60)

    word_tool = WordTool()
    error_handler = ToolErrorHandler()

    # 测试用例
    test_cases = [
        {
            "name": "创建文档",
            "action": "create",
            "filename": "test_word.docx",
            "title": "测试文档",
            "author": "测试用户",
            "company": "测试公司"
        },
        {
            "name": "写入内容",
            "action": "write",
            "content": "这是一个测试文档。包含多段内容。"
        },
        {
            "name": "添加标题",
            "action": "add_heading",
            "title": "重要信息",
            "heading_level": 2
        },
        {
            "name": "插入表格",
            "action": "insert_table",
            "rows": 3,
            "cols": 3,
            "headers": ["姓名", "年龄", "部门"]
        },
        {
            "name": "追加内容",
            "action": "append",
            "content": "这是追加的内容。"
        }
    ]

    results = []
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n[{i}] 测试: {test_case['name']}")

        try:
            # 使用重试装饰器
            @with_retry(error_handler)
            def execute_test():
                return word_tool.execute(**test_case)

            result = execute_test()
            if result.get("success"):
                print(f"  成功: {result.get('message', '')}")
                if result.get("result"):
                    print(f"  结果: {result['result']}")
            else:
                print(f"  失败: {result.get('error', '')}")

            results.append({"name": test_case["name"], "success": result.get("success", False)})

        except Exception as e:
            print(f"  异常: {str(e)}")
            results.append({"name": test_case["name"], "success": False})

    # 汇总结果
    success_count = sum(1 for r in results if r["success"])
    print(f"\n[汇总] Word工具测试结果: {success_count}/{len(results)} 成功")

    return results


def test_excel_tool():
    """测试Excel工具"""
    print("\n" + "="*60)
    print("测试Excel工具")
    print("="*60)

    excel_tool = ExcelTool()
    error_handler = ToolErrorHandler()

    # 测试用例
    test_cases = [
        {
            "name": "创建工作簿",
            "action": "create",
            "filename": "test_excel.xlsx",
            "sheet_name": "数据表",
            "headers": ["姓名", "年龄", "部门"]
        },
        {
            "name": "写入数据",
            "action": "write",
            "data": [
                ["张三", 25, "技术部"],
                ["李四", 30, "市场部"],
                ["王五", 28, "人事部"]
            ]
        },
        {
            "name": "添加数据行",
            "action": "add_rows",
            "rows": [
                ["赵六", 35, "财务部"],
                ["钱七", 22, "销售部"]
            ]
        },
        {
            "name": "数据分析",
            "action": "analyze",
            "analysis_type": "summary"
        },
        {
            "name": "排序数据",
            "action": "sort",
            "sort_key": "B",
            "sort_order": "desc"
        }
    ]

    results = []
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n[{i}] 测试: {test_case['name']}")

        try:
            # 使用重试装饰器
            @with_retry(error_handler)
            def execute_test():
                return excel_tool.execute(**test_case)

            result = execute_test()
            if result.get("success"):
                print(f"  成功: {result.get('message', '')}")
                if result.get("result"):
                    print(f"  结果: {result['result']}")
            else:
                print(f"  失败: {result.get('error', '')}")

            results.append({"name": test_case["name"], "success": result.get("success", False)})

        except Exception as e:
            print(f"  异常: {str(e)}")
            results.append({"name": test_case["name"], "success": False})

    # 汇总结果
    success_count = sum(1 for r in results if r["success"])
    print(f"\n[汇总] Excel工具测试结果: {success_count}/{len(results)} 成功")

    return results


def test_dingtalk_tool():
    """测试钉钉工具"""
    print("\n" + "="*60)
    print("测试钉钉工具")
    print("="*60)

    dingtalk_tool = DingTalkTool()
    error_handler = ToolErrorHandler()

    # 测试用例
    test_cases = [
        {
            "name": "文本消息",
            "message_type": "text",
            "content": "测试消息：AI职场办公助手测试消息",
            "at_mobiles": [],
            "is_at_all": False
        },
        {
            "name": "Markdown消息",
            "message_type": "markdown",
            "title": "测试通知",
            "content": "## 测试通知\n\n这是一条测试消息，用于验证钉钉工具功能。"
        },
        {
            "name": "ActionCard消息",
            "message_type": "action_card",
            "title": "任务提醒",
            "content": "您有新的任务需要处理",
            "btn_orientation": 0,
            "single_title": "查看详情",
            "single_url": "https://example.com"
        },
        {
            "name": "LinkCard消息",
            "message_type": "link_card",
            "title": "重要链接",
            "text": "点击查看详细信息",
            "message_url": "https://example.com",
            "pic_url": "https://example.com/logo.png"
        }
    ]

    results = []
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n[{i}] 测试: {test_case['name']}")

        try:
            # 使用重试装饰器
            @with_retry(error_handler)
            def execute_test():
                return dingtalk_tool.execute(**test_case)

            result = execute_test()
            if result.get("success"):
                print(f"  成功: {result.get('message', '')}")
                if result.get("result"):
                    print(f"  结果: {result['result']}")
            else:
                print(f"  失败: {result.get('error', '')}")
                if "未配置" in result.get("error", ""):
                    print(f"  提示: 请在.env文件中配置DINGTALK_WEBHOOK")

            results.append({"name": test_case["name"], "success": result.get("success", False)})

        except Exception as e:
            print(f"  异常: {str(e)}")
            results.append({"name": test_case["name"], "success": False})

    # 汇总结果
    success_count = sum(1 for r in results if r["success"])
    print(f"\n[汇总] 钉钉工具测试结果: {success_count}/{len(results)} 成功")

    return results


def main():
    """主测试函数"""
    print("AI职场办公助手 - 工具功能测试")
    print("="*60)

    # 测试所有工具
    word_results = test_word_tool()
    excel_results = test_excel_tool()
    dingtalk_results = test_dingtalk_tool()

    # 汇总结果
    total_tests = len(word_results) + len(excel_results) + len(dingtalk_results)
    total_success = sum(1 for r in word_results + excel_results + dingtalk_results if r["success"])

    print(f"\n测试完成！总计: {total_success}/{total_tests} 成功")

    if total_success == total_tests:
        print("所有测试通过！工具功能正常。")
    else:
        print(f"有 {total_tests - total_success} 个测试失败，请检查错误信息。")

    print("\n" + "="*60)


if __name__ == "__main__":
    main()