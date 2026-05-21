"""订单接口"""
import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func
from app.database import get_session
from app.models.order import Order, OrderItem
from app.models.design import Design
from app.schemas.order import OrderCreateRequest, OrderResponse

router = APIRouter()

# 支付方式配置
PAYMENT_METHODS = {
    "alipay": {"name": "支付宝", "icon": "alipay"},
    "wechat": {"name": "微信支付", "icon": "wechat"},
    "balance": {"name": "余额支付", "icon": "wallet"},
}

# 价格映射
PRICE_MAP = {
    "phone_case": 59.9,
    "t_shirt": 89.9,
    "mug": 39.9,
    "tote_bag": 49.9,
    "pillow": 69.9,
    "sticker": 19.9,
}


@router.post("")
async def create_order(
    request: OrderCreateRequest,
    session: AsyncSession = Depends(get_session),
):
    """创建订单"""
    # 设计图可能只存在于前端 mock，后端不需要验证设计是否存在
    # 只要记录用户提交的信息即可
    unit_price = PRICE_MAP.get(request.product_type, 59.9)
    total = unit_price * request.quantity

    # 创建订单
    order_id = str(uuid.uuid4())
    order = Order(
        id=order_id,
        user_id="default_user",
        total_amount=total,
        status="pending",
        receiver_name=request.shipping_address.name,
        receiver_phone=request.shipping_address.phone,
        province=request.shipping_address.province,
        city=request.shipping_address.city,
        district=request.shipping_address.district,
        detail_address=request.shipping_address.detail,
        zip_code=request.shipping_address.zip_code,
    )
    session.add(order)

    # 创建订单项
    item = OrderItem(
        id=str(uuid.uuid4()),
        order_id=order_id,
        design_id=request.design_id,
        product_type=request.product_type,
        quantity=request.quantity,
        unit_price=unit_price,
    )
    session.add(item)

    await session.commit()

    return {
        "success": True,
        "data": {"order_id": order_id, "total_amount": total, "status": "pending"},
        "message": "下单成功",
    }


# ===== 关键：具体路径必须在 /{order_id} 之前注册 =====

@router.get("/payment/methods")
async def get_payment_methods():
    """获取可用支付方式（必须在 /{order_id} 前面）"""
    return {
        "success": True,
        "data": [
            {"id": "alipay", "name": "支付宝", "icon": "alipay", "enabled": True},
            {"id": "wechat", "name": "微信支付", "icon": "wechat", "enabled": True},
            {"id": "balance", "name": "余额支付", "icon": "wallet", "enabled": False, "balance": 0},
        ],
        "message": "获取成功"
    }


@router.get("/counts")
async def get_order_counts(session: AsyncSession = Depends(get_session)):
    """获取各状态订单数量（必须在 /{order_id} 前面）"""
    result = await session.execute(select(Order.status, func.count()).group_by(Order.status))
    rows = result.all()

    counts = {"pending": 0, "paid": 0, "shipped": 0, "completed": 0}
    for status, count in rows:
        if status in counts:
            counts[status] = count
        elif status in ("delivered", "completed"):
            # delivered 也计入已完成
            counts["completed"] = counts.get("completed", 0) + count

    return {"success": True, "data": counts, "message": "获取成功"}


@router.get("")
async def list_orders(
    page: int = 1,
    page_size: int = 10,
    status: str | None = None,
    session: AsyncSession = Depends(get_session),
):
    """获取订单列表，支持状态筛选和分页"""
    offset = (page - 1) * page_size

    # 构建查询
    query = select(Order).order_by(Order.created_at.desc())
    if status:
        query = query.where(Order.status == status)

    # 总数（用于 has_more 判断）
    from sqlalchemy import func
    count_query = select(func.count()).select_from(Order)
    if status:
        count_query = count_query.where(Order.status == status)
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # 分页数据
    result = await session.execute(
        query.offset(offset).limit(page_size)
    )
    orders = result.scalars().all()

    items = []
    for o in orders:
        items.append({
            "id": o.id,
            "user_id": o.user_id,
            "total_amount": o.total_amount,
            "status": o.status,
            "receiver_name": o.receiver_name,
            "receiver_phone": o.receiver_phone,
            "created_at": o.created_at.isoformat() if o.created_at else None,
        })

    has_more = (offset + page_size) < total

    return {"success": True, "data": {"items": items, "total": total, "has_more": has_more}, "message": "获取成功"}


