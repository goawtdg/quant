import React, { useState } from 'react';
import { Card, Form, Input, Button, DatePicker, Select, message, Space, Divider } from 'antd';
import { useParams, useNavigate } from 'react-router-dom';
import BacktestResults from '../components/BacktestResults';
import axios from '../utils/axios';

const { RangePicker } = DatePicker;
const { Option } = Select;

const Backtest = () => {
  const [form] = Form.useForm();
  const { strategyId } = useParams();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [backtestId, setBacktestId] = useState(null);

  const onFinish = async (values) => {
    try {
      setLoading(true);
      const response = await axios.post('/api/backtest', {
        strategy_id: strategyId,
        start_date: values.dateRange[0].format('YYYY-MM-DD'),
        end_date: values.dateRange[1].format('YYYY-MM-DD'),
        initial_capital: values.initialCapital,
        commission_rate: values.commissionRate,
        slippage: values.slippage,
        benchmark: values.benchmark
      });

      setBacktestId(response.data.backtest_id);
      message.success('回测任务已提交，正在生成结果...');
    } catch (error) {
      console.error('提交回测任务失败:', error);
      message.error('提交回测任务失败，请重试');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: '20px' }}>
      <Card title="策略回测">
        <Form
          form={form}
          layout="vertical"
          onFinish={onFinish}
          initialValues={{
            initialCapital: 1000000,
            commissionRate: 0.0003,
            slippage: 0.0001,
            benchmark: '000300.SH'
          }}
        >
          <Form.Item
            name="dateRange"
            label="回测时间范围"
            rules={[{ required: true, message: '请选择回测时间范围' }]}
          >
            <RangePicker style={{ width: '100%' }} />
          </Form.Item>

          <Form.Item
            name="initialCapital"
            label="初始资金"
            rules={[{ required: true, message: '请输入初始资金' }]}
          >
            <Input type="number" min={10000} />
          </Form.Item>

          <Form.Item
            name="commissionRate"
            label="手续费率"
            rules={[{ required: true, message: '请输入手续费率' }]}
          >
            <Input type="number" min={0} step={0.0001} />
          </Form.Item>

          <Form.Item
            name="slippage"
            label="滑点"
            rules={[{ required: true, message: '请输入滑点' }]}
          >
            <Input type="number" min={0} step={0.0001} />
          </Form.Item>

          <Form.Item
            name="benchmark"
            label="基准指数"
            rules={[{ required: true, message: '请选择基准指数' }]}
          >
            <Select>
              <Option value="000300.SH">沪深300</Option>
              <Option value="000905.SH">中证500</Option>
              <Option value="000852.SH">中证1000</Option>
            </Select>
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                开始回测
              </Button>
              <Button onClick={() => navigate(-1)}>
                返回
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Card>

      {backtestId && (
        <>
          <Divider />
          <BacktestResults backtestId={backtestId} />
        </>
      )}
    </div>
  );
};

export default Backtest; 