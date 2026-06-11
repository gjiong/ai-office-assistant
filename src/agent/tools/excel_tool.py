"""
Excel数据处理工具

提供读取、写入、计算、分析Excel数据的功能
"""
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from datetime import datetime

from .base_tool import BaseTool
from ..utils.log_utils import get_logger

logger = get_logger(__name__)


class ExcelTool(BaseTool):
    """
    Excel数据处理工具

    支持的操作：
    - create: 创建新工作簿
    - write: 写入数据
    - add_rows: 添加数据行
    - read: 读取数据
    - calculate: 执行计算
    - analyze: 数据分析
    - chart: 生成图表
    """

    REQUIRED_DEPENDENCIES = ["openpyxl"]

    def __init__(self):
        """初始化Excel工具"""
        super().__init__()
        self.current_workbook = None
        self.current_sheet = None
        self.workbook_path = None

    @property
    def description(self) -> str:
        """工具描述"""
        return (
            "Excel数据处理工具，支持读取、写入、计算、分析Excel数据。"
            "操作包括: create(创建), write(写入), add_rows(添加行), read(读取), calculate(计算), analyze(分析)"
        )

    @property
    def parameters_schema(self) -> Dict[str, Any]:
        """工具参数Schema"""
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["create", "write", "add_rows", "read", "calculate", "analyze", "chart", "filter", "sort", "merge_cells", "freeze_panes"],
                    "description": "操作类型"
                },
                "filename": {
                    "type": "string",
                    "description": "文件名"
                },
                "sheet_name": {
                    "type": "string",
                    "description": "工作表名称"
                },
                "data": {
                    "type": "object",
                    "description": "数据（写入或计算时使用）"
                },
                "range": {
                    "type": "string",
                    "description": "单元格范围"
                },
                "rows": {
                    "type": "array",
                    "description": "数据行（用于add_rows等操作）"
                },
                "headers": {
                    "type": "array",
                    "description": "表头列表"
                },
                "criteria": {
                    "type": "object",
                    "description": "筛选条件"
                },
                "sort_key": {
                    "type": "string",
                    "description": "排序关键字段"
                },
                "sort_order": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "description": "排序顺序"
                },
                "merge_range": {
                    "type": "string",
                    "description": "合并单元格范围"
                },
                "freeze_rows": {
                    "type": "integer",
                    "description": "冻结行数"
                },
                "freeze_cols": {
                    "type": "integer",
                    "description": "冻结列数"
                }
            },
            "required": ["action"]
        }

    def execute(self, **kwargs) -> Dict[str, Any]:
        """
        执行Excel操作

        Args:
            action: 操作类型
            filename: 文件名
            sheet_name: 工作表名
            data: 数据
            range: 单元格范围

        Returns:
            执行结果
        """
        action = kwargs.get("action", "")

        try:
            if action == "create":
                return self._create_workbook(**kwargs)
            elif action == "write":
                return self._write_data(**kwargs)
            elif action == "add_rows":
                return self._add_rows(**kwargs)
            elif action == "read":
                return self._read_data(**kwargs)
            elif action == "calculate":
                return self._calculate(**kwargs)
            elif action == "analyze":
                return self._analyze(**kwargs)
            elif action == "chart":
                return self._create_chart(**kwargs)
            elif action == "filter":
                return self._filter_data(**kwargs)
            elif action == "sort":
                return self._sort_data(**kwargs)
            elif action == "merge_cells":
                return self._merge_cells(**kwargs)
            elif action == "freeze_panes":
                return self._freeze_panes(**kwargs)
            else:
                return {
                    "success": False,
                    "error": f"不支持的操作: {action}"
                }
        except Exception as e:
            return {
                "success": False,
                "error": f"Excel操作失败: {str(e)}"
            }

    def _create_workbook(self, **kwargs) -> Dict[str, Any]:
        """
        创建新工作簿

        Args:
            filename: 文件名
            sheet_name: 初始工作表名
            headers: 表头列表

        Returns:
            执行结果
        """
        try:
            from openpyxl import Workbook

            filename = kwargs.get("filename", f"workbook_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx")

            # 确保文件名有扩展名
            if not filename.endswith(".xlsx"):
                filename += ".xlsx"

            # 创建工作簿
            self.current_workbook = Workbook()
            self.current_sheet = self.current_workbook.active
            self.workbook_path = Path.cwd() / filename

            # 设置工作表名
            sheet_name = kwargs.get("sheet_name", "Sheet1")
            self.current_sheet.title = sheet_name

            # 添加表头（如果提供）
            headers = kwargs.get("headers", kwargs.get("columns", []))
            if headers:
                if isinstance(headers, str):
                    # 如果是字符串，按逗号分割
                    headers = [h.strip() for h in headers.split(",")]
                elif not isinstance(headers, (list, tuple)):
                    headers = [str(headers)]

                for j, header in enumerate(headers, 1):
                    # 确保表头是字符串
                    if not isinstance(header, str):
                        header = str(header)
                    self.current_sheet.cell(row=1, column=j, value=header)

            # 保存工作簿
            self.workbook_path = Path.cwd() / filename
            self.workbook_path.parent.mkdir(parents=True, exist_ok=True)
            self.current_workbook.save(str(self.workbook_path))

            return {
                "success": True,
                "result": {
                    "filename": filename,
                    "path": str(self.workbook_path),
                    "sheet_name": sheet_name,
                    "headers": headers if headers else None
                },
                "message": f"已创建并保存工作簿: {filename}"
            }

        except ImportError:
            return {
                "success": False,
                "error": "openpyxl 未安装，请运行: pip install openpyxl"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"创建工作簿失败: {str(e)}"
            }

    def _write_data(self, **kwargs) -> Dict[str, Any]:
        """
        写入数据到工作表

        Args:
            data: 要写入的数据（列表、字典等）
            range: 单元格范围（可选）
            sheet_name: 工作表名（可选）

        Returns:
            执行结果
        """
        if self.current_workbook is None:
            return {
                "success": False,
                "error": "没有打开的工作簿"
            }

        try:
            from openpyxl import load_workbook

            # 切换工作表
            sheet_name = kwargs.get("sheet_name")
            if sheet_name:
                if sheet_name in self.current_workbook.sheetnames:
                    self.current_sheet = self.current_workbook[sheet_name]
                else:
                    self.current_sheet = self.current_workbook.create_sheet(sheet_name)

            data = kwargs.get("data")
            cell_range = kwargs.get("range")

            if isinstance(data, (list, tuple)):
                # 处理列表/元组数据
                if cell_range:
                    # 写入到指定范围
                    start_row, start_col = self._parse_range(cell_range)
                    for i, row_data in enumerate(data):
                        if isinstance(row_data, (list, tuple)):
                            for j, value in enumerate(row_data):
                                # 确保值是可序列化的
                                if value is None:
                                    value = ""
                                elif isinstance(value, (datetime,)):
                                    value = value.isoformat()
                                self.current_sheet.cell(
                                    row=start_row + i,
                                    column=start_col + j,
                                    value=value
                                )
                        else:
                            # 确保值是可序列化的
                            value = row_data
                            if value is None:
                                value = ""
                            elif isinstance(value, (datetime,)):
                                value = value.isoformat()
                            self.current_sheet.cell(
                                row=start_row + i,
                                column=start_col,
                                value=value
                            )
                else:
                    # 从A1开始写入
                    for i, row_data in enumerate(data, 1):
                        if isinstance(row_data, (list, tuple)):
                            for j, value in enumerate(row_data, 1):
                                # 确保值是可序列化的
                                if value is None:
                                    value = ""
                                elif isinstance(value, (datetime,)):
                                    value = value.isoformat()
                                self.current_sheet.cell(row=i, column=j, value=value)
                        else:
                            # 确保值是可序列化的
                            value = row_data
                            if value is None:
                                value = ""
                            elif isinstance(value, (datetime,)):
                                value = value.isoformat()
                            self.current_sheet.cell(row=i, column=1, value=value)

            elif isinstance(data, dict):
                # 处理字典数据（键值对）
                if cell_range:
                    start_row, start_col = self._parse_range(cell_range)
                    for i, (key, value) in enumerate(data.items()):
                        # 确保键和值是可序列化的
                        key = str(key) if not isinstance(key, str) else key
                        if value is None:
                            value = ""
                        elif isinstance(value, (datetime,)):
                            value = value.isoformat()
                        self.current_sheet.cell(row=start_row + i, column=start_col, value=key)
                        self.current_sheet.cell(row=start_row + i, column=start_col + 1, value=value)
                else:
                    for i, (key, value) in enumerate(data.items(), 1):
                        # 确保键和值是可序列化的
                        key = str(key) if not isinstance(key, str) else key
                        if value is None:
                            value = ""
                        elif isinstance(value, (datetime,)):
                            value = value.isoformat()
                        self.current_sheet.cell(row=i, column=1, value=key)
                        self.current_sheet.cell(row=i, column=2, value=value)

            return {
                "success": True,
                "result": {
                    "data_type": type(data).__name__,
                    "sheet_name": self.current_sheet.title
                },
                "message": "数据已写入工作表"
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"写入数据失败: {str(e)}"
            }

    def _add_rows(self, **kwargs) -> Dict[str, Any]:
        """
        添加数据行到工作表

        Args:
            rows: 要添加的行数据（列表的列表，或字典列表）
            sheet_name: 工作表名（可选）
            start_row: 起始行（可选，默认从最后一行开始）
            filename: 文件名（可选，如果工作簿未打开）

        Returns:
            执行结果
        """
        # 如果没有打开的工作簿，尝试从文件加载
        if self.current_workbook is None:
            filename = kwargs.get("filename")
            if filename:
                try:
                    from openpyxl import load_workbook
                    self.workbook_path = Path(filename) if isinstance(filename, str) else filename
                    self.current_workbook = load_workbook(str(self.workbook_path))
                    self.current_sheet = self.current_workbook.active
                except Exception as e:
                    return {
                        "success": False,
                        "error": f"无法加载工作簿: {str(e)}"
                    }
            else:
                return {
                    "success": False,
                    "error": "没有打开的工作簿，请指定filename参数"
                }

        if self.current_sheet is None:
            return {
                "success": False,
                "error": "没有打开的工作表"
            }

        try:
            rows = kwargs.get("rows", kwargs.get("data", []))

            if not rows:
                return {
                    "success": False,
                    "error": "未指定要添加的数据"
                }

            # 获取起始行
            start_row = kwargs.get("start_row", self.current_sheet.max_row + 1)

            # 获取表头（第一行）
            headers = []
            for cell in self.current_sheet[1]:
                if cell.value:
                    headers.append(cell.value)
                else:
                    break

            # 添加数据行
            for i, row_data in enumerate(rows):
                if isinstance(row_data, dict):
                    # 字典格式：根据表头顺序取值
                    for j, header in enumerate(headers, 1):
                        value = row_data.get(header, "")
                        # 确保值是可序列化的
                        if value is None:
                            value = ""
                        elif isinstance(value, (datetime,)):
                            value = value.isoformat()
                        self.current_sheet.cell(row=start_row + i, column=j, value=value)
                elif isinstance(row_data, (list, tuple)):
                    # 列表/元组格式：直接写入
                    for j, value in enumerate(row_data, 1):
                        # 确保值是可序列化的
                        if value is None:
                            value = ""
                        elif isinstance(value, (datetime,)):
                            value = value.isoformat()
                        self.current_sheet.cell(row=start_row + i, column=j, value=value)
                else:
                    # 单个值：写入第一列
                    value = row_data
                    if value is None:
                        value = ""
                    elif isinstance(value, (datetime,)):
                        value = value.isoformat()
                    self.current_sheet.cell(row=start_row + i, column=1, value=value)

            # 自动保存工作簿
            if self.workbook_path:
                try:
                    self.current_workbook.save(str(self.workbook_path))
                    logger.debug(f"已保存到: {self.workbook_path}")
                except Exception as e:
                    logger.error(f"保存失败: {e}")
                    raise

            return {
                "success": True,
                "result": {
                    "rows_added": len(rows),
                    "start_row": start_row,
                    "end_row": start_row + len(rows) - 1,
                    "sheet_name": self.current_sheet.title,
                    "saved_to": str(self.workbook_path) if self.workbook_path else None
                },
                "message": f"已添加 {len(rows)} 行数据并保存"
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"添加数据行失败: {str(e)}"
            }

    def _read_data(self, **kwargs) -> Dict[str, Any]:
        """
        读取工作表数据

        Args:
            path: 文件路径（可选，默认使用当前工作簿）
            sheet_name: 工作表名
            range: 单元格范围（可选）

        Returns:
            执行结果，包含读取的数据
        """
        try:
            from openpyxl import load_workbook

            path = kwargs.get("path", self.workbook_path)
            sheet_name = kwargs.get("sheet_name")
            cell_range = kwargs.get("range")

            if path is None:
                return {
                    "success": False,
                    "error": "未指定文件路径"
                }

            path = Path(path)
            if not path.exists():
                return {
                    "success": False,
                    "error": f"文件不存在: {path}"
                }

            # 加载工作簿
            wb = load_workbook(str(path), read_only=True)

            # 获取工作表
            if sheet_name:
                sheet = wb[sheet_name]
            else:
                sheet = wb.active

            # 读取数据
            data = []
            try:
                if cell_range:
                    # 读取指定范围
                    min_col, min_row, max_col, max_row = self._parse_range_boundaries(cell_range)

                    for row in sheet.iter_rows(min_row=min_row, max_row=max_row,
                                              min_col=min_col, max_col=max_col,
                                              values_only=True):
                        if row:  # 只添加非空行
                            data.append(row)
                else:
                    # 读取全部数据
                    for row in sheet.iter_rows(values_only=True):
                        if row:  # 只添加非空行
                            data.append(row)
            except Exception as e:
                # 如果出错，尝试读取所有行
                for row in sheet.iter_rows(values_only=True):
                    if row:
                        data.append(row)

            wb.close()

            return {
                "success": True,
                "result": {
                    "path": str(path),
                    "sheet_name": sheet.title,
                    "rows_count": len(data),
                    "data": data
                },
                "message": f"已读取 {len(data)} 行数据"
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"读取数据失败: {str(e)}"
            }

    def _filter_data(self, **kwargs) -> Dict[str, Any]:
        """
        筛选数据

        Args:
            criteria: 筛选条件
            range: 筛选范围

        Returns:
            执行结果
        """
        if self.current_sheet is None:
            return {
                "success": False,
                "error": "没有打开的工作表"
            }

        try:
            criteria = kwargs.get("criteria", {})
            cell_range = kwargs.get("range", "A1")

            # 这里可以添加更复杂的筛选逻辑
            # 简单实现：高亮显示匹配的行
            if self.workbook_path:
                from openpyxl import load_workbook
                wb = load_workbook(str(self.workbook_path))

                if criteria:
                    # 应用自动筛选
                    sheet = wb[self.current_sheet.title]
                    sheet.auto_filter.ref = cell_range

                    # 保存并重新加载
                    wb.save(str(self.workbook_path))
                    self.current_workbook = load_workbook(str(self.workbook_path))
                    self.current_sheet = self.current_workbook[self.current_sheet.title]

                return {
                    "success": True,
                    "result": {
                        "filter_applied": bool(criteria),
                        "range": cell_range
                    },
                    "message": "筛选已应用"
                }

        except Exception as e:
            return {
                "success": False,
                "error": f"筛选失败: {str(e)}"
            }

    def _sort_data(self, **kwargs) -> Dict[str, Any]:
        """
        排序数据

        Args:
            sort_key: 排序关键字段
            sort_order: 排序顺序（asc/desc）
            range: 排序范围

        Returns:
            执行结果
        """
        if self.current_sheet is None:
            return {
                "success": False,
                "error": "没有打开的工作表"
            }

        try:
            sort_key = kwargs.get("sort_key", "A")
            sort_order = kwargs.get("sort_order", "asc")
            cell_range = kwargs.get("range", "A1")

            if self.workbook_path:
                from openpyxl import load_workbook
                from openpyxl.utils import range_boundaries
                from openpyxl.styles import Font

                wb = load_workbook(str(self.workbook_path))
                sheet = wb[self.current_sheet.title]

                # 获取数据范围
                min_col, min_row, max_col, max_row = range_boundaries(cell_range)

                # 获取数据
                data = []
                for row in sheet.iter_rows(min_row=min_row, max_row=max_row,
                                         min_col=min_col, max_col=max_col):
                    row_data = [cell.value for cell in row]
                    if row_data:  # 只添加非空行
                        data.append(row_data)

                if not data or len(data) <= 1:
                    return {
                        "success": True,
                        "result": {"sorted_by": sort_key, "order": sort_order, "rows_sorted": 0},
                        "message": "数据不足，无需排序"
                    }

                # 获取排序列索引
                if isinstance(sort_key, str):
                    # 字母转换为列索引
                    col_idx = 0
                    for char in sort_key.upper():
                        col_idx = col_idx * 26 + (ord(char) - ord('A') + 1)
                    col_idx -= min_col
                    # 确保索引有效
                    col_idx = max(0, min(col_idx, max_col - min_col))
                else:
                    col_idx = max(0, min(sort_key - min_col, max_col - min_col))

                # 排序
                reverse = sort_order.lower() == "desc"
                try:
                    data.sort(key=lambda x: str(x[col_idx]) if col_idx < len(x) and x[col_idx] is not None else "", reverse=reverse)
                except IndexError:
                    # 如果索引越界，使用第一列
                    data.sort(key=lambda x: str(x[0]) if x and x[0] is not None else "", reverse=reverse)

                # 写入排序后的数据
                for i, row_data in enumerate(data):
                    for j, value in enumerate(row_data):
                        sheet.cell(row=min_row + i, column=min_col + j, value=value)

                # 保存并重新加载
                wb.save(str(self.workbook_path))
                self.current_workbook = load_workbook(str(self.workbook_path))
                self.current_sheet = self.current_workbook[self.current_sheet.title]

                return {
                    "success": True,
                    "result": {
                        "sorted_by": sort_key,
                        "order": sort_order,
                        "rows_sorted": len(data) - 1
                    },
                    "message": f"数据已按 {sort_key} {sort_order} 排序"
                }

        except Exception as e:
            return {
                "success": False,
                "error": f"排序失败: {str(e)}"
            }

    def _merge_cells(self, **kwargs) -> Dict[str, Any]:
        """
        合并单元格

        Args:
            merge_range: 合并范围
            alignment: 对齐方式

        Returns:
            执行结果
        """
        if self.current_sheet is None:
            return {
                "success": False,
                "error": "没有打开的工作表"
            }

        try:
            merge_range = kwargs.get("merge_range", "A1:A1")
            alignment = kwargs.get("alignment")

            if self.workbook_path:
                from openpyxl import load_workbook
                wb = load_workbook(str(self.workbook_path))
                sheet = wb[self.current_sheet.title]

                # 合并单元格
                sheet.merge_cells(merge_range)

                # 应用对齐
                if alignment:
                    from openpyxl.styles import Alignment
                    align_map = {
                        "center": Alignment(horizontal="center", vertical="center"),
                        "left": Alignment(horizontal="left"),
                        "right": Alignment(horizontal="right"),
                        "top": Alignment(vertical="top"),
                        "bottom": Alignment(vertical="bottom")
                    }
                    if alignment in align_map:
                        min_col, min_row, max_col, max_row = self._parse_range_boundaries(merge_range)
                        for row in sheet.iter_rows(min_row=min_row, max_row=max_row):
                            for cell in row:
                                cell.alignment = align_map[alignment]

                # 保存并重新加载
                wb.save(str(self.workbook_path))
                self.current_workbook = load_workbook(str(self.workbook_path))
                self.current_sheet = self.current_workbook[self.current_sheet.title]

                return {
                    "success": True,
                    "result": {
                        "merged_range": merge_range,
                        "alignment": alignment
                    },
                    "message": f"单元格 {merge_range} 已合并"
                }

        except Exception as e:
            return {
                "success": False,
                "error": f"合并单元格失败: {str(e)}"
            }

    def _freeze_panes(self, **kwargs) -> Dict[str, Any]:
        """
        冻结窗格

        Args:
            freeze_rows: 冻结行数
            freeze_cols: 冻结列数

        Returns:
            执行结果
        """
        if self.current_sheet is None:
            return {
                "success": False,
                "error": "没有打开的工作表"
            }

        try:
            freeze_rows = kwargs.get("freeze_rows", 0)
            freeze_cols = kwargs.get("freeze_cols", 0)

            if self.workbook_path:
                from openpyxl import load_workbook
                wb = load_workbook(str(self.workbook_path))
                sheet = wb[self.current_sheet.title]

                # 冻结窗格
                sheet.freeze_panes = f"{chr(65 + freeze_cols)}{freeze_rows + 1}"

                # 保存并重新加载
                wb.save(str(self.workbook_path))
                self.current_workbook = load_workbook(str(self.workbook_path))
                self.current_sheet = self.current_workbook[self.current_sheet.title]

                return {
                    "success": True,
                    "result": {
                        "freeze_rows": freeze_rows,
                        "freeze_cols": freeze_cols,
                        "freeze_cell": f"{chr(65 + freeze_cols)}{freeze_rows + 1}"
                    },
                    "message": f"已冻结 {freeze_rows} 行和 {freeze_cols} 列"
                }

        except Exception as e:
            return {
                "success": False,
                "error": f"冻结窗格失败: {str(e)}"
            }

    def _calculate(self, **kwargs) -> Dict[str, Any]:
        """
        执行计算

        Args:
            formula: Excel公式
            range: 单元格范围

        Returns:
            执行结果
        """
        if self.current_sheet is None:
            return {
                "success": False,
                "error": "没有打开的工作表"
            }

        try:
            formula = kwargs.get("formula")
            cell_range = kwargs.get("range", "A1")

            if not formula:
                return {
                    "success": False,
                    "error": "未指定计算公式"
                }

            # 写入公式
            row, col = self._parse_range(cell_range)
            cell = self.current_sheet.cell(row=row, column=col)
            cell.value = formula

            return {
                "success": True,
                "result": {
                    "formula": formula,
                    "cell": cell.coordinate,
                    "result": cell.value
                },
                "message": f"公式已写入 {cell.coordinate}"
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"计算失败: {str(e)}"
            }

    def _analyze(self, **kwargs) -> Dict[str, Any]:
        """
        数据分析

        Args:
            analysis_type: 分析类型（summary, stats等）
            data: 要分析的数据（可选，默认读取当前工作表数据）

        Returns:
            分析结果
        """
        try:
            import pandas as pd

            analysis_type = kwargs.get("analysis_type", "summary")
            data = kwargs.get("data")

            if not data and self.current_sheet is not None:
                # 从当前工作表读取数据
                if self.workbook_path:
                    from openpyxl import load_workbook
                    wb = load_workbook(str(self.workbook_path))
                    sheet = wb[self.current_sheet.title]
                    rows_data = []
                    for row in sheet.iter_rows(values_only=True):
                        if row:
                            rows_data.append(row)
                    wb.close()
                    if rows_data:
                        data = rows_data

            if not data:
                return {
                    "success": False,
                    "error": "未指定要分析的数据"
                }

            # 转换为DataFrame
            df = pd.DataFrame(data)

            if analysis_type == "summary":
                result = {
                    "summary": df.describe().to_dict(),
                    "shape": df.shape,
                    "columns": df.columns.tolist()
                }
            elif analysis_type == "stats":
                result = {
                    "mean": df.mean().to_dict(),
                    "std": df.std().to_dict(),
                    "min": df.min().to_dict(),
                    "max": df.max().to_dict()
                }
            else:
                result = {
                    "info": "未知分析类型"
                }

            return {
                "success": True,
                "result": result,
                "message": f"已完成 {analysis_type} 分析"
            }

        except ImportError:
            return {
                "success": False,
                "error": "pandas 未安装，请运行: pip install pandas"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"分析失败: {str(e)}"
            }

    def _create_chart(self, **kwargs) -> Dict[str, Any]:
        """
        创建图表

        Args:
            chart_type: 图表类型
            data_range: 数据范围
            title: 图表标题

        Returns:
            执行结果
        """
        # 图表功能需要额外实现
        return {
            "success": False,
            "error": "图表功能暂未实现"
        }

    def _parse_range(self, cell_range: str) -> tuple:
        """
        解析单元格范围字符串，返回起始行列

        Args:
            cell_range: 如 "A1" 或 "B2"

        Returns:
            (row, col) 元组
        """
        import re

        match = re.match(r"([A-Z]+)(\d+)", cell_range.upper())
        if match:
            col_str, row_str = match.groups()
            row = int(row_str)
            col = 0
            for char in col_str:
                col = col * 26 + (ord(char) - ord('A') + 1)
            return (row, col)
        return (1, 1)  # 默认A1

    def _parse_range_boundaries(self, cell_range: str) -> tuple:
        """
        解析单元格范围字符串，返回最小最大行列

        Args:
            cell_range: 如 "A1:B3" 或 "A1:C10"

        Returns:
            (min_col, min_row, max_col, max_row) 元组
        """
        import re

        # 处理单个单元格
        if ":" not in cell_range:
            row, col = self._parse_range(cell_range)
            return (col, row, col, row)

        # 处理范围
        parts = cell_range.split(":")
        if len(parts) == 2:
            row1, col1 = self._parse_range(parts[0])
            row2, col2 = self._parse_range(parts[1])
            return (min(col1, col2), min(row1, row2), max(col1, col2), max(row1, row2))

        return (1, 1, 1, 1)  # 默认

    def save(self, path: Optional[str] = None) -> Dict[str, Any]:
        """
        保存工作簿

        Args:
            path: 保存路径

        Returns:
            执行结果
        """
        if self.current_workbook is None:
            return {
                "success": False,
                "error": "没有打开的工作簿"
            }

        try:
            save_path = path or self.workbook_path
            if save_path is None:
                save_path = Path.cwd() / f"workbook_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

            save_path = Path(save_path)
            save_path.parent.mkdir(parents=True, exist_ok=True)

            self.current_workbook.save(str(save_path))

            return {
                "success": True,
                "result": {
                    "path": str(save_path),
                    "file_size": save_path.stat().st_size if save_path.exists() else 0
                },
                "message": f"工作簿已保存到: {save_path}"
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"保存工作簿失败: {str(e)}"
            }