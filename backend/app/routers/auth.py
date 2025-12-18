from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Any
from jose import JWTError, jwt
import logging

from ..core.security import verify_password, create_access_token
from ..core.config import settings
from ..database import get_db
from ..models.user import User
from ..schemas.token import Token
from ..schemas.user import User as UserSchema

# 配置日志
logger = logging.getLogger(__name__)

router = APIRouter()

# 统一tokenUrl为实际登录接口
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

async def get_current_user(db: Session = Depends(get_db), token: str = Depends(oauth2_scheme)) -> User:
    """
    获取当前用户，添加详细日志
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效的认证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    if not token:
        logger.error("未提供token")
        raise credentials_exception
        
    logger.info(f"收到token: {token[:20]}...")  # 只记录前20个字符
    try:
        # 解码JWT token
        payload = jwt.decode(
            token, 
            settings.SECRET_KEY, 
            algorithms=[settings.ALGORITHM]
        )
        logger.info(f"token payload: {payload}")
        user_id: str = payload.get("sub")
        exp = payload.get("exp")
        logger.info(f"user_id: {user_id}, exp: {exp}, 当前时间: {datetime.utcnow().timestamp()}")
        if user_id is None:
            logger.error("token中未找到sub字段")
            raise credentials_exception
        # 验证token是否过期
        if exp is None or datetime.utcnow().timestamp() > exp:
            logger.error("token已过期或exp字段缺失")
            raise credentials_exception
    except JWTError as e:
        logger.error(f"JWT解码失败: {e}")
        raise credentials_exception
    except Exception as e:
        logger.error(f"token验证过程中发生未知错误: {e}")
        raise credentials_exception
        
    try:
        user = db.query(User).filter(User.id == int(user_id)).first()
        if user is None:
            logger.error(f"数据库未找到用户: {user_id}")
            raise credentials_exception
        logger.info(f"用户认证通过: {user.username} (id={user.id})")
        return user
    except Exception as e:
        logger.error(f"数据库查询用户时发生错误: {e}")
        raise credentials_exception

async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """
    获取当前激活的用户
    """
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="用户未激活")
    
    return current_user

@router.post("/login", response_model=Token)
async def login_access_token(
    db: Session = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends()
) -> Any:
    """
    OAuth2 登录获取访问令牌
    """
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        user.id, expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer"
    }

@router.post("/test-token", response_model=UserSchema)
async def test_token(current_user: User = Depends(get_current_active_user)) -> Any:
    """
    测试访问令牌是否有效
    """
    return current_user 