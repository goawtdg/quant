import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Table, Tabs, Alert, List, Tag, Typography, Button, Spin, message, Image, Modal, Divider } from 'antd';
import { ArrowUpOutlined, ArrowDownOutlined, LineChartOutlined, WarningOutlined, RiseOutlined, FallOutlined, RobotOutlined } from '@ant-design/icons';
import { Line } from '@ant-design/charts';
import axios from '../utils/axios';
import { analyzeBacktest } from '../api/aiAnalysis';

const { TabPane } = Tabs;
const { Title, Text } = Typography;

class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('ErrorBoundary caught an error', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <Alert
          type="error"
          message="渲染错误"
          description={`发生错误: ${this.state.error.message}. 详细信息: ${JSON.stringify(this.state.errorInfo)}. 请刷新页面重试。`}
          action={
            <Button onClick={() => window.location.reload()}>刷新</Button>
          }
        />
      );
    }
    return this.props.children;
  }
}

const BacktestResults = ({ backtestId }) => {
  const [results, setResults] = useState(null);
  const [aiAnalysis, setAiAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [chartError, setChartError] = useState(false);
  const [aiAnalyzing, setAiAnalyzing] = useState(false);
  const [aiModalVisible, setAiModalVisible] = useState(false);
  const [renderError, setRenderError] = useState(null);

  useEffect(() => {
    fetchResults();
  }, [backtestId]);

  // 调试 - 检查equity_curve数据
  useEffect(() => {
    if (results) {
      if (results?.equity_curve) {
        console.log("Equity curve data:", results.equity_curve);
        if (results.equity_curve.length === 0) {
          console.warn("Equity curve array is empty");
        } else if (!results.equity_curve[0].date || !results.equity_curve[0].equity) {
          console.warn("Equity curve data format may be incorrect:", results.equity_curve[0]);
        }
      } else {
        console.warn("No equity curve data found in results");
      }
      
      // 调试所有字段的类型
      console.log("Results data types:", Object.entries(results).map(([key, value]) => ({
        key,
        type: typeof value,
        isArray: Array.isArray(value),
        value: typeof value === 'object' ? 'object' : value
      })));
    }
  }, [results]);

  // 错误处理包装器
  const safeRender = (renderFn) => {
    try {
      return renderFn();
    } catch (error) {
      console.error('渲染错误:', error);
      setRenderError(error);
      return null;
    }
  };

  const fetchResults = async () => {
    try {
      setLoading(true);
      console.log(`正在获取回测ID: ${backtestId} 的结果`);
      const response = await axios.get(`/api/backtest/${backtestId}`);
      console.log('回测结果数据:', response.data);
      
      // 检查响应是否包含错误对象
      if (response.data && typeof response.data === 'object') {
        // 检查是否包含验证错误
        const hasValidationError = Object.values(response.data).some(value => 
          value && typeof value === 'object' && 'type' in value && 'msg' in value
        );
        
        if (hasValidationError) {
          console.error('响应包含验证错误:', response.data);
          message.error('服务器返回了验证错误，请检查参数');
          setLoading(false);
          return;
        }
      }
      
      // 检查equity_curve数据
      if (!response.data.equity_curve || !Array.isArray(response.data.equity_curve)) {
        console.warn('服务器返回的equity_curve数据无效');
        // 创建默认的equity_curve数据用于显示
        if (response.data.start_date && response.data.end_date && response.data.initial_capital && response.data.final_capital) {
          response.data.equity_curve = [
            {
              date: new Date(response.data.start_date).toISOString().split('T')[0],
              equity: response.data.initial_capital,
              type: 'strategy'
            },
            {
              date: new Date(response.data.end_date).toISOString().split('T')[0],
              equity: response.data.final_capital,
              type: 'strategy'
            }
          ];
          console.log('已创建默认equity_curve:', response.data.equity_curve);
        }
      } else if (response.data.equity_curve.length === 0) {
        console.warn('服务器返回的equity_curve数组为空');
      }
      
      // 清理和验证数据
      const cleanedData = { ...response.data };
      
      // 确保数值字段是数字类型
      const numericFields = ['total_returns', 'annual_returns', 'max_drawdown', 'sharpe_ratio', 'initial_capital', 'final_capital'];
      numericFields.forEach(field => {
        if (cleanedData[field] !== null && cleanedData[field] !== undefined) {
          // 检查是否是错误对象
          if (cleanedData[field] && typeof cleanedData[field] === 'object' && 'type' in cleanedData[field]) {
            console.error(`字段 ${field} 包含错误对象:`, cleanedData[field]);
            cleanedData[field] = 0;
            return;
          }
          
          const numValue = parseFloat(cleanedData[field]);
          if (!isNaN(numValue)) {
            cleanedData[field] = numValue;
          } else {
            console.warn(`字段 ${field} 不是有效数字:`, cleanedData[field]);
            cleanedData[field] = 0;
          }
        } else {
          cleanedData[field] = 0;
        }
      });
      
      // 确保字符串字段是字符串类型
      const stringFields = ['chart_path', 'base64_image', 'chart_base64'];
      stringFields.forEach(field => {
        if (cleanedData[field]) {
          // 检查是否是错误对象
          if (typeof cleanedData[field] === 'object' && 'type' in cleanedData[field]) {
            console.error(`字段 ${field} 包含错误对象:`, cleanedData[field]);
            cleanedData[field] = '';
            return;
          }
          
          if (typeof cleanedData[field] !== 'string') {
            console.warn(`字段 ${field} 不是字符串类型:`, cleanedData[field]);
            cleanedData[field] = '';
          }
        }
      });
      
      // 确保equity_curve是数组
      if (!Array.isArray(cleanedData.equity_curve)) {
        console.warn('equity_curve不是数组:', cleanedData.equity_curve);
        cleanedData.equity_curve = [];
      }
      
      // 最终检查：确保没有错误对象（只检查对象类型，排除字符串和数组）
      const hasAnyError = Object.values(cleanedData).some(value => {
        if (!value) return false;
        if (typeof value !== 'object' || Array.isArray(value)) return false;
        return 'type' in value && 'msg' in value;
      });
      
      if (hasAnyError) {
        console.error('清理后的数据仍包含错误对象:', cleanedData);
        message.error('数据验证失败，请重试');
        setLoading(false);
        return;
      }
      
      console.log('清理后的数据:', cleanedData);
      setResults(cleanedData);
    } catch (error) {
      console.error('获取回测结果失败:', error);
      message.error('获取回测结果失败，请重试');
    } finally {
      setLoading(false);
    }
  };

  // AI分析回测结果
  const handleAiAnalysis = async () => {
    if (!results) return;
    
    setAiAnalyzing(true);
    try {
      const analysisData = {
        initial_capital: results.initial_capital || 100000,
        final_capital: results.final_capital || 100000,
        total_return: results.total_return || 0,
        annual_return: results.annual_return || 0,
        max_drawdown: results.max_drawdown || 0,
        sharpe_ratio: results.sharpe_ratio || 0,
        win_rate: results.win_rate || 0
      };
      
      const aiResult = await analyzeBacktest(analysisData);
      
      // 检查AI结果是否包含错误对象
      if (aiResult) {
        // 如果是字符串，直接作为分析结果
        if (typeof aiResult === 'string' && aiResult.trim().length > 0) {
          setAiAnalysis({ analysis_text: aiResult });
          setAiModalVisible(true);
          message.success('AI分析完成');
          return;
        }
        
        // 如果是对象，检查结构
        if (typeof aiResult === 'object' && !Array.isArray(aiResult)) {
          // 检查是否包含错误对象（确保value是对象，不是字符串）
          const hasError = Object.values(aiResult).some(value => {
            // 跳过null和undefined
            if (!value) return false;
            // 确保是对象而不是字符串或数组
            if (typeof value !== 'object' || Array.isArray(value)) return false;
            // 检查是否是错误对象
            return 'type' in value && 'msg' in value;
          });
          
          if (hasError) {
            console.error('AI分析结果包含错误对象:', aiResult);
            message.error('AI分析返回了错误信息，请重试');
            return;
          }
          
          // 检查是否包含有效的字符串字段
          const hasValidData = Object.values(aiResult).some(value => 
            typeof value === 'string' && value.trim().length > 0
          );
          
          if (hasValidData) {
            setAiAnalysis(aiResult);
            setAiModalVisible(true);
            message.success('AI分析完成');
          } else {
            console.warn('AI分析结果不包含有效数据:', aiResult);
            message.warning('AI分析结果为空，请重试');
          }
        } else {
          console.warn('AI分析返回无效结果（不是字符串也不是对象）:', typeof aiResult, aiResult);
          message.warning('AI分析失败，请重试');
        }
      } else {
        console.warn('AI分析返回空结果:', aiResult);
        message.warning('AI分析失败，请重试');
      }
      } catch (error) {
        console.error('AI分析失败:', error);
        // 后端应该已经返回了备用响应，所以这里不显示错误
        // 只有在完全没有响应时才显示警告
        if (!error.response) {
          message.warning('AI服务暂时不可用，请稍后重试', 3);
        }
    } finally {
      setAiAnalyzing(false);
    }
  };

  if (loading) {
    return <Spin size="large" />;
  }

  if (!results) {
    return <Alert type="error" message="无法加载回测结果" />;
  }

  // 检查results对象本身是否包含错误对象
  const checkResultsForErrors = () => {
    if (results && typeof results === 'object') {
      const hasError = Object.values(results).some(value => 
        value && typeof value === 'object' && 'type' in value && 'msg' in value
      );
      
      if (hasError) {
        console.error('results对象包含错误对象:', results);
        return true;
      }
    }
    return false;
  };
  
  if (checkResultsForErrors()) {
    return (
      <Alert
        type="error"
        message="数据错误"
        description="回测结果数据包含错误信息，无法安全渲染。请刷新页面重试。"
        action={
          <Button size="small" onClick={() => window.location.reload()}>
            刷新页面
          </Button>
        }
      />
    );
  }

  // 错误边界：捕获渲染错误
  if (renderError) {
    return (
      <Alert
        type="error"
        message="渲染错误"
        description={`组件渲染时发生错误: ${renderError.message}`}
        action={
          <Button size="small" onClick={() => setRenderError(null)}>
            重试
          </Button>
        }
      />
    );
  }

  // 安全检查：确保所有要渲染的数据都是安全的
  const safeResults = {};
  
  // 严格检查每个字段，确保不包含错误对象
  const safeFields = {
    total_returns: results.total_returns,
    annual_returns: results.annual_returns,
    max_drawdown: results.max_drawdown,
    sharpe_ratio: results.sharpe_ratio,
    initial_capital: results.initial_capital,
    final_capital: results.final_capital,
    equity_curve: results.equity_curve,
    chart_path: results.chart_path,
    base64_image: results.base64_image,
    chart_base64: results.chart_base64,
    equity_curve_base64: results.equity_curve_base64
  };
  
  // 逐个处理每个字段，确保安全
  Object.entries(safeFields).forEach(([key, value]) => {
    // 检查是否是错误对象
    if (value && typeof value === 'object' && 'type' in value && 'msg' in value) {
      console.error(`字段 ${key} 包含错误对象，设置为默认值:`, value);
      // 根据字段类型设置安全的默认值
      if (['total_returns', 'annual_returns', 'max_drawdown', 'sharpe_ratio'].includes(key)) {
        safeResults[key] = 0;
      } else if (['initial_capital', 'final_capital'].includes(key)) {
        safeResults[key] = 100000;
      } else if (key === 'equity_curve') {
        safeResults[key] = [];
      } else {
        safeResults[key] = '';
      }
    } else if (key === 'equity_curve') {
      // 特殊处理equity_curve数组
      if (Array.isArray(value)) {
        safeResults[key] = value;
      } else {
        console.warn(`字段 ${key} 不是数组，设置为空数组:`, value);
        safeResults[key] = [];
      }
    } else if (['total_returns', 'annual_returns', 'max_drawdown', 'sharpe_ratio', 'initial_capital', 'final_capital'].includes(key)) {
      // 数值字段
      if (typeof value === 'number' && !isNaN(value)) {
        safeResults[key] = value;
      } else {
        console.warn(`字段 ${key} 不是有效数字，设置为0:`, value);
        safeResults[key] = 0;
      }
    } else {
      // 字符串字段
      if (typeof value === 'string') {
        safeResults[key] = value;
      } else {
        console.warn(`字段 ${key} 不是字符串，设置为空字符串:`, value);
        safeResults[key] = '';
      }
    }
  });
  
  console.log('最终安全的渲染数据:', safeResults);
  
  // 严格调试：检查safeResults中是否还有错误对象
  const debugSafeResults = () => {
    console.log('=== 开始调试safeResults ===');
    Object.entries(safeResults).forEach(([key, value]) => {
      if (value && typeof value === 'object' && 'type' in value && 'msg' in value) {
        console.error(`❌ 发现错误对象在字段 ${key}:`, value);
        throw new Error(`字段 ${key} 包含错误对象: ${JSON.stringify(value)}`);
      } else if (value && typeof value === 'object' && !Array.isArray(value)) {
        console.warn(`⚠️ 字段 ${key} 是对象但不是数组:`, value);
      } else {
        console.log(`✅ 字段 ${key}:`, value, `(类型: ${typeof value})`);
      }
    });
    console.log('=== safeResults调试完成 ===');
  };
  
  try {
    debugSafeResults();
  } catch (error) {
    console.error('safeResults调试失败:', error);
    return (
      <Alert
        type="error"
        message="数据验证失败"
        description={`发现错误对象: ${error.message}`}
        action={
          <Button size="small" onClick={() => window.location.reload()}>
            刷新页面
          </Button>
        }
      />
    );
  }

  // 净值曲线配置
  const equityConfig = {
    data: Array.isArray(safeResults?.equity_curve) ? safeResults.equity_curve : [],
    xField: 'date',
    yField: 'equity',
    seriesField: 'type',
    smooth: true,
    animation: {
      appear: {
        animation: 'path-in',
        duration: 1000,
      },
    },
    tooltip: {
      formatter: (datum) => {
        return { name: datum.type, value: datum.equity.toFixed(2) };
      },
    },
  };

  // 检查图表路径是否有效
  const hasChartImage = safeResults?.chart_path && typeof safeResults.chart_path === 'string';
  
  // 处理图片URL
  let chartImageUrl = '';
  if (hasChartImage) {
    try {
      // 如果是JSON路径，转换为PNG路径
      if (safeResults.chart_path.endsWith('.json')) {
        chartImageUrl = `http://localhost:8001${safeResults.chart_path.replace('.json', '.png')}`;
      } else if (safeResults.chart_path.startsWith('/static/')) {
        // 如果已经是相对URL路径
        chartImageUrl = `http://localhost:8001${safeResults.chart_path}`;
      } else if (safeResults.chart_path.includes('static/')) {
        // 如果是文件系统路径
        const relativePath = safeResults.chart_path.split('static/')[1];
        chartImageUrl = `http://localhost:8001/static/${relativePath}`;
      } else {
        // 默认情况
        chartImageUrl = `http://localhost:8001${safeResults.chart_path}`;
      }
    } catch (error) {
      console.error('处理图片URL时出错:', error);
      chartImageUrl = '';
    }
  }

  console.log('图表URL:', chartImageUrl); // 调试用
  console.log('chart_base64存在:', !!safeResults.chart_base64); // 调试用
  console.log('base64_image存在:', !!safeResults.base64_image); // 调试用

  // 最终安全检查：确保所有要渲染的数据都不包含错误对象
  const finalSafetyCheck = () => {
    // 检查safeResults
    const hasSafeResultsError = Object.values(safeResults).some(value => 
      value && typeof value === 'object' && 'type' in value && 'msg' in value
    );
    
    if (hasSafeResultsError) {
      console.error('safeResults包含错误对象，无法渲染:', safeResults);
      return false;
    }
    
    // 检查aiAnalysis
    if (aiAnalysis && typeof aiAnalysis === 'object') {
      const hasAiError = Object.values(aiAnalysis).some(value => 
        value && typeof value === 'object' && 'type' in value && 'msg' in value
      );
      
      if (hasAiError) {
        console.error('aiAnalysis包含错误对象，无法渲染:', aiAnalysis);
        return false;
      }
    }
    
    return true;
  };
  
  // 如果安全检查失败，显示错误信息
  if (!finalSafetyCheck()) {
    return (
      <Alert
        type="error"
        message="数据验证失败"
        description="检测到数据包含错误信息，无法安全渲染。请刷新页面重试。"
        action={
          <Button size="small" onClick={() => window.location.reload()}>
            刷新页面
          </Button>
        }
      />
    );
  }

  // 获取base64图片数据（优先chart_base64，其次base64_image）
  const chartBase64 = safeResults?.chart_base64 || safeResults?.base64_image;
  const hasBase64Chart = chartBase64 && typeof chartBase64 === 'string' && chartBase64.trim().length > 0;

  return (
    <ErrorBoundary>
      <div style={{ padding: '20px' }}>
        {/* 优先显示后端返回的Base64图片 */}
        {hasBase64Chart && (
          <div style={{ textAlign: 'center', marginBottom: 24 }}>
            <Card title="策略净值曲线图" style={{ marginBottom: 16 }}>
              <img
                src={`data:image/png;base64,${chartBase64}`}
                alt="策略净值曲线"
                style={{ 
                  width: '100%', 
                  maxWidth: 800, 
                  border: '1px solid #eee', 
                  margin: '20px 0',
                  display: 'block',
                  marginLeft: 'auto',
                  marginRight: 'auto'
                }}
                onError={(e) => {
                  console.error('Base64图片加载失败:', e);
                  setChartError(true);
                }}
                onLoad={() => {
                  console.log('Base64图片加载成功');
                  setChartError(false);
                }}
              />
            </Card>
          </div>
        )}
        <Row gutter={[16, 16]}>
          <Col span={24}>
            <Card 
              title="回测结果概览"
              extra={
                <Button 
                  type="primary" 
                  icon={<RobotOutlined />}
                  onClick={handleAiAnalysis}
                  loading={aiAnalyzing}
                >
                  AI智能分析
                </Button>
              }
            >
              <Row gutter={16}>
                <Col span={6}>
                  <Statistic
                    title="总收益率"
                    value={typeof safeResults.total_returns === 'number' ? safeResults.total_returns * 100 : 0}
                    precision={2}
                    suffix="%"
                    valueStyle={{ color: (typeof safeResults.total_returns === 'number' && safeResults.total_returns >= 0) ? '#3f8600' : '#cf1322' }}
                  />
                </Col>
                <Col span={6}>
                  <Statistic
                    title="年化收益率"
                    value={typeof safeResults.annual_returns === 'number' ? safeResults.annual_returns * 100 : 0}
                    precision={2}
                    suffix="%"
                    valueStyle={{ color: (typeof safeResults.annual_returns === 'number' && safeResults.annual_returns >= 0) ? '#3f8600' : '#cf1322' }}
                  />
                </Col>
                <Col span={6}>
                  <Statistic
                    title="最大回撤"
                    value={typeof safeResults.max_drawdown === 'number' ? safeResults.max_drawdown * 100 : 0}
                    precision={2}
                    suffix="%"
                    valueStyle={{ color: '#cf1322' }}
                  />
                </Col>
                <Col span={6}>
                  <Statistic
                    title="夏普比率"
                    value={typeof safeResults.sharpe_ratio === 'number' ? safeResults.sharpe_ratio : 0}
                    precision={2}
                  />
                </Col>
              </Row>
            </Card>
          </Col>

          {/* 插入净值曲线折线图 */}
          <Col span={24}>
            <Card title="净值曲线" style={{ marginTop: 16 }}>
              {Array.isArray(safeResults?.equity_curve) && safeResults.equity_curve.length > 0 ? (
                <Line {...equityConfig} height={300} />
              ) : (
                <Alert 
                  type="warning" 
                  message="暂无净值曲线数据" 
                  description="系统无法获取完整的净值曲线数据，请检查回测是否正常完成。" 
                />
              )}
              {/* 新增：渲染base64图片 */}
              {safeResults.equity_curve_base64 && typeof safeResults.equity_curve_base64 === 'string' && (
                <div style={{ textAlign: 'center', margin: '16px 0' }}>
                  <p>净值曲线（Base64图片）:</p>
                  <img
                    src={`data:image/png;base64,${safeResults.equity_curve_base64}`}
                    alt="净值曲线"
                    style={{ maxWidth: '100%' }}
                  />
                </div>
              )}
            </Card>
          </Col>

          {/* 如果没有base64图片，尝试显示URL图片 */}
          {!hasBase64Chart && hasChartImage && (
            <Col span={24}>
              <Card title="回测分析图表" style={{ marginTop: 16 }}>
                <div style={{ textAlign: 'center' }}>
                  <p>图片URL: {chartImageUrl}</p>
                  <Image
                    src={chartImageUrl}
                    alt="回测分析图表"
                    style={{ maxWidth: '100%' }}
                    fallback="data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjIwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMjAwIiBoZWlnaHQ9IjIwMCIgZmlsbD0iI2VlZWVlZSIvPjx0ZXh0IHg9IjUwJSIgeT0iNTAlIiBmb250LXNpemU9IjE0IiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBhbGlnbm1lbnQtYmFzZWxpbmU9Im1pZGRsZSIgZmlsbD0iIzk5OTk5OSI+5Zu+54mH5Yqg6L295aSx6LSlPC90ZXh0Pjwvc3ZnPg=="
                    onError={() => {
                      console.warn('图表URL图片加载失败，请检查后端服务');
                    }}
                  />
                </div>
              </Card>
            </Col>
          )}
          
          {/* 如果既没有base64也没有URL，显示提示 */}
          {!hasBase64Chart && !hasChartImage && safeResults?.status === 'completed' && (
            <Col span={24}>
              <Card title="回测分析图表" style={{ marginTop: 16 }}>
                <Alert
                  type="info"
                  message="图表数据正在生成中"
                  description="如果长时间未显示，请刷新页面或重新查看回测结果。"
                />
              </Card>
            </Col>
          )}
        </Row>

        {/* AI分析结果模态框 */}
        <Modal
          title="AI智能分析结果"
          visible={aiModalVisible}
          onCancel={() => setAiModalVisible(false)}
          footer={[
            <Button key="close" onClick={() => setAiModalVisible(false)}>
              关闭
            </Button>
          ]}
          width={800}
        >
          {aiAnalysis ? (
            <div>
              {/* 安全检查：确保aiAnalysis不包含错误对象 */}
              {(() => {
                // 检查aiAnalysis是否包含错误对象（如果是字符串，直接显示）
                if (aiAnalysis && typeof aiAnalysis === 'string') {
                  return (
                    <div style={{ padding: '15px', backgroundColor: '#f8f9fa', borderRadius: '6px' }}>
                      <pre style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{aiAnalysis}</pre>
                    </div>
                  );
                }
                
                // 如果是对象，检查结构
                if (aiAnalysis && typeof aiAnalysis === 'object' && !Array.isArray(aiAnalysis)) {
                  // 检查是否包含错误对象（确保value是对象，不是字符串）
                  const hasError = Object.values(aiAnalysis).some(value => {
                    // 跳过null和undefined
                    if (!value) return false;
                    // 确保是对象而不是字符串或数组
                    if (typeof value !== 'object' || Array.isArray(value)) return false;
                    // 检查是否是错误对象
                    return 'type' in value && 'msg' in value;
                  });
                  
                  if (hasError) {
                    console.error('AI分析结果包含错误对象，无法渲染:', aiAnalysis);
                    return (
                      <Alert
                        type="error"
                        message="AI分析数据错误"
                        description="AI分析结果包含错误信息，无法显示。请重新进行AI分析。"
                      />
                    );
                  }
                }
                
                // 如果有analysis_text字段（字符串格式的完整分析），直接显示
                if (aiAnalysis && aiAnalysis.analysis_text && typeof aiAnalysis.analysis_text === 'string') {
                  return (
                    <div style={{ padding: '15px', backgroundColor: '#f8f9fa', borderRadius: '6px' }}>
                      <pre style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{aiAnalysis.analysis_text}</pre>
                    </div>
                  );
                }
                
                return (
                  <>
                    {aiAnalysis.strategy_evaluation && typeof aiAnalysis.strategy_evaluation === 'string' && (
                       <div style={{ marginBottom: '20px' }}>
                         <h4>🎯 策略评估</h4>
                         <div style={{ padding: '15px', backgroundColor: '#f8f9fa', borderRadius: '6px' }}>
                           <pre style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{aiAnalysis.strategy_evaluation}</pre>
                         </div>
                       </div>
                     )}
                     
                     {aiAnalysis.risk_analysis && typeof aiAnalysis.risk_analysis === 'string' && (
                       <div style={{ marginBottom: '20px' }}>
                         <h4>⚠️ 风险分析</h4>
                         <div style={{ padding: '15px', backgroundColor: '#fff3cd', borderRadius: '6px' }}>
                           <pre style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{aiAnalysis.risk_analysis}</pre>
                         </div>
                       </div>
                     )}
                     
                     {aiAnalysis.improvement_suggestions && typeof aiAnalysis.improvement_suggestions === 'string' && (
                       <div style={{ marginBottom: '20px' }}>
                         <h4>💡 改进建议</h4>
                         <div style={{ padding: '15px', backgroundColor: '#d1ecf1', borderRadius: '6px' }}>
                           <pre style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{aiAnalysis.improvement_suggestions}</pre>
                         </div>
                       </div>
                     )}
                     
                     {aiAnalysis.market_conditions && typeof aiAnalysis.market_conditions === 'string' && (
                       <div style={{ marginBottom: '20px' }}>
                         <h4>🌍 市场环境分析</h4>
                         <div style={{ padding: '15px', backgroundColor: '#d4edda', borderRadius: '6px' }}>
                           <pre style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{aiAnalysis.market_conditions}</pre>
                         </div>
                       </div>
                     )}
                     
                     {/* 处理其他可能的字段 */}
                     {Object.entries(aiAnalysis).map(([key, value]) => {
                       // 跳过已经处理的字段和空值
                       if (['strategy_evaluation', 'risk_analysis', 'improvement_suggestions', 'market_conditions'].includes(key) || !value) {
                         return null;
                       }
                       
                       // 检查是否是错误对象
                       if (value && typeof value === 'object' && 'type' in value && 'msg' in value) {
                         console.warn(`AI分析结果字段 ${key} 包含错误对象，跳过渲染:`, value);
                         return null;
                       }
                       
                       // 只渲染字符串类型的内容
                       if (typeof value === 'string') {
                         return (
                           <div key={key} style={{ marginBottom: '20px' }}>
                             <h4>📊 {key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}</h4>
                             <div style={{ padding: '15px', backgroundColor: '#f8f9fa', borderRadius: '6px' }}>
                               <pre style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{value}</pre>
                             </div>
                           </div>
                         );
                       }
                       
                       // 如果是对象，显示调试信息
                       if (typeof value === 'object') {
                         console.warn(`AI分析结果包含对象字段 ${key}:`, value);
                         return null;
                       }
                       
                       return null;
                     })}
                  </>
                );
              })()}
            </div>
          ) : (
            <div style={{ textAlign: 'center', padding: '40px' }}>
              <Spin size="large" />
              <p style={{ marginTop: '16px' }}>AI分析中，请稍候...</p>
            </div>
          )}
        </Modal>
      </div>
    </ErrorBoundary>
  );
};

export default BacktestResults;