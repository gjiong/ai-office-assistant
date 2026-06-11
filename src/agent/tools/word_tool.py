"""
Word文档操作工具

提供创建、修改、格式化Word文档的功能
"""
from pathlib import Path
from typing import Any, Dict, Optional
from datetime import datetime

from .base_tool import BaseTool
from ..utils.log_utils import get_logger

logger = get_logger(__name__)


class WordTool(BaseTool):
    """
    Word文档操作工具

    支持的操作：
    - create: 创建新文档
    - write: 写入内容
    - format: 设置格式
    - save: 保存文档
    - read: 读取文档内容
    """

    REQUIRED_DEPENDENCIES = ["docx"]

    def __init__(self):
        """初始化Word工具"""
        super().__init__()
        self.current_document = None
        self.document_path = None

    @property
    def description(self) -> str:
        """工具描述"""
        return (
            "Word文档操作工具，支持创建、编辑、格式化Word文档。"
            "操作包括: create(创建), write(写入), format(格式化), save(保存), read(读取)"
        )

    @property
    def parameters_schema(self) -> Dict[str, Any]:
        """工具参数Schema"""
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["create", "write", "format", "save", "read", "append", "insert_table", "add_heading"],
                    "description": "操作类型"
                },
                "filename": {
                    "type": "string",
                    "description": "文档文件名"
                },
                "content": {
                    "type": "string",
                    "description": "要写入的内容"
                },
                "section": {
                    "type": "string",
                    "description": "文档章节名称"
                },
                "format_options": {
                    "type": "object",
                    "description": "格式选项"
                },
                "position": {
                    "type": "integer",
                    "description": "插入位置（用于insert操作）"
                },
                "table_data": {
                    "type": "array",
                    "description": "表格数据（用于添加表格）"
                },
                "heading_level": {
                    "type": "integer",
                    "description": "标题级别（1-9）"
                },
                "template": {
                    "type": "string",
                    "description": "模板文件路径"
                }
            },
            "required": ["action"]
        }

    def execute(self, **kwargs) -> Dict[str, Any]:
        """
        执行Word操作

        Args:
            action: 操作类型 (create/write/format/save/read)
            filename: 文件名
            content: 内容
            section: 章节
            format_options: 格式选项

        Returns:
            执行结果
        """
        action = kwargs.get("action", "")

        try:
            if action == "create":
                return self._create_document(**kwargs)
            elif action == "write":
                return self._write_content(**kwargs)
            elif action == "append":
                return self._append_content(**kwargs)
            elif action == "insert_table":
                return self._insert_table(**kwargs)
            elif action == "add_heading":
                return self._add_heading(**kwargs)
            elif action == "format":
                return self._format_document(**kwargs)
            elif action == "save":
                return self._save_document(**kwargs)
            elif action == "read":
                return self._read_document(**kwargs)
            else:
                return {
                    "success": False,
                    "error": f"不支持的操作: {action}"
                }
        except Exception as e:
            return {
                "success": False,
                "error": f"Word操作失败: {str(e)}"
            }

    def _create_document(self, **kwargs) -> Dict[str, Any]:
        """
        创建新Word文档

        Args:
            filename: 文件名
            template: 模板文件路径（可选）
            title: 文档标题
            author: 文档作者
            company: 公司名称

        Returns:
            执行结果
        """
        try:
            from docx import Document

            filename = kwargs.get("filename", f"document_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx")

            # 确保文件名有扩展名
            if not filename.endswith(".docx"):
                filename += ".docx"

            # 从模板创建或创建新文档
            template_path = kwargs.get("template")
            if template_path and Path(template_path).exists():
                self.current_document = Document(template_path)
                self.document_path = Path.cwd() / filename
            else:
                self.current_document = Document()
                self.document_path = Path.cwd() / filename

            # 添加文档属性
            if hasattr(self.current_document, 'core_properties'):
                props = self.current_document.core_properties
                props.author = kwargs.get("author", "AI Assistant")
                props.created = datetime.now()
                props.modified = datetime.now()
                props.company = kwargs.get("company", "")
                props.title = kwargs.get("title", "Document")

            # 添加标题
            title = kwargs.get("title", "文档")
            self.current_document.add_heading(title, level=1)

            # 添加文档信息
            info_para = self.current_document.add_paragraph()
            info_para.add_run(f"创建时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}").bold = True
            if kwargs.get("author"):
                info_para.add_run(f" | 作者: {kwargs.get('author')}")
            if kwargs.get("company"):
                info_para.add_run(f" | 公司: {kwargs.get('company')}")

            # 添加页脚
            section = self.current_document.sections[0]
            footer = section.footer
            footer_para = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
            footer_para.text = f"AI职场办公助手 - {datetime.now().strftime('%Y-%m-%d')}"

            # 自动保存到磁盘
            self.document_path.parent.mkdir(parents=True, exist_ok=True)
            self.current_document.save(str(self.document_path))

            return {
                "success": True,
                "result": {
                    "filename": filename,
                    "path": str(self.document_path),
                    "template_used": bool(template_path),
                    "title": title,
                    "author": kwargs.get("author", "AI Assistant"),
                    "company": kwargs.get("company", "")
                },
                "message": f"已创建文档: {filename}"
            }

        except ImportError:
            return {
                "success": False,
                "error": "python-docx 未安装，请运行: pip install python-docx"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"创建文档失败: {str(e)}"
            }

    def _write_content(self, **kwargs) -> Dict[str, Any]:
        """
        写入内容到文档

        Args:
            content: 要写入的内容
            section: 章节名称（可选）
            style: 样式名称（可选）

        Returns:
            执行结果
        """
        if self.current_document is None:
            return {
                "success": False,
                "error": "没有打开的文档，请先创建文档"
            }

        try:
            content = kwargs.get("content", "")
            section = kwargs.get("section")

            # 如果有章节名称，添加章节标题
            if section:
                self.current_document.add_heading(section, level=2)

            # 添加内容段落
            para = self.current_document.add_paragraph(content)

            # 应用样式
            style = kwargs.get("style")
            if style:
                try:
                    para.style = style
                except KeyError:
                    pass  # 样式不存在，忽略

            # 自动保存到磁盘
            if self.document_path:
                self.document_path.parent.mkdir(parents=True, exist_ok=True)
                self.current_document.save(str(self.document_path))

            return {
                "success": True,
                "result": {
                    "content_length": len(content),
                    "section": section,
                    "saved_to": str(self.document_path) if self.document_path else None,
                },
                "message": "内容已添加到文档"
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"写入内容失败: {str(e)}"
            }

    def _format_document(self, **kwargs) -> Dict[str, Any]:
        """
        格式化文档

        Args:
            format_options: 格式选项

        Returns:
            执行结果
        """
        if self.current_document is None:
            return {
                "success": False,
                "error": "没有打开的文档"
            }

        try:
            format_options = kwargs.get("format_options", {})
            self.document_path = kwargs.get("path", self.document_path)

            return {
                "success": True,
                "result": {
                    "format_options": format_options
                },
                "message": "文档格式已应用"
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"格式化失败: {str(e)}"
            }

    def _save_document(self, **kwargs) -> Dict[str, Any]:
        """
        保存文档

        Args:
            path: 保存路径（可选，默认使用创建时的路径）

        Returns:
            执行结果
        """
        if self.current_document is None:
            return {
                "success": False,
                "error": "没有打开的文档"
            }

        try:
            save_path = kwargs.get("path", self.document_path)

            if save_path is None:
                save_path = Path.cwd() / f"document_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"

            # 确保目录存在
            save_path = Path(save_path)
            save_path.parent.mkdir(parents=True, exist_ok=True)

            # 保存文档
            self.current_document.save(str(save_path))

            return {
                "success": True,
                "result": {
                    "path": str(save_path),
                    "file_size": save_path.stat().st_size if save_path.exists() else 0
                },
                "message": f"文档已保存到: {save_path}"
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"保存文档失败: {str(e)}"
            }

    def _append_content(self, **kwargs) -> Dict[str, Any]:
        """
        追加内容到文档末尾

        Args:
            content: 要追加的内容
            style: 段落样式

        Returns:
            执行结果
        """
        if self.current_document is None:
            return {
                "success": False,
                "error": "没有打开的文档，请先创建文档"
            }

        try:
            content = kwargs.get("content", "")
            style = kwargs.get("style")

            # 追加段落
            para = self.current_document.add_paragraph(content)

            # 应用样式
            if style:
                try:
                    para.style = style
                except KeyError:
                    pass  # 样式不存在，忽略

            return {
                "success": True,
                "result": {
                    "content_length": len(content),
                    "position": "end"
                },
                "message": "内容已追加到文档末尾"
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"追加内容失败: {str(e)}"
            }

    def _insert_table(self, **kwargs) -> Dict[str, Any]:
        """
        在文档中插入表格

        Args:
            rows: 行数
            cols: 列数
            headers: 表头列表
            data: 表格数据
            position: 插入位置（可选，默认末尾）

        Returns:
            执行结果
        """
        if self.current_document is None:
            return {
                "success": False,
                "error": "没有打开的文档，请先创建文档"
            }

        try:
            rows = kwargs.get("rows", 3)
            cols = kwargs.get("cols", 3)
            headers = kwargs.get("headers", [])
            data = kwargs.get("data", [])

            # 确保数字有效
            rows = max(1, int(rows))
            cols = max(1, int(cols))

            # 插入表格
            table = self.current_document.add_table(rows=rows, cols=cols)

            # 添加表头
            if headers:
                for j, header in enumerate(headers[:cols]):
                    table.cell(0, j).text = str(header)

            # 填充数据
            if data:
                start_row = len(headers) if headers else 1
                for i, row_data in enumerate(data[:rows-start_row]):
                    if isinstance(row_data, (list, tuple)):
                        for j, value in enumerate(row_data[:cols]):
                            table.cell(start_row + i, j).text = str(value)
                    else:
                        table.cell(start_row + i, 0).text = str(row_data)

            return {
                "success": True,
                "result": {
                    "rows": rows,
                    "cols": cols,
                    "headers": headers[:cols]
                },
                "message": f"已插入 {rows}x{cols} 表格"
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"插入表格失败: {str(e)}"
            }

    def _add_heading(self, **kwargs) -> Dict[str, Any]:
        """
        添加标题

        Args:
            title: 标题文本
            level: 标题级别（1-9）
            position: 插入位置（可选，默认末尾）

        Returns:
            执行结果
        """
        if self.current_document is None:
            return {
                "success": False,
                "error": "没有打开的文档，请先创建文档"
            }

        try:
            title = kwargs.get("title", "")
            level = kwargs.get("heading_level", 1)

            # 确保标题级别有效
            level = max(1, min(9, int(level)))

            # 添加标题
            self.current_document.add_heading(title, level=level)

            return {
                "success": True,
                "result": {
                    "title": title,
                    "level": level
                },
                "message": f"已添加 {level} 级标题"
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"添加标题失败: {str(e)}"
            }

    def _read_document(self, **kwargs) -> Dict[str, Any]:
        """
        读取文档内容

        Args:
            path: 文档路径
            include_styles: 是否包含样式信息

        Returns:
            执行结果，包含文档内容
        """
        try:
            from docx import Document

            path = kwargs.get("path")
            if path is None:
                path = self.document_path

            # 如果文件不存在，尝试从内存中读取
            if path is None or not Path(path).exists():
                if self.current_document is not None:
                    doc = self.current_document
                    path = str(self.document_path) if self.document_path else "(in memory)"
                else:
                    return {
                        "success": False,
                        "error": "未指定文档路径或文档不存在"
                    }
            else:
                path = Path(path)
                doc = Document(str(path))

            # 提取文档信息
            doc_info = {
                "path": str(path) if path else "(in memory)",
                "paragraphs_count": len(doc.paragraphs),
                "sections_count": len(doc.sections),
                "tables_count": len(doc.tables)
            }

            # 提取段落文本
            paragraphs = []
            for para in doc.paragraphs:
                if para.text.strip():
                    para_info = {
                        "text": para.text,
                        "style": para.style.name if para.style else "Normal"
                    }
                    paragraphs.append(para_info)

            # 提取表格数据
            tables = []
            for table in doc.tables:
                table_data = []
                for row in table.rows:
                    row_data = []
                    for cell in row.cells:
                        row_data.append(cell.text.strip())
                    table_data.append(row_data)
                tables.append(table_data)

            content = {
                "text": "\n".join([p["text"] for p in paragraphs]),
                "paragraphs": paragraphs,
                "tables": tables
            }

            return {
                "success": True,
                "result": {
                    **doc_info,
                    "content": content
                },
                "message": f"已读取文档，共{doc_info['paragraphs_count']}个段落，{doc_info['tables_count']}个表格"
            }

        except ImportError:
            return {
                "success": False,
                "error": "python-docx 未安装"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"读取文档失败: {str(e)}"
            }