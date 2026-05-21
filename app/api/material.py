"""素材管理接口"""
import uuid
import json
import tempfile
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from app.database import get_session
from app.models.material import Material
from app.services.storage_service import storage_service
from app.services.bg_removal_service import bg_removal_service

router = APIRouter()


@router.post("/upload")
async def upload_material(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
):
    """上传素材"""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="仅支持图片文件")

    # 上传到存储
    content = await file.read()
    url = await storage_service.upload(content, file.filename or "upload.png")

    # 保存记录
    material = Material(
        id=str(uuid.uuid4()),
        user_id="default_user",
        type="image",
        url=url,
        name=file.filename,
    )
    session.add(material)
    await session.commit()

    return {"success": True, "data": {"id": material.id, "url": url}, "message": "上传成功"}


@router.post("/remove-background")
async def remove_background(
    file: UploadFile = File(..., description="图片文件"),
    session: AsyncSession = Depends(get_session),
):
    """移除图片背景"""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="仅支持图片文件")

    # 保存临时文件
    suffix = file.filename.split(".")[-1] if file.filename else "png"
    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{suffix}") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = await bg_removal_service.remove_background(image_path=tmp_path)
        
        # 保存素材记录
        metadata_dict = {"original_name": file.filename, "bg_removed": True}
        material = Material(
            id=str(uuid.uuid4()),
            user_id="default_user",
            type="image",
            url=result["url"],
            name=f"nobg_{file.filename}",
            metadata_json=json.dumps(metadata_dict)
        )
        session.add(material)
        await session.commit()
        
        return {
            "success": True,
            "data": {
                "id": material.id,
                "url": result["url"],
                "width": result["width"],
                "height": result["height"]
            },
            "message": "背景移除成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"背景移除失败: {str(e)}")


@router.post("/remove-background-url")
async def remove_background_by_url(
    image_url: str,
    session: AsyncSession = Depends(get_session),
):
    """通过 URL 移除图片背景"""
    try:
        result = await bg_removal_service.remove_background(image_url=image_url)
        
        # 保存素材记录
        metadata_dict = {"original_url": image_url, "bg_removed": True}
        material = Material(
            id=str(uuid.uuid4()),
            user_id="default_user",
            type="image",
            url=result["url"],
            name="nobg_image.png",
            metadata_json=json.dumps(metadata_dict)
        )
        session.add(material)
        await session.commit()
        
        return {
            "success": True,
            "data": {
                "id": material.id,
                "url": result["url"],
                "width": result["width"],
                "height": result["height"]
            },
            "message": "背景移除成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"背景移除失败: {str(e)}")


@router.get("")
async def list_materials(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    name: str = Query(None, description="按名称搜索（模糊匹配）"),
    session: AsyncSession = Depends(get_session),
):
    """获取素材列表
    
    Args:
        page: 页码（从1开始）
        page_size: 每页数量
        name: 按名称搜索（模糊匹配）
    """
    offset = (page - 1) * page_size
    
    # 构建查询
    query = select(Material).order_by(Material.created_at.desc())
    
    # 如果有名称搜索条件
    if name and name.strip():
        search_term = f"%{name.strip()}%"
        # 搜索 name 字段
        query = query.where(Material.name.ilike(search_term))
    
    # 执行查询
    query = query.offset(offset).limit(page_size)
    result = await session.execute(query)
    materials = result.scalars().all()
    
    # 转换为字典并解析 metadata_json
    items = []
    for m in materials:
        item = {
            "id": m.id,
            "user_id": m.user_id,
            "type": m.type,
            "url": m.url,
            "thumbnail_url": m.thumbnail_url,
            "name": m.name,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        # 解析 metadata_json
        if m.metadata_json:
            try:
                item["metadata"] = json.loads(m.metadata_json)
            except:
                item["metadata"] = {}
        else:
            item["metadata"] = {}
        items.append(item)
    
    return {"success": True, "data": {"items": items}, "message": "获取成功"}


@router.delete("/{material_id}")
async def delete_material(material_id: str, session: AsyncSession = Depends(get_session)):
    """删除素材"""
    result = await session.execute(select(Material).where(Material.id == material_id))
    material = result.scalar_one_or_none()
    if not material:
        raise HTTPException(status_code=404, detail="素材不存在")

    await session.delete(material)
    await session.commit()
    return {"success": True, "message": "删除成功"}
