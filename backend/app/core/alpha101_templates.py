"""
Alpha101 策略模板配置文件
参考：WorldQuant 101 Alphas
"""

ALPHA_TEMPLATES = {
    "alpha001": {
        "id": "alpha001",
        "name": "Alpha#1",
        "description": "收益率和波动率的动量策略",
        "parameters": [
            {
                "name": "window",
                "label": "计算窗口",
                "type": "integer",
                "default": 10,
                "min": 5,
                "max": 60,
                "required": True
            },
            {
                "name": "trade_amount",
                "label": "交易数量",
                "type": "integer",
                "default": 100,
                "min": 100,
                "max": 10000,
                "step": 100,
                "required": True
            }
        ],
        "template_code": """
def alpha001(data, window={window}):
    # 改进版本，增加交易频率
    returns = data['close'].pct_change()
    stddev = returns.rolling(window=window).std()
    close = data['close']
    
    # 使用更短的窗口计算动量
    short_momentum = returns.rolling(window=3).sum()
    
    # 计算alpha值
    alpha = short_momentum / (stddev + 0.001)  # 避免除以0
    
    # 标准化
    alpha = (alpha - alpha.rolling(window=window).mean()) / (alpha.rolling(window=window).std() + 0.001)
    
    return alpha

def strategy(engine, data):
    # 判断是单只股票还是多只股票
    if isinstance(data, dict):
        # 多只股票情况
        for stock_code, stock_data in data.items():
            alpha = alpha001(stock_data, window={window})
            
            # 只在有足够数据时交易
            if len(alpha) > {window}:
                current_alpha = alpha.iloc[-1]
                current_position = engine._get_position(stock_code)
                
                # 使用更灵敏的阈值
                if current_alpha > 0.2:
                    # 买入信号
                    engine.buy(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
                elif current_alpha < -0.2 and current_position >= {trade_amount}:
                    # 卖出信号，但要确保有足够的持仓
                    engine.sell(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
    else:
        # 单只股票情况 - 从engine.data获取股票代码
        alpha = alpha001(data, window={window})
        
        # 只在有足够数据时交易
        if len(alpha) > {window}:
            current_alpha = alpha.iloc[-1]
            stock_code = list(engine.data.keys())[0]  # 获取股票代码
            current_position = engine._get_position(stock_code)
            
            # 使用更灵敏的阈值
            if current_alpha > 0.2:
                # 买入信号
                engine.buy(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
            elif current_alpha < -0.2 and current_position >= {trade_amount}:
                # 卖出信号，但要确保有足够的持仓
                engine.sell(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
"""
    },
    "alpha002": {
        "id": "alpha002",
        "name": "Alpha#2",
        "description": "成交量和收益的相关性策略",
        "parameters": [
            {
                "name": "correlation_window",
                "label": "相关性窗口",
                "type": "integer",
                "default": 6,
                "min": 3,
                "max": 20,
                "required": True
            },
            {
                "name": "trade_amount",
                "label": "交易数量",
                "type": "integer",
                "default": 100,
                "min": 100,
                "max": 10000,
                "step": 100,
                "required": True
            }
        ],
        "template_code": """
def alpha002(data, correlation_window={correlation_window}):
    # -1 * correlation(rank(delta(log(volume), 1)), rank((close - open) / open), 6)
    volume = data['volume']
    open_price = data['open']
    close = data['close']
    
    df = pd.DataFrame()
    df['volume_factor'] = stats.rankdata(np.log(volume).diff())
    df['price_factor'] = stats.rankdata((close - open_price) / open_price)
    
    corr = df['volume_factor'].rolling(window=correlation_window).corr(df['price_factor'])
    return -1 * corr

def strategy(engine, data):
    # 判断是单只股票还是多只股票
    if isinstance(data, dict):
        # 多只股票情况
        for stock_code, stock_data in data.items():
            alpha = alpha002(stock_data, correlation_window={correlation_window})
            if len(alpha) > {correlation_window} and not pd.isna(alpha.iloc[-1]):
                current_alpha = alpha.iloc[-1]
                current_position = engine._get_position(stock_code)
                
                if current_alpha > 0:
                    # 买入信号
                    engine.buy(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
                elif current_alpha < 0 and current_position >= {trade_amount}:
                    # 卖出信号，但要确保有足够的持仓
                    engine.sell(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
    else:
        # 单只股票情况 - 从engine.data获取股票代码
        alpha = alpha002(data, correlation_window={correlation_window})
        if len(alpha) > {correlation_window} and not pd.isna(alpha.iloc[-1]):
            current_alpha = alpha.iloc[-1]
            stock_code = list(engine.data.keys())[0]  # 获取股票代码
            current_position = engine._get_position(stock_code)
            
            if current_alpha > 0:
                # 买入信号
                engine.buy(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
            elif current_alpha < 0 and current_position >= {trade_amount}:
                # 卖出信号，但要确保有足够的持仓
                engine.sell(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
"""
    },
    "alpha003": {
        "id": "alpha003",
        "name": "Alpha#3",
        "description": "开盘价和成交量的相关性策略",
        "parameters": [
            {
                "name": "window",
                "label": "计算窗口",
                "type": "integer",
                "default": 10,
                "min": 5,
                "max": 30,
                "required": True
            },
            {
                "name": "trade_amount",
                "label": "交易数量",
                "type": "integer",
                "default": 100,
                "min": 100,
                "max": 10000,
                "step": 100,
                "required": True
            }
        ],
        "template_code": """
def alpha003(data, window={window}):
    # -1 * correlation(rank(open), rank(volume), 10)
    open_price = data['open']
    volume = data['volume']
    
    df = pd.DataFrame()
    df['open_rank'] = stats.rankdata(open_price)
    df['volume_rank'] = stats.rankdata(volume)
    
    corr = df['open_rank'].rolling(window=window).corr(df['volume_rank'])
    return -1 * corr

def strategy(engine, data):
    # 判断是单只股票还是多只股票
    if isinstance(data, dict):
        # 多只股票情况
        for stock_code, stock_data in data.items():
            alpha = alpha003(stock_data, window={window})
            if len(alpha) > {window} and not pd.isna(alpha.iloc[-1]):
                current_alpha = alpha.iloc[-1]
                current_position = engine._get_position(stock_code)
                
                if current_alpha > 0:
                    # 买入信号
                    engine.buy(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
                elif current_alpha < 0 and current_position >= {trade_amount}:
                    # 卖出信号，但要确保有足够的持仓
                    engine.sell(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
    else:
        # 单只股票情况 - 从engine.data获取股票代码
        alpha = alpha003(data, window={window})
        if len(alpha) > {window} and not pd.isna(alpha.iloc[-1]):
            current_alpha = alpha.iloc[-1]
            stock_code = list(engine.data.keys())[0]  # 获取股票代码
            current_position = engine._get_position(stock_code)
            
            if current_alpha > 0:
                # 买入信号
                engine.buy(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
            elif current_alpha < 0 and current_position >= {trade_amount}:
                # 卖出信号，但要确保有足够的持仓
                engine.sell(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
"""
    },
    "alpha101": {
        "id": "alpha101",
        "name": "Alpha101基础动量",
        "description": "以收盘价动量为核心的基础策略",
        "parameters": [
            {"name": "window", "label": "动量窗口", "type": "integer", "default": 5, "min": 2, "max": 30, "required": True},
            {"name": "trade_amount", "label": "交易数量", "type": "integer", "default": 100, "min": 100, "max": 10000, "step": 100, "required": True}
        ],
        "template_code": """
def alpha101(data, window={window}):
    # 基础动量信号
    return (data['close'] - data['close'].shift(window)).rank()

def strategy(engine, data):
    if isinstance(data, dict):
        for stock_code, stock_data in data.items():
            alpha = alpha101(stock_data, window={window})
            if len(alpha) > {window}:
                current_alpha = alpha.iloc[-1]
                current_position = engine._get_position(stock_code)
                if current_alpha > alpha.median():
                    engine.buy(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
                elif current_alpha < alpha.median() and current_position >= {trade_amount}:
                    engine.sell(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
    else:
        alpha = alpha101(data, window={window})
        if len(alpha) > {window}:
            current_alpha = alpha.iloc[-1]
            stock_code = list(engine.data.keys())[0]
            current_position = engine._get_position(stock_code)
            if current_alpha > alpha.median():
                engine.buy(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
            elif current_alpha < alpha.median() and current_position >= {trade_amount}:
                engine.sell(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
"""
    },
    "alpha102": {
        "id": "alpha102",
        "name": "Alpha102反转策略",
        "description": "基于短期价格反转的策略",
        "parameters": [
            {"name": "window", "label": "反转窗口", "type": "integer", "default": 3, "min": 2, "max": 10, "required": True},
            {"name": "trade_amount", "label": "交易数量", "type": "integer", "default": 100, "min": 100, "max": 10000, "step": 100, "required": True}
        ],
        "template_code": """
def alpha102(data, window={window}):
    # 反转信号
    return -(data['close'] - data['close'].shift(window)).rank()

def strategy(engine, data):
    if isinstance(data, dict):
        for stock_code, stock_data in data.items():
            alpha = alpha102(stock_data, window={window})
            if len(alpha) > {window}:
                current_alpha = alpha.iloc[-1]
                current_position = engine._get_position(stock_code)
                if current_alpha > alpha.median():
                    engine.buy(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
                elif current_alpha < alpha.median() and current_position >= {trade_amount}:
                    engine.sell(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
    else:
        alpha = alpha102(data, window={window})
        if len(alpha) > {window}:
            current_alpha = alpha.iloc[-1]
            stock_code = list(engine.data.keys())[0]
            current_position = engine._get_position(stock_code)
            if current_alpha > alpha.median():
                engine.buy(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
            elif current_alpha < alpha.median() and current_position >= {trade_amount}:
                engine.sell(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
"""
    },
    "alpha103": {
        "id": "alpha103",
        "name": "Alpha103均线突破",
        "description": "短期均线上穿长期均线时买入，反之卖出",
        "parameters": [
            {"name": "short_period", "label": "短期均线", "type": "integer", "default": 5, "min": 2, "max": 20, "required": True},
            {"name": "long_period", "label": "长期均线", "type": "integer", "default": 20, "min": 10, "max": 60, "required": True},
            {"name": "trade_amount", "label": "交易数量", "type": "integer", "default": 100, "min": 100, "max": 10000, "step": 100, "required": True}
        ],
        "template_code": """
def alpha103(data, short_period={short_period}, long_period={long_period}):
    short_ma = data['close'].rolling(short_period).mean()
    long_ma = data['close'].rolling(long_period).mean()
    return (short_ma > long_ma).astype(int)

def strategy(engine, data):
    if isinstance(data, dict):
        for stock_code, stock_data in data.items():
            signal = alpha103(stock_data, short_period={short_period}, long_period={long_period})
            if len(signal) > {long_period}:
                current_signal = signal.iloc[-1]
                current_position = engine._get_position(stock_code)
                if current_signal == 1:
                    engine.buy(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
                elif current_signal == 0 and current_position >= {trade_amount}:
                    engine.sell(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
    else:
        signal = alpha103(data, short_period={short_period}, long_period={long_period})
        if len(signal) > {long_period}:
            current_signal = signal.iloc[-1]
            stock_code = list(engine.data.keys())[0]
            current_position = engine._get_position(stock_code)
            if current_signal == 1:
                engine.buy(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
            elif current_signal == 0 and current_position >= {trade_amount}:
                engine.sell(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
"""
    },
    "alpha104": {
        "id": "alpha104",
        "name": "Alpha104波动率突破",
        "description": "利用ATR波动率通道进行突破交易",
        "parameters": [
            {"name": "atr_period", "label": "ATR周期", "type": "integer", "default": 14, "min": 7, "max": 30, "required": True},
            {"name": "lookback", "label": "回看周期", "type": "integer", "default": 20, "min": 10, "max": 50, "required": True},
            {"name": "multiplier", "label": "ATR倍数", "type": "number", "default": 2.0, "min": 1.0, "max": 5.0, "step": 0.1, "required": True},
            {"name": "trade_amount", "label": "交易数量", "type": "integer", "default": 100, "min": 100, "max": 10000, "step": 100, "required": True}
        ],
        "template_code": """
def alpha104(data, atr_period={atr_period}, lookback={lookback}, multiplier={multiplier}):
    high_lookback = data['high'].rolling(lookback).max()
    atr = (data['high'] - data['low']).rolling(atr_period).mean()
    buy_signal = data['close'] > (high_lookback + multiplier * atr)
    return buy_signal.astype(int)

def strategy(engine, data):
    if isinstance(data, dict):
        for stock_code, stock_data in data.items():
            signal = alpha104(stock_data, atr_period={atr_period}, lookback={lookback}, multiplier={multiplier})
            if len(signal) > {lookback}:
                current_signal = signal.iloc[-1]
                current_position = engine._get_position(stock_code)
                if current_signal == 1:
                    engine.buy(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
                elif current_signal == 0 and current_position >= {trade_amount}:
                    engine.sell(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
    else:
        signal = alpha104(data, atr_period={atr_period}, lookback={lookback}, multiplier={multiplier})
        if len(signal) > {lookback}:
            current_signal = signal.iloc[-1]
            stock_code = list(engine.data.keys())[0]
            current_position = engine._get_position(stock_code)
            if current_signal == 1:
                engine.buy(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
            elif current_signal == 0 and current_position >= {trade_amount}:
                engine.sell(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
"""
    },
    "momentum_reversal": {
        "id": "momentum_reversal",
        "name": "动量反转策略",
        "description": "当价格短期过度上涨或下跌时，预期其将出现反转",
        "parameters": [
            {
                "name": "rsi_period",
                "label": "RSI周期",
                "type": "integer",
                "default": 14,
                "min": 7,
                "max": 30,
                "required": True
            },
            {
                "name": "overbought",
                "label": "超买阈值",
                "type": "integer",
                "default": 70,
                "min": 60,
                "max": 90,
                "required": True
            },
            {
                "name": "oversold",
                "label": "超卖阈值",
                "type": "integer",
                "default": 30,
                "min": 10,
                "max": 40,
                "required": True
            },
            {
                "name": "trade_amount",
                "label": "交易数量",
                "type": "integer",
                "default": 100,
                "min": 100,
                "max": 10000,
                "step": 100,
                "required": True
            }
        ],
        "template_code": """
def calculate_rsi(data, period={rsi_period}):
    delta = data['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def momentum_reversal(data, rsi_period={rsi_period}, overbought={overbought}, oversold={oversold}):
    rsi = calculate_rsi(data, rsi_period)
    # RSI超买超卖信号
    overbought_signal = (rsi > overbought).astype(int)
    oversold_signal = (rsi < oversold).astype(int)
    return rsi, overbought_signal, oversold_signal

def strategy(engine, data):
    if isinstance(data, dict):
        for stock_code, stock_data in data.items():
            rsi, overbought_signal, oversold_signal = momentum_reversal(stock_data, rsi_period={rsi_period}, overbought={overbought}, oversold={oversold})
            if len(rsi) > {rsi_period}:
                current_rsi = rsi.iloc[-1]
                current_position = engine._get_position(stock_code)
                
                # 超卖时买入
                if current_rsi < {oversold}:
                    engine.buy(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
                # 超买时卖出
                elif current_rsi > {overbought} and current_position >= {trade_amount}:
                    engine.sell(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
    else:
        rsi, overbought_signal, oversold_signal = momentum_reversal(data, rsi_period={rsi_period}, overbought={overbought}, oversold={oversold})
        if len(rsi) > {rsi_period}:
            current_rsi = rsi.iloc[-1]
            stock_code = list(engine.data.keys())[0]
            current_position = engine._get_position(stock_code)
            
            # 超卖时买入
            if current_rsi < {oversold}:
                engine.buy(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
            # 超买时卖出
            elif current_rsi > {overbought} and current_position >= {trade_amount}:
                engine.sell(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
"""
    },
    "volatility_breakout": {
        "id": "volatility_breakout",
        "name": "波动率突破策略",
        "description": "基于价格波动率的突破交易策略",
        "parameters": [
            {
                "name": "atr_period",
                "label": "ATR周期",
                "type": "integer",
                "default": 14,
                "min": 7,
                "max": 30,
                "required": True
            },
            {
                "name": "multiplier",
                "label": "ATR倍数",
                "type": "number",
                "default": 2.0,
                "min": 1.0,
                "max": 5.0,
                "step": 0.1,
                "required": True
            },
            {
                "name": "lookback",
                "label": "回看周期",
                "type": "integer",
                "default": 20,
                "min": 10,
                "max": 50,
                "required": True
            },
            {
                "name": "trade_amount",
                "label": "交易数量",
                "type": "integer",
                "default": 100,
                "min": 100,
                "max": 10000,
                "step": 100,
                "required": True
            }
        ],
        "template_code": """
def calculate_atr(data, period={atr_period}):
    high_low = data['high'] - data['low']
    high_close = np.abs(data['high'] - data['close'].shift())
    low_close = np.abs(data['low'] - data['close'].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    atr = true_range.rolling(period).mean()
    return atr

def volatility_breakout(data, atr_period={atr_period}, lookback={lookback}, multiplier={multiplier}):
    atr = calculate_atr(data, atr_period)
    high_channel = data['high'].rolling(lookback).max() + multiplier * atr
    low_channel = data['low'].rolling(lookback).min() - multiplier * atr
    
    # 突破信号
    breakout_up = data['close'] > high_channel
    breakout_down = data['close'] < low_channel
    
    return breakout_up.astype(int), breakout_down.astype(int)

def strategy(engine, data):
    if isinstance(data, dict):
        for stock_code, stock_data in data.items():
            breakout_up, breakout_down = volatility_breakout(stock_data, atr_period={atr_period}, lookback={lookback}, multiplier={multiplier})
            if len(breakout_up) > {lookback}:
                current_position = engine._get_position(stock_code)
                
                # 向上突破买入
                if breakout_up.iloc[-1] == 1:
                    engine.buy(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
                # 向下突破卖出
                elif breakout_down.iloc[-1] == 1 and current_position >= {trade_amount}:
                    engine.sell(stock_data.index[-1], stock_data['close'].iloc[-1], {trade_amount}, stock_code)
    else:
        breakout_up, breakout_down = volatility_breakout(data, atr_period={atr_period}, lookback={lookback}, multiplier={multiplier})
        if len(breakout_up) > {lookback}:
            stock_code = list(engine.data.keys())[0]
            current_position = engine._get_position(stock_code)
            
            # 向上突破买入
            if breakout_up.iloc[-1] == 1:
                engine.buy(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
            # 向下突破卖出
            elif breakout_down.iloc[-1] == 1 and current_position >= {trade_amount}:
                engine.sell(data.index[-1], data['close'].iloc[-1], {trade_amount}, stock_code)
"""
    }
}

def get_alpha_template(alpha_id: str):
    """获取Alpha策略模板"""
    return ALPHA_TEMPLATES.get(alpha_id)

def get_all_alpha_templates():
    """获取所有Alpha策略模板"""
    return ALPHA_TEMPLATES

# 必要的导入语句
REQUIRED_IMPORTS = """
import numpy as np
import pandas as pd
from scipy import stats
""" 