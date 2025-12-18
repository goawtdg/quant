import React, { useState, useEffect } from 'react';
import { Card, Spin, Alert, Select, Radio, Space, Typography, Row, Col } from 'antd';
import { Line } from '@ant-design/charts';
import axios from '../utils/axios';

const { Option } = Select;
const { Title, Text } = Typography;

const StockChart = ({ stockCode, days = 30, height = 400, onDaysChange }) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [stockData, setStockData] = useState([]);
  const [selectedIndicator, setSelectedIndicator] = useState('close');
  
  // 可选的技术指标
  const indicators = [
    { value: 'close', label: '收盘价' },
    { value: 'ma5', label: '5日均线' },
    { value: 'ma10', label: '10日均线' },
    { value: 'ma20', label: '20日均线' },
    { value: 'ma60', label: '60日均线' }
  ];

  useEffect(() => {
    fetchStockData();
  }, [stockCode, days]);

  const fetchStockData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await axios.get(`/api/stocks/realtime/${stockCode}?days=${days}`);
      
      if (response.data && response.data.data) {
        // 处理数据，确保日期是按照时间顺序排列的
        const sortedData = [...response.data.data].sort((a, b) => 
          new Date(a.date) - new Date(b.date)
        );
        
        // 为每个数据点添加数据源标识
        const processedData = [];
        
        // 添加收盘价数据
        sortedData.forEach(item => {
          processedData.push({
            date: item.date,
            value: item.close,
            type: '收盘价'
          });
        });
        
        // 添加MA5数据
        sortedData.forEach(item => {
          if (item.ma5 !== null) {
            processedData.push({
              date: item.date,
              value: item.ma5,
              type: 'MA5'
            });
          }
        });
        
        // 添加MA10数据
        sortedData.forEach(item => {
          if (item.ma10 !== null) {
            processedData.push({
              date: item.date,
              value: item.ma10,
              type: 'MA10'
            });
          }
        });
        
        // 添加MA20数据
        sortedData.forEach(item => {
          if (item.ma20 !== null) {
            processedData.push({
              date: item.date,
              value: item.ma20,
              type: 'MA20'
            });
          }
        });
        
        // 添加MA60数据
        sortedData.forEach(item => {
          if (item.ma60 !== null) {
            processedData.push({
              date: item.date,
              value: item.ma60,
              type: 'MA60'
            });
          }
        });
        
        setStockData(processedData);
      } else {
        setError('获取股票数据失败，返回数据格式不正确');
      }
    } catch (err) {
      console.error('获取股票数据失败:', err);
      setError(`获取股票数据失败: ${err.message || '未知错误'}`);
    } finally {
      setLoading(false);
    }
  };

  // 图表配置
  const config = {
    data: stockData,
    xField: 'date',
    yField: 'value',
    seriesField: 'type',
    smooth: true,
    animation: {
      appear: {
        animation: 'path-in',
        duration: 1000,
      },
    },
    legend: {
      position: 'top',
    },
    tooltip: {
      showMarkers: false,
    },
    yAxis: {
      title: {
        text: '价格',
      },
    },
    xAxis: {
      title: {
        text: '日期',
      },
    },
    point: {
      size: 5,
      shape: 'diamond',
      style: {
        fill: 'white',
        stroke: '#5B8FF9',
        lineWidth: 2,
      },
    },
    interactions: [
      {
        type: 'marker-active',
      },
    ],
  };

  const handleRefresh = () => {
    fetchStockData();
  };

  const handleDaysChange = (value) => {
    if (onDaysChange) {
      onDaysChange(value);
    }
  };

  return (
    <Card 
      title={`${stockCode} 股票走势图`} 
      extra={
        <Space>
          <Radio.Group 
            value={days} 
            onChange={(e) => handleDaysChange(e.target.value)}
            buttonStyle="solid"
            size="small"
          >
            <Radio.Button value={7}>7天</Radio.Button>
            <Radio.Button value={30}>30天</Radio.Button>
            <Radio.Button value={90}>90天</Radio.Button>
            <Radio.Button value={180}>180天</Radio.Button>
            <Radio.Button value={365}>1年</Radio.Button>
          </Radio.Group>
          <a href="#" onClick={(e) => { e.preventDefault(); handleRefresh(); }}>刷新</a>
        </Space>
      }
    >
      {loading ? (
        <div style={{ height, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Spin size="large" tip="加载中..." />
        </div>
      ) : error ? (
        <Alert type="error" message={error} />
      ) : (
        <div style={{ height }}>
          <Line {...config} height={height - 50} />
        </div>
      )}
    </Card>
  );
};

export default StockChart; 