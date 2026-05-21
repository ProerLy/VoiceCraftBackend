"""AI 设计生成接口"""
import uuid
import asyncio
import json
from datetime import datetime
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_session
from app.models.design import Design
from app.schemas.design import DesignGenerateRequest, DesignAdjustRequest, DesignResponse
from app.services.llm_service import llm_service
from app.services.image_service import image_service
from app.services.mockup_service import mockup_service
from app.utils.prompt_builder import PromptBuilder
from app.config import settings

router = APIRouter()

# 内存中的任务缓存（生产环境应使用 Redis）
_tasks: dict[str, dict] = {}


@router.post("/generate")
async def generate_design(request: DesignGenerateRequest):
    """AI 设计生成：意图提取 → Prompt 组装 → 图片生成"""
    task_id = str(uuid.uuid4())
    _tasks[task_id] = {"status": "processing", "progress": 0}

    try:
        # 1. 提取意图（如果未明确指定风格/产品）
        intent = {}
        if not request.style or not request.product_type:
            try:
                intent = await llm_service.extract_intent(request.prompt)
            except Exception as e:
                # LLM 调用失败时使用默认值
                print(f"[design] LLM intent extraction failed: {e}")
                intent = {}

        style = request.style or intent.get("style", "cyberpunk")
        product_type = request.product_type or intent.get("product_type", "phone_case")

        # 2. 组装专业 Prompt
        builder = PromptBuilder()
        prompt_result = builder.build(
            user_prompt=request.prompt,
            style=style,
            product_type=product_type,
            mood=intent.get("mood"),
            color_preference=intent.get("color_preference"),
            additional_keywords=intent.get("additional_keywords", []),
        )

        # 3. 调用 AI 绘画
        count = request.count or settings.GENERATE_COUNT
        results = await image_service.generate(
            prompt=prompt_result["prompt"],
            negative_prompt=prompt_result["negative_prompt"],
            image_url=request.image_url,
            count=count,
        )

        # 4. 组装响应
        designs = []
        for i, img in enumerate(results):
            design_id = str(uuid.uuid4())
            designs.append({
                "id": design_id,
                "prompt": prompt_result["prompt"],
                "style": style,
                "product_type": product_type,
                "image_url": img["url"],
                "thumbnail_url": img.get("thumbnail_url"),
                "seed": img.get("seed"),
                "created_at": img.get("created_at"),
            })

        _tasks[task_id] = {"status": "completed", "results": designs}
        return {"success": True, "data": designs, "message": "生成成功"}

    except Exception as e:
        _tasks[task_id] = {"status": "failed", "error": str(e)}
        raise HTTPException(status_code=500, detail=f"设计生成失败: {str(e)}")


@router.post("/generate/stream")
async def generate_design_stream(request: DesignGenerateRequest):
    """SSE 流式生成设计图 - 实时推送进度"""
    
    async def event_generator():
        task_id = str(uuid.uuid4())
        try:
            # 阶段1: 意图提取
            yield f"data: {json.dumps({'stage': 'intent', 'progress': 5, 'message': '正在分析您的描述...'}, ensure_ascii=False)}\n\n"
            await asyncio.sleep(0.1)
            
            intent = {}
            if not request.style or not request.product_type:
                intent = await llm_service.extract_intent(request.prompt)
            
            style = request.style or intent.get("style", "cyberpunk")
            product_type = request.product_type or intent.get("product_type", "phone_case")
            
            # 阶段2: Prompt 组装
            yield f"data: {json.dumps({'stage': 'prompt', 'progress': 15, 'message': f'风格: {style}, 产品: {product_type}', 'style': style, 'productType': product_type}, ensure_ascii=False)}\n\n"
            await asyncio.sleep(0.1)
            
            builder = PromptBuilder()
            prompt_result = builder.build(
                user_prompt=request.prompt,
                style=style,
                product_type=product_type,
                mood=intent.get("mood"),
                color_preference=intent.get("color_preference"),
                additional_keywords=intent.get("additional_keywords", []),
            )
            
            # 阶段3: AI 绘画生成
            count = request.count or settings.GENERATE_COUNT
            total_progress = 20
            progress_per_image = 70 / count
            
            yield f"data: {json.dumps({'stage': 'generating', 'progress': total_progress, 'message': '开始生成设计方案...', 'total': count}, ensure_ascii=False)}\n\n"
            
            results = []
            for i in range(count):
                # 生成单张图片
                img_results = await image_service.generate(
                    prompt=prompt_result["prompt"],
                    negative_prompt=prompt_result["negative_prompt"],
                    image_url=request.image_url,
                    count=1,
                )
                
                if img_results:
                    results.extend(img_results)
                    total_progress += progress_per_image
                    
                    # 推送单张完成事件
                    yield f"data: {json.dumps({'stage': 'image_complete', 'progress': int(total_progress), 'index': i + 1, 'total': count, 'imageUrl': img_results[0]['url']}, ensure_ascii=False)}\n\n"
                    await asyncio.sleep(0.05)
            
            # 阶段4: 完成
            designs = []
            for i, img in enumerate(results):
                design_id = str(uuid.uuid4())
                designs.append({
                    "id": design_id,
                    "prompt": prompt_result["prompt"],
                    "style": style,
                    "product_type": product_type,
                    "image_url": img["url"],
                    "thumbnail_url": img.get("thumbnail_url"),
                    "seed": img.get("seed"),
                    "created_at": img.get("created_at"),
                })
            
            yield f"data: {json.dumps({'stage': 'complete', 'progress': 100, 'message': '生成完成!', 'results': designs}, ensure_ascii=False)}\n\n"
            
        except Exception as e:
            yield f"data: {json.dumps({'stage': 'error', 'progress': 0, 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@router.post("/adjust")
async def adjust_design_by_url(request: dict):
    """微调设计 - 通过 URL"""
    design_url = request.get("designUrl") or request.get("design_url")
    adjustments = request.get("adjustments", {})
    
    if not design_url:
        raise HTTPException(status_code=400, detail="缺少 designUrl 参数")
    
    try:
        result = await image_service.adjust(design_url, adjustments)
        return {"success": True, "data": result, "message": "调整成功"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"设计调整失败: {str(e)}")


@router.post("/{design_id}/adjust")
async def adjust_design(design_id: str, request: DesignAdjustRequest):
    """微调设计 - 通过 ID"""
    try:
        # TODO: 从数据库获取 design_url
        design_url = f"/uploads/{design_id}.png"
        result = await image_service.adjust(design_url, request.model_dump(exclude_none=True))
        return {"success": True, "data": result, "message": "调整成功"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"设计调整失败: {str(e)}")


@router.post("/export")
async def export_design(request: dict):
    """导出高清设计图 - 打印级分辨率"""
    design_url = request.get("designUrl") or request.get("design_url")
    product_type = request.get("productType", "phone_case")
    dpi = request.get("dpi", 300)
    
    if not design_url:
        raise HTTPException(status_code=400, detail="缺少 designUrl 参数")
    
    try:
        result = await image_service.export_high_res(design_url, product_type, dpi)
        return {"success": True, "data": result, "message": "导出成功"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")


@router.get("/{design_id}")
async def get_design(design_id: str):
    """获取设计详情"""
    # TODO: 从数据库查询
    return {"success": True, "data": {"id": design_id}, "message": "获取成功"}


@router.get("/task/{task_id}")
async def get_task_status(task_id: str):
    """获取任务状态"""
    task = _tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"success": True, "data": task, "message": "获取成功"}
