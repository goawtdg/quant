"""
回测服务层
处理回测相关的业务逻辑
"""
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from ..models.backtest import BacktestRecord, TradeRecord
from ..models.strategy import Strategy
from ..schemas.backtest import BacktestCreate, BacktestUpdate
from ..utils.data import get_stock_data
from ..core.backtest_engine import BacktestEngine

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class BacktestService:
    """回测服务类"""
    
    def __init__(self, db: Session):
        """
        初始化回测服务
        
        Args:
            db: 数据库会话
        """
        self.db = db
    
    def create_backtest(self, backtest: BacktestCreate, user_id: int) -> BacktestRecord:
        """
        创建新回测
        
        Args:
            backtest: 回测创建数据
            user_id: 用户ID
            
        Returns:
            BacktestRecord: 创建的回测记录
        """
        try:
            logger.info(f"开始创建回测: {backtest.name}")
            
            # 获取策略
            strategy = self.db.query(Strategy).filter(
                Strategy.id == backtest.strategy_id,
                Strategy.user_id == user_id
            ).first()
            
            if not strategy:
                logger.warning(f"策略不存在: {backtest.strategy_id}")
                raise ValueError(f"策略不存在: {backtest.strategy_id}")
            
            # 创建回测记录
            db_backtest = BacktestRecord(
                name=backtest.name,
                description=backtest.description,
                strategy_id=backtest.strategy_id,
                start_date=backtest.start_date,
                end_date=backtest.end_date,
                initial_capital=backtest.initial_capital,
                parameters=backtest.parameters,
                status="pending",
                user_id=user_id
            )
            
            # 保存到数据库
            self.db.add(db_backtest)
            self.db.commit()
            self.db.refresh(db_backtest)
            
            logger.info(f"回测创建成功: {db_backtest.id}")
            return db_backtest
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"创建回测失败: {str(e)}")
            raise ValueError(f"创建回测失败: {str(e)}")
        except Exception as e:
            logger.error(f"创建回测时发生未知错误: {str(e)}")
            raise ValueError(f"创建回测时发生未知错误: {str(e)}")
    
    def get_backtest(self, backtest_id: int, user_id: int) -> BacktestRecord:
        """
        获取回测详情
        
        Args:
            backtest_id: 回测ID
            user_id: 用户ID
            
        Returns:
            BacktestRecord: 回测记录
        """
        try:
            logger.info(f"开始获取回测: {backtest_id}")
            
            # 查询回测记录
            backtest = self.db.query(BacktestRecord).filter(
                BacktestRecord.id == backtest_id,
                BacktestRecord.user_id == user_id
            ).first()
            
            if not backtest:
                logger.warning(f"回测不存在: {backtest_id}")
                raise ValueError(f"回测不存在: {backtest_id}")
            
            logger.info(f"成功获取回测: {backtest_id}")
            return backtest
            
        except SQLAlchemyError as e:
            logger.error(f"获取回测失败: {str(e)}")
            raise ValueError(f"获取回测失败: {str(e)}")
        except Exception as e:
            logger.error(f"获取回测时发生未知错误: {str(e)}")
            raise ValueError(f"获取回测时发生未知错误: {str(e)}")
    
    def update_backtest(self, backtest_id: int, backtest: BacktestUpdate, user_id: int) -> BacktestRecord:
        """
        更新回测
        
        Args:
            backtest_id: 回测ID
            backtest: 回测更新数据
            user_id: 用户ID
            
        Returns:
            BacktestRecord: 更新后的回测记录
        """
        try:
            logger.info(f"开始更新回测: {backtest_id}")
            
            # 获取回测记录
            db_backtest = self.get_backtest(backtest_id, user_id)
            
            # 更新字段
            for field, value in backtest.dict(exclude_unset=True).items():
                setattr(db_backtest, field, value)
            
            # 保存到数据库
            self.db.commit()
            self.db.refresh(db_backtest)
            
            logger.info(f"回测更新成功: {backtest_id}")
            return db_backtest
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"更新回测失败: {str(e)}")
            raise ValueError(f"更新回测失败: {str(e)}")
        except Exception as e:
            logger.error(f"更新回测时发生未知错误: {str(e)}")
            raise ValueError(f"更新回测时发生未知错误: {str(e)}")
    
    def delete_backtest(self, backtest_id: int, user_id: int) -> None:
        """
        删除回测
        
        Args:
            backtest_id: 回测ID
            user_id: 用户ID
        """
        try:
            logger.info(f"开始删除回测: {backtest_id}")
            
            # 获取回测记录
            db_backtest = self.get_backtest(backtest_id, user_id)
            
            # 删除回测记录
            self.db.delete(db_backtest)
            self.db.commit()
            
            logger.info(f"回测删除成功: {backtest_id}")
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"删除回测失败: {str(e)}")
            raise ValueError(f"删除回测失败: {str(e)}")
        except Exception as e:
            logger.error(f"删除回测时发生未知错误: {str(e)}")
            raise ValueError(f"删除回测时发生未知错误: {str(e)}")
    
    def list_backtests(self, user_id: int, skip: int = 0, limit: int = 100) -> List[BacktestRecord]:
        """
        获取回测列表
        
        Args:
            user_id: 用户ID
            skip: 跳过数量
            limit: 限制数量
            
        Returns:
            List[BacktestRecord]: 回测列表
        """
        try:
            logger.info(f"开始获取回测列表: user_id={user_id}, skip={skip}, limit={limit}")
            
            # 查询回测列表
            backtests = self.db.query(BacktestRecord).filter(
                BacktestRecord.user_id == user_id
            ).offset(skip).limit(limit).all()
            
            logger.info(f"成功获取回测列表: {len(backtests)}条记录")
            return backtests
            
        except SQLAlchemyError as e:
            logger.error(f"获取回测列表失败: {str(e)}")
            raise ValueError(f"获取回测列表失败: {str(e)}")
        except Exception as e:
            logger.error(f"获取回测列表时发生未知错误: {str(e)}")
            raise ValueError(f"获取回测列表时发生未知错误: {str(e)}")
    
    def execute_backtest(self, backtest_id: int, user_id: int) -> BacktestRecord:
        """
        执行回测
        
        Args:
            backtest_id: 回测ID
            user_id: 用户ID
            
        Returns:
            BacktestRecord: 更新后的回测记录
        """
        try:
            logger.info(f"开始执行回测: {backtest_id}")
            
            # 获取回测记录
            db_backtest = self.get_backtest(backtest_id, user_id)
            
            # 更新状态为运行中
            db_backtest.status = "running"
            self.db.commit()
            
            try:
                # 获取策略
                strategy = self.db.query(Strategy).filter(
                    Strategy.id == db_backtest.strategy_id,
                    Strategy.user_id == user_id
                ).first()
                
                if not strategy:
                    raise ValueError(f"策略不存在: {db_backtest.strategy_id}")
                
                # 获取股票数据
                data = get_stock_data(
                    symbol=db_backtest.parameters.get("symbol", ""),
                    start_date=db_backtest.start_date,
                    end_date=db_backtest.end_date
                )
                
                if data.empty:
                    raise ValueError("获取股票数据失败")
                
                # 创建回测引擎
                engine = BacktestEngine(
                    data=data,
                    initial_capital=db_backtest.initial_capital,
                    parameters=db_backtest.parameters
                )
                
                # 执行回测
                if strategy.type == "visual":
                    # 编译可视化策略
                    from ..core.workflow_compiler import compile_workflow
                    code = compile_workflow(strategy.parameters.get("workflow", {}))
                    exec(code, {"engine": engine, "data": data})
                else:
                    # 执行代码策略
                    exec(strategy.code, {"engine": engine, "data": data})
                
                # 获取回测结果
                results = engine.get_results()
                
                # 更新回测记录
                db_backtest.status = "completed"
                db_backtest.results = results
                
                # 保存交易记录
                for trade in engine.trades:
                    trade_record = TradeRecord(
                        backtest_id=db_backtest.id,
                        timestamp=trade["timestamp"],
                        type=trade["type"],
                        price=trade["price"],
                        amount=trade["amount"],
                        commission=trade.get("commission", 0)
                    )
                    self.db.add(trade_record)
                
                self.db.commit()
                self.db.refresh(db_backtest)
                
                logger.info(f"回测执行成功: {backtest_id}")
                return db_backtest
                
            except Exception as e:
                # 更新状态为失败
                db_backtest.status = "failed"
                db_backtest.error_message = str(e)
                self.db.commit()
                
                logger.error(f"回测执行失败: {str(e)}")
                raise ValueError(f"回测执行失败: {str(e)}")
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"执行回测失败: {str(e)}")
            raise ValueError(f"执行回测失败: {str(e)}")
        except Exception as e:
            logger.error(f"执行回测时发生未知错误: {str(e)}")
            raise ValueError(f"执行回测时发生未知错误: {str(e)}")
    
    def get_backtest_trades(self, backtest_id: int, user_id: int) -> List[TradeRecord]:
        """
        获取回测交易记录
        
        Args:
            backtest_id: 回测ID
            user_id: 用户ID
            
        Returns:
            List[TradeRecord]: 交易记录列表
        """
        try:
            logger.info(f"开始获取回测交易记录: {backtest_id}")
            
            # 获取回测记录
            db_backtest = self.get_backtest(backtest_id, user_id)
            
            # 查询交易记录
            trades = self.db.query(TradeRecord).filter(
                TradeRecord.backtest_id == backtest_id
            ).order_by(TradeRecord.timestamp).all()
            
            logger.info(f"成功获取回测交易记录: {len(trades)}条记录")
            return trades
            
        except SQLAlchemyError as e:
            logger.error(f"获取回测交易记录失败: {str(e)}")
            raise ValueError(f"获取回测交易记录失败: {str(e)}")
        except Exception as e:
            logger.error(f"获取回测交易记录时发生未知错误: {str(e)}")
            raise ValueError(f"获取回测交易记录时发生未知错误: {str(e)}")
    
    def get_backtest_analysis(self, backtest_id: int, user_id: int) -> Dict[str, Any]:
        """
        获取回测分析结果
        
        Args:
            backtest_id: 回测ID
            user_id: 用户ID
            
        Returns:
            Dict[str, Any]: 回测分析结果
        """
        try:
            logger.info(f"开始获取回测分析结果: {backtest_id}")
            
            # 获取回测记录
            db_backtest = self.get_backtest(backtest_id, user_id)
            
            if db_backtest.status != "completed":
                raise ValueError(f"回测未完成: {backtest_id}")
            
            # 获取交易记录
            trades = self.get_backtest_trades(backtest_id, user_id)
            
            # 计算分析指标
            analysis = {
                "total_trades": len(trades),
                "winning_trades": len([t for t in trades if t.type == "buy" and t.price > 0]),
                "losing_trades": len([t for t in trades if t.type == "sell" and t.price > 0]),
                "total_profit": sum(t.price * t.amount for t in trades if t.type == "sell") - sum(t.price * t.amount for t in trades if t.type == "buy"),
                "max_drawdown": db_backtest.results.get("max_drawdown", 0),
                "sharpe_ratio": db_backtest.results.get("sharpe_ratio", 0),
                "annual_return": db_backtest.results.get("annual_return", 0)
            }
            
            logger.info(f"成功获取回测分析结果: {backtest_id}")
            return analysis
            
        except SQLAlchemyError as e:
            logger.error(f"获取回测分析结果失败: {str(e)}")
            raise ValueError(f"获取回测分析结果失败: {str(e)}")
        except Exception as e:
            logger.error(f"获取回测分析结果时发生未知错误: {str(e)}")
            raise ValueError(f"获取回测分析结果时发生未知错误: {str(e)}") 