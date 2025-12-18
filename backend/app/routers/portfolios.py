from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Any, Optional
from datetime import datetime


from ..database import get_db
from ..models.user import User
from ..models.portfolio import Portfolio, Position, Trade
from ..models.stock import Stock
from ..schemas.portfolio import (
    Portfolio as PortfolioSchema,
    PortfolioCreate,
    PortfolioUpdate,
    Position as PositionSchema,
    PositionCreate,
    PositionUpdate,
    Trade as TradeSchema,
    TradeCreate,
    PortfolioWithPositionsAndTrades
)
from .auth import get_current_active_user

router = APIRouter()

# 投资组合相关路由
@router.get("/", response_model=List[PortfolioSchema])
def get_portfolios(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    name: Optional[str] = None,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    获取用户的投资组合列表
    """
    query = db.query(Portfolio).filter(Portfolio.user_id == current_user.id)
    
    # 应用过滤条件
    if name:
        query = query.filter(Portfolio.name.like(f"%{name}%"))
    
    # 应用分页
    portfolios = query.offset(skip).limit(limit).all()
    return portfolios

@router.post("/", response_model=PortfolioSchema)
def create_portfolio(
    portfolio_in: PortfolioCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    创建新投资组合
    """
    portfolio = Portfolio(
        user_id=current_user.id,
        name=portfolio_in.name,
        description=portfolio_in.description,
        initial_capital=portfolio_in.initial_capital,
        current_capital=portfolio_in.initial_capital
    )
    db.add(portfolio)
    db.commit()
    db.refresh(portfolio)
    return portfolio

@router.get("/{portfolio_id}", response_model=PortfolioWithPositionsAndTrades)
def get_portfolio(
    portfolio_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    获取投资组合详情，包括持仓和交易记录
    """
    portfolio = db.query(Portfolio).filter(
        Portfolio.id == portfolio_id,
        Portfolio.user_id == current_user.id
    ).first()
    
    if not portfolio:
        raise HTTPException(
            status_code=404,
            detail="投资组合未找到或无权访问"
        )
    
    return portfolio

@router.put("/{portfolio_id}", response_model=PortfolioSchema)
def update_portfolio(
    portfolio_id: int,
    portfolio_in: PortfolioUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    更新投资组合信息
    """
    portfolio = db.query(Portfolio).filter(
        Portfolio.id == portfolio_id,
        Portfolio.user_id == current_user.id
    ).first()
    
    if not portfolio:
        raise HTTPException(
            status_code=404,
            detail="投资组合未找到或无权访问"
        )
    
    update_data = portfolio_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(portfolio, field, value)
    
    db.add(portfolio)
    db.commit()
    db.refresh(portfolio)
    return portfolio

@router.delete("/{portfolio_id}")
def delete_portfolio(
    portfolio_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    删除投资组合
    """
    portfolio = db.query(Portfolio).filter(
        Portfolio.id == portfolio_id,
        Portfolio.user_id == current_user.id
    ).first()
    
    if not portfolio:
        raise HTTPException(
            status_code=404,
            detail="投资组合未找到或无权访问"
        )
    
    db.delete(portfolio)
    db.commit()
    return {"message": f"投资组合 '{portfolio.name}' 已成功删除"}

# 持仓相关路由
@router.get("/{portfolio_id}/positions", response_model=List[PositionSchema])
def get_positions(
    portfolio_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    获取投资组合的持仓列表
    """
    # 检查投资组合是否存在
    portfolio = db.query(Portfolio).filter(
        Portfolio.id == portfolio_id,
        Portfolio.user_id == current_user.id
    ).first()
    
    if not portfolio:
        raise HTTPException(
            status_code=404,
            detail="投资组合未找到或无权访问"
        )
    
    # 获取持仓列表
    positions = db.query(Position).filter(Position.portfolio_id == portfolio_id).all()
    return positions

@router.post("/{portfolio_id}/positions", response_model=PositionSchema)
def create_position(
    portfolio_id: int,
    position_in: PositionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    添加持仓
    """
    # 检查投资组合是否存在
    portfolio = db.query(Portfolio).filter(
        Portfolio.id == portfolio_id,
        Portfolio.user_id == current_user.id
    ).first()
    
    if not portfolio:
        raise HTTPException(
            status_code=404,
            detail="投资组合未找到或无权访问"
        )
    
    # 检查股票是否存在
    stock = db.query(Stock).filter(Stock.id == position_in.stock_id).first()
    if not stock:
        raise HTTPException(
            status_code=404,
            detail="股票未找到"
        )
    
    # 检查是否已有该股票的持仓
    existing_position = db.query(Position).filter(
        Position.portfolio_id == portfolio_id,
        Position.stock_id == position_in.stock_id
    ).first()
    
    if existing_position:
        raise HTTPException(
            status_code=400,
            detail=f"已有股票 {stock.code} 的持仓，请使用更新接口"
        )
    
    # 计算持仓市值
    market_value = position_in.quantity * position_in.current_price
    
    # 创建新持仓
    position = Position(
        portfolio_id=portfolio_id,
        stock_id=position_in.stock_id,
        quantity=position_in.quantity,
        average_cost=position_in.average_cost,
        current_price=position_in.current_price,
        market_value=market_value,
        profit=(position_in.current_price - position_in.average_cost) * position_in.quantity,
        profit_ratio=(position_in.current_price / position_in.average_cost - 1) * 100 if position_in.average_cost > 0 else 0
    )
    
    db.add(position)
    db.commit()
    db.refresh(position)
    return position

@router.put("/{portfolio_id}/positions/{position_id}", response_model=PositionSchema)
def update_position(
    portfolio_id: int,
    position_id: int,
    position_in: PositionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    更新持仓信息
    """
    # 检查投资组合是否存在
    portfolio = db.query(Portfolio).filter(
        Portfolio.id == portfolio_id,
        Portfolio.user_id == current_user.id
    ).first()
    
    if not portfolio:
        raise HTTPException(
            status_code=404,
            detail="投资组合未找到或无权访问"
        )
    
    # 检查持仓是否存在
    position = db.query(Position).filter(
        Position.id == position_id,
        Position.portfolio_id == portfolio_id
    ).first()
    
    if not position:
        raise HTTPException(
            status_code=404,
            detail="持仓未找到"
        )
    
    update_data = position_in.dict(exclude_unset=True)
    
    # 更新持仓信息
    for field, value in update_data.items():
        setattr(position, field, value)
    
    # 重新计算市值和盈亏
    if "current_price" in update_data or "quantity" in update_data:
        position.market_value = position.quantity * position.current_price
        position.profit = (position.current_price - position.average_cost) * position.quantity
        position.profit_ratio = (position.current_price / position.average_cost - 1) * 100 if position.average_cost > 0 else 0
    
    db.add(position)
    db.commit()
    db.refresh(position)
    return position

@router.delete("/{portfolio_id}/positions/{position_id}")
def delete_position(
    portfolio_id: int,
    position_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    删除持仓
    """
    # 检查投资组合是否存在
    portfolio = db.query(Portfolio).filter(
        Portfolio.id == portfolio_id,
        Portfolio.user_id == current_user.id
    ).first()
    
    if not portfolio:
        raise HTTPException(
            status_code=404,
            detail="投资组合未找到或无权访问"
        )
    
    # 检查持仓是否存在
    position = db.query(Position).filter(
        Position.id == position_id,
        Position.portfolio_id == portfolio_id
    ).first()
    
    if not position:
        raise HTTPException(
            status_code=404,
            detail="持仓未找到"
        )
    
    db.delete(position)
    db.commit()
    return {"message": "持仓已成功删除"}

# 交易相关路由
@router.get("/{portfolio_id}/trades", response_model=List[TradeSchema])
def get_trades(
    portfolio_id: int,
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    获取投资组合的交易记录
    """
    # 检查投资组合是否存在
    portfolio = db.query(Portfolio).filter(
        Portfolio.id == portfolio_id,
        Portfolio.user_id == current_user.id
    ).first()
    
    if not portfolio:
        raise HTTPException(
            status_code=404,
            detail="投资组合未找到或无权访问"
        )
    
    # 查询交易记录
    query = db.query(Trade).filter(Trade.portfolio_id == portfolio_id)
    
    # 应用日期过滤
    if start_date:
        query = query.filter(Trade.trade_date >= start_date)
    if end_date:
        query = query.filter(Trade.trade_date <= end_date)
    
    # 按交易日期排序并分页
    trades = query.order_by(Trade.trade_date.desc()).offset(skip).limit(limit).all()
    return trades

@router.post("/{portfolio_id}/trades", response_model=TradeSchema)
def create_trade(
    portfolio_id: int,
    trade_in: TradeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    添加交易记录并更新持仓和账户余额
    """
    # 检查投资组合是否存在
    portfolio = db.query(Portfolio).filter(
        Portfolio.id == portfolio_id,
        Portfolio.user_id == current_user.id
    ).first()
    
    if not portfolio:
        raise HTTPException(
            status_code=404,
            detail="投资组合未找到或无权访问"
        )
    
    # 检查股票是否存在
    stock = db.query(Stock).filter(Stock.id == trade_in.stock_id).first()
    if not stock:
        raise HTTPException(
            status_code=404,
            detail="股票未找到"
        )
    
    # 创建交易记录
    trade = Trade(
        portfolio_id=portfolio_id,
        stock_id=trade_in.stock_id,
        trade_date=trade_in.trade_date,
        direction=trade_in.direction,
        price=trade_in.price,
        quantity=trade_in.quantity,
        amount=trade_in.amount,
        commission=trade_in.commission
    )
    
    db.add(trade)
    
    # 更新持仓
    position = db.query(Position).filter(
        Position.portfolio_id == portfolio_id,
        Position.stock_id == trade_in.stock_id
    ).first()
    
    # 计算交易后的账户余额
    total_cost = trade_in.amount + trade_in.commission
    
    if trade_in.direction == "buy":
        # 检查账户余额是否足够
        if portfolio.current_capital < total_cost:
            raise HTTPException(
                status_code=400,
                detail="账户余额不足"
            )
        
        # 更新账户余额
        portfolio.current_capital -= total_cost
        
        if position:
            # 更新现有持仓
            new_quantity = position.quantity + trade_in.quantity
            new_cost = (position.average_cost * position.quantity + trade_in.price * trade_in.quantity) / new_quantity
            
            position.quantity = new_quantity
            position.average_cost = new_cost
            position.current_price = trade_in.price
            position.market_value = position.quantity * position.current_price
            position.profit = (position.current_price - position.average_cost) * position.quantity
            position.profit_ratio = (position.current_price / position.average_cost - 1) * 100 if position.average_cost > 0 else 0
            
            db.add(position)
        else:
            # 创建新持仓
            new_position = Position(
                portfolio_id=portfolio_id,
                stock_id=trade_in.stock_id,
                quantity=trade_in.quantity,
                average_cost=trade_in.price,
                current_price=trade_in.price,
                market_value=trade_in.quantity * trade_in.price,
                profit=0,
                profit_ratio=0
            )
            
            db.add(new_position)
    
    elif trade_in.direction == "sell":
        if not position:
            raise HTTPException(
                status_code=400,
                detail="没有该股票的持仓"
            )
        
        if position.quantity < trade_in.quantity:
            raise HTTPException(
                status_code=400,
                detail="持仓数量不足"
            )
        
        # 更新账户余额
        portfolio.current_capital += total_cost
        
        # 更新持仓
        position.quantity -= trade_in.quantity
        position.current_price = trade_in.price
        
        if position.quantity == 0:
            # 如果卖光了，删除持仓
            db.delete(position)
        else:
            # 否则更新市值和盈亏
            position.market_value = position.quantity * position.current_price
            position.profit = (position.current_price - position.average_cost) * position.quantity
            position.profit_ratio = (position.current_price / position.average_cost - 1) * 100 if position.average_cost > 0 else 0
            
            db.add(position)
        
        # 更新投资组合的总盈利
        trade_profit = (trade_in.price - position.average_cost) * trade_in.quantity - trade_in.commission
        portfolio.total_profit += trade_profit
        portfolio.profit_ratio = portfolio.total_profit / portfolio.initial_capital * 100
    
    db.add(portfolio)
    db.commit()
    db.refresh(trade)
    
    return trade 