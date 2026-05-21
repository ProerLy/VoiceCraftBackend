"""VoiceCraft - FastAPI 应用入口"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import init_db
from app.api.router import api_router
from app.middleware.cors import get_cors_config


@asynccontextmanager
async def lifespan(application: FastAPI):
    """应用生命周期管理"""
    # 启动时
    await init_db()
    
    # 确保上传目录存在
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    
    print(f"[VoiceCraft] API started - {settings.API_PREFIX}")
    print(f"[VoiceCraft] Upload dir: {os.path.abspath(settings.UPLOAD_DIR)}")
    yield
    # Shutdown
    print("[VoiceCraft] API shutdown")


app = FastAPI(
    title="VoiceCraft API",
    description="语音驱动的文创搜索定制平台 - 后端 API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS 中间件
app.add_middleware(CORSMiddleware, **get_cors_config())

# 注册路由
app.include_router(api_router, prefix=settings.API_PREFIX)

# 挂载静态文件服务 - 用于访问上传的文件
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "voicecraft-api"}
