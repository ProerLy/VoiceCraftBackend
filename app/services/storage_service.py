"""文件存储服务"""
import os
import uuid
from app.config import settings


class StorageService:
    """文件存储服务封装"""

    async def upload(self, content: bytes, filename: str) -> str:
        """
        上传文件
        Args:
            content: 文件内容字节
            filename: 原始文件名
        Returns:
            文件访问 URL
        """
        provider = settings.STORAGE_PROVIDER

        if provider == "local":
            return await self._upload_local(content, filename)
        elif provider == "oss":
            return await self._upload_oss(content, filename)
        elif provider == "cos":
            return await self._upload_cos(content, filename)
        else:
            raise ValueError(f"不支持的存储提供商: {provider}")

    async def _upload_local(self, content: bytes, filename: str) -> str:
        """本地文件存储"""
        ext = os.path.splitext(filename)[1] or ".png"
        unique_name = f"{uuid.uuid4()}{ext}"
        file_path = os.path.join(settings.UPLOAD_DIR, unique_name)

        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        with open(file_path, "wb") as f:
            f.write(content)

        return f"/uploads/{unique_name}"

    async def _upload_oss(self, content: bytes, filename: str) -> str:
        """阿里云 OSS 上传"""
        # TODO: 实现阿里云 OSS 上传
        import oss2
        auth = oss2.Auth(settings.OSS_ACCESS_KEY_ID, settings.OSS_ACCESS_KEY_SECRET)
        bucket = oss2.Bucket(auth, settings.OSS_ENDPOINT, settings.OSS_BUCKET_NAME)

        ext = os.path.splitext(filename)[1] or ".png"
        key = f"voicecraft/{uuid.uuid4()}{ext}"
        bucket.put_object(key, content)

        return f"https://{settings.OSS_BUCKET_NAME}.{settings.OSS_ENDPOINT}/{key}"

    async def _upload_cos(self, content: bytes, filename: str) -> str:
        """腾讯云 COS 上传"""
        # TODO: 实现腾讯云 COS 上传
        return ""


storage_service = StorageService()
