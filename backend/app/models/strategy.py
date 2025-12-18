from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database import Base

class Strategy(Base):
    __tablename__ = "strategies"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name = Column(String(100), index=True, comment="策略名称")
    description = Column(Text, comment="策略描述")
    code = Column(Text, comment="策略代码")
    visual_config = Column(JSON, nullable=True, comment="可视化策略的JSON配置")
    is_visual = Column(Boolean, default=False, comment="是否为可视化策略")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, comment="创建时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=True, comment="更新时间")
    
    # 关联
    user = relationship("User", backref="strategies")
    backtest_records = relationship("BacktestRecord", back_populates="strategy", cascade="all, delete-orphan")

class BacktestRecord(Base):
    __tablename__ = "backtest_records"

    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(Integer, ForeignKey("strategies.id", ondelete="CASCADE"), index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    initial_capital = Column(Float, nullable=False)
    final_capital = Column(Float, nullable=True)
    total_returns = Column(Float, nullable=True)
    annual_returns = Column(Float, nullable=True)
    max_drawdown = Column(Float, nullable=True)
    commission_rate = Column(Float, default=0.0003, nullable=False)
    slippage = Column(Float, default=0.0001, nullable=False)
    benchmark = Column(String(20), default="000300.SH", nullable=False)
    status = Column(String(20), default="pending")  # pending, running, completed, failed
    error_message = Column(Text, nullable=True)
    start_time = Column(DateTime(timezone=True), nullable=True)
    end_time = Column(DateTime(timezone=True), nullable=True)
    sharpe_ratio = Column(Float, nullable=True)
    information_ratio = Column(Float, nullable=True)
    excess_returns = Column(Float, nullable=True)
    chart_path = Column(String(255), nullable=True)
    base64_image = Column(Text, nullable=True, comment="Base64编码的图片数据")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # 关联
    strategy = relationship("Strategy", back_populates="backtest_records")
    user = relationship("User", backref="backtest_records")
    trades = relationship("TradeRecord", back_populates="backtest", cascade="all, delete-orphan")

class TradeRecord(Base):
    __tablename__ = "trade_records"

    id = Column(Integer, primary_key=True, index=True)
    backtest_id = Column(Integer, ForeignKey("backtest_records.id", ondelete="CASCADE"), index=True)
    timestamp = Column(DateTime, nullable=False)
    symbol = Column(String(20), nullable=False)
    direction = Column(String(10), nullable=False)  # buy, sell
    price = Column(Float, nullable=False)
    volume = Column(Float, nullable=False)
    amount = Column(Float, nullable=False)
    commission = Column(Float, default=0.0)
    pnl = Column(Float, nullable=True)
    
    # 关联
    backtest = relationship("BacktestRecord", back_populates="trades") 