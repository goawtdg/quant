"""
回测相关的路由处理
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from sqlalchemy.orm import Session
from typing import Any, Dict, List, Optional
import json
import uuid
import os
from datetime import datetime, timedelta
import logging
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import io
import base64

from ..database import get_db
from ..models.strategy import Strategy, BacktestRecord, TradeRecord
from ..models.user import User
from ..schemas.strategy import BacktestCreate, BacktestResult, BacktestResponse
from ..utils.auth import get_current_user
from ..core.workflow_compiler import compile_workflow
from ..backtest.engine import run_backtest
from ..backtest.analyzer import AIStrategyAnalyzer

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('backtest.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="",
    tags=["backtest"]
)

@router.get("/test")
def test_backtest():
    """测试回测端点是否正常工作"""
    return {
        "message": "回测端点正常",
        "timestamp": datetime.now().isoformat(),
        "status": "ok"
    }

@router.post("/test-run")
def test_backtest_run():
    """测试回测运行端点（简化版）"""
    return {
        "id": 999,
        "strategy_id": 1,
        "status": "completed",
        "message": "测试回测完成",
        "start_date": "2024-01-01",
        "end_date": "2024-12-31",
        "initial_capital": 1000000
    }

def generate_base64_chart(equity_curve: List[Dict[str, Any]], sharpe=None, max_drawdown=None, annual_return=None, total_return=None) -> Optional[str]:
    """
    根据equity_curve数据生成Base64编码的图表，并在图中标注关键参数
    """
    try:
        if not equity_curve or len(equity_curve) < 2:
            return None
        import matplotlib.pyplot as plt
        import pandas as pd
        import io, base64
        # 转换为DataFrame
        df = pd.DataFrame(equity_curve)
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        plt.figure(figsize=(12, 8))
        plt.plot(df.index, df['equity'], linewidth=2, color='#1f77b4', label='策略净值')
        plt.title('投资组合净值曲线', fontsize=16, pad=20)
        plt.xlabel('日期', fontsize=12)
        plt.ylabel('策略净值', fontsize=12)
        plt.grid(True, alpha=0.3)
        plt.legend(loc='upper left')
        # 关键参数文本
        info = []
        if sharpe is not None:
            info.append(f"夏普比率: {sharpe:.2f}")
        if max_drawdown is not None:
            info.append(f"最大回撤: {max_drawdown:.2%}")
        if annual_return is not None:
            info.append(f"年化收益: {annual_return:.2%}")
        if total_return is not None:
            info.append(f"总收益率: {total_return:.2%}")
        # 如果equity_curve里有这些字段，也自动提取
        if not info and 'sharpe' in df.columns:
            info.append(f"夏普比率: {df['sharpe'].iloc[-1]:.2f}")
        if not info and 'max_drawdown' in df.columns:
            info.append(f"最大回撤: {df['max_drawdown'].iloc[-1]:.2%}")
        if not info and 'annual_return' in df.columns:
            info.append(f"年化收益: {df['annual_return'].iloc[-1]:.2%}")
        if not info and 'total_return' in df.columns:
            info.append(f"总收益率: {df['total_return'].iloc[-1]:.2%}")
        if info:
            plt.text(0.99, 0.01, '\n'.join(info), transform=plt.gca().transAxes,
                     fontsize=12, color='black', ha='right', va='bottom',
                     bbox=dict(facecolor='white', alpha=0.7, edgecolor='gray'))
        plt.tight_layout()
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
        buffer.seek(0)
        image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        plt.close()
        return image_base64
    except Exception as e:
        logger.error(f"生成Base64图表失败: {str(e)}")
        return None

@router.post("/run", response_model=BacktestResponse)
async def run_backtest_endpoint(
    backtest_data: BacktestCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    创建并执行回测任务
    """
    logger.info(f"收到回测请求 - 用户ID: {current_user.id}, 策略ID: {backtest_data.strategy_id}")
    logger.info(f"回测参数: {backtest_data.dict()}")
    
    try:
        # 检查策略是否存在
        strategy = db.query(Strategy).filter(
            Strategy.id == backtest_data.strategy_id,
            Strategy.user_id == current_user.id
        ).first()
        
        if not strategy:
            logger.warning(f"策略不存在或无权访问 - 用户ID: {current_user.id}, 策略ID: {backtest_data.strategy_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="策略不存在或无权访问"
            )
        
        logger.info(f"找到策略 - ID: {strategy.id}, 名称: {strategy.name}")
        
        # 创建回测记录
        backtest_record = BacktestRecord(
            strategy_id=backtest_data.strategy_id,
            user_id=current_user.id,
            start_date=backtest_data.start_date,
            end_date=backtest_data.end_date,
            initial_capital=backtest_data.initial_capital,
            commission_rate=backtest_data.commission_rate,
            slippage=backtest_data.slippage,
            benchmark=backtest_data.benchmark,
            status="pending",
            start_time=datetime.now()
        )
        
        db.add(backtest_record)
        db.commit()
        db.refresh(backtest_record)
        logger.info(f"创建回测记录成功 - ID: {backtest_record.id}")
        
        # 处理股票池，优先从策略配置获取，否则给默认值
        universe = getattr(strategy, 'universe', None)
        if not universe or not isinstance(universe, list) or len(universe) == 0:
            universe = ["000001.SZ"]
        logger.info(f"回测股票池: {universe}")
        
        # 异步执行回测
        background_tasks.add_task(
            execute_backtest,
            backtest_id=backtest_record.id,
            strategy=strategy,
            db=db,
            universe=universe
        )
        logger.info(f"回测任务已添加到后台队列 - 回测ID: {backtest_record.id}")
        
        return BacktestResponse(
            id=backtest_record.id,
            strategy_id=backtest_data.strategy_id,
            status="pending",
            message="回测任务已创建，正在处理中",
            start_date=backtest_data.start_date,
            end_date=backtest_data.end_date,
            initial_capital=backtest_data.initial_capital
        )
        
    except Exception as e:
        logger.error(f"创建回测任务失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建回测任务失败: {str(e)}"
        )

