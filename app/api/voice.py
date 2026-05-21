"""语音识别接口"""
import uuid
import tempfile
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.schemas.voice import ASRResponse, IntentExtractionRequest, IntentExtractionResponse
from app.services.asr_service import asr_service
from app.services.llm_service import llm_service

router = APIRouter()


@router.post("/recognize", response_model=ASRResponse)
async def recognize_speech(
    audio: UploadFile = File(..., description="音频文件"),
    language: str = "zh",
):
    """语音识别：将音频文件转为文字"""
    if not audio.content_type or not audio.content_type.startswith("audio/"):
        raise HTTPException(status_code=400, detail="仅支持音频文件上传")

    # 保存临时文件
    suffix = audio.filename.split(".")[-1] if audio.filename else "webm"
    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{suffix}") as tmp:
        content = await audio.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = await asr_service.recognize(tmp_path, language=language)
        return ASRResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"语音识别失败: {str(e)}")


@router.post("/intent", response_model=IntentExtractionResponse)
async def extract_intent(request: IntentExtractionRequest):
    """从文本中提取设计意图"""
    try:
        result = await llm_service.extract_intent(request.text)
        return IntentExtractionResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"意图提取失败: {str(e)}")
