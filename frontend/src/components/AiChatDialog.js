import React, { useState, useRef, useEffect } from 'react';
import { Modal, Input, Button, Avatar, Spin, message } from 'antd';
import { RobotOutlined, UserOutlined, SendOutlined, ClearOutlined } from '@ant-design/icons';
import aiAxios from '../utils/aiAxios';
import './AiChatDialog.css';

const { TextArea } = Input;

const AiChatDialog = ({ visible, onClose }) => {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: '你好！我是您的量化交易AI助手。我可以帮您：\n\n• 分析策略代码\n• 解释回测结果\n• 回答量化交易相关问题\n• 提供策略优化建议\n\n请随时问我问题！'
    }
  ]);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    if (visible && inputRef.current) {
      // 对话框打开时聚焦输入框
      setTimeout(() => {
        inputRef.current?.focus();
      }, 100);
    }
  }, [visible]);

  const handleSend = async () => {
    if (!inputValue.trim() || loading) {
      return;
    }

    const userMessage = {
      role: 'user',
      content: inputValue.trim()
    };

    // 添加用户消息
    const newMessages = [...messages, userMessage];
    setMessages(newMessages);
    setInputValue('');
    setLoading(true);

    try {
      // 准备发送给后端的消息列表
      const messagesToSend = newMessages.map(msg => ({
        role: msg.role,
        content: msg.content
      }));

      const response = await aiAxios.post('/api/ai-analysis/chat', {
        messages: messagesToSend
      });

      const assistantMessage = {
        role: 'assistant',
        content: response.data.response || '抱歉，我没有收到回复。'
      };

      setMessages([...newMessages, assistantMessage]);
    } catch (error) {
      console.error('AI聊天失败:', error);
      
      let errorMessage = '抱歉，AI服务暂时不可用。';
      if (error.response) {
        errorMessage = error.response.data?.detail || errorMessage;
      } else if (error.request) {
        errorMessage = '无法连接到AI服务，请检查网络连接。';
      }

      const assistantMessage = {
        role: 'assistant',
        content: `❌ ${errorMessage}\n\n请稍后重试，或检查AI服务是否正常运行。`
      };

      setMessages([...newMessages, assistantMessage]);
      message.error('AI聊天失败，请查看消息内容');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleClear = () => {
    setMessages([
      {
        role: 'assistant',
        content: '对话历史已清空。有什么我可以帮您的吗？'
      }
    ]);
  };

  return (
    <Modal
      title={
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <RobotOutlined style={{ color: '#1890ff' }} />
          <span>AI量化交易助手</span>
        </div>
      }
      open={visible}
      onCancel={onClose}
      footer={null}
      width={700}
      style={{ top: 20 }}
      bodyStyle={{ padding: 0, height: '600px', display: 'flex', flexDirection: 'column' }}
    >
      <div className="ai-chat-container">
        {/* 消息列表 */}
        <div className="ai-chat-messages">
          {messages.map((msg, index) => (
            <div
              key={index}
              className={`ai-chat-message ${msg.role === 'user' ? 'user-message' : 'assistant-message'}`}
            >
              <Avatar
                icon={msg.role === 'user' ? <UserOutlined /> : <RobotOutlined />}
                style={{
                  backgroundColor: msg.role === 'user' ? '#1890ff' : '#52c41a',
                  flexShrink: 0
                }}
              />
              <div className="ai-chat-content">
                <div className="ai-chat-text">
                  {msg.content.split('\n').map((line, i) => (
                    <div key={i}>{line || '\u00A0'}</div>
                  ))}
                </div>
              </div>
            </div>
          ))}
          {loading && (
            <div className="ai-chat-message assistant-message">
              <Avatar
                icon={<RobotOutlined />}
                style={{ backgroundColor: '#52c41a', flexShrink: 0 }}
              />
              <div className="ai-chat-content">
                <Spin size="small" />
                <span style={{ marginLeft: '8px', color: '#999' }}>AI正在思考...</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* 输入区域 */}
        <div className="ai-chat-input-area">
          <div style={{ display: 'flex', gap: '8px', alignItems: 'flex-end' }}>
            <TextArea
              ref={inputRef}
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="输入您的问题... (Shift+Enter换行, Enter发送)"
              autoSize={{ minRows: 2, maxRows: 4 }}
              disabled={loading}
              style={{ flex: 1 }}
            />
            <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
              <Button
                type="primary"
                icon={<SendOutlined />}
                onClick={handleSend}
                loading={loading}
                disabled={!inputValue.trim()}
              >
                发送
              </Button>
              <Button
                icon={<ClearOutlined />}
                onClick={handleClear}
                disabled={loading || messages.length <= 1}
                title="清空对话历史"
              >
                清空
              </Button>
            </div>
          </div>
        </div>
      </div>
    </Modal>
  );
};

export default AiChatDialog;
