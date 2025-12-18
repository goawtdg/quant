# ============================================
# 本地AI配置文件示例
# ============================================
# 注意：此文件仅作为配置示例
# 实际配置请使用 .env 文件（参考项目根目录的 .env.example）
# ============================================

# 本地AI配置
LOCAL_AI_ENABLED = "true"
AI_SERVICE_TYPE = "openai"  # 使用OpenAI兼容API

# Ollama配置 (备用)
OLLAMA_API_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen2.5:7b"

# OpenAI兼容API配置 (您的本地AI服务)
OPENAI_API_URL = "http://localhost:1234/v1/chat/completions"
OPENAI_API_KEY = "sk-1234567890abcdef"  # 请修改为实际密钥
OPENAI_MODEL = "qwen2.5-coder-14b-instruct"

# 备用远程AI配置（当本地AI不可用时）
DASHSCOPE_API_KEY = "your_dashscope_api_key_here"

# ============================================
# 以下配置建议在 .env 文件中设置
# ============================================

# 数据库配置
MYSQL_USER = "root"
MYSQL_PASSWORD = "your_password"  # 请修改为实际密码
MYSQL_HOST = "localhost"
MYSQL_PORT = "3306"
MYSQL_DB = "quant_trading"

# JWT配置
SECRET_KEY = "your_secret_key"  # 生产环境必须修改
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = "1440"

# Tushare API (可选)
TUSHARE_TOKEN = "your_tushare_token"  # 请修改为实际Token
