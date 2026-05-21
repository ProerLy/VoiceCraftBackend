"""Prompt 组装工具 - 将意图参数转化为专业绘画 Prompt"""

# 风格映射表
STYLE_PROMPTS: dict[str, str] = {
    "cyberpunk": "cyberpunk style, neon lights, futuristic, high-tech, dark city, holographic, digital art",
    "anime": "anime style, cel shading, vibrant colors, Japanese animation, detailed illustration",
    "minimalist": "minimalist design, clean lines, simple shapes, negative space, modern aesthetic",
    "vintage": "vintage retro style, aged texture, nostalgic, classic design, distressed look",
    "watercolor": "watercolor painting, soft edges, flowing colors, artistic, delicate, hand-painted",
    "pixel_art": "pixel art, 8-bit, retro gaming, blocky, nostalgic video game style",
    "oil_painting": "oil painting style, rich textures, bold brushstrokes, classic art, impasto technique",
    "sketch": "pencil sketch, line art, hand-drawn, monochrome, detailed linework",
}

MOOD_PROMPTS: dict[str, str] = {
    "炫酷": "cool, awesome, stunning, dramatic lighting",
    "温馨": "warm, cozy, gentle, soft lighting",
    "可爱": "cute, kawaii, adorable, pastel colors",
    "高级": "luxury, elegant, premium, sophisticated",
    "梦幻": "dreamy, ethereal, magical, fantasy",
    "热血": "energetic, dynamic, powerful, intense",
    "清新": "fresh, clean, bright, natural",
}

QUALITY_MODIFIERS = [
    "masterpiece", "best quality", "highly detailed",
    "sharp focus", "professional design", "8k resolution",
]

DEFAULT_NEGATIVE = (
    "low quality, blurry, distorted, deformed, ugly, bad anatomy, "
    "extra limbs, watermark, text, logo, signature, jpeg artifacts, "
    "cropped, out of frame, worst quality"
)

PRODUCT_SIZE_MAP: dict[str, tuple[int, int]] = {
    "phone_case": (1024, 2048),
    "t_shirt": (2048, 2048),
    "mug": (1024, 1024),
    "tote_bag": (1536, 2048),
    "pillow": (1536, 1536),
    "sticker": (1024, 1024),
}

class PromptBuilder:
    def build(self, user_prompt: str, style: str, product_type: str,
               mood: str | None = None, color_preference: str | None = None,
               additional_keywords: list[str] | None = None) -> dict:
        parts = [user_prompt]
        sp = STYLE_PROMPTS.get(style, "")
        if sp: parts.append(sp)
        if mood and mood in MOOD_PROMPTS: parts.append(MOOD_PROMPTS[mood])
        if color_preference: parts.append(color_preference)
        if additional_keywords: parts.extend(additional_keywords)
        mods = {"phone_case": "phone case design, product photography, centered composition",
               "t_shirt": "t-shirt print design, flat lay, clean background",
               "mug": "mug wrap-around design, product mockup style",
               "tote_bag": "tote bag print, fabric texture, natural lighting",
               "pillow": "throw pillow design, home decor, cozy atmosphere",
               "sticker": "sticker design, die-cut style, white border"}
        if product_type in mods: parts.append(mods[product_type])
        parts.extend(QUALITY_MODIFIERS)
        size = PRODUCT_SIZE_MAP.get(product_type, (1024, 1024))
        return {"prompt": ", ".join(parts), "negative_prompt": DEFAULT_NEGATIVE,
                "width": size[0], "height": size[1]}
