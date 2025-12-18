/* eslint-disable */
// webpack-disable-next-line
import React, { useState, useEffect, useCallback, useRef } from 'react';
import ReactFlow, {
  addEdge,
  Background,
  Controls,
  MiniMap,
  ReactFlowProvider,
  useNodesState,
  useEdgesState,
  Panel,
} from 'reactflow';
import 'reactflow/dist/style.css';
import { Card, Button, Row, Col, Drawer, Form, Input, Select, message, Space, Tabs, Tooltip, Typography, Dropdown, Menu, Modal } from 'antd';
import { SaveOutlined, PlayCircleOutlined, ExportOutlined, PlusOutlined, InfoCircleOutlined } from '@ant-design/icons';
import axios from '../utils/axios';

// 自定义节点
import DataInputNode from './nodes/DataInputNode';
import IndicatorNode from './nodes/IndicatorNode';
import ConditionNode from './nodes/ConditionNode';
import OperationNode from './nodes/OperationNode';
import OutputNode from './nodes/OutputNode';
import AlphaNode from './nodes/AlphaNode';
import AlphaStrategyPanel from './AlphaStrategyPanel';

const { TabPane } = Tabs;
const { Text } = Typography;

// 工具函数
// 检查是否存在循环依赖
const checkForCycle = (nodes, edges) => {
  const graph = {};
  nodes.forEach(node => {
    graph[node.id] = [];
  });
  
  edges.forEach(edge => {
    if (graph[edge.source]) {
      graph[edge.source].push(edge.target);
    }
  });

  const visited = new Set();
  const recStack = new Set();

  const hasCycle = (node) => {
    if (!visited.has(node)) {
      visited.add(node);
      recStack.add(node);

      for (const neighbor of graph[node]) {
        if (!visited.has(neighbor) && hasCycle(neighbor)) {
          return true;
        } else if (recStack.has(neighbor)) {
          return true;
        }
      }
    }
    recStack.delete(node);
    return false;
  };

  for (const node of Object.keys(graph)) {
    if (!visited.has(node) && hasCycle(node)) {
      return true;
    }
  }
  return false;
};

// 验证连接是否有效
const validateConnection = (components, sourceNode, targetNode, sourceHandle) => {
  if (!sourceNode || !targetNode) return false;
  
  const sourceComponent = components[sourceNode.data?.componentId];
  const targetComponent = components[targetNode.data?.componentId];

  if (!sourceComponent || !targetComponent) return false;

  // 基本规则验证
  if (sourceNode.type === 'output') return false;
  if (targetNode.type === 'dataInput') return false;

  // 特殊规则验证
  if (sourceNode.type === 'condition') {
    if (sourceHandle === 'false' && targetNode.type !== 'operation') {
      return false;
    }
  }

  return true;
};

// 返回组件类型对应的颜色
const getColorForComponentType = (type) => {
  switch (type) {
    case 'DATA_INPUT':
      return '#1890ff';
    case 'INDICATOR':
      return '#52c41a';
    case 'CONDITION':
      return '#faad14';
    case 'OPERATION':
      return '#f5222d';
    case 'OUTPUT':
      return '#722ed1';
    default:
      return '#1890ff';
  }
};

// 定义全局的组件类型映射
const componentTypes = {
  DATA_INPUT: '数据输入',
  INDICATOR: '技术指标',
  CONDITION: '条件判断',
  OPERATION: '交易操作',
  OUTPUT: '输出结果',
};

// 注册自定义节点类型
const nodeTypes = {
  dataInput: DataInputNode,
  indicator: IndicatorNode,
  condition: ConditionNode,
  operation: OperationNode,
  output: OutputNode,
  alpha: AlphaNode,
};

