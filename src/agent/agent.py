"""
主Agent模块

AI职场办公助手的核心Agent，负责协调各模块完成用户任务。
使用 LangGraph 构建现代化的 Agent 架构。
提供完整的异常处理、降级策略和状态恢复。
"""
import asyncio
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Annotated, TypedDict

from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.tools import Tool

from .config import get_config
from .models import TaskRequest, TaskResult, SubTask, TaskStatus
from .parser import TaskParser
from .orchestrator import TaskOrchestrator
from .evaluator import QualityEvaluator
from .optimizer import SelfOptimizer
from .tools import get_tool
from .exceptions import (
    AgentException, OrchestrationError, ParserError,
    ToolException, ToolNotFoundError,
    AllTasksFailedError,
)
from .utils.log_utils import get_logger

logger = get_logger(__name__)


class AgentState(TypedDict):
    """Agent状态定义"""
    messages: List[Any]
    task_result: Optional[Dict[str, Any]]


class OfficeAssistantAgent:
    """
    办公助手Agent

    这是整个系统的入口点，负责接收用户请求并协调整个处理流程
    """

    def __init__(self):
        """初始化Agent"""
        self.config = get_config()
        self.parser = TaskParser()
        self.orchestrator = TaskOrchestrator()
        self.evaluator = QualityEvaluator()
        self.optimizer = SelfOptimizer()
        self.session_id = str(uuid.uuid4())
        self.execution_history: List[TaskResult] = []

        # 定义工具（LangChain格式）
        self._setup_tools()

    def _setup_tools(self):
        """设置工具"""
        # 定义LangChain格式的工具
        self.tools = [
            Tool(
                name="word_tool",
                description="用于创建、编辑Word文档的工具。参数: action, filename, content等",
                func=self._execute_word_tool
            ),
            Tool(
                name="excel_tool",
                description="用于处理Excel数据的工具。参数: action, filename, data等",
                func=self._execute_excel_tool
            ),
            Tool(
                name="dingtalk_tool",
                description="用于发送钉钉消息的工具。参数: message_type, content等",
                func=self._execute_dingtalk_tool
            )
        ]

    def _execute_word_tool(self, tool_input: Any) -> str:
        """
        执行Word工具

        Args:
            tool_input: 工具输入

        Returns:
            执行结果字符串
        """
        try:
            import json
            if isinstance(tool_input, str):
                params = json.loads(tool_input)
            elif isinstance(tool_input, dict):
                params = tool_input
            else:
                params = {}

            tool = get_tool("word")
            result = tool.execute(**params)

            if result.get("success"):
                return f"[成功] Word操作成功: {result.get('message', '')}"
            else:
                return f"[失败] Word操作失败: {result.get('error', '')}"
        except Exception as e:
            return f"[失败] Word工具执行异常: {str(e)}"

    def _execute_excel_tool(self, tool_input: Any) -> str:
        """
        执行Excel工具

        Args:
            tool_input: 工具输入

        Returns:
            执行结果字符串
        """
        try:
            import json
            if isinstance(tool_input, str):
                params = json.loads(tool_input)
            elif isinstance(tool_input, dict):
                params = tool_input
            else:
                params = {}

            tool = get_tool("excel")
            result = tool.execute(**params)

            if result.get("success"):
                return f"[成功] Excel操作成功: {result.get('message', '')}"
            else:
                return f"[失败] Excel操作失败: {result.get('error', '')}"
        except Exception as e:
            return f"[失败] Excel工具执行异常: {str(e)}"

    def _execute_dingtalk_tool(self, tool_input: Any) -> str:
        """
        执行钉钉工具

        Args:
            tool_input: 工具输入

        Returns:
            执行结果字符串
        """
        try:
            import json
            if isinstance(tool_input, str):
                params = json.loads(tool_input)
            elif isinstance(tool_input, dict):
                params = tool_input
            else:
                params = {}

            tool = get_tool("dingtalk")
            result = tool.execute(**params)

            if result.get("success"):
                return f"[成功] 钉钉消息发送成功: {result.get('message', '')}"
            else:
                return f"[失败] 钉钉消息发送失败: {result.get('error', '')}"
        except Exception as e:
            return f"[失败] 钉钉工具执行异常: {str(e)}"

    def invoke(self, user_input: str,
               context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        执行用户任务（带完整异常处理和降级）

        这是主要的方法，接收用户输入并返回执行结果。
        保证在任何异常情况下都返回可用的 dict，永不抛出异常。

        Args:
            user_input: 用户的自然语言输入
            context: 上下文信息

        Returns:
            包含执行结果的字典
        """
        task_id = str(uuid.uuid4())
        start_time = datetime.now()

        logger.info(f"任务ID: {task_id} | 用户输入: {user_input}")

        try:
            # 1. 创建任务请求
            task_request = TaskRequest(
                user_input=user_input,
                context=context,
                priority=5
            )

            # 2. 解析任务（解析失败会自动降级）
            logger.info("[解析] 正在解析任务需求...")
            try:
                subtasks = asyncio.run(self.parser.parse(task_request))
            except RuntimeError as e:
                if "cannot be called from a running event loop" in str(e):
                    # 已有事件循环，使用同步方案
                    loop = asyncio.get_event_loop()
                    subtasks = loop.run_until_complete(
                        self.parser.parse(task_request))
                else:
                    raise
            except ParserError as e:
                logger.warning(f"解析器异常: {e}，使用降级处理...")
                return self._fallback_handling(user_input, task_id, start_time)

            if not subtasks:
                logger.warning("任务解析失败，使用降级处理...")
                return self._fallback_handling(user_input, task_id, start_time)

            logger.info(f"解析完成，共生成 {len(subtasks)} 个子任务")
            for i, task in enumerate(subtasks, 1):
                logger.debug(f"   {i}. [{task.tool_type.value}] {task.title}")

            # 3. 执行任务编排
            logger.info("[启动] 开始执行任务编排...")
            try:
                task_result = asyncio.run(
                    self.orchestrator.execute(subtasks))
            except OrchestrationError as e:
                logger.error(f"编排执行失败: {e}")
                # 创建空结果继续评估
                task_result = TaskResult(
                    task_request=task_request,
                    subtasks=subtasks,
                    final_output=f"编排失败: {e}",
                    status=TaskStatus.FAILED
                )

            # 4. 质量评估（评估失败不阻断流程）
            quality_score = None
            try:
                logger.info("[评估] 正在进行质量评估...")
                quality_score = asyncio.run(
                    self.evaluator.evaluate(task_result))
            except Exception as e:
                logger.warning(f"质量评估失败（不阻断流程）: {e}")
                # 使用默认评分
                quality_score = self._default_quality_score(task_result)

            # 5. 自优化（失败不阻断流程）
            try:
                asyncio.run(self.optimizer.record_execution(
                    task_result, quality_score))
            except Exception as e:
                logger.warning(f"记录执行历史失败: {e}")

            # 6. 生成最终输出
            final_output = self._generate_final_output(
                task_result, quality_score)

            # 保存到历史记录
            self.execution_history.append(task_result)

            # 返回结果
            return {
                "success": task_result.status == TaskStatus.COMPLETED,
                "task_id": task_id,
                "user_input": user_input,
                "subtasks": len(subtasks),
                "final_output": final_output,
                "quality_score": (quality_score.overall_score
                                  if quality_score else 0.5),
                "execution_time": (datetime.now() - start_time).total_seconds(),
                "details": {
                    "subtasks": [t.model_dump() for t in task_result.subtasks],
                    "quality": (quality_score.model_dump()
                                if quality_score else {})
                }
            }

        except AgentException as e:
            logger.opt(exception=True).error(f"Agent异常: {e}")
            return self._build_error_result(
                task_id, user_input, start_time, str(e), e.code)

        except Exception as e:
            logger.opt(exception=True).error(
                f"未捕获异常: {type(e).__name__}: {e}")
            return self._build_error_result(
                task_id, user_input, start_time, str(e))

    def _build_error_result(self, task_id: str, user_input: str,
                            start_time: datetime, error: str,
                            error_code: str = "UNKNOWN_ERROR") -> Dict:
        """构建标准化的错误结果"""
        return {
            "success": False,
            "task_id": task_id,
            "user_input": user_input,
            "error": error,
            "error_code": error_code,
            "execution_time": (datetime.now() - start_time).total_seconds()
        }

    def _default_quality_score(self, task_result: TaskResult):
        """默认质量评分（评估器失败时使用）"""
        from .models import QualityScore
        completed = sum(1 for t in task_result.subtasks
                        if t.status == TaskStatus.COMPLETED)
        total = len(task_result.subtasks) or 1
        rate = completed / total
        return QualityScore(
            task_id="default",
            completeness=rate,
            accuracy=rate * 0.8,
            timeliness=0.9,
            overall_score=rate * 0.85
        )

    def _fallback_handling(self, user_input: str, task_id: str, start_time: datetime) -> Dict[str, Any]:
        """
        降级处理

        当解析器失败时使用降级处理

        Args:
            user_input: 用户输入
            task_id: 任务ID
            start_time: 开始时间

        Returns:
            执行结果
        """
        logger.info("使用降级处理模式...")

        # 简单规则匹配
        user_input_lower = user_input.lower()

        try:
            if any(kw in user_input_lower for kw in ["word", "文档", "周报", "报告"]):
                # Word处理
                tool = get_tool("word")
                result = tool.execute_with_retry(
                    max_retries=1,
                    action="create",
                    filename="demo.docx",
                    title=user_input[:50]
                )

                if result["success"]:
                    final_output = f"\n[成功] 已创建Word文档: {result['result']['path']}"
                else:
                    final_output = f"\n[失败] Word操作失败: {result.get('error', '')}"

            elif any(kw in user_input_lower for kw in ["excel", "表格", "数据"]):
                # Excel处理
                tool = get_tool("excel")
                result = tool.execute_with_retry(
                    max_retries=1,
                    action="create",
                    filename="demo.xlsx"
                )

                if result["success"]:
                    final_output = f"\n[成功] 已创建Excel文件: {result['result']['path']}"
                else:
                    final_output = f"\n[失败] Excel操作失败: {result.get('error', '')}"

            elif any(kw in user_input_lower for kw in ["钉钉", "消息", "通知"]):
                # 钉钉处理
                tool = get_tool("dingtalk")
                result = tool.execute_with_retry(
                    max_retries=1,
                    message_type="text",
                    content=user_input
                )

                if result["success"]:
                    final_output = f"\n[成功] 钉钉消息已发送"
                else:
                    final_output = f"\n[失败] 钉钉操作失败: {result.get('error', '')}"

            else:
                # 通用处理
                final_output = f"\n[警告]  未识别的任务类型，请提供更具体的描述"

            execution_time = (datetime.now() - start_time).total_seconds()

            return {
                "success": True,
                "task_id": task_id,
                "user_input": user_input,
                "subtasks": 1,
                "final_output": final_output,
                "quality_score": 0.7,
                "execution_time": execution_time,
                "method": "fallback"
            }

        except Exception as e:
            return {
                "success": False,
                "task_id": task_id,
                "user_input": user_input,
                "error": f"降级处理失败: {str(e)}",
                "execution_time": (datetime.now() - start_time).total_seconds()
            }

    def _generate_final_output(self, task_result: TaskResult, quality_score) -> str:
        """
        生成最终输出

        Args:
            task_result: 任务执行结果
            quality_score: 质量分数

        Returns:
            格式化的最终输出
        """
        output_lines = [
            "\n" + "="*60,
            "📋 任务执行完成",
            "="*60,
        ]

        # 添加执行摘要
        completed = sum(1 for t in task_result.subtasks if t.status == TaskStatus.COMPLETED)
        failed = sum(1 for t in task_result.subtasks if t.status == TaskStatus.FAILED)

        output_lines.append(f"\n[评估] 执行摘要:")
        output_lines.append(f"   总任务数: {len(task_result.subtasks)}")
        output_lines.append(f"   成功: {completed}")
        output_lines.append(f"   失败: {failed}")
        output_lines.append(f"   进度: {task_result.progress*100:.1f}%")

        # 添加质量评分
        output_lines.append(f"\n⭐ 质量评分:")
        output_lines.append(f"   完整性: {quality_score.completeness*100:.1f}")
        output_lines.append(f"   准确性: {quality_score.accuracy*100:.1f}")
        output_lines.append(f"   时效性: {quality_score.timeliness*100:.1f}")
        output_lines.append(f"   总分: {quality_score.overall_score*100:.1f}")

        # 添加子任务详情
        output_lines.append(f"\n[任务] 子任务详情:")
        for i, task in enumerate(task_result.subtasks, 1):
            status_emoji = "[成功]" if task.status == TaskStatus.COMPLETED else "[失败]"
            output_lines.append(f"   {status_emoji} {i}. {task.title}")

            if task.status == TaskStatus.COMPLETED and task.result:
                output_lines.append(f"      结果: {str(task.result)[:100]}")
            elif task.status == TaskStatus.FAILED:
                output_lines.append(f"      错误: {task.error}")

        # 添加最终消息
        if quality_score.overall_score >= 0.8:
            output_lines.append(f"\n[完成] 任务执行成功！")
        elif quality_score.overall_score >= 0.6:
            output_lines.append(f"\n[警告]  任务执行基本完成，部分结果可能需要调整。")
        else:
            output_lines.append(f"\n[失败] 任务执行存在问题，建议重试或人工介入。")

        output_lines.append("="*60 + "\n")

        return "\n".join(output_lines)

    def get_execution_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        获取执行历史

        Args:
            limit: 返回数量限制

        Returns:
            执行历史列表
        """
        history = []
        for result in self.execution_history[-limit:]:
            history.append({
                "task_id": result.metadata.get("task_id", ""),
                "user_input": result.task_request.user_input,
                "status": result.status.value,
                "progress": result.progress,
                "completed_at": result.completed_at
            })
        return history

    def get_stats(self) -> Dict[str, Any]:
        """
        获取Agent统计信息

        Returns:
            统计信息字典
        """
        total = len(self.execution_history)
        if total == 0:
            return {
                "total_tasks": 0,
                "success_rate": 0.0,
                "average_score": 0.0
            }

        success = sum(1 for r in self.execution_history if r.success)
        avg_score = sum(
            self.evaluator.evaluate_sync(r).overall_score
            for r in self.execution_history
        ) / total

        return {
            "session_id": self.session_id,
            "total_tasks": total,
            "successful_tasks": success,
            "failed_tasks": total - success,
            "success_rate": success / total,
            "average_quality_score": avg_score
        }