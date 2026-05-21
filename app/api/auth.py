"""用户认证接口"""
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr, Field
from app.database import get_session
from app.services.auth_service import auth_service
from app.models.user import User

router = APIRouter()
security = HTTPBearer()


# ===== Schemas =====
class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=20)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=50)
    nickname: str | None = None


class UserLogin(BaseModel):
    username: str  # 用户名或邮箱
    password: str


class UserUpdate(BaseModel):
    nickname: str | None = None
    avatar_url: str | None = None
    bio: str | None = None


class ChangePassword(BaseModel):
    old_password: str
    new_password: str = Field(..., min_length=6, max_length=50)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict


# ===== Dependencies =====
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_session),
) -> User:
    """从 Token 获取当前用户"""
    token = credentials.credentials
    payload = auth_service.verify_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的认证凭证",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_id = payload.get("sub")
    user = await auth_service.get_user_by_id(user_id, session)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user


# ===== Routes =====
@router.post("/register", response_model=TokenResponse)
async def register(
    request: UserRegister,
    session: AsyncSession = Depends(get_session),
):
    """用户注册"""
    # 检查用户名是否已存在
    existing = await auth_service.get_user_by_username(request.username, session)
    if existing:
        raise HTTPException(status_code=400, detail="用户名已存在")
    
    # 检查邮箱是否已存在
    existing = await auth_service.get_user_by_email(request.email, session)
    if existing:
        raise HTTPException(status_code=400, detail="邮箱已被注册")
    
    # 创建用户
    user = await auth_service.create_user(
        username=request.username,
        email=request.email,
        password=request.password,
        nickname=request.nickname,
        session=session,
    )
    
    # 生成 Token
    token = auth_service.create_access_token(user.id)
    
    return TokenResponse(
        access_token=token,
        expires_in=72 * 3600,  # 72 小时
        user={
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "nickname": user.nickname,
            "avatar_url": user.avatar_url,
        }
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    request: UserLogin,
    session: AsyncSession = Depends(get_session),
):
    """用户登录"""
    user = await auth_service.authenticate_user(
        username=request.username,
        password=request.password,
        session=session,
    )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )
    
    # 生成 Token
    token = auth_service.create_access_token(user.id)
    
    return TokenResponse(
        access_token=token,
        expires_in=72 * 3600,
        user={
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "nickname": user.nickname,
            "avatar_url": user.avatar_url,
        }
    )


@router.get("/me")
async def get_profile(
    current_user: User = Depends(get_current_user),
):
    """获取当前用户信息"""
    return {
        "success": True,
        "data": {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "nickname": current_user.nickname,
            "avatar_url": current_user.avatar_url,
            "bio": current_user.bio,
            "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        },
        "message": "获取成功"
    }


@router.put("/me")
async def update_profile(
    request: UserUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """更新用户资料"""
    user = await auth_service.update_user_profile(
        user_id=current_user.id,
        updates=request.model_dump(exclude_none=True),
        session=session,
    )
    
    return {
        "success": True,
        "data": {
            "id": user.id,
            "username": user.username,
            "nickname": user.nickname,
            "avatar_url": user.avatar_url,
            "bio": user.bio,
        },
        "message": "更新成功"
    }


@router.post("/change-password")
async def change_password(
    request: ChangePassword,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """修改密码"""
    success = await auth_service.change_password(
        user_id=current_user.id,
        old_password=request.old_password,
        new_password=request.new_password,
        session=session,
    )
    
    if not success:
        raise HTTPException(status_code=400, detail="原密码错误")
    
    return {"success": True, "message": "密码修改成功"}


@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user),
):
    """登出（客户端删除 Token 即可）"""
    return {"success": True, "message": "登出成功"}
