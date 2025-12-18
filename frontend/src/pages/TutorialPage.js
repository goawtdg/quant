import React, { useState } from 'react';
import { Collapse, Typography, Card, Steps, Button, Row, Col, Divider, Image, Alert, Tag } from 'antd';
import { RightOutlined, InfoCircleOutlined, CheckCircleOutlined } from '@ant-design/icons';
import { Link } from 'react-router-dom';

const { Title, Paragraph, Text } = Typography;
const { Panel } = Collapse;
const { Step } = Steps;

const TutorialPage = () => {
  const [currentStep, setCurrentStep] = useState(0);

  const nextStep = () => {
    setCurrentStep(currentStep + 1);
  };

  const prevStep = () => {
    setCurrentStep(currentStep - 1);
  };

  const tutorialSteps = [
    {
      title: '平台介绍',
      content: (
        <div>
          <Title level={4}>欢迎使用量化交易平台</Title>
          <Paragraph>
            本平台提供专业的量化交易策略开发、回测和分析功能。通过可视化界面，您可以轻松构建和测试交易策略。
          </Paragraph>
          <Row gutter={[16, 16]}>
            <Col span={8}>
              <Card title="策略开发">
                <Text>使用可视化编辑器构建策略</Text>
              </Card>
            </Col>
            <Col span={8}>
              <Card title="回测分析">
                <Text>全面的策略回测和性能分析</Text>
              </Card>
            </Col>
            <Col span={8}>
              <Card title="AI辅助">
                <Text>智能分析和优化建议</Text>
              </Card>
            </Col>
          </Row>
        </div>
      )
    },
    {
      title: '快速入门',
      content: (
        <div>
          <Title level={4}>开始您的量化交易之旅</Title>
          <Collapse defaultActiveKey={['1']}>
            <Panel header="1. 创建策略" key="1">
              <Paragraph>
                点击导航栏的"策略构建"，进入策略编辑器。您可以选择：
              </Paragraph>
              <ul>
                <li>使用可视化编辑器拖拽组件构建策略</li>
                <li>导入现有的Python策略代码</li>
                <li>使用策略模板快速开始</li>
              </ul>
            </Panel>
            <Panel header="2. 回测策略" key="2">
              <Paragraph>
                在策略编辑器中，点击"回测"按钮，设置：
              </Paragraph>
              <ul>
                <li>回测时间范围</li>
                <li>初始资金</li>
                <li>交易成本</li>
                <li>基准指数</li>
              </ul>
            </Panel>
            <Panel header="3. 分析结果" key="3">
              <Paragraph>
                回测完成后，您可以查看：
              </Paragraph>
              <ul>
                <li>收益曲线</li>
                <li>交易记录</li>
                <li>性能指标</li>
                <li>AI分析报告</li>
              </ul>
            </Panel>
          </Collapse>
        </div>
      )
    },
    {
      title: '策略开发指南',
      content: (
        <div>
          <Title level={4}>策略开发最佳实践</Title>
          <Alert
            message="策略开发注意事项"
            description="在开发策略时，请注意以下几点："
            type="info"
            showIcon
            style={{ marginBottom: 16 }}
          />
          <Row gutter={[16, 16]}>
            <Col span={12}>
              <Card title="技术指标">
                <ul>
                  <li>选择合适的指标组合</li>
                  <li>注意指标的滞后性</li>
                  <li>避免过度拟合</li>
                </ul>
              </Card>
            </Col>
            <Col span={12}>
              <Card title="风险控制">
                <ul>
                  <li>设置止损条件</li>
                  <li>控制仓位大小</li>
                  <li>分散投资组合</li>
                </ul>
              </Card>
            </Col>
          </Row>
          <Divider />
          <Title level={4}>常用组件说明</Title>
          <Row gutter={[16, 16]}>
            <Col span={8}>
              <Card title="数据源">
                <Tag color="blue">股票数据</Tag>
                <Tag color="green">指数数据</Tag>
                <Tag color="orange">基本面数据</Tag>
              </Card>
            </Col>
            <Col span={8}>
              <Card title="技术指标">
                <Tag color="purple">MA</Tag>
                <Tag color="cyan">MACD</Tag>
                <Tag color="magenta">RSI</Tag>
              </Card>
            </Col>
            <Col span={8}>
              <Card title="交易信号">
                <Tag color="red">买入信号</Tag>
                <Tag color="volcano">卖出信号</Tag>
                <Tag color="gold">持仓信号</Tag>
              </Card>
            </Col>
          </Row>
        </div>
      )
    },
    {
      title: '回测分析指南',
      content: (
        <div>
          <Title level={4}>回测结果分析</Title>
          <Paragraph>
            回测完成后，您需要关注以下关键指标：
          </Paragraph>
          <Row gutter={[16, 16]}>
            <Col span={12}>
              <Card title="收益指标">
                <ul>
                  <li>总收益率</li>
                  <li>年化收益率</li>
                  <li>最大回撤</li>
                  <li>夏普比率</li>
                </ul>
              </Card>
            </Col>
            <Col span={12}>
              <Card title="风险指标">
                <ul>
                  <li>波动率</li>
                  <li>Beta系数</li>
                  <li>Alpha系数</li>
                  <li>信息比率</li>
                </ul>
              </Card>
            </Col>
          </Row>
          <Divider />
          <Title level={4}>AI分析报告</Title>
          <Alert
            message="AI分析功能"
            description="我们的AI系统会自动分析您的策略，提供："
            type="success"
            showIcon
          />
          <ul style={{ marginTop: 16 }}>
            <li>策略优劣势分析</li>
            <li>风险预警</li>
            <li>优化建议</li>
            <li>市场适应性评估</li>
          </ul>
        </div>
      )
    }
  ];

  return (
    <div style={{ padding: '20px' }}>
      <Card>
        <Steps current={currentStep} style={{ marginBottom: 24 }}>
          {tutorialSteps.map((step, index) => (
            <Step key={index} title={step.title} />
          ))}
        </Steps>
        <div style={{ minHeight: 400 }}>
          {tutorialSteps[currentStep].content}
        </div>
        <div style={{ marginTop: 24, textAlign: 'center' }}>
          <Button
            type="primary"
            onClick={nextStep}
            disabled={currentStep === tutorialSteps.length - 1}
            style={{ marginRight: 8 }}
          >
            下一步
            <RightOutlined />
          </Button>
          <Button
            onClick={prevStep}
            disabled={currentStep === 0}
          >
            上一步
          </Button>
        </div>
      </Card>
    </div>
  );
};

export default TutorialPage;