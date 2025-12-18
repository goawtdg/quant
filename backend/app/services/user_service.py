"""
用户服务层
处理用户相关的业务逻辑
"""
import logging
from typing import Optional, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status

from ..models.user import User
from ..schemas.user import UserCreate, UserUpdate
from ..core.config import settings

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class UserService:
    """用户服务类"""
    
    def __init__(self, db: Session):
        """
        初始化用户服务
        
        Args:
            db: 数据库会话
        """
        self.db = db
    
    def create_user(self, user: UserCreate) -> User:
        """
        创建新用户
        
        Args:
            user: 用户创建数据
            
        Returns:
            User: 创建的用户
        """
        try:
            logger.info(f"开始创建用户: {user.username}")
            
            # 检查用户名是否已存在
            if self.get_user_by_username(user.username):
                logger.warning(f"用户名已存在: {user.username}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="用户名已存在"
                )
            
            # 检查邮箱是否已存在
            if self.get_user_by_email(user.email):
                logger.warning(f"邮箱已存在: {user.email}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="邮箱已存在"
                )
            
            # 创建用户
            hashed_password = pwd_context.hash(user.password)
            db_user = User(
                username=user.username,
                email=user.email,
                hashed_password=hashed_password,
                full_name=user.full_name,
                is_active=True
            )
            
            # 保存到数据库
            self.db.add(db_user)
            self.db.commit()
            self.db.refresh(db_user)
            
            logger.info(f"用户创建成功: {db_user.id}")
            return db_user
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"创建用户失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="创建用户失败"
            )
        except Exception as e:
            logger.error(f"创建用户时发生未知错误: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="创建用户时发生未知错误"
            )
    
    def get_user(self, user_id: int) -> Optional[User]:
        """
        获取用户详情
        
        Args:
            user_id: 用户ID
            
        Returns:
            Optional[User]: 用户对象，如果不存在则返回None
        """
        try:
            logger.info(f"开始获取用户: {user_id}")
            
            # 查询用户
            user = self.db.query(User).filter(User.id == user_id).first()
            
            if not user:
                logger.warning(f"用户不存在: {user_id}")
                return None
            
            logger.info(f"成功获取用户: {user_id}")
            return user
            
        except SQLAlchemyError as e:
            logger.error(f"获取用户失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="获取用户失败"
            )
        except Exception as e:
            logger.error(f"获取用户时发生未知错误: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="获取用户时发生未知错误"
            )
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """
        通过用户名获取用户
        
        Args:
            username: 用户名
            
        Returns:
            Optional[User]: 用户对象，如果不存在则返回None
        """
        try:
            logger.info(f"开始通过用户名获取用户: {username}")
            
            # 查询用户
            user = self.db.query(User).filter(User.username == username).first()
            
            if not user:
                logger.warning(f"用户不存在: {username}")
                return None
            
            logger.info(f"成功获取用户: {username}")
            return user
            
        except SQLAlchemyError as e:
            logger.error(f"获取用户失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="获取用户失败"
            )
        except Exception as e:
            logger.error(f"获取用户时发生未知错误: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="获取用户时发生未知错误"
            )
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """
        通过邮箱获取用户
        
        Args:
            email: 邮箱
            
        Returns:
            Optional[User]: 用户对象，如果不存在则返回None
        """
        try:
            logger.info(f"开始通过邮箱获取用户: {email}")
            
            # 查询用户
            user = self.db.query(User).filter(User.email == email).first()
            
            if not user:
                logger.warning(f"用户不存在: {email}")
                return None
            
            logger.info(f"成功获取用户: {email}")
            return user
            
        except SQLAlchemyError as e:
            logger.error(f"获取用户失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="获取用户失败"
            )
        except Exception as e:
            logger.error(f"获取用户时发生未知错误: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="获取用户时发生未知错误"
            )
    
    def update_user(self, user_id: int, user: UserUpdate) -> User:
        """
        更新用户
        
        Args:
            user_id: 用户ID
            user: 用户更新数据
            
        Returns:
            User: 更新后的用户
        """
        try:
            logger.info(f"开始更新用户: {user_id}")
            
            # 获取用户
            db_user = self.get_user(user_id)
            if not db_user:
                logger.warning(f"用户不存在: {user_id}")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="用户不存在"
                )
            
            # 更新字段
            update_data = user.dict(exclude_unset=True)
            if "password" in update_data:
                update_data["hashed_password"] = pwd_context.hash(update_data.pop("password"))
            
            for field, value in update_data.items():
                setattr(db_user, field, value)
            
            # 保存到数据库
            self.db.commit()
            self.db.refresh(db_user)
            
            logger.info(f"用户更新成功: {user_id}")
            return db_user
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"更新用户失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="更新用户失败"
            )
        except Exception as e:
            logger.error(f"更新用户时发生未知错误: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="更新用户时发生未知错误"
            )
    
    def delete_user(self, user_id: int) -> None:
        """
        删除用户
        
        Args:
            user_id: 用户ID
        """
        try:
            logger.info(f"开始删除用户: {user_id}")
            
            # 获取用户
            db_user = self.get_user(user_id)
            if not db_user:
                logger.warning(f"用户不存在: {user_id}")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="用户不存在"
                )
            
            # 删除用户
            self.db.delete(db_user)
            self.db.commit()
            
            logger.info(f"用户删除成功: {user_id}")
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"删除用户失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="删除用户失败"
            )
        except Exception as e:
            logger.error(f"删除用户时发生未知错误: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="删除用户时发生未知错误"
            )
    
    def list_users(self, skip: int = 0, limit: int = 100) -> List[User]:
        """
        获取用户列表
        
        Args:
            skip: 跳过数量
            limit: 限制数量
            
        Returns:
            List[User]: 用户列表
        """
        try:
            logger.info(f"开始获取用户列表: skip={skip}, limit={limit}")
            
            # 查询用户列表
            users = self.db.query(User).offset(skip).limit(limit).all()
            
            logger.info(f"成功获取用户列表: {len(users)}条记录")
            return users
            
        except SQLAlchemyError as e:
            logger.error(f"获取用户列表失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="获取用户列表失败"
            )
        except Exception as e:
            logger.error(f"获取用户列表时发生未知错误: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="获取用户列表时发生未知错误"
            )
    
    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """
        验证用户
        
        Args:
            username: 用户名
            password: 密码
            
        Returns:
            Optional[User]: 用户对象，如果验证失败则返回None
        """
        try:
            logger.info(f"开始验证用户: {username}")
            
            # 获取用户
            user = self.get_user_by_username(username)
            if not user:
                logger.warning(f"用户不存在: {username}")
                return None
            
            # 验证密码
            if not pwd_context.verify(password, user.hashed_password):
                logger.warning(f"密码错误: {username}")
                return None
            
            logger.info(f"用户验证成功: {username}")
            return user
            
        except SQLAlchemyError as e:
            logger.error(f"验证用户失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="验证用户失败"
            )
        except Exception as e:
            logger.error(f"验证用户时发生未知错误: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="验证用户时发生未知错误"
            )
    
    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """
        创建访问令牌
        
        Args:
            data: 令牌数据
            expires_delta: 过期时间
            
        Returns:
            str: 访问令牌
        """
        try:
            logger.info("开始创建访问令牌")
            
            # 准备令牌数据
            to_encode = data.copy()
            if expires_delta:
                expire = datetime.utcnow() + expires_delta
            else:
                expire = datetime.utcnow() + timedelta(minutes=15)
            to_encode.update({"exp": expire})
            
            # 创建令牌
            encoded_jwt = jwt.encode(
                to_encode,
                settings.SECRET_KEY,
                algorithm=settings.ALGORITHM
            )
            
            logger.info("访问令牌创建成功")
            return encoded_jwt
            
        except Exception as e:
            logger.error(f"创建访问令牌失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="创建访问令牌失败"
            )
    
    def verify_token(self, token: str) -> dict:
        """
        验证令牌
        
        Args:
            token: 访问令牌
            
        Returns:
            dict: 令牌数据
        """
        try:
            logger.info("开始验证令牌")
            
            # 验证令牌
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=[settings.ALGORITHM]
            )
            
            logger.info("令牌验证成功")
            return payload
            
        except JWTError as e:
            logger.error(f"令牌验证失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="令牌验证失败",
                headers={"WWW-Authenticate": "Bearer"}
            )
        except Exception as e:
            logger.error(f"验证令牌时发生未知错误: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="验证令牌时发生未知错误"
            ) 