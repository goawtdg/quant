# 量化交易模拟平台

一个面向散户投资者的低门槛量化交易模拟平台，支持可视化策略编辑、自动代码生成、专业回测引擎和AI辅助分析。

## ✨ 功能特点

- 🎨 **可视化策略编辑器** - 基于React Flow的拖拽式策略构建工具
- 🔄 **工作流编译器** - 自动将可视化配置转换为可执行的Python代码
- 📊 **专业回测引擎** - 支持多股票组合回测，完整的性能分析
- 🤖 **AI辅助分析** - 集成多种AI服务，提供策略优化建议和结果分析
- 📈 **股票数据管理** - 支持Tushare API和本地数据库
- 💼 **投资组合管理** - 完整的持仓管理和收益分析
- 📋 **Alpha101策略模板** - 内置多个经典量化策略模板

## 🛠️ 技术栈

### 后端
- **Python 3.12+** - 编程语言
- **FastAPI** - 高性能API框架
- **SQLAlchemy** - ORM数据库访问
- **MySQL** - 数据存储
- **Pandas/NumPy** - 数据分析
- **TA-Lib** - 技术分析库

### 前端
- **React 18** - UI框架
- **Ant Design** - UI组件库
- **React Flow** - 可视化流程图
- **ECharts** - 数据可视化
- **React Router** - 路由管理

## 🚀 快速开始

### 环境要求

- Python 3.12+
- MySQL 8.0+
- Node.js 14+
- npm 或 yarn

### 安装步骤

#### 1. 克隆项目

```bash
git clone <repository-url>
cd lianghua
```

#### 2. 后端配置

```bash
# 进入后端目录
cd backend

# 创建虚拟环境（推荐）
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

#### 3. 配置环境变量

复制 `.env.example` 为 `.env` 并修改配置：

```bash
# 在项目根目录或backend目录
cp .env.example .env
```

编辑 `.env` 文件，配置数据库、JWT密钥等信息。详细配置说明请参考 [配置信息表.md](配置信息表.md)。

#### 4. 初始化数据库

```bash
cd backend
python initialize_db.py
```

#### 5. 启动后端服务

```bash
cd backend
python main.py
```

后端服务将在 `http://localhost:8001` 启动。

#### 6. 前端配置

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install
```

#### 7. 启动前端服务

```bash
cd frontend
npm start
```

前端服务将在 `http://localhost:3000` 启动。

## 📖 使用文档

### API文档

启动后端服务后，访问以下URL查看API文档：

- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

### 配置说明

详细的配置信息请参考 [配置信息表.md](配置信息表.md)。

### 项目结构

```
lianghua/
├── backend/                 # 后端源码
│   ├── app/                 # 应用核心
│   │   ├── core/            # 核心功能（编译器、组件库等）
│   │   ├── models/          # 数据模型
│   │   ├── routers/         # API路由
│   │   ├── schemas/         # Pydantic模型
│   │   ├── services/        # 业务逻辑服务
│   │   ├── backtest/        # 回测引擎
│   │   ├── ai_analysis/     # AI分析服务
│   │   ├── database.py      # 数据库配置
│   │   └── config.py        # 配置文件
│   ├── main.py              # 应用入口
│   ├── initialize_db.py     # 数据库初始化脚本
│   └── requirements.txt     # Python依赖
├── frontend/                # 前端源码
│   ├── public/              # 静态资源
│   ├── src/                 # 源代码
│   │   ├── pages/           # 页面组件
│   │   ├── components/       # UI组件
│   │   ├── api/             # API调用
│   │   └── utils/           # 工具函数
│   └── package.json         # 依赖配置
├── scripts/                 # 脚本文件
│   └── archive/             # 归档文件
├── .env.example            # 环境变量模板
├── 配置信息表.md            # 配置说明文档
└── README.md               # 项目说明
```

## 🔧 配置说明

### 必需配置

1. **数据库配置** - 在 `.env` 文件中配置MySQL连接信息
2. **JWT密钥** - 生产环境必须修改 `SECRET_KEY`

### 可选配置

1. **Tushare API** - 用于获取股票数据（可选，系统有备用方案）
2. **AI服务** - 用于AI辅助分析功能（可选，系统有模拟响应）

详细配置说明请参考 [配置信息表.md](配置信息表.md)。

## 📝 开发指南

### 数据库迁移

使用 Alembic 进行数据库迁移：

```bash
cd backend
alembic upgrade head
```

### 代码规范

- 后端：遵循 PEP 8 Python代码规范
- 前端：使用 ESLint 进行代码检查

### 测试

```bash
# 后端测试
cd backend
pytest

# 前端测试
cd frontend
npm test
```

## 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 优秀的Python Web框架
- [React Flow](https://reactflow.dev/) - 强大的流程图库
- [Ant Design](https://ant.design/) - 企业级UI组件库
- [Tushare](https://tushare.pro/) - 专业的金融数据服务

## 📞 联系方式

如有问题或建议，请通过以下方式联系：

- 提交 Issue
- 发送 Pull Request

## 🔗 相关链接

- [项目摘要](項目摘要.md) - 项目详细说明
- [配置信息表](配置信息表.md) - 完整配置说明
- [Tushare配置说明](backend/README_TUSHARE.md) - Tushare API配置指南

---

**注意**：本项目仅供学习和研究使用，不构成任何投资建议。投资有风险，入市需谨慎。
