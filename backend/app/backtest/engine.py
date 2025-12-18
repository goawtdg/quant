"""
回测引擎模块
"""
import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime
import matplotlib.pyplot as plt
import mplfinance as mpf
from sqlalchemy.orm import Session
from ..core.alpha101_templates import ALPHA_TEMPLATES, REQUIRED_IMPORTS
from ..models.strategy import BacktestRecord, TradeRecord
from ..models.stock import Stock, StockPrice
from .position import Portfolio
import os
import json
from ..utils.data import get_stock_data

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BacktestEngine:
    """
    回测引擎类
    负责执行策略回测并记录结果
    """
    
    def __init__(self, initial_capital: float):
        """
        初始化回测引擎
        
        Args:
            initial_capital: 初始资金
        """
        self.initial_capital = initial_capital
        self.portfolio = Portfolio(initial_capital)
        self.current_date = None
        self.data = {}
        self.trades = []
        self.equity_curve = []
        self.commission_rate = 0.0003
        self.slippage = 0.0001
        
    def set_data(self, data: Dict[str, pd.DataFrame]):
        """
        设置回测数据
        
        Args:
            data: 股票数据字典，key为股票代码，value为DataFrame
        """
        self.data = data
        if data:
            # 获取所有数据的日期范围
            all_dates = set()
            for df in data.values():
                all_dates.update(df.index)
            self.dates = sorted(list(all_dates))
        else:
            self.dates = []
            
    def run(self, strategy_code: str, strategy_params: Dict = None) -> Dict:
        """
        运行回测
        
        Args:
            strategy_code: 策略代码
            strategy_params: 策略参数
            
        Returns:
            Dict: 回测结果
        """
        try:
            if not self.data:
                raise ValueError("未设置回测数据")
                
            if not self.dates:
                raise ValueError("回测数据为空")
                
            # 创建策略执行环境
            exec_globals = {
                'pd': pd,
                'np': np,
                'data': self.data,
                'portfolio': self.portfolio,
                'current_date': None,
                'trade': self._trade,
                'get_position': self._get_position,
                'get_cash': self._get_cash,
                'get_total_value': self._get_total_value
            }
            
            # 执行回测
            for date in self.dates:
                self.current_date = date
                exec_globals['current_date'] = date
                
                try:
                    # 执行策略代码
                    exec(strategy_code, exec_globals)
                except Exception as e:
                    logger.error(f"策略执行出错 (日期: {date}): {str(e)}", exc_info=True)
                    raise
                    
                # 记录当日投资组合状态
                self.equity_curve.append({
                    'date': date,
                    'equity': self.portfolio.get_total_value()
                })
                
            # 计算回测结果
            result = self._calculate_results()
            logger.info("回测执行完成")
            return result
            
        except Exception as e:
            logger.error(f"回测执行失败: {str(e)}", exc_info=True)
            raise
            
    def _trade(self, stock_code: str, direction: str, price: float, volume: float):
        """
        执行交易
        
        Args:
            stock_code: 股票代码
            direction: 交易方向，'buy' 或 'sell'
            price: 交易价格
            volume: 交易数量
        """
        try:
            # 计算手续费和滑点
            commission = price * volume * self.commission_rate
            slippage_cost = price * volume * self.slippage
            
            # 计算实际成交价格
            actual_price = price * (1 + self.slippage) if direction == 'buy' else price * (1 - self.slippage)
            
            # 计算交易金额
            amount = actual_price * volume + commission
            
            # 执行交易
            if direction == 'buy':
                if amount > self.portfolio.cash:
                    raise ValueError(f"资金不足: 需要 {amount}，当前资金 {self.portfolio.cash}")
                self.portfolio.buy(stock_code, actual_price, volume)
            else:
                if volume > self.portfolio.get_position(stock_code):
                    raise ValueError(f"持仓不足: 需要 {volume}，当前持仓 {self.portfolio.get_position(stock_code)}")
                self.portfolio.sell(stock_code, actual_price, volume)
                
            # 记录交易
            self.trades.append({
                'stock_code': stock_code,
                'direction': direction,
                'price': actual_price,
                'volume': volume,
                'commission': commission,
                'timestamp': self.current_date,
                'pnl': self.portfolio.get_position_pnl(stock_code)
            })
            
        except Exception as e:
            logger.error(f"交易执行失败: {str(e)}", exc_info=True)
            raise
            
    def _get_position(self, stock_code: str) -> float:
        """
        获取持仓数量
        
        Args:
            stock_code: 股票代码
            
        Returns:
            float: 持仓数量
        """
        return self.portfolio.get_position(stock_code)
        
    def _get_cash(self) -> float:
        """
        获取当前现金
        
        Returns:
            float: 当前现金
        """
        return self.portfolio.cash
        
    def _get_total_value(self) -> float:
        """
        获取当前总资产
        
        Returns:
            float: 当前总资产
        """
        return self.portfolio.get_total_value()
        
    def buy(self, date, price: float, volume: float, stock_code: str = None):
        """
        买入股票
        
        Args:
            date: 交易日期
            price: 交易价格
            volume: 交易数量
            stock_code: 股票代码，如果未指定且只有一只股票，则使用该股票
        """
        # 如果未指定股票代码且只有一只股票，则使用该股票
        if stock_code is None:
            if len(self.data) == 1:
                stock_code = list(self.data.keys())[0]
            else:
                raise ValueError("多股票策略必须指定股票代码")
        
        # 确保股票代码存在于数据中
        if stock_code not in self.data:
            raise ValueError(f"股票代码 {stock_code} 不在回测数据中")
            
        return self._trade(stock_code, 'buy', price, volume)
        
    def sell(self, date, price: float, volume: float, stock_code: str = None):
        """
        卖出股票
        
        Args:
            date: 交易日期
            price: 交易价格
            volume: 交易数量
            stock_code: 股票代码，如果未指定且只有一只股票，则使用该股票
        """
        # 如果未指定股票代码且只有一只股票，则使用该股票
        if stock_code is None:
            if len(self.data) == 1:
                stock_code = list(self.data.keys())[0]
            else:
                raise ValueError("多股票策略必须指定股票代码")
        
        # 确保股票代码存在于数据中
        if stock_code not in self.data:
            raise ValueError(f"股票代码 {stock_code} 不在回测数据中")
            
        return self._trade(stock_code, 'sell', price, volume)
        
    def _calculate_results(self) -> Dict:
        """
        计算回测结果
        
        Returns:
            Dict: 回测结果
        """
        try:
            logger.info("开始计算回测结果")
            
            # 修复：将equity_curve（dict列表）转为DataFrame并取equity列
            equity_df = pd.DataFrame(self.equity_curve)
            if 'equity' not in equity_df.columns or equity_df.empty:
                raise ValueError("equity_curve数据为空或格式错误")
            equity_series = equity_df['equity']
            
            # 计算收益率
            total_returns = (equity_series.iloc[-1] - self.initial_capital) / self.initial_capital
            
            # 计算年化收益率
            days = (self.end_date - self.start_date).days
            annual_returns = (1 + total_returns) ** (365 / days) - 1 if days > 0 else 0
            
            # 计算最大回撤
            rolling_max = equity_series.expanding().max()
            drawdowns = (equity_series - rolling_max) / rolling_max
            max_drawdown = abs(drawdowns.min())
            
            # 计算夏普比率
            daily_returns = equity_series.pct_change().dropna()
            sharpe_ratio = np.sqrt(252) * daily_returns.mean() / daily_returns.std() if len(daily_returns) > 0 else 0
            
            # 计算交易统计
            trades_df = pd.DataFrame(self.trades)
            if not trades_df.empty:
                # 确保所有必要的列都存在
                required_columns = ['direction', 'price', 'volume', 'timestamp']
                for col in required_columns:
                    if col not in trades_df.columns:
                        logger.warning(f"交易记录中缺少列: {col}")
                        trades_df[col] = 0
                
                # 计算每笔交易的盈亏
                trades_df['pnl'] = trades_df.apply(
                    lambda x: x['price'] * x['volume'] * (1 if x['direction'] == 'buy' else -1),
                    axis=1
                )
                
                # 计算胜率
                win_trades = trades_df[trades_df['pnl'] > 0]
                win_rate = len(win_trades) / len(trades_df) if len(trades_df) > 0 else 0
                
                # 计算平均盈亏比
                avg_win = win_trades['pnl'].mean() if len(win_trades) > 0 else 0
                loss_trades = trades_df[trades_df['pnl'] < 0]
                avg_loss = abs(loss_trades['pnl'].mean()) if len(loss_trades) > 0 else 0
                profit_loss_ratio = avg_win / avg_loss if avg_loss != 0 else 0
            else:
                win_rate = 0
                profit_loss_ratio = 0
            
            logger.info("回测结果计算完成")
            
            # 修复：所有float类型的NaN/inf转为0，避免json序列化报错
            def safe_float(val):
                if isinstance(val, float) and (np.isnan(val) or np.isinf(val)):
                    return 0.0
                return float(val) if isinstance(val, float) else val
            
            return {
                'final_capital': safe_float(equity_series.iloc[-1]),
                'total_returns': safe_float(total_returns),
                'annual_returns': safe_float(annual_returns),
                'max_drawdown': safe_float(max_drawdown),
                'sharpe_ratio': safe_float(sharpe_ratio),
                'win_rate': safe_float(win_rate),
                'profit_loss_ratio': safe_float(profit_loss_ratio),
                'trades': self.trades,
                'equity_curve': self.equity_curve
            }
            
        except Exception as e:
            logger.error(f"计算回测结果时出错: {str(e)}", exc_info=True)
            raise

    def plot_performance(self, save_path: str = None):
        """
        绘制回测性能图表
        
        Args:
            save_path: 图表保存路径
            
        Returns:
            tuple: (json_path, base64_image_data)
        """
        try:
            # 创建净值曲线DataFrame
            equity_df = pd.DataFrame(self.equity_curve)
            if len(equity_df) == 0:
                logger.warning("没有足够的数据来绘制图表")
                return None, None
            
            equity_df['date'] = pd.to_datetime(equity_df['date'])
            equity_df.set_index('date', inplace=True)
            
            # 创建图表
            fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 18))
            
            # 净值曲线
            equity_df['equity'].plot(ax=ax1)
            ax1.set_title('投资组合净值曲线')
            ax1.set_xlabel('日期')
            ax1.set_ylabel('净值')
            ax1.grid(True)
            
            # 收益率分布
            returns = equity_df['equity'].pct_change().fillna(0)
            returns.hist(ax=ax2, bins=50)
            ax2.set_title('收益率分布')
            ax2.set_xlabel('收益率')
            ax2.set_ylabel('频次')
            
            # 回撤曲线
            cummax = equity_df['equity'].cummax()
            drawdown = (equity_df['equity'] - cummax) / cummax
            drawdown.plot(ax=ax3)
            ax3.set_title('回撤曲线')
            ax3.set_xlabel('日期')
            ax3.set_ylabel('回撤')
            ax3.grid(True)
            
            # 调整布局
            plt.tight_layout()
            
            # 生成Base64编码的图片数据
            import io
            import base64
            buffer = io.BytesIO()
            plt.savefig(buffer, format='png', dpi=100)
            buffer.seek(0)
            base64_image = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            json_path = None
            
            # 保存图表（如果指定了保存路径）
            if save_path:
                # 确保save_path不为空字符串且有效
                if not save_path.strip():
                    logger.warning("保存路径为空，将使用默认路径")
                    save_path = f"backtest_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                
                # 确保目录存在
                save_dir = os.path.dirname(save_path)
                if save_dir:  # 如果有目录部分
                    os.makedirs(save_dir, exist_ok=True)
                
                # 保存图像
                plt.savefig(save_path)
                
                # 同时保存equity_curve数据到JSON文件
                json_path = save_path.replace('.png', '.json')
                
                # 将equity_curve数据格式化为前端需要的格式
                formatted_equity_curve = []
                for item in self.equity_curve:
                    if isinstance(item, dict):
                        # 创建一个新的字典，避免修改原始数据
                        new_item = {}
                        
                        # 处理每个键值对
                        for key, value in item.items():
                            # 将Timestamp或datetime对象转换为字符串
                            if isinstance(value, (pd.Timestamp, datetime)):
                                new_item[key] = value.strftime('%Y-%m-%d')
                            else:
                                new_item[key] = value
                        
                        # 确保类型字段
                        if 'type' not in new_item:
                            new_item['type'] = 'strategy'
                            
                        formatted_equity_curve.append(new_item)
                
                # 使用自定义JSON编码器
                class DateTimeEncoder(json.JSONEncoder):
                    def default(self, obj):
                        if isinstance(obj, (datetime, pd.Timestamp)):
                            return obj.strftime('%Y-%m-%d')
                        return super().default(obj)
                
                with open(json_path, 'w', encoding='utf-8') as f:
                    json.dump(formatted_equity_curve, f, cls=DateTimeEncoder, ensure_ascii=False)
            
            plt.close()
            return json_path, base64_image
            
        except Exception as e:
            logger.error(f"绘制回测结果图表失败: {str(e)}", exc_info=True)
            raise
        
