"""
配置管理模块

统一管理系统配置，包括API密钥、模型参数、工具配置等
"""
from pathlib import Path
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .env_util import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL


class Config(BaseSettings):
    """系统配置类"""

    # LLM配置
    deepseek_api_key: str = Field(default=DEEPSEEK_API_KEY, description="DeepSeek API密钥")
    deepseek_base_url: str = Field(default=DEEPSEEK_BASE_URL, description="DeepSeek API地址")
    deepseek_model: str = Field(default="deepseek-v4-pro", description="DeepSeek模型名称")
    temperature: float = Field(default=0.5, ge=0.0, le=2.0, description="LLM温度参数")
    max_tokens: int = Field(default=2000, ge=1, description="最大生成token数")

    # Agent配置
    max_iterations: int = Field(default=10, ge=1, description="Agent最大迭代次数")
    timeout: int = Field(default=300, ge=1, description="任务执行超时时间(秒)")

    # 重试配置
    max_retries: int = Field(default=3, ge=0, description="最大重试次数")
    retry_delay: float = Field(default=1.0, ge=0, description="重试延迟(秒)")

    # 质量评估配置
    completeness_weight: float = Field(default=0.4, ge=0.0, le=1.0, description="完整性权重")
    accuracy_weight: float = Field(default=0.35, ge=0.0, le=1.0, description="准确性权重")
    timeliness_weight: float = Field(default=0.25, ge=0.0, le=1.0, description="时效性权重")

    # 钉钉配置
    dingtalk_webhook: Optional[str] = Field(default=None, description="钉钉机器人Webhook")
    dingtalk_secret: Optional[str] = Field(default=None, description="钉钉机器人密钥")

    # 路径配置
    project_root: Path = Field(default_factory=lambda: Path(__file__).parent.parent.parent)
    data_dir: Path = Field(default=None, description="数据目录")
    logs_dir: Path = Field(default=None, description="日志目录")
    templates_dir: Path = Field(default=None, description="模板目录")
    storage_dir: Path = Field(default=None, description="存储目录")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("data_dir", mode="before")
    @classmethod
    def set_default_paths(cls, v, info):
        """设置默认路径"""
        if v is None:
            project_root = Path(__file__).parent.parent.parent
            return project_root / "data"
        return Path(v)

    @field_validator("logs_dir", "templates_dir", "storage_dir", mode="before")
    @classmethod
    def derive_paths(cls, v, info):
        """从data_dir派生子目录"""
        if v is None:
            data_dir = info.data.get("data_dir") or Path(__file__).parent.parent.parent / "data"
            base_path = Path(data_dir)
            field_name = info.field_name
            if field_name == "logs_dir":
                return base_path / "logs"
            elif field_name == "templates_dir":
                return base_path / "templates"
            elif field_name == "storage_dir":
                return base_path / "storage"
        return Path(v) if v else None

    def __post_init__(self):
        """初始化后创建必要目录"""
        self.ensure_directories()

    def ensure_directories(self) -> None:
        """确保所有目录存在"""
        for attr in ["data_dir", "logs_dir", "templates_dir", "storage_dir"]:
            path = getattr(self, attr)
            if path and not path.exists():
                path.mkdir(parents=True, exist_ok=True)

    @property
    def db_path(self) -> Path:
        """数据库文件路径"""
        return self.storage_dir / "office_assistant.db"

    @property
    def log_path(self) -> Path:
        """日志文件路径"""
        return self.logs_dir / "execution.log"


# 全局配置实例
_config: Optional[Config] = None


def get_config() -> Config:
    """获取全局配置实例（单例模式）"""
    global _config
    if _config is None:
        _config = Config()
    return _config


def reload_config() -> Config:
    """重新加载配置"""
    global _config
    _config = Config()
    return _config