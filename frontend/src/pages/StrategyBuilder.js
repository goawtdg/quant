import React, { useState } from 'react';
import { Layout, Card, Button, Space, message, Typography, Modal, Form, Input } from 'antd';
import { SaveOutlined, PlayCircleOutlined, QuestionCircleOutlined } from '@ant-design/icons';
import VisualStrategyEditor from '../components/VisualStrategyEditor';
import axios from '../utils/axios';
import { useNavigate, useParams } from 'react-router-dom';

const { Content } = Layout;
const { Title, Text } = Typography;

const StrategyBuilder = () => {
  const [saveModalVisible, setSaveModalVisible] = useState(false);
  const [backtestLoading, setBacktestLoading] = useState(false);
  const [form] = Form.useForm();
  const navigate = useNavigate();
  const { id } = useParams(); // 获取URL中的策略ID参数
  const [savedStrategy, setSavedStrategy] = useState(null);
  const [helpModalVisible, setHelpModalVisible] = useState(false);
  const [strategyName, setStrategyName] = useState("");
  const [strategyDescription, setStrategyDescription] = useState("");
  const [strategyData, setStrategyData] = useState({ nodes: [], edges: [] });
  const [saving, setSaving] = useState(false);

  // 编辑器保存回调
  const handleEditorSave = (data) => {
    setStrategyData(data);
    if (data.nodes && data.nodes.length > 0) {
      const firstNode = data.nodes[0];
      if (firstNode.data && firstNode.data.label) {
        setStrategyName(firstNode.data.label);
      }
    }
    // 如有描述可提取 setStrategyDescription(...)
    return handleSave();
  };

  // 保存策略到后端
  const handleSave = async () => {
    if (!strategyName || !strategyData || !strategyData.nodes || !strategyData.edges) {
      // 可弹窗提示
      return;
    }
    setSaving(true);
    try {
      const saveData = {
        name: strategyName,
        description: strategyDescription,
        is_visual: true,
        visual_config: {
          nodes: strategyData.nodes,
          edges: strategyData.edges
        }
      };
      // 这里用axios或fetch提交saveData到后端
      // await axios.post('/api/strategies', saveData);
      setSaveModalVisible(false);
    } catch (e) {
      // 错误处理
    } finally {
      setSaving(false);
    }
  };

  // 回测逻辑（如有）
  const handleBacktest = () => {
    // ...
  };

  return (
    <Layout>
      <Content>
        <Card style={{ flex: 1, overflow: 'hidden' }}>
          <VisualStrategyEditor
            strategyId={id}
            onSave={handleEditorSave}
            onBacktestComplete={handleBacktest}
            mode="edit"
          />
        </Card>
        {/* 其它内容和弹窗 */}
      </Content>
      {/* 保存策略对话框 */}
      <Modal
        visible={saveModalVisible}
        onCancel={() => setSaveModalVisible(false)}
        onOk={() => form.submit()}
        destroyOnClose
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={() => {
            const editor = document.querySelector('.react-flow__pane');
            if (editor) {
              editor.dispatchEvent(new Event('saveStrategy'));
            }
          }}
        >
          <Form.Item
            name="name"
            label="策略名称"
            initialValue={savedStrategy?.name || ''}
            rules={[{ required: true, message: '请输入策略名称' }]}
          >
            <Input placeholder="输入策略名称" />
          </Form.Item>
          <Form.Item
            name="description"
            label="策略描述"
            initialValue={savedStrategy?.description || ''}
          >
            <Input.TextArea placeholder="输入策略描述" rows={4} />
          </Form.Item>
        </Form>
      </Modal>
      
      {/* 帮助对话框 */}
      <Modal
        title="策略构建帮助"
        open={helpModalVisible}
        onCancel={() => setHelpModalVisible(false)}
        footer={[
          <Button key="close" onClick={() => setHelpModalVisible(false)}>
            关闭
          </Button>
        ]}
        width={700}
      >
        <div style={{ maxHeight: '60vh', overflow: 'auto' }}>
          <Title level={4}>如何使用策略构建器</Title>
          <Text>
            1. 从左侧组件库中拖拽组件到中间画布
            <br />
            2. 连接组件，创建策略流程
            <br />
            3. 选择组件，在右侧设置组件参数
            <br />
            4. 保存策略后，点击"运行回测"开始回测
          </Text>
          
          <Title level={4} style={{ marginTop: 20 }}>组件类型说明</Title>
          <ul>
            <li><Text strong>数据输入</Text>：获取市场数据，如股票价格</li>
            <li><Text strong>技术指标</Text>：计算技术分析指标，如移动平均线</li>
            <li><Text strong>条件判断</Text>：设置交易条件</li>
            <li><Text strong>交易操作</Text>：执行买入或卖出操作</li>
            <li><Text strong>输出结果</Text>：生成分析报告</li>
          </ul>
          
          <Title level={4} style={{ marginTop: 20 }}>操作提示</Title>
          <ul>
            <li>每个策略必须有至少一个数据输入和一个输出节点</li>
            <li>节点之间必须通过连线正确连接才能生效</li>
            <li>条件节点有两个输出：右侧（True）和底部（False）</li>
            <li>策略中不能有循环依赖</li>
          </ul>
        </div>
      </Modal>
    </Layout>
  );
};

export default StrategyBuilder;