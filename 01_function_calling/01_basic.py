"""
================================================================
Function Calling 基础原理与实现
================================================================

🎯 什么是 Function Calling？

Function Calling（函数调用）是 OpenAI 在 2023 年推出的一项关键能力，
它让 LLM 从一个"只会说话的嘴"变成了"有手有脚的行动者"。

核心思想：
  LLM 本身不能执行代码、不能访问网络、不能操作数据库。
  但 LLM 非常擅长"理解意图"和"生成结构化参数"。
  Function Calling 就是利用 LLM 的这个能力，让它来"决定调用什么函数、传什么参数"。

================================================================

🔄 Function Calling 的完整流程：

  用户提问
    │
    ▼
  LLM 分析问题，判断是否需要调用工具
    │
    ├── 不需要 → 直接返回文本回答
    │
    └── 需要 → 返回结构化的函数调用请求（函数名 + 参数）
                    │
                    ▼
              我们的代码执行这个函数
                    │
                    ▼
              将执行结果返回给 LLM
                    │
                    ▼
              LLM 基于结果生成最终回答

⚠️ 重要理解：
  - LLM 自己不执行任何函数！它只是"建议"我们调用什么函数
  - 真正执行函数的是我们的代码
  - 这就是为什么叫"Function Calling"而不是"Function Execution"

================================================================
"""

import json
from openai import OpenAI

# ============================================================
# API 配置：使用小米 MiMo 模型
# ============================================================
# 小米 MiMo 模型兼容 OpenAI API 格式，只需更换 base_url 和 api_key

XIAOMI_API_KEY = "tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu"
XIAOMI_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"  # 小米 MiMo TokenPlan API 地址
XIAOMI_MODEL = "mimo-v2.5-pro"  # MiMo V2.5 Pro 模型（注意：模型名必须小写）


# ============================================================
# 第一部分：定义我们的工具函数
# ============================================================
# 这些是 LLM 可以"建议调用"的实际函数

def get_weather(city: str) -> str:
    """
    获取指定城市的天气信息
    
    在实际项目中，这里会调用真实的天气 API，
    比如和风天气、OpenWeatherMap 等。
    这里我们用模拟数据来演示。
    """
    weather_db = {
        "北京": {"weather": "晴天", "temp": 25, "humidity": 40, "wind": "北风3级"},
        "上海": {"weather": "多云", "temp": 22, "humidity": 65, "wind": "东南风2级"},
        "深圳": {"weather": "阵雨", "temp": 28, "humidity": 80, "wind": "南风4级"},
        "成都": {"weather": "阴天", "temp": 20, "humidity": 70, "wind": "微风"},
    }
    
    data = weather_db.get(city)
    if data:
        return json.dumps(data, ensure_ascii=False)
    return json.dumps({"error": f"未找到 {city} 的天气数据"}, ensure_ascii=False)


def calculate(expression: str) -> str:
    """
    计算数学表达式
    
    安全说明：生产环境应该用更安全的计算方式，
    比如 ast.literal_eval 或专门的数学解析库。
    """
    try:
        # 限制可用的内置函数，提高安全性
        allowed_names = {"__builtins__": {}}
        result = eval(expression, allowed_names, {})
        return json.dumps({"expression": expression, "result": result}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ============================================================
# 第二部分：定义工具的 JSON Schema
# ============================================================
# 这是 Function Calling 的核心！
# 我们需要用 JSON Schema 格式告诉 LLM：
#   1. 有哪些工具可用
#   2. 每个工具是做什么的（description）
#   3. 每个工具需要什么参数（parameters）
#   4. 哪些参数是必须的（required）

# 📝 Schema 的结构说明：
#
# {
#     "type": "function",                    # 固定值
#     "function": {
#         "name": "函数名",                   # 必须和代码中的函数名一致
#         "description": "函数的描述",         # LLM 根据这个来决定何时调用
#         "parameters": {                     # 参数定义
#             "type": "object",
#             "properties": {
#                 "参数名": {
#                     "type": "string",       # 参数类型
#                     "description": "参数描述" # LLM 根据这个来决定传什么值
#                 }
#             },
#             "required": ["参数名"]           # 必填参数列表
#         }
#     }
# }

tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的当前天气信息，包括天气状况、温度、湿度和风力",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，例如：北京、上海、深圳"
                    }
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "计算数学表达式，支持加减乘除、括号等基本运算",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "要计算的数学表达式，例如：'2+3*4'、'(10+5)/3'"
                    }
                },
                "required": ["expression"]
            }
        }
    }
]


# ============================================================
# 第三部分：工具执行器
# ============================================================

# 将函数名映射到实际的函数对象
# 这样当 LLM 返回函数名时，我们可以找到并执行对应的函数
TOOL_MAP = {
    "get_weather": get_weather,
    "calculate": calculate,
}


def execute_tool(tool_name: str, arguments: dict) -> str:
    """
    根据函数名和参数执行对应的工具函数
    
    Args:
        tool_name: 函数名（由 LLM 决定）
        arguments: 参数字典（由 LLM 生成）
    
    Returns:
        函数执行结果的字符串
    """
    func = TOOL_MAP.get(tool_name)
    if func is None:
        return json.dumps({"error": f"未知工具: {tool_name}"}, ensure_ascii=False)
    
    try:
        result = func(**arguments)
        return result
    except Exception as e:
        return json.dumps({"error": f"执行 {tool_name} 时出错: {str(e)}"}, ensure_ascii=False)


