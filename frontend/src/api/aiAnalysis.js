import aiAxios from '../utils/aiAxios';

// 表格分析
export const analyzeTable = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await aiAxios.post('/api/ai-analysis/analyze-table', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

// 策略设计
export const designStrategy = async (data) => {
  const response = await aiAxios.post('/api/ai-analysis/design-strategy', data);
  return response.data;
};

// 回测分析
export const analyzeBacktest = async (data) => {
  const response = await aiAxios.post('/api/ai-analysis/analyze-backtest', data);
  return response.data;
};

// 策略优化
export const optimizeStrategy = async (data) => {
  const response = await aiAxios.post('/api/ai-analysis/optimize-strategy', data);
  return response.data;
};

// 市场洞察
export const generateMarketInsights = async (data) => {
  const response = await aiAxios.post('/api/ai-analysis/market-insights', data);
  return response.data;
};

// 测试AI服务连接
export const testAiConnection = async () => {
  const response = await aiAxios.post('/api/ai-analysis/test-connection');
  return response.data;
}; 