from fastapi import APIRouter, UploadFile, File, HTTPException, Body
import pandas as pd
import json
from .service import (
    ai_summarize_table, 
    ai_generate_strategy, 
    ai_analyze_backtest_results,
    ai_optimize_strategy_code,
    ai_generate_market_insights,
    call_ai_chat
)

router = APIRouter(prefix="/ai-analysis", tags=["AI分析"])  # 注意：在main.py中会添加 /api 前缀，最终路径是 /api/ai-analysis

@router.post("/analyze-table")
async def analyze_table(file: UploadFile = File(...)):
    try:
        df = pd.read_csv(file.file)
        summary = ai_summarize_table(df)
        return {"summary": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/design-strategy")
async def design_strategy(data: dict = Body(...)):
    try:
        suggestion = ai_generate_strategy(data["description"])
        return {"suggestion": suggestion}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/chat")
async def ai_chat(data: dict = Body(...)):
    """
    AI对话接口 - 支持消息历史
    
    请求体:
    {
        "messages": [
            {"role": "system", "content": "你是一个专业的量化交易分析师"},
            {"role": "user", "content": "什么是量化交易？"},
            {"role": "assistant", "content": "量化交易是..."},
            {"role": "user", "content": "如何开始？"}
        ]
    }
    """
    try:
        messages = data.get("messages", [])
        
        if not messages:
            raise HTTPException(status_code=400, detail="消息列表不能为空")
        
        # 验证消息格式
        for msg in messages:
            if "role" not in msg or "content" not in msg:
                raise HTTPException(status_code=400, detail="消息格式错误，必须包含role和content字段")
            if msg["role"] not in ["system", "user", "assistant"]:
                raise HTTPException(status_code=400, detail=f"无效的角色: {msg['role']}")
        
        # 如果没有system消息，添加默认的
        has_system = any(msg.get("role") == "system" for msg in messages)
        if not has_system:
            messages.insert(0, {
                "role": "system",
                "content": "你是一个专业的量化交易分析师，擅长分析股票、策略、回测结果等。请用中文回答用户的问题，回答要专业、准确、易懂。"
            })
        
        # 调用AI服务
        response = call_ai_chat(messages)
        
        return {
            "response": response,
            "status": "success"
        }
    except Exception as e:
        print(f"AI聊天错误: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"AI聊天失败: {str(e)}")

@router.post("/test-connection")
async def test_ai_connection():
    """
    测试AI服务连接状态 - 实际发送一个测试请求
    """
    import os
    import requests
    from .service import OPENAI_API_URL, OLLAMA_API_URL, AI_SERVICE_TYPE, LOCAL_AI_ENABLED, OPENAI_MODEL, OPENAI_API_KEY
    
    result = {
        "local_ai_enabled": LOCAL_AI_ENABLED,
        "service_type": AI_SERVICE_TYPE,
        "status": "unknown",
        "message": "",
        "details": {}
    }
    
    try:
        if AI_SERVICE_TYPE == "openai":
            result["details"]["url"] = OPENAI_API_URL
            result["details"]["model"] = OPENAI_MODEL
            
            # 实际发送一个测试请求（类似于用户提供的curl命令）
            try:
                test_data = {
                    "model": OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "你是一个专业的量化交易分析师，请用中文回答用户的问题。"},
                        {"role": "user", "content": "你好，请简单回复一下，测试连接是否正常。"}
                    ],
                    "temperature": 0.7,
                    "max_tokens": -1,
                    "stream": False
                }
                
                headers = {
                    "Content-Type": "application/json"
                }
                
                # 如果配置了API KEY，添加到headers
                if OPENAI_API_KEY and OPENAI_API_KEY != "sk-1234567890abcdef":
                    headers["Authorization"] = f"Bearer {OPENAI_API_KEY}"
                
                print(f"🔍 测试连接: {OPENAI_API_URL}")
                print(f"📤 请求数据: {json.dumps(test_data, indent=2, ensure_ascii=False)}")
                
                response = requests.post(OPENAI_API_URL, json=test_data, headers=headers, timeout=10)
                
                result["details"]["status_code"] = response.status_code
                result["details"]["response_headers"] = dict(response.headers)
                
                if response.status_code == 200:
                    try:
                        response_data = response.json()
                        result["status"] = "connected"
                        result["message"] = f"✅ 成功连接到AI服务并收到响应"
                        result["details"]["response_preview"] = str(response_data)[:200]  # 只显示前200字符
                        
                        # 检查响应格式
                        if "choices" in response_data and len(response_data["choices"]) > 0:
                            result["details"]["ai_response"] = response_data["choices"][0]["message"]["content"][:100]
                    except json.JSONDecodeError:
                        result["status"] = "connected_but_invalid_response"
                        result["message"] = "⚠️ 连接到服务，但响应格式不正确"
                        result["details"]["raw_response"] = response.text[:200]
                else:
                    result["status"] = "error_response"
                    result["message"] = f"❌ AI服务返回错误: {response.status_code}"
                    result["details"]["error"] = response.text[:500]
                    
            except requests.exceptions.ConnectionError as e:
                result["status"] = "connection_failed"
                result["message"] = f"❌ 无法连接到AI服务"
                result["details"]["error"] = str(e)
                result["details"]["error_type"] = type(e).__name__
                result["details"]["suggestion"] = f"请检查:\n1. AI服务是否运行在 {OPENAI_API_URL}\n2. 端口1234是否被占用\n3. 防火墙是否阻止连接"
            except requests.exceptions.Timeout:
                result["status"] = "timeout"
                result["message"] = "⏱️ 连接超时（10秒）"
                result["details"]["suggestion"] = "AI服务可能响应较慢，请稍后重试"
            except Exception as e:
                result["status"] = "error"
                result["message"] = f"❌ 连接测试失败: {str(e)}"
                result["details"]["error"] = str(e)
                result["details"]["error_type"] = type(e).__name__
        elif AI_SERVICE_TYPE == "ollama":
            import requests
            result["details"]["url"] = OLLAMA_API_URL
            try:
                response = requests.get(OLLAMA_API_URL.replace("/api/generate", "/api/tags"), timeout=5)
                result["status"] = "connected"
                result["message"] = f"✅ 成功连接到Ollama服务: {OLLAMA_API_URL}"
                result["details"]["status_code"] = response.status_code
            except requests.exceptions.ConnectionError as e:
                result["status"] = "connection_failed"
                result["message"] = f"❌ 无法连接到Ollama服务: {str(e)}"
                result["details"]["error"] = str(e)
                result["details"]["suggestion"] = f"请运行: ollama serve"
            except Exception as e:
                result["status"] = "error"
                result["message"] = f"❌ 连接测试失败: {str(e)}"
                result["details"]["error"] = str(e)
        else:
            result["status"] = "unknown"
            result["message"] = f"未知的服务类型: {AI_SERVICE_TYPE}"
    except Exception as e:
        result["status"] = "error"
        result["message"] = f"测试过程中发生错误: {str(e)}"
        result["details"]["error"] = str(e)
    
    return result

