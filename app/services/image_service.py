"""AI 绘画生成服务"""
import uuid
import httpx
import base64
import asyncio
from datetime import datetime
from app.config import settings


class ImageService:
    """AI 图片生成服务"""

    async def generate(
        self,
        prompt: str,
        negative_prompt: str = "",
        image_url: str | None = None,
        count: int = 4,
        width: int = 1024,
        height: int = 1024,
    ) -> list[dict]:
        """
        生成设计图
        Returns:
            [{"url": str, "thumbnail_url": str, "seed": int, "created_at": str}]
        """
        provider = settings.IMAGE_PROVIDER

        if provider == "stable_diffusion":
            return await self._generate_sd(prompt, negative_prompt, image_url, count, width, height)
        elif provider == "tongyi":
            return await self._generate_tongyi(prompt, negative_prompt, image_url, count, width, height)
        elif provider == "mock":
            return await self._generate_mock(prompt, count, width, height)
        else:
            raise ValueError(f"不支持的绘画提供商: {provider}")

    async def _generate_sd(
        self, prompt: str, negative_prompt: str,
        image_url: str | None, count: int, width: int, height: int,
    ) -> list[dict]:
        """Stable Diffusion WebUI API"""
        results = []
        async with httpx.AsyncClient(timeout=settings.GENERATE_TIMEOUT) as client:
            for i in range(count):
                payload = {
                    "prompt": prompt,
                    "negative_prompt": negative_prompt,
                    "width": width,
                    "height": height,
                    "steps": 30,
                    "cfg_scale": 7,
                    "sampler_name": "DPM++ 2M Karras",
                }

                # 图生图模式
                if image_url:
                    resp = await client.get(image_url)
                    img_b64 = base64.b64encode(resp.content).decode()
                    payload["init_images"] = [f"data:image/png;base64,{img_b64}"]
                    payload["denoising_strength"] = 0.6
                    endpoint = f"{settings.SD_API_URL}/sdapi/v1/img2img"
                else:
                    endpoint = f"{settings.SD_API_URL}/sdapi/v1/txt2img"

                response = await client.post(endpoint, json=payload)
                response.raise_for_status()
                data = response.json()

                # 保存生成的图片
                img_data = base64.b64decode(data["images"][0])
                img_filename = f"{uuid.uuid4()}.png"
                img_path = f"{settings.UPLOAD_DIR}/{img_filename}"
                with open(img_path, "wb") as f:
                    f.write(img_data)

                results.append({
                    "url": f"/uploads/{img_filename}",
                    "thumbnail_url": f"/uploads/{img_filename}",
                    "seed": data.get("info", {}).get("seed", 0),
                    "created_at": datetime.now().isoformat(),
                })

        return results

    async def _generate_mock(
        self, prompt: str, count: int, width: int, height: int,
    ) -> list[dict]:
        """Mock provider - 返回占位图（用于开发调试）"""
        from PIL import Image, ImageDraw, ImageFont
        import random
        import colorsys
        
        results = []
        for i in range(count):
            # 生成随机颜色背景
            hue = random.random()
            rgb = colorsys.hsv_to_rgb(hue, 0.3, 0.9)
            bg_color = (int(rgb[0] * 255), int(rgb[1] * 255), int(rgb[2] * 255), 255)
            
            # 创建渐变背景
            img = Image.new("RGBA", (width, height), bg_color)
            draw = ImageDraw.Draw(img)
            
            # 画一些装饰线条
            for _ in range(5):
                x1 = random.randint(0, width)
                y1 = random.randint(0, height)
                x2 = random.randint(0, width)
                y2 = random.randint(0, height)
                line_color = (255, 255, 255, 50)
                draw.line([(x1, y1), (x2, y2)], fill=line_color, width=2)
            
            # 画中心圆
            center_color = (255, 255, 255, 80)
            draw.ellipse(
                [width // 4, height // 4, width * 3 // 4, height * 3 // 4],
                fill=center_color
            )
            
            # 写字（提示词前30字符）
            text = prompt[:30] + "..." if len(prompt) > 30 else prompt
            text_color = (50, 50, 50, 200)
            # 使用默认字体，避免字体文件问题
            try:
                draw.text((width // 2, height // 2), text, fill=text_color, anchor="mm")
            except:
                # anchor 参数不支持时用简单定位
                draw.text((50, height // 2), text, fill=text_color)
            
            # 写编号
            draw.text((10, 10), f"#{i+1}", fill=(100, 100, 100, 150))
            
            # 保存
            img_filename = f"mock_{uuid.uuid4().hex[:8]}_{i+1}.png"
            img_path = f"{settings.UPLOAD_DIR}/{img_filename}"
            img.save(img_path, "PNG")
            
            results.append({
                "url": f"/uploads/{img_filename}",
                "thumbnail_url": f"/uploads/{img_filename}",
                "seed": random.randint(1000, 9999),
                "created_at": datetime.now().isoformat(),
            })
        
        return results

    async def _generate_tongyi(
        self, prompt: str, negative_prompt: str,
        image_url: str | None, count: int, width: int, height: int,
    ) -> list[dict]:
        """通义万相 API（异步模式：提交任务 → 轮询结果）"""

        # 通义万相支持的尺寸
        ALLOWED_SIZES = ["1024*1024", "720*1280", "768*1152", "1280*720"]
        size_str = f"{width}*{height}"
        if size_str not in ALLOWED_SIZES:
            size_str = "1024*1024"

        headers = {
            "Authorization": f"Bearer {settings.TONGYI_API_KEY}",
            "Content-Type": "application/json",
            "X-DashScope-Async": "enable",
        }

        async with httpx.AsyncClient(timeout=settings.GENERATE_TIMEOUT) as client:
            # Step 1: 提交异步任务（一次请求生成 count 张图）
            input_obj = {"prompt": prompt}
            if negative_prompt:
                input_obj["negative_prompt"] = negative_prompt
            if image_url:
                input_obj["ref_image"] = image_url

            payload = {
                "model": "wanx-v1",
                "input": input_obj,
                "parameters": {
                    "style": "<auto>",
                    "size": size_str,
                    "n": min(count, 4),
                },
            }

            resp = await client.post(
                "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            task_data = resp.json()

            task_id = task_data.get("output", {}).get("task_id")
            if not task_id:
                raise RuntimeError(f"通义API未返回task_id: {task_data}")

            # Step 2: 轮询任务结果
            poll_url = f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}"
            max_wait = settings.GENERATE_TIMEOUT - 5
            elapsed = 0
            interval = 3

            while elapsed < max_wait:
                await asyncio.sleep(interval)
                elapsed += interval

                poll_resp = await client.get(poll_url, headers={
                    "Authorization": f"Bearer {settings.TONGYI_API_KEY}",
                })
                poll_resp.raise_for_status()
                poll_data = poll_resp.json()

                status = poll_data.get("output", {}).get("task_status", "UNKNOWN")

                if status == "SUCCEEDED":
                    results = []
                    for item in poll_data.get("output", {}).get("results", []):
                        img_url = item.get("url", "")
                        if img_url:
                            # 下载图片到本地保存
                            try:
                                dl = await client.get(img_url)
                                dl.raise_for_status()
                                img_filename = f"tongyi_{uuid.uuid4().hex[:8]}.png"
                                img_path = f"{settings.UPLOAD_DIR}/{img_filename}"
                                with open(img_path, "wb") as f:
                                    f.write(dl.content)
                                local_url = f"/uploads/{img_filename}"
                            except Exception:
                                local_url = img_url

                            results.append({
                                "url": local_url,
                                "thumbnail_url": local_url,
                                "seed": 0,
                                "created_at": datetime.now().isoformat(),
                            })
                    return results

                elif status in ("FAILED", "CANCELED"):
                    err_msg = poll_data.get("output", {}).get("message", "未知错误")
                    raise RuntimeError(f"通义API任务失败({status}): {err_msg}")

                # PENDING / RUNNING → 继续轮询

            raise RuntimeError(f"通义API任务超时({max_wait}s), task_id={task_id}")

    async def adjust(self, design_url: str, adjustments: dict) -> dict:
        """
        微调设计 - 使用 PIL 进行图像处理
        Args:
            design_url: 原始设计图 URL 或本地路径
            adjustments: 调整参数
                - brightness: 亮度 50-200 (100=原始)
                - contrast: 对比度 50-200 (100=原始)
                - saturation: 饱和度 0-300 (100=原始)
                - scale: 缩放 50-200 (100=原始)
                - rotation: 旋转角度 -180 到 180
                - position: {x: 0-100, y: 0-100} 位置偏移
        Returns:
            {"url": str, "width": int, "height": int}
        """
        from PIL import Image, ImageEnhance, ImageFilter
        import io

        # 下载或读取图片
        if design_url.startswith("http"):
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(design_url)
                img = Image.open(io.BytesIO(resp.content))
        else:
            # 本地路径
            if design_url.startswith("/uploads/"):
                design_url = f"{settings.UPLOAD_DIR}{design_url[8:]}"
            img = Image.open(design_url)

        # 转换为 RGBA
        if img.mode != "RGBA":
            img = img.convert("RGBA")

        # 1. 亮度调整
        brightness = adjustments.get("brightness", 100)
        if brightness != 100:
            enhancer = ImageEnhance.Brightness(img)
            img = enhancer.enhance(brightness / 100)

        # 2. 对比度调整
        contrast = adjustments.get("contrast", 100)
        if contrast != 100:
            enhancer = ImageEnhance.Contrast(img)
            img = enhancer.enhance(contrast / 100)

        # 3. 饱和度调整
        saturation = adjustments.get("saturation", 100)
        if saturation != 100:
            enhancer = ImageEnhance.Color(img)
            img = enhancer.enhance(saturation / 100)

        # 4. 缩放
        scale = adjustments.get("scale", 100)
        if scale != 100:
            new_size = (int(img.width * scale / 100), int(img.height * scale / 100))
            img = img.resize(new_size, Image.Resampling.LANCZOS)

        # 5. 旋转
        rotation = adjustments.get("rotation", 0)
        if rotation != 0:
            img = img.rotate(rotation, expand=True, fillcolor=(0, 0, 0, 0))

        # 6. 位置偏移（创建新画布）
        position = adjustments.get("position", {"x": 50, "y": 50})
        if position.get("x") != 50 or position.get("y") != 50:
            # 计算原始尺寸
            original_width = int(img.width * 100 / scale) if scale != 100 else img.width
            original_height = int(img.height * 100 / scale) if scale != 100 else img.height
            
            # 创建透明画布
            canvas = Image.new("RGBA", (original_width, original_height), (0, 0, 0, 0))
            
            # 计算粘贴位置
            x_offset = int((position["x"] - 50) / 100 * original_width)
            y_offset = int((position["y"] - 50) / 100 * original_height)
            
            # 居中粘贴
            paste_x = (canvas.width - img.width) // 2 + x_offset
            paste_y = (canvas.height - img.height) // 2 + y_offset
            
            canvas.paste(img, (paste_x, paste_y), img)
            img = canvas

        # 保存结果
        result_filename = f"adjusted_{uuid.uuid4().hex[:8]}.png"
        result_path = f"{settings.UPLOAD_DIR}/{result_filename}"
        img.save(result_path, "PNG")

        return {
            "url": f"/uploads/{result_filename}",
            "width": img.width,
            "height": img.height
        }

    async def export_high_res(
        self, 
        design_url: str, 
        product_type: str = "phone_case",
        dpi: int = 300
    ) -> dict:
        """
        导出高清设计图 - 打印级分辨率
        
        Args:
            design_url: 原始设计图 URL 或本地路径
            product_type: 产品类型，决定输出尺寸
            dpi: 打印 DPI (默认 300)
        
        Returns:
            {"url": str, "width": int, "height": int, "dpi": int, "product_type": str}
        """
        from PIL import Image
        import io

        # 产品尺寸定义 (单位: 毫米)
        PRODUCT_SIZES = {
            "phone_case": {"width": 78, "height": 158, "bleed": 3},
            "t_shirt": {"width": 280, "height": 350, "bleed": 5},
            "mug": {"width": 210, "height": 90, "bleed": 3},
            "tote_bag": {"width": 350, "height": 400, "bleed": 5},
            "pillow": {"width": 400, "height": 400, "bleed": 5},
            "sticker": {"width": 100, "height": 100, "bleed": 2},
        }

        product = PRODUCT_SIZES.get(product_type, PRODUCT_SIZES["phone_case"])
        
        # 计算像素尺寸 (mm to inches to pixels)
        mm_to_inch = 0.0393701
        width_px = int((product["width"] + product["bleed"] * 2) * mm_to_inch * dpi)
        height_px = int((product["height"] + product["bleed"] * 2) * mm_to_inch * dpi)

        # 下载或读取图片
        if design_url.startswith("http"):
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(design_url)
                img = Image.open(io.BytesIO(resp.content))
        else:
            # 本地路径
            if design_url.startswith("/uploads/"):
                design_url = f"{settings.UPLOAD_DIR}{design_url[8:]}"
            img = Image.open(design_url)

        # 转换为 RGBA
        if img.mode != "RGBA":
            img = img.convert("RGBA")

        # 创建画布
        canvas = Image.new("RGBA", (width_px, height_px), (255, 255, 255, 255))

        # 计算缩放比例（保持宽高比，居中放置）
        scale_w = width_px / img.width
        scale_h = height_px / img.height
        scale = min(scale_w, scale_h)

        new_width = int(img.width * scale)
        new_height = int(img.height * scale)

        # 缩放原图
        resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

        # 居中粘贴
        x = (width_px - new_width) // 2
        y = (height_px - new_height) // 2
        canvas.paste(resized, (x, y), resized if resized.mode == "RGBA" else None)

        # 保存结果
        result_filename = f"export_{product_type}_{uuid.uuid4().hex[:8]}_{dpi}dpi.png"
        result_path = f"{settings.UPLOAD_DIR}/{result_filename}"
        
        # 保存时嵌入 DPI 信息
        canvas.save(result_path, "PNG", dpi=(dpi, dpi))

        return {
            "url": f"/uploads/{result_filename}",
            "width": width_px,
            "height": height_px,
            "dpi": dpi,
            "product_type": product_type,
            "physical_size_mm": {
                "width": product["width"],
                "height": product["height"],
                "bleed": product["bleed"]
            }
        }


image_service = ImageService()
