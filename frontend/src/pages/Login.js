import React, { useState } from 'react';
import { Form, Input, Button, Card, message } from 'antd';
import { UserOutlined, LockOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import axios from '../utils/axios';

const Login = () => {
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const onFinish = async (values) => {
    setLoading(true);
    console.log('开始登录请求:', values);
    try {
      // 使用OAuth2标准的表单格式
      const formData = new URLSearchParams();
      formData.append('username', values.username);
      formData.append('password', values.password);
      
      console.log('发送登录请求到:', '/api/auth/login');
      console.log('请求数据:', formData.toString());
      
      const response = await axios.post('/api/auth/login', formData, {
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded'
        }
      });
      
      console.log('登录响应:', response);
      
      if (response.data && response.data.access_token) {
        localStorage.setItem('token', response.data.access_token);
        message.success('登录成功！');
        navigate('/');
      } else {
        throw new Error('登录响应中没有token');
      }
    } catch (error) {
      console.error('登录错误:', error);
      
      // 更详细的错误处理
      if (error.response) {
        // 服务器响应了错误
        message.error(error.response.data?.detail || '登录失败，请检查用户名和密码');
      } else if (error.request) {
        // 请求发送了但没有收到响应
        console.error('网络请求失败:', error.request);
        message.error('网络连接失败，请检查网络连接或稍后重试');
      } else {
        // 其他错误
        console.error('请求配置错误:', error.message);
        message.error('登录请求失败，请稍后重试');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ 
      display: 'flex', 
      justifyContent: 'center', 
      alignItems: 'center', 
      minHeight: '80vh' 
    }}>
      <Card title="用户登录" style={{ width: 400 }}>
        <Form
          name="login"
          initialValues={{ remember: true }}
          onFinish={onFinish}
        >
          <Form.Item
            name="username"
            rules={[{ required: true, message: '请输入用户名！' }]}
          >
            <Input prefix={<UserOutlined />} placeholder="用户名" />
          </Form.Item>

          <Form.Item
            name="password"
            rules={[{ required: true, message: '请输入密码！' }]}
          >
            <Input.Password prefix={<LockOutlined />} placeholder="密码" />
          </Form.Item>

          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} block>
              登录
            </Button>
          </Form.Item>

          <Form.Item>
            <Button type="link" onClick={() => navigate('/register')} block>
              还没有账号？立即注册
            </Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
};

export default Login; 