@router.get("/{backtest_id}", response_model=BacktestResponse)
async def get_backtest_status(
    backtest_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取回测状态
    """
    backtest = db.query(BacktestRecord).filter(
        BacktestRecord.id == backtest_id,
        BacktestRecord.user_id == current_user.id
    ).first()
    
    if not backtest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="回测记录不存在或无权访问"
        )

    # 读取净值曲线（equity_curve）
    # 注意：chart_path 可能指向 PNG 图片文件，而不是 JSON 文件
    equity_curve = []
    
    # 尝试从结果文件中读取净值曲线数据
    # 通常净值曲线数据应该存储在单独的 JSON 文件中，而不是图片文件中
    if hasattr(backtest, 'chart_path') and backtest.chart_path:
        chart_path = backtest.chart_path
        
        # 检查文件扩展名，只处理 JSON 文件
        file_ext = os.path.splitext(chart_path)[1].lower()
        if file_ext == '.json' and os.path.exists(chart_path):
            try:
                with open(chart_path, 'r', encoding='utf-8') as f:
                    equity_curve = json.load(f)
                logger.info(f"成功读取净值曲线JSON文件: {chart_path}")
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                logger.error(f"读取净值曲线JSON文件失败（文件格式错误）: {chart_path}, 错误: {str(e)}")
                equity_curve = []
            except Exception as e:
                logger.error(f"读取净值曲线文件失败: {chart_path}, 错误: {str(e)}")
                equity_curve = []
        elif file_ext in ['.png', '.jpg', '.jpeg', '.gif', '.bmp']:
            # chart_path 指向图片文件，跳过文本读取
            logger.info(f"chart_path 指向图片文件，跳过JSON读取: {chart_path}")
            equity_curve = []
        elif not os.path.exists(chart_path):
            logger.warning(f"净值曲线文件不存在: {chart_path}")
        else:
            logger.warning(f"未知文件类型，跳过读取: {chart_path}")
    
    # 如果无法从文件读取，尝试从数据库交易记录生成净值曲线
    if not equity_curve:
        try:
            trades = db.query(TradeRecord).filter(
                TradeRecord.backtest_id == backtest_id
            ).all()
            
            if trades:
                # 创建日期范围
                date_range = pd.date_range(start=backtest.start_date, end=backtest.end_date, freq='D')
                
                # 创建初始equity_curve数据
                equity_value = backtest.initial_capital
                equity_curve = [{"date": backtest.start_date.strftime("%Y-%m-%d"), "equity": equity_value, "type": "strategy"}]
                
                # 根据交易记录计算每日权益
                for date in date_range[1:]:  # 跳过第一天
                    # 获取当日交易
                    day_trades = [t for t in trades if t.timestamp and t.timestamp.date() == date.date()]
                    # 计算当日盈亏
                    daily_pnl = sum(t.pnl for t in day_trades if t.pnl is not None)
                    equity_value += daily_pnl
                    
                    # 添加到equity_curve
                    equity_curve.append({
                        "date": date.strftime("%Y-%m-%d"),
                        "equity": equity_value,
                        "type": "strategy"
                    })
                
                logger.info(f"从交易记录生成了净值曲线，包含 {len(equity_curve)} 个数据点")
            else:
                # 如果没有交易记录，创建最小有效的equity_curve
                logger.info("没有交易记录，创建默认净值曲线")
                equity_curve = [
                    {"date": backtest.start_date.strftime("%Y-%m-%d"), "equity": backtest.initial_capital, "type": "strategy"},
                    {"date": backtest.end_date.strftime("%Y-%m-%d"), "equity": backtest.final_capital or backtest.initial_capital, "type": "strategy"}
                ]
        except Exception as e:
            logger.error(f"生成默认净值曲线失败: {str(e)}", exc_info=True)
            # 如果无法生成，创建最小有效的equity_curve
            equity_curve = [
                {"date": backtest.start_date.strftime("%Y-%m-%d"), "equity": backtest.initial_capital, "type": "strategy"},
                {"date": backtest.end_date.strftime("%Y-%m-%d"), "equity": backtest.final_capital or backtest.initial_capital, "type": "strategy"}
            ]
    
    # 处理chart_path，确保返回的是URL路径
    url_chart_path = None
    if backtest.chart_path:
        if backtest.chart_path.startswith('/'):
            # 已经是URL路径
            url_chart_path = backtest.chart_path
        elif backtest.chart_path.startswith('static/'):
            # 文件系统路径，转换为URL路径
            url_chart_path = f"/{backtest.chart_path}"
        else:
            # 其他情况
            url_chart_path = f"/static/results/{os.path.basename(backtest.chart_path)}"
    
    # 生成或获取base64图片数据
    base64_data = None
    if backtest.status == "completed":
        # 优先使用数据库中的base64数据
        if backtest.base64_image and len(str(backtest.base64_image).strip()) > 0:
            base64_data = backtest.base64_image
            logger.info(f"使用数据库中的base64图片数据 - ID: {backtest_id}, 数据长度: {len(base64_data)}")
        else:
            # 如果数据库中没有，尝试生成
            try:
                # 使用回测结果的关键参数生成图表
                base64_data = generate_base64_chart(
                    equity_curve,
                    sharpe=backtest.sharpe_ratio,
                    max_drawdown=backtest.max_drawdown,
                    annual_return=backtest.annual_returns,
                    total_return=backtest.total_returns
                )
                if base64_data:
                    logger.info(f"生成新的base64图片数据 - ID: {backtest_id}, 数据长度: {len(base64_data)}")
                    # 保存到数据库，以便下次直接使用
                    try:
                        backtest.base64_image = base64_data
                        db.commit()
                        logger.info(f"已将生成的base64图片保存到数据库 - ID: {backtest_id}")
                    except Exception as save_error:
                        logger.warning(f"保存base64图片到数据库失败，但不影响返回: {str(save_error)}")
                        db.rollback()
                else:
                    logger.warning(f"生成base64图片失败，返回空 - ID: {backtest_id}")
            except Exception as gen_error:
                logger.error(f"生成base64图片时出错 - ID: {backtest_id}, 错误: {str(gen_error)}")
                base64_data = None
    
    logger.info(f"返回base64图片数据 - ID: {backtest_id}, 数据长度: {len(base64_data) if base64_data else 0}, 状态: {backtest.status}")
    
    return {
        "id": backtest.id,
        "strategy_id": backtest.strategy_id,
        "status": backtest.status,
        "message": "回测状态查询成功",
        "start_date": backtest.start_date,
        "end_date": backtest.end_date,
        "initial_capital": backtest.initial_capital,
        "final_capital": backtest.final_capital,
        "total_returns": backtest.total_returns,
        "annual_returns": backtest.annual_returns,
        "max_drawdown": backtest.max_drawdown,
        "equity_curve": equity_curve,
        "chart_path": url_chart_path,  # 使用处理后的URL路径
        "base64_image": base64_data,
        "chart_base64": base64_data  # 添加前端期望的字段名
    }

async def execute_backtest(backtest_id: int, strategy: Strategy, db: Session, universe=None):
    """
    执行回测
    
    Args:
        backtest_id: 回测记录ID
        strategy: 策略对象
        db: 数据库会话
        universe: 股票池
    """
    logger.info(f"开始执行回测 - ID: {backtest_id}, 策略ID: {strategy.id}")
    
    try:
        # 获取回测记录
        backtest = db.query(BacktestRecord).filter(BacktestRecord.id == backtest_id).first()
        if not backtest:
            logger.error(f"回测记录不存在: {backtest_id}")
            raise HTTPException(
                status_code=404,
                detail="回测记录不存在"
            )

        # 检查回测状态
        if backtest.status == "running":
            logger.warning(f"回测 {backtest_id} 已经在运行中")
            return
        if backtest.status == "completed":
            logger.warning(f"回测 {backtest_id} 已经完成")
            return
        if backtest.status == "failed":
            logger.warning(f"回测 {backtest_id} 已经失败")
            return

        # 更新回测状态为运行中
        backtest.status = "running"
        backtest.start_time = datetime.now()
        db.commit()
        logger.info(f"更新回测状态为运行中 - ID: {backtest_id}")

        try:
            # 处理股票池，优先用传入的universe，否则给默认值
            if not universe or not isinstance(universe, list) or len(universe) == 0:
                universe = ["000001.SZ"]
            logger.info(f"执行回测时股票池: {universe}")

            # 根据策略类型执行不同的回测逻辑
            if strategy.is_visual:
                logger.info(f"开始编译可视化策略 - 策略ID: {strategy.id}")
                compiled_code = compile_workflow(strategy.visual_config)
                logger.info(f"策略编译成功 - 策略ID: {strategy.id}")
                logger.info(f"开始执行编译后的策略 - 策略ID: {strategy.id}")
                result = await run_backtest(
                    strategy_code=compiled_code,
                    strategy_params={},
                    start_date=backtest.start_date,
                    end_date=backtest.end_date,
                    initial_capital=backtest.initial_capital,
                    universe=universe,
                    db=db,
                    commission_rate=backtest.commission_rate,
                    slippage=backtest.slippage,
                    benchmark=backtest.benchmark
                )
            else:
                logger.info(f"开始执行代码策略 - 策略ID: {strategy.id}")
                result = await run_backtest(
                    strategy_code=strategy.code,
                    strategy_params={},
                    start_date=backtest.start_date,
                    end_date=backtest.end_date,
                    initial_capital=backtest.initial_capital,
                    universe=universe,
                    db=db,
                    commission_rate=backtest.commission_rate,
                    slippage=backtest.slippage,
                    benchmark=backtest.benchmark
                )

            logger.info(f"回测执行完成 - ID: {backtest_id}, 结果: {result}")
            
            # 更新回测状态为完成
            backtest.status = "completed"
            backtest.end_time = datetime.now()
            backtest.final_capital = result['final_capital']
            backtest.total_returns = result['total_returns']
            backtest.annual_returns = result['annual_returns']
            backtest.max_drawdown = result['max_drawdown']
            backtest.sharpe_ratio = result.get('sharpe_ratio', 0)
            backtest.information_ratio = result.get('information_ratio', 0)
            backtest.excess_returns = result.get('excess_returns', 0)
            
            # 保存chart_path（优先保存图片路径，因为前端需要显示图片）
            chart_path = result.get('chart_path', '')
            if chart_path:
                # 确保路径是相对于static目录的
                if chart_path.startswith('static/'):
                    backtest.chart_path = chart_path
                else:
                    backtest.chart_path = f"static/charts/{os.path.basename(chart_path)}"
            else:
                backtest.chart_path = None
                
            # 保存base64图片数据
            base64_from_result = result.get('base64_image')
            if base64_from_result and len(str(base64_from_result).strip()) > 0:
                backtest.base64_image = base64_from_result
                logger.info(f"保存base64图片数据 - ID: {backtest_id}, 数据长度: {len(backtest.base64_image)}")
            else:
                # 如果回测结果中没有base64，尝试从equity_curve生成
                try:
                    equity_curve_data = result.get('equity_curve', [])
                    if equity_curve_data:
                        generated_base64 = generate_base64_chart(
                            equity_curve_data,
                            sharpe=result.get('sharpe_ratio'),
                            max_drawdown=result.get('max_drawdown'),
                            annual_return=result.get('annual_returns'),
                            total_return=result.get('total_returns')
                        )
                        if generated_base64:
                            backtest.base64_image = generated_base64
                            logger.info(f"从equity_curve生成并保存base64图片数据 - ID: {backtest_id}, 数据长度: {len(generated_base64)}")
                        else:
                            logger.warning(f"无法从equity_curve生成base64图片 - ID: {backtest_id}")
                    else:
                        logger.warning(f"回测结果中没有equity_curve数据，无法生成base64图片 - ID: {backtest_id}")
                except Exception as gen_error:
                    logger.error(f"生成base64图片时出错 - ID: {backtest_id}, 错误: {str(gen_error)}")
                
            db.commit()
            logger.info(f"更新回测状态为完成 - ID: {backtest_id}")

        except Exception as e:
            logger.error(f"执行回测失败 - ID: {backtest_id}, 错误: {str(e)}", exc_info=True)
            backtest.status = "failed"
            backtest.error_message = str(e)
            db.commit()
            raise

    except Exception as e:
        logger.error(f"回测过程发生错误 - ID: {backtest_id}, 错误: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"回测执行失败: {str(e)}"
        )

@router.get("/{backtest_id}/ai-analysis")
async def get_ai_analysis(
    backtest_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取回测结果的AI分析"""
    # 验证回测记录存在且属于当前用户
    backtest_record = db.query(BacktestRecord).filter(
        BacktestRecord.id == backtest_id,
        BacktestRecord.user_id == current_user.id
    ).first()
    
    if not backtest_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="回测记录不存在或无访问权限"
        )
    
    # 获取交易记录（用ORM模型）
    trades = db.query(TradeRecord).filter(
        TradeRecord.backtest_id == backtest_id
    ).all()
    
    # 转换为DataFrame格式
    trades_df = pd.DataFrame([{
        'date': trade.timestamp,
        'symbol': trade.symbol,
        'direction': trade.direction,
        'quantity': trade.volume,
        'entry_price': trade.price,
        'exit_price': trade.price,
        'realized_pnl': trade.pnl or 0.0
    } for trade in trades])
    
    # 构建权益曲线
    equity_curve = pd.Series(
        index=pd.date_range(
            start=backtest_record.start_date,
            end=backtest_record.end_date,
            freq='D'
        ),
        data=backtest_record.initial_capital
    )
    
    # 更新权益曲线
    for trade in trades:
        if trade.timestamp.date() in equity_curve.index:
            equity_curve[trade.timestamp.date()] += trade.pnl or 0.0
    
    # 创建AI分析器
    analyzer = AIStrategyAnalyzer(
        equity_curve=equity_curve,
        trades=trades_df.to_dict('records')
    )
    
    # 获取分析结果
    analysis_result = analyzer.analyze_strategy()
    
    return {
        "backtest_id": backtest_id,
        "ai_analysis": analysis_result
    }

