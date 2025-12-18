import React from 'react';
import { Layout, Menu, Card, Row, Col, Statistic } from 'antd';
import {
  UserOutlined,
  BarChartOutlined,
  SettingOutlined,
  LogoutOutlined,
  CodeOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';

const { Header, Sider, Content } = Layout;

const Dashboard = () => {
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem('token');
    navigate('/');
  };

  const handleMenuClick = (e) => {
    if (e.key === '2') {
      navigate('/strategy-builder');
    } else if (e.key === '4') {
      handleLogout();
    }
  };

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider width={200} className="site-layout-background">
        <Menu
          mode="inline"
          defaultSelectedKeys={['1']}
          style={{ height: '100%', borderRight: 0 }}
          onClick={handleMenuClick}
        >
          <Menu.Item key="1" icon={<UserOutlined />}>
            个人信息
          </Menu.Item>
          <Menu.Item key="2" icon={<CodeOutlined />}>
            策略编辑器
          </Menu.Item>
          <Menu.Item key="3" icon={<BarChartOutlined />}>
            策略回测
          </Menu.Item>
          <Menu.Item key="5" icon={<SettingOutlined />}>
            系统设置
          </Menu.Item>
          <Menu.Item key="4" icon={<LogoutOutlined />}>
            退出登录
          </Menu.Item>
        </Menu>
      </Sider>
      <Layout style={{ padding: '0 24px 24px' }}>
        <Header style={{ background: '#fff', padding: 0 }} />
        <Content
          style={{
            padding: 24,
            margin: 0,
            minHeight: 280,
          }}
        >
          <Row gutter={16}>
            <Col span={6}>
              <Card>
                <Statistic
                  title="策略总数"
                  value={0}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="回测次数"
                  value={0}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="平均收益率"
                  value={0}
                  suffix="%"
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="最大回撤"
                  value={0}
                  suffix="%"
                />
              </Card>
            </Col>
          </Row>
        </Content>
      </Layout>
    </Layout>
  );
};

export default Dashboard; 