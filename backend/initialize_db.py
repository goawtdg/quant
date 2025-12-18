#!/usr/bin/env python3
"""
数据库初始化脚本
自动删除所有表并重建，字段与模型一致。
"""
import os
import sys
import logging
import pymysql
from dotenv import load_dotenv
from pathlib import Path

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

# 添加项目根目录到 sys.path
ROOT_DIR = Path(__file__).resolve().parent
sys.path.append(str(ROOT_DIR))

# 加载环境变量
load_dotenv()

# MySQL配置
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "root")
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_DB = os.getenv("MYSQL_DB", "quant_trading")

def create_database():
    """创建MySQL数据库"""
    try:
        # 连接MySQL服务器
        connection = pymysql.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            port=MYSQL_PORT
        )
        
        cursor = connection.cursor()
        
        # 检查数据库是否存在，如果不存在则创建
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {MYSQL_DB} DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        
        logger.info(f"数据库 '{MYSQL_DB}' 已成功创建或已存在")
        
        # 关闭连接
        cursor.close()
        connection.close()
        
        return True
    except Exception as e:
        logger.error(f"创建数据库时出错: {e}")
        return False

def main():
    """
    主函数，自动删除所有表并重建，字段与模型一致
    """
    try:
        # 1. 创建数据库
        logger.info("开始创建数据库...")
        if not create_database():
            logger.error("创建数据库失败")
            sys.exit(1)

        # 2. 删除所有表
        logger.info("正在删除所有表...")
        from app.database import engine, Base
        Base.metadata.drop_all(bind=engine)
        logger.info("所有表已删除")

        # 3. 初始化表结构
        logger.info("正在重建所有表...")
        from app.database import init_db
        init_db()
        logger.info("表结构初始化完成，所有字段与模型一致！")

        # 4. 提示用户成功消息
        logger.info("数据库初始化成功！你现在可以运行应用程序了。")
    except ImportError as e:
        logger.error(f"导入模块失败: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"数据库初始化失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main() 