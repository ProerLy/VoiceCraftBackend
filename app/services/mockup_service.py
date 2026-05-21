"""样机合成服务"""
from PIL import Image
import io
import uuid
from app.config import settings


# 产品样机配置
MOCKUP_TEMPLATES = {
    "phone_case": {
        "template": "mockups/phone_case.png",
        "area": {"x": 150, "y": 100, "width": 500, "height": 1000},
    },
    "t_shirt": {
        "template": "mockups/t_shirt.png",
        "area": {"x": 300, "y": 250, "width": 600, "height": 600},
    },
    "mug": {
        "template": "mockups/mug.png",
        "area": {"x": 250, "y": 200, "width": 500, "height": 600},
    },
    "tote_bag": {
        "template": "mockups/tote_bag.png",
        "area": {"x": 200, "y": 150, "width": 550, "height": 700},
    },
}


class MockupService:
    """样机合成服务"""

    async def composite(
        self,
        design_image_bytes: bytes,
        product_type: str,
    ) -> bytes:
        """
        将设计图合成到产品样机上
        Args:
            design_image_bytes: 设计图原始字节
            product_type: 产品类型
        Returns:
            合成后的样机图片字节
        """
        template_config = MOCKUP_TEMPLATES.get(product_type)
        if not template_config:
            raise ValueError(f"不支持的产品类型: {product_type}")

        # 加载设计图
        design_img = Image.open(io.BytesIO(design_image_bytes))

        # 创建空白样机底图（生产环境应使用实际样机模板）
        mockup_size = (800, 1200)
        mockup = Image.new("RGBA", mockup_size, (245, 245, 245, 255))

        # 将设计图调整到贴图区域大小
        area = template_config["area"]
        resized_design = design_img.resize(
            (area["width"], area["height"]),
            Image.Resampling.LANCZOS,
        )

        # 贴合设计图
        mockup.paste(resized_design, (area["x"], area["y"]))

        # 输出
        output = io.BytesIO()
        mockup.save(output, format="PNG", quality=95)
        return output.getvalue()


mockup_service = MockupService()
