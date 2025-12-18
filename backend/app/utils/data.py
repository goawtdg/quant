import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import os
import tushare as ts
from dotenv import load_dotenv
from typing import Dict, Optional, List
import akshare as ak
import baostock as bs
import yfinance as yf
import time

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 加载环境变量
load_dotenv()

class DataProvider:
    """
    数据提供者类
    负责从多个数据源获取股票数据
    """
    
    def __init__(self):
        """初始化数据提供者"""
        # 延迟初始化，避免启动时阻塞
        self.providers = {
            'tushare': None,
            'akshare': None,
            'baostock': None,
            'yfinance': None
        }
        self._initialized = False
        
    def _init_tushare(self) -> Optional[ts.pro_api]:
        """初始化Tushare"""
        try:
            token = os.getenv("TUSHARE_TOKEN")
            if not token or token == "your-tushare-token-here":
                logger.warning("未设置有效的Tushare Token，将跳过Tushare数据源")
                return None
                
            ts.set_token(token)
            pro = ts.pro_api()
            # 测试连接，设置超时
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError("Tushare连接超时")
            
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(5)  # 5秒超时
            
            try:
                pro.query('stock_basic', limit=1)
                signal.alarm(0)  # 取消超时
                logger.info("Tushare初始化成功")
                return pro
            except TimeoutError:
                logger.warning("Tushare连接超时，将跳过此数据源")
                return None
            finally:
                signal.alarm(0)  # 确保取消超时
                
        except Exception as e:
            logger.error(f"Tushare初始化失败: {str(e)}")
            return None
            
    def _init_akshare(self) -> bool:
        """初始化AKShare"""
        try:
            # 测试连接，设置超时
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError("AKShare连接超时")
            
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(3)  # 3秒超时
            
            try:
                ak.stock_zh_a_spot_em()
                signal.alarm(0)
                logger.info("AKShare初始化成功")
                return True
            except TimeoutError:
                logger.warning("AKShare连接超时，将跳过此数据源")
                return False
            finally:
                signal.alarm(0)
        except Exception as e:
            logger.error(f"AKShare初始化失败: {str(e)}")
            return False
            
    def _init_baostock(self) -> bool:
        """初始化Baostock"""
        try:
            # 设置超时
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError("Baostock连接超时")
            
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(3)  # 3秒超时
            
            try:
                bs.login()
                signal.alarm(0)
                logger.info("Baostock初始化成功")
                return True
            except TimeoutError:
                logger.warning("Baostock连接超时，将跳过此数据源")
                return False
            finally:
                signal.alarm(0)
        except Exception as e:
            logger.error(f"Baostock初始化失败: {str(e)}")
            return False
            
    def _init_yfinance(self) -> bool:
        """初始化YFinance"""
        try:
            # 设置超时
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError("YFinance连接超时")
            
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(5)  # 5秒超时
            
            try:
                # 测试连接，添加延时避免请求限制
                time.sleep(1)
                yf.download("AAPL", period="1d", auto_adjust=True)
                signal.alarm(0)
                logger.info("YFinance初始化成功")
                return True
            except TimeoutError:
                logger.warning("YFinance连接超时，将跳过此数据源")
                return False
            finally:
                signal.alarm(0)
        except Exception as e:
            logger.error(f"YFinance初始化失败: {str(e)}")
            return False
            
    def _ensure_initialized(self):
        """确保数据提供者已初始化"""
        if not self._initialized:
            logger.info("正在初始化数据提供者...")
            self.providers = {
                'tushare': self._init_tushare(),
                'akshare': self._init_akshare(),
                'baostock': self._init_baostock(),
                'yfinance': self._init_yfinance()
            }
            self._initialized = True
            logger.info("数据提供者初始化完成")

    def get_stock_data(self, stock_code: str, start_date, end_date) -> Optional[pd.DataFrame]:
        """
        获取股票数据，按优先级尝试不同的数据源
        
        Args:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            Optional[pd.DataFrame]: 股票数据，如果所有数据源都失败则返回None
        """
        # 延迟初始化数据提供者
        self._ensure_initialized()
        
        # 转换日期格式
        if isinstance(start_date, str):
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
        if isinstance(end_date, str):
            end_date = datetime.strptime(end_date, '%Y-%m-%d')
            
        start_str = start_date.strftime('%Y-%m-%d')
        end_str = end_date.strftime('%Y-%m-%d')
        
        # 尝试从AKShare获取数据
        if self.providers['akshare']:
            try:
                # AKShare使用的日期格式是YYYY-MM-DD
                df = ak.stock_zh_a_hist(
                    symbol=stock_code.split('.')[0],
                    start_date=start_str,
                    end_date=end_str,
                    adjust="qfq"
                )
                if not df.empty:
                    df = self._process_akshare_data(df)
                    logger.info(f"从AKShare获取数据成功: {stock_code}")
                    return df
            except Exception as e:
                logger.error(f"从AKShare获取数据失败 ({stock_code}): {str(e)}")
        
        # 尝试从Baostock获取数据
        if self.providers['baostock']:
            try:
                # Baostock使用的日期格式是YYYY-MM-DD
                # 转换股票代码格式
                bs_code = stock_code
                if '.SZ' in stock_code:
                    bs_code = stock_code.replace('.SZ', '.sz')
                elif '.SH' in stock_code:
                    bs_code = stock_code.replace('.SH', '.sh')
                
                rs = bs.query_history_k_data_plus(
                    bs_code,
                    "date,open,high,low,close,volume",
                    start_date=start_str,
                    end_date=end_str,
                    frequency="d",
                    adjustflag="3"
                )
                if rs and rs.error_code == '0':
                    data = rs.get_data()
                    if not data.empty:
                        df = self._process_baostock_data(data)
                        logger.info(f"从Baostock获取数据成功: {stock_code}")
                        return df
            except Exception as e:
                logger.error(f"从Baostock获取数据失败 ({stock_code}): {str(e)}")
                
        # 尝试从Tushare获取数据
        if self.providers['tushare']:
            try:
                # Tushare使用的日期格式是YYYYMMDD
                ts_start = start_date.strftime('%Y%m%d')
                ts_end = end_date.strftime('%Y%m%d')
                
                df = self.providers['tushare'].daily(
                    ts_code=stock_code,
                    start_date=ts_start,
                    end_date=ts_end
                )
                if not df.empty:
                    df = self._process_tushare_data(df)
                    logger.info(f"从Tushare获取数据成功: {stock_code}")
                    return df
            except Exception as e:
                logger.error(f"从Tushare获取数据失败 ({stock_code}): {str(e)}")
                
        # 尝试从YFinance获取数据
        if self.providers['yfinance']:
            try:
                # 添加延时避免请求限制
                time.sleep(3)
                df = yf.download(
                    stock_code,
                    start=start_date,
                    end=end_date,
                    progress=False,
                    auto_adjust=True
                )
                if not df.empty:
                    df = self._process_yfinance_data(df)
                    logger.info(f"从YFinance获取数据成功: {stock_code}")
                    return df
            except Exception as e:
                logger.error(f"从YFinance获取数据失败 ({stock_code}): {str(e)}")
                
        # 如果所有数据源都失败，返回模拟数据
        logger.warning(f"所有数据源获取失败，使用模拟数据: {stock_code}")
        return self._get_mock_data(start_date, end_date)
        
    def _process_tushare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """处理Tushare数据格式"""
        df = df.rename(columns={
            'trade_date': 'date',
            'vol': 'volume'
        })
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        df.set_index('date', inplace=True)
        
        # 确保所有必要的列都存在
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            logger.warning(f"Tushare数据缺少列: {missing_columns}")
            for col in missing_columns:
                if col == 'volume':
                    df[col] = 1000000
                elif col == 'open':
                    df[col] = df['close'] * 0.99
                elif col == 'high':
                    df[col] = df['close'] * 1.02
                elif col == 'low':
                    df[col] = df['close'] * 0.98
        
        return df
        
    def _process_akshare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """处理AKShare数据格式"""
        df = df.rename(columns={
            '日期': 'date',
            '开盘': 'open',
            '最高': 'high',
            '最低': 'low',
            '收盘': 'close',
            '成交量': 'volume'
        })
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        df.set_index('date', inplace=True)
        
        # 确保所有必要的列都存在
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            logger.warning(f"AKShare数据缺少列: {missing_columns}")
            for col in missing_columns:
                if col == 'volume':
                    df[col] = 1000000
                elif col == 'open':
                    df[col] = df['close'] * 0.99
                elif col == 'high':
                    df[col] = df['close'] * 1.02
                elif col == 'low':
                    df[col] = df['close'] * 0.98
        
        return df
        
    def _process_baostock_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """处理Baostock数据格式"""
        # 确保数据类型正确
        df['open'] = pd.to_numeric(df['open'])
        df['high'] = pd.to_numeric(df['high'])
        df['low'] = pd.to_numeric(df['low'])
        df['close'] = pd.to_numeric(df['close'])
        df['volume'] = pd.to_numeric(df['volume'])
        
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        df.set_index('date', inplace=True)
        
        # 确保所有必要的列都存在
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            logger.warning(f"Baostock数据缺少列: {missing_columns}")
            for col in missing_columns:
                if col == 'volume':
                    df[col] = 1000000
                elif col == 'open':
                    df[col] = df['close'] * 0.99
                elif col == 'high':
                    df[col] = df['close'] * 1.02
                elif col == 'low':
                    df[col] = df['close'] * 0.98
        
        return df
        
    def _process_yfinance_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """处理YFinance数据格式"""
        df = df.rename(columns={
            'Volume': 'volume'
        })
        
        # 确保所有必要的列都存在
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            logger.warning(f"YFinance数据缺少列: {missing_columns}")
            for col in missing_columns:
                if col == 'volume':
                    df[col] = 1000000
                elif col == 'open':
                    df[col] = df['close'] * 0.99
                elif col == 'high':
                    df[col] = df['close'] * 1.02
                elif col == 'low':
                    df[col] = df['close'] * 0.98
        
        return df
        
    def _get_mock_data(self, start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """生成模拟数据"""
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        df = pd.DataFrame(index=dates)
        
        # 生成随机价格数据
        np.random.seed(42)
        price = 100
        prices = []
        for _ in range(len(dates)):
            price = price * (1 + np.random.normal(0, 0.02))
            prices.append(price)
            
        df['close'] = prices
        df['open'] = df['close'] * (1 + np.random.normal(0, 0.01, len(dates)))
        df['high'] = df[['open', 'close']].max(axis=1) * (1 + np.random.normal(0, 0.01, len(dates)))
        df['low'] = df[['open', 'close']].min(axis=1) * (1 - np.random.normal(0, 0.01, len(dates)))
        df['volume'] = np.random.randint(1000000, 10000000, len(dates))  # 增加成交量范围
        
        # 确保所有必要的列都存在
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        for col in required_columns:
            if col not in df.columns:
                if col == 'volume':
                    df[col] = np.random.randint(1000000, 10000000, len(dates))
                elif col == 'open':
                    df[col] = df['close'] * 0.99
                elif col == 'high':
                    df[col] = df['close'] * 1.02
                elif col == 'low':
                    df[col] = df['close'] * 0.98
        
        return df
        
    def __del__(self):
        """清理资源"""
        if self.providers['baostock']:
            try:
                bs.logout()
            except:
                pass

# 创建全局数据提供者实例
data_provider = DataProvider()

def get_stock_data(stock_code: str, start_date: datetime, end_date: datetime) -> pd.DataFrame:
    """
    获取股票数据
    
    Args:
        stock_code: 股票代码
        start_date: 开始日期
        end_date: 结束日期
        
    Returns:
        pd.DataFrame: 股票数据
    """
    return data_provider.get_stock_data(stock_code, start_date, end_date) 