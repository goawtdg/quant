"""
数据服务层
处理数据相关的业务逻辑
"""
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
import redis
import json

from ..models.stock import Stock, StockPrice
from ..utils.data import get_stock_data
from ..core.config import settings

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 初始化Redis客户端
redis_client = redis.Redis(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    db=settings.REDIS_DB,
    decode_responses=True
)

class DataService:
    """数据服务类"""
    
    def __init__(self, db: Session):
        """
        初始化数据服务
        
        Args:
            db: 数据库会话
        """
        self.db = db
    
    def get_stock_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        获取股票数据
        
        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            pd.DataFrame: 股票数据
        """
        try:
            logger.info(f"开始获取股票数据: {symbol}, {start_date} - {end_date}")
            
            # 尝试从缓存获取数据
            cache_key = f"stock_data:{symbol}:{start_date}:{end_date}"
            cached_data = redis_client.get(cache_key)
            
            if cached_data:
                logger.info(f"从缓存获取股票数据: {symbol}")
                return pd.read_json(cached_data)
            
            # 获取数据
            data = get_stock_data(symbol, start_date, end_date)
            
            if data.empty:
                logger.warning(f"获取股票数据失败: {symbol}")
                raise ValueError(f"获取股票数据失败: {symbol}")
            
            # 缓存数据
            redis_client.setex(
                cache_key,
                timedelta(hours=1),
                data.to_json()
            )
            
            logger.info(f"成功获取股票数据: {symbol}")
            return data
            
        except Exception as e:
            logger.error(f"获取股票数据失败: {str(e)}")
            raise ValueError(f"获取股票数据失败: {str(e)}")
    
    def get_stock_list(self) -> List[Dict[str, Any]]:
        """
        获取股票列表
        
        Returns:
            List[Dict[str, Any]]: 股票列表
        """
        try:
            logger.info("开始获取股票列表")
            
            # 尝试从缓存获取数据
            cache_key = "stock_list"
            cached_data = redis_client.get(cache_key)
            
            if cached_data:
                logger.info("从缓存获取股票列表")
                return json.loads(cached_data)
            
            # 获取数据
            stocks = get_stock_list()
            
            if not stocks:
                logger.warning("获取股票列表失败")
                raise ValueError("获取股票列表失败")
            
            # 缓存数据
            redis_client.setex(
                cache_key,
                timedelta(hours=24),
                json.dumps(stocks)
            )
            
            logger.info(f"成功获取股票列表: {len(stocks)}只股票")
            return stocks
            
        except Exception as e:
            logger.error(f"获取股票列表失败: {str(e)}")
            raise ValueError(f"获取股票列表失败: {str(e)}")
    
    def get_stock_info(self, symbol: str) -> Dict[str, Any]:
        """
        获取股票基本信息
        
        Args:
            symbol: 股票代码
            
        Returns:
            Dict[str, Any]: 股票基本信息
        """
        try:
            logger.info(f"开始获取股票基本信息: {symbol}")
            
            # 尝试从缓存获取数据
            cache_key = f"stock_info:{symbol}"
            cached_data = redis_client.get(cache_key)
            
            if cached_data:
                logger.info(f"从缓存获取股票基本信息: {symbol}")
                return json.loads(cached_data)
            
            # 获取数据
            info = get_stock_info(symbol)
            
            if not info:
                logger.warning(f"获取股票基本信息失败: {symbol}")
                raise ValueError(f"获取股票基本信息失败: {symbol}")
            
            # 缓存数据
            redis_client.setex(
                cache_key,
                timedelta(hours=24),
                json.dumps(info)
            )
            
            logger.info(f"成功获取股票基本信息: {symbol}")
            return info
            
        except Exception as e:
            logger.error(f"获取股票基本信息失败: {str(e)}")
            raise ValueError(f"获取股票基本信息失败: {str(e)}")
    
    def get_stock_realtime(self, symbol: str) -> Dict[str, Any]:
        """
        获取股票实时行情
        
        Args:
            symbol: 股票代码
            
        Returns:
            Dict[str, Any]: 实时行情数据
        """
        try:
            logger.info(f"开始获取股票实时行情: {symbol}")
            
            # 尝试从缓存获取数据
            cache_key = f"stock_realtime:{symbol}"
            cached_data = redis_client.get(cache_key)
            
            if cached_data:
                logger.info(f"从缓存获取股票实时行情: {symbol}")
                return json.loads(cached_data)
            
            # 获取数据
            data = get_stock_data(symbol, datetime.now().strftime("%Y-%m-%d"), datetime.now().strftime("%Y-%m-%d"))
            
            if data.empty:
                logger.warning(f"获取股票实时行情失败: {symbol}")
                raise ValueError(f"获取股票实时行情失败: {symbol}")
            
            # 处理数据
            latest = data.iloc[-1].to_dict()
            realtime = {
                "symbol": symbol,
                "price": latest["close"],
                "change": latest["close"] - latest["open"],
                "change_percent": (latest["close"] - latest["open"]) / latest["open"] * 100,
                "volume": latest["volume"],
                "amount": latest["amount"],
                "timestamp": latest.name.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            # 缓存数据
            redis_client.setex(
                cache_key,
                timedelta(minutes=1),
                json.dumps(realtime)
            )
            
            logger.info(f"成功获取股票实时行情: {symbol}")
            return realtime
            
        except Exception as e:
            logger.error(f"获取股票实时行情失败: {str(e)}")
            raise ValueError(f"获取股票实时行情失败: {str(e)}")
    
    def get_stock_history(self, symbol: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        获取股票历史行情
        
        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            List[Dict[str, Any]]: 历史行情数据
        """
        try:
            logger.info(f"开始获取股票历史行情: {symbol}, {start_date} - {end_date}")
            
            # 尝试从缓存获取数据
            cache_key = f"stock_history:{symbol}:{start_date}:{end_date}"
            cached_data = redis_client.get(cache_key)
            
            if cached_data:
                logger.info(f"从缓存获取股票历史行情: {symbol}")
                return json.loads(cached_data)
            
            # 获取数据
            data = get_stock_data(symbol, start_date, end_date)
            
            if data.empty:
                logger.warning(f"获取股票历史行情失败: {symbol}")
                raise ValueError(f"获取股票历史行情失败: {symbol}")
            
            # 处理数据
            history = []
            for _, row in data.iterrows():
                history.append({
                    "symbol": symbol,
                    "date": row.name.strftime("%Y-%m-%d"),
                    "open": row["open"],
                    "high": row["high"],
                    "low": row["low"],
                    "close": row["close"],
                    "volume": row["volume"],
                    "amount": row["amount"]
                })
            
            # 缓存数据
            redis_client.setex(
                cache_key,
                timedelta(hours=1),
                json.dumps(history)
            )
            
            logger.info(f"成功获取股票历史行情: {symbol}, {len(history)}条记录")
            return history
            
        except Exception as e:
            logger.error(f"获取股票历史行情失败: {str(e)}")
            raise ValueError(f"获取股票历史行情失败: {str(e)}")
    
    def update_stock_data(self, symbol: str) -> None:
        """
        更新股票数据
        
        Args:
            symbol: 股票代码
        """
        try:
            logger.info(f"开始更新股票数据: {symbol}")
            
            # 获取最新数据
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
            data = get_stock_data(symbol, start_date, end_date)
            
            if data.empty:
                logger.warning(f"获取股票数据失败: {symbol}")
                raise ValueError(f"获取股票数据失败: {symbol}")
            
            # 更新数据库
            for _, row in data.iterrows():
                price = StockPrice(
                    symbol=symbol,
                    date=row.name,
                    open=row["open"],
                    high=row["high"],
                    low=row["low"],
                    close=row["close"],
                    volume=row["volume"],
                    amount=row["amount"]
                )
                self.db.merge(price)
            
            self.db.commit()
            
            # 清除缓存
            redis_client.delete(f"stock_data:{symbol}:*")
            redis_client.delete(f"stock_realtime:{symbol}")
            redis_client.delete(f"stock_history:{symbol}:*")
            
            logger.info(f"成功更新股票数据: {symbol}")
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"更新股票数据失败: {str(e)}")
            raise ValueError(f"更新股票数据失败: {str(e)}")
        except Exception as e:
            logger.error(f"更新股票数据时发生未知错误: {str(e)}")
            raise ValueError(f"更新股票数据时发生未知错误: {str(e)}")
    
    def update_all_stock_data(self) -> None:
        """
        更新所有股票数据
        """
        try:
            logger.info("开始更新所有股票数据")
            
            # 获取股票列表
            stocks = self.get_stock_list()
            
            # 更新每只股票的数据
            for stock in stocks:
                try:
                    self.update_stock_data(stock["symbol"])
                except Exception as e:
                    logger.error(f"更新股票数据失败: {stock['symbol']}, {str(e)}")
                    continue
            
            logger.info("成功更新所有股票数据")
            
        except Exception as e:
            logger.error(f"更新所有股票数据失败: {str(e)}")
            raise ValueError(f"更新所有股票数据失败: {str(e)}")
    
    def clear_cache(self, pattern: str = "*") -> None:
        """
        清除缓存
        
        Args:
            pattern: 缓存键模式
        """
        try:
            logger.info(f"开始清除缓存: {pattern}")
            
            # 获取匹配的键
            keys = redis_client.keys(pattern)
            
            if keys:
                # 删除键
                redis_client.delete(*keys)
                logger.info(f"成功清除缓存: {len(keys)}个键")
            else:
                logger.info("没有找到匹配的缓存键")
            
        except Exception as e:
            logger.error(f"清除缓存失败: {str(e)}")
            raise ValueError(f"清除缓存失败: {str(e)}") 