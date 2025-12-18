"""
仓位管理模块
处理回测过程中的持仓信息和交易操作
"""
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np


class Position:
    """
    仓位管理类
    处理单个证券的持仓数量、成本和收益计算
    """
    
    def __init__(self, symbol: str, init_price: float = 0.0, init_quantity: int = 0):
        """
        初始化持仓
        
        Args:
            symbol: 证券代码
            init_price: 初始持仓价格
            init_quantity: 初始持仓数量
        """
        self.symbol = symbol
        self.quantity = init_quantity
        self.cost_basis = init_price * init_quantity if init_quantity > 0 else 0
        self.avg_price = init_price if init_quantity > 0 else 0
        self.trades = []
        
    def buy(self, timestamp: pd.Timestamp, price: float, quantity: int, commission: float = 0.0) -> Dict:
        """
        买入操作
        
        Args:
            timestamp: 交易时间
            price: 交易价格
            quantity: 交易数量
            commission: 手续费
            
        Returns:
            Dict: 交易记录
        """
        if quantity <= 0:
            return None
        
        trade_amount = price * quantity
        total_cost = trade_amount + commission
        
        # 更新持仓信息
        if self.quantity == 0:
            self.avg_price = price
        else:
            # 计算新的平均成本
            self.avg_price = (self.cost_basis + trade_amount) / (self.quantity + quantity)
        
        self.quantity += quantity
        self.cost_basis += trade_amount
        
        # 记录交易
        trade = {
            'timestamp': timestamp,
            'symbol': self.symbol,
            'direction': 'buy',
            'price': price,
            'volume': quantity,
            'amount': trade_amount,
            'commission': commission
        }
        
        self.trades.append(trade)
        return trade
    
    def sell(self, timestamp: pd.Timestamp, price: float, quantity: int, commission: float = 0.0) -> Dict:
        """
        卖出操作
        
        Args:
            timestamp: 交易时间
            price: 交易价格
            quantity: 交易数量
            commission: 手续费
            
        Returns:
            Dict: 交易记录，如果卖出数量超过持仓返回None
        """
        if quantity <= 0 or quantity > self.quantity:
            return None
        
        trade_amount = price * quantity
        total_proceeds = trade_amount - commission
        
        # 计算收益
        realized_pnl = trade_amount - (self.avg_price * quantity)
        
        # 更新持仓信息
        self.quantity -= quantity
        
        # 如果全部卖出，重置成本基础
        if self.quantity == 0:
            self.cost_basis = 0
            self.avg_price = 0
        else:
            # 更新成本基础
            self.cost_basis = self.avg_price * self.quantity
        
        # 记录交易
        trade = {
            'timestamp': timestamp,
            'symbol': self.symbol,
            'direction': 'sell',
            'price': price,
            'volume': quantity,
            'amount': trade_amount,
            'commission': commission,
            'pnl': realized_pnl
        }
        
        self.trades.append(trade)
        return trade
    
    def get_market_value(self, current_price: float) -> float:
        """
        获取当前持仓市值
        
        Args:
            current_price: 当前市场价格
            
        Returns:
            float: 当前市值
        """
        return self.quantity * current_price
    
    def get_unrealized_pnl(self, current_price: float) -> float:
        """
        获取未实现盈亏
        
        Args:
            current_price: 当前市场价格
            
        Returns:
            float: 未实现盈亏
        """
        return self.get_market_value(current_price) - self.cost_basis
    
    def get_unrealized_pnl_percentage(self, current_price: float) -> float:
        """
        获取未实现盈亏百分比
        
        Args:
            current_price: 当前市场价格
            
        Returns:
            float: 未实现盈亏百分比
        """
        if self.cost_basis == 0:
            return 0.0
        return self.get_unrealized_pnl(current_price) / self.cost_basis
    
    def get_realized_pnl(self) -> float:
        """
        获取已实现盈亏
        
        Returns:
            float: 已实现盈亏
        """
        realized_pnl = 0.0
        for trade in self.trades:
            if trade['direction'] == 'sell' and 'pnl' in trade:
                realized_pnl += trade['pnl']
        return realized_pnl
    
    def to_dict(self) -> Dict:
        """
        将持仓信息转换为字典
        
        Returns:
            Dict: 持仓信息字典
        """
        return {
            'symbol': self.symbol,
            'quantity': self.quantity,
            'avg_price': self.avg_price,
            'cost_basis': self.cost_basis,
            'realized_pnl': self.get_realized_pnl()
        }


