"""LLM 意图提取服务"""
import json
import httpx
from app.config import settings

INTENT_EXTRACTION_PROMPT = """你是一个文创产品设计的意图提取助手。用户会通过语音描述想要设计的文创周边产品。

请从用户的描述中提取以下信息，并以 JSON 格式返回：

{
  "style": "设计风格，如：cyberpunk/anime/minimalist/vintage/watercolor/pixel_art/oil_painting/sketch",
  "product_type": "产品类型，如：phone_case/t_shirt/mug/tote_bag/pillow/sticker",
  "mood": "氛围/情绪，如：炫酷/温馨/可爱/高级/梦幻",
  "color_preference": "颜色偏好，如：暗色调/暖色系/冷色系/彩色",
  "additional_keywords": ["额外关键词1", "额外关键词2"]
}

风格映射参考：
- 赛博朋克/未来感/科技感 → cyberpunk
- 日系/动漫/二次元/卡哇伊 → anime
- 简约/极简/北欧/性冷淡 → minimalist
- 复古/怀旧/老式/vintage → vintage
- 水彩/清新/淡雅/手绘 → watercolor
- 像素/8bit/复古游戏 → pixel_art
- 油画/梵高/莫奈/印象派 → oil_painting
- 素描/线稿/黑白/简笔画 → sketch

产品映射参考：
- 手机壳/手机套/手机背壳 → phone_case
- T恤/衣服/上衣/卫衣 → t_shirt
- 马克杯/杯子/水杯/杯子 → mug
- 帆布袋/手提袋/购物袋 → tote_bag
- 抱枕/靠垫/靠枕 → pillow
- 贴纸/贴花/贴图 → sticker

用户描述：{text}

请直接返回 JSON，不要其他内容。"""


class LLMService:
    """LLM 服务封装"""

    async def extract_intent(self, text: str) -> dict:
        """从文本中提取设计意图"""
        provider = settings.LLM_PROVIDER

        if provider == "openai":
            return await self._extract_openai(text)
        elif provider == "qwen":
            return await self._extract_qwen(text)
        else:
            raise ValueError(f"不支持的 LLM 提供商: {provider}")

    async def _extract_openai(self, text: str) -> dict:
        """使用 OpenAI GPT 提取意图"""
        prompt = INTENT_EXTRACTION_PROMPT.format(text=text)

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "你是一个专业的文创设计意图提取助手。"},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.3,
                    "response_format": {"type": "json_object"},
                },
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            return json.loads(content)

    async def _extract_qwen(self, text: str) -> dict:
        """使用通义千问提取意图"""
        prompt = INTENT_EXTRACTION_PROMPT.format(text=text)

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
                headers={"Authorization": f"Bearer {settings.QWEN_API_KEY}"},
                json={
                    "model": settings.QWEN_MODEL,
                    "input": {"messages": [
                        {"role": "system", "content": "你是一个专业的文创设计意图提取助手。"},
                        {"role": "user", "content": prompt},
                    ]},
                    "parameters": {"temperature": 0.3, "result_format": "message"},
                },
            )
            response.raise_for_status()
            data = response.json()
            content = data["output"]["choices"][0]["message"]["content"]
            return json.loads(content)


llm_service = LLMService()
