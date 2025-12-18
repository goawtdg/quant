from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Any, Optional, Dict
from datetime import date, datetime, timedelta
import pandas as pd
import tushare as ts
import logging

from ..database import get_db
from ..models.user import User
from ..models.stock import Stock, StockPrice
from ..schemas.stock import (
    Stock as StockSchema,
    StockCreate,
    StockUpdate,
    StockPrice as StockPriceSchema,
    StockPriceCreate,
    StockWithPrices
)
from .auth import get_current_active_user
from ..utils.data import get_stock_data
from ..core.config import settings

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

# 预定义的热门股票列表
DEFAULT_STOCKS = [
    {"code": "000001.SZ", "name": "平安银行"},
    {"code": "000002.SZ", "name": "万科A"},
    {"code": "000063.SZ", "name": "中兴通讯"},
    {"code": "000333.SZ", "name": "美的集团"},
    {"code": "000651.SZ", "name": "格力电器"},
    {"code": "000858.SZ", "name": "五粮液"},
    {"code": "600036.SH", "name": "招商银行"},
    {"code": "600276.SH", "name": "恒瑞医药"},
    {"code": "600519.SH", "name": "贵州茅台"},
    {"code": "601318.SH", "name": "中国平安"},
    {"code": "601398.SH", "name": "工商银行"},
    {"code": "601939.SH", "name": "建设银行"},
    {"code": "601988.SH", "name": "中国银行"},
    {"code": "600000.SH", "name": "浦发银行"},
    {"code": "600030.SH", "name": "中信证券"}
]

@router.get("/test-auth")
def test_auth(current_user: User = Depends(get_current_active_user)):
    """测试认证是否正常工作"""
    return {
        "message": "认证成功",
        "user_id": current_user.id,
        "username": current_user.username,
        "is_active": current_user.is_active
    }

@router.get("/public")
def get_public_stocks():
    """获取公开的股票列表（不需要认证）"""
    return DEFAULT_STOCKS

@router.get("/debug")
def debug_endpoint():
    """调试端点，不依赖任何依赖项"""
    return {
        "message": "调试端点正常",
        "timestamp": datetime.now().isoformat(),
        "status": "ok"
    }

