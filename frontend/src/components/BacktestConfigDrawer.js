import React from 'react';
import { Drawer, Form, DatePicker, InputNumber, Select, Space, Button, Divider } from 'antd';
import moment from 'moment';

const { RangePicker } = DatePicker;

const BacktestConfigDrawer = ({ visible, onClose, onStart, loading }) => {
  const [form] = Form.useForm();

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      const config = {
        ...values,
        start_date: values.date_range[0].format('YYYY-MM-DD'),
        end_date: values.date_range[1].format('YYYY-MM-DD'),
      };
      onStart(config);
    } catch (error) {
      console.error('表单验证失败:', error);
    }
  };

  return (
    <Drawer
      title="回测配置"
      width={400}
      open={visible}
      onClose={onClose}
      footer={
        <Space>
          <Button onClick={onClose}>取消</Button>
          <Button type="primary" loading={loading} onClick={handleSubmit}>
            开始回测
          </Button>
        </Space>
      }
    >
      <Form
        form={form}
        layout="vertical"
        initialValues={{
          initial_capital: 1000000,
          date_range: [moment().subtract(1, 'year'), moment()],
          commission_rate: 0.0003,
          slippage: 0.0001,
          position_size: 0.1,
          benchmark: '000300.SH'
        }}
      >
        <Form.Item
          name="date_range"
          label="回测区间"
          rules={[{ required: true, message: '请选择回测区间' }]}
        >
          <RangePicker style={{ width: '100%' }} />
        </Form.Item>

        <Form.Item
          name="initial_capital"
          label="初始资金"
          rules={[{ required: true, message: '请输入初始资金' }]}
        >
          <InputNumber
            style={{ width: '100%' }}
            min={100000}
            max={100000000}
            step={100000}
            formatter={value => `¥ ${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',')}
            parser={value => value.replace(/\¥\s?|(,*)/g, '')}
          />
        </Form.Item>

        <Divider>交易成本</Divider>

        <Form.Item
          name="commission_rate"
          label="手续费率"
          rules={[{ required: true, message: '请输入手续费率' }]}
        >
          <InputNumber
            style={{ width: '100%' }}
            min={0}
            max={0.01}
            step={0.0001}
            formatter={value => `${(value * 100).toFixed(2)}%`}
            parser={value => value.replace('%', '') / 100}
          />
        </Form.Item>

        <Form.Item
          name="slippage"
          label="滑点"
          rules={[{ required: true, message: '请输入滑点' }]}
        >
          <InputNumber
            style={{ width: '100%' }}
            min={0}
            max={0.01}
            step={0.0001}
            formatter={value => `${(value * 100).toFixed(2)}%`}
            parser={value => value.replace('%', '') / 100}
          />
        </Form.Item>

        <Divider>仓位控制</Divider>

        <Form.Item
          name="position_size"
          label="单次持仓比例"
          rules={[{ required: true, message: '请输入单次持仓比例' }]}
        >
          <InputNumber
            style={{ width: '100%' }}
            min={0.01}
            max={1}
            step={0.01}
            formatter={value => `${(value * 100).toFixed(0)}%`}
            parser={value => value.replace('%', '') / 100}
          />
        </Form.Item>

        <Form.Item
          name="benchmark"
          label="基准指数"
          rules={[{ required: true, message: '请选择基准指数' }]}
        >
          <Select>
            <Select.Option value="000300.SH">沪深300</Select.Option>
            <Select.Option value="000905.SH">中证500</Select.Option>
            <Select.Option value="000016.SH">上证50</Select.Option>
            <Select.Option value="399006.SZ">创业板指</Select.Option>
          </Select>
        </Form.Item>
      </Form>
    </Drawer>
  );
};

export default BacktestConfigDrawer; 