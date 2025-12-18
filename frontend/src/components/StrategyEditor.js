import React, { useState } from 'react';
import { Card, Form, Input, Button, message } from 'antd';
import MonacoEditor from '@monaco-editor/react';

const StrategyEditor = ({ onSave, initialCode = '' }) => {
  const [form] = Form.useForm();
  const [code, setCode] = useState(initialCode);
  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    try {
      setSaving(true);
      const values = await form.validateFields();
      const strategy = {
        ...values,
        code
      };
      
      const result = await onSave(strategy);
      if (result) {
        message.success('策略保存成功');
      }
    } catch (error) {
      if (error.response?.status === 401) {
        message.error('登录已过期，请重新登录');
      } else if (error.name === 'ValidationError') {
        message.error('请检查表单填写是否正确');
      } else {
        message.error('保存失败：' + (error.response?.data?.detail || error.message));
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <div style={{ padding: '24px' }}>
      <Card title="策略编辑器">
        <Form
          form={form}
          layout="vertical"
          initialValues={{
            name: '',
            description: '',
            initial_cash: 1000000
          }}
        >
          <Form.Item
            name="name"
            label="策略名称"
            rules={[{ required: true, message: '请输入策略名称' }]}
          >
            <Input placeholder="请输入策略名称" />
          </Form.Item>

          <Form.Item
            name="description"
            label="策略描述"
          >
            <Input.TextArea rows={4} placeholder="请输入策略描述" />
          </Form.Item>

          <Form.Item
            name="initial_cash"
            label="初始资金"
            rules={[{ required: true, message: '请输入初始资金' }]}
          >
            <Input type="number" prefix="¥" />
          </Form.Item>

          <Form.Item label="策略代码">
            <MonacoEditor
              height="500px"
              language="python"
              theme="vs-dark"
              value={code}
              onChange={setCode}
              options={{
                minimap: { enabled: false },
                scrollBeyondLastLine: false,
                fontSize: 14
              }}
            />
          </Form.Item>

          <Form.Item>
            <Button 
              type="primary" 
              onClick={handleSave}
              loading={saving}
              block
            >
              保存策略
            </Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
};

export default StrategyEditor; 