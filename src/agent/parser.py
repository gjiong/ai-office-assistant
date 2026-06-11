"""
需求解析器模块

负责将用户的自然语言输入解析为结构化的任务需求
使用LLM进行智能解析，通过结构化输出确保解析准确性
"""
import json
from typing import List, Optional

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from .config import get_config
from .models import SubTask, TaskRequest, ToolType
from .utils.log_utils import get_logger

logger = get_logger(__name__)

# Prompt 模板（模块级常量）
PARSER_SYSTEM_PROMPT = """你是一个专业的任务解析助手，负责将用户的自然语言需求拆解为具体的可执行子任务。

你的任务：
1. 理解用户需求的核心意图
2. 将复杂任务拆解为多个原子子任务
3. 确定每个子任务需要使用的工具类型
4. 提取每个子任务的参数
5. 识别子任务之间的依赖关系

支持的工具类型：
- word: Word文档操作
- excel: Excel数据处理
- dingtalk: 钉钉消息推送

=== Word工具参数说明（重要！）===
Word文档的完整操作链条: create → write → save
- create: 创建Word文档（仅创建骨架，不写正文）
  参数: action="create", filename="xxx.docx", title="文档标题"
- write: 写入正文内容到文档（必须跟在create之后）
  参数: action="write", content="文档正文内容"
- add_heading: 添加章节标题
  参数: action="add_heading", title="章节名", heading_level=2
- insert_table: 插入表格
  参数: action="insert_table", rows=3, cols=3, headers=["列1","列2"], data=[["v1","v2"]]

=== Excel工具参数说明 ===
- create: 创建Excel文件
  参数: action="create", filename="xxx.xlsx", sheet_name="Sheet1", headers=["列1","列2"]
- add_rows: 添加数据行
  参数: action="add_rows", rows=[["值1","值2"],["值3","值4"]], sheet_name="Sheet1"
- write: 写入数据
  参数: action="write", data=[["a","b"],["c","d"]]

输出格式要求：
必须返回有效的JSON格式，包含以下字段：
- subtasks: 子任务列表，每个子任务包含：
  - task_id: 任务ID（如task_1, task_2）
  - title: 简短的任务标题
  - description: 详细的任务描述
  - tool_type: 工具类型 (word/excel/dingtalk)
  - parameters: 工具参数字典
  - dependencies: 依赖的任务ID列表（如果没有依赖则为[]）

=== 关键规则 ===
1. Word文档：必须拆成 create(建文件) + write(写正文) 两步，write依赖create
2. Excel文件：先create(建表头)再add_rows(加数据)，add_rows依赖create
3. content参数必须包含完整正文内容，从用户输入中提取或自行编撰

=== Word示例 ===
用户："帮我生成一个周报文档，标题是本周工作周报，内容包括完成了需求分析、参与了3次会议"
正确输出：
{{
  "subtasks": [
    {{
      "task_id": "task_1",
      "title": "创建周报文档",
      "tool_type": "word",
      "parameters": {{"action": "create", "filename": "本周工作周报.docx", "title": "本周工作周报"}},
      "dependencies": []
    }},
    {{
      "task_id": "task_2",
      "title": "写入周报内容",
      "tool_type": "word",
      "parameters": {{"action": "write", "content": "本周工作总结：\\n1. 完成了需求分析\\n2. 参与了3次会议\\n\\n下周计划：\\n继续推进项目"}},
      "dependencies": ["task_1"]
    }}
  ]
}}

=== Excel示例 ===
用户："创建Excel表格，包含姓名、年龄、部门三列，并添加3行数据"
正确输出：
{{
  "subtasks": [
    {{
      "task_id": "task_1",
      "title": "创建Excel文件",
      "tool_type": "excel",
      "parameters": {{"action": "create", "filename": "员工信息.xlsx", "sheet_name": "员工数据", "headers": ["姓名", "年龄", "部门"]}},
      "dependencies": []
    }},
    {{
      "task_id": "task_2",
      "title": "添加数据",
      "tool_type": "excel",
      "parameters": {{"action": "add_rows", "rows": [["张三", 25, "技术部"], ["李四", 30, "市场部"], ["王五", 28, "人事部"]], "sheet_name": "员工数据"}},
      "dependencies": ["task_1"]
    }}
  ]
}}"""


