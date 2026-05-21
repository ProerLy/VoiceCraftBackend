"""CORS 配置"""
from app.config import settings


def get_cors_config() -> dict:
    """获取 CORS 配置"""
    return {
        "allow_origins": ["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3008", "http://127.0.0.1:3008", "http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8001", "http://127.0.0.1:8001"],
        "allow_credentials": True,
        "allow_methods": ["*"],
        "allow_headers": ["*"],
    }