# ============================================================
# 第四部分：完整的 Function Calling 流程实现
# ============================================================

def function_calling_demo(user_message: str):
    """
    演示完整的 Function Calling 流程
    
    这个函数展示了 Agent 的核心工作方式：
    1. 将用户问题和工具定义一起发送给 LLM
    2. LLM 决定是否需要调用工具
    3. 如果需要，我们执行工具并将结果返回给 LLM
    4. LLM 基于工具结果生成最终回答
    """
    # 使用小米 MiMo 模型（兼容 OpenAI API 格式）
    client = OpenAI(
        api_key=XIAOMI_API_KEY,
        base_url=XIAOMI_BASE_URL,
    )
    
    # 构建消息
    messages = [
        {
            "role": "system",
            "content": "你是一个有用的助手。当用户的问题需要用到工具时，请使用提供的工具来回答。"
        },
        {"role": "user", "content": user_message}
    ]
    
    print(f"\n{'='*60}")
    print(f"👤 用户问题: {user_message}")
    print(f"{'='*60}")
    
    # ──────────────────────────────────────────────
    # 第一步：发送请求给 LLM
    # ──────────────────────────────────────────────
    # 关键参数说明：
    #   tools: 告诉 LLM 有哪些工具可用
    #   tool_choice: "auto" 表示让 LLM 自己决定是否调用工具
    #     - "auto": LLM 自动决定（推荐）
    #     - "none": 强制不调用工具
    #     - {"type": "function", "function": {"name": "xxx"}}: 强制调用某个工具
    
    response = client.chat.completions.create(
        model=XIAOMI_MODEL,
        messages=messages,
        tools=tools_schema,
        tool_choice="auto",
    )
    
    assistant_message = response.choices[0].message
    
    # ──────────────────────────────────────────────
    # 第二步：检查 LLM 是否要调用工具
    # ──────────────────────────────────────────────
    
    if assistant_message.tool_calls:
        # LLM 决定调用工具！
        print(f"\n🔧 LLM 决定调用工具")
        
        # 将 LLM 的回复（包含工具调用请求）加入消息历史
        # 注意：这里 assistant_message 包含 tool_calls 信息
        messages.append(assistant_message)
        
        # ──────────────────────────────────────────
        # 第三步：执行工具调用
        # ──────────────────────────────────────────
        for tool_call in assistant_message.tool_calls:
            # tool_call 的结构：
            # {
            #     "id": "call_xxx",           # 唯一标识符
            #     "type": "function",
            #     "function": {
            #         "name": "get_weather",   # 函数名
            #         "arguments": '{"city":"北京"}'  # 参数（JSON 字符串）
            #     }
            # }
            
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)  # 注意：arguments 是 JSON 字符串
            
            print(f"   📞 函数: {function_name}")
            print(f"   📦 参数: {function_args}")
            
            # 执行工具
            tool_result = execute_tool(function_name, function_args)
            print(f"   📊 结果: {tool_result}")
            
            # ──────────────────────────────────────
            # 第四步：将工具结果返回给 LLM
            # ──────────────────────────────────────
            # 注意：role 必须是 "tool"，且必须包含 tool_call_id
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,  # 必须匹配对应的 tool_call id
                "content": tool_result,
            })
        
        # ──────────────────────────────────────────
        # 第五步：再次调用 LLM，让它基于工具结果生成最终回答
        # ──────────────────────────────────────────
        second_response = client.chat.completions.create(
            model=XIAOMI_MODEL,
            messages=messages,
            # 注意：第二次调用通常不需要再传 tools
        )
        
        final_answer = second_response.choices[0].message.content
        print(f"\n✅ 最终回答: {final_answer}")
        
    else:
        # LLM 认为不需要调用工具，直接回答
        print(f"\n💬 LLM 直接回答（不需要工具）: {assistant_message.content}")


# ============================================================
# 第五部分：运行示例
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  Function Calling 基础原理与实现 - 学习示例")
    print("=" * 60)
    
    # 示例1：需要调用天气工具的问题
    function_calling_demo("北京今天天气怎么样？")
    
    # 示例2：需要调用计算工具的问题
    function_calling_demo("帮我算一下 (15 + 27) * 3 等于多少")
    
    # 示例3：不需要调用工具的问题
    function_calling_demo("你好，给我讲个笑话吧")
    
    # 示例4：需要调用多个工具的问题
    function_calling_demo("北京天气怎么样？另外帮我算一下 100 / 7")


"""
================================================================
📝 学习要点总结

1. Function Calling 的本质：
   - LLM 不执行函数，它只是"建议"调用什么函数、传什么参数
   - 真正执行函数的是我们的代码
   - 这是一种"人机协作"模式：LLM 负责理解意图，代码负责执行

2. JSON Schema 的重要性：
   - description 写得好不好，直接影响 LLM 能否正确选择工具
   - 参数描述越清晰，LLM 生成的参数越准确
   - 这本质上是一种"自然语言到结构化数据"的转换

3. 两次 API 调用：
   - 第一次：LLM 分析问题，决定是否调用工具
   - 第二次：LLM 基于工具结果，生成最终回答
   - 这意味着 Function Calling 会增加 API 调用次数和成本

4. tool_call_id 的作用：
   - 当有多个工具调用时，用来匹配哪个结果对应哪个调用
   - 必须在 tool 消息中包含对应的 tool_call_id

================================================================
"""