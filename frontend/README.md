# 量化交易模拟平台前端

## 项目简介

量化交易模拟平台前端项目，使用React + Ant Design构建，提供用户友好的界面，支持量化策略的创建、编辑、回测和分析。

## 特色功能

### 拖拽式策略编辑器

我们实现了一个直观的拖拽式策略编辑器，可以让用户通过以下步骤轻松创建量化交易策略：

1. 从左侧组件面板中拖拽不同类型的模块到画布中
   - 技术指标模块：MA、MACD、RSI等
   - 交易条件模块：上穿、下穿、大于、小于等
   - 交易动作模块：买入、卖出、持有等

2. 连接这些模块，形成策略流程图

3. 配置各模块的具体参数

4. 保存策略并进行回测分析

无需编写代码，通过可视化界面即可创建专业的量化交易策略。

## 技术栈

- React 18
- Ant Design 5.8.0
- React Flow - 拖拽流程图
- ECharts - 数据可视化
- Axios - HTTP客户端

## 开发指南

### 安装依赖

```bash
npm install
```

### 启动开发服务器

```bash
npm start
```

### 构建生产版本

```bash
npm run build
```

## 项目结构

```
frontend/
├── public/             # 静态资源
├── src/                # 源代码
│   ├── components/     # 复用组件
│   ├── pages/          # 页面组件
│   │   ├── Dashboard.js           # 控制面板
│   │   ├── Login.js               # 登录页
│   │   ├── Register.js            # 注册页
│   │   └── StrategyBuilder.js     # 策略编辑器
│   ├── services/       # API服务
│   ├── utils/          # 工具函数
│   ├── App.js          # 主应用组件
│   ├── index.js        # 入口文件
│   └── index.css       # 全局样式
└── package.json        # 项目配置
``` 