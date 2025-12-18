"""
组件库初始化模块
"""
from typing import Dict, Any
import talib as ta

# 组件类型定义
COMPONENT_TYPES = {
    "DATA_INPUT": "数据输入",
    "INDICATOR": "技术指标",
    "CONDITION": "条件判断",
    "OPERATION": "交易操作",
    "OUTPUT": "输出结果"
}

# 基础组件定义
BASIC_COMPONENTS = {
    # 数据输入组件
    "stock_data": {
        "id": "stock_data",
        "name": "股票数据",
        "type": "DATA_INPUT",
        "description": "获取股票历史数据",
        "parameters": [
            {
                "name": "symbol",
                "label": "股票代码",
                "type": "string",
                "required": True,
                "description": "输入股票代码，如：000001.SZ"
            },
            {
                "name": "start_date",
                "label": "开始日期",
                "type": "date",
                "required": True,
                "description": "数据开始日期"
            },
            {
                "name": "end_date",
                "label": "结束日期",
                "type": "date",
                "required": True,
                "description": "数据结束日期"
            }
        ]
    },
    
    # 技术指标组件
    "ma": {
        "id": "ma",
        "name": "移动平均线",
        "type": "INDICATOR",
        "description": "计算移动平均线指标",
        "parameters": [
            {
                "name": "period",
                "label": "周期",
                "type": "integer",
                "required": True,
                "default": 20,
                "description": "计算周期"
            }
        ]
    },
    
    "macd": {
        "id": "macd",
        "name": "MACD指标",
        "type": "INDICATOR",
        "description": "计算MACD技术指标",
        "parameters": [
            {
                "name": "fast_period",
                "label": "快线周期",
                "type": "integer",
                "required": True,
                "default": 12,
                "description": "MACD快线周期"
            },
            {
                "name": "slow_period",
                "label": "慢线周期",
                "type": "integer",
                "required": True,
                "default": 26,
                "description": "MACD慢线周期"
            },
            {
                "name": "signal_period",
                "label": "信号周期",
                "type": "integer",
                "required": True,
                "default": 9,
                "description": "MACD信号周期"
            }
        ]
    },
    
    # 条件组件
    "price_condition": {
        "id": "price_condition",
        "name": "价格条件",
        "type": "CONDITION",
        "description": "价格满足特定条件",
        "parameters": [
            {
                "name": "condition",
                "label": "条件",
                "type": "select",
                "options": ["大于", "小于", "等于"],
                "required": True,
                "description": "价格条件"
            },
            {
                "name": "price",
                "label": "价格",
                "type": "float",
                "required": True,
                "description": "目标价格"
            }
        ]
    },
    
    # 交易操作组件
    "order": {
        "id": "order",
        "name": "下单",
        "type": "OPERATION",
        "description": "执行交易操作",
        "parameters": [
            {
                "name": "action",
                "label": "操作",
                "type": "select",
                "options": ["买入", "卖出"],
                "required": True,
                "description": "交易动作"
            },
            {
                "name": "amount",
                "label": "数量",
                "type": "integer",
                "required": True,
                "description": "交易数量"
            }
        ]
    },
    
    # 输出组件
    "performance": {
        "id": "performance",
        "name": "绩效分析",
        "type": "OUTPUT",
        "description": "计算策略绩效指标",
        "parameters": [
            {
                "name": "metrics",
                "label": "指标",
                "type": "select",
                "options": ["收益率", "夏普比率", "最大回撤"],
                "required": True,
                "multiple": True,
                "description": "选择要计算的绩效指标"
            }
        ]
    }
}

def get_all_components() -> Dict[str, Any]:
    """
    获取所有可用的策略组件
    """
    return {
        "component_types": COMPONENT_TYPES,
        "components": BASIC_COMPONENTS
    } 