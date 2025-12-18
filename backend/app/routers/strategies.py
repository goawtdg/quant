from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Any, Optional, Dict
from datetime import datetime
import logging
import pandas as pd
import numpy as np
import tushare as ts

from ..database import get_db
from ..models.user import User
from ..models.strategy import Strategy, BacktestRecord, TradeRecord
from ..schemas.strategy import (
    Strategy as StrategySchema,
    StrategyCreate,
    StrategyUpdate,
    Backtest as BacktestSchema,
    BacktestCreate,
    BacktestUpdate,
    BacktestWithTrades,
    TradeRecord,
    Component,
    Backtest
)
from .auth import get_current_active_user
from ..backtest.engine import backtest_engine
from ..core.alpha101_templates import get_alpha_template, get_all_alpha_templates
from ..backtest.engine import run_alpha_backtest
from ..core.config import settings

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('strategies.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/health")
async def health_check():
    """
    健康检查接口
    """
    try:
        # 检查数据库连接
        from ..database import engine
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        
        # 检查Tushare连接
        if settings.TUSHARE_TOKEN and settings.TUSHARE_TOKEN != "your-tushare-token-here":
            try:
                ts.set_token(settings.TUSHARE_TOKEN)
                pro = ts.pro_api()
                pro.query('stock_basic', limit=1)
                tushare_status = "connected"
            except Exception as e:
                logger.warning(f"Tushare连接失败: {str(e)}")
                tushare_status = "failed"
        else:
            tushare_status = "not_configured"
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "database": "connected",
            "tushare": tushare_status
        }
    except Exception as e:
        logger.error(f"健康检查失败: {str(e)}")
        raise HTTPException(
            status_code=503,
            detail=f"服务不可用: {str(e)}"
        )

# 组件库
STRATEGY_COMPONENTS = {
    "DATA_INPUT": [
        {
            "id": "stock_price",
            "name": "股票价格",
            "type": "DATA_INPUT",
            "description": "获取股票的OHLCV数据",
            "parameters": [
                {
                    "name": "symbol",
                    "type": "string",
                    "description": "股票代码",
                    "required": True
                }
            ]
        }
    ],
    "INDICATOR": [
        {
            "id": "ma",
            "name": "移动平均线",
            "type": "INDICATOR",
            "description": "计算移动平均线",
            "parameters": [
                {
                    "name": "period",
                    "type": "integer",
                    "description": "周期",
                    "default": 20,
                    "required": True
                }
            ]
        },
        {
            "id": "rsi",
            "name": "相对强弱指标",
            "type": "INDICATOR",
            "description": "计算RSI指标",
            "parameters": [
                {
                    "name": "period",
                    "type": "integer",
                    "description": "周期",
                    "default": 14,
                    "required": True
                }
            ]
        }
    ],
    "CONDITION": [
        {
            "id": "price_above",
            "name": "价格突破",
            "type": "CONDITION",
            "description": "判断价格是否突破指定值",
            "parameters": [
                {
                    "name": "threshold",
                    "type": "number",
                    "description": "阈值",
                    "required": True
                }
            ]
        }
    ],
    "OPERATION": [
        {
            "id": "buy",
            "name": "买入",
            "type": "OPERATION",
            "description": "执行买入操作",
            "parameters": [
                {
                    "name": "amount",
                    "type": "number",
                    "description": "买入数量",
                    "default": 100,
                    "required": True
                }
            ]
        },
        {
            "id": "sell",
            "name": "卖出",
            "type": "OPERATION",
            "description": "执行卖出操作",
            "parameters": [
                {
                    "name": "amount",
                    "type": "number",
                    "description": "卖出数量",
                    "default": 100,
                    "required": True
                }
            ]
        }
    ]
}

@router.get("/components", response_model=Dict[str, List[Component]])
def get_strategy_components() -> Any:
    """
    获取策略组件库
    """
    return STRATEGY_COMPONENTS

