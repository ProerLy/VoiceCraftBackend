"""用户认证服务"""
import uuid
from datetime import datetime, timedelta
from typing import Optional
from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User
from app.config import settings


# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """用户认证服务"""

    def create_access_token(
        self, 
        user_id: str, 
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """创建 JWT Token"""
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRATION_HOURS)
        
        to_encode = {
            "sub": user_id,
            "exp": expire,
            "iat": datetime.utcnow(),
        }
        encoded_jwt = jwt.encode(
            to_encode, 
            settings.JWT_SECRET, 
            algorithm=settings.JWT_ALGORITHM
        )
        return encoded_jwt

    def verify_token(self, token: str) -> Optional[dict]:
        """验证 JWT Token"""
        try:
            payload = jwt.decode(
                token, 
                settings.JWT_SECRET, 
                algorithms=[settings.JWT_ALGORITHM]
            )
            return payload
        except JWTError:
            return None

    def hash_password(self, password: str) -> str:
        """加密密码"""
        return pwd_context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """验证密码"""
        return pwd_context.verify(plain_password, hashed_password)

    async def get_user_by_id(
        self, 
        user_id: str, 
        session: AsyncSession
    ) -> Optional[User]:
        """根据 ID 获取用户"""
        result = await session.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_user_by_email(
        self, 
        email: str, 
        session: AsyncSession
    ) -> Optional[User]:
        """根据邮箱获取用户"""
        result = await session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_user_by_username(
        self, 
        username: str, 
        session: AsyncSession
    ) -> Optional[User]:
        """根据用户名获取用户"""
        result = await session.execute(
            select(User).where(User.username == username)
        )
        return result.scalar_one_or_none()

    async def create_user(
        self,
        username: str,
        email: str,
        password: str,
        session: AsyncSession,
        nickname: Optional[str] = None,
    ) -> User:
        """创建用户"""
        user_id = str(uuid.uuid4())
        hashed_password = self.hash_password(password)
        
        user = User(
            id=user_id,
            username=username,
            email=email,
            password_hash=hashed_password,
            nickname=nickname or username,
            created_at=datetime.now(),
        )
        
        session.add(user)
        await session.commit()
        await session.refresh(user)
        
        return user

    async def authenticate_user(
        self,
        username: str,
        password: str,
        session: AsyncSession,
    ) -> Optional[User]:
        """验证用户登录"""
        # 支持用户名或邮箱登录
        user = await self.get_user_by_username(username, session)
        if not user:
            user = await self.get_user_by_email(username, session)
        
        if not user:
            return None
        
        if not self.verify_password(password, user.password_hash):
            return None
        
        return user

    async def update_user_profile(
        self,
        user_id: str,
        updates: dict,
        session: AsyncSession,
    ) -> Optional[User]:
        """更新用户资料"""
        user = await self.get_user_by_id(user_id, session)
        if not user:
            return None
        
        # 允许更新的字段
        allowed_fields = ["nickname", "avatar_url", "bio"]
        for field, value in updates.items():
            if field in allowed_fields and hasattr(user, field):
                setattr(user, field, value)
        
        user.updated_at = datetime.now()
        await session.commit()
        await session.refresh(user)
        
        return user

    async def change_password(
        self,
        user_id: str,
        old_password: str,
        new_password: str,
        session: AsyncSession,
    ) -> bool:
        """修改密码"""
        user = await self.get_user_by_id(user_id, session)
        if not user:
            return False
        
        if not self.verify_password(old_password, user.password_hash):
            return False
        
        user.password_hash = self.hash_password(new_password)
        user.updated_at = datetime.now()
        await session.commit()
        
        return True


auth_service = AuthService()
