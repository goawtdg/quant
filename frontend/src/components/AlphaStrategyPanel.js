import React, { useState, useEffect } from 'react';
import { Card, List, Tag, Space, Typography, Tooltip, Button, Modal, Form, InputNumber, message, Select, Input, Divider } from 'antd';
import { LineChartOutlined, InfoCircleOutlined, PlayCircleOutlined, RobotOutlined, CodeOutlined, SaveOutlined } from '@ant-design/icons';
import axios from '../utils/axios';
import { alphaComponents, alphaDescriptions } from '../config/alphaComponents';
import { useNavigate } from 'react-router-dom';
import { optimizeStrategy } from '../api/aiAnalysis';

const { Text, Paragraph } = Typography;
const { Option } = Select;

// 股票列表示例，实际应该从API获取
const STOCK_OPTIONS = [
  { code: "000001.SZ", name: "平安银行" },
  { code: "000002.SZ", name: "万科A" },
  { code: "000063.SZ", name: "中兴通讯" },
  { code: "000333.SZ", name: "美的集团" },
  { code: "000651.SZ", name: "格力电器" },
  { code: "000858.SZ", name: "五粮液" },
  { code: "600036.SH", name: "招商银行" },
  { code: "600276.SH", name: "恒瑞医药" },
  { code: "600519.SH", name: "贵州茅台" },
  { code: "601318.SH", name: "中国平安" }
];

