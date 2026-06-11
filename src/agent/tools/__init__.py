"""
工具模块

包含所有办公软件工具的实现
"""
from .base_tool import BaseTool
from .word_tool import WordTool
from .excel_tool import ExcelTool
from .dingtalk_tool import DingTalkTool

__all__ = [
    "BaseTool",
    "WordTool",
    "ExcelTool",
    "DingTalkTool",
]

# 工具注册表
TOOL_REGISTRY = {
    "word": WordTool,
    "excel": ExcelTool,
    "dingtalk": DingTalkTool,
}


def get_tool(tool_type: str):
    """根据工具类型获取工具实例"""
    tool_class = TOOL_REGISTRY.get(tool_type.lower())
    if tool_class:
        return tool_class()
    raise ValueError(f"未知的工具类型: {tool_type}")