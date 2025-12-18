"""
策略服务层
处理策略相关的业务逻辑
"""
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from ..models.strategy import Strategy
from ..schemas.strategy import StrategyCreate, StrategyUpdate
from ..core.workflow_compiler import compile_workflow
from ..core.alpha101_templates import ALPHA_TEMPLATES

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class StrategyService:
    """策略服务类"""
    
    def __init__(self, db: Session):
        """
        初始化策略服务
        
        Args:
            db: 数据库会话
        """
        self.db = db
    
    def create_strategy(self, strategy: StrategyCreate, user_id: int) -> Strategy:
        """
        创建新策略
        
        Args:
            strategy: 策略创建数据
            user_id: 用户ID
            
        Returns:
            Strategy: 创建的策略
        """
        try:
            logger.info(f"开始创建策略: {strategy.name}")
            
            # 创建策略
            db_strategy = Strategy(
                name=strategy.name,
                description=strategy.description,
                type=strategy.type,
                code=strategy.code,
                parameters=strategy.parameters,
                user_id=user_id
            )
            
            # 保存到数据库
            self.db.add(db_strategy)
            self.db.commit()
            self.db.refresh(db_strategy)
            
            logger.info(f"策略创建成功: {db_strategy.id}")
            return db_strategy
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"创建策略失败: {str(e)}")
            raise ValueError(f"创建策略失败: {str(e)}")
        except Exception as e:
            logger.error(f"创建策略时发生未知错误: {str(e)}")
            raise ValueError(f"创建策略时发生未知错误: {str(e)}")
    
    def get_strategy(self, strategy_id: int, user_id: int) -> Strategy:
        """
        获取策略详情
        
        Args:
            strategy_id: 策略ID
            user_id: 用户ID
            
        Returns:
            Strategy: 策略对象
        """
        try:
            logger.info(f"开始获取策略: {strategy_id}")
            
            # 查询策略
            strategy = self.db.query(Strategy).filter(
                Strategy.id == strategy_id,
                Strategy.user_id == user_id
            ).first()
            
            if not strategy:
                logger.warning(f"策略不存在: {strategy_id}")
                raise ValueError(f"策略不存在: {strategy_id}")
            
            logger.info(f"成功获取策略: {strategy_id}")
            return strategy
            
        except SQLAlchemyError as e:
            logger.error(f"获取策略失败: {str(e)}")
            raise ValueError(f"获取策略失败: {str(e)}")
        except Exception as e:
            logger.error(f"获取策略时发生未知错误: {str(e)}")
            raise ValueError(f"获取策略时发生未知错误: {str(e)}")
    
    def update_strategy(self, strategy_id: int, strategy: StrategyUpdate, user_id: int) -> Strategy:
        """
        更新策略
        
        Args:
            strategy_id: 策略ID
            strategy: 策略更新数据
            user_id: 用户ID
            
        Returns:
            Strategy: 更新后的策略
        """
        try:
            logger.info(f"开始更新策略: {strategy_id}")
            
            # 获取策略
            db_strategy = self.get_strategy(strategy_id, user_id)
            
            # 更新字段
            for field, value in strategy.dict(exclude_unset=True).items():
                setattr(db_strategy, field, value)
            
            # 保存到数据库
            self.db.commit()
            self.db.refresh(db_strategy)
            
            logger.info(f"策略更新成功: {strategy_id}")
            return db_strategy
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"更新策略失败: {str(e)}")
            raise ValueError(f"更新策略失败: {str(e)}")
        except Exception as e:
            logger.error(f"更新策略时发生未知错误: {str(e)}")
            raise ValueError(f"更新策略时发生未知错误: {str(e)}")
    
    def delete_strategy(self, strategy_id: int, user_id: int) -> None:
        """
        删除策略
        
        Args:
            strategy_id: 策略ID
            user_id: 用户ID
        """
        try:
            logger.info(f"开始删除策略: {strategy_id}")
            
            # 获取策略
            db_strategy = self.get_strategy(strategy_id, user_id)
            
            # 删除策略
            self.db.delete(db_strategy)
            self.db.commit()
            
            logger.info(f"策略删除成功: {strategy_id}")
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"删除策略失败: {str(e)}")
            raise ValueError(f"删除策略失败: {str(e)}")
        except Exception as e:
            logger.error(f"删除策略时发生未知错误: {str(e)}")
            raise ValueError(f"删除策略时发生未知错误: {str(e)}")
    
    def list_strategies(self, user_id: int, skip: int = 0, limit: int = 100) -> List[Strategy]:
        """
        获取策略列表
        
        Args:
            user_id: 用户ID
            skip: 跳过数量
            limit: 限制数量
            
        Returns:
            List[Strategy]: 策略列表
        """
        try:
            logger.info(f"开始获取策略列表: user_id={user_id}, skip={skip}, limit={limit}")
            
            # 查询策略列表
            strategies = self.db.query(Strategy).filter(
                Strategy.user_id == user_id
            ).offset(skip).limit(limit).all()
            
            logger.info(f"成功获取策略列表: {len(strategies)}条记录")
            return strategies
            
        except SQLAlchemyError as e:
            logger.error(f"获取策略列表失败: {str(e)}")
            raise ValueError(f"获取策略列表失败: {str(e)}")
        except Exception as e:
            logger.error(f"获取策略列表时发生未知错误: {str(e)}")
            raise ValueError(f"获取策略列表时发生未知错误: {str(e)}")
    
    def compile_visual_strategy(self, workflow: Dict[str, Any]) -> str:
        """
        编译可视化策略
        
        Args:
            workflow: 工作流数据
            
        Returns:
            str: 编译后的代码
        """
        try:
            logger.info("开始编译可视化策略")
            
            # 编译工作流
            code = compile_workflow(workflow)
            
            logger.info("可视化策略编译成功")
            return code
            
        except Exception as e:
            logger.error(f"编译可视化策略失败: {str(e)}")
            raise ValueError(f"编译可视化策略失败: {str(e)}")
    
    def get_alpha_template(self, template_id: str) -> Dict[str, Any]:
        """
        获取Alpha策略模板
        
        Args:
            template_id: 模板ID
            
        Returns:
            Dict[str, Any]: 模板数据
        """
        try:
            logger.info(f"开始获取Alpha策略模板: {template_id}")
            
            # 获取模板
            template = ALPHA_TEMPLATES.get(template_id)
            if not template:
                logger.warning(f"模板不存在: {template_id}")
                raise ValueError(f"模板不存在: {template_id}")
            
            logger.info(f"成功获取Alpha策略模板: {template_id}")
            return template
            
        except Exception as e:
            logger.error(f"获取Alpha策略模板失败: {str(e)}")
            raise ValueError(f"获取Alpha策略模板失败: {str(e)}")
    
    def get_all_alpha_templates(self) -> List[Dict[str, Any]]:
        """
        获取所有Alpha策略模板
        
        Returns:
            List[Dict[str, Any]]: 模板列表
        """
        try:
            logger.info("开始获取所有Alpha策略模板")
            
            # 获取所有模板
            templates = list(ALPHA_TEMPLATES.values())
            
            logger.info(f"成功获取所有Alpha策略模板: {len(templates)}个模板")
            return templates
            
        except Exception as e:
            logger.error(f"获取所有Alpha策略模板失败: {str(e)}")
            raise ValueError(f"获取所有Alpha策略模板失败: {str(e)}")
    
    def validate_strategy(self, strategy: Strategy) -> bool:
        """
        验证策略
        
        Args:
            strategy: 策略对象
            
        Returns:
            bool: 验证结果
        """
        try:
            logger.info(f"开始验证策略: {strategy.id}")
            
            # 验证策略类型
            if strategy.type not in ["visual", "code", "alpha"]:
                logger.warning(f"无效的策略类型: {strategy.type}")
                return False
            
            # 验证策略代码
            if strategy.type == "code" and not strategy.code:
                logger.warning("代码策略缺少代码")
                return False
            
            # 验证策略参数
            if strategy.type == "visual" and not strategy.parameters.get("workflow"):
                logger.warning("可视化策略缺少工作流")
                return False
            
            if strategy.type == "alpha" and not strategy.parameters.get("template_id"):
                logger.warning("Alpha策略缺少模板ID")
                return False
            
            logger.info(f"策略验证成功: {strategy.id}")
            return True
            
        except Exception as e:
            logger.error(f"验证策略失败: {str(e)}")
            return False
    
    def execute_strategy(self, strategy: Strategy, data: pd.DataFrame) -> Dict[str, Any]:
        """
        执行策略
        
        Args:
            strategy: 策略对象
            data: 股票数据
            
        Returns:
            Dict[str, Any]: 执行结果
        """
        try:
            logger.info(f"开始执行策略: {strategy.id}")
            
            # 验证策略
            if not self.validate_strategy(strategy):
                raise ValueError("策略验证失败")
            
            # 执行策略
            if strategy.type == "visual":
                # 编译并执行可视化策略
                code = self.compile_visual_strategy(strategy.parameters.get("workflow", {}))
                local_vars = {"data": data}
                exec(code, {}, local_vars)
                results = local_vars.get("results", {})
            elif strategy.type == "code":
                # 执行代码策略
                local_vars = {"data": data}
                exec(strategy.code, {}, local_vars)
                results = local_vars.get("results", {})
            else:
                # 执行Alpha策略
                template = self.get_alpha_template(strategy.parameters.get("template_id", ""))
                local_vars = {"data": data}
                exec(template["code"], {}, local_vars)
                results = local_vars.get("results", {})
            
            logger.info(f"策略执行成功: {strategy.id}")
            return results
            
        except Exception as e:
            logger.error(f"执行策略失败: {str(e)}")
            raise ValueError(f"执行策略失败: {str(e)}") 