class TaskParser:
    """
    任务解析器

    使用LLM将用户的自然语言需求解析为结构化的子任务列表
    """

    def __init__(self):
        self.config = get_config()
        self._setup_parser()
        self._setup_prompts()

    def _setup_parser(self):
        self.json_parser = JsonOutputParser()

    def _setup_prompts(self):
        self.parser_prompt = ChatPromptTemplate.from_messages([
            ("system", PARSER_SYSTEM_PROMPT),
            ("user", "{user_input}\n\n请拆解为子任务列表，返回JSON格式。记住Word文档必须create+write两步。"),
        ])

    async def parse(self, task_request: TaskRequest) -> List[SubTask]:
        from .my_llm import deepseek_llm
        from .exceptions import ParseResultError

        prompt = self.parser_prompt.format_messages(
            user_input=task_request.user_input
        )

        try:
            logger.info("正在调用LLM解析任务...")
            response = await deepseek_llm.ainvoke(prompt)

            if not response or not hasattr(response, 'content'):
                raise ParseResultError("LLM返回了空响应")

            resp_preview = (response.content[:300] + "..."
                            if len(response.content) > 300 else response.content)
            logger.debug(f"LLM响应: {resp_preview}")

            result = self.json_parser.parse(response.content)

            if not result or not isinstance(result, dict):
                raise ParseResultError("JSON解析结果无效",
                                       raw_output=response.content[:500])

            subtasks = []
            for task_data in result.get("subtasks", []):
                try:
                    tool_type_str = task_data.get("tool_type", "word")
                    try:
                        tool_type = ToolType(tool_type_str)
                    except ValueError:
                        logger.warning(f"未知工具类型 '{tool_type_str}'，使用 word")
                        tool_type = ToolType.WORD

                    subtask = SubTask(
                        task_id=task_data.get("task_id", f"task_{len(subtasks)+1}"),
                        title=task_data.get("title", "未命名任务"),
                        description=task_data.get("description", ""),
                        tool_type=tool_type,
                        parameters=task_data.get("parameters", {}),
                        dependencies=task_data.get("dependencies", [])
                    )
                    subtasks.append(subtask)
                except Exception as parse_err:
                    logger.warning(f"跳过无效子任务: {parse_err}")
                    continue

            if not subtasks:
                raise ParseResultError("解析结果中没有有效的子任务")

            logger.info(f"LLM解析成功，生成 {len(subtasks)} 个子任务")
            return subtasks

        except (ParseResultError, json.JSONDecodeError) as e:
            logger.error(f"解析错误: {e}，使用降级处理...")
            return await self._fallback_parse(task_request)

        except Exception as e:
            logger.opt(exception=True).error(
                f"LLM调用失败: {type(e).__name__}: {e}，使用降级处理...")
            return await self._fallback_parse(task_request)

    async def _fallback_parse(self, task_request: TaskRequest) -> List[SubTask]:
        user_input = task_request.user_input
        user_input_lower = user_input.lower()
        subtasks = []

        # Word文档
        if any(kw in user_input_lower
               for kw in ["word", "文档", "报告", "周报", "生成一个"] + []):

            # 从用户输入提取标题
            title = "文档"
            for kw in ["标题是", "标题为", "标题：", "标题:"]:
                if kw in user_input:
                    # 提取标题后面的内容
                    idx = user_input.find(kw) + len(kw)
                    rest = user_input[idx:].strip()
                    # 取到第一个标点或20字
                    title = ""
                    for ch in rest:
                        if ch in "，。,.;,！! \n" or len(title) >= 20:
                            break
                        title += ch
                    if title:
                        break

            # 提取内容
            content = user_input
            for prefix in [
                "帮我生成一个word文档，",
                "帮我生成一个周报文档，",
                "帮我生成一个文档，",
                "生成一个word文档，",
            ]:
                if user_input_lower.startswith(prefix):
                    content = user_input[len(prefix):]
                    break

            subtasks.append(SubTask(
                task_id="task_1",
                title="创建Word文档",
                tool_type=ToolType.WORD,
                parameters={
                    "action": "create",
                    "filename": f"{title}.docx",
                    "title": title,
                }
            ))

            subtasks.append(SubTask(
                task_id="task_2",
                title="写入文档内容",
                tool_type=ToolType.WORD,
                parameters={
                    "action": "write",
                    "content": content,
                },
                dependencies=["task_1"]
            ))

        # Excel
        elif any(kw in user_input_lower for kw in ["excel", "表格", "数据", "统计"]):
            subtasks.append(SubTask(
                task_id="task_1",
                title="创建Excel文件并设置表头",
                tool_type=ToolType.EXCEL,
                parameters={
                    "action": "create",
                    "filename": "员工信息.xlsx",
                    "sheet_name": "员工数据",
                    "headers": ["姓名", "年龄", "部门"]
                }
            ))
            if any(kw in user_input_lower for kw in ["添加", "写入", "3行", "数据"]):
                subtasks.append(SubTask(
                    task_id="task_2",
                    title="添加示例数据",
                    tool_type=ToolType.EXCEL,
                    parameters={
                        "action": "add_rows",
                        "rows": [
                            ["张三", 25, "技术部"],
                            ["李四", 30, "销售部"],
                            ["王五", 28, "人事部"]
                        ],
                        "sheet_name": "员工数据"
                    },
                    dependencies=["task_1"]
                ))

        # 钉钉
        elif any(kw in user_input_lower for kw in ["钉钉", "消息", "通知", "提醒"]):
            subtasks.append(SubTask(
                task_id="task_1",
                title="发送钉钉消息",
                tool_type=ToolType.DINGTALK,
                parameters={
                    "message_type": "text",
                    "content": task_request.user_input
                }
            ))

        else:
            subtasks.append(SubTask(
                task_id="task_1",
                title="通用任务",
                description=task_request.user_input,
                tool_type=ToolType.CUSTOM,
                parameters={"user_input": task_request.user_input}
            ))

        return subtasks

    def validate_subtasks(self, subtasks: List[SubTask]) -> bool:
        if not subtasks:
            return False
        task_ids = {task.task_id for task in subtasks}
        for task in subtasks:
            for dep_id in task.dependencies:
                if dep_id not in task_ids:
                    logger.warning(f"任务 {task.task_id} 依赖 {dep_id} 不存在")
                    return False
        return True
