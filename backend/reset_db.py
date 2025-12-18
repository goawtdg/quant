#!/usr/bin/env python3
"""
数据库重置脚本
自动删除所有表并重新创建，字段与最新ORM模型一致。
"""
import sys
import logging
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


def reset_database():
    """
    自动重置数据库 - 删除所有表并重新创建
    """
    try:
        from app.database import engine, Base, init_db
        logger.info("正在删除所有表...")
        Base.metadata.drop_all(bind=engine)
        logger.info("所有表已删除")
        logger.info("正在重建所有表...")
        init_db()
        logger.info("数据库重置完成，所有表结构与ORM模型一致！")
    except ImportError as e:
        logger.error(f"导入模块失败: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"重置数据库失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    reset_database() 