@router.post("/{backtest_id}/train-model")
async def train_ai_model(
    backtest_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """训练AI模型"""
    # 验证回测记录
    backtest_record = db.query(BacktestRecord).filter(
        BacktestRecord.id == backtest_id,
        BacktestRecord.user_id == current_user.id
    ).first()
    
    if not backtest_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="回测记录不存在或无访问权限"
        )
    
    # 获取交易记录
    trades = db.query(TradeRecord).filter(
        TradeRecord.backtest_id == backtest_id
    ).all()
    
    # 转换为DataFrame格式
    trades_df = pd.DataFrame([{
        'date': trade.trade_date,
        'entry_time': trade.entry_time,
        'exit_time': trade.exit_time,
        'symbol': trade.symbol,
        'direction': trade.direction,
        'quantity': trade.quantity,
        'entry_price': trade.entry_price,
        'exit_price': trade.exit_price,
        'realized_pnl': trade.realized_pnl
    } for trade in trades])
    
    # 构建权益曲线
    equity_curve = pd.Series(
        index=pd.date_range(
            start=backtest_record.start_date,
            end=backtest_record.end_date,
            freq='D'
        ),
        data=backtest_record.initial_capital
    )
    
    # 更新权益曲线
    for trade in trades:
        if trade.timestamp.date() in equity_curve.index:
            equity_curve[trade.timestamp.date()] += trade.pnl or 0.0
    
    # 创建AI分析器并训练模型
    analyzer = AIStrategyAnalyzer(
        equity_curve=equity_curve,
        trades=trades_df.to_dict('records')
    )
    
    analyzer.train_model()
    
    # 保存模型
    model_dir = os.path.join("models", str(current_user.id))
    os.makedirs(model_dir, exist_ok=True)
    model_path = os.path.join(model_dir, f"model_{backtest_id}.joblib")
    analyzer.save_model(model_path)
    
    return {
        "message": "模型训练完成",
        "model_path": model_path
    } 