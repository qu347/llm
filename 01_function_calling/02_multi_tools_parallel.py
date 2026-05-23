"""
================================================================
多工具并行调用（Parallel Function Calling）
================================================================

🎯 什么是并行工具调用？

在上一个示例中，我们看到 LLM 可以一次返回多个 tool_calls。
这就是"并行工具调用"——LLM 在一次响应中同时请求调用多个工具。

为什么这很重要？
  - 用户问："北京和上海的天气分别怎么样？"
  - 不用并行：先查北京 → 等结果 → 再查上海 → 等结果（2轮）
  - 用并行：同时查北京和上海 → 等结果（1轮）
  - 效率提升，用户体验更好！

================================================================

📊 对比：串行 vs 并行

串行调用（传统方式）：
  用户: "北京天气怎么样？上海呢？"
  → LLM: 调用 get_weather("北京")
  → 执行 → 返回结果
  → LLM: 调用 get_weather("上海")
  → 执行 → 返回结果
  → LLM: 生成最终回答
  共 3 次 API 调用

并行调用（Parallel 方式）：
  用户: "北京天气怎么样？上海呢？"
  → LLM: 同时调用 get_weather("北京") 和 get_weather("上海")
  → 同时执行两个工具
  → 将两个结果一起返回给 LLM
  → LLM: 生成最终回答
  共 2 次 API 调用

================================================================

🔄 并行调用的消息结构：

LLM 返回的 assistant_message.tool_calls 会包含多个调用：
  tool_calls = [
      {id: "call_1", function: {name: "get_weather", arguments: '{"city":"北京"}'}},
      {id: "call_2", function: {name: "get_weather", arguments: '{"city":"上海"}'}},
  ]

我们需要：
  1. 遍历所有 tool_calls
  2. 为每个调用执行对应的工具
  3. 将每个结果作为独立的 tool 消息返回（用 tool_call_id 匹配）

================================================================
"""

import json
import time
from openai import OpenAI


# ============================================================
# 工具定义
# ============================================================

def get_weather(city: str) -> str:
    """获取城市天气"""
    weather_db = {
        "北京": {"weather": "晴天", "temp": 25, "humidity": 40},
        "上海": {"weather": "多云", "temp": 22, "humidity": 65},
        "深圳": {"weather": "阵雨", "temp": 28, "humidity": 80},
        "广州": {"weather": "雷阵雨", "temp": 30, "humidity": 85},
        "成都": {"weather": "阴天", "temp": 20, "humidity": 70},
    }
    data = weather_db.get(city)
    if data:
        return json.dumps({"city": city, **data}, ensure_ascii=False)
    return json.dumps({"city": city, "error": "未找到天气数据"}, ensure_ascii=False)


def get_stock_price(symbol: str) -> str:
    """获取股票价格（模拟数据）"""
    stock_db = {
        "AAPL": {"name": "苹果", "price": 178.50, "change": "+1.2%"},
        "GOOGL": {"name": "谷歌", "price": 141.80, "change": "-0.5%"},
        "MSFT": {"name": "微软", "price": 378.90, "change": "+0.8%"},
        "TSLA": {"name": "特斯拉", "price": 248.50, "change": "+3.1%"},
    }
    data = stock_db.get(symbol.upper())
    if data:
        return json.dumps({"symbol": symbol, **data}, ensure_ascii=False)
    return json.dumps({"symbol": symbol, "error": "未找到股票数据"}, ensure_ascii=False)


def calculate(expression: str) -> str:
    """计算数学表达式"""
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return json.dumps({"expression": expression, "result": result}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


def search_web(query: str) -> str:
    """模拟网络搜索"""
    results_db = {
        "python": "Python 是一种高级编程语言，最新版本为 3.12，以简洁易读著称。",
        "agent": "AI Agent 是能够自主感知环境、做出决策并执行行动的智能系统。",
        "llm": "大语言模型(LLM)是基于 Transformer 架构的大规模预训练语言模型。",
    }
    for key, value in results_db.items():
        if key in query.lower():
            return json.dumps({"query": query, "result": value}, ensure_ascii=False)
    return json.dumps({"query": query, "result": f"未找到关于 '{query}' 的搜索结果"}, ensure_ascii=False)


# ============================================================
# 工具 Schema 和执行器
# ============================================================

tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的当前天气信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名称"}
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_stock_price",
            "description": "获取指定股票的当前价格和涨跌幅",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "description": "股票代码，如 AAPL、GOOGL、MSFT、TSLA"}
                },
                "required": ["symbol"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "计算数学表达式",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "数学表达式"}
                },
                "required": ["expression"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "在网络上搜索信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词"}
                },
                "required": ["query"]
            }
        }
    }
]

TOOL_MAP = {
    "get_weather": get_weather,
    "get_stock_price": get_stock_price,
    "calculate": calculate,
    "search_web": search_web,
}


def execute_tool(tool_name: str, arguments: dict) -> str:
    """执行工具"""
    func = TOOL_MAP.get(tool_name)
    if func is None:
        return json.dumps({"error": f"未知工具: {tool_name}"})
    try:
        return func(**arguments)
    except Exception as e:
        return json.dumps({"error": str(e)})


# ============================================================
# 核心：支持并行工具调用的 Agent
# ============================================================