@router.get("/{order_id}")
async def get_order(order_id: str, session: AsyncSession = Depends(get_session)):
    """获取订单详情（含商品列表）"""
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")

    # 查询订单商品
    items_result = await session.execute(
        select(OrderItem).where(OrderItem.order_id == order_id)
    )
    order_items = items_result.scalars().all()

    items = []
    for item in order_items:
        items.append({
            "id": item.id,
            "design_id": item.design_id,
            "product_type": item.product_type,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "print_image_url": item.print_image_url,
        })

    return {
        "success": True,
        "data": {
            "id": order.id,
            "total_amount": order.total_amount,
            "status": order.status,
            "receiver_name": order.receiver_name,
            "receiver_phone": order.receiver_phone,
            "province": order.province,
            "city": order.city,
            "district": order.district,
            "detail_address": order.detail_address,
            "payment_method": order.payment_method,
            "paid_at": order.paid_at.isoformat() if order.paid_at else None,
            "created_at": order.created_at.isoformat() if order.created_at else None,
            "items": items,
        },
        "message": "获取成功"
    }


@router.post("/{order_id}/pay")
async def pay_order(
    order_id: str,
    payment_method: str = "alipay",
    session: AsyncSession = Depends(get_session),
):
    """支付订单（模拟）"""
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    
    if order.status != "pending":
        raise HTTPException(status_code=400, detail=f"订单状态异常: {order.status}")
    
    if payment_method not in PAYMENT_METHODS:
        raise HTTPException(status_code=400, detail="不支持的支付方式")
    
    pay_transaction_id = f"PAY{uuid.uuid4().hex[:16].upper()}"
    
    order.status = "paid"
    order.payment_method = payment_method
    order.payment_transaction_id = pay_transaction_id
    order.paid_at = datetime.now()
    
    await session.commit()
    
    return {
        "success": True,
        "data": {
            "order_id": order_id,
            "status": "paid",
            "payment_method": payment_method,
            "transaction_id": pay_transaction_id,
            "paid_at": order.paid_at.isoformat(),
        },
        "message": "支付成功"
    }


@router.post("/{order_id}/cancel")
async def cancel_order(
    order_id: str,
    reason: str = "用户取消",
    session: AsyncSession = Depends(get_session),
):
    """取消订单"""
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    
    if order.status not in ["pending", "paid"]:
        raise HTTPException(status_code=400, detail=f"当前状态无法取消: {order.status}")
    
    refund_id = None
    if order.status == "paid":
        refund_id = f"REF{uuid.uuid4().hex[:16].upper()}"
        order.refund_id = refund_id
        order.refunded_at = datetime.now()
    
    order.status = "cancelled"
    order.cancel_reason = reason
    order.cancelled_at = datetime.now()
    
    await session.commit()
    
    return {
        "success": True,
        "data": {
            "order_id": order_id,
            "status": "cancelled",
            "refund_id": refund_id,
        },
        "message": "订单已取消"
    }


@router.post("/{order_id}/confirm")
async def confirm_order(
    order_id: str,
    session: AsyncSession = Depends(get_session),
):
    """确认收货"""
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    
    if order.status != "shipped":
        raise HTTPException(status_code=400, detail=f"当前状态无法确认收货: {order.status}")
    
    order.status = "completed"
    order.completed_at = datetime.now()
    
    await session.commit()
    
    return {
        "success": True,
        "data": {"order_id": order_id, "status": "completed"},
        "message": "已确认收货"
    }


@router.get("/{order_id}/track")
async def track_order(order_id: str, session: AsyncSession = Depends(get_session)):
    """物流追踪（模拟）"""
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    
    tracking_info = {
        "order_id": order_id,
        "status": order.status,
        "carrier": "顺丰速运",
        "tracking_number": f"SF{uuid.uuid4().hex[:12].upper()}",
        "timeline": []
    }
    
    if order.status in ("paid", "shipped", "completed"):
        tracking_info["timeline"].append(
            {"time": order.paid_at.isoformat() if order.paid_at else None, "status": "已支付", "location": "在线支付"}
        )
    if order.status in ("shipped", "completed"):
        tracking_info["timeline"].append(
            {"time": datetime.now().isoformat(), "status": "已发货", "location": "仓库"}
        )
    if order.status == "completed":
        tracking_info["timeline"].append(
            {"time": order.completed_at.isoformat() if order.completed_at else None, "status": "已签收", "location": "收货地址"}
        )
    
    return {"success": True, "data": tracking_info, "message": "获取成功"}
