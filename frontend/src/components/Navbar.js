import React, { useState, useEffect } from 'react';
import { Layout, Menu, Button, Avatar } from 'antd';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import {
  HomeOutlined,
  CodeOutlined,
  LineChartOutlined,
  BookOutlined,
  LoginOutlined,
  UserOutlined,
  LogoutOutlined,
  StockOutlined,
  RobotOutlined
} from '@ant-design/icons';
import { isAuthenticated, logout } from '../utils/auth';
import AiChatDialog from './AiChatDialog';

const { Header } = Layout;

const Navbar = () => {
  const [auth, setAuth] = useState(false);
  const [chatVisible, setChatVisible] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    setAuth(isAuthenticated());
  }, [location]);

  const handleLogout = () => {
    logout();
    setAuth(false);
    navigate('/login');
  };

  return (
    <Header style={{ position: 'fixed', zIndex: 1, width: '100%', display: 'flex', justifyContent: 'space-between' }}>
      <div className="logo" style={{ color: 'white', fontWeight: 'bold', fontSize: '18px' }}>
        量化交易平台
      </div>
      <Menu theme="dark" mode="horizontal" selectedKeys={[location.pathname]} style={{ flex: 1, marginLeft: '20px' }}>
        {auth ? (
          <>
            <Menu.Item key="/" icon={<HomeOutlined />}>
              <Link to="/">首页</Link>
            </Menu.Item>
            <Menu.Item key="/strategy-builder" icon={<CodeOutlined />}>
              <Link to="/strategy-builder">策略编辑器</Link>
            </Menu.Item>
            <Menu.Item key="/visual-strategy" icon={<CodeOutlined />}>
              <Link to="/visual-strategy">可视化策略</Link>
            </Menu.Item>
            <Menu.Item key="/stock-data" icon={<StockOutlined />}>
              <Link to="/stock-data">股票数据</Link>
            </Menu.Item>
          </>
        ) : null}
        <Menu.Item key="/tutorials" icon={<BookOutlined />}>
          <Link to="/tutorials">教程</Link>
        </Menu.Item>
      </Menu>
      <div>
        {auth && (
          <Button 
            type="text" 
            icon={<RobotOutlined />} 
            style={{ color: 'white', marginRight: '8px' }} 
            onClick={() => setChatVisible(true)}
            title="AI助手"
          >
            AI助手
          </Button>
        )}
        {auth ? (
          <Button type="text" icon={<LogoutOutlined />} style={{ color: 'white' }} onClick={handleLogout}>
            退出
          </Button>
        ) : (
          <>
            <Button type="text" icon={<LoginOutlined />} style={{ color: 'white' }} onClick={() => navigate('/login')}>
              登录
            </Button>
            <Button type="text" icon={<UserOutlined />} style={{ color: 'white' }} onClick={() => navigate('/register')}>
              注册
            </Button>
          </>
        )}
      </div>
      {auth && (
        <AiChatDialog 
          visible={chatVisible} 
          onClose={() => setChatVisible(false)} 
        />
      )}
    </Header>
  );
};

export default Navbar; 