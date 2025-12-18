"""
可视化策略工作流编译器
将可视化策略流程图转换为可执行的Python代码
"""
import json
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class WorkflowCompiler:
    """
    工作流编译器类
    将可视化策略转换为可执行代码
    """
    
    def __init__(self, nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]]):
        """
        初始化编译器
        
        Args:
            nodes: 节点列表
            edges: 连接列表
        """
        try:
            self.nodes = nodes
            self.edges = edges
            self.node_map = {node['id']: node for node in nodes}
            self.input_connections = self._build_input_connections()
            self.output_connections = self._build_output_connections()
            self.execution_order = []
            self.variable_map = {}  # 用于跟踪每个节点的输出变量名
            
            logger.info(f"工作流编译器初始化成功，节点数: {len(nodes)}, 连接数: {len(edges)}")
        except Exception as e:
            logger.error(f"工作流编译器初始化失败: {str(e)}")
            raise ValueError(f"工作流编译器初始化失败: {str(e)}")
        
    def _build_input_connections(self) -> Dict[str, List[Dict[str, Any]]]:
        """构建每个节点的输入连接"""
        try:
            connections = {}
            for edge in self.edges:
                target = edge['target']
                if target not in connections:
                    connections[target] = []
                connections[target].append({
                    'source': edge['source'],
                    'sourceHandle': edge.get('sourceHandle'),
                    'targetHandle': edge.get('targetHandle')
                })
            return connections
        except Exception as e:
            logger.error(f"构建输入连接失败: {str(e)}")
            raise ValueError(f"构建输入连接失败: {str(e)}")
    
    def _build_output_connections(self) -> Dict[str, List[Dict[str, Any]]]:
        """构建每个节点的输出连接"""
        try:
            connections = {}
            for edge in self.edges:
                source = edge['source']
                if source not in connections:
                    connections[source] = []
                connections[source].append({
                    'target': edge['target'],
                    'sourceHandle': edge.get('sourceHandle'),
                    'targetHandle': edge.get('targetHandle')
                })
            return connections
        except Exception as e:
            logger.error(f"构建输出连接失败: {str(e)}")
            raise ValueError(f"构建输出连接失败: {str(e)}")
    
    def _determine_execution_order(self) -> List[str]:
        """
        确定节点的执行顺序
        使用拓扑排序算法
        """
        try:
            visited = set()
            temp_mark = set()
            order = []
            
            def visit(node_id):
                if node_id in temp_mark:
                    raise ValueError(f"策略中存在循环依赖: {node_id}")
                if node_id in visited:
                    return
                
                temp_mark.add(node_id)
                
                # 处理所有输出连接
                for connection in self.output_connections.get(node_id, []):
                    visit(connection['target'])
                    
                temp_mark.remove(node_id)
                visited.add(node_id)
                order.append(node_id)
            
            # 从数据输入节点开始遍历
            for node in self.nodes:
                if node['type'] == 'dataInput' and node['id'] not in visited:
                    visit(node['id'])
            
            # 检查是否所有节点都被访问到
            if len(visited) != len(self.nodes):
                unvisited = set(node['id'] for node in self.nodes) - visited
                raise ValueError(f"以下节点未连接到数据流: {unvisited}")
            
            logger.info(f"成功确定节点执行顺序: {order}")
            return list(reversed(order))
            
        except Exception as e:
            logger.error(f"确定执行顺序失败: {str(e)}")
            raise ValueError(f"确定执行顺序失败: {str(e)}")
    
    def _generate_node_code(self, node_id: str) -> str:
        """
        为单个节点生成代码
        
        Args:
            node_id: 节点ID
            
        Returns:
            str: 生成的Python代码
        """
        try:
            node = self.node_map[node_id]
            node_type = node['type']
            data = node['data']
            component = data.get('component', {})
            component_id = data.get('componentId', '')
            params = data.get('params', {})
            
            # 变量命名
            var_name = f"node_{node_id.replace('-', '_')}"
            self.variable_map[node_id] = var_name
            
            logger.info(f"开始生成节点代码: {node_id}, 类型: {node_type}, 组件: {component_id}")
            
            # 根据节点类型生成代码
            if node_type == 'dataInput':
                if component_id == 'stock_data':
                    symbol = params.get('symbol', '')
                    start_date = params.get('start_date', '')
                    end_date = params.get('end_date', '')
                    
                    if not all([symbol, start_date, end_date]):
                        raise ValueError(f"股票数据节点缺少必要参数: symbol={symbol}, start_date={start_date}, end_date={end_date}")
                        
                    code = f"""
# 获取股票数据
{var_name} = get_stock_data(
    symbol='{symbol}',
    start_date='{start_date}',
    end_date='{end_date}'
)
"""
                else:
                    raise ValueError(f"未知的数据输入组件: {component_id}")
            
            elif node_type == 'indicator':
                # 获取输入连接
                input_connections = self.input_connections.get(node_id, [])
                if not input_connections:
                    raise ValueError(f"指标节点 {node_id} 没有输入连接")
                
                input_var = self.variable_map[input_connections[0]['source']]
                
                if component_id == 'ma':
                    period = params.get('period', 20)
                    if not isinstance(period, int) or period <= 0:
                        raise ValueError(f"移动平均线周期必须是正整数: {period}")
                        
                    code = f"""
# 计算移动平均线
{var_name} = talib.SMA({input_var}['close'], timeperiod={period})
"""
                elif component_id == 'macd':
                    fast_period = params.get('fast_period', 12)
                    slow_period = params.get('slow_period', 26)
                    signal_period = params.get('signal_period', 9)
                    
                    if not all(isinstance(p, int) and p > 0 for p in [fast_period, slow_period, signal_period]):
                        raise ValueError(f"MACD参数必须是正整数: fast_period={fast_period}, slow_period={slow_period}, signal_period={signal_period}")
                        
                    code = f"""
# 计算MACD指标
{var_name}_macd, {var_name}_signal, {var_name}_hist = talib.MACD(
    {input_var}['close'],
    fastperiod={fast_period},
    slowperiod={slow_period},
    signalperiod={signal_period}
)
{var_name} = {{
    'macd': {var_name}_macd,
    'signal': {var_name}_signal,
    'hist': {var_name}_hist
}}
"""
                else:
                    raise ValueError(f"未知的指标组件: {component_id}")
            
            elif node_type == 'condition':
                # 获取输入连接
                input_connections = self.input_connections.get(node_id, [])
                if not input_connections:
                    raise ValueError(f"条件节点 {node_id} 没有输入连接")
                
                input_var = self.variable_map[input_connections[0]['source']]
                
                if component_id == 'price_condition':
                    condition_type = params.get('condition', '大于')
                    price = params.get('price', 0)
                    
                    if not isinstance(price, (int, float)):
                        raise ValueError(f"价格必须是数值: {price}")
                        
                    condition_map = {
                        '大于': '>',
                        '小于': '<',
                        '等于': '=='
                    }
                    op = condition_map.get(condition_type)
                    if not op:
                        raise ValueError(f"未知的条件类型: {condition_type}")
                    
                    code = f"""
# 价格条件判断
{var_name} = {input_var}['close'] {op} {price}
"""
                else:
                    raise ValueError(f"未知的条件组件: {component_id}")
            
            elif node_type == 'operation':
                # 获取输入连接
                input_connections = self.input_connections.get(node_id, [])
                if not input_connections:
                    raise ValueError(f"操作节点 {node_id} 没有输入连接")
                
                input_var = self.variable_map[input_connections[0]['source']]
                
                if component_id == 'order':
                    action = params.get('action', '买入')
                    amount = params.get('amount', 100)
                    
                    if not isinstance(amount, int) or amount <= 0:
                        raise ValueError(f"交易数量必须是正整数: {amount}")
                        
                    if action == '买入':
                        code = f"""
# 执行买入操作
{var_name} = buy_order(
    condition={input_var},
    amount={amount}
)
"""
                    else:
                        code = f"""
# 执行卖出操作
{var_name} = sell_order(
    condition={input_var},
    amount={amount}
)
"""
                else:
                    raise ValueError(f"未知的操作组件: {component_id}")
            
            elif node_type == 'output':
                # 获取输入连接
                input_connections = self.input_connections.get(node_id, [])
                if not input_connections:
                    raise ValueError(f"输出节点 {node_id} 没有输入连接")
                
                input_var = self.variable_map[input_connections[0]['source']]
                
                if component_id == 'performance':
                    metrics = params.get('metrics', ['收益率'])
                    if not isinstance(metrics, list) or not metrics:
                        raise ValueError(f"绩效指标必须是非空列表: {metrics}")
                        
                    metrics_str = ', '.join([f"'{m}'" for m in metrics])
                    
                    code = f"""
# 计算绩效指标
{var_name} = calculate_performance(
    data={input_var},
    metrics=[{metrics_str}]
)
"""
                else:
                    raise ValueError(f"未知的输出组件: {component_id}")
            
            elif node_type == 'alpha':
                alpha_id = data.get('alphaId', '')
                if not alpha_id:
                    raise ValueError(f"Alpha节点缺少alphaId参数")
                    
                # 获取Alpha策略模板
                from .alpha101_templates import get_alpha_template
                template = get_alpha_template(alpha_id)
                if not template:
                    raise ValueError(f"未知的Alpha策略: {alpha_id}")
                    
                # 验证参数
                for param in template['parameters']:
                    param_name = param['name']
                    param_value = params.get(param_name)
                    if param['required'] and param_value is None:
                        raise ValueError(f"Alpha策略 {alpha_id} 缺少必要参数: {param_name}")
                    if param_value is not None:
                        if param['type'] == 'integer' and not isinstance(param_value, int):
                            raise ValueError(f"参数 {param_name} 必须是整数: {param_value}")
                        if 'min' in param and param_value < param['min']:
                            raise ValueError(f"参数 {param_name} 小于最小值: {param_value} < {param['min']}")
                        if 'max' in param and param_value > param['max']:
                            raise ValueError(f"参数 {param_name} 大于最大值: {param_value} > {param['max']}")
                
                # 生成代码
                code = template['template_code'].format(**params)
            
            else:
                raise ValueError(f"未知节点类型: {node_type}")
            
            logger.info(f"成功生成节点代码: {node_id}")
            return code
            
        except Exception as e:
            logger.error(f"生成节点代码失败 ({node_id}): {str(e)}")
            raise ValueError(f"生成节点代码失败 ({node_id}): {str(e)}")
    
    def compile(self) -> str:
        """
        编译工作流为Python代码
        
        Returns:
            str: 完整的策略Python代码
        """
        try:
            logger.info("开始编译工作流")
            
            # 确定执行顺序
            self.execution_order = self._determine_execution_order()
            
            # 导入依赖
            imports = """
import pandas as pd
import numpy as np
import talib
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
"""
            
            # 通用函数
            helper_functions = """
def get_stock_data(symbol, start_date, end_date):
    \"\"\"获取股票数据\"\"\"
    # 这里应该实现数据获取逻辑
    # 示例返回一个空的DataFrame
    return pd.DataFrame()

def buy_order(condition, amount):
    \"\"\"执行买入操作\"\"\"
    # 这里应该实现买入逻辑
    return {'action': 'buy', 'amount': amount, 'condition': condition}

def sell_order(condition, amount):
    \"\"\"执行卖出操作\"\"\"
    # 这里应该实现卖出逻辑
    return {'action': 'sell', 'amount': amount, 'condition': condition}

def calculate_performance(data, metrics):
    \"\"\"计算绩效指标\"\"\"
    # 这里应该实现绩效计算逻辑
    return {'metrics': metrics}
"""
            
            # 生成每个节点的代码
            node_codes = []
            for node_id in self.execution_order:
                node_codes.append(self._generate_node_code(node_id))
            
            # 组合完整代码
            complete_code = imports + "\n" + helper_functions + "\n" + "".join(node_codes)
            
            logger.info("工作流编译成功")
            return complete_code
            
        except Exception as e:
            logger.error(f"编译工作流失败: {str(e)}")
            raise ValueError(f"编译工作流失败: {str(e)}")


def compile_workflow(workflow_data: Dict[str, Any]) -> str:
    """
    编译工作流数据为Python代码
    
    Args:
        workflow_data: 工作流数据，包含节点和连接
        
    Returns:
        str: 编译后的Python代码
    """
    try:
        logger.info("开始编译工作流数据")
        
        nodes = workflow_data.get('nodes', [])
        edges = workflow_data.get('edges', [])
        
        if not nodes:
            raise ValueError("工作流数据中没有节点")
            
        compiler = WorkflowCompiler(nodes, edges)
        code = compiler.compile()
        
        logger.info("工作流数据编译成功")
        return code
        
    except Exception as e:
        logger.error(f"编译工作流数据失败: {str(e)}")
        raise ValueError(f"编译工作流数据失败: {str(e)}") 