import os
from typing import Optional, Dict, Any
try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings
from pydantic import field_validator
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Settings(BaseSettings):
    """应用配置设置"""
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "量化交易模拟平台"
    DESCRIPTION: str = "A股量化交易模拟平台API"
    VERSION: str = "1.0.0"
    
    # 数据库配置
    MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "password")
    MYSQL_HOST: str = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT: str = os.getenv("MYSQL_PORT", "3306")
    MYSQL_DB: str = os.getenv("MYSQL_DB", "quant_trading")
    SQLALCHEMY_DATABASE_URI: Optional[str] = None

    @field_validator("SQLALCHEMY_DATABASE_URI", mode="before")
    @classmethod
    def assemble_db_connection(cls, v: Optional[str], info) -> str:
        if isinstance(v, str):
            return v
        
        values = info.data
        return f"mysql+pymysql://{values.get('MYSQL_USER')}:{values.get('MYSQL_PASSWORD')}@{values.get('MYSQL_HOST')}:{values.get('MYSQL_PORT')}/{values.get('MYSQL_DB')}"
    
    # JWT认证配置
    SECRET_KEY: str = os.getenv("SECRET_KEY", "3fcb922c4a25b9969cf1e908e94c5c92fbed35c0c4bc60a2b45d827f4cb6c5c7")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))  # 24小时
    
    # CORS配置
    BACKEND_CORS_ORIGINS: list = ["*"]
    
    # Tushare API
    TUSHARE_TOKEN: str = os.getenv("TUSHARE_TOKEN", "")
    
    model_config = {
        "case_sensitive": True
    }

# 创建全局设置对象
settings = Settings() 