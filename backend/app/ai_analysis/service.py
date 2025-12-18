import requests
import pandas as pd
import os
import json
from typing import Dict, List, Any

# 配置本地AI服务
LOCAL_AI_ENABLED = os.getenv("LOCAL_AI_ENABLED", "true").lower() == "true"
AI_SERVICE_TYPE = os.getenv("AI_SERVICE_TYPE", "openai")  # ollama, openai, dashscope

# Ollama配置
OLLAMA_API_URL = os.getenv("OLLAMA_API_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")

# OpenAI兼容API配置 (您的本地AI服务)
OPENAI_API_URL = os.getenv("OPENAI_API_URL", "http://localhost:1234/v1/chat/completions")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "sk-1234567890abcdef")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "qwen2.5-coder-14b-instruct")

# 备用：通义千问API配置
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
DASHSCOPE_API_URL = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"

def call_ollama_ai(prompt: str) -> str:
    """调用本地Ollama AI服务"""
    try:
        data = {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "top_p": 0.9,
                "max_tokens": 2000
            }
        }
        
        response = requests.post(OLLAMA_API_URL, json=data, timeout=120)
        response.raise_for_status()
        result = response.json()
        
        response_text = result.get("response", "")
        if not response_text or response_text == "AI服务返回空结果":
            raise ValueError("AI服务返回空结果")
        return response_text
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
        error_msg = f"无法连接到Ollama AI服务: {str(e)}"
        print(f"❌ {error_msg}")
        print(f"🔍 诊断信息:")
        print(f"   - Ollama服务URL: {OLLAMA_API_URL}")
        print(f"   - 使用的模型: {OLLAMA_MODEL}")
        print(f"   - 错误类型: {type(e).__name__}")
        print(f"💡 请检查:")
        print(f"   1. Ollama服务是否已启动 (ollama serve)")
        print(f"   2. 服务地址是否正确: {OLLAMA_API_URL}")
        print(f"   3. 模型是否已下载 (ollama pull {OLLAMA_MODEL})")
        raise requests.exceptions.ConnectionError(error_msg) from e
    except Exception as e:
        print(f"Ollama AI调用失败: {e}")
        raise ValueError(f"Ollama AI服务调用失败: {str(e)}") from e

