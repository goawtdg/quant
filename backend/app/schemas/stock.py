from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, Field

# 股票基本模型
class StockBase(BaseModel):
    code: str
    name: str
    industry: Optional[str] = None
    market: Optional[str] = None

# 创建股票时使用的模型
class StockCreate(StockBase):
    pass

# 更新股票信息
class StockUpdate(StockBase):
    code: Optional[str] = None
    name: Optional[str] = None
    industry: Optional[str] = None
    market: Optional[str] = None

# 股票价格基本模型
class StockPriceBase(BaseModel):
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: Optional[float] = None

# 创建股票价格记录
class StockPriceCreate(StockPriceBase):
    stock_id: int

# 股票价格数据库模型
class StockPriceInDB(StockPriceBase):
    id: int
    stock_id: int

    class Config:
        orm_mode = True

# API返回的股票价格数据
class StockPrice(StockPriceBase):
    id: int
    
    class Config:
        orm_mode = True

# API返回的完整股票信息
class Stock(StockBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    prices: List[StockPrice] = []
    
    class Config:
        orm_mode = True

# 带有历史价格数据的股票信息
class StockWithPrices(Stock):
    prices: List[StockPrice] 