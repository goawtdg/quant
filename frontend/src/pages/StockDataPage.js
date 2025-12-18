import React, { useState } from 'react';
import { Row, Col, Card, Select, Input, Button, Space, Typography, Divider } from 'antd';
import StockChart from '../components/StockChart';

const { Option } = Select;
const { Title, Text } = Typography;
const { Search } = Input;

// 预定义的一些热门股票
const popularStocks = [
  { code: '000001.SZ', name: '平安银行' },
  { code: '600519.SH', name: '贵州茅台' },
  { code: '000858.SZ', name: '五粮液' },
  { code: '601318.SH', name: '中国平安' },
  { code: '600036.SH', name: '招商银行' }
];

const StockDataPage = () => {
  const [selectedStock, setSelectedStock] = useState('000001.SZ');
  const [days, setDays] = useState(30);
  const [searchValue, setSearchValue] = useState('');

  const handleStockChange = (value) => {
    setSelectedStock(value);
  };

  const handleDaysChange = (value) => {
    setDays(value);
  };

  const handleSearch = (value) => {
    if (value) {
      setSelectedStock(value);
    }
  };

  return (
    <div style={{ padding: '20px' }}>
      <Title level={2}>实时股票数据</Title>
      <Text type="secondary">使用真实API数据，展示股票历史价格和技术指标</Text>
      
      <Row gutter={[16, 16]} style={{ marginTop: '20px' }}>
        <Col span={24}>
          <Card>
            <Space direction="horizontal" size="middle" style={{ marginBottom: '20px' }}>
              <Select
                showSearch
                style={{ width: 200 }}
                placeholder="选择股票"
                optionFilterProp="children"
                value={selectedStock}
                onChange={handleStockChange}
              >
                {popularStocks.map(stock => (
                  <Option key={stock.code} value={stock.code}>{stock.name} ({stock.code})</Option>
                ))}
              </Select>
              
              <Search
                placeholder="输入股票代码"
                allowClear
                enterButton="查询"
                style={{ width: 250 }}
                value={searchValue}
                onChange={(e) => setSearchValue(e.target.value)}
                onSearch={handleSearch}
              />
              
              <Select
                style={{ width: 120 }}
                placeholder="时间范围"
                value={days}
                onChange={handleDaysChange}
              >
                <Option value={7}>7天</Option>
                <Option value={30}>30天</Option>
                <Option value={90}>90天</Option>
                <Option value={180}>180天</Option>
                <Option value={365}>1年</Option>
              </Select>
            </Space>
            
            <Divider />
            
            <StockChart stockCode={selectedStock} days={days} height={500} />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default StockDataPage; 