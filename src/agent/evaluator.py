"""
质量评估器模块

对任务执行结果进行多维度质量评分
"""
from datetime import datetime
from typing import Any, Dict, Optional

from .config import get_config
from .models import QualityScore, TaskResult, TaskStatus


class QualityEvaluator:
    """
    质量评估器

    从完整性、准确性、时效性三个维度评估任务执行质量
    """

    def __init__(self):
        """初始化评估器"""
        self.config = get_config()

    async def evaluate(self, task_result: TaskResult) -> QualityScore:
        """
        评估任务执行质量

        Args:
            task_result: 任务执行结果

        Returns:
            质量评分对象
        """
        # 生成任务ID
        task_id = task_result.metadata.get("task_id", str(datetime.now().timestamp()))

        # 评估各维度
        completeness = self._evaluate_completeness(task_result)
        accuracy = self._evaluate_accuracy(task_result)
        timeliness = self._evaluate_timeliness(task_result)

        # 计算总分
        overall_score = (
            completeness * self.config.completeness_weight +
            accuracy * self.config.accuracy_weight +
            timeliness * self.config.timeliness_weight
        )

        # 创建评分对象
        score = QualityScore(
            task_id=task_id,
            completeness=completeness,
            accuracy=accuracy,
            timeliness=timeliness,
            overall_score=overall_score,
            details={
                "subtask_count": len(task_result.subtasks),
                "completed_count": sum(1 for t in task_result.subtasks if t.status == TaskStatus.COMPLETED),
                "failed_count": sum(1 for t in task_result.subtasks if t.status == TaskStatus.FAILED)
            }
        )

        return score

    def evaluate_sync(self, task_result: TaskResult) -> QualityScore:
        """
        同步评估任务执行质量

        Args:
            task_result: 任务执行结果

        Returns:
            质量评分对象
        """
        task_id = task_result.metadata.get("task_id", str(datetime.now().timestamp()))

        completeness = self._evaluate_completeness(task_result)
        accuracy = self._evaluate_accuracy(task_result)
        timeliness = self._evaluate_timeliness(task_result)

        overall_score = (
            completeness * self.config.completeness_weight +
            accuracy * self.config.accuracy_weight +
            timeliness * self.config.timeliness_weight
        )

        return QualityScore(
            task_id=task_id,
            completeness=completeness,
            accuracy=accuracy,
            timeliness=timeliness,
            overall_score=overall_score,
            details={
                "subtask_count": len(task_result.subtasks),
                "completed_count": sum(1 for t in task_result.subtasks if t.status == TaskStatus.COMPLETED),
                "failed_count": sum(1 for t in task_result.subtasks if t.status == TaskStatus.FAILED)
            }
        )

    def _evaluate_completeness(self, task_result: TaskResult) -> float:
        """
        评估完整性

        基于子任务完成率

        Args:
            task_result: 任务执行结果

        Returns:
            完整性分数 (0.0 - 1.0)
        """
        if not task_result.subtasks:
            return 1.0

        total_tasks = len(task_result.subtasks)
        completed_tasks = sum(1 for t in task_result.subtasks if t.status == TaskStatus.COMPLETED)

        # 基础分数：完成率
        base_score = completed_tasks / total_tasks if total_tasks > 0 else 1.0

        # 惩罚因子：失败的任务越多，分数越低
        failed_tasks = sum(1 for t in task_result.subtasks if t.status == TaskStatus.FAILED)
        penalty = 0.1 * failed_tasks

        return max(0.0, min(1.0, base_score - penalty))

    def _evaluate_accuracy(self, task_result: TaskResult) -> float:
        """
        评估准确性

        基于错误情况和结果质量

        Args:
            task_result: 任务执行结果

        Returns:
            准确性分数 (0.0 - 1.0)
        """
        if not task_result.subtasks:
            return 1.0

        total_tasks = len(task_result.subtasks)

        # 计算有错误的任务数
        error_count = sum(1 for t in task_result.subtasks if t.error is not None and t.error != "")

        # 基础分数
        base_score = 1.0 - (error_count / total_tasks if total_tasks > 0 else 0)

        # 检查结果有效性
        result_issues = 0
        for task in task_result.subtasks:
            if task.status == TaskStatus.COMPLETED and task.result is not None:
                result = task.result
                # 检查结果是否包含错误标记
                if isinstance(result, dict):
                    if not result.get("success", True):
                        result_issues += 1
                elif isinstance(result, str):
                    if "error" in result.lower() or "失败" in result:
                        result_issues += 1

        # 结果问题惩罚
        result_penalty = 0.05 * result_issues

        return max(0.0, min(1.0, base_score - result_penalty))

    def _evaluate_timeliness(self, task_result: TaskResult) -> float:
        """
        评估时效性

        基于执行时间

        Args:
            task_result: 任务执行结果

        Returns:
            时效性分数 (0.0 - 1.0)
        """
        if not task_result.completed_at:
            return 1.0

        # 计算总执行时间
        if task_result.created_at:
            execution_time = (task_result.completed_at - task_result.created_at).total_seconds()
        else:
            # 如果没有创建时间，估算任务执行时间
            execution_time = 0

        # 基于任务数量设定期望时间
        expected_time = len(task_result.subtasks) * 5  # 假设每个子任务平均5秒

        if expected_time == 0:
            return 1.0

        # 计算时效分数：执行时间越短，分数越高
        if execution_time <= expected_time:
            # 提前完成，给予加分
            time_ratio = execution_time / expected_time
            score = 1.0 - 0.3 * time_ratio  # 最快可得1.0，最慢得0.7
        else:
            # 超时完成
            time_ratio = execution_time / expected_time
            score = 0.7 / time_ratio  # 超时越多分数越低

        return max(0.0, min(1.0, score))

    def evaluate_user_feedback(self, task_id: str, feedback: int) -> Dict[str, Any]:
        """
        基于用户反馈进行评估

        Args:
            task_id: 任务ID
            feedback: 用户反馈评分 (1-5)

        Returns:
            评估结果
        """
        # 将1-5评分转换为0-1分数
        normalized_score = (feedback - 1) / 4.0

        return {
            "task_id": task_id,
            "user_feedback": feedback,
            "normalized_score": normalized_score,
            "evaluation": {
                "excellent": feedback == 5,
                "good": feedback == 4,
                "average": feedback == 3,
                "poor": feedback == 2,
                "very_poor": feedback == 1
            }
        }

    def get_quality_report(self, task_result: TaskResult, quality_score: QualityScore) -> str:
        """
        生成质量报告

        Args:
            task_result: 任务执行结果
            quality_score: 质量评分

        Returns:
            格式化的报告字符串
        """
        lines = [
            "\n" + "="*60,
            "[评估] 质量评估报告",
            "="*60,
        ]

        # 总分
        lines.append(f"\n总体评分: {quality_score.overall_score*100:.1f}/100")

        # 分维度评分
        lines.append("\n分维度评分:")
        lines.append(f"  完整性: {quality_score.completeness*100:.1f}/100 "
                    f"(权重: {self.config.completeness_weight*100:.0f}%)")
        lines.append(f"  准确性: {quality_score.accuracy*100:.1f}/100 "
                    f"(权重: {self.config.accuracy_weight*100:.0f}%)")
        lines.append(f"  时效性: {quality_score.timeliness*100:.1f}/100 "
                    f"(权重: {self.config.timeliness_weight*100:.0f}%)")

        # 详细信息
        lines.append("\n详细信息:")
        details = quality_score.details
        lines.append(f"  子任务总数: {details.get('subtask_count', 0)}")
        lines.append(f"  成功完成: {details.get('completed_count', 0)}")
        lines.append(f"  执行失败: {details.get('failed_count', 0)}")

        # 评估意见
        lines.append("\n评估意见:")
        if quality_score.overall_score >= 0.9:
            lines.append("  [成功] 执行质量优秀，无需改进")
        elif quality_score.overall_score >= 0.8:
            lines.append("  [成功] 执行质量良好，持续优化")
        elif quality_score.overall_score >= 0.6:
            lines.append("  [警告]  执行质量一般，建议优化")
        elif quality_score.overall_score >= 0.4:
            lines.append("  [失败] 执行质量较差，需要改进")
        else:
            lines.append("  [失败] 执行质量很差，必须改进")

        # 具体建议
        lines.append("\n改进建议:")
        if quality_score.completeness < 0.8:
            lines.append("  - 提高任务完成率，检查失败原因")
        if quality_score.accuracy < 0.8:
            lines.append("  - 改进工具调用逻辑，减少错误")
        if quality_score.timeliness < 0.8:
            lines.append("  - 优化执行流程，提高执行速度")

        lines.append("="*60 + "\n")

        return "\n".join(lines)