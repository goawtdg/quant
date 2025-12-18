import axios from 'axios';
import { message } from 'antd';

// 创建专门用于AI请求的axios实例
// 强制使用8001端口，避免环境变量配置错误
const API_BASE_URL = process.env.REACT_APP_API_URL;
const BASE_URL = API_BASE_URL && !API_BASE_URL.includes('8001') 
  ? API_BASE_URL 
  : 'http://localhost:8001';

const aiInstance = axios.create({
  baseURL: BASE_URL,
  timeout: 1800000, // 30分钟超时，给AI服务足够响应时间
  headers: {
    'Content-Type': 'application/json',
  },
});

// 在开发环境中打印配置，方便调试
if (process.env.NODE_ENV === 'development') {
  console.log('🔧 AI Axios 配置:', {
    REACT_APP_API_URL: process.env.REACT_APP_API_URL,
    BASE_URL: BASE_URL,
    finalBaseURL: aiInstance.defaults.baseURL
  });
}

// 请求拦截器
aiInstance.interceptors.request.use(
  config => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    
    // 为AI请求添加特殊标识
    config.metadata = { startTime: new Date() };
    
    // 构建完整URL用于调试
    const fullUrl = `${config.baseURL || ''}${config.url || ''}`;
    console.log('🤖 开始AI请求:', {
      method: config.method?.toUpperCase(),
      url: config.url,
      fullUrl: fullUrl,
      baseURL: config.baseURL,
      headers: config.headers
    });
    
    return config;
  },
  error => {
    console.error('AI请求配置错误:', error);
    return Promise.reject(error);
  }
);

// 响应拦截器
aiInstance.interceptors.response.use(
  response => {
    const duration = new Date() - response.config.metadata.startTime;
    console.log(`✅ AI请求完成: ${response.config.url}, 耗时: ${duration}ms`);
    return response;
  },
  error => {
    console.error('❌ AI请求失败:', error);
    console.error('错误详情:', {
      message: error.message,
      code: error.code,
      hasResponse: !!error.response,
      hasRequest: !!error.request,
      responseStatus: error.response?.status,
      responseData: error.response?.data
    });
    
    if (error.code === 'ECONNABORTED') {
      message.warning('AI服务响应超时，将使用备用分析结果', 5);
    } else if (error.response) {
      // 后端API已响应，但可能有错误
      switch (error.response.status) {
        case 401:
          if (!window.location.pathname.includes('/login')) {
            localStorage.removeItem('token');
            window.location.href = '/login';
            message.error('登录已过期，请重新登录');
          }
          break;
        case 500:
          // 后端返回500，可能是AI服务失败，但后端应该已提供备用响应
          // 如果响应中有数据，说明后端已经处理了
          if (error.response.data) {
            console.warn('后端返回错误但包含数据，可能是备用响应:', error.response.data);
            // 不显示错误，让调用方处理响应数据
            return Promise.resolve(error.response);  // 返回响应而不是reject
          } else {
            message.error('服务器内部错误，请稍后重试', 5);
          }
          break;
        default:
          // 其他状态码，如果响应中有数据，可能是备用响应
          if (error.response.data && typeof error.response.data === 'object') {
            console.warn('后端返回错误但包含数据，可能是备用响应:', error.response.data);
            return Promise.resolve(error.response);  // 返回响应而不是reject
          } else {
            message.warning(`请求失败 (${error.response.status}): ${error.response.data?.detail || '未知错误'}`, 5);
          }
      }
    } else if (error.request) {
      // 网络错误：无法连接到后端API服务器
      const requestUrl = error.config ? `${error.config.baseURL || ''}${error.config.url || ''}` : '未知URL';
      console.error('后端API连接失败 - 请求已发送但无响应:', {
        request: error.request,
        requestUrl: requestUrl,
        baseURL: error.config?.baseURL,
        url: error.config?.url,
        method: error.config?.method
      });
      message.error(`无法连接到后端服务器 (${requestUrl})，请检查：\n1. 后端服务是否运行 (http://localhost:8001)\n2. 网络连接是否正常\n3. 浏览器控制台查看详细错误`, 10);
    } else {
      // 请求配置错误
      message.error('请求配置错误: ' + (error.message || '未知错误'), 5);
      console.error('请求配置错误:', error);
    }
    
    // 只有在没有返回响应时才reject
    if (!error.response || !error.response.data) {
      return Promise.reject(error);
    }
    // 如果有响应数据，返回响应对象以便调用方可以获取备用数据
    return Promise.resolve(error.response);
  }
);

export default aiInstance;
