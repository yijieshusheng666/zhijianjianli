"""
Pydantic Settings 配置管理 —— 环境变量 / .env 文件统一管理。
面试可讲：类型安全、env_prefix 隔离、多 provider 字段统一管理。
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用全局配置，所有敏感信息和可变参数集中管理。"""

    # ===== OpenAI =====
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"

    # ===== DeepSeek（OpenAI 兼容） =====
    deepseek_api_key: str = ""
    deepseek_model: str = "deepseek-chat"

    # ===== 通义千问 Qwen（DashScope OpenAI 兼容模式） =====
    qwen_api_key: str = ""
    qwen_model: str = "qwen-plus"

    # ===== Anthropic Claude =====
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-3-5-sonnet-20241022"

    # ===== 自定义 OpenAI 兼容 =====
    custom_api_key: str = ""
    custom_base_url: str = ""
    custom_model: str = ""

    # ===== 通用 =====
    database_url: str = "sqlite:///resume_analysis.db"
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="ZJ_",
        extra="ignore",
    )


settings = Settings()
