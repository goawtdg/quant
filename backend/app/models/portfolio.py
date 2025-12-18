from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database import Base

class Portfolio(Base):
    __tablename__ = "portfolios"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name = Column(String(100), index=True, comment="组合名称")
    description = Column(Text, comment="组合描述")
    initial_capital = Column(Float, default=1000000.0, comment="初始资金")
    current_capital = Column(Float, comment="当前资金")
    total_profit = Column(Float, default=0.0, comment="总盈利")
    profit_ratio = Column(Float, default=0.0, comment="盈利比例")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), comment="更新时间")
    
    # 关联
    user = relationship("User", backref="portfolios")
    positions = relationship("Position", back_populates="portfolio", cascade="all, delete-orphan")
    trades = relationship("Trade", back_populates="portfolio", cascade="all, delete-orphan")

class Position(Base):
    __tablename__ = "positions"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id", ondelete="CASCADE"), index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), index=True)
    quantity = Column(Integer, default=0, comment="持仓数量")
    average_cost = Column(Float, comment="平均成本")
    current_price = Column(Float, comment="当前价格")
    market_value = Column(Float, comment="市值")
    profit = Column(Float, default=0.0, comment="盈利金额")
    profit_ratio = Column(Float, default=0.0, comment="盈利比例")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), comment="更新时间")
    
    # 关联
    portfolio = relationship("Portfolio", back_populates="positions")
    stock = relationship("Stock")

class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id", ondelete="CASCADE"), index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), index=True)
    trade_date = Column(DateTime, index=True, comment="交易日期")
    direction = Column(String(10), comment="方向：buy, sell")
    price = Column(Float, comment="交易价格")
    quantity = Column(Integer, comment="交易数量")
    amount = Column(Float, comment="交易金额")
    commission = Column(Float, comment="手续费")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    
    # 关联
    portfolio = relationship("Portfolio", back_populates="trades")
    stock = relationship("Stock") 