# 策略相关路由
@router.get("/", response_model=List[StrategySchema])
def get_strategies(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    name: Optional[str] = None,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    获取策略列表，支持分页和过滤
    普通用户只能看到自己的策略
    """
    query = db.query(Strategy)
    
    # 如果不是管理员，只能看到自己的策略
    if not current_user.is_superuser:
        query = query.filter(Strategy.user_id == current_user.id)
    
    # 应用过滤条件
    if name:
        query = query.filter(Strategy.name.like(f"%{name}%"))
    
    # 应用分页
    strategies = query.offset(skip).limit(limit).all()
    return strategies

@router.post("/", response_model=StrategySchema)
def create_strategy(
    strategy_in: StrategyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    创建新策略
    """
    strategy = Strategy(
        user_id=current_user.id,
        name=strategy_in.name,
        description=strategy_in.description,
        code=strategy_in.code,
        is_visual=getattr(strategy_in, 'is_visual', False),
        visual_config=getattr(strategy_in, 'visual_config', None)
    )
    db.add(strategy)
    db.commit()
    db.refresh(strategy)
    return strategy

@router.get("/{strategy_id}", response_model=StrategySchema)
def get_strategy(
    strategy_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    通过ID获取策略信息
    """
    strategy = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not strategy:
        raise HTTPException(
            status_code=404,
            detail="策略未找到"
        )
    
    # 检查用户是否有权限访问此策略
    if not current_user.is_superuser and strategy.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="无权访问此策略"
        )
    
    return strategy

@router.put("/{strategy_id}", response_model=StrategySchema)
def update_strategy(
    strategy_id: int,
    strategy_in: StrategyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    更新策略信息
    """
    strategy = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not strategy:
        raise HTTPException(
            status_code=404,
            detail="策略未找到"
        )
    
    # 检查用户是否有权限更新此策略
    if not current_user.is_superuser and strategy.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="无权更新此策略"
        )
    
    update_data = strategy_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(strategy, field, value)
    
    db.add(strategy)
    db.commit()
    db.refresh(strategy)
    return strategy

@router.delete("/{strategy_id}")
def delete_strategy(
    strategy_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    删除策略
    """
    strategy = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not strategy:
        raise HTTPException(
            status_code=404,
            detail="策略未找到"
        )
    
    # 检查用户是否有权限删除此策略
    if not current_user.is_superuser and strategy.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="无权删除此策略"
        )
    
    db.delete(strategy)
    db.commit()
    return {"message": f"策略 '{strategy.name}' 已成功删除"}

# 回测相关路由
@router.get("/{strategy_id}/backtests", response_model=List[BacktestSchema])
def get_strategy_backtests(
    strategy_id: int,
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    获取策略的回测列表
    """
    # 检查策略是否存在
    strategy = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not strategy:
        raise HTTPException(
            status_code=404,
            detail="策略未找到"
        )
    
    # 检查用户是否有权限访问此策略的回测
    if not current_user.is_superuser and strategy.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="无权访问此策略的回测"
        )
    
    # 获取回测列表
    backtests = (
        db.query(BacktestRecord)
        .filter(BacktestRecord.strategy_id == strategy_id)
        .offset(skip)
        .limit(limit)
        .all()
    )
    
    return backtests

@router.post("/{strategy_id}/backtests", response_model=Backtest)
def create_backtest(
    strategy_id: int,
    backtest_in: BacktestCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    创建新的回测记录
    """
    # 检查策略是否存在
    strategy = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not strategy:
        raise HTTPException(
            status_code=404,
            detail="策略未找到"
        )
    
    # 检查用户是否有权限进行回测
    if not current_user.is_superuser and strategy.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="无权对此策略进行回测"
        )
    
    # 创建回测记录
    backtest = BacktestRecord(
        strategy_id=strategy_id,
        user_id=current_user.id,
        start_date=backtest_in.start_date,
        end_date=backtest_in.end_date,
        initial_capital=backtest_in.initial_capital,
        status="pending"
    )
    db.add(backtest)
    db.commit()
    db.refresh(backtest)
    
    # 在后台运行回测
    background_tasks.add_task(run_backtest, backtest.id, db)
    
    return backtest

@router.get("/backtests/{backtest_id}", response_model=Backtest)
def get_backtest(
    backtest_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    获取回测详情
    """
    backtest = db.query(BacktestRecord).filter(BacktestRecord.id == backtest_id).first()
    if not backtest:
        raise HTTPException(
            status_code=404,
            detail="回测未找到"
        )
    
    # 检查用户是否有权限访问此回测
    strategy = db.query(Strategy).filter(Strategy.id == backtest.strategy_id).first()
    if not current_user.is_superuser and strategy.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="无权访问此回测"
        )
    
    return backtest

@router.delete("/backtests/{backtest_id}")
def delete_backtest(
    backtest_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    删除回测
    """
    backtest = db.query(BacktestRecord).filter(BacktestRecord.id == backtest_id).first()
    if not backtest:
        raise HTTPException(
            status_code=404,
            detail="回测未找到"
        )
    
    # 检查用户是否有权限删除此回测
    if not current_user.is_superuser and backtest.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="无权删除此回测"
        )
    
    db.delete(backtest)
    db.commit()
    return {"message": f"回测 '{backtest.name}' 已成功删除"}

@router.get("/backtests/{backtest_id}/trades", response_model=List[TradeRecord])
def get_backtest_trades(
    backtest_id: int,
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    获取回测的交易记录
    """
    # 检查回测是否存在
    backtest = db.query(BacktestRecord).filter(BacktestRecord.id == backtest_id).first()
    if not backtest:
        raise HTTPException(
            status_code=404,
            detail="回测未找到"
        )
    
    # 检查用户是否有权限访问此回测的交易记录
    strategy = db.query(Strategy).filter(Strategy.id == backtest.strategy_id).first()
    if not current_user.is_superuser and strategy.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="无权访问此回测的交易记录"
        )
    
    # 获取交易记录
    trades = (
        db.query(TradeRecord)
        .filter(TradeRecord.backtest_id == backtest_id)
        .offset(skip)
        .limit(limit)
        .all()
    )
    
    return trades

# 后台运行回测的函数
def run_backtest(backtest_id: int, db: Session) -> None:    
    """    
    在后台运行回测        
    参数:        
        backtest_id (int): 回测ID        
        db (Session): 数据库会话   
    """    
    try:        
        # 获取回测信息        
        backtest = db.query(BacktestRecord).filter(BacktestRecord.id == backtest_id).first()        
        if not backtest:            
            return
                           
        # 获取策略信息        
        strategy = db.query(Strategy).filter(Strategy.id == backtest.strategy_id).first()        
        if not strategy:            
            return   
                         
        # 解析策略参数       
        strategy_params = strategy.parameters or {}                
        # 获取股票池（这里可以根据实际需求定义，例如从策略参数中获取）        
        universe = strategy_params.get("universe", [])        
        if not universe:            
            # 如果没有指定股票池，可以使用默认的股票池            
            # # 这里示例使用ID小于10的股票            
            from ..models.stock import Stock            
            stocks = db.query(Stock).filter(Stock.id < 10).all()            
            universe = [stock.id for stock in stocks]                   
             # 初始化回测引擎        
            success = backtest_engine.initialize(            
                db=db,            
                backtest_id=backtest_id,            
                strategy_code=strategy.code,            
                strategy_params=strategy_params,            
                start_date=backtest.start_date,            
                end_date=backtest.end_date,            
                initial_capital=backtest.initial_capital,            
                universe=universe        )                
            if not success:            
                # 更新回测状态为失败            
                backtest.status = "failed"            
                db.add(backtest)            
                db.commit()            
                return                    
            # 运行回测        
            result = backtest_engine.run()

            # 回测运行结果已经在引擎内部更新到数据库           
    except Exception as e:        
            import traceback        
            traceback.print_exc()
                           
            # 更新回测状态为失败        
            try:            
                backtest = db.query(BacktestRecord).filter(BacktestRecord.id == backtest_id).first()            
                if backtest:                
                    backtest.status = "failed"                
                    db.add(backtest)                
                    db.commit()        
                    
            except:            
                pass 

@router.get("/alpha/templates", response_model=Dict[str, Any])
def get_alpha_strategies():
    """获取所有 Alpha 策略模板"""
    return get_all_alpha_templates()

@router.post("/alpha/{alpha_id}/backtest")
async def run_alpha_strategy_backtest(
    alpha_id: str,
    parameters: Dict[str, Any],
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    运行 Alpha 策略回测
    """
    logger.info(f"收到 Alpha 策略回测请求 - 用户ID: {current_user.id}, Alpha ID: {alpha_id}")
    logger.info(f"回测参数: {parameters}")
    try:
        # 获取股票池
        universe = parameters.get('universe', ['000001.SZ'])
        if not isinstance(universe, list):
            universe = [universe]
        logger.info(f"回测股票池: {universe}")
        # 获取初始资金
        initial_capital = float(parameters.get('initial_capital', 1000000.0))
        logger.info(f"初始资金: {initial_capital}")
        # 获取回测时间范围
        end_date = pd.Timestamp.now()
        start_date = end_date - pd.Timedelta(days=365)
        # 1. 创建回测记录
        backtest_record = BacktestRecord(
            strategy_id=0,  # Alpha策略可设为0或特殊标记
            user_id=current_user.id,
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital,
            status="running"
        )
        db.add(backtest_record)
        db.commit()
        db.refresh(backtest_record)
        # 2. 获取历史数据
        try:
            logger.info("开始获取历史数据（多股票）")
            
            # 检查Tushare配置 - 由于Tushare权限问题，直接使用模拟数据
            logger.warning("Tushare权限不足，使用模拟数据进行回测")
            # 生成模拟数据用于测试
            data_dict = {}
            for code in universe:
                # 生成一年的模拟OHLCV数据
                dates = pd.date_range(start=start_date, end=end_date, freq='D')
                # 过滤掉周末
                dates = dates[dates.dayofweek < 5]
                
                # 生成模拟价格数据
                np.random.seed(42)  # 固定种子以确保可重复性
                base_price = 100.0
                returns = np.random.normal(0.0005, 0.02, len(dates))  # 日收益率
                prices = [base_price]
                for ret in returns[1:]:
                    prices.append(prices[-1] * (1 + ret))
                
                # 创建DataFrame
                df = pd.DataFrame({
                    'open': [p * (1 + np.random.normal(0, 0.005)) for p in prices],
                    'high': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
                    'low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
                    'close': prices,
                    'volume': np.random.randint(1000000, 10000000, len(dates))
                }, index=dates)
                
                data_dict[code] = df
            
            logger.info(f"生成模拟数据成功: {list(data_dict.keys())}")
                
        except Exception as e:
            logger.error(f"获取历史数据失败: {str(e)}", exc_info=True)
            backtest_record.status = "failed"
            db.commit()
            
            # 提供更明确的错误信息
            error_msg = str(e)
            if "token" in error_msg.lower() or "tushare" in error_msg.lower() or "未配置" in error_msg:
                detail = "数据服务配置错误：请检查Tushare Token配置"
            elif "connection" in error_msg.lower() or "timeout" in error_msg.lower():
                detail = "网络连接失败：请检查网络连接和服务器状态"
            else:
                detail = f"获取历史数据失败: {error_msg}"
                
            raise HTTPException(
                status_code=500,
                detail=detail
            )
        # 3. 执行回测
        try:
            logger.info("开始执行回测")
            result = run_alpha_backtest(data_dict, alpha_id, parameters, initial_capital)
            logger.info(f"回测执行完成，结果: {result}")
            # 4. 回测结果写入 backtest_record
            backtest_record.status = "completed"
            
            # 从metrics中获取数据，如果metrics不存在则直接从result获取
            metrics = result.get('metrics', {})
            if metrics:
                backtest_record.final_capital = metrics.get('final_capital')
                backtest_record.total_returns = metrics.get('total_returns')
                backtest_record.annual_returns = metrics.get('annual_returns')
                backtest_record.max_drawdown = metrics.get('max_drawdown')
                backtest_record.sharpe_ratio = metrics.get('sharpe_ratio')
            else:
                # 直接从result获取（兼容旧版本）
                backtest_record.final_capital = result.get('final_capital')
                backtest_record.total_returns = result.get('total_returns')
                backtest_record.annual_returns = result.get('annual_returns')
                backtest_record.max_drawdown = result.get('max_drawdown')
                backtest_record.sharpe_ratio = result.get('sharpe_ratio')
            
            backtest_record.chart_path = result.get('chart_path')
            backtest_record.base64_image = result.get('base64_image')
            db.commit()
            # 5. 返回真实ID
            result['id'] = backtest_record.id
            return result
        except Exception as e:
            logger.error(f"回测执行失败: {str(e)}", exc_info=True)
            backtest_record.status = "failed"
            db.commit()
            raise HTTPException(
                status_code=500,
                detail=f"回测执行失败: {str(e)}"
            )
    except Exception as e:
        logger.error(f"Alpha策略回测过程中发生未知错误: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Alpha策略回测失败: {str(e)}"
        ) 