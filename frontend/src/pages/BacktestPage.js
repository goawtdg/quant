import React, { useState } from 'react';
import { Layout, Menu, message } from 'antd';
import StrategyEditor from '../components/StrategyEditor';
import BacktestResults from '../components/BacktestResults';
import axios from '../utils/axios';

const { Header, Content } = Layout;

const BacktestPage = () => {
  const [activeTab, setActiveTab] = useState('editor');
  const [backtestId, setBacktestId] = useState(null);

  const handleSaveStrategy = async (strategy) => {
    try {
      // 先检查token是否存在
      const token = localStorage.getItem('token');
      if (!token) {
        message.error('未登录或登录已过期，请重新登录');
        window.location.href = '/login';
        return null;
      }

      const response = await axios.post('http://localhost:8001/api/strategies/', strategy, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.status === 201 || response.status === 200) {
        message.success('策略保存成功');
        return response.data;
      } else {
        throw new Error('保存失败');
      }
    } catch (error) {
      if (error.response?.status === 401) {
        message.error('登录已过期，请重新登录');
        localStorage.removeItem('token');
        window.location.href = '/login';
        return null;
      }
      message.error('保存策略失败：' + (error.response?.data?.detail || error.message));
      return null;
    }
  };

  const handleRunBacktest = async (strategy) => {
    try {
      if (!strategy || !strategy.id) {
        message.error('请先保存策略');
        return;
      }

      const token = localStorage.getItem('token');
      if (!token) {
        message.error('未登录或登录已过期，请重新登录');
        window.location.href = '/login';
        return;
      }

      // 构造符合BacktestCreate模型的请求数据
      const backtestData = {
        strategy_id: strategy.id,
        start_date: new Date(new Date().setFullYear(new Date().getFullYear() - 1)).toISOString(), // 一年前
        end_date: new Date().toISOString(), // 当前日期
        initial_capital: 1000000, // 默认100万初始资金
        universe: Array.isArray(strategy.universe) && strategy.universe.length > 0 ? strategy.universe : ["000001.SZ"]
      };
      
      const response = await axios.post('/api/run', backtestData, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.data) {
        setBacktestId(response.data.id); // 只保存回测ID
        setActiveTab('results');
        message.success('回测完成');
      }
    } catch (error) {
      if (error.response?.status === 401) {
        message.error('登录已过期，请重新登录');
        localStorage.removeItem('token');
        window.location.href = '/login';
        return;
      }
      message.error('回测失败：' + (error.response?.data?.detail || error.message));
    }
  };

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header style={{ background: '#fff', padding: '0 24px' }}>
        <Menu
          mode="horizontal"
          selectedKeys={[activeTab]}
          onSelect={({ key }) => setActiveTab(key)}
        >
          <Menu.Item key="editor">策略编辑器</Menu.Item>
          <Menu.Item key="results">回测结果</Menu.Item>
        </Menu>
      </Header>
      
      <Content>
        {activeTab === 'editor' && (
          <StrategyEditor
            onSave={async (strategy) => {
              const savedStrategy = await handleSaveStrategy(strategy);
              if (savedStrategy) {
                await handleRunBacktest(savedStrategy);
              }
            }}
            initialCode={`def strategy(engine, data):
    # 在这里编写你的策略
    # 示例：简单的均线策略
    if 'MA5' not in data:
        return
        
    if data['MA5'] > data['MA10']:
        engine.buy('000001.SZ', data['close'], 100)
    elif data['MA5'] < data['MA10']:
        engine.sell('000001.SZ', data['close'], 100)`}
          />
        )}
        
        {activeTab === 'results' && backtestId && (
          <BacktestResults backtestId={backtestId} />
        )}
      </Content>
    </Layout>
  );
};

export default BacktestPage; 