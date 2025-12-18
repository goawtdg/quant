# Tushare API 配置说明

## 问题描述
当前系统在调用 `/api/stocks` 端点时可能出现422错误，这是因为Tushare API token配置问题。

## 解决方案

### 1. 获取Tushare Token
1. 访问 [Tushare官网](https://tushare.pro/)
2. 注册账号并登录
3. 在个人中心获取你的token

### 2. 配置Token
有两种方式配置token：

#### 方式1: 环境变量（推荐）
在项目根目录创建 `.env` 文件：
```bash
TUSHARE_TOKEN=your_actual_token_here
```

#### 方式2: 直接修改代码
在 `backend/app/core/config.py` 中修改：
```python
TUSHARE_TOKEN: str = "your_actual_token_here"
```

### 3. 重启后端服务
配置完成后，重启后端服务：
```bash
cd backend
python main.py
```

## 验证配置
1. 访问 `/api/stocks` 端点
2. 检查后端日志，应该看到：
   - "Tushare token有效，尝试获取股票列表"
   - "成功从Tushare获取 X 只股票"

## 故障排除
如果仍然有问题，检查：
1. Token是否有效
2. 网络连接是否正常
3. 后端日志中的错误信息

## 备用方案
如果Tushare API不可用，系统会自动使用预定义的股票列表，确保基本功能正常。

