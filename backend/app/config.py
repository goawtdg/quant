from pydantic_settings import BaseSettings
from typing import Optional, List

class Settings(BaseSettings):
    # 项目配置
    PROJECT_NAME: str = "量化交易系统"
    DESCRIPTION: str = "基于Python的量化交易系统"
    VERSION: str = "1.0.0"
    
    # API配置
    API_V1_STR: str = "/api/v1"
    
    # MySQL数据库配置
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = "root"
    MYSQL_HOST: str = "localhost"
    MYSQL_PORT: str = "3306"
    MYSQL_DB: str = "quant_trading"
    
    # 数据库URL配置
    @property
    def DATABASE_URL(self) -> str:
        return f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DB}"
    
    # JWT配置
    SECRET_KEY: str = "your-secret-key-here-change-in-production"  # 生产环境必须修改
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24小时
    
    # 跨域配置
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000"]
    
    # 数据服务配置
    DATA_SERVICE_URL: Optional[str] = None
    
    # Tushare配置
    TUSHARE_TOKEN: str = ""  # 请在.env文件中配置
    
    # 回测配置
    DEFAULT_COMMISSION_RATE: float = 0.0003
    DEFAULT_SLIPPAGE: float = 0.0001
    DEFAULT_BENCHMARK: str = "000300.SH"
    
    # AI配置
    LOCAL_AI_ENABLED: str = "true"
    AI_SERVICE_TYPE: str = "openai"
    OPENAI_API_URL: str = "http://localhost:1234/v1/chat/completions"
    OPENAI_API_KEY: str = "sk-1234567890abcdef"
    OPENAI_MODEL: str = "qwen2.5-coder-14b-instruct"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings() 