@router.post("/analyze-backtest")
async def analyze_backtest_results(data: dict = Body(...)):
    """
    AI分析回测结果
    如果AI服务不可用，自动返回备用分析结果
    """
    try:
        print(f"🔍 收到回测分析请求: {data}")
        
        # 调用真实AI服务（内部已处理失败情况，会自动使用备用响应）
        print("🤖 开始调用AI服务分析回测结果...")
        analysis = ai_analyze_backtest_results(data)
        
        # 检查是否包含错误字段
        if isinstance(analysis, dict) and "error" in analysis:
            print("⚠️  AI分析返回错误，但已包含备用数据")
            # 保留错误信息以便诊断
            analysis["_ai_service_error"] = analysis.get("error")
        
        print("✅ 返回分析结果（可能是真实AI或备用响应）")
        return analysis
        
    except Exception as e:
        print(f"❌ 回测分析路由异常: {e}")
        print(f"📋 错误类型: {type(e).__name__}")
        print(f"📄 错误详情: {str(e)}")
        
        # 记录详细错误信息用于诊断
        error_detail = {
            "error_type": type(e).__name__,
            "error_message": str(e),
            "traceback": str(e.__traceback__) if hasattr(e, '__traceback__') else None
        }
        print(f"❌ AI分析失败，详细错误信息: {error_detail}")
        print("🔄 使用模拟响应作为备用")
        
        # 如果AI服务调用失败，返回模拟响应作为备用，但保留错误信息
        mock_analysis = {
            "_ai_service_failed": True,
            "_error_detail": error_detail,
            "strategy_evaluation": f"""基于您提供的回测结果，该策略在测试期间表现{'良好' if data.get('total_return', 0) > 0 else '一般'}。

**策略表现评估**：
- 总收益率: {data.get('total_return', 0):.2%}
- 年化收益率: {data.get('annual_return', 0):.2%}
- 最大回撤: {data.get('max_drawdown', 0):.2%}
- 夏普比率: {data.get('sharpe_ratio', 0):.2f}

整体而言，策略的风险控制相对合理，建议进一步优化以提升收益稳定性。""",
            "risk_analysis": f"""**风险分析**：
- 最大回撤: {data.get('max_drawdown', 0):.2%}，{'在可接受范围内' if abs(data.get('max_drawdown', 0)) < 0.2 else '需要注意风险控制'}
- 夏普比率: {data.get('sharpe_ratio', 0):.2f}，表明风险调整后收益{'较好' if data.get('sharpe_ratio', 0) > 1 else '一般'}
- 胜率: {data.get('win_rate', 0):.2%}，显示策略具有一定的预测能力""",
            "improvement_suggestions": """**改进建议**：
1. 增加更多技术指标以提高信号准确性
2. 优化参数设置，考虑使用网格搜索或遗传算法
3. 加强风险控制机制，设置止损和止盈
4. 考虑不同市场环境下的参数适应性
5. 定期重新评估和调整策略参数""",
            "market_conditions": f"""**适用市场环境**：
该策略{'适合' if data.get('total_return', 0) > 0 else '可能在'}震荡上涨的市场环境中表现较好。

建议：
- 在单边下跌市场中需要谨慎使用或暂停交易
- 关注市场波动率，在高波动期可能需要调整仓位
- 根据市场环境动态调整策略参数"""
        }
        return mock_analysis

