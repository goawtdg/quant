from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class TradeRecord(BaseModel):
    id: int
    backtest_id: int
    stock_code: str
    trade_date: datetime
    trade_type: str  # 'BUY' or 'SELL'
    price: float
    quantity: int
    total_amount: float
    created_at: datetime

    model_config = {
        "from_attributes": True
    } 