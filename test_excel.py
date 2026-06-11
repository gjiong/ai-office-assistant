#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试Excel工具功能
"""
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from agent.tools.excel_tool import ExcelTool

def test_excel():
    """测试Excel工具的基本功能"""
    print("=== 测试Excel工具 ===")

    tool = ExcelTool()

    # 1. 创建工作簿
    print("\n1. 创建工作簿...")
    result = tool.execute(
        action="create",
        filename="test_data.xlsx",
        sheet_name="测试表",
        headers=["姓名", "年龄", "部门"]
    )
    print(f"创建结果: {result}")

    if result["success"]:
        file_path = result["result"]["path"]
        print(f"文件创建成功: {file_path}")

        # 2. 添加数据行
        print("\n2. 添加数据行...")
        data_rows = [
            ["张三", 25, "技术部"],
            ["李四", 30, "销售部"],
            ["王五", 28, "人事部"]
        ]

        result = tool.execute(
            action="add_rows",
            rows=data_rows,
            sheet_name="测试表"
        )
        print(f"添加行结果: {result}")

        if result["success"]:
            print("数据添加成功!")

            # 3. 读取数据
            print("\n3. 读取数据...")
            read_result = tool._read_data(path=file_path)
            if read_result["success"]:
                print("文件内容:")
                for i, row in enumerate(read_result["result"]["data"]):
                    print(f"第{i+1}行: {row}")
            else:
                print(f"读取失败: {read_result['error']}")
        else:
            print(f"添加行失败: {result['error']}")

    # 4. 保存工作簿（如果有未保存的更改）
    if tool.current_workbook:
        print("\n4. 保存工作簿...")
        save_result = tool.save()
        print(f"保存结果: {save_result}")

if __name__ == "__main__":
    test_excel()