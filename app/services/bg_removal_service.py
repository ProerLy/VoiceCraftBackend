"""背景移除服务 - 支持本地模型和在线 API"""
import os
import base64
import httpx
from app.config import settings


class BackgroundRemovalService:
    """背景移除服务封装"""

    async def remove_background(self, image_path: str | None = None, image_url: str | None = None) -> dict:
        """
        移除图片背景
        Args:
            image_path: 本地图片路径
            image_url: 图片 URL
        Returns:
            {"url": str, "width": int, "height": int}
        """
        provider = getattr(settings, 'BG_REMOVAL_PROVIDER', 'remove_bg')

        if provider == "remove_bg":
            return await self._remove_bg_api(image_path, image_url)
        elif provider == "clipdrop":
            return await self._clipdrop_api(image_path, image_url)
        elif provider == "local":
            return await self._local_removal(image_path)
        else:
            raise ValueError(f"Unsupported background removal provider: {provider}")

    async def _remove_bg_api(self, image_path: str | None, image_url: str | None) -> dict:
        """remove.bg API"""
        api_key = getattr(settings, 'REMOVE_BG_API_KEY', '')
        if not api_key:
            # Return original if no API key
            return {"url": image_url or "", "width": 0, "height": 0}

        async with httpx.AsyncClient(timeout=60) as client:
            if image_path:
                with open(image_path, "rb") as f:
                    files = {"image_file": (os.path.basename(image_path), f)}
                    data = {"size": "auto"}
                    response = await client.post(
                        "https://api.remove.bg/v1.0/removebg",
                        files=files,
                        data=data,
                        headers={"X-Api-Key": api_key}
                    )
            elif image_url:
                data = {"image_url": image_url, "size": "auto"}
                response = await client.post(
                    "https://api.remove.bg/v1.0/removebg",
                    data=data,
                    headers={"X-Api-Key": api_key}
                )
            else:
                raise ValueError("Either image_path or image_url must be provided")

            if response.status_code != 200:
                raise Exception(f"remove.bg API error: {response.text}")

            # Save result
            result_filename = f"nobg_{os.urandom(8).hex()}.png"
            result_path = f"{settings.UPLOAD_DIR}/{result_filename}"
            
            with open(result_path, "wb") as f:
                f.write(response.content)

            return {
                "url": f"/uploads/{result_filename}",
                "width": 0,
                "height": 0
            }

    async def _clipdrop_api(self, image_path: str | None, image_url: str | None) -> dict:
        """Clipdrop API (Stability AI)"""
        api_key = getattr(settings, 'CLIPDROP_API_KEY', '')
        if not api_key:
            return {"url": image_url or "", "width": 0, "height": 0}

        async with httpx.AsyncClient(timeout=60) as client:
            if image_path:
                with open(image_path, "rb") as f:
                    files = {"image_file": (os.path.basename(image_path), f)}
                    response = await client.post(
                        "https://clipdrop-api.co/remove-background/v1",
                        files=files,
                        headers={"x-api-key": api_key}
                    )
            elif image_url:
                # Download first
                resp = await client.get(image_url)
                files = {"image_file": ("image.png", resp.content)}
                response = await client.post(
                    "https://clipdrop-api.co/remove-background/v1",
                    files=files,
                    headers={"x-api-key": api_key}
                )
            else:
                raise ValueError("Either image_path or image_url must be provided")

            if response.status_code != 200:
                raise Exception(f"Clipdrop API error: {response.text}")

            result_filename = f"nobg_{os.urandom(8).hex()}.png"
            result_path = f"{settings.UPLOAD_DIR}/{result_filename}"
            
            with open(result_path, "wb") as f:
                f.write(response.content)

            return {
                "url": f"/uploads/{result_filename}",
                "width": 0,
                "height": 0
            }

    async def _local_removal(self, image_path: str) -> dict:
        """本地模型处理 (rembg)"""
        try:
            from rembg import remove
            from PIL import Image
            
            with open(image_path, "rb") as f:
                input_data = f.read()
            
            output_data = remove(input_data)
            
            result_filename = f"nobg_{os.urandom(8).hex()}.png"
            result_path = f"{settings.UPLOAD_DIR}/{result_filename}"
            
            with open(result_path, "wb") as f:
                f.write(output_data)
            
            # Get dimensions
            img = Image.open(result_path)
            
            return {
                "url": f"/uploads/{result_filename}",
                "width": img.width,
                "height": img.height
            }
        except ImportError:
            raise Exception("rembg library not installed. Run: pip install rembg")


bg_removal_service = BackgroundRemovalService()
