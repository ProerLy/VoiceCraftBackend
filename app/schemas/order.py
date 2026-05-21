"""订单相关 Schema"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ShippingAddressSchema(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    phone: str = Field(..., pattern=r"^1[3-9]\d{9}$")
    province: str
    city: str
    district: str
    detail: str
    zip_code: Optional[str] = None


class OrderCreateRequest(BaseModel):
    """创建订单请求"""
    design_id: str
    product_type: str
    quantity: int = Field(default=1, ge=1)
    shipping_address: ShippingAddressSchema


class OrderItemResponse(BaseModel):
    id: str
    design_id: str
    product_type: str
    quantity: int
    unit_price: float
    print_image_url: Optional[str] = None

    model_config = {"from_attributes": True}


class OrderResponse(BaseModel):
    """订单响应"""
    id: str
    total_amount: float
    status: str
    items: list[OrderItemResponse]
    created_at: datetime

    model_config = {"from_attributes": True}
