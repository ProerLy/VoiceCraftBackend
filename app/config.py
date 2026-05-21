"""配置管理 - 使用 pydantic-settings"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """应用配置"""

    # ===== 基础配置 =====
    APP_NAME: str = "VoiceCraft"
    DEBUG: bool = True
    API_PREFIX: str = "/api/v1"

    # ===== 数据库 =====
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/voicecraft"
    DATABASE_ECHO: bool = False

    # ===== Redis =====
    REDIS_URL: str = "redis://localhost:6379/0"

    # ===== 文件存储 =====
    STORAGE_PROVIDER: str = "local"  # local | oss | cos
    UPLOAD_DIR: str = "./uploads"

    # 阿里云 OSS
    OSS_ACCESS_KEY_ID: Optional[str] = None
    OSS_ACCESS_KEY_SECRET: Optional[str] = None
    OSS_BUCKET_NAME: Optional[str] = None
    OSS_ENDPOINT: Optional[str] = None

    # 腾讯云 COS
    COS_SECRET_ID: Optional[str] = None
    COS_SECRET_KEY: Optional[str] = None
    COS_BUCKET: Optional[str] = None
    COS_REGION: Optional[str] = None

    # ===== ASR 语音识别 =====
    ASR_PROVIDER: str = "whisper"  # whisper | funasr | aliyun
    WHISPER_API_KEY: Optional[str] = None
    WHISPER_MODEL: str = "whisper-1"
    ALIYUN_ASR_APP_KEY: Optional[str] = None
    ALIYUN_ASR_TOKEN: Optional[str] = None

    # ===== LLM 大语言模型 =====
    LLM_PROVIDER: str = "openai"  # openai | qwen
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o"
    QWEN_API_KEY: Optional[str] = None
    QWEN_MODEL: str = "qwen-max"

    # ===== AI 绘画 =====
    IMAGE_PROVIDER: str = "stable_diffusion"  # stable_diffusion | tongyi | midjourney
    SD_API_URL: str = "http://localhost:7860"
    SD_API_KEY: Optional[str] = None
    TONGYI_API_KEY: Optional[str] = None
    MJ_PROXY_URL: Optional[str] = None

    # ===== 背景移除 =====
    BG_REMOVAL_PROVIDER: str = "remove_bg"  # remove_bg | clipdrop | local
    REMOVE_BG_API_KEY: Optional[str] = None
    CLIPDROP_API_KEY: Optional[str] = None

    # ===== 业务配置 =====
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_IMAGE_TYPES: list[str] = ["image/png", "image/jpeg", "image/webp"]
    GENERATE_COUNT: int = 4  # 默认生成方案数
    GENERATE_TIMEOUT: int = 120  # 生成超时（秒）

    # ===== JWT =====
    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 72

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


settings = Settings()