class ParallelToolAgent:
    """
    支持并行工具调用的 Agent
    
    关键特性：
    1. 能处理 LLM 一次返回多个 tool_calls 的情况
    2. 依次执行所有工具（实际项目中可以用异步并行执行）
    3. 将所有结果一起返回给 LLM
    4. 支持多轮工具调用（LLM 可能需要多次调用工具才能完成任务）
    """
    
    def __init__(self, model: str = "mimo-v2.5-pro"):
        self.client = OpenAI(
            api_key="tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu",
            base_url="https://token-plan-cn.xiaomimimo.com/v1",
        )
        self.model = model
        self.max_rounds = 5  # 最大工具调用轮数
    
    def run(self, user_message: str) -> str:
        """
        运行 Agent 处理用户请求
        
        流程：
        1. 发送用户消息 + 工具定义给 LLM
        2. 如果 LLM 返回 tool_calls：
           a. 执行所有工具调用
           b. 将结果返回给 LLM
           c. 重复步骤 2（LLM 可能需要多轮调用）
        3. 如果 LLM 返回文本回答，结束
        """
        messages = [
            {
                "role": "system",
                "content": (
                    "你是一个智能助手，可以使用提供的工具来回答问题。"
                    "当用户的问题涉及多个查询时，尽量同时调用多个工具以提高效率。"
                )
            },
            {"role": "user", "content": user_message}
        ]
        
        print(f"\n{'='*60}")
        print(f"👤 用户: {user_message}")
        print(f"{'='*60}")
        
        for round_num in range(self.max_rounds):
            print(f"\n--- 🔄 第 {round_num + 1} 轮 LLM 调用 ---")
            
            # 调用 LLM
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools_schema,
                tool_choice="auto",
            )
            
            assistant_message = response.choices[0].message
            
            # ──────────────────────────────────────
            # 情况1：LLM 要调用工具（可能多个）
            # ──────────────────────────────────────
            if assistant_message.tool_calls:
                num_calls = len(assistant_message.tool_calls)
                print(f"🔧 LLM 请求调用 {num_calls} 个工具：")
                
                # 将助手消息加入历史
                messages.append(assistant_message)
                
                # 遍历执行每个工具调用
                for i, tool_call in enumerate(assistant_message.tool_calls, 1):
                    func_name = tool_call.function.name
                    func_args = json.loads(tool_call.function.arguments)
                    
                    print(f"\n   [{i}/{num_calls}] 📞 {func_name}({json.dumps(func_args, ensure_ascii=False)})")
                    
                    # 执行工具
                    start_time = time.time()
                    result = execute_tool(func_name, func_args)
                    elapsed = time.time() - start_time
                    
                    print(f"   [{i}/{num_calls}] 📊 结果: {result}")
                    print(f"   [{i}/{num_calls}] ⏱️ 耗时: {elapsed:.3f}s")
                    
                    # ⭐ 关键：每个工具结果作为独立的 tool 消息
                    # tool_call_id 必须匹配对应的 tool_call
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    })
                
                # 继续下一轮，让 LLM 处理工具结果
                continue
            
            # ──────────────────────────────────────
            # 情况2：LLM 直接回答（不需要工具）
            # ──────────────────────────────────────
            else:
                final_answer = assistant_message.content
                print(f"\n✅ 最终回答:\n{final_answer}")
                return final_answer
        
        # 超过最大轮数
        fallback = "抱歉，处理过程中遇到了问题，请简化您的问题后重试。"
        print(f"\n⚠️ 达到最大调用轮数({self.max_rounds})")
        return fallback


# ============================================================
# 运行示例
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  多工具并行调用 - 学习示例")
    print("=" * 60)
    
    agent = ParallelToolAgent()
    
    # ──────────────────────────────────────────────
    # 示例1：单工具调用（基础）
    # ──────────────────────────────────────────────
    agent.run("北京今天天气怎么样？")
    
    # ──────────────────────────────────────────────
    # 示例2：并行调用同类工具
    # LLM 会同时请求查询多个城市的天气
    # ──────────────────────────────────────────────
    agent.run("请同时告诉我北京、上海和深圳的天气")
    
    # ──────────────────────────────────────────────
    # 示例3：并行调用不同类型工具
    # LLM 会同时请求天气查询和股票查询
    # ──────────────────────────────────────────────
    agent.run("北京天气怎么样？另外苹果和特斯拉的股价是多少？")
    
    # ──────────────────────────────────────────────
    # 示例4：混合工具调用
    # 天气 + 股票 + 计算，LLM 需要理解并同时调用多个工具
    # ──────────────────────────────────────────────
    agent.run(
        "帮我查一下：1) 上海天气 2) 微软股价 3) 计算 365 * 24 等于多少"
    )
    
    # ──────────────────────────────────────────────
    # 示例5：需要多轮调用的复杂任务
    # LLM 可能先查天气，然后根据结果做计算
    # ──────────────────────────────────────────────
    agent.run(
        "搜索一下什么是 AI Agent，然后告诉我北京天气如何"
    )


"""
================================================================
📝 学习要点总结

1. 并行工具调用的触发条件：
   - 用户问题涉及多个独立查询时，LLM 会自动并行调用
   - 例如："A 和 B 分别是什么？" → 同时调用查询 A 和查询 B 的工具
   - LLM 足够聪明，能识别出哪些调用可以并行

2. 消息结构的关键点：
   - assistant_message.tool_calls 是一个列表，可以包含多个调用
   - 每个 tool_call 有独立的 id
   - 返回结果时，每个结果必须用对应的 tool_call_id 来匹配
   - 所有结果都返回后，LLM 才能生成最终回答

3. 串行 vs 并行的选择：
   - 并行：多个独立查询 → 效率高
   - 串行：后续查询依赖前面的结果 → 必须串行
   - LLM 会自动判断，我们不需要手动指定

4. 实际项目中的优化：
   - 可以用 asyncio 并行执行多个工具（真正的并发）
   - 可以设置超时机制，防止单个工具卡住整个流程
   - 可以缓存工具结果，避免重复调用

5. 与 Agent 的关系：
   - Function Calling 是 Agent 的"手脚"
   - 并行调用让 Agent 能更高效地完成复杂任务
   - 这是构建高效 Agent 的基础能力

================================================================
"""