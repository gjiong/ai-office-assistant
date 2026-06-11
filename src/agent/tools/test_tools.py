"""
工具功能测试脚本

测试所有办公软件工具的功能
"""
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from agent.tools.word_tool import WordTool
from agent.tools.excel_tool import ExcelTool
from agent.tools.dingtalk_tool import DingTalkTool


def _status(result):
    """返回成功/失败状态字符串"""
    return "PASS" if result.get("success") else "FAIL"


def test_word_tool():
    """测试Word工具"""
    print("\n" + "=" * 60)
    print("Test: WordTool")
    print("=" * 60)

    word_tool = WordTool()

    test_cases = [
        {
            "name": "Create Document",
            "action": "create",
            "filename": "test_word.docx",
            "title": "Test Document",
            "author": "Test User",
            "company": "Test Company"
        },
        {
            "name": "Write Content",
            "action": "write",
            "content": "This is a test document with multiple paragraphs."
        },
        {
            "name": "Add Heading",
            "action": "add_heading",
            "title": "Important Info",
            "heading_level": 2
        },
        {
            "name": "Insert Table",
            "action": "insert_table",
            "rows": 3,
            "cols": 3,
            "headers": ["Name", "Age", "Department"]
        },
        {
            "name": "Append Content",
            "action": "append",
            "content": "This is appended content."
        },
        {
            "name": "Read Document",
            "action": "read"
        }
    ]

    results = []
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n[{i}] {test_case['name']}")

        try:
            result = word_tool.execute(**test_case)
            print(f"    {_status(result)}: {result.get('message') or result.get('error', '')}")
            results.append({"name": test_case["name"], "success": result.get("success", False)})
        except Exception as e:
            print(f"    EXCEPTION: {str(e)}")
            results.append({"name": test_case["name"], "success": False})

    success_count = sum(1 for r in results if r["success"])
    print(f"\nWordTool Result: {success_count}/{len(results)} passed")
    return results


def test_excel_tool():
    """测试Excel工具"""
    print("\n" + "=" * 60)
    print("Test: ExcelTool")
    print("=" * 60)

    excel_tool = ExcelTool()

    test_cases = [
        {
            "name": "Create Workbook",
            "action": "create",
            "filename": "test_excel.xlsx",
            "sheet_name": "Data",
            "headers": ["Name", "Age", "Department"]
        },
        {
            "name": "Write Data",
            "action": "write",
            "data": [
                ["Alice", 25, "Engineering"],
                ["Bob", 30, "Marketing"],
                ["Charlie", 28, "HR"]
            ]
        },
        {
            "name": "Add Rows",
            "action": "add_rows",
            "rows": [
                ["David", 35, "Finance"],
                ["Eve", 22, "Sales"]
            ]
        },
        {
            "name": "Read Data",
            "action": "read"
        },
        {
            "name": "Analyze Data",
            "action": "analyze",
            "analysis_type": "summary"
        },
        {
            "name": "Sort Data",
            "action": "sort",
            "sort_key": "B",
            "sort_order": "desc"
        },
        {
            "name": "Filter Data",
            "action": "filter",
            "criteria": {"B": ">25"}
        },
        {
            "name": "Merge Cells",
            "action": "merge_cells",
            "merge_range": "A1:A1"
        },
        {
            "name": "Freeze Panes",
            "action": "freeze_panes",
            "freeze_rows": 1
        }
    ]

    results = []
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n[{i}] {test_case['name']}")

        try:
            result = excel_tool.execute(**test_case)
            print(f"    {_status(result)}: {result.get('message') or result.get('error', '')}")
            results.append({"name": test_case["name"], "success": result.get("success", False)})
        except Exception as e:
            print(f"    EXCEPTION: {str(e)}")
            results.append({"name": test_case["name"], "success": False})

    success_count = sum(1 for r in results if r["success"])
    print(f"\nExcelTool Result: {success_count}/{len(results)} passed")
    return results


def test_dingtalk_tool():
    """测试钉钉工具"""
    print("\n" + "=" * 60)
    print("Test: DingTalkTool")
    print("=" * 60)

    dingtalk_tool = DingTalkTool()

    # All will fail due to no webhook configured - that's expected
    test_cases = [
        {
            "name": "Text Message",
            "message_type": "text",
            "content": "Test message from AI Assistant."
        },
        {
            "name": "Markdown Message",
            "message_type": "markdown",
            "title": "Test Notice",
            "content": "## Test\n\nThis is a test markdown message."
        },
        {
            "name": "ActionCard Message",
            "message_type": "action_card",
            "title": "Task Reminder",
            "content": "You have a new task.",
            "single_title": "View",
            "single_url": "https://example.com"
        },
        {
            "name": "LinkCard Message",
            "message_type": "link_card",
            "title": "Important Link",
            "text": "Click for details",
            "message_url": "https://example.com"
        }
    ]

    results = []
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n[{i}] {test_case['name']}")

        try:
            result = dingtalk_tool.execute(**test_case)
            print(f"    {_status(result)}: {result.get('message') or result.get('error', '')}")
            results.append({"name": test_case["name"], "success": result.get("success", False)})
        except Exception as e:
            print(f"    EXCEPTION: {str(e)}")
            results.append({"name": test_case["name"], "success": False})

    success_count = sum(1 for r in results if r["success"])
    print(f"\nDingTalkTool Result: {success_count}/{len(results)} passed")
    return results


def main():
    """主测试函数"""
    print("AI Office Assistant - Tool Tests")
    print("=" * 60)

    word_results = test_word_tool()
    excel_results = test_excel_tool()
    dingtalk_results = test_dingtalk_tool()

    total_tests = len(word_results) + len(excel_results) + len(dingtalk_results)
    total_success = sum(1 for r in word_results + excel_results + dingtalk_results if r["success"])

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total: {total_success}/{total_tests} passed")
    print(f"  WordTool:  {sum(1 for r in word_results if r['success'])}/{len(word_results)}")
    print(f"  ExcelTool: {sum(1 for r in excel_results if r['success'])}/{len(excel_results)}")
    print(f"  DingTalk:  {sum(1 for r in dingtalk_results if r['success'])}/{len(dingtalk_results)}")

    if total_success == total_tests:
        print("\nAll tests passed!")
    else:
        failed = total_tests - total_success
        print(f"\n{failed} test(s) failed. Check above for details.")

    print("=" * 60)


if __name__ == "__main__":
    main()
