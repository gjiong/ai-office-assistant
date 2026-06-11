"""
任务编排器模块

负责协调子任务的执行顺序、并行处理和状态管理。
提供完整的异常处理、超时控制、降级和回退机制。
"""
import asyncio
from collections import defaultdict
from datetime import datetime
from typing import Dict, List, Optional, Set

from .config import get_config
from .models import SubTask, TaskResult, TaskStatus, TaskRequest
from .tools import get_tool
from .exceptions import (
    OrchestrationError, ToolNotFoundError, ToolExecutionError,
    ToolTimeoutError, AllTasksFailedError, CircularDependencyError,
    TaskCancelledError,
)
from .utils.log_utils import get_logger

logger = get_logger(__name__)


class TaskOrchestrator:
    """
    任务编排器

    负责子任务的调度、并行执行、超时控制和异常恢复。
    支持拓扑排序、并行批处理、降级执行和重试。
    """

    def __init__(self):
        """初始化编排器"""
        self.config = get_config()
        self.tool_instances: Dict[str, any] = {}
        # 工具 -> 连续失败次数（用于熔断）
        self._failure_counters: Dict[str, int] = defaultdict(int)
        self._circuit_breakers: Dict[str, datetime] = {}
        self.CIRCUIT_BREAKER_TIMEOUT = 30  # 熔断恢复时间(秒)
        self.CIRCUIT_BREAKER_THRESHOLD = 5  # 连续失败阈值

    def _get_tool_instance(self, tool_type: str):
        """
        获取工具实例（单例模式 + 熔断检查）

        Args:
            tool_type: 工具类型名称

        Returns:
            工具实例

        Raises:
            ToolNotFoundError: 工具类型不存在
            ToolExecutionError: 工具被熔断
        """
        # 检查熔断状态
        breaker_time = self._circuit_breakers.get(tool_type)
        if breaker_time:
            elapsed = (datetime.now() - breaker_time).total_seconds()
            if elapsed < self.CIRCUIT_BREAKER_TIMEOUT:
                raise ToolExecutionError(
                    f"工具 '{tool_type}' 暂时不可用(熔断中), "
                    f"请等待 {self.CIRCUIT_BREAKER_TIMEOUT - elapsed:.0f}s",
                    tool_name=tool_type)
            else:
                # 恢复
                self._circuit_breakers.pop(tool_type, None)
                self._failure_counters[tool_type] = 0

        # 缓存实例
        if tool_type not in self.tool_instances:
            try:
                self.tool_instances[tool_type] = get_tool(tool_type)
            except ValueError as e:
                raise ToolNotFoundError(tool_type) from e
        return self.tool_instances[tool_type]

    def _record_tool_failure(self, tool_type: str):
        """记录工具失败并检查熔断"""
        self._failure_counters[tool_type] += 1
        if self._failure_counters[tool_type] >= self.CIRCUIT_BREAKER_THRESHOLD:
            self._circuit_breakers[tool_type] = datetime.now()
            logger.warning(
                f"[熔断] 工具 '{tool_type}' 连续失败 "
                f"{self._failure_counters[tool_type]}次，进入熔断状态")

    def _record_tool_success(self, tool_type: str):
        """记录工具成功"""
        self._failure_counters[tool_type] = 0
        self._circuit_breakers.pop(tool_type, None)

    async def execute(self, subtasks: List[SubTask]) -> TaskResult:
        """
        执行子任务列表（带完整异常处理）

        Args:
            subtasks: 子任务列表

        Returns:
            任务执行结果

        Raises:
            OrchestrationError: 编排失败
        """
        if not subtasks:
            raise OrchestrationError("子任务列表不能为空")

        start_time = datetime.now()

        task_request = TaskRequest(
            user_input="批量任务执行",
            priority=5
        )

        task_map = {task.task_id: task for task in subtasks}

        # 拓扑排序
        try:
            self._topological_sort(subtasks)
        except CircularDependencyError as e:
            logger.warning(f"{e}")
            # 不阻断：强制执行所有任务

        completed_tasks: Set[str] = set()
        failed_tasks: Set[str] = set()

        task_result = TaskResult(
            task_request=task_request,
            subtasks=subtasks,
            final_output="",
            status=TaskStatus.RUNNING
        )

        # 分层执行
        try:
            while len(completed_tasks) + len(failed_tasks) < len(subtasks):
                ready_tasks = self._get_ready_tasks(
                    subtasks, completed_tasks | failed_tasks)

                if not ready_tasks:
                    pending = [t for t in subtasks
                               if t.status == TaskStatus.PENDING]
                    if pending:
                        logger.warning(
                            f"[降级] 检测到阻塞任务: "
                            f"{[t.task_id for t in pending]}, 强制执行")
                        ready_tasks = pending

                if ready_tasks:
                    logger.info(f"[执行] 执行批次: {len(ready_tasks)} 个任务")
                    for task in ready_tasks:
                        logger.debug(f"   - [{task.tool_type.value}] {task.title}")

                    # 并行执行（带超时）
                    try:
                        await asyncio.wait_for(
                            asyncio.gather(*[
                                self._execute_single_task(task)
                                for task in ready_tasks
                            ], return_exceptions=True),
                            timeout=self.config.timeout or 300
                        )
                    except asyncio.TimeoutError:
                        logger.warning("[超时] 批次执行超时，将未完成任务标记为失败")
                        for task in ready_tasks:
                            if task.status == TaskStatus.RUNNING:
                                task.status = TaskStatus.FAILED
                                task.error = "执行超时"

                # 更新完成/失败集合
                for task in ready_tasks:
                    if task.status == TaskStatus.COMPLETED:
                        completed_tasks.add(task.task_id)
                    else:
                        failed_tasks.add(task.task_id)

        except Exception as e:
            logger.opt(exception=True).error(f"[致命] 编排异常: {e}")
            # 标记剩余所有任务为失败
            for task in subtasks:
                if task.status == TaskStatus.PENDING:
                    task.status = TaskStatus.FAILED
                    task.error = f"编排异常导致任务跳过: {str(e)}"

        # 更新最终状态
        all_completed = all(
            t.status == TaskStatus.COMPLETED for t in subtasks)
        any_failed = any(t.status == TaskStatus.FAILED for t in subtasks)

        if all_completed:
            task_result.status = TaskStatus.COMPLETED
        elif any_failed:
            task_result.status = TaskStatus.FAILED
        else:
            task_result.status = TaskStatus.RUNNING

        task_result.completed_at = datetime.now()
        task_result.metadata["completed_count"] = len(completed_tasks)
        task_result.metadata["failed_count"] = len(failed_tasks)

        # 全部失败的警告
        if failed_tasks and not completed_tasks:
            logger.warning(f"所有 {len(failed_tasks)} 个子任务都失败了")

        return task_result

    def _get_ready_tasks(self, subtasks: List[SubTask],
                         done: Set[str]) -> List[SubTask]:
        """
        获取当前可以执行的任务（依赖都已满足）

        Args:
            subtasks: 所有子任务
            done: 已完成或已失败的任务ID集合

        Returns:
            可执行的任务列表
        """
        return [
            task for task in subtasks
            if task.status == TaskStatus.PENDING
            and all(dep_id in done for dep_id in task.dependencies)
        ]

    async def _execute_single_task(self, task: SubTask) -> None:
        """
        执行单个子任务（带完整异常处理、超时控制、降级）

        Args:
            task: 子任务对象
        """
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now()

        tool_type = task.tool_type.value
        tool = None

        try:
            # 1. 获取工具实例
            try:
                tool = self._get_tool_instance(tool_type)
            except ToolNotFoundError:
                task.status = TaskStatus.FAILED
                task.error = f"未找到工具: {tool_type}"
                logger.warning(f"   [失败] {task.task_id}: {task.title} - {task.error}")
                return
            except ToolExecutionError as e:
                task.status = TaskStatus.FAILED
                task.error = str(e)
                logger.warning(f"   [失败] {task.task_id}: {task.title} - {task.error}")
                return

            # 2. 验证参数
            validated_params = self._validate_params(task.parameters, tool_type)

            # 3. 执行工具（带重试 + 超时）
            try:
                result = await asyncio.wait_for(
                    asyncio.to_thread(
                        tool.execute_with_retry,
                        max_retries=self.config.max_retries,
                        retry_delay=self.config.retry_delay,
                        **validated_params
                    ),
                    timeout=self.config.timeout or 60
                )
            except asyncio.TimeoutError:
                raise ToolTimeoutError(
                    tool_name=tool_type,
                    timeout=self.config.timeout or 60)

            # 4. 处理结果
            if result and result.get("success"):
                task.status = TaskStatus.COMPLETED
                task.result = result.get("result")
                self._record_tool_success(tool_type)
                logger.info(f"   [成功] {task.task_id}: {task.title} - 完成")
            else:
                error_msg = (result.get("error", "未知错误")
                             if result else "结果为空")
                task.status = TaskStatus.FAILED
                task.error = error_msg
                self._record_tool_failure(tool_type)
                logger.warning(f"   [失败] {task.task_id}: {task.title} - {error_msg}")

        except ToolTimeoutError as e:
            task.status = TaskStatus.FAILED
            task.error = str(e)
            self._record_tool_failure(tool_type)
            logger.warning(f"   [超时] {task.task_id}: {task.title} - {e}")

        except ToolExecutionError as e:
            task.status = TaskStatus.FAILED
            task.error = str(e)
            self._record_tool_failure(tool_type)
            logger.warning(f"   [失败] {task.task_id}: {task.title} - {e}")

        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error = f"{type(e).__name__}: {str(e)}"
            self._record_tool_failure(tool_type)
            logger.opt(exception=True).error(
                f"   [异常] {task.task_id}: {task.title} - "
                f"{type(e).__name__}: {e}")

        finally:
            task.completed_at = datetime.now()

    def _validate_params(self, params: Dict,
                         tool_type: str) -> Dict:
        """
        验证并清理工具参数

        Args:
            params: 原始参数字典
            tool_type: 工具类型

        Returns:
            清理后的参数字典
        """
        if not params:
            # 纯占位任务，不执行
            logger.debug(f"   [跳过] 工具 '{tool_type}' 没有参数，跳过执行")
            return {}

        validated = {}
        for key, value in params.items():
            # 去除 None 值
            if value is None:
                continue
            # 限制字符串长度
            if isinstance(value, str) and len(value) > 10000:
                logger.debug(f"   [警告] 参数 '{key}' 过长({len(value)}字符)，已截断")
                value = value[:5000]
            validated[key] = value

        return validated

    def _topological_sort(self, subtasks: List[SubTask]) -> List[SubTask]:
        """
        拓扑排序，确定任务执行顺序

        Args:
            subtasks: 子任务列表

        Returns:
            排序后的子任务列表

        Raises:
            CircularDependencyError: 检测到循环依赖
        """
        in_degree = defaultdict(int)
        graph = defaultdict(list)
        task_ids = {task.task_id for task in subtasks}

        for task in subtasks:
            if task.task_id not in in_degree:
                in_degree[task.task_id] = 0
            for dep_id in task.dependencies:
                if dep_id in task_ids:
                    graph[dep_id].append(task.task_id)
                    in_degree[task.task_id] += 1

        queue = [tid for tid in task_ids if in_degree[tid] == 0]
        result = []
        task_map = {task.task_id: task for task in subtasks}

        while queue:
            current_id = queue.pop(0)
            result.append(task_map[current_id])
            for neighbor_id in graph[current_id]:
                in_degree[neighbor_id] -= 1
                if in_degree[neighbor_id] == 0:
                    queue.append(neighbor_id)

        if len(result) != len(subtasks):
            cyclic = [t.task_id for t in subtasks
                      if t.task_id not in {r.task_id for r in result}]
            raise CircularDependencyError(cyclic)

        return result

    def get_execution_plan(self, subtasks: List[SubTask]) -> List[List[SubTask]]:
        """
        获取执行计划（分层执行计划）

        Args:
            subtasks: 子任务列表

        Returns:
            分层的执行计划，每层是可以并行执行的任务列表
        """
        plan = []
        remaining = set(task.task_id for task in subtasks)
        completed: Set[str] = set()
        task_map = {task.task_id: task for task in subtasks}

        while remaining:
            ready = [
                task_map[task_id]
                for task_id in remaining
                if all(dep_id in completed
                       for dep_id in task_map[task_id].dependencies)
            ]

            if not ready:
                # 存在循环依赖或阻塞
                remaining_ids = [task_map[tid].task_id for tid in remaining]
                logger.warning(f"执行计划中发现阻塞任务: {remaining_ids}")
                ready = [task_map[tid] for tid in remaining]

            plan.append(ready)
            completed.update(task.task_id for task in ready)
            remaining -= set(task.task_id for task in ready)

        return plan

    def visualize_plan(self, subtasks: List[SubTask]) -> str:
        """
        可视化执行计划

        Args:
            subtasks: 子任务列表

        Returns:
            ASCII格式的计划可视化
        """
        plan = self.get_execution_plan(subtasks)
        lines = ["\nTask Execution Plan:", "=" * 60]

        for i, batch in enumerate(plan, 1):
            lines.append(f"\nBatch {i}: (parallel)")
            for task in batch:
                deps = f" depends: {task.dependencies}" if task.dependencies else "  no deps"
                lines.append(f"  |- [{task.tool_type.value}] {task.title} ({deps})")

        lines.append("=" * 60 + "\n")
        return "\n".join(lines)
