from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field

# 投资组合基本模型
class PortfolioBase(BaseModel):
    name: str
    description: Optional[str] = None
    initial_capital: float = 1000000.0

# 创建投资组合
class PortfolioCreate(PortfolioBase):
    pass

# 更新投资组合
class PortfolioUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    current_capital: Optional[float] = None
    total_profit: Optional[float] = None
    profit_ratio: Optional[float] = None

# 持仓基本模型
class PositionBase(BaseModel):
    stock_code: str
    quantity: int
    cost_price: float
    current_price: float
    profit: float
    profit_ratio: float

# 创建持仓
class PositionCreate(PositionBase):
    portfolio_id: int

# 更新持仓
class PositionUpdate(BaseModel):
    quantity: Optional[int] = None
    cost_price: Optional[float] = None
    current_price: Optional[float] = None

# 数据库中的持仓
class PositionInDB(PositionBase):
    id: int
    portfolio_id: int
    stock_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True
    }

# 交易记录基本模型
class TradeBase(BaseModel):
    stock_code: str
    trade_type: str  # 'BUY' or 'SELL'
    quantity: int
    price: float
    amount: float
    commission: float
    trade_time: datetime

# 创建交易记录
class TradeCreate(TradeBase):
    portfolio_id: int

# 数据库中的交易记录
class TradeInDB(TradeBase):
    id: int
    portfolio_id: int
    stock_id: int
    created_at: datetime

    model_config = {
        "from_attributes": True
    }

# 数据库中的投资组合
class PortfolioInDB(PortfolioBase):
    id: int
    user_id: int
    current_capital: float
    total_profit: float = 0.0
    profit_ratio: float = 0.0
    created_at: datetime
    updated_at: Optional[datetime] = None
    positions: List[PositionInDB] = []
    trades: List[TradeInDB] = []

    model_config = {
        "from_attributes": True
    }

# API返回的投资组合信息
class Portfolio(PortfolioBase):
    id: int
    user_id: int
    current_capital: float
    total_profit: float = 0.0
    profit_ratio: float = 0.0
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True
    }

# API返回的持仓信息
class Position(PositionBase):
    id: int
    portfolio_id: int
    stock_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True
    }

# API返回的交易记录
class Trade(TradeBase):
    id: int
    portfolio_id: int
    stock_id: int
    created_at: datetime

    model_config = {
        "from_attributes": True
    }

# 带有持仓和交易记录的完整投资组合信息
class PortfolioWithPositionsAndTrades(Portfolio):
    positions: List[Position] = []
    trades: List[Trade] = [] 