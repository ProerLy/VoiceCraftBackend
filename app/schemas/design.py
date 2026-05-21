"""设计相关 Schema"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class DesignGenerateRequest(BaseModel):
    """设计生成请求"""
    prompt: str = Field(..., min_length=1, max_length=2000, description="用户描述")
    style: Optional[str] = Field(None, description="设计风格")
    product_type: Optional[str] = Field(None, description="产品类型")
    image_url: Optional[str] = Field(None, description="参考图片URL")
    negative_prompt: Optional[str] = Field(None, description="反向提示词")
    count: int = Field(default=4, ge=1, le=8, description="生成方案数量")


class DesignAdjustRequest(BaseModel):
    """设计调整请求"""
    brightness: Optional[int] = Field(None, ge=0, le=200)
    contrast: Optional[int] = Field(None, ge=0, le=200)
    saturation: Optional[int] = Field(None, ge=0, le=300)
    scale: Optional[int] = Field(None, ge=10, le=300)
    position_x: Optional[int] = Field(None, ge=0, le=100)
    position_y: Optional[int] = Field(None, ge=0, le=100)
    rotation: Optional[int] = Field(None, ge=-180, le=180)


class DesignResponse(BaseModel):
    """设计响应"""
    id: str
    prompt: str
    style: str
    product_type: str
    image_url: str
    thumbnail_url: Optional[str] = None
    seed: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}