class Portfolio:
    """
    投资组合类
    管理多个证券的持仓和整体收益计算
    """
    
    def __init__(self, initial_cash: float = 100000.0):
        """
        初始化投资组合
        
        Args:
            initial_cash: 初始现金
        """
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.positions: Dict[str, Position] = {}
        self.history = []
        self.all_trades = []
        
    def buy(self, symbol: str, price: float, quantity: int, commission_rate: float = 0.0003) -> Dict:
        """
        买入操作
        
        Args:
            symbol: 证券代码
            price: 交易价格
            quantity: 交易数量
            commission_rate: 手续费率
            
        Returns:
            Dict: 交易记录，如果资金不足返回None
        """
        if price <= 0 or quantity <= 0:
            return None
            
        # 计算交易金额和手续费
        trade_amount = price * quantity
        commission = trade_amount * commission_rate
        total_cost = trade_amount + commission
        
        # 检查资金是否足够
        if total_cost > self.cash:
            return None
            
        # 获取或创建持仓
        if symbol not in self.positions:
            self.positions[symbol] = Position(symbol)
            
        # 执行买入
        trade = self.positions[symbol].buy(None, price, quantity, commission)
        if trade:
            self.cash -= total_cost
            self.all_trades.append(trade)
            
        return trade
        
    def sell(self, symbol: str, price: float, quantity: int, commission_rate: float = 0.0003) -> Dict:
        """
        卖出操作
        
        Args:
            symbol: 证券代码
            price: 交易价格
            quantity: 交易数量
            commission_rate: 手续费率
            
        Returns:
            Dict: 交易记录，如果持仓不足返回None
        """
        if price <= 0 or quantity <= 0:
            return None
            
        # 检查持仓是否存在
        if symbol not in self.positions:
            return None
            
        # 计算交易金额和手续费
        trade_amount = price * quantity
        commission = trade_amount * commission_rate
        total_proceeds = trade_amount - commission
        
        # 执行卖出
        trade = self.positions[symbol].sell(None, price, quantity, commission)
        if trade:
            self.cash += total_proceeds
            self.all_trades.append(trade)
            
            # 如果持仓为0，删除持仓记录
            if self.positions[symbol].quantity == 0:
                del self.positions[symbol]
                
        return trade
        
    def get_position(self, symbol: str) -> float:
        """
        获取持仓数量
        
        Args:
            symbol: 证券代码
            
        Returns:
            float: 持仓数量
        """
        return self.positions.get(symbol, Position(symbol)).quantity
        
    def get_position_pnl(self, symbol: str) -> float:
        """
        获取持仓盈亏
        
        Args:
            symbol: 证券代码
            
        Returns:
            float: 持仓盈亏
        """
        if symbol in self.positions:
            return self.positions[symbol].get_realized_pnl()
        return 0.0
        
    def get_total_value(self) -> float:
        """
        获取当前总资产
        
        Returns:
            float: 当前总资产
        """
        total_value = self.cash
        for position in self.positions.values():
            total_value += position.cost_basis
        return total_value
        
    def get_summary(self) -> Dict:
        """
        获取投资组合摘要
        
        Returns:
            Dict: 投资组合摘要
        """
        return {
            'initial_cash': self.initial_cash,
            'current_cash': self.cash,
            'total_value': self.get_total_value(),
            'positions': {symbol: pos.to_dict() for symbol, pos in self.positions.items()},
            'num_trades': len(self.all_trades)
        } 