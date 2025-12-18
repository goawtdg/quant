from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import os
import logging
from datetime import datetime
from dotenv import load_dotenv
from app.routers import users, strategies, auth, portfolios, stocks, backtest
from app.database import engine, Base
from app.ai_analysis.router import router as ai_analysis_router

# 配置日志，抑制 asyncio 的连接重置警告
logging.getLogger("asyncio").setLevel(logging.CRITICAL)

# 抑制 Windows 上 asyncio 的连接重置错误
# 这个错误是 Windows 上 asyncio 的内部问题，不影响应用程序功能
# 通过设置日志级别为 CRITICAL 可以抑制大部分警告

# 加载环境变量
load_dotenv()

# 创建数据库表
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="量化交易模拟平台",
    description="A股量化交易模拟平台API",
    version="1.0.0"
)

# 添加启动事件钩子来设置 asyncio 异常处理器
@app.on_event("startup")
async def startup_event():
    """应用启动时设置 asyncio 异常处理器"""
    import asyncio
    
    def exception_handler(loop, context):
        """自定义异常处理器，忽略 Windows 连接重置错误"""
        exception = context.get('exception')
        message = context.get('message', '')
        
        # 忽略连接重置错误（Windows 常见问题）
        if exception and isinstance(exception, (ConnectionResetError, OSError, BrokenPipeError)):
            error_code = getattr(exception, 'winerror', None) or getattr(exception, 'errno', None)
            if error_code in (10054, 10053, 32):  # Windows 错误代码
                return  # 静默处理
        
        # 忽略 connection_lost 相关的警告
        if 'connection_lost' in message.lower() or '_call_connection_lost' in str(context):
            return
        
        # 其他异常使用默认处理器
        if hasattr(loop, '_default_exception_handler') and loop._default_exception_handler:
            loop._default_exception_handler(loop, context)
    
    try:
        loop = asyncio.get_running_loop()
        loop.set_exception_handler(exception_handler)
    except RuntimeError:
        pass

# 全局异常处理器
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """处理请求验证错误"""
    return JSONResponse(
        status_code=422,
        content={
            "detail": "请求参数验证失败",
            "errors": [
                {
                    "field": error["loc"][-1] if error["loc"] else "unknown",
                    "message": error["msg"],
                    "type": error["type"]
                }
                for error in exc.errors()
            ]
        }
    )

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """处理HTTP异常"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "status_code": exc.status_code
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """处理一般异常"""
    # 忽略连接重置错误（Windows 上常见）
    if isinstance(exc, (ConnectionResetError, OSError)):
        error_code = getattr(exc, 'winerror', None) or getattr(exc, 'errno', None)
        if error_code in (10054, 10053):  # Windows 连接重置错误代码
            return JSONResponse(
                status_code=499,  # 客户端关闭连接
                content={"detail": "客户端关闭连接"}
            )
    
    # 记录其他异常
    import traceback
    logging.error(f"未处理的异常: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "detail": "服务器内部错误",
            "message": str(exc),
            "type": "internal_error"
        }
    )

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源访问，生产环境中应该限制
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],  # 明确指定允许的方法
    allow_headers=["*"],
    expose_headers=["Content-Disposition"]  # 允许前端访问Content-Disposition头
)

# 添加全局OPTIONS处理器
@app.options("/{full_path:path}")
async def options_handler(request: Request, full_path: str):
    """处理所有OPTIONS请求"""
    return JSONResponse(
        status_code=200,
        content={},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Credentials": "true"
        }
    )

# 确保静态文件目录存在
os.makedirs("static/results", exist_ok=True)

# 挂载静态文件目录
app.mount("/static", StaticFiles(directory="static"), name="static")

# 注册 app 目录下的路由
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(strategies.router, prefix="/api/strategies", tags=["strategies"])
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(portfolios.router, prefix="/api/portfolios", tags=["portfolios"])
app.include_router(stocks.router, prefix="/api/stocks", tags=["stocks"])
app.include_router(backtest.router, prefix="/api/backtest", tags=["backtest"])
app.include_router(ai_analysis_router, prefix="/api", tags=["AI分析"])  # 统一使用 /api 前缀

@app.get("/")
async def root():
    return {"message": "欢迎使用量化交易模拟平台"}

@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "message": "服务正常运行",
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    import asyncio
    
    # 配置日志，抑制 asyncio 警告
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)
    
    # 设置 asyncio 日志级别为 CRITICAL，只显示严重错误
    logging.getLogger("asyncio").setLevel(logging.CRITICAL)
    
    # 配置 uvicorn 运行参数
    uvicorn.run(
        app, 
        host="127.0.0.1", 
        port=8001,
        log_level="info",
        access_log=False  # 关闭访问日志以减少输出
    ) 