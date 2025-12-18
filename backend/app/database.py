from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv
import logging
from sqlalchemy.exc import SQLAlchemyError

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 加载环境变量
load_dotenv()

# 从环境变量获取数据库配置
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "root")
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
MYSQL_DB = os.getenv("MYSQL_DB", "quant_trading")

SQLALCHEMY_DATABASE_URL = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"

try:
    # 添加连接池配置和断线重连机制
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        pool_recycle=3600,  # 自动回收连接的时间(秒)
        pool_pre_ping=True,  # 在每次使用前ping连接，确保连接有效
        pool_size=5,        # 连接池大小
        max_overflow=10,    # 连接池溢出的最大连接数
        pool_timeout=30,    # 连接池获取连接的超时时间
        echo=False          # 是否打印SQL语句
    )
    
    # 测试数据库连接
    with engine.connect() as conn:
        logger.info("数据库连接成功")
except SQLAlchemyError as e:
    logger.error(f"数据库连接失败: {str(e)}")
    raise

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    except SQLAlchemyError as e:
        logger.error(f"数据库会话错误: {str(e)}")
        db.rollback()
        raise
    finally:
        db.close()

def init_db():
    try:
        # 导入所有模型，确保它们被正确注册到Base.metadata中
        from app.models.user import User
        from app.models.stock import Stock, StockPrice
        from app.models.strategy import Strategy, BacktestRecord, TradeRecord
        from app.models.portfolio import Portfolio, Position, Trade
        
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        logger.info("所有数据库表已成功创建")
    except SQLAlchemyError as e:
        logger.error(f"初始化数据库失败: {str(e)}")
        raise 