// 策略组件选择面板
const ComponentPanel = ({ components, onDragStart }) => {
  return (
    <Card 
      title={<Text strong>策略组件库</Text>} 
      size="small"
      style={{ height: '100%', overflowY: 'auto' }}
      bodyStyle={{ padding: '8px' }}
    >
      <Tabs defaultActiveKey="DATA_INPUT" size="small" tabPosition="left" style={{ height: '100%' }}>
        {Object.entries(componentTypes).map(([type, label]) => (
          <TabPane tab={label} key={type}>
            <div style={{ padding: '8px 0' }}>
              <Row gutter={[8, 8]}>
                {Object.values(components)
                  .filter((comp) => comp.type === type)
                  .map((component) => (
                    <Col span={12} key={component.id}>
                      <Tooltip title={component.description} placement="right">
                        <Card
                          hoverable
                          size="small"
                          draggable
                          onDragStart={(event) => onDragStart(event, component)}
                          style={{ 
                            cursor: 'grab', 
                            marginBottom: 8,
                            borderLeft: `3px solid ${getColorForComponentType(type)}`
                          }}
                        >
                          <div style={{ 
                            textAlign: 'center', 
                            fontSize: '12px', 
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between'
                          }}>
                            <span>{component.name}</span>
                            <InfoCircleOutlined style={{ color: '#1890ff', fontSize: '12px' }} />
                          </div>
                        </Card>
                      </Tooltip>
                    </Col>
                  ))}
              </Row>
            </div>
          </TabPane>
        ))}
      </Tabs>
    </Card>
  );
};

// 组件配置面板
const PropertyPanel = ({ selectedNode, components, updateNodeParams, isEditable }) => {
  const [form] = Form.useForm();

  useEffect(() => {
    
    if (selectedNode) {
      // 设置表单默认值
      const initialValues = {};
      const component = components[selectedNode.data.componentId];
      
      if (component && component.parameters) {
        component.parameters.forEach((param) => {
          initialValues[param.name] = selectedNode.data.params[param.name] || param.default;
        });
      }
      
      form.setFieldsValue(initialValues);
    }
  }, [selectedNode, components, form]);

  const handleValuesChange = (changedValues) => {
    if (selectedNode) {
      updateNodeParams(selectedNode.id, changedValues);
    }
  };

  if (!selectedNode) {
    return (
      <Card 
        title={<Text strong>参数配置</Text>} 
        size="small"
        style={{ height: '100%' }}
        bodyStyle={{ padding: '12px' }}
      >
        <div style={{ 
          textAlign: 'center', 
          padding: 20,
          color: '#999',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          height: 'calc(100% - 40px)'
        }}>
          <InfoCircleOutlined style={{ fontSize: '32px', marginBottom: '16px' }} />
          <Text type="secondary">请选择一个组件进行参数配置</Text>
        </div>
      </Card>
    );
  }

  const component = components[selectedNode.data.componentId];
  if (!component) {
    return (
      <Card title={<Text strong>参数配置</Text>} size="small" style={{ height: '100%' }}>
        <div style={{ textAlign: 'center', padding: 20 }}>
          组件不存在
        </div>
      </Card>
    );
  }

  return (
    <Card 
      title={
        <div style={{ display: 'flex', alignItems: 'center' }}>
          <div style={{ 
            width: '12px', 
            height: '12px', 
            borderRadius: '50%', 
            background: getColorForComponentType(component.type),
            marginRight: '8px'
          }}></div>
          <Text strong>{component.name}</Text>
        </div>
      } 
      size="small"
      style={{ height: '100%', overflowY: 'auto' }}
      bodyStyle={{ padding: '12px' }}
    >
      <div style={{ marginBottom: '16px' }}>
        <Text type="secondary" style={{ fontSize: '12px' }}>{component.description}</Text>
      </div>
      
      <Form 
        form={form}
        layout="vertical"
        onValuesChange={handleValuesChange}
        size="small"
      >
        {component.parameters.map((param) => {
          let formItem;
          
          switch (param.type) {
            case 'select':
              formItem = (
                <Select
                  options={param.options.map(opt => ({ label: opt, value: opt }))}
                  placeholder={`请选择${param.label}`}
                  disabled={!isEditable}
                />
              );
              break;
            case 'integer':
              formItem = (
                <Input 
                  type="number"
                  placeholder={`请输入${param.label}`}
                  min={param.min}
                  max={param.max}
                  disabled={!isEditable}
                />
              );
              break;
            case 'float':
              formItem = (
                <Input 
                  type="number"
                  step="0.01"
                  placeholder={`请输入${param.label}`}
                  min={param.min}
                  max={param.max}
                  disabled={!isEditable}
                />
              );
              break;
            case 'string_array':
              formItem = (
                <Select
                  mode="tags"
                  tokenSeparators={[',']}
                  placeholder={`请输入${param.label}，回车添加`}
                  disabled={!isEditable}
                />
              );
              break;
            case 'date':
              formItem = (
                <Input 
                  type="date"
                  placeholder={`请选择${param.label}`}
                  disabled={!isEditable}
                />
              );
              break;
            default:
              formItem = (
                <Input 
                  placeholder={`请输入${param.label}`}
                  disabled={!isEditable}
                />
              );
          }

          return (
            <Form.Item
              key={param.name}
              name={param.name}
              label={
                <div style={{ display: 'flex', alignItems: 'center' }}>
                  <span>{param.label}</span>
                  {param.required && <span style={{ color: '#ff4d4f', marginLeft: '4px' }}>*</span>}
                  {param.description && (
                    <Tooltip title={param.description}>
                      <InfoCircleOutlined style={{ marginLeft: '4px', color: '#1890ff', cursor: 'pointer' }} />
                    </Tooltip>
                  )}
                </div>
              }
              required={param.required}
              rules={[
                {
                  required: param.required,
                  message: `请${param.type === 'select' ? '选择' : '输入'}${param.label}`
                }
              ]}
            >
              {formItem}
            </Form.Item>
          );
        })}
      </Form>
      
      {component.parameters.length === 0 && (
        <div style={{ textAlign: 'center', padding: '16px 0', color: '#999' }}>
          <Text type="secondary">此组件没有可配置的参数</Text>
        </div>
      )}
    </Card>
  );
};

