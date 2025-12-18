import React, { useState } from 'react';
import { Card, Tabs, Button, message, Spin, Input, Upload, Form, Select } from 'antd';
import { UploadOutlined, BulbOutlined, CodeOutlined, LineChartOutlined } from '@ant-design/icons';
import { analyzeTable, designStrategy, analyzeBacktest, optimizeStrategy, generateMarketInsights, testAiConnection } from '../api/aiAnalysis';

const { TabPane } = Tabs;
const { TextArea } = Input;
const { Option } = Select;

export default function AiAnalysisPanel() {
  const [activeTab, setActiveTab] = useState('1');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState({});
  const [connectionStatus, setConnectionStatus] = useState(null);

  // 测试后端连接（测试基础连接）
  const testBackendConnection = async () => {
    try {
      const response = await fetch('http://localhost:8001/health');
      if (response.ok) {
        const data = await response.json();
        console.log('✅ 后端连接正常:', data);
        return { success: true, message: '后端服务连接正常', data };
      } else {
        console.error('❌ 后端响应错误:', response.status);
        return { success: false, message: `后端响应错误: ${response.status}` };
      }
    } catch (error) {
      console.error('❌ 后端连接失败:', error);
      return { success: false, message: `后端连接失败: ${error.message}` };
    }
  };

  // 测试AI服务连接
  const handleTestConnection = async () => {
    setLoading(true);
    try {
      console.log('🔍 开始测试连接...');
      
      // 先测试后端基础连接
      console.log('1️⃣ 测试后端基础连接...');
      const backendTest = await testBackendConnection();
      if (!backendTest.success) {
        message.error(`后端连接失败: ${backendTest.message}\n请检查后端服务是否运行在 http://localhost:8001`, 10);
        setLoading(false);
        return;
      }
      message.success('✅ 后端服务连接正常', 3);
      
      // 然后测试AI服务连接
      console.log('2️⃣ 测试AI服务连接...');
      const result = await testAiConnection();
      setConnectionStatus(result);
      
      console.log('📊 AI服务连接测试结果:', result);
      
      if (result.status === 'connected') {
        message.success(result.message, 5);
      } else if (result.status === 'connection_failed') {
        message.error(result.message, 10);
        console.error('❌ AI服务连接失败详情:', result.details);
        // 显示详细的诊断信息
        const detailsMsg = `AI服务连接失败\nURL: ${result.details?.url}\n错误: ${result.details?.error}\n\n建议: ${result.details?.suggestion || '请检查AI服务是否运行在 http://localhost:1234'}`;
        message.error(detailsMsg, 15);
      } else if (result.status === 'timeout') {
        message.warning(result.message, 10);
        console.warn('⏱️ 连接超时:', result.details);
      } else {
        message.error(result.message, 10);
        console.error('❌ 连接测试失败:', result);
      }
    } catch (error) {
      console.error('❌ 连接测试异常:', error);
      
      // 详细分析错误类型
      if (error.response) {
        // 后端有响应，可能是业务逻辑错误
        console.error('后端响应:', error.response.status, error.response.data);
        message.error(`后端返回错误 (${error.response.status}): ${error.response.data?.detail || error.message}`, 10);
      } else if (error.request) {
        // 无法连接到后端API
        console.error('无法连接到后端API服务器');
        console.error('请求详情:', {
          url: error.config?.url,
          baseURL: error.config?.baseURL,
          fullURL: `${error.config?.baseURL || ''}${error.config?.url || ''}`
        });
        message.error('无法连接到后端服务器！请检查：\n1. 后端服务是否运行在 http://localhost:8001\n2. 网络连接是否正常\n3. 浏览器控制台查看详细错误信息', 15);
      } else {
        // 其他错误
        message.error(`连接测试失败: ${error.message}`, 10);
      }
    }
    setLoading(false);
  };

  // 表格分析
  const handleTableAnalysis = async (file) => {
    setLoading(true);
    try {
      const result = await analyzeTable(file);
      setResults(prev => ({ ...prev, table: result.summary }));
      message.success('表格分析完成');
    } catch (error) {
      message.error('表格分析失败');
    }
    setLoading(false);
  };

  // 策略设计
  const handleStrategyDesign = async (values) => {
    setLoading(true);
    try {
      const result = await designStrategy({ description: values.description });
      setResults(prev => ({ ...prev, strategy: result.suggestion }));
      message.success('策略设计完成');
    } catch (error) {
      message.error('策略设计失败');
    }
    setLoading(false);
  };

  // 回测分析
  const handleBacktestAnalysis = async (values) => {
    setLoading(true);
    try {
      const result = await analyzeBacktest({
        initial_capital: values.initial_capital,
        final_capital: values.final_capital,
        total_return: values.total_return,
        annual_return: values.annual_return,
        max_drawdown: values.max_drawdown,
        sharpe_ratio: values.sharpe_ratio,
        win_rate: values.win_rate
      });
      setResults(prev => ({ ...prev, backtest: result }));
      message.success('回测分析完成');
    } catch (error) {
      message.error('回测分析失败');
    }
    setLoading(false);
  };

  // 策略优化
  const handleStrategyOptimization = async (values) => {
    setLoading(true);
    try {
      const result = await optimizeStrategy({
        strategy_code: values.strategy_code,
        performance_metrics: {
          sharpe_ratio: values.sharpe_ratio || 0,
          max_drawdown: values.max_drawdown || 0,
          win_rate: values.win_rate || 0
        }
      });
      // 检查结果是否有效
      if (result && typeof result === 'object') {
        const hasError = result.error && typeof result.error === 'string';
        const hasValidData = Object.values(result).some(value => 
          typeof value === 'string' && value.trim().length > 0 && value !== result.error
        );
        
        if (hasValidData && !hasError) {
          setResults(prev => ({ ...prev, optimization: result }));
          message.success('策略优化完成');
        } else if (hasError) {
          console.warn('策略优化返回错误，但可能有备用数据:', result);
          setResults(prev => ({ ...prev, optimization: result }));
          message.warning('AI服务不可用，已显示备用优化建议', 3);
        } else {
          console.warn('策略优化结果格式不正确:', result);
          message.warning('优化结果格式异常，请重试', 3);
        }
      } else {
        console.warn('策略优化返回无效结果:', result);
        message.warning('优化结果无效，请重试', 3);
      }
    } catch (error) {
      console.error('策略优化失败:', error);
      // 后端应该已经返回了备用响应，这里只在网络错误时显示警告
      if (!error.response) {
        message.warning('AI服务暂时不可用，请稍后重试', 3);
      }
    }
    setLoading(false);
  };

  // 市场洞察
  const handleMarketInsights = async (values) => {
    setLoading(true);
    try {
      const result = await generateMarketInsights({
        stock_data: values.stock_data || [],
        market_indicators: {
          trend: values.trend,
          volatility: values.volatility,
          volume: values.volume
        }
      });
      setResults(prev => ({ ...prev, market: result }));
      message.success('市场洞察生成完成');
    } catch (error) {
      message.error('市场洞察生成失败');
    }
    setLoading(false);
  };

  return (
    <div style={{ padding: '20px' }}>
      <Card 
        title="AI智能分析平台" 
        style={{ marginBottom: '20px' }}
        extra={
          <Button 
            onClick={handleTestConnection} 
            loading={loading}
            type={connectionStatus?.status === 'connected' ? 'default' : 'primary'}
          >
            {connectionStatus?.status === 'connected' ? '✅ 连接正常' : '🔍 诊断连接'}
          </Button>
        }
      >
        <p>利用人工智能技术，为您的量化交易提供智能分析和建议</p>
        {connectionStatus && (
          <div style={{ marginTop: '15px', padding: '10px', backgroundColor: connectionStatus.status === 'connected' ? '#f6ffed' : '#fff2e8', border: `1px solid ${connectionStatus.status === 'connected' ? '#b7eb8f' : '#ffbb96'}`, borderRadius: '4px' }}>
            <div><strong>连接状态:</strong> {connectionStatus.message}</div>
            {connectionStatus.details && Object.keys(connectionStatus.details).length > 0 && (
              <details style={{ marginTop: '10px' }}>
                <summary style={{ cursor: 'pointer', color: '#1890ff' }}>查看详细诊断信息</summary>
                <pre style={{ marginTop: '10px', padding: '10px', backgroundColor: '#f5f5f5', borderRadius: '4px', overflow: 'auto' }}>
                  {JSON.stringify(connectionStatus.details, null, 2)}
                </pre>
              </details>
            )}
          </div>
        )}
      </Card>

      <Tabs activeKey={activeTab} onChange={setActiveTab}>
        <TabPane 
          tab={<span><UploadOutlined />表格解读</span>} 
          key="1"
        >
          <Card title="AI表格解读">
            <Upload
              accept=".csv,.xlsx"
              beforeUpload={(file) => {
                handleTableAnalysis(file);
                return false;
              }}
              showUploadList={false}
            >
              <Button icon={<UploadOutlined />}>选择文件进行分析</Button>
            </Upload>
            {results.table && (
              <div style={{ marginTop: '20px', padding: '15px', backgroundColor: '#f5f5f5', borderRadius: '6px' }}>
                <h4>分析结果：</h4>
                <pre style={{ whiteSpace: 'pre-wrap' }}>{results.table}</pre>
              </div>
            )}
          </Card>
        </TabPane>

        <TabPane 
          tab={<span><BulbOutlined />策略设计</span>} 
          key="2"
        >
          <Card title="AI策略设计">
            <Form onFinish={handleStrategyDesign} layout="vertical">
              <Form.Item
                name="description"
                label="策略需求描述"
                rules={[{ required: true, message: '请输入策略需求描述' }]}
              >
                <TextArea
                  rows={4}
                  placeholder="请详细描述您的策略需求，例如：我要设计一个基于均线交叉的动量策略，适用于震荡市场..."
                />
              </Form.Item>
              <Form.Item>
                <Button type="primary" htmlType="submit" loading={loading}>
                  生成策略建议
                </Button>
              </Form.Item>
            </Form>
            {results.strategy && (
              <div style={{ marginTop: '20px', padding: '15px', backgroundColor: '#f5f5f5', borderRadius: '6px' }}>
                <h4>策略建议：</h4>
                <pre style={{ whiteSpace: 'pre-wrap' }}>{results.strategy}</pre>
              </div>
            )}
          </Card>
        </TabPane>

        <TabPane 
          tab={<span><LineChartOutlined />回测分析</span>} 
          key="3"
        >
          <Card title="AI回测结果分析">
            <Form onFinish={handleBacktestAnalysis} layout="vertical">
              <Form.Item name="initial_capital" label="初始资金" rules={[{ required: true }]}>
                <Input placeholder="100000" />
              </Form.Item>
              <Form.Item name="final_capital" label="最终资金" rules={[{ required: true }]}>
                <Input placeholder="120000" />
              </Form.Item>
              <Form.Item name="total_return" label="总收益率(%)" rules={[{ required: true }]}>
                <Input placeholder="20" />
              </Form.Item>
              <Form.Item name="annual_return" label="年化收益率(%)" rules={[{ required: true }]}>
                <Input placeholder="15" />
              </Form.Item>
              <Form.Item name="max_drawdown" label="最大回撤(%)" rules={[{ required: true }]}>
                <Input placeholder="10" />
              </Form.Item>
              <Form.Item name="sharpe_ratio" label="夏普比率" rules={[{ required: true }]}>
                <Input placeholder="1.5" />
              </Form.Item>
              <Form.Item name="win_rate" label="胜率(%)" rules={[{ required: true }]}>
                <Input placeholder="60" />
              </Form.Item>
              <Form.Item>
                <Button type="primary" htmlType="submit" loading={loading}>
                  分析回测结果
                </Button>
              </Form.Item>
            </Form>
            {results.backtest && (
              <div style={{ marginTop: '20px' }}>
                <h4>AI分析结果：</h4>
                {Object.entries(results.backtest).map(([key, value]) => (
                  <div key={key} style={{ marginBottom: '15px' }}>
                    <h5>{key === 'strategy_evaluation' ? '策略评估' : 
                         key === 'risk_analysis' ? '风险分析' :
                         key === 'improvement_suggestions' ? '改进建议' :
                         key === 'market_conditions' ? '市场环境' : key}</h5>
                    <div style={{ padding: '10px', backgroundColor: '#f5f5f5', borderRadius: '6px' }}>
                      <pre style={{ whiteSpace: 'pre-wrap' }}>{value}</pre>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </TabPane>

        <TabPane 
          tab={<span><CodeOutlined />策略优化</span>} 
          key="4"
        >
          <Card title="AI策略代码优化">
            <Form onFinish={handleStrategyOptimization} layout="vertical">
              <Form.Item
                name="strategy_code"
                label="策略代码"
                rules={[{ required: true, message: '请输入策略代码' }]}
              >
                <TextArea
                  rows={8}
                  placeholder="请粘贴您的策略代码..."
                />
              </Form.Item>
              <Form.Item name="sharpe_ratio" label="当前夏普比率">
                <Input placeholder="1.2" />
              </Form.Item>
              <Form.Item name="max_drawdown" label="当前最大回撤(%)">
                <Input placeholder="15" />
              </Form.Item>
              <Form.Item name="win_rate" label="当前胜率(%)">
                <Input placeholder="55" />
              </Form.Item>
              <Form.Item>
                <Button type="primary" htmlType="submit" loading={loading}>
                  优化策略
                </Button>
              </Form.Item>
            </Form>
            {results.optimization && (
              <div style={{ marginTop: '20px' }}>
                <h4>优化建议：</h4>
                {Object.entries(results.optimization).map(([key, value]) => (
                  <div key={key} style={{ marginBottom: '15px' }}>
                    <h5>{key === 'optimization_analysis' ? '优化分析' : 
                         key === 'code_improvements' ? '代码改进' :
                         key === 'performance_optimization' ? '性能优化' :
                         key === 'risk_control' ? '风险控制' : key}</h5>
                    <div style={{ padding: '10px', backgroundColor: '#f5f5f5', borderRadius: '6px' }}>
                      <pre style={{ whiteSpace: 'pre-wrap' }}>{value}</pre>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </TabPane>

        <TabPane 
          tab={<span><BulbOutlined />市场洞察</span>} 
          key="5"
        >
          <Card title="AI市场洞察">
            <Form onFinish={handleMarketInsights} layout="vertical">
              <Form.Item name="trend" label="市场趋势">
                <Select placeholder="选择市场趋势">
                  <Option value="bull">牛市</Option>
                  <Option value="bear">熊市</Option>
                  <Option value="sideways">震荡</Option>
                </Select>
              </Form.Item>
              <Form.Item name="volatility" label="市场波动性">
                <Select placeholder="选择波动性">
                  <Option value="low">低波动</Option>
                  <Option value="medium">中等波动</Option>
                  <Option value="high">高波动</Option>
                </Select>
              </Form.Item>
              <Form.Item name="volume" label="成交量特征">
                <Select placeholder="选择成交量特征">
                  <Option value="increasing">放量</Option>
                  <Option value="decreasing">缩量</Option>
                  <Option value="stable">平稳</Option>
                </Select>
              </Form.Item>
              <Form.Item>
                <Button type="primary" htmlType="submit" loading={loading}>
                  生成市场洞察
                </Button>
              </Form.Item>
            </Form>
            {results.market && (
              <div style={{ marginTop: '20px' }}>
                <h4>市场洞察：</h4>
                {Object.entries(results.market).map(([key, value]) => (
                  <div key={key} style={{ marginBottom: '15px' }}>
                    <h5>{key === 'market_trend' ? '市场趋势' : 
                         key === 'technical_analysis' ? '技术分析' :
                         key === 'risk_warnings' ? '风险提示' :
                         key === 'investment_advice' ? '投资建议' :
                         key === 'key_points' ? '关注重点' : key}</h5>
                    <div style={{ padding: '10px', backgroundColor: '#f5f5f5', borderRadius: '6px' }}>
                      <pre style={{ whiteSpace: 'pre-wrap' }}>{value}</pre>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </TabPane>
      </Tabs>

      {loading && (
        <div style={{ textAlign: 'center', margin: '20px' }}>
          <Spin size="large" />
          <p>AI分析中，请稍候...</p>
        </div>
      )}
    </div>
  );
}