@router.post("/optimize-strategy")
async def optimize_strategy(data: dict = Body(...)):
    """
    AI优化策略代码
    如果AI服务不可用，自动返回备用优化建议
    """
    try:
        strategy_code = data.get("strategy_code", "")
        performance_metrics = data.get("performance_metrics", {})
        
        if not strategy_code:
            raise HTTPException(status_code=400, detail="策略代码不能为空")
        
        print(f"🔍 收到AI优化请求，策略代码长度: {len(strategy_code)}")
        print(f"📊 性能指标: {performance_metrics}")
        
        # 调用AI服务（内部已处理失败情况，会自动使用备用响应）
        print("🤖 开始调用AI服务...")
        optimization = ai_optimize_strategy_code(strategy_code, performance_metrics)
        
        # 检查是否包含错误字段
        if isinstance(optimization, dict) and "error" in optimization:
            print("⚠️  AI优化返回错误，但已包含备用数据")
            # 保留错误信息以便诊断
            optimization["_ai_service_error"] = optimization.get("error")
        
        print("✅ 返回优化结果（可能是真实AI或备用响应）")
        return optimization
        
    except HTTPException:
        # 参数错误，直接抛出
        raise
    except Exception as e:
        # 记录详细错误信息用于诊断
        error_detail = {
            "error_type": type(e).__name__,
            "error_message": str(e),
            "traceback": str(e.__traceback__) if hasattr(e, '__traceback__') else None
        }
        print(f"❌ AI优化路由异常: {error_detail}")
        print(f"📋 错误类型: {type(e).__name__}")
        print(f"📄 错误详情: {str(e)}")
        
        # 如果AI服务调用失败，返回模拟响应作为备用，但保留错误信息
        print("🔄 使用模拟响应作为备用")
        strategy_code = data.get("strategy_code", "")
        code_length = len(strategy_code) if strategy_code else 0
        
        # 分析策略代码的基本特征，提供更有针对性的建议
        has_functions = "def " in strategy_code
        has_loops = "for " in strategy_code or "while " in strategy_code
        has_conditions = "if " in strategy_code
        
        optimization_analysis = f"""基于您提供的策略代码（{code_length}字符），我建议以下优化方向：

**1. 代码结构优化**：
{'✓ 检测到函数定义，建议进一步模块化代码' if has_functions else '- 建议将复杂逻辑拆分为独立函数'}
{'✓ 检测到循环结构，建议考虑向量化优化' if has_loops else '- 建议使用向量化操作提高性能'}
{'✓ 检测到条件判断，建议优化条件逻辑' if has_conditions else '- 建议添加必要的条件判断和异常处理'}

**2. 性能提升建议**：
- 使用 pandas/numpy 的向量化操作替代 Python 循环
- 避免在循环中进行重复的数据查询
- 优化数据结构和算法复杂度
- 考虑使用缓存机制存储计算结果

**3. 风险控制改进**：
- 添加止损和止盈机制
- 实现仓位管理策略（如最大持仓比例）
- 增加市场异常情况的处理逻辑
- 添加风险监控和预警机制

**4. 参数优化建议**：
- 使用网格搜索或贝叶斯优化寻找最佳参数
- 考虑不同市场环境下的参数适应性
- 定期重新评估和调整参数
- 使用交叉验证避免过拟合

**5. 代码质量提升**：
- 添加详细的注释和文档字符串
- 使用更清晰的变量命名
- 添加单元测试确保代码正确性
- 使用日志记录便于调试和监控"""
        
        mock_optimization = {
            "_ai_service_failed": True,
            "_error_detail": error_detail,
            "optimization_analysis": optimization_analysis,
            "code_improvements": "代码结构优化建议已生成",
            "performance_optimization": "性能提升建议已生成", 
            "risk_control": "风险控制改进建议已生成"
        }
        return mock_optimization

@router.post("/market-insights")
async def generate_market_insights(data: dict = Body(...)):
    """
    AI生成市场洞察
    """
    try:
        stock_data = pd.DataFrame(data.get("stock_data", []))
        market_indicators = data.get("market_indicators", {})
        
        insights = ai_generate_market_insights(stock_data, market_indicators)
        return insights
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 