// 主编辑器组件
const VisualStrategyEditor = ({ strategyId, onSave, onBacktestComplete, mode = 'edit' }) => {
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [selectedNode, setSelectedNode] = useState(null);
  const [components, setComponents] = useState({});
  const [strategyName, setStrategyName] = useState('');
  const [strategyDescription, setStrategyDescription] = useState('');
  const [saveDrawerVisible, setSaveDrawerVisible] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  // eslint-disable-next-line no-unused-vars
  const [backTestingResults, setBackTestingResults] = useState(null);
  const reactFlowWrapper = useRef(null);
  const [reactFlowInstance, setReactFlowInstance] = useState(null);
  const [loading, setLoading] = useState(true);

  // eslint-disable-next-line no-unused-vars
  const [sourceComponent, targetComponent] = useState(null);
  
  // eslint-disable-next-line no-unused-vars
  const [result, zoom] = useState(null);

  const isEditable = mode === 'edit';

  const [contextMenu, setContextMenu] = useState({ visible: false, x: 0, y: 0, type: '', target: null });
  const [renameModal, setRenameModal] = useState({ visible: false, node: null, newName: '' });
  const [workflowView, setWorkflowView] = useState(false);

  // 获取组件库
  useEffect(() => {
    const fetchComponents = async () => {
      try {
        setLoading(true);
        const response = await axios.get('/api/strategies/components');
        
        // 后端返回的是按类型分组的数据，需要将其展平为按ID索引的对象
        const groupedComponents = response.data;
        const flatComponents = {};
        if (groupedComponents && typeof groupedComponents === 'object') {
          Object.values(groupedComponents).forEach(componentArray => {
            if (Array.isArray(componentArray)) {
              componentArray.forEach(component => {
                if (component && component.id) {
                  flatComponents[component.id] = component;
                }
              });
            }
          });
        }
        
        setComponents(flatComponents);
      } catch (error) {
        message.error('加载组件库失败');
        console.error('Error fetching components:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchComponents();
  }, []);

  // 如果有策略ID，加载现有策略
  useEffect(() => {
    const loadStrategy = async () => {
      try {
        const response = await axios.get(`/api/strategies/${strategyId}`);
        setNodes(response.data.nodes || []);
        setEdges(response.data.edges || []);
      } catch (error) {
        message.error('加载策略失败');
      }
    };

    if (strategyId) {
      loadStrategy();
    }
  }, [strategyId, setNodes, setEdges]);

  // 处理拖放
  const onDragOver = useCallback((event) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = 'move';
  }, []);

  const onDragStart = (event, component) => {
    if (!isEditable) return;
    event.dataTransfer.setData('application/reactflow', JSON.stringify(component));
    event.dataTransfer.effectAllowed = 'move';
  };

  const onDrop = useCallback(
    (event) => {
      event.preventDefault();

      const reactFlowBounds = reactFlowWrapper.current.getBoundingClientRect();
      const dataStr = event.dataTransfer.getData('application/reactflow');
      if (!dataStr) {
        message.error('拖拽数据为空，无法添加节点');
        return;
      }
      let componentData;
      try {
        componentData = JSON.parse(dataStr);
      } catch (e) {
        message.error('拖拽数据格式错误');
        return;
      }

      // 计算放置位置
      const position = reactFlowInstance.project({
        x: event.clientX - reactFlowBounds.left,
        y: event.clientY - reactFlowBounds.top,
      });

      // 创建新节点
      const newNode = {
        id: `${componentData.id}-${Date.now()}`,
        type: getNodeTypeFromComponentType(componentData.type),
        position,
        data: {
          label: componentData.name,
          componentId: componentData.id,
          inputs: componentData.inputs,
          outputs: componentData.outputs,
          params: {},
          icon: componentData.icon,
        },
      };

      setNodes((nds) => nds.concat(newNode));
    },
    [setNodes, reactFlowInstance]
  );

  // 根据组件类型获取节点类型
  const getNodeTypeFromComponentType = (componentType) => {
    switch (componentType) {
      case 'DATA_INPUT':
        return 'dataInput';
      case 'INDICATOR':
        return 'indicator';
      case 'CONDITION':
        return 'condition';
      case 'OPERATION':
        return 'operation';
      case 'OUTPUT':
        return 'output';
      default:
        return 'default';
    }
  };

  // 处理连接
  const onConnect = useCallback(
    (params) => {
      const sourceNode = nodes.find(node => node.id === params.source);
      const targetNode = nodes.find(node => node.id === params.target);
      
      if (validateConnection(components, sourceNode, targetNode, params.sourceHandle)) {
        const newEdge = { ...params, animated: true };
        const newEdges = addEdge(newEdge, edges);
        if (!checkForCycle(nodes, newEdges)) {
          setEdges(newEdges);
        } else {
          message.error('检测到循环依赖，无法建立连接');
        }
      }
    },
    [nodes, edges, components, setEdges]
  );

  // 节点选择
  const onNodeClick = useCallback((event, node) => {
    setSelectedNode(node);
  }, []);

  // 更新节点参数
  const updateNodeParams = useCallback(
    (nodeId, params) => {
      setNodes((nds) =>
        nds.map((node) => {
          if (node.id === nodeId) {
            return {
              ...node,
              data: {
                ...node.data,
                params: {
                  ...node.data.params,
                  ...params,
                },
              },
            };
          }
          return node;
        })
      );
    },
    [setNodes]
  );

  // 右键节点
  const onNodeContextMenu = useCallback((event, node) => {
    event.preventDefault();
    setContextMenu({ visible: true, x: event.clientX, y: event.clientY, type: 'node', target: node });
  }, []);

  // 右键连线
  const onEdgeContextMenu = useCallback((event, edge) => {
    event.preventDefault();
    setContextMenu({ visible: true, x: event.clientX, y: event.clientY, type: 'edge', target: edge });
  }, []);

  // 菜单操作
  const handleMenuClick = ({ key }) => {
    if (contextMenu.type === 'node') {
      if (key === 'delete') {
        setNodes((nds) => nds.filter((n) => n.id !== contextMenu.target.id));
        setEdges((eds) => eds.filter((e) => e.source !== contextMenu.target.id && e.target !== contextMenu.target.id));
      } else if (key === 'copy') {
        // 简单复制节点（不复制连线）
        const node = contextMenu.target;
        const newNode = {
          ...node,
          id: `${node.id}-copy-${Date.now()}`,
          position: { x: node.position.x + 40, y: node.position.y + 40 },
          data: { ...node.data, label: node.data.label + ' (复制)' },
        };
        setNodes((nds) => nds.concat(newNode));
      } else if (key === 'rename') {
        setRenameModal({ visible: true, node: contextMenu.target, newName: contextMenu.target.data.label });
      }
    } else if (contextMenu.type === 'edge') {
      if (key === 'delete') {
        setEdges((eds) => eds.filter((e) => e.id !== contextMenu.target.id));
      }
    }
    setContextMenu({ ...contextMenu, visible: false });
  };

  // 重命名节点
  const handleRenameOk = () => {
    setNodes((nds) => nds.map((n) => n.id === renameModal.node.id ? { ...n, data: { ...n.data, label: renameModal.newName } } : n));
    setRenameModal({ visible: false, node: null, newName: '' });
  };

  // 关闭菜单
  const handleCloseMenu = () => {
    setContextMenu({ ...contextMenu, visible: false });
  };

  // 保存策略
  const handleSaveStrategy = async () => {
    try {
      if (nodes.length === 0) {
        message.error('策略不能为空！');
        return;
      }

      // 验证策略完整性
      const hasDataInput = nodes.some(node => node.type === 'dataInput');
      const hasOutput = nodes.some(node => node.type === 'output');

      if (!hasDataInput || !hasOutput) {
        message.error('策略必须包含数据输入和输出节点！');
        return;
      }

      // 验证所有节点都已配置参数
      const unconfiguredNodes = nodes.filter(node => {
        const component = components[node.data.componentId];
        if (!component) return true;
        const requiredParams = component.parameters.filter(p => p.required);
        return requiredParams.some(param => !node.data.params[param.name]);
      });

      if (unconfiguredNodes.length > 0) {
        message.error(`以下节点参数未配置完整：${unconfiguredNodes.map(n => n.data.label).join(', ')}`);
        return;
      }

      const strategyData = {
        id: strategyId,
        nodes: nodes.map(node => ({
          ...node,
          data: {
            ...node.data,
            component: components[node.data.componentId],
          },
        })),
        edges,
      };

      await onSave(strategyData);
      message.success('策略保存成功！');
    } catch (error) {
      console.error('保存策略失败:', error);
      message.error('保存策略失败！');
    }
  };

  // 回测策略
  const handleBacktest = async () => {
    try {
      await handleSaveStrategy();
      const result = await onBacktestComplete(strategyId);
      message.success('回测启动成功！');
    } catch (error) {
      console.error('回测失败:', error);
      message.error('回测失败！');
    }
  };

  // 切换工作流视图
  const handleToggleWorkflowView = () => {
    setWorkflowView((v) => !v);
    setTimeout(() => {
      if (reactFlowInstance) {
        reactFlowInstance.fitView({ padding: 0.1 });
      }
    }, 100); // 等待视图渲染后再缩放
  };

  // 插入均线策略模板
  const handleInsertTemplate = () => {
    if (!reactFlowInstance) return;
    // 1. 生成节点ID
    const id = (prefix) => `${prefix}-${Date.now()}-${Math.floor(Math.random()*10000)}`;
    // 2. 生成节点
    const dataInputId = id('dataInput');
    const indicatorId = id('indicator');
    const conditionId = id('condition');
    const operationId = id('operation');
    const outputId = id('output');
    // 3. 典型参数
    const nodesTemplate = [
      {
        id: dataInputId,
        type: 'dataInput',
        position: { x: 100, y: 200 },
        data: {
          label: '收盘价',
          componentId: Object.values(components).find(c => c.type === 'DATA_INPUT')?.id || '',
          params: { field: 'close' },
        },
      },
      {
        id: indicatorId,
        type: 'indicator',
        position: { x: 300, y: 200 },
        data: {
          label: '均线(5日)',
          componentId: Object.values(components).find(c => c.type === 'INDICATOR' && c.name.includes('均线'))?.id || '',
          params: { period: 5, method: 'SMA' },
        },
      },
      {
        id: conditionId,
        type: 'condition',
        position: { x: 500, y: 200 },
        data: {
          label: '收盘价上穿均线',
          componentId: Object.values(components).find(c => c.type === 'CONDITION')?.id || '',
          params: { op: 'crossesAbove' },
        },
      },
      {
        id: operationId,
        type: 'operation',
        position: { x: 700, y: 200 },
        data: {
          label: '买入',
          componentId: Object.values(components).find(c => c.type === 'OPERATION' && c.name.includes('买'))?.id || '',
          params: { action: 'buy', amount: 100 },
        },
      },
      {
        id: outputId,
        type: 'output',
        position: { x: 900, y: 200 },
        data: {
          label: '输出结果',
          componentId: Object.values(components).find(c => c.type === 'OUTPUT')?.id || '',
          params: {},
        },
      },
    ];
    // 4. 连线
    const edgesTemplate = [
      { id: id('e1'), source: dataInputId, target: indicatorId },
      { id: id('e2'), source: indicatorId, target: conditionId },
      { id: id('e3'), source: conditionId, target: operationId },
      { id: id('e4'), source: operationId, target: outputId },
    ];
    // 5. 插入
    setNodes((nds) => nds.concat(nodesTemplate));
    setEdges((eds) => eds.concat(edgesTemplate));
    setTimeout(() => {
      if (reactFlowInstance) reactFlowInstance.fitView({ padding: 0.2 });
    }, 200);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh' }} onClick={handleCloseMenu}>
      {/* 工具栏 */}
      <div style={{ 
        padding: '10px', 
        borderBottom: '1px solid #f0f0f0', 
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        backgroundColor: '#fafafa'
      }}>
        <div>
          <Text strong style={{ marginRight: '16px' }}>
            {strategyName ? strategyName : '未命名策略'}
          </Text>
          {strategyId && <Text type="secondary" style={{ fontSize: '12px' }}>ID: {strategyId}</Text>}
        </div>
        <Space>
          <Button onClick={handleInsertTemplate} type="dashed">插入模板</Button>
          <Button
            type={workflowView ? 'default' : 'dashed'}
            onClick={handleToggleWorkflowView}
          >
            {workflowView ? '返回编辑' : '工作流视图'}
          </Button>
          <Button 
            icon={<SaveOutlined />} 
            type="primary" 
            onClick={() => setSaveDrawerVisible(true)}
            loading={isLoading}
            disabled={!isEditable || workflowView}
          >
            保存策略
          </Button>
          <Button 
            icon={<PlayCircleOutlined />} 
            onClick={handleBacktest}
            loading={isLoading}
            disabled={!isEditable || workflowView}
          >
            运行回测
          </Button>
          <Button icon={<ExportOutlined />} disabled={workflowView}>导出策略</Button>
        </Space>
      </div>
      
      {/* 主内容区 */}
      <div style={{ flex: 1, display: 'flex' }}>
        {/* 左侧组件面板 */}
        <div style={{ width: 280, borderRight: '1px solid #f0f0f0', pointerEvents: workflowView ? 'none' : 'auto', opacity: workflowView ? 0.5 : 1 }}>
          <Tabs defaultActiveKey="components">
            <TabPane tab="基础组件" key="components">
              <ComponentPanel components={components} onDragStart={onDragStart} />
            </TabPane>
            <TabPane tab="Alpha策略" key="alpha">
              <AlphaStrategyPanel onDragStart={onDragStart} />
            </TabPane>
          </Tabs>
        </div>
        
        {/* 中间流程图编辑区 */}
        <div style={{ flex: 1 }} ref={reactFlowWrapper}>
          <ReactFlowProvider>
            <ReactFlow
              nodes={nodes}
              edges={edges}
              onNodesChange={workflowView ? undefined : onNodesChange}
              onEdgesChange={workflowView ? undefined : onEdgesChange}
              onConnect={workflowView ? undefined : onConnect}
              onDrop={workflowView ? undefined : onDrop}
              onDragOver={workflowView ? undefined : onDragOver}
              onNodeClick={workflowView ? undefined : onNodeClick}
              nodeTypes={nodeTypes}
              fitView
              onInit={setReactFlowInstance}
              deleteKeyCode={workflowView ? undefined : "Delete"}
              minZoom={0.5}
              maxZoom={1.5}
              onNodeContextMenu={workflowView ? undefined : onNodeContextMenu}
              onEdgeContextMenu={workflowView ? undefined : onEdgeContextMenu}
              draggable={!workflowView}
              selectable={!workflowView}
              panOnDrag={true}
              zoomOnScroll={true}
              zoomOnPinch={true}
              zoomOnDoubleClick={true}
            >
              <Controls position="bottom-right" />
              <MiniMap 
                nodeStrokeWidth={3}
                nodeColor={(node) => {
                  const componentId = node.data?.componentId;
                  const component = components[componentId];
                  return component ? getColorForComponentType(component.type) : '#999';
                }}
              />
              <Background variant="dots" gap={12} size={1} />
              <Panel position="top-left">
                <Button 
                  type="default" 
                  size="small" 
                  icon={<PlusOutlined />}
                  onClick={() => {
                    if (reactFlowInstance) {
                      const { x, y, zoom } = reactFlowInstance.getViewport();
                      reactFlowInstance.setViewport({ x, y, zoom: 1 });
                    }
                  }}
                  disabled={!isEditable}
                >
                  居中视图
                </Button>
              </Panel>
            </ReactFlow>
            {/* 右键菜单 */}
            {contextMenu.visible && (
              <Dropdown
                open
                overlay={
                  <Menu onClick={handleMenuClick}>
                    {contextMenu.type === 'node' && [
                      <Menu.Item key="copy">复制节点</Menu.Item>,
                      <Menu.Item key="rename">重命名</Menu.Item>,
                      <Menu.Item key="delete" danger>删除节点</Menu.Item>,
                    ]}
                    {contextMenu.type === 'edge' && [
                      <Menu.Item key="delete" danger>删除连线</Menu.Item>,
                    ]}
                  </Menu>
                }
                trigger={['contextMenu']}
                placement="bottomLeft"
              >
                <div style={{ position: 'fixed', left: contextMenu.x, top: contextMenu.y, zIndex: 9999, width: 0, height: 0 }} />
              </Dropdown>
            )}
            {/* 重命名弹窗 */}
            <Modal
              title="重命名节点"
              open={renameModal.visible}
              onOk={handleRenameOk}
              onCancel={() => setRenameModal({ visible: false, node: null, newName: '' })}
            >
              <Input
                value={renameModal.newName}
                onChange={e => setRenameModal({ ...renameModal, newName: e.target.value })}
                placeholder="请输入新名称"
              />
            </Modal>
          </ReactFlowProvider>
        </div>
        
        {/* 右侧属性面板 */}
        <div style={{ width: 300, borderLeft: '1px solid #f0f0f0', pointerEvents: workflowView ? 'none' : 'auto', opacity: workflowView ? 0.5 : 1 }}>
          <PropertyPanel
            selectedNode={selectedNode}
            components={components}
            updateNodeParams={updateNodeParams}
            isEditable={isEditable && !workflowView}
          />
        </div>
      </div>
      
      {/* 保存策略抽屉 */}
      <Drawer
        title="保存策略"
        width={400}
        open={saveDrawerVisible}
        onClose={() => setSaveDrawerVisible(false)}
        footer={
          <div style={{ textAlign: 'right' }}>
            <Button onClick={() => setSaveDrawerVisible(false)} style={{ marginRight: 8 }}>
              取消
            </Button>
            <Button 
              type="primary" 
              onClick={handleSaveStrategy}
              loading={isLoading}
              disabled={!isEditable}
            >
              保存
            </Button>
          </div>
        }
        destroyOnClose
      >
        <Form layout="vertical">
          <Form.Item
            label="策略名称"
            required
            rules={[{ required: true, message: '请输入策略名称' }]}
          >
            <Input
              value={strategyName}
              onChange={(e) => setStrategyName(e.target.value)}
              placeholder="请输入策略名称"
              disabled={!isEditable}
            />
          </Form.Item>
          <Form.Item label="策略描述">
            <Input.TextArea
              value={strategyDescription}
              onChange={(e) => setStrategyDescription(e.target.value)}
              placeholder="请输入策略描述"
              rows={4}
              disabled={!isEditable}
            />
          </Form.Item>
        </Form>
      </Drawer>
    </div>
  );
};

export default VisualStrategyEditor; 