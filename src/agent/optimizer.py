"""
自优化模块

基于执行历史和用户反馈，自动优化Prompt和执行逻辑
"""
import json
import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import get_config
from .models import TaskResult, QualityScore, PromptVersion, ExecutionLog


class DateTimeEncoder(json.JSONEncoder):
    """自定义JSON编码器，处理datetime对象"""
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


class SelfOptimizer:
    """
    自优化模块

    负责记录执行历史、分析性能、优化Prompt
    """

    def __init__(self):
        """初始化优化器"""
        self.config = get_config()
        self._setup_database()
        self._setup_prompt_versions()

    def _setup_database(self):
        """设置SQLite数据库"""
        db_path = self.config.db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)

        self.conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self.cursor = self.conn.cursor()
        self._db_lock = threading.Lock()

        # 创建表
        self._create_tables()

    def _create_tables(self):
        """创建数据库表"""
        # 执行记录表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT UNIQUE NOT NULL,
                user_input TEXT NOT NULL,
                subtasks_json TEXT,
                result_json TEXT,
                status TEXT,
                created_at TEXT,
                completed_at TEXT,
                execution_time REAL
            )
        ''')

        # 质量评分表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS quality_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT UNIQUE NOT NULL,
                completeness REAL,
                accuracy REAL,
                timeliness REAL,
                overall_score REAL,
                details_json TEXT,
                evaluated_at TEXT,
                FOREIGN KEY (task_id) REFERENCES executions (task_id)
            )
        ''')

        # Prompt版本表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS prompt_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                version TEXT UNIQUE NOT NULL,
                type TEXT NOT NULL,
                content TEXT NOT NULL,
                performance_score REAL,
                usage_count INTEGER DEFAULT 0,
                created_at TEXT,
                is_active INTEGER DEFAULT 0
            )
        ''')

        # 用户反馈表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                feedback_score INTEGER,
                feedback_text TEXT,
                created_at TEXT,
                FOREIGN KEY (task_id) REFERENCES executions (task_id)
            )
        ''')

        self.conn.commit()

    def _setup_prompt_versions(self):
        """初始化Prompt版本"""
        # 检查是否已有Prompt版本
        self.cursor.execute('SELECT COUNT(*) FROM prompt_versions')
        count = self.cursor.fetchone()[0]

        if count == 0:
            # 创建初始Prompt版本
            self._create_initial_prompts()

    def _create_initial_prompts(self):
        """创建初始Prompt版本"""
        initial_prompts = [
            {
                "version": "parser_v1.0",
                "type": "parser",
                "content": """你是一个专业的任务解析助手，负责将用户的自然语言需求拆解为具体的可执行子任务。

你的任务：
1. 理解用户需求的核心意图
2. 将复杂任务拆解为多个原子子任务
3. 确定每个子任务需要使用的工具类型
4. 提取每个子任务的参数
5. 识别子任务之间的依赖关系

支持的工具类型：
- word: Word文档操作（创建、修改、格式化）
- excel: Excel数据处理（读取、写入、计算、图表）
- dingtalk: 钉钉消息推送（文本、富文本、卡片）""",
                "is_active": True
            },
            {
                "version": "agent_v1.0",
                "type": "agent",
                "content": """你是一个AI职场办公助手，可以帮助用户处理Word文档、Excel数据和发送钉钉消息。

你有以下工具可以使用:
- Word工具: 创建、编辑Word文档
- Excel工具: 处理Excel数据
- 钉钉工具: 发送钉钉消息

使用以下格式回答:
Question: 用户的问题
Thought: 你应该思考要做什么
Action: 要执行的工具名称
Action Input: 执行工具所需的输入
Observation: 工具执行的结果
Final Answer: 对原始问题的最终答案""",
                "is_active": True
            },
            {
                "version": "evaluator_v1.0",
                "type": "evaluator",
                "content": """质量评估提示词 - 用于评估任务执行质量""",
                "is_active": True
            }
        ]

        for prompt in initial_prompts:
            self.cursor.execute('''
                INSERT INTO prompt_versions
                (version, type, content, performance_score, usage_count, created_at, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                prompt["version"],
                prompt["type"],
                prompt["content"],
                None,
                0,
                datetime.now().isoformat(),
                prompt["is_active"]
            ))

        self.conn.commit()

    async def record_execution(self, task_result: TaskResult, quality_score: QualityScore):
        """
        记录任务执行

        Args:
            task_result: 任务执行结果
            quality_score: 质量评分
        """
        task_id = task_result.metadata.get("task_id", str(datetime.now().timestamp()))

        # 记录执行
        self.cursor.execute('''
            INSERT OR REPLACE INTO executions
            (task_id, user_input, subtasks_json, result_json, status, created_at, completed_at, execution_time)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            task_id,
            task_result.task_request.user_input,
            json.dumps([t.model_dump() for t in task_result.subtasks], ensure_ascii=False, cls=DateTimeEncoder),
            json.dumps(task_result.model_dump(), ensure_ascii=False, cls=DateTimeEncoder),
            task_result.status.value,
            task_result.created_at.isoformat() if task_result.created_at else None,
            task_result.completed_at.isoformat() if task_result.completed_at else None,
            None  # execution_time会在计算后更新
        ))

        # 记录质量评分
        self.cursor.execute('''
            INSERT OR REPLACE INTO quality_scores
            (task_id, completeness, accuracy, timeliness, overall_score, details_json, evaluated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            task_id,
            quality_score.completeness,
            quality_score.accuracy,
            quality_score.timeliness,
            quality_score.overall_score,
            json.dumps(quality_score.details, ensure_ascii=False),
            quality_score.evaluated_at.isoformat()
        ))

        self.conn.commit()

    def record_user_feedback(self, task_id: str, feedback_score: int, feedback_text: Optional[str] = None):
        """
        记录用户反馈

        Args:
            task_id: 任务ID
            feedback_score: 反馈评分 (1-5)
            feedback_text: 反馈文本
        """
        self.cursor.execute('''
            INSERT INTO user_feedback
            (task_id, feedback_score, feedback_text, created_at)
            VALUES (?, ?, ?, ?)
        ''', (task_id, feedback_score, feedback_text, datetime.now().isoformat()))

        self.conn.commit()

    def get_execution_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        获取执行历史

        Args:
            limit: 返回数量限制

        Returns:
            执行历史列表
        """
        self.cursor.execute('''
            SELECT e.*, q.overall_score
            FROM executions e
            LEFT JOIN quality_scores q ON e.task_id = q.task_id
            ORDER BY e.created_at DESC
            LIMIT ?
        ''', (limit,))

        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in self.cursor.fetchall()]

    def get_prompt_version(self, prompt_type: str, version: Optional[str] = None) -> Optional[PromptVersion]:
        """
        获取Prompt版本

        Args:
            prompt_type: Prompt类型
            version: 版本号（可选，默认获取活跃版本）

        Returns:
            Prompt版本对象
        """
        if version:
            self.cursor.execute('''
                SELECT * FROM prompt_versions
                WHERE type = ? AND version = ?
            ''', (prompt_type, version))
        else:
            self.cursor.execute('''
                SELECT * FROM prompt_versions
                WHERE type = ? AND is_active = 1
            ''', (prompt_type,))

        row = self.cursor.fetchone()
        if row:
            columns = [desc[0] for desc in self.cursor.description]
            return PromptVersion(**dict(zip(columns, row)))
        return None

    def optimize_prompts(self) -> Dict[str, Any]:
        """
        基于历史数据优化Prompt

        Returns:
            优化报告
        """
        # 获取最近的执行数据
        history = self.get_execution_history(limit=100)

        if len(history) < 10:
            return {
                "status": "insufficient_data",
                "message": "数据不足，需要至少10次执行记录才能进行优化",
                "current_count": len(history)
            }

        # 分析失败案例
        failed_cases = [h for h in history if h["status"] == "failed"]

        # 分析低分案例
        low_score_cases = [
            h for h in history
            if h["overall_score"] is not None and h["overall_score"] < 0.6
        ]

        # 生成优化建议
        suggestions = []

        if failed_cases:
            suggestions.append({
                "type": "reduce_failures",
                "count": len(failed_cases),
                "suggestion": "检测到多次失败，建议加强错误处理和重试机制"
            })

        if low_score_cases:
            suggestions.append({
                "type": "improve_quality",
                "count": len(low_score_cases),
                "suggestion": "检测到低质量执行，建议优化Prompt以提高准确性"
            })

        # 计算平均分
        avg_score = sum(
            h["overall_score"] for h in history
            if h["overall_score"] is not None
        ) / len([h for h in history if h["overall_score"] is not None])

        return {
            "status": "analysis_complete",
            "total_executions": len(history),
            "failed_cases": len(failed_cases),
            "low_score_cases": len(low_score_cases),
            "average_score": avg_score,
            "suggestions": suggestions,
            "optimization_actions": self._generate_optimization_actions(suggestions)
        }

    def _generate_optimization_actions(self, suggestions: List[Dict[str, Any]]) -> List[str]:
        """
        生成优化行动建议

        Args:
            suggestions: 建议列表

        Returns:
            行动建议列表
        """
        actions = []

        for suggestion in suggestions:
            if suggestion["type"] == "reduce_failures":
                actions.extend([
                    "1. 增加最大重试次数",
                    "2. 优化错误提示信息",
                    "3. 增强工具的容错能力"
                ])
            elif suggestion["type"] == "improve_quality":
                actions.extend([
                    "1. 更新任务解析Prompt",
                    "2. 增加示例和模板",
                    "3. 优化参数提取逻辑"
                ])

        return actions

    def update_prompt_version(self, prompt_type: str, new_content: str, version: Optional[str] = None):
        """
        更新Prompt版本

        Args:
            prompt_type: Prompt类型
            new_content: 新内容
            version: 新版本号（自动生成）
        """
        if version is None:
            # 自动生成版本号
            self.cursor.execute('''
                SELECT COUNT(*) FROM prompt_versions WHERE type = ?
            ''', (prompt_type,))
            count = self.cursor.fetchone()[0]
            version = f"{prompt_type}_v{count + 1}.0"

        # 取消之前版本的活跃状态
        self.cursor.execute('''
            UPDATE prompt_versions
            SET is_active = 0
            WHERE type = ?
        ''', (prompt_type,))

        # 插入新版本
        self.cursor.execute('''
            INSERT INTO prompt_versions
            (version, type, content, performance_score, usage_count, created_at, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            version,
            prompt_type,
            new_content,
            None,
            0,
            datetime.now().isoformat(),
            True
        ))

        self.conn.commit()

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()

    def __del__(self):
        """析构函数，关闭连接"""
        self.close()