const AlphaStrategyPanel = () => {
  const [selectedAlpha, setSelectedAlpha] = useState(null);
  const [modalVisible, setModalVisible] = useState(false);
  const [backtestLoading, setBacktestLoading] = useState(false);
  const [stockList, setStockList] = useState(STOCK_OPTIONS);
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [form] = Form.useForm();
  const navigate = useNavigate();
  
  // AI优化相关状态
  const [aiOptimizationModal, setAiOptimizationModal] = useState(false);
  const [aiOptimizing, setAiOptimizing] = useState(false);
  const [optimizationResult, setOptimizationResult] = useState(null);
  const [currentStrategyCode, setCurrentStrategyCode] = useState('');
  const [customStrategyName, setCustomStrategyName] = useState('');
  const [customStrategyDescription, setCustomStrategyDescription] = useState('');

  // 检查用户是否已登录
  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) {
      message.error('请先登录');
      navigate('/login');
    }
  }, [navigate]);

  // 网络状态检测
  useEffect(() => {
    const handleOnline = () => setIsOnline(true);
    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  // 获取股票列表
  useEffect(() => {
    const fetchStocks = async () => {
      try {
        // 直接调用简化的股票端点，不需要认证
        const response = await axios.get('/api/stocks/');
        
        if (response.data && Array.isArray(response.data)) {
          console.log(`成功获取 ${response.data.length} 只股票`);
          setStockList(response.data);
        } else {
          console.error('API响应格式错误:', response.data);
          message.error('API响应格式错误，已重置列表');
          setStockList([]);
        }
      } catch (error) {
        console.error('获取股票列表失败:', error.response ? error.response.data : error.message);
        
        // 如果主要端点失败，尝试备用端点
        try {
          console.log('尝试备用端点...');
          const backupResponse = await axios.get('/api/stocks/simple');
          if (backupResponse.data && Array.isArray(backupResponse.data)) {
            console.log(`备用端点成功，获取 ${backupResponse.data.length} 只股票`);
            setStockList(backupResponse.data);
            message.info('已使用备用数据源');
            return;
          }
        } catch (backupError) {
          console.error('备用端点也失败:', backupError);
        }
        
        message.error('获取股票列表失败，请重试');
        setStockList([]);
      }
    };
    
    fetchStocks();
  }, []);

  // 检查网络连接和服务器状态
  const checkNetworkStatus = async () => {
    if (!isOnline) {
      message.error('网络未连接，请检查网络设置');
      return false;
    }

    try {
      // 尝试连接后端服务器
      await axios.get('/api/strategies/health', { timeout: 5000 });
      return true;
    } catch (error) {
      if (error.code === 'ECONNABORTED') {
        message.error('服务器连接超时，请稍后重试');
      } else {
        message.error('无法连接到服务器，请检查服务器状态');
      }
      return false;
    }
  };

  // AI策略优化
  const handleAiOptimization = async (values) => {
    if (!currentStrategyCode.trim()) {
      message.error('请先选择或输入策略代码');
      return;
    }

    setAiOptimizing(true);
    try {
      const result = await optimizeStrategy({
        strategy_code: currentStrategyCode,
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
          setOptimizationResult(result);
          // 检查是否使用了备用响应
          if (result._ai_service_failed) {
            message.warning(
              `AI服务连接失败，已使用备用分析。错误: ${result._error_detail?.error_message || '未知错误'}`, 
              8
            );
            console.error('AI服务连接失败详情:', result._error_detail);
          } else {
            message.success('AI优化完成');
          }
        } else if (hasError) {
          console.error('AI优化返回错误，但可能有备用数据:', result);
          setOptimizationResult(result);
          const errorMsg = result._ai_service_error || result.error || '未知错误';
          message.error(`AI服务错误: ${errorMsg}。已显示备用优化建议`, 8);
        } else {
          console.warn('AI优化结果格式不正确:', result);
          message.warning('优化结果格式异常，请重试', 3);
        }
      } else {
        console.warn('AI优化返回无效结果:', result);
        message.warning('优化结果无效，请重试', 3);
      }
    } catch (error) {
      console.error('AI优化失败:', error);
      // 检查是否是网络错误（无法连接到后端）
      if (!error.response && !error.request) {
        // 配置错误
        message.error('请求配置错误: ' + (error.message || '未知错误'), 5);
      } else if (!error.response && error.request) {
        // 无法连接到后端服务器
        message.error('无法连接到后端服务器，请检查后端服务是否运行', 5);
      } else {
        // 其他错误，可能已经在前端拦截器中处理
        console.warn('AI优化过程中发生错误，但可能已有备用数据', error);
      }
    } finally {
      setAiOptimizing(false);
    }
  };

  // 保存为新策略
  const handleSaveAsNewStrategy = async () => {
    try {
      if (!currentStrategyCode || currentStrategyCode === '暂无策略代码' || currentStrategyCode === '获取策略代码失败') {
        message.error('没有可保存的策略代码');
        return;
      }

      // 获取当前选中的Alpha策略信息
      if (!selectedAlpha) {
        message.error('请先选择一个Alpha策略');
        return;
      }

      // 构建策略数据
      const strategyData = {
        name: customStrategyName || `${selectedAlpha.name}_自定义版_${new Date().toISOString().slice(0, 10)}`,
        description: customStrategyDescription || `基于${selectedAlpha.name}模板的自定义策略，通过AI优化生成`,
        code: currentStrategyCode,
        is_visual: false,
        visual_config: null
      };

      // 调用后端API保存策略
      const token = localStorage.getItem('token');
      if (!token) {
        message.error('请先登录');
        navigate('/login');
        return;
      }

      const response = await axios.post('/api/strategies/', strategyData, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });

      if (response.data) {
        message.success('策略保存成功！');
        // 可以选择跳转到策略管理页面
        navigate('/strategies');
      }
    } catch (error) {
      console.error('保存策略失败:', error);
      if (error.response?.status === 401) {
        message.error('登录已过期，请重新登录');
        navigate('/login');
      } else if (error.response?.status === 400) {
        message.error('策略名称已存在，请修改名称后重试');
      } else {
        message.error('保存策略失败: ' + (error.response?.data?.detail || error.message));
      }
    }
  };

  const handleRunBacktest = async (values) => {
    try {
      // 检查 token 是否存在
      const token = localStorage.getItem('token');
      if (!token) {
        message.error('请先登录');
        navigate('/login');
        return;
      }

      // 检查网络状态
      const networkOk = await checkNetworkStatus();
      if (!networkOk) {
        return;
      }

      setBacktestLoading(true);
      
      // 确保universe是数组
      const universe = values.universe ? 
        (Array.isArray(values.universe) ? values.universe : [values.universe]) : 
        ["000001.SZ"];
      
      // 使用用户输入的初始资金，如果未提供则使用默认值
      const initialCapital = values.initial_capital || 1000000;

      console.log('开始回测，参数:', {
        alpha_id: selectedAlpha.id,
        universe,
        initial_capital: initialCapital,
        other_params: values
      });

      const response = await axios.post(`/api/strategies/alpha/${selectedAlpha.id}/backtest`, {
        ...values,
        universe,
        initial_capital: initialCapital
      }, {
        headers: {
          'Authorization': `Bearer ${token}`
        },
        timeout: 60000 // 增加超时时间到60秒
      });

      console.log('回测响应:', response.data);

      if (response.data) {
        message.success('回测完成');
        // 跳转到带回测ID的结果页
        const backtestId = response.data.id || response.data.backtest_id || response.data.result_id;
        if (backtestId) {
          navigate(`/backtest-results/${backtestId}`);
        } else {
          message.error('未获取到回测ID，无法跳转到结果页');
        }
      } else {
        message.info('回测已提交，请稍后查看结果');
      }
    } catch (error) {
      console.error('回测错误详情:', error);
      console.error('错误响应:', error.response);
      console.error('错误请求:', error.request);
      
      if (error.response) {
        // 服务器返回了错误状态码
        const status = error.response.status;
        const errorDetail = error.response.data?.detail || '';
        const errorMessage = error.response.data?.message || '';
        
        console.error(`HTTP ${status}: ${errorDetail} - ${errorMessage}`);
        
        if (status === 401) {
          message.error('登录已过期，请重新登录');
          localStorage.removeItem('token');
          navigate('/login');
        } else if (status === 404) {
          message.error('策略或接口不存在，请检查策略ID');
        } else if (status === 500) {
          // 检查是否是Tushare token问题
          if (errorDetail.toLowerCase().includes('tushare') || errorDetail.toLowerCase().includes('token')) {
            message.error('数据服务配置错误：请检查Tushare Token配置');
          } else if (errorDetail.includes('历史数据')) {
            message.error('数据获取失败：' + errorDetail);
          } else {
            message.error('服务器内部错误：' + errorDetail);
          }
        } else {
          message.error(`回测失败 (${status}): ${errorDetail || errorMessage}`);
        }
      } else if (error.request) {
        // 请求已发出但没有收到响应
        console.error('网络请求失败:', error.request);
        if (error.code === 'ECONNABORTED') {
          message.error('请求超时，请检查网络连接或稍后重试');
        } else if (error.message.includes('Network Error')) {
          message.error('网络错误，请检查后端服务是否启动');
        } else {
          message.error('网络请求失败，请检查网络连接');
        }
      } else {
        // 其他错误
        console.error('其他错误:', error.message);
        message.error('回测失败: ' + error.message);
      }
    } finally {
      setBacktestLoading(false);
      setModalVisible(false);
    }
  };

  const renderPerformanceMetrics = (alpha) => {
    const performance = alphaDescriptions[alpha.id]?.performance;
    if (!performance) return null;

    return (
      <Space size="small">
        <Tooltip title="夏普比率">
          <Tag color={performance.sharpeRatio >= 1.5 ? 'green' : 'orange'}>
            SR: {performance.sharpeRatio.toFixed(2)}
          </Tag>
        </Tooltip>
        <Tooltip title="年化收益">
          <Tag color={performance.annualReturn >= 0.2 ? 'green' : 'orange'}>
            AR: {(performance.annualReturn * 100).toFixed(1)}%
          </Tag>
        </Tooltip>
        <Tooltip title="最大回撤">
          <Tag color={Math.abs(performance.maxDrawdown) <= 0.15 ? 'green' : 'orange'}>
            MDD: {(performance.maxDrawdown * 100).toFixed(1)}%
          </Tag>
        </Tooltip>
      </Space>
    );
  };

  return (
    <div style={{ height: '100%', overflowY: 'auto' }}>
      <List
        dataSource={Object.values(alphaComponents)}
        renderItem={alpha => (
          <List.Item
            key={alpha.id}
            actions={[
              <Button
                type="primary"
                icon={<PlayCircleOutlined />}
                onClick={async () => {
                  const token = localStorage.getItem('token');
                  if (!token) {
                    message.error('请先登录');
                    navigate('/login');
                    return;
                  }
                  
                  // 检查网络状态
                  const networkOk = await checkNetworkStatus();
                  if (!networkOk) {
                    return;
                  }
                  
                  setSelectedAlpha(alpha);
                  setModalVisible(true);
                }}
              >
                运行回测
              </Button>,
              <Button
                icon={<RobotOutlined />}
                onClick={async () => {
                  try {
                    // 从后端获取Alpha策略模板代码
                    const response = await axios.get(`/api/strategies/alpha/templates`);
                    if (response.data && response.data[alpha.id]) {
                      const template = response.data[alpha.id];
                      const strategyCode = template.template_code || '暂无策略代码';
                      setCurrentStrategyCode(strategyCode);
                    } else {
                      setCurrentStrategyCode('暂无策略代码');
                    }
                  } catch (error) {
                    console.error('获取策略代码失败:', error);
                    setCurrentStrategyCode('获取策略代码失败');
                  }
                  setAiOptimizationModal(true);
                }}
              >
                AI优化
              </Button>
            ]}
          >
            <List.Item.Meta
              title={
                <Space>
                  <Text strong>{alpha.name}</Text>
                  {renderPerformanceMetrics(alpha)}
                </Space>
              }
              description={
                <>
                  <Paragraph ellipsis={{ rows: 2 }}>
                    {alpha.description}
                  </Paragraph>
                  <Text type="secondary" style={{ fontSize: '12px' }}>
                    <InfoCircleOutlined /> {alphaDescriptions[alpha.id]?.shortDesc}
                  </Text>
                </>
              }
            />
          </List.Item>
        )}
      />

      <Modal
        title={`运行 ${selectedAlpha?.name || ''} 回测`}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        footer={null}
        destroyOnClose
        width={600}
      >
        <Form
          form={form}
          onFinish={handleRunBacktest}
          layout="vertical"
          initialValues={{
            initial_capital: 1000000,
            universe: ["000001.SZ"]
          }}
        >
          {/* 股票选择 */}
          <Form.Item
            name="universe"
            label="选择股票"
            rules={[{ required: true, message: '请选择至少一只股票' }]}
          >
            <Select
              mode="multiple"
              placeholder="请选择股票"
              style={{ width: '100%' }}
              showSearch
              optionFilterProp="children"
            >
              {stockList.map(stock => (
                <Option key={stock.code} value={stock.code}>
                  {stock.code} - {stock.name}
                </Option>
              ))}
            </Select>
          </Form.Item>

          {/* 初始资金 */}
          <Form.Item
            name="initial_capital"
            label="初始资金"
            rules={[{ required: true, message: '请输入初始资金' }]}
          >
            <InputNumber
              min={100000}
              max={10000000}
              step={100000}
              style={{ width: '100%' }}
              formatter={value => `¥ ${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',')}
              parser={value => value.replace(/\¥\s?|(,*)/g, '')}
            />
          </Form.Item>

          {/* 策略参数 */}
          {selectedAlpha?.parameters.map(param => (
            <Form.Item
              key={param.name}
              name={param.name}
              label={param.label}
              initialValue={param.default}
              rules={[{ required: param.required, message: `请输入${param.label}` }]}
            >
              <InputNumber
                min={param.min}
                max={param.max}
                step={param.step || 1}
                style={{ width: '100%' }}
              />
            </Form.Item>
          ))}

          <Form.Item>
            <Button
              type="primary"
              htmlType="submit"
              loading={backtestLoading}
              block
            >
              开始回测
            </Button>
          </Form.Item>
        </Form>
      </Modal>

      {/* AI策略优化模态框 */}
      <Modal
        title="AI策略优化"
        open={aiOptimizationModal}
        onCancel={() => setAiOptimizationModal(false)}
        footer={null}
        destroyOnClose
        width={800}
      >
        <div>
          <Card title="当前策略代码" size="small" style={{ marginBottom: '16px' }}>
            <pre style={{ 
              backgroundColor: '#f5f5f5', 
              padding: '12px', 
              borderRadius: '4px',
              maxHeight: '200px',
              overflow: 'auto'
            }}>
              {currentStrategyCode || '暂无策略代码'}
            </pre>
            {currentStrategyCode && currentStrategyCode !== '暂无策略代码' && currentStrategyCode !== '获取策略代码失败' && (
              <div style={{ marginTop: '12px' }}>
                <Form layout="inline" style={{ marginBottom: '12px' }}>
                  <Form.Item label="策略名称" style={{ marginBottom: '8px' }}>
                    <Input 
                      placeholder="输入策略名称"
                      defaultValue={`${selectedAlpha?.name || 'Alpha'}_自定义版_${new Date().toISOString().slice(0, 10)}`}
                      onChange={(e) => setCustomStrategyName(e.target.value)}
                      style={{ width: '200px' }}
                    />
                  </Form.Item>
                  <Form.Item label="策略描述" style={{ marginBottom: '8px' }}>
                    <Input 
                      placeholder="输入策略描述"
                      defaultValue={`基于${selectedAlpha?.name || 'Alpha'}模板的自定义策略，通过AI优化生成`}
                      onChange={(e) => setCustomStrategyDescription(e.target.value)}
                      style={{ width: '300px' }}
                    />
                  </Form.Item>
                </Form>
                <div style={{ textAlign: 'right' }}>
                  <Button 
                    type="primary" 
                    size="small"
                    onClick={handleSaveAsNewStrategy}
                    icon={<SaveOutlined />}
                  >
                    保存为新策略
                  </Button>
                </div>
              </div>
            )}
          </Card>

          <Form onFinish={handleAiOptimization} layout="vertical">
            <Form.Item name="sharpe_ratio" label="当前夏普比率">
              <InputNumber placeholder="1.2" style={{ width: '100%' }} />
            </Form.Item>
            <Form.Item name="max_drawdown" label="当前最大回撤(%)">
              <InputNumber placeholder="15" style={{ width: '100%' }} />
            </Form.Item>
            <Form.Item name="win_rate" label="当前胜率(%)">
              <InputNumber placeholder="55" style={{ width: '100%' }} />
            </Form.Item>
            <Form.Item>
              <Button 
                type="primary" 
                htmlType="submit" 
                loading={aiOptimizing}
                icon={<RobotOutlined />}
                block
              >
                AI优化策略
              </Button>
            </Form.Item>
          </Form>

          {optimizationResult && (
            <div style={{ marginTop: '20px' }}>
              <Divider>AI优化结果</Divider>
              {Object.entries(optimizationResult).map(([key, value]) => (
                <div key={key} style={{ marginBottom: '16px' }}>
                  <h4>{key === 'optimization_analysis' ? '🎯 优化分析' : 
                       key === 'code_improvements' ? '💻 代码改进' :
                       key === 'performance_optimization' ? '⚡ 性能优化' :
                       key === 'risk_control' ? '🛡️ 风险控制' : key}</h4>
                  <div style={{ 
                    padding: '12px', 
                    backgroundColor: '#f8f9fa', 
                    borderRadius: '6px',
                    border: '1px solid #e9ecef'
                  }}>
                    <pre style={{ whiteSpace: 'pre-wrap', margin: 0, fontSize: '13px' }}>
                      {value}
                    </pre>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </Modal>
    </div>
  );
  };
  
export default AlphaStrategyPanel; 