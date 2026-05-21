"""ASR 语音识别服务"""
import os
import httpx
from app.config import settings


class ASRService:
    """语音识别服务封装"""

    async def recognize(self, audio_path: str, language: str = "zh") -> dict:
        """
        语音识别
        Args:
            audio_path: 音频文件临时路径
            language: 语言代码
        Returns:
            {"text": str, "confidence": float, "duration": float}
        """
        provider = settings.ASR_PROVIDER

        if provider == "whisper":
            return await self._recognize_whisper(audio_path, language)
        elif provider == "funasr":
            return await self._recognize_funasr(audio_path, language)
        elif provider == "aliyun":
            return await self._recognize_aliyun(audio_path, language)
        else:
            raise ValueError(f"不支持的 ASR 提供商: {provider}")

    async def _recognize_whisper(self, audio_path: str, language: str) -> dict:
        """OpenAI Whisper API"""
        async with httpx.AsyncClient(timeout=30) as client:
            with open(audio_path, "rb") as f:
                response = await client.post(
                    "https://api.openai.com/v1/audio/transcriptions",
                    headers={"Authorization": f"Bearer {settings.WHISPER_API_KEY}"},
                    files={"file": (os.path.basename(audio_path), f, "audio/webm")},
                    data={"model": settings.WHISPER_MODEL, "language": language},
                )
            response.raise_for_status()
            data = response.json()
            return {
                "text": data.get("text", ""),
                "confidence": 0.9,
                "duration": data.get("duration", 0),
            }

    async def _recognize_funasr(self, audio_path: str, language: str) -> dict:
        """Fun-ASR 本地服务"""
        async with httpx.AsyncClient(timeout=30) as client:
            with open(audio_path, "rb") as f:
                response = await client.post(
                    "http://localhost:10095/asr",
                    files={"audio": (os.path.basename(audio_path), f)},
                )
            response.raise_for_status()
            data = response.json()
            return {
                "text": data.get("text", ""),
                "confidence": data.get("confidence", 0.8),
                "duration": data.get("duration", 0),
            }

    async def _recognize_aliyun(self, audio_path: str, language: str) -> dict:
        """阿里云语音识别"""
        # TODO: 实现阿里云 ASR 调用
        return {"text": "", "confidence": 0, "duration": 0}


asr_service = ASRService()