def run_alpha_backtest(
    data: Dict[str, pd.DataFrame],  # 支持多股票
    alpha_id: str,
    parameters: Dict[str, Any],
    initial_capital: float = 1000000.0
) -> Dict[str, Any]:
    """运行 Alpha 策略回测（自动适配单股票模板）"""
    template = ALPHA_TEMPLATES.get(alpha_id)
    if not template:
        raise ValueError(f"Alpha strategy {alpha_id} not found")
    engine = BacktestEngine(initial_capital)
    
    # 设置数据
    engine.data = data

    # 合并所有股票的日期
    all_dates = set()
    for df in data.values():
        all_dates.update(df.index)
    all_dates = sorted(list(all_dates))

    # 设置回测日期范围
    if all_dates:
        engine.start_date = all_dates[0]
        engine.end_date = all_dates[-1]
    else:
        engine.start_date = None
        engine.end_date = None

    # 准备策略代码
    strategy_code = REQUIRED_IMPORTS + "\n" + template["template_code"].format(**parameters)
    strategy_globals = {}
    exec(strategy_code, strategy_globals)

    # 运行回测
    for date in all_dates:
        current_data = {code: df[df.index <= date] for code, df in data.items()}
        if any(len(df) == 0 for df in current_data.values()):
            continue
        engine.current_date = date
        
        # 补全所有必须的列
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        for code, df in current_data.items():
            for col in required_columns:
                if col not in df.columns:
                    if col == 'volume':
                        df[col] = 1000000
                    elif col == 'open':
                        df[col] = df['close'] * 0.99
                    elif col == 'high':
                        df[col] = df['close'] * 1.02
                    elif col == 'low':
                        df[col] = df['close'] * 0.98
            current_data[code] = df
        
        # 更新引擎的数据
        engine.data = current_data
        
        # 只选一只股票时，传单只DataFrame
        if len(current_data) == 1:
            stock_code = list(current_data.keys())[0]
            stock_df = current_data[stock_code]
            
            # 确保单只股票数据也包含所有必要的列
            required_columns = ['open', 'high', 'low', 'close', 'volume']
            for col in required_columns:
                if col not in stock_df.columns:
                    if col == 'volume':
                        stock_df[col] = 1000000
                    elif col == 'open':
                        stock_df[col] = stock_df['close'] * 0.99
                    elif col == 'high':
                        stock_df[col] = stock_df['close'] * 1.02
                    elif col == 'low':
                        stock_df[col] = stock_df['close'] * 0.98
            
            strategy_globals['strategy'](engine, stock_df)
        else:
            # 多股票策略模板（如有）
            strategy_globals['strategy'](engine, current_data)
        
        # 确保日期是字符串格式
        date_str = date.strftime('%Y-%m-%d') if isinstance(date, (pd.Timestamp, datetime)) else date
        
        engine.equity_curve.append({
            'date': date_str,
            'equity': engine.portfolio.get_total_value(),
            'type': 'strategy'
        })

    # 计算性能指标
    metrics = engine._calculate_results()
    
    # 创建一个有效的保存路径
    # 确保有一个results目录用于保存图表
    results_dir = "static/results"
    os.makedirs(results_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"backtest_{alpha_id}_{timestamp}.png"
    chart_path = os.path.join(results_dir, filename)
    
    # 绘制并保存性能图表
    try:
        json_path, base64_image = engine.plot_performance(save_path=chart_path)
    except Exception as e:
        logger.error(f"绘制回测结果图表失败: {str(e)}", exc_info=True)
        # 即使图表生成失败，也继续返回其他结果
    
    # 返回文件系统路径，与run_backtest保持一致
    file_path = f"static/results/backtest_{alpha_id}_{timestamp}.png"
    
    # 确保所有数据都是JSON可序列化的
    trades = []
    for trade in engine.trades:
        trade_dict = {}
        for key, value in trade.items():
            if isinstance(value, (pd.Timestamp, datetime)):
                trade_dict[key] = value.strftime('%Y-%m-%d')
            else:
                trade_dict[key] = value
        trades.append(trade_dict)
    
    return {
        "metrics": metrics,
        "trades": trades,
        "equity_curve": engine.equity_curve,
        "chart_path": file_path,  # 使用文件系统路径，与run_backtest保持一致
        "base64_image": base64_image  # 添加Base64编码的图片数据
    }

class BacktestEngineModule:
    """
    回测引擎模块
    负责管理回测任务的执行和状态
    """
    _instance = None
    _db = None
    _backtest_id = None
    _strategy_code = None
    _strategy_params = None
    _start_date = None
    _end_date = None
    _initial_capital = None
    _universe = None
    _engine = None
    
    @classmethod
    def initialize(cls, db, backtest_id, strategy_code, strategy_params, start_date, end_date, initial_capital, universe):
        """
        初始化回测引擎模块
        
        Args:
            db: 数据库会话
            backtest_id: 回测记录ID
            strategy_code: 策略代码
            strategy_params: 策略参数
            start_date: 开始日期
            end_date: 结束日期
            initial_capital: 初始资金
            universe: 股票池
        """
        cls._instance = cls()
        cls._db = db
        cls._backtest_id = backtest_id
        cls._strategy_code = strategy_code
        cls._strategy_params = strategy_params
        cls._start_date = start_date
        cls._end_date = end_date
        cls._initial_capital = initial_capital
        cls._universe = universe
        
    @classmethod
    async def run(cls):
        """
        运行回测
        """
        try:
            # 获取回测记录
            backtest = cls._db.query(BacktestRecord).filter(BacktestRecord.id == cls._backtest_id).first()
            if not backtest:
                raise ValueError(f"回测记录不存在: {cls._backtest_id}")
                
            # 更新回测状态为运行中
            backtest.status = "running"
            cls._db.commit()
            
            # 获取历史数据
            data = await get_historical_data(cls._db, cls._universe, cls._start_date, cls._end_date)
            if not data:
                raise ValueError("获取历史数据失败")
                
            # 创建回测引擎
            cls._engine = BacktestEngine(cls._initial_capital)
            cls._engine.set_data(data)
            
            # 运行回测
            results = cls._engine.run(cls._strategy_code, cls._strategy_params)
            
            # 更新回测状态为完成
            backtest.status = "completed"
            backtest.final_capital = results['final_capital']
            backtest.total_returns = results['total_returns']
            backtest.annual_returns = results['annual_returns']
            backtest.max_drawdown = results['max_drawdown']
            cls._db.commit()
            
            # 保存交易记录
            for trade in results['trades']:
                trade_record = TradeRecord(
                    backtest_id=cls._backtest_id,
                    symbol=trade['stock_code'],  # 修正字段名：stock_code -> symbol
                    direction=trade['direction'],
                    price=trade['price'],
                    volume=trade['volume'],
                    amount=trade['price'] * trade['volume'],  # 添加amount字段
                    commission=trade['commission'],
                    timestamp=trade['timestamp'],
                    pnl=trade['pnl']
                )
                cls._db.add(trade_record)
            cls._db.commit()
            
            logger.info(f"回测 {cls._backtest_id} 执行完成")
            
        except Exception as e:
            logger.error(f"回测执行失败: {str(e)}", exc_info=True)
            if backtest:
                backtest.status = "failed"
                backtest.error_message = str(e)
                cls._db.commit()
            raise

# 导出单例对象
backtest_engine = BacktestEngineModule()

async def get_historical_data(db: Session, universe: List[str], start_date: datetime, end_date: datetime) -> Dict[str, pd.DataFrame]:
    """
    获取历史数据
    
    Args:
        db: 数据库会话
        universe: 股票池
        start_date: 开始日期
        end_date: 结束日期
        
    Returns:
        Dict[str, pd.DataFrame]: 股票数据字典
    """
    try:
        data = {}
        for stock_code in universe:
            try:
                logger.info(f"从API获取股票数据: {stock_code}")
                
                # 使用get_stock_data函数获取真实数据
                df = get_stock_data(stock_code, start_date, end_date)
                
                if df is not None and not df.empty:
                    # 确保所有必要的列都存在
                    required_columns = ['open', 'high', 'low', 'close', 'volume']
                    missing_columns = [col for col in required_columns if col not in df.columns]
                    
                    if missing_columns:
                        logger.warning(f"股票 {stock_code} 缺少列: {missing_columns}，使用默认值填充")
                        for col in missing_columns:
                            if col == 'volume':
                                df[col] = 1000000  # 默认成交量
                            elif col == 'open':
                                df[col] = df['close'] * 0.99  # 默认开盘价
                            elif col == 'high':
                                df[col] = df['close'] * 1.02  # 默认最高价
                            elif col == 'low':
                                df[col] = df['close'] * 0.98  # 默认最低价
                    
                    # 计算技术指标
                    df['ma5'] = df['close'].rolling(window=5).mean()
                    df['ma10'] = df['close'].rolling(window=10).mean()
                    df['ma20'] = df['close'].rolling(window=20).mean()
                    df['ma60'] = df['close'].rolling(window=60).mean()
                    
                    # 计算MACD
                    exp1 = df['close'].ewm(span=12, adjust=False).mean()
                    exp2 = df['close'].ewm(span=26, adjust=False).mean()
                    df['macd'] = exp1 - exp2
                    df['signal'] = df['macd'].ewm(span=9, adjust=False).mean()
                    df['hist'] = df['macd'] - df['signal']
                    
                    # 计算RSI
                    delta = df['close'].diff()
                    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
                    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
                    rs = gain / loss
                    df['rsi'] = 100 - (100 / (1 + rs))
                    
                    # 计算布林带
                    df['bb_middle'] = df['close'].rolling(window=20).mean()
                    df['bb_std'] = df['close'].rolling(window=20).std()
                    df['bb_upper'] = df['bb_middle'] + 2 * df['bb_std']
                    df['bb_lower'] = df['bb_middle'] - 2 * df['bb_std']
                    
                    # 添加到数据字典
                    data[stock_code] = df
                    logger.info(f"成功获取股票数据: {stock_code}, 数据点数: {len(df)}, 列: {list(df.columns)}")
                else:
                    logger.warning(f"无法获取股票 {stock_code} 的数据或数据为空")
                    
                    # 尝试从数据库获取数据作为备份
                    stock = db.query(Stock).filter(Stock.code == stock_code).first()
                    if stock:
                        stock_data = db.query(StockPrice).filter(
                            StockPrice.stock_id == stock.id,
                            StockPrice.date >= start_date,
                            StockPrice.date <= end_date
                        ).order_by(StockPrice.date).all()
                        
                        if stock_data:
                            # 转换为DataFrame
                            db_df = pd.DataFrame([{
                                'open': d.open,
                                'high': d.high,
                                'low': d.low,
                                'close': d.close,
                                'volume': d.volume,
                                'amount': d.amount
                            } for d in stock_data])
                            
                            # 设置日期索引
                            db_df.index = pd.DatetimeIndex([d.date for d in stock_data])
                            
                            # 计算技术指标
                            db_df['ma5'] = db_df['close'].rolling(window=5).mean()
                            db_df['ma10'] = db_df['close'].rolling(window=10).mean()
                            db_df['ma20'] = db_df['close'].rolling(window=20).mean()
                            db_df['ma60'] = db_df['close'].rolling(window=60).mean()
                            
                            # 计算MACD
                            exp1 = db_df['close'].ewm(span=12, adjust=False).mean()
                            exp2 = db_df['close'].ewm(span=26, adjust=False).mean()
                            db_df['macd'] = exp1 - exp2
                            db_df['signal'] = db_df['macd'].ewm(span=9, adjust=False).mean()
                            db_df['hist'] = db_df['macd'] - db_df['signal']
                            
                            # 计算RSI
                            delta = db_df['close'].diff()
                            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
                            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
                            rs = gain / loss
                            db_df['rsi'] = 100 - (100 / (1 + rs))
                            
                            # 计算布林带
                            db_df['bb_middle'] = db_df['close'].rolling(window=20).mean()
                            db_df['bb_std'] = db_df['close'].rolling(window=20).std()
                            db_df['bb_upper'] = db_df['bb_middle'] + 2 * db_df['bb_std']
                            db_df['bb_lower'] = db_df['bb_middle'] - 2 * db_df['bb_std']
                            
                            data[stock_code] = db_df
                            logger.info(f"从数据库获取股票数据成功: {stock_code}")
            except Exception as e:
                logger.error(f"获取股票 {stock_code} 数据失败: {str(e)}")
                
        return data
        
    except Exception as e:
        logger.error(f"获取历史数据失败: {str(e)}", exc_info=True)
        raise

async def save_backtest_results(db: Session, results: Dict[str, Any]):
    """
    保存回测结果
    
    Args:
        db: 数据库会话
        results: 回测结果
    """
    try:
        backtest_record = BacktestRecord(
            final_capital=results['final_capital'],
            total_returns=results['total_returns'],
            annual_returns=results['annual_returns'],
            max_drawdown=results['max_drawdown'],
            status='completed'
        )
        db.add(backtest_record)
        db.commit()
        db.refresh(backtest_record)
        
    except Exception as e:
        logger.error(f"保存回测结果失败: {str(e)}", exc_info=True)
        db.rollback()
        raise

async def save_trade_records(db: Session, trades: List[Dict[str, Any]], backtest_id: int):
    """
    保存交易记录
    
    Args:
        db: 数据库会话
        trades: 交易记录列表
        backtest_id: 回测记录ID
    """
    try:
        for trade in trades:
            trade_record = TradeRecord(
                backtest_id=backtest_id,
                symbol=trade['stock_code'],  # 修正字段名：stock_code -> symbol
                direction=trade['direction'],
                price=trade['price'],
                volume=trade['volume'],
                amount=trade['price'] * trade['volume'],  # 添加amount字段
                commission=trade['commission'],
                timestamp=trade['timestamp'],
                pnl=trade['pnl']
            )
            db.add(trade_record)
        db.commit()
        
    except Exception as e:
        logger.error(f"保存交易记录失败: {str(e)}", exc_info=True)
        db.rollback()
        raise

async def run_backtest(
    strategy_code: str,
    strategy_params: Dict[str, Any],
    start_date: datetime,
    end_date: datetime,
    initial_capital: float,
    universe: List[str],
    db: Session,
    commission_rate: float = 0.0003,
    slippage: float = 0.0001,
    benchmark: str = "000300.SH"
) -> Dict[str, Any]:
    """
    运行回测
    
    Args:
        strategy_code: 策略代码
        strategy_params: 策略参数
        start_date: 开始日期
        end_date: 结束日期
        initial_capital: 初始资金
        universe: 股票池
        db: 数据库会话
        commission_rate: 手续费率
        slippage: 滑点
        benchmark: 基准指数
        
    Returns:
        Dict: 回测结果
    """
    try:
        # 验证参数
        if not strategy_code:
            raise ValueError("策略代码不能为空")
        if not universe:
            raise ValueError("股票池不能为空")
        if start_date >= end_date:
            raise ValueError("开始日期必须早于结束日期")
        if initial_capital <= 0:
            raise ValueError("初始资金必须大于0")
            
        # 获取历史数据
        logger.info(f"开始获取历史数据: {start_date} 到 {end_date}")
        data = await get_historical_data(db, universe, start_date, end_date)
        if not data:
            raise ValueError("获取历史数据失败")
            
        # 创建回测引擎
        engine = BacktestEngine(initial_capital)
        engine.commission_rate = commission_rate
        engine.slippage = slippage
        engine.start_date = start_date
        engine.end_date = end_date
        
        # 设置数据
        engine.set_data(data)
        
        # 运行回测
        logger.info("开始运行回测")
        result = engine.run(strategy_code, strategy_params)
        
        # 生成性能图表和JSON数据
        logger.info("生成性能图表和数据")
        # 确保目录存在
        os.makedirs("static/charts", exist_ok=True)
        chart_path = f"static/charts/backtest_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        json_path, base64_image = engine.plot_performance(save_path=chart_path)
        
        # 确保返回正确的chart_path（优先用JSON路径）
        if json_path and os.path.exists(json_path):
            result['chart_path'] = json_path
        else:
            result['chart_path'] = chart_path
        
        # 添加Base64图片数据到结果中
        result['base64_image'] = base64_image
        
        # 添加equity_curve到结果中，确保格式正确
        if engine.equity_curve:
            # 转换所有日期为字符串格式并添加type字段
            formatted_equity_curve = []
            for item in engine.equity_curve:
                formatted_item = item.copy()
                if isinstance(formatted_item.get('date'), datetime):
                    formatted_item['date'] = formatted_item['date'].strftime('%Y-%m-%d')
                if 'type' not in formatted_item:
                    formatted_item['type'] = 'strategy'
                formatted_equity_curve.append(formatted_item)
            result['equity_curve'] = formatted_equity_curve
        else:
            # 创建至少包含开始和结束两个点的曲线
            result['equity_curve'] = [
                {"date": start_date.strftime('%Y-%m-%d'), "equity": initial_capital, "type": "strategy"},
                {"date": end_date.strftime('%Y-%m-%d'), "equity": result.get('final_capital', initial_capital), "type": "strategy"}
            ]
        
        return result
        
    except Exception as e:
        logger.error(f"回测执行失败: {str(e)}", exc_info=True)
        raise 