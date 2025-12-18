import React, { memo } from 'react';
import { Handle } from 'reactflow';
import { Card, Typography, Tooltip } from 'antd';
import { InfoCircleOutlined } from '@ant-design/icons';

const { Text } = Typography;

const BaseNode = memo(({ data, type, isConnectable, selected }) => {
  const getNodeColor = () => {
    switch (type) {
      case 'dataInput':
        return '#1890ff';
      case 'indicator':
        return '#52c41a';
      case 'condition':
        return '#faad14';
      case 'operation':
        return '#f5222d';
      case 'output':
        return '#722ed1';
      default:
        return '#1890ff';
    }
  };

  return (
    <Card
      size="small"
      style={{
        minWidth: 180,
        border: selected ? `2px solid ${getNodeColor()}` : '1px solid #d9d9d9',
        borderRadius: '4px',
        background: '#fff',
      }}
      bodyStyle={{ padding: '8px' }}
    >
      <div style={{ 
        borderBottom: '1px solid #f0f0f0',
        marginBottom: '8px',
        paddingBottom: '4px',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center'
      }}>
        <Text strong style={{ fontSize: '12px' }}>{data.label}</Text>
        <Tooltip title={data.description}>
          <InfoCircleOutlined style={{ color: getNodeColor(), cursor: 'pointer' }} />
        </Tooltip>
      </div>

      {data.params && Object.entries(data.params).map(([key, value]) => (
        <div key={key} style={{ fontSize: '11px', marginBottom: '4px' }}>
          <Text type="secondary">{key}:</Text> <Text>{value}</Text>
        </div>
      ))}

      {/* 输入连接点 */}
      {type !== 'dataInput' && (
        <Handle
          type="target"
          position="left"
          style={{ background: getNodeColor() }}
          isConnectable={isConnectable}
        />
      )}

      {/* 输出连接点 */}
      {type !== 'output' && (
        <Handle
          type="source"
          position="right"
          style={{ background: getNodeColor() }}
          isConnectable={isConnectable}
        />
      )}

      {/* 条件节点的额外连接点 */}
      {type === 'condition' && (
        <>
          <Handle
            type="source"
            position="bottom"
            id="false"
            style={{ background: '#ff4d4f' }}
            isConnectable={isConnectable}
          />
          <div
            style={{
              position: 'absolute',
              bottom: '-20px',
              width: '100%',
              textAlign: 'center',
              fontSize: '10px',
              color: '#ff4d4f',
            }}
          >
            False
          </div>
        </>
      )}
    </Card>
  );
});

export default BaseNode; 