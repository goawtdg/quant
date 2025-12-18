from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from .trade import TradeRecord

# 策略基础模型
class StrategyBase(BaseModel):
    name: str
    description: Optional[str] = None
    code: Optional[str] = None
    visual_config: Optional[Dict[str, Any]] = None
    is_visual: bool = False

# 创建策略时的模型
class StrategyCreate(StrategyBase):
    pass

# 更新策略时的模型
class StrategyUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    code: Optional[str] = None
    visual_config: Optional[Dict[str, Any]] = None
    is_visual: Optional[bool] = None

# 数据库中的策略
class StrategyInDB(StrategyBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True
    }

# API返回的策略信息
class Strategy(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    code: Optional[str] = None
    is_visual: bool = False
    visual_config: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime
    user_id: int

    model_config = {
        "from_attributes": True
    }

# 为保持与原来schemas.py一致
class StrategyResponse(StrategyBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    is_visual: Optional[bool] = False
    visual_config: Optional[Dict[str, Any]] = None

    model_config = {
        "from_attributes": True
    }

# 回测基础模型
class BacktestBase(BaseModel):
    strategy_id: int
    start_date: datetime
    end_date: datetime
    initial_capital: float
    commission_rate: float = 0.0003
    slippage: float = 0.0001
    benchmark: str = "000300.SH"

# 创建回测时的模型
class BacktestCreate(BacktestBase):
    pass

# 更新回测时的模型
class BacktestUpdate(BaseModel):
    final_capital: Optional[float] = None
    total_returns: Optional[float] = None
    annual_returns: Optional[float] = None
    max_drawdown: Optional[float] = None
    sharpe_ratio: Optional[float] = None
    status: Optional[str] = None

# 数据库中的回测
class BacktestInDB(BacktestBase):
    id: int
    user_id: int
    final_capital: Optional[float] = None
    total_returns: Optional[float] = None
    annual_returns: Optional[float] = None
    max_drawdown: Optional[float] = None
    sharpe_ratio: Optional[float] = None
    status: str = "pending"
    created_at: datetime

    model_config = {
        "from_attributes": True
    }

# API返回的回测信息
class Backtest(BaseModel):
    id: int
    strategy_id: int
    user_id: int
    start_date: datetime
    end_date: datetime
    initial_capital: float
    final_capital: Optional[float] = None
    total_returns: Optional[float] = None
    annual_returns: Optional[float] = None
    max_drawdown: Optional[float] = None
    status: str = "pending"
    created_at: datetime

    model_config = {
        "from_attributes": True
    }

# 带有交易记录的完整回测信息
class BacktestWithTrades(Backtest):
    trades: List[TradeRecord] = []
    result_data: Optional[Dict[str, Any]] = None

# 回测结果
class BacktestResult(BaseModel):
    strategy_id: int
    backtest_id: int
    user_id: int
    start_date: datetime
    end_date: datetime
    initial_capital: float
    final_capital: Optional[float] = None
    total_returns: Optional[float] = None
    annual_returns: Optional[float] = None
    max_drawdown: Optional[float] = None
    status: str
    trades: List[TradeRecord] = []
    performance_data: Optional[Dict[str, Any]] = None

    model_config = {
        "from_attributes": True
    }

# 可视化策略相关模型
class VisualComponentParameter(BaseModel):
    name: str
    value: Any

class VisualComponentNode(BaseModel):
    id: str
    component_type: str
    component_id: str
    position: Dict[str, float]
    parameters: Dict[str, Any] = {}

class VisualComponentEdge(BaseModel):
    id: str
    source: str
    source_handle: str
    target: str
    target_handle: str

class VisualStrategyConfig(BaseModel):
    nodes: List[VisualComponentNode]
    edges: List[VisualComponentEdge]

class VisualStrategySchema(BaseModel):
    name: str
    description: Optional[str] = None
    visual_config: VisualStrategyConfig 

class BacktestRecord(BaseModel):
    id: int
    strategy_id: int
    user_id: int
    start_date: datetime
    end_date: datetime
    initial_capital: float
    final_capital: float
    total_returns: float
    annual_returns: Optional[float] = None
    max_drawdown: float
    trades: List[TradeRecord] = []
    
    model_config = {
        "from_attributes": True
    }

class Parameter(BaseModel):
    name: str
    type: str
    description: str
    required: bool = True
    default: Optional[Any] = None

class Component(BaseModel):
    id: str
    name: str
    type: str
    description: str
    parameters: List[Parameter]

# 回测响应模型
class BacktestResponse(BaseModel):
    id: int
    strategy_id: int
    status: str
    message: str
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    initial_capital: Optional[float] = None
    final_capital: Optional[float] = None
    total_returns: Optional[float] = None
    annual_returns: Optional[float] = None
    max_drawdown: Optional[float] = None
    equity_curve: Optional[List[Dict[str, Any]]] = []
    chart_path: Optional[str] = None
    base64_image: Optional[str] = None
    chart_base64: Optional[str] = None  # 添加前端期望的字段名

    model_config = {
        "from_attributes": True
    }

# 交易记录基础模型
class TradeRecordBase(BaseModel):
    stock_code: str
    trade_date: datetime
    trade_type: str  # 'BUY' or 'SELL'
    price: float
    quantity: int
    total_amount: float

# 创建交易记录时的模型
class TradeRecordCreate(TradeRecordBase):
    backtest_id: int

# 数据库中的交易记录
class TradeRecordInDB(TradeRecordBase):
    id: int
    backtest_id: int
    created_at: datetime

    model_config = {
        "from_attributes": True
    } 