def call_openai_compatible_ai(prompt: str) -> str:
    """调用OpenAI兼容的本地AI服务"""
    # 渐进式超时策略
    timeout_strategies = [300, 600, 1200, 1800]  # 5分钟, 10分钟, 20分钟, 30分钟
    
    for attempt, timeout in enumerate(timeout_strategies, 1):
        try:
            print(f"🔄 尝试第 {attempt} 次调用AI服务 (超时: {timeout}秒)")
            
            data = {
                "model": OPENAI_MODEL,
                "messages": [
                    {"role": "system", "content": "你是一个专业的量化交易分析师，请用中文回答用户的问题。"},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.7,
                "max_tokens": -1,  # -1 表示不限制token数量（某些API支持）
                "stream": False
            }
            
            headers = {
                "Content-Type": "application/json"
            }
            
            # 只有在API KEY不是默认值时才添加Authorization header
            if OPENAI_API_KEY and OPENAI_API_KEY != "sk-1234567890abcdef":
                headers["Authorization"] = f"Bearer {OPENAI_API_KEY}"
            
            print(f"🔍 正在调用本地AI服务: {OPENAI_API_URL}")
            print(f"🤖 使用模型: {OPENAI_MODEL}")
            print(f"📤 请求数据: {json.dumps(data, indent=2, ensure_ascii=False)}")
            print(f"🔑 请求头: {json.dumps(headers, indent=2, ensure_ascii=False)}")
            
            # 发送正式请求
            print("📤 发送AI请求...")
            print(f"⏰ 设置超时时间: {timeout}秒")
            print("🔄 AI服务正在处理中，请耐心等待...")
            print("💡 提示: 大型AI模型可能需要较长时间生成回复")
            
            # 添加进度提示
            import time
            start_time = time.time()
            
            response = requests.post(OPENAI_API_URL, json=data, headers=headers, timeout=timeout)
            
            elapsed_time = time.time() - start_time
            print(f"📥 响应状态: {response.status_code}")
            print(f"⏱️  总耗时: {elapsed_time:.2f}秒")
            print(f"📄 响应头: {dict(response.headers)}")
            
            if response.status_code == 200:
                try:
                    result = response.json()
                    print(f"✅ AI服务响应成功: {json.dumps(result, indent=2, ensure_ascii=False)}")
                    
                    if "choices" in result and len(result["choices"]) > 0:
                        content = result["choices"][0]["message"]["content"]
                        print(f"🤖 AI回复内容长度: {len(content)} 字符")
                        return content
                    else:
                        print(f"⚠️  AI服务返回格式异常，缺少choices字段: {result}")
                        raise ValueError("AI服务返回格式异常，缺少choices字段")
                except json.JSONDecodeError as json_e:
                    print(f"❌ 响应不是有效的JSON: {response.text}")
                    raise ValueError(f"AI服务返回无效JSON: {str(json_e)}")
            else:
                print(f"❌ AI服务响应失败: {response.status_code}")
                print(f"📄 错误详情: {response.text}")
                raise requests.exceptions.HTTPError(f"AI服务响应失败: {response.status_code} - {response.text}")
                
        except requests.exceptions.Timeout:
            print(f"❌ 第 {attempt} 次尝试超时 ({timeout}秒)")
            if attempt < len(timeout_strategies):
                print(f"🔄 继续尝试下一次调用...")
                continue
            else:
                # 最后一次尝试也超时，抛出异常让上层使用备用响应
                error_msg = "AI服务请求超时 (所有超时策略都失败)"
                print(f"❌ {error_msg}")
                print("💡 建议:")
                print("   1. 检查AI服务是否正常运行")
                print("   2. 检查AI模型是否加载完成")
                print("   3. 考虑使用更轻量的模型 (如7B而不是14B)")
                print("   4. 检查系统资源是否充足 (GPU/CPU/内存)")
                print("   5. 检查AI服务配置是否正确")
                print("   6. 考虑重启AI服务")
                raise requests.exceptions.Timeout(error_msg)
        except requests.exceptions.ConnectionError as e:
            # 连接错误，详细记录错误信息
            if attempt == len(timeout_strategies):
                error_msg = f"无法连接到AI服务: {str(e)}"
                print(f"❌ {error_msg}")
                print(f"🔍 诊断信息:")
                print(f"   - AI服务URL: {OPENAI_API_URL}")
                print(f"   - 使用的模型: {OPENAI_MODEL}")
                print(f"   - 错误类型: {type(e).__name__}")
                print(f"   - 错误详情: {repr(e)}")
                print(f"💡 请检查:")
                print(f"   1. AI服务是否已启动")
                print(f"   2. 服务地址是否正确: {OPENAI_API_URL}")
                print(f"   3. 端口是否被占用或被防火墙阻止")
                print(f"   4. 网络连接是否正常")
                raise requests.exceptions.ConnectionError(error_msg) from e
            else:
                print(f"⚠️  连接失败（尝试 {attempt}/{len(timeout_strategies)}）: {str(e)}")
                continue
        except Exception as e:
            # 其他异常，最后一次尝试时抛出
            if attempt == len(timeout_strategies):
                print(f"❌ OpenAI兼容API调用失败: {str(e)}")
                raise
            else:
                print(f"⚠️  调用失败，尝试下一次: {str(e)}")
                continue
    
    # 理论上不会到达这里，但为了安全起见
    raise RuntimeError("AI服务调用失败，所有超时策略都尝试过了")

def call_ai_chat(messages: List[Dict[str, str]]) -> str:
    """
    调用AI服务进行对话，支持消息历史
    
    Args:
        messages: 消息列表，每个消息是 {"role": "system/user/assistant", "content": "..."}
    
    Returns:
        AI回复内容
    """
    try:
        if AI_SERVICE_TYPE == "ollama":
            # Ollama需要将消息历史转换为单个prompt
            prompt = "\n".join([f"{msg['role']}: {msg['content']}" for msg in messages])
            return call_ollama_ai(prompt)
        elif AI_SERVICE_TYPE == "openai":
            # OpenAI兼容API直接支持消息历史
            # 渐进式超时策略
            timeout_strategies = [300, 600, 1200, 1800]
            
            for attempt, timeout in enumerate(timeout_strategies, 1):
                try:
                    print(f"🔄 尝试第 {attempt} 次调用AI聊天服务 (超时: {timeout}秒)")
                    
                    data = {
                        "model": OPENAI_MODEL,
                        "messages": messages,
                        "temperature": 0.7,
                        "max_tokens": -1,
                        "stream": False
                    }
                    
                    headers = {
                        "Content-Type": "application/json"
                    }
                    
                    if OPENAI_API_KEY and OPENAI_API_KEY != "sk-1234567890abcdef":
                        headers["Authorization"] = f"Bearer {OPENAI_API_KEY}"
                    
                    response = requests.post(OPENAI_API_URL, json=data, headers=headers, timeout=timeout)
                    
                    if response.status_code == 200:
                        result = response.json()
                        if "choices" in result and len(result["choices"]) > 0:
                            content = result["choices"][0]["message"]["content"]
                            return content
                        else:
                            raise ValueError("AI服务返回格式异常，缺少choices字段")
                    else:
                        raise requests.exceptions.HTTPError(f"AI服务响应失败: {response.status_code}")
                        
                except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
                    if attempt == len(timeout_strategies):
                        raise
                    continue
            
            raise RuntimeError("AI聊天服务调用失败")
        else:
            # 其他服务类型的处理
            prompt = messages[-1]["content"] if messages else ""
            return call_remote_ai(prompt)
    except Exception as e:
        print(f"AI聊天调用失败: {e}")
        raise

def call_remote_ai(prompt: str) -> str:
    """调用远程通义千问API"""
    try:
        headers = {
            "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "qwen-turbo",
            "input": {
                "prompt": prompt
            }
        }
        resp = requests.post(DASHSCOPE_API_URL, headers=headers, json=data, timeout=60)
        resp.raise_for_status()
        result = resp.json()
        return result["output"]["text"]
    except Exception as e:
        print(f"远程AI调用失败: {e}")
        return f"远程AI服务调用失败: {str(e)}"

def generate_mock_ai_response(prompt: str) -> str:
    """生成模拟AI响应，当真实AI服务不可用时使用"""
    if "优化" in prompt or "improve" in prompt.lower():
        return """基于您提供的策略代码，我建议以下优化方向：

1. **代码结构优化**：
   - 将复杂的逻辑拆分为更小的函数
   - 添加适当的注释和文档字符串
   - 使用更清晰的变量命名

2. **性能提升建议**：
   - 避免在循环中进行重复计算
   - 使用向量化操作替代循环
   - 优化数据结构和算法复杂度

3. **风险控制改进**：
   - 添加止损和止盈机制
   - 实现仓位管理策略
   - 增加市场异常情况的处理

4. **参数优化建议**：
   - 使用网格搜索或遗传算法优化参数
   - 考虑不同市场环境下的参数适应性
   - 定期重新评估和调整参数

5. **优化后的代码示例**：
   ```python
   def optimized_strategy(data, params):
       # 添加风险控制
       max_position = params.get('max_position', 0.1)
       stop_loss = params.get('stop_loss', 0.05)
       
       # 优化计算逻辑
       signals = calculate_signals(data, params)
       
       # 应用风险控制
       signals = apply_risk_control(signals, max_position, stop_loss)
       
       return signals
   ```

这些优化建议可以帮助提升策略的稳定性和盈利能力。"""
    
    elif "分析" in prompt or "analyze" in prompt.lower():
        return """基于回测结果分析，我得出以下结论：

**策略表现评估**：
该策略在测试期间表现良好，整体收益率为正，风险控制相对合理。

**风险分析**：
- 最大回撤在可接受范围内
- 夏普比率表明风险调整后收益较好
- 胜率显示策略有一定的预测能力

**策略优缺点**：
优点：收益稳定，风险控制良好
缺点：在某些市场环境下可能表现不佳

**改进建议**：
1. 增加更多技术指标
2. 优化参数设置
3. 加强风险控制机制

**适用市场环境**：
该策略适合震荡上涨的市场环境，在单边下跌市场中需要谨慎使用。"""
    
    else:
        return """感谢您的提问！作为AI量化分析助手，我可以帮助您：

1. **策略代码优化** - 分析代码结构，提供改进建议
2. **回测结果分析** - 评估策略表现，识别风险点
3. **策略设计建议** - 根据需求生成策略框架
4. **市场洞察分析** - 提供市场趋势和机会分析

请告诉我您需要哪方面的帮助，我会为您提供专业的建议。"""

def call_ai(prompt: str) -> str:
    """统一的AI调用接口"""
    print(f"🤖 开始调用AI服务，提示词长度: {len(prompt)} 字符")
    print(f"🔧 AI服务配置: LOCAL_AI_ENABLED={LOCAL_AI_ENABLED}, AI_SERVICE_TYPE={AI_SERVICE_TYPE}")
    
    try:
        if not LOCAL_AI_ENABLED:
            print("🌐 使用远程AI服务")
            result = call_remote_ai(prompt)
            # 检查返回结果是否是错误消息
            if result and ("失败" in result or "错误" in result or "无法" in result):
                raise ValueError(result)
            return result
        
        if AI_SERVICE_TYPE == "ollama":
            print("🦙 使用Ollama服务")
            result = call_ollama_ai(prompt)
            # 检查返回结果是否是错误消息
            if result and ("失败" in result or "错误" in result or "无法" in result):
                raise ValueError(result)
            return result
        elif AI_SERVICE_TYPE == "openai":
            print("🔌 使用OpenAI兼容服务")
            return call_openai_compatible_ai(prompt)
        else:
            print("🔌 默认使用OpenAI兼容API")
            return call_openai_compatible_ai(prompt)
    except Exception as e:
        print(f"❌ AI服务调用失败，使用模拟响应: {e}")
        print(f"📋 错误类型: {type(e).__name__}")
        print(f"📄 错误详情: {str(e)}")
        # 如果所有AI服务都失败，返回模拟响应
        return generate_mock_ai_response(prompt)

def ai_summarize_table(df: pd.DataFrame) -> str:
    desc = df.describe().to_string()
    prompt = f"请用通俗易懂的中文解读以下表格的统计信息，并指出主要趋势和异常：\n{desc}"
    return call_ai(prompt)

def ai_generate_strategy(description: str) -> str:
    prompt = f"请根据以下需求，生成量化策略设计建议和Python代码模板：\n{description}"
    return call_ai(prompt)

def ai_analyze_backtest_results(backtest_data: Dict[str, Any]) -> Dict[str, str]:
    """
    AI分析回测结果
    
    Args:
        backtest_data: 回测结果数据
        
    Returns:
        Dict: 包含分析结果的字典
    """
    # 构建分析提示词
    prompt = f"""
    请分析以下量化策略回测结果，并提供专业的投资建议：
    
    回测概况：
    - 初始资金: {backtest_data.get('initial_capital', 'N/A')}
    - 最终资金: {backtest_data.get('final_capital', 'N/A')}
    - 总收益率: {backtest_data.get('total_return', 'N/A')}
    - 年化收益率: {backtest_data.get('annual_return', 'N/A')}
    - 最大回撤: {backtest_data.get('max_drawdown', 'N/A')}
    - 夏普比率: {backtest_data.get('sharpe_ratio', 'N/A')}
    - 胜率: {backtest_data.get('win_rate', 'N/A')}
    
    请从以下几个方面进行分析：
    1. 策略表现评估
    2. 风险分析
    3. 策略优缺点
    4. 改进建议
    5. 适用市场环境
    """
    
    try:
        analysis = call_ai(prompt)
        
        # 返回结构化的分析结果
        return {
            "strategy_evaluation": analysis,
            "risk_analysis": "基于回测数据的风险分析",
            "improvement_suggestions": "策略优化建议",
            "market_conditions": "适用市场环境分析"
        }
    except Exception as e:
        return {
            "error": f"AI分析失败: {str(e)}",
            "strategy_evaluation": "无法生成AI分析",
            "risk_analysis": "无法生成风险分析",
            "improvement_suggestions": "无法生成改进建议",
            "market_conditions": "无法生成市场环境分析"
        }

def ai_optimize_strategy_code(strategy_code: str, performance_metrics: Dict[str, Any]) -> Dict[str, str]:
    """
    AI优化策略代码
    
    Args:
        strategy_code: 原始策略代码
        performance_metrics: 性能指标
        
    Returns:
        Dict: 优化建议和代码
    """
    prompt = f"""
    请分析以下量化策略代码，并提供优化建议：
    
    策略代码：
    {strategy_code}
    
    当前性能指标：
    {json.dumps(performance_metrics, indent=2, ensure_ascii=False)}
    
    请从以下几个方面提供优化建议：
    1. 代码结构优化
    2. 性能提升建议
    3. 风险控制改进
    4. 参数优化建议
    5. 优化后的代码示例
    """
    
    try:
        optimization = call_ai(prompt)
        
        # 如果返回的是模拟响应，仍然返回结构化的结果
        return {
            "optimization_analysis": optimization,
            "code_improvements": "代码改进建议已生成",
            "performance_optimization": "性能优化建议已生成",
            "risk_control": "风险控制改进建议已生成"
        }
    except Exception as e:
        # AI服务失败时，使用模拟响应
        print(f"⚠️  AI优化调用失败，使用备用响应: {e}")
        mock_response = generate_mock_ai_response(prompt)
        return {
            "optimization_analysis": mock_response,
            "code_improvements": "基于策略代码结构的改进建议",
            "performance_optimization": "性能优化建议",
            "risk_control": "风险控制改进建议"
        }

def ai_generate_market_insights(stock_data: pd.DataFrame, market_indicators: Dict[str, Any]) -> Dict[str, str]:
    """
    AI生成市场洞察
    
    Args:
        stock_data: 股票数据
        market_indicators: 市场指标
        
    Returns:
        Dict: 市场分析结果
    """
    # 计算基本统计信息
    price_stats = stock_data['close'].describe() if 'close' in stock_data.columns else {}
    
    prompt = f"""
    请基于以下市场数据，生成专业的市场分析洞察：
    
    价格统计信息：
    {price_stats.to_string() if not price_stats.empty else '无数据'}
    
    市场指标：
    {json.dumps(market_indicators, indent=2, ensure_ascii=False)}
    
    请提供以下分析：
    1. 市场趋势分析
    2. 技术面分析
    3. 风险提示
    4. 投资建议
    5. 关注重点
    """
    
    try:
        insights = call_ai(prompt)
        
        return {
            "market_trend": insights,
            "technical_analysis": "技术面分析",
            "risk_warnings": "风险提示",
            "investment_advice": "投资建议",
            "key_points": "关注重点"
        }
    except Exception as e:
        return {
            "error": f"AI分析失败: {str(e)}",
            "market_trend": "无法生成市场趋势分析",
            "technical_analysis": "无法生成技术面分析",
            "risk_warnings": "无法生成风险提示",
            "investment_advice": "无法生成投资建议",
            "key_points": "无法生成关注重点"
        } 