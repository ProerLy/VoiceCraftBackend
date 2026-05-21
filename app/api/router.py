"""主路由"""
from fastapi import APIRouter
from app.api.voice import router as voice_router
from app.api.design import router as design_router
from app.api.order import router as order_router
from app.api.material import router as material_router
from app.api.auth import router as auth_router

api_router = APIRouter()

api_router.include_router(auth_router, prefix="/auth", tags=["用户认证"])
api_router.include_router(voice_router, prefix="/voice", tags=["语音识别"])
api_router.include_router(design_router, prefix="/design", tags=["设计生成"])
api_router.include_router(order_router, prefix="/order", tags=["订单"])
api_router.include_router(material_router, prefix="/material", tags=["素材管理"])
