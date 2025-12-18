"""
策略模板配置文件
"""

STRATEGY_TEMPLATES = {
    "ma_cross": {
        "id": "ma_cross",
        "name": "双均线交叉策略",
        "description": "当短期均线上穿长期均线时买入，下穿时卖出",
        "parameters": [
            {
                "name": "short_period",
                "label": "短期均线周期",
                "type": "integer",
                "default": 5,
                "min": 3,
                "max": 30,
                "required": True
            },
            {
                "name": "long_period",
                "label": "长期均线周期",
                "type": "integer",
                "default": 20,
                "min": 10,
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
def strategy(engine, data):
    # 计算移动平均线
    if 'MA_SHORT' not in data.columns:
        data['MA_SHORT'] = data['close'].rolling(window={short_period}).mean()
    if 'MA_LONG' not in data.columns:
        data['MA_LONG'] = data['close'].rolling(window={long_period}).mean()
    
    # 生成交易信号
    data['signal'] = 0
    data.loc[data['MA_SHORT'] > data['MA_LONG'], 'signal'] = 1
    data.loc[data['MA_SHORT'] < data['MA_LONG'], 'signal'] = -1
    
    # 获取当前信号
    current_signal = data['signal'].iloc[-1]
    
    # 执行交易
    if current_signal == 1:
        engine.buy(data.index[-1], data['close'].iloc[-1], {trade_amount})
    elif current_signal == -1:
        engine.sell(data.index[-1], data['close'].iloc[-1], {trade_amount})
"""
    },
    "rsi_strategy": {
        "id": "rsi_strategy",
        "name": "RSI超买超卖策略",
        "description": "当RSI低于超卖线时买入，高于超买线时卖出",
        "parameters": [
            {
                "name": "rsi_period",
                "label": "RSI周期",
                "type": "integer",
                "default": 14,
                "min": 5,
                "max": 30,
                "required": True
            },
            {
                "name": "oversold",
                "label": "超卖线",
                "type": "integer",
                "default": 30,
                "min": 10,
                "max": 40,
                "required": True
            },
            {
                "name": "overbought",
                "label": "超买线",
                "type": "integer",
                "default": 70,
                "min": 60,
                "max": 90,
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
def strategy(engine, data):
    # 计算RSI
    if 'RSI' not in data.columns:
        delta = data['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window={rsi_period}).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window={rsi_period}).mean()
        rs = gain / loss
        data['RSI'] = 100 - (100 / (1 + rs))
    
    # 获取当前RSI值
    current_rsi = data['RSI'].iloc[-1]
    
    # 执行交易
    if current_rsi < {oversold}:
        engine.buy(data.index[-1], data['close'].iloc[-1], {trade_amount})
    elif current_rsi > {overbought}:
        engine.sell(data.index[-1], data['close'].iloc[-1], {trade_amount})
"""
    }
}

def get_template(template_id: str):
    """获取策略模板"""
    return STRATEGY_TEMPLATES.get(template_id)

def get_all_templates():
    """获取所有策略模板"""
    return STRATEGY_TEMPLATES 