@router.get("/debug-db")
def debug_db(db: Session = Depends(get_db)):
    """调试数据库连接"""
    try:
        # 尝试执行一个简单的查询
        result = db.execute("SELECT 1 as test")
        test_value = result.scalar()
        return {
            "message": "数据库连接正常",
            "test_query_result": test_value,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "message": "数据库连接失败",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

@router.get("/simple")
def get_simple_stocks():
    """简化的股票列表端点，不依赖数据库和认证"""
    return DEFAULT_STOCKS

@router.get("/", response_model=List[Dict[str, str]])
def get_stocks():
    """
    获取可用的股票列表
    
    返回一个股票列表，包含股票代码和名称
    """
    # 直接返回预定义列表，不依赖任何外部服务
    return DEFAULT_STOCKS

@router.get("/search", response_model=List[Dict[str, str]])
def search_stocks(query: str):
    """
    搜索股票
    
    根据股票代码或名称搜索股票
    """
    # 验证查询参数
    if not query or not query.strip():
        return []
    
    query = query.strip()
    
    # 从预定义列表中搜索
    filtered_stocks = [
        stock for stock in DEFAULT_STOCKS
        if query.lower() in stock["code"].lower() or query.lower() in stock["name"].lower()
    ]
    
    return filtered_stocks[:20]

@router.post("/", response_model=StockSchema)
def create_stock(
    stock_in: StockCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    创建新股票（需要管理员权限）
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="只有管理员才能添加股票"
        )
    
    # 检查股票代码是否已存在
    db_stock = db.query(Stock).filter(Stock.code == stock_in.code).first()
    if db_stock:
        raise HTTPException(
            status_code=400,
            detail=f"股票代码 {stock_in.code} 已存在"
        )
    
    # 创建新股票
    stock = Stock(
        code=stock_in.code,
        name=stock_in.name,
        industry=stock_in.industry,
        market=stock_in.market
    )
    db.add(stock)
    db.commit()
    db.refresh(stock)
    return stock

@router.get("/{stock_id}", response_model=StockSchema)
def get_stock(
    stock_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    通过ID获取股票信息
    """
    stock = db.query(Stock).filter(Stock.id == stock_id).first()
    if not stock:
        raise HTTPException(
            status_code=404,
            detail="股票未找到"
        )
    return stock

@router.put("/{stock_id}", response_model=StockSchema)
def update_stock(
    stock_id: int,
    stock_in: StockUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    更新股票信息（需要管理员权限）
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="只有管理员才能更新股票信息"
        )
    
    stock = db.query(Stock).filter(Stock.id == stock_id).first()
    if not stock:
        raise HTTPException(
            status_code=404,
            detail="股票未找到"
        )
    
    update_data = stock_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(stock, field, value)
    
    db.add(stock)
    db.commit()
    db.refresh(stock)
    return stock

@router.delete("/{stock_id}")
def delete_stock(
    stock_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    删除股票（需要管理员权限）
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="只有管理员才能删除股票"
        )
    
    stock = db.query(Stock).filter(Stock.id == stock_id).first()
    if not stock:
        raise HTTPException(
            status_code=404,
            detail="股票未找到"
        )
    
    db.delete(stock)
    db.commit()
    return {"message": f"股票 {stock.code} {stock.name} 已成功删除"}

@router.get("/{stock_id}/prices", response_model=List[StockPriceSchema])
def get_stock_prices(
    stock_id: int,
    db: Session = Depends(get_db),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    limit: int = Query(100, le=1000),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    获取股票价格历史数据
    """
    # 验证股票是否存在
    stock = db.query(Stock).filter(Stock.id == stock_id).first()
    if not stock:
        raise HTTPException(
            status_code=404,
            detail="股票未找到"
        )
    
    # 查询股票价格
    query = db.query(StockPrice).filter(StockPrice.stock_id == stock_id)
    
    # 应用日期过滤
    if start_date:
        query = query.filter(StockPrice.date >= start_date)
    if end_date:
        query = query.filter(StockPrice.date <= end_date)
    
    # 按日期排序并限制结果数量
    prices = query.order_by(StockPrice.date.desc()).limit(limit).all()
    return prices

@router.post("/{stock_id}/prices", response_model=StockPriceSchema)
def create_stock_price(
    stock_id: int,
    price_in: StockPriceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    添加股票价格数据（需要管理员权限）
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="只有管理员才能添加股票价格数据"
        )
    
    # 验证股票是否存在
    stock = db.query(Stock).filter(Stock.id == stock_id).first()
    if not stock:
        raise HTTPException(
            status_code=404,
            detail="股票未找到"
        )
    
    # 检查该日期的价格数据是否已存在
    existing_price = (
        db.query(StockPrice)
        .filter(
            StockPrice.stock_id == stock_id,
            StockPrice.date == price_in.date
        )
        .first()
    )
    
    if existing_price:
        raise HTTPException(
            status_code=400,
            detail=f"该日期 {price_in.date} 的价格数据已存在"
        )
    
    # 创建新的价格数据
    price = StockPrice(
        stock_id=stock_id,
        date=price_in.date,
        open=price_in.open,
        high=price_in.high,
        low=price_in.low,
        close=price_in.close,
        volume=price_in.volume,
        amount=price_in.amount
    )
    
    db.add(price)
    db.commit()
    db.refresh(price)
    return price

@router.get("/realtime/{stock_code}")
def get_realtime_stock_data(
    stock_code: str,
    days: int = Query(30, description="获取多少天的历史数据"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    获取实时股票数据，使用外部API
    """
    try:
        # 设置日期范围
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # 使用我们的get_stock_data函数获取数据
        df = get_stock_data(stock_code, start_date, end_date)
        
        if df is None or df.empty:
            raise HTTPException(
                status_code=404,
                detail=f"无法获取股票 {stock_code} 的数据"
            )
            
        # 计算技术指标
        df['ma5'] = df['close'].rolling(window=5).mean()
        df['ma10'] = df['close'].rolling(window=10).mean()
        df['ma20'] = df['close'].rolling(window=20).mean()
        df['ma60'] = df['close'].rolling(window=60).mean()
        
        # 转换为JSON格式
        result = []
        for date, row in df.iterrows():
            result.append({
                "date": date.strftime("%Y-%m-%d"),
                "open": float(row["open"]),
                "high": float(row["high"]),
                "low": float(row["low"]),
                "close": float(row["close"]),
                "volume": float(row["volume"]),
                "ma5": float(row["ma5"]) if not pd.isna(row["ma5"]) else None,
                "ma10": float(row["ma10"]) if not pd.isna(row["ma10"]) else None,
                "ma20": float(row["ma20"]) if not pd.isna(row["ma20"]) else None,
                "ma60": float(row["ma60"]) if not pd.isna(row["ma60"]) else None
            })
            
        return {
            "stock_code": stock_code,
            "data": result,
            "data_source": "real_time_api"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"获取实时数据失败: {str(e)}"
        ) 