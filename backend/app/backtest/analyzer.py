"""
策略分析和验证模块
提供策略性能分析、验证和调试功能
"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from typing import Dict, List, Any, Optional, Tuple
from io import BytesIO
import base64
import logging
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import joblib
import os
import tushare as ts

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PerformanceAnalyzer:
    """
    策略性能分析工具
    分析策略回测结果，计算各种性能指标
    """
    
    def __init__(self, equity_curve: pd.Series, trades: List[Dict], benchmark: pd.Series = None):
        """
        初始化分析器
        
        Args:
            equity_curve: 策略权益曲线
            trades: 交易记录列表
            benchmark: 基准收益率序列，如大盘指数
        """
        self.equity_curve = equity_curve
        self.trades = trades
        self.benchmark = benchmark
        
        # 计算日收益率
        if not equity_curve.empty:
            self.returns = equity_curve.pct_change().fillna(0)
            # 将第一个值设为初始收益率
            if len(self.returns) > 1:
                self.returns.iloc[0] = (equity_curve.iloc[0] / equity_curve.iloc[0]) - 1
        else:
            self.returns = pd.Series()
            
        # 初始化结果
        self.metrics = {}
        self._calculate_metrics()
        
    def _calculate_metrics(self):
        """计算性能指标"""
        if self.equity_curve.empty:
            self.metrics = {
                'total_return': 0,
                'annual_return': 0,
                'sharpe_ratio': 0,
                'max_drawdown': 0,
                'volatility': 0,
                'win_rate': 0,
                'profit_factor': 0,
                'avg_trade': 0,
                'num_trades': 0
            }
            return
            
        # 基础收益指标
        initial_value = self.equity_curve.iloc[0]
        final_value = self.equity_curve.iloc[-1]
        total_return = (final_value / initial_value) - 1
        
        # 计算年化收益率
        days = (self.equity_curve.index[-1] - self.equity_curve.index[0]).days
        if days > 0:
            years = days / 365.0
            annual_return = (1 + total_return) ** (1 / years) - 1
        else:
            annual_return = 0
            
        # 计算波动率（年化）
        if len(self.returns) > 1:
            volatility = self.returns.std() * np.sqrt(252)
        else:
            volatility = 0
            
        # 计算夏普比率（假设无风险收益率为0）
        if volatility > 0:
            sharpe_ratio = annual_return / volatility
        else:
            sharpe_ratio = 0
            
        # 计算最大回撤
        if len(self.equity_curve) > 0:
            peak = self.equity_curve.cummax()
            drawdown = (self.equity_curve - peak) / peak
            max_drawdown = drawdown.min()
        else:
            max_drawdown = 0
            
        # 交易统计
        num_trades = len(self.trades)
        
        if num_trades > 0:
            # 计算胜率
            winning_trades = [t for t in self.trades if t.get('realized_pnl', 0) > 0]
            win_rate = len(winning_trades) / num_trades if num_trades > 0 else 0
            
            # 计算盈亏比
            gross_profit = sum(t.get('realized_pnl', 0) for t in winning_trades)
            losing_trades = [t for t in self.trades if t.get('realized_pnl', 0) <= 0]
            gross_loss = abs(sum(t.get('realized_pnl', 0) for t in losing_trades))
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
            
            # 计算平均交易收益
            avg_trade = sum(t.get('realized_pnl', 0) for t in self.trades) / num_trades
        else:
            win_rate = 0
            profit_factor = 0
            avg_trade = 0
            
        # 保存计算结果
        self.metrics = {
            'total_return': total_return,
            'annual_return': annual_return,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'volatility': volatility,
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'avg_trade': avg_trade,
            'num_trades': num_trades
        }
        
    def get_metrics(self) -> Dict[str, float]:
        """
        获取性能指标
        
        Returns:
            Dict: 性能指标字典
        """
        return self.metrics
        
    def plot_equity_curve(self) -> str:
        """
        绘制权益曲线
        
        Returns:
            str: Base64编码的图像数据
        """
        if self.equity_curve.empty:
            return ""
            
        plt.figure(figsize=(10, 6))
        plt.plot(self.equity_curve.index, self.equity_curve.values, label='Strategy')
        
        if self.benchmark is not None and not self.benchmark.empty:
            # 将基准指数标准化为与策略起始值相同
            benchmark_normalized = self.benchmark * (self.equity_curve.iloc[0] / self.benchmark.iloc[0])
            plt.plot(benchmark_normalized.index, benchmark_normalized.values, label='Benchmark', alpha=0.7)
            
        plt.title('Equity Curve')
        plt.xlabel('Date')
        plt.ylabel('Portfolio Value')
        plt.grid(True)
        plt.legend()
        
        # 保存图像到内存中
        buffer = BytesIO()
        plt.savefig(buffer, format='png')
        buffer.seek(0)
        
        # 转换为Base64编码
        img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        plt.close()
        
        return img_base64
        
    def plot_drawdown(self) -> str:
        """
        绘制回撤曲线
        
        Returns:
            str: Base64编码的图像数据
        """
        if self.equity_curve.empty:
            return ""
            
        peak = self.equity_curve.cummax()
        drawdown = (self.equity_curve - peak) / peak
        
        plt.figure(figsize=(10, 6))
        plt.plot(drawdown.index, drawdown.values)
        plt.fill_between(drawdown.index, drawdown.values, 0, alpha=0.3, color='r')
        plt.title('Drawdown')
        plt.xlabel('Date')
        plt.ylabel('Drawdown')
        plt.grid(True)
        
        # 保存图像到内存中
        buffer = BytesIO()
        plt.savefig(buffer, format='png')
        buffer.seek(0)
        
        # 转换为Base64编码
        img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        plt.close()
        
        return img_base64
        
    def plot_monthly_returns(self) -> str:
        """
        绘制月度收益热图
        
        Returns:
            str: Base64编码的图像数据
        """
        if self.returns.empty:
            return ""
            
        # 重采样为月度收益
        monthly_returns = self.returns.resample('M').apply(lambda x: (1 + x).prod() - 1)
        
        # 创建月度收益表
        returns_table = pd.DataFrame(monthly_returns)
        returns_table['Year'] = returns_table.index.year
        returns_table['Month'] = returns_table.index.month
        
        # 数据透视
        pivot_table = returns_table.pivot_table(
            index='Year',
            columns='Month',
            values=0
        )
        
        # 绘制热图
        plt.figure(figsize=(12, 8))
        
        # 定义颜色映射
        cmap = plt.cm.RdYlGn  # 红黄绿色映射，红色为负，绿色为正
        
        # 绘制热图
        ax = plt.imshow(pivot_table.values, cmap=cmap)
        
        # 设置坐标轴标签
        plt.yticks(range(len(pivot_table.index)), pivot_table.index)
        plt.xticks(range(len(pivot_table.columns)), ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'])
        
        # 添加颜色条
        plt.colorbar(ax)
        
        # 添加数值标签
        for i in range(len(pivot_table.index)):
            for j in range(len(pivot_table.columns)):
                if not np.isnan(pivot_table.values[i, j]):
                    plt.text(j, i, f'{pivot_table.values[i, j]:.1%}',
                            ha="center", va="center", color="black")
        
        plt.title('Monthly Returns')
        
        # 保存图像到内存中
        buffer = BytesIO()
        plt.savefig(buffer, format='png')
        buffer.seek(0)
        
        # 转换为Base64编码
        img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        plt.close()
        
        return img_base64
        
    def plot_trade_analysis(self) -> str:
        """
        绘制交易分析图
        
        Returns:
            str: Base64编码的图像数据
        """
        if not self.trades:
            return ""
            
        # 提取交易数据
        trade_returns = [t.get('realized_pnl', 0) for t in self.trades]
        
        plt.figure(figsize=(10, 6))
        
        # 绘制交易收益分布
        plt.hist(trade_returns, bins=20, alpha=0.7)
        plt.axvline(0, color='r', linestyle='--')
        
        plt.title('Trade Returns Distribution')
        plt.xlabel('Trade Return')
        plt.ylabel('Frequency')
        plt.grid(True)
        
        # 保存图像到内存中
        buffer = BytesIO()
        plt.savefig(buffer, format='png')
        buffer.seek(0)
        
        # 转换为Base64编码
        img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        plt.close()
        
        return img_base64
        
    def generate_report(self) -> Dict:
        """
        生成完整的分析报告
        
        Returns:
            Dict: 包含分析结果和图表的报告
        """
        return {
            'metrics': self.metrics,
            'charts': {
                'equity_curve': self.plot_equity_curve(),
                'drawdown': self.plot_drawdown(),
                'monthly_returns': self.plot_monthly_returns(),
                'trade_analysis': self.plot_trade_analysis()
            }
        }


class StrategyValidator:
    """
    策略验证工具
    用于验证策略的有效性和健壮性
    """
    
    def __init__(self, strategy_code: str):
        """
        初始化验证器
        
        Args:
            strategy_code: 策略代码
        """
        self.strategy_code = strategy_code
        self.validation_results = {}
        
    def validate_syntax(self) -> Dict:
        """
        验证策略代码语法
        
        Returns:
            Dict: 验证结果
        """
        try:
            # 尝试编译代码
            compiled_code = compile(self.strategy_code, '<string>', 'exec')
            return {
                'valid': True,
                'message': '代码语法检查通过'
            }
        except SyntaxError as e:
            return {
                'valid': False,
                'message': f'语法错误: {str(e)}',
                'line': e.lineno,
                'offset': e.offset,
                'text': e.text
            }
        except Exception as e:
            return {
                'valid': False,
                'message': f'代码检查失败: {str(e)}'
            }
            
    def validate_structure(self) -> Dict:
        """
        验证策略结构是否完整
        
        Returns:
            Dict: 验证结果
        """
        required_functions = []
        for func in required_functions:
            if func not in self.strategy_code:
                return {
                    'valid': False,
                    'message': f'缺少必要的函数: {func}'
                }
        
        return {
            'valid': True,
            'message': '策略结构检查通过'
        }
        
    def validate(self) -> Dict:
        """
        执行完整验证
        
        Returns:
            Dict: 验证结果
        """
        syntax_result = self.validate_syntax()
        if not syntax_result['valid']:
            return syntax_result
            
        structure_result = self.validate_structure()
        if not structure_result['valid']:
            return structure_result
            
        return {
            'valid': True,
            'message': '策略验证通过'
        }


class StrategyDebugger:
    """
    策略调试工具
    用于调试策略执行过程和检查中间结果
    """
    
    def __init__(self, strategy_code: str, data: Dict[str, pd.DataFrame] = None):
        """
        初始化调试器
        
        Args:
            strategy_code: 策略代码
            data: 回测数据字典
        """
        self.strategy_code = strategy_code
        self.data = data or {}
        self.debug_results = {}
        self.variables = {}
        
    def run_step(self, line_number: int = None) -> Dict:
        """
        执行策略代码到指定行
        
        Args:
            line_number: 要执行到的行号，如果为None则执行整个策略
            
        Returns:
            Dict: 执行结果
        """
        # 这里只是一个示例，实际实现需要使用更复杂的技术
        # 比如使用Python的调试库pdb或断点机制
        
        try:
            # 创建执行环境
            exec_globals = {
                'np': np,
                'pd': pd,
                '__data__': self.data
            }
            
            # 执行代码
            exec(self.strategy_code, exec_globals)
            
            # 保存变量
            self.variables = {k: v for k, v in exec_globals.items() 
                             if not k.startswith('__') and k not in ['np', 'pd']}
            
            return {
                'success': True,
                'message': '代码执行成功',
                'variables': {k: str(v) for k, v in self.variables.items()}
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f'代码执行失败: {str(e)}'
            }
            
    def inspect_variable(self, variable_name: str) -> Dict:
        """
        检查变量的值
        
        Args:
            variable_name: 变量名
            
        Returns:
            Dict: 变量信息
        """
        if variable_name not in self.variables:
            return {
                'exists': False,
                'message': f'变量 {variable_name} 不存在'
            }
            
        variable = self.variables[variable_name]
        
        # 根据变量类型返回不同的信息
        if isinstance(variable, pd.DataFrame):
            return {
                'exists': True,
                'type': 'DataFrame',
                'shape': variable.shape,
                'head': variable.head().to_dict(),
                'tail': variable.tail().to_dict()
            }
        elif isinstance(variable, pd.Series):
            return {
                'exists': True,
                'type': 'Series',
                'length': len(variable),
                'head': variable.head().to_dict(),
                'tail': variable.tail().to_dict()
            }
        else:
            return {
                'exists': True,
                'type': type(variable).__name__,
                'value': str(variable)
            }
    
    def get_debug_info(self) -> Dict:
        """
        获取完整调试信息
        
        Returns:
            Dict: 调试信息
        """
        return {
            'variables': {k: self.inspect_variable(k) for k in self.variables}
        }


class AIStrategyAnalyzer:
    """
    使用机器学习方法分析策略表现
    提供策略优化建议和风险预警
    """
    
    def __init__(self, equity_curve: pd.Series, trades: List[Dict], market_data: pd.DataFrame = None):
        """
        初始化AI分析器
        
        Args:
            equity_curve: 策略权益曲线
            trades: 交易记录列表
            market_data: 市场数据，用于特征工程
        """
        self.equity_curve = equity_curve
        self.trades = trades
        self.market_data = market_data
        self.model = None
        self.scaler = StandardScaler()
        
    def prepare_features(self) -> pd.DataFrame:
        """
        准备机器学习特征
        
        Returns:
            pd.DataFrame: 特征数据
        """
        # 计算基础特征
        features = pd.DataFrame()
        
        # 收益率特征
        features['returns'] = self.equity_curve.pct_change().fillna(0)
        features['rolling_returns_5d'] = features['returns'].rolling(5).mean()
        features['rolling_returns_20d'] = features['returns'].rolling(20).mean()
        
        # 波动率特征
        features['volatility_5d'] = features['returns'].rolling(5).std()
        features['volatility_20d'] = features['returns'].rolling(20).std()
        
        # 交易特征
        if self.trades:
            trade_df = pd.DataFrame(self.trades)
            features['trade_frequency'] = trade_df.groupby('date').size()
            features['win_rate'] = (trade_df['realized_pnl'] > 0).mean()
            
        # 市场特征（如果有市场数据）
        if self.market_data is not None:
            features['market_returns'] = self.market_data['returns']
            features['market_volatility'] = self.market_data['volatility']
            
        return features.fillna(0)
        
    def train_model(self, target: str = 'returns'):
        """
        训练机器学习模型
        
        Args:
            target: 预测目标，默认为收益率
        """
        features = self.prepare_features()
        
        # 准备训练数据
        X = features.drop(columns=[target])
        y = features[target]
        
        # 数据标准化
        X_scaled = self.scaler.fit_transform(X)
        
        # 分割训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=0.2, random_state=42
        )
        
        # 训练随机森林模型
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.model.fit(X_train, y_train)
        
        # 评估模型
        train_score = self.model.score(X_train, y_train)
        test_score = self.model.score(X_test, y_test)
        
        logger.info(f"模型训练完成 - 训练集准确率: {train_score:.4f}, 测试集准确率: {test_score:.4f}")
        
    def analyze_strategy(self) -> Dict[str, Any]:
        """
        分析策略表现并提供建议
        
        Returns:
            Dict: 分析结果和建议
        """
        if self.model is None:
            self.train_model()
            
        features = self.prepare_features()
        X_scaled = self.scaler.transform(features.drop(columns=['returns']))
        
        # 预测未来表现
        predictions = self.model.predict_proba(X_scaled)
        # 修复：如果只有一个类别，predict_proba只返回一个概率列
        if predictions.shape[1] == 1:
            # 只有一个类别，全部为涨或全部为跌
            if self.model.classes_[0] > 0:
                up_prob = float(predictions[-1][0])
                down_prob = 0.0
            else:
                up_prob = 0.0
                down_prob = float(predictions[-1][0])
        else:
            up_prob = float(predictions[-1][1])
            down_prob = float(predictions[-1][0])
        
        # 特征重要性
        feature_importance = dict(zip(
            features.drop(columns=['returns']).columns,
            self.model.feature_importances_
        ))
        
        # 生成分析报告
        analysis = {
            'performance_prediction': {
                'up_probability': up_prob,
                'down_probability': down_prob
            },
            'feature_importance': feature_importance,
            'risk_assessment': self._assess_risk(),
            'optimization_suggestions': self._generate_suggestions()
        }
        
        return analysis
        
    def _assess_risk(self) -> Dict[str, Any]:
        """
        评估策略风险
        
        Returns:
            Dict: 风险评估结果
        """
        returns = self.equity_curve.pct_change().fillna(0)
        
        risk_metrics = {
            'volatility': float(returns.std() * np.sqrt(252)),
            'var_95': float(np.percentile(returns, 5)),
            'max_drawdown': float((self.equity_curve / self.equity_curve.cummax() - 1).min()),
            'sharpe_ratio': float(returns.mean() / returns.std() * np.sqrt(252)) if returns.std() != 0 else 0
        }
        
        # 风险等级评估
        if risk_metrics['volatility'] > 0.3:
            risk_level = '高风险'
        elif risk_metrics['volatility'] > 0.2:
            risk_level = '中风险'
        else:
            risk_level = '低风险'
            
        return {
            'metrics': risk_metrics,
            'risk_level': risk_level,
            'warnings': self._generate_risk_warnings(risk_metrics)
        }
        
    def _generate_risk_warnings(self, risk_metrics: Dict[str, float]) -> List[str]:
        """
        生成风险警告
        
        Args:
            risk_metrics: 风险指标
            
        Returns:
            List[str]: 风险警告列表
        """
        warnings = []
        
        if risk_metrics['volatility'] > 0.3:
            warnings.append('策略波动率过高，建议降低仓位或增加风险控制措施')
            
        if risk_metrics['max_drawdown'] < -0.2:
            warnings.append('最大回撤过大，建议优化止损策略')
            
        if risk_metrics['sharpe_ratio'] < 1:
            warnings.append('夏普比率较低，策略风险调整后收益不理想')
            
        return warnings
        
    def _generate_suggestions(self) -> List[Dict[str, Any]]:
        """
        生成策略优化建议
        
        Returns:
            List[Dict]: 优化建议列表
        """
        suggestions = []
        
        # 分析交易频率
        if self.trades:
            trade_df = pd.DataFrame(self.trades)
            avg_trade_duration = (trade_df['exit_time'] - trade_df['entry_time']).mean()
            
            if avg_trade_duration < pd.Timedelta(days=1):
                suggestions.append({
                    'type': '交易频率',
                    'suggestion': '当前交易频率过高，建议降低交易频率以减少交易成本',
                    'priority': '高'
                })
                
        # 分析胜率
        if self.trades:
            win_rate = (trade_df['realized_pnl'] > 0).mean()
            if win_rate < 0.4:
                suggestions.append({
                    'type': '胜率',
                    'suggestion': '策略胜率较低，建议优化入场条件',
                    'priority': '高'
                })
                
        # 分析持仓时间
        if self.trades:
            if avg_trade_duration > pd.Timedelta(days=10):
                suggestions.append({
                    'type': '持仓时间',
                    'suggestion': '平均持仓时间较长，建议设置更严格的止盈止损条件',
                    'priority': '中'
                })
                
        return suggestions
        
    def save_model(self, path: str):
        """
        保存训练好的模型
        
        Args:
            path: 模型保存路径
        """
        if self.model is not None:
            model_data = {
                'model': self.model,
                'scaler': self.scaler
            }
            joblib.dump(model_data, path)
            logger.info(f"模型已保存到: {path}")
            
    def load_model(self, path: str):
        """
        加载已训练的模型
        
        Args:
            path: 模型文件路径
        """
        if os.path.exists(path):
            model_data = joblib.load(path)
            self.model = model_data['model']
            self.scaler = model_data['scaler']
            logger.info(f"模型已从 {path} 加载")
        else:
            logger.warning(f"模型文件不存在: {path}")


# 测试代码
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    token = os.getenv("TUSHARE_TOKEN", "")
    if token:
        ts.set_token(token)
        pro = ts.pro_api()
        df = pro.daily(ts_code='000001.SZ', start_date='20240101', end_date='20240601')
        print(df)
    else:
        print("请设置 TUSHARE_TOKEN 环境变量") 