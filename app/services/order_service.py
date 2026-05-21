"""订单处理服务"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.order import Order, OrderItem
from app.models.design import Design


# 产品价格表
PRICE_TABLE = {
    "phone_case": 59.9,
    "t_shirt": 89.9,
    "mug": 39.9,
    "tote_bag": 49.9,
    "pillow": 69.9,
    "sticker": 19.9,
}


class OrderService:
    """订单处理服务"""

    @staticmethod
    def calculate_price(product_type: str, quantity: int) -> float:
        """计算订单价格"""
        unit_price = PRICE_TABLE.get(product_type, 59.9)
        return unit_price * quantity

    @staticmethod
    async def get_or_create_print_image(
        session: AsyncSession,
        design_id: str,
        product_type: str,
    ) -> str:
        """获取或生成打印级高清图"""
        result = await session.execute(select(Design).where(Design.id == design_id))
        design = result.scalar_one_or_none()
        if not design:
            raise ValueError("设计不存在")

        # 返回原始设计图 URL（生产环境应生成高分辨率打印图）
        return design.image_url


order_service = OrderService()
