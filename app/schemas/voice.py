"""语音相关 Schema"""
from pydantic import BaseModel, Field
from typing import Optional


class ASRRequest(BaseModel):
    """ASR 请求"""
    language: str = Field(default="zh", description="语言代码")


class ASRResponse(BaseModel):
    """ASR 响应"""
    text: str = Field(..., description="识别文本")
    confidence: float = Field(default=0.0, description="置信度")
    duration: float = Field(default=0.0, description="音频时长(秒)")


class IntentExtractionRequest(BaseModel):
    """意图提取请求"""
    text: str = Field(..., description="用户语音文本")


class IntentExtractionResponse(BaseModel):
    """意图提取响应"""
    style: Optional[str] = Field(None, description="设计风格")
    product_type: Optional[str] = Field(None, description="产品类型")
    mood: Optional[str] = Field(None, description="氛围/情绪")
    color_preference: Optional[str] = Field(None, description="颜色偏好")
    additional_keywords: list[str] = Field(default_factory=list, description="额外关键词")
    confidence: float = Field(default=0.0, description="提取置信度")
