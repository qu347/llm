"""
================================================================
ReAct 推理-行动循环（Reasoning + Acting）
================================================================

🎯 什么是 ReAct？

ReAct 是 2022 年由 Yao et al. 提出的一种 Agent 设计模式，
论文标题："ReAct: Synergizing Reasoning and Acting in Language Models"

核心思想：
  让 LLM 在解决问题时，交替进行"推理"（Reasoning）和"行动"（Acting），
  而不是一次性给出答案。

================================================================

🧠 为什么需要 ReAct？

传统 LLM 的问题：
  1. 纯推理（Chain-of-Thought）：只能"想"，不能"做"
     → 遇到需要查资料、计算的问题就容易出错或编造
  2. 纯行动（直接调工具）：只"做"不"想"
     → 不知道为什么要调这个工具，也不知道结果对不对

ReAct 的优势：
  - 先"想"再"做"：每一步都有明确的推理过程
  - 做完再"想"：根据行动结果调整下一步策略
  - 可解释性强：整个决策过程清晰可见

================================================================

🔄 ReAct 的循环过程：

  ┌─────────────────────────────────────────────┐
  │                                             │
  │   Thought（思考）                            │
  │   "我需要查找北京的天气信息"                   │
  │              │                               │
  │              ▼                               │
  │   Action（行动）                              │
  │   get_weather(city="北京")                   │
  │              │                               │
  │              ▼                               │
  │   Observation（观察）                         │
  │   {"weather": "晴天", "temp": 25}            │
  │              │                               │
  │              ▼                               │
  │   Thought（思考）                            │
  │   "我已经获得了天气信息，可以回答用户了"        │
  │              │                               │
  │              ▼                               │
  │   Final Answer（最终答案）                    │
  │   "北京今天晴天，25度"                        │
  │                                             │
  └─────────────────────────────────────────────┘

================================================================

📊 ReAct vs 其他模式对比：

  模式              思考    行动    适用场景
  ─────────────────────────────────────────────
  直接回答           ✗       ✗      简单问答
  Chain-of-Thought   ✓       ✗      需要推理但不需要外部信息
  Function Calling   ✗       ✓      简单的工具调用
  ReAct              ✓       ✓      需要推理+行动的复杂任务 ⭐

================================================================
"""

import json
import re
from openai import OpenAI


# ============================================================
# 第一部分：定义工具
# ============================================================

def search_knowledge(query: str) -> str:
    """模拟知识库搜索"""
    knowledge = {
        "python": "Python 是一种高级编程语言，由 Guido van Rossum 于 1991 年创建。"
                  "Python 以简洁易读的语法著称，广泛应用于 Web 开发、数据科学、AI 等领域。"
                  "最新稳定版本是 Python 3.12。",
        "javascript": "JavaScript 是一种脚本语言，由 Brendan Eich 于 1995 年在 Netscape 创建。"
                      "它是 Web 开发的核心语言，可以在浏览器和服务器(Node.js)上运行。",
        "rust": "Rust 是一种系统编程语言，由 Mozilla 研究院开发，2015 年发布 1.0 版本。"
                "Rust 以内存安全和高性能著称，连续多年被 Stack Overflow 评为最受喜爱的编程语言。",
        "agent": "AI Agent（智能体）是能够感知环境、做出决策并采取行动来完成目标的系统。"
                 "现代 AI Agent 通常基于大语言模型(LLM)，具备推理、规划和使用工具的能力。",
    }
    
    for key, value in knowledge.items():
        if key in query.lower():
            return value
    return f"未找到关于 '{query}' 的相关信息。"


def calculator(expression: str) -> str:
    """计算数学表达式"""
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return f"{expression} = {result}"
    except Exception as e:
        return f"计算错误: {e}"


def get_current_year() -> str:
    """获取当前年份"""
    from datetime import datetime
    return f"当前年份是 {datetime.now().year} 年"


def word_counter(text: str) -> str:
    """统计文本信息"""
    char_count = len(text)
    word_count = len(text.split())
    return f"字符数: {char_count}, 词数: {word_count}"


# ============================================================
# 第二部分：ReAct Agent 实现（纯 Prompt 方式）
# ============================================================
#
# 这里我们用两种方式实现 ReAct：
# 方式一（本节）：纯 Prompt 驱动，LLM 按格式输出 Thought/Action/Observation
# 方式二（下节）：使用 Function Calling，更结构化
#
# 纯 Prompt 方式的优点：
#   - 更直观，能看到完整的推理过程
#   - 不依赖 Function Calling 能力
#   - 适合理解 ReAct 的核心思想
#
# 纯 Prompt 方式的缺点：
#   - 依赖 LLM 严格遵循输出格式
#   - 解析可能不稳定
#   - 不如 Function Calling 可靠

class ReActAgentPrompt:
    """
    基于 Prompt 的 ReAct Agent
    
    工作原理：
    1. 用 System Prompt 告诉 LLM 按 Thought/Action/Observation 格式输出
    2. LLM 输出 Thought 和 Action
    3. 我们解析 Action，执行对应的工具
    4. 将 Observation（工具结果）反馈给 LLM
    5. 重复，直到 LLM 输出 Final Answer
    """
    
    def __init__(self, model: str = "mimo-v2.5-pro"):
        self.client = OpenAI(
            api_key="tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu",
            base_url="https://token-plan-cn.xiaomimimo.com/v1",
        )
        self.model = model
        self.max_iterations = 8
        
        # 注册工具
        self.tools = {
            "search": search_knowledge,
            "calculator": calculator,
            "get_year": get_current_year,
            "word_counter": word_counter,
        }
        
        # ReAct 系统提示词
        self.system_prompt = """你是一个使用 ReAct（Reasoning + Acting）模式的智能助手。

你可以使用以下工具：
- search(query): 搜索知识库获取信息
- calculator(expression): 计算数学表达式
- get_year(): 获取当前年份
- word_counter(text): 统计文本字数

请严格按照以下格式逐步解决问题：

Thought: [你的思考过程 - 分析当前情况，决定下一步该做什么]
Action: [工具名(参数)]

等待系统返回结果后，继续：

Thought: [根据结果进行思考]
Action: [下一个工具调用]

... 重复以上过程 ...

当你有了足够的信息来回答用户的问题时：

Thought: [总结你的发现]
Final Answer: [给用户的最终答案]

重要规则：
1. 每次只能执行一个 Action
2. 必须先 Thought 再 Action
3. 不要编造信息，用工具获取真实数据
4. Final Answer 应该是完整、友好的回答"""
    
    def run(self, user_query: str) -> str:
        """运行 ReAct 循环"""
        
        print(f"\n{'='*60}")
        print(f"👤 用户问题: {user_query}")
        print(f"{'='*60}")
        
        # 初始化对话
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_query}
        ]
        
        for iteration in range(self.max_iterations):
            print(f"\n{'─'*40}")
            print(f"🔄 迭代 {iteration + 1}")
            print(f"{'─'*40}")
            
            # 调用 LLM
            # stop=["Observation:"] 让 LLM 在输出 Observation 前停止
            # 这样我们才能自己填写工具执行结果
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0,
                stop=["Observation:"],
            )
            
            assistant_reply = response.choices[0].message.content
            print(f"\n🤖 Agent 输出:\n{assistant_reply}")
            
            # 将助手回复加入消息历史
            messages.append({"role": "assistant", "content": assistant_reply})
            
            # ──────────────────────────────────────
            # 检查是否有最终答案
            # ──────────────────────────────────────
            # 兼容多种格式：Final Answer: / 最终答案: / 模型直接回答
            final_answer = None
            if "Final Answer:" in assistant_reply:
                final_answer = assistant_reply.split("Final Answer:")[-1].strip()
            elif "最终答案:" in assistant_reply:
                final_answer = assistant_reply.split("最终答案:")[-1].strip()
            elif "最终答案：" in assistant_reply:
                final_answer = assistant_reply.split("最终答案：")[-1].strip()
            
            if final_answer:
                print(f"\n{'='*60}")
                print(f"✅ 最终答案: {final_answer}")
                print(f"{'='*60}")
                return final_answer
            
            # ──────────────────────────────────────
            # 解析 Action 并执行
            # ──────────────────────────────────────
            # 用正则表达式提取 Action: tool_name(arguments)
            # 兼容多种格式：Action: / 行动: / Action：
            action_match = re.search(
                r'(?:Action|行动)[：:]\s*(\w+)\((.*?)\)', 
                assistant_reply, 
                re.DOTALL
            )
            
            if action_match:
                tool_name = action_match.group(1).strip()
                tool_arg = action_match.group(2).strip().strip('"\'')
                
                print(f"\n🔧 执行工具: {tool_name}({tool_arg})")
                
                # 执行工具
                if tool_name in self.tools:
                    if tool_arg:
                        result = self.tools[tool_name](tool_arg)
                    else:
                        result = self.tools[tool_name]()
                else:
                    result = f"错误：未知工具 '{tool_name}'"
                
                print(f"📊 观察结果: {result}")
                
                # 将 Observation 加入对话
                # 注意：这里用 "user" role 来模拟 Observation
                # 因为 stop 参数让 LLM 在 "Observation:" 前停了
                observation_text = f"Observation: {result}"
                messages.append({"role": "user", "content": observation_text})
                
            else:
                print("⚠️ 未找到有效的 Action 格式，尝试让模型重新按格式输出")
                # 如果模型没有按格式输出，且内容看起来像是直接回答
                # 则将其视为最终答案
                if iteration >= 2 and len(assistant_reply) > 20:
                    print(f"\n{'='*60}")
                    print(f"✅ 模型直接回答（非标准格式）: {assistant_reply}")
                    print(f"{'='*60}")
                    return assistant_reply
                
                # 让 LLM 重新按格式输出
                messages.append({
                    "role": "user", 
                    "content": "请严格按照 Thought/Action 格式输出。例如：\n"
                               "Thought: 我需要搜索相关信息\n"
                               "Action: search(\"查询内容\")"
                })
        
        print("\n⚠️ 达到最大迭代次数，返回最后一次输出")
        return assistant_reply if assistant_reply else "未能在限定迭代次数内完成任务"


# ============================================================
# 第三部分：ReAct Agent 实现（Function Calling 方式）
# ============================================================
#
# 这种方式更可靠，因为：
# 1. Function Calling 是结构化的，不需要正则解析
# 2. LLM 更擅长生成结构化的 JSON 而不是自由格式文本
# 3. 参数传递更准确

class ReActAgentFC:
    """
    基于 Function Calling 的 ReAct Agent
    
    与纯 Prompt 方式的区别：
    - 用 Function Calling 代替文本格式的 Action
    - Thought 通过 system prompt 引导 LLM 在回复中体现
    - 更稳定、更可靠
    """
    
    def __init__(self, model: str = "mimo-v2.5-pro"):
        self.client = OpenAI(
            api_key="tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu",
            base_url="https://token-plan-cn.xiaomimimo.com/v1",
        )
        self.model = model
        self.max_iterations = 8
        
        # 工具 Schema
        self.tools_schema = [
            {
                "type": "function",
                "function": {
                    "name": "search_knowledge",
                    "description": "搜索知识库获取信息，支持查询编程语言、AI概念等",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "搜索关键词"}
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "calculator",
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
                    "name": "get_current_year",
                    "description": "获取当前年份",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "word_counter",
                    "description": "统计文本的字符数和词数",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string", "description": "要统计的文本"}
                        },
                        "required": ["text"]
                    }
                }
            }
        ]
        
        # 工具映射
        self.tool_map = {
            "search_knowledge": search_knowledge,
            "calculator": calculator,
            "get_current_year": get_current_year,
            "word_counter": word_counter,
        }
        
        # 系统提示词 - 引导 LLM 进行推理
        self.system_prompt = """你是一个智能助手。在使用工具之前，请先进行思考分析。

回答格式：
1. 先说明你的思考过程（分析问题、制定计划）
2. 然后调用合适的工具
3. 基于工具结果给出最终回答

请用中文回答，保持回答简洁友好。"""
    
    def run(self, user_query: str) -> str:
        """运行 ReAct 循环（Function Calling 版本）"""
        
        print(f"\n{'='*60}")
        print(f"👤 用户问题: {user_query}")
        print(f"{'='*60}")
        
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_query}
        ]
        
        for iteration in range(self.max_iterations):
            print(f"\n{'─'*40}")
            print(f"🔄 迭代 {iteration + 1}")
            print(f"{'─'*40}")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=self.tools_schema,
                tool_choice="auto",
            )
            
            assistant_message = response.choices[0].message
            
            # 情况1：需要调用工具
            if assistant_message.tool_calls:
                # 如果 LLM 有文本内容（思考过程），打印出来
                if assistant_message.content:
                    print(f"💭 思考: {assistant_message.content}")
                
                messages.append(assistant_message)
                
                for tool_call in assistant_message.tool_calls:
                    func_name = tool_call.function.name
                    func_args = json.loads(tool_call.function.arguments)
                    
                    print(f"🔧 行动: {func_name}({json.dumps(func_args, ensure_ascii=False)})")
                    
                    # 执行工具
                    func = self.tool_map.get(func_name)
                    if func:
                        result = func(**func_args)
                    else:
                        result = f"未知工具: {func_name}"
                    
                    print(f"📊 观察: {result}")
                    
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    })
                
                continue
            
            # 情况2：最终回答
            else:
                final_answer = assistant_message.content
                print(f"\n✅ 最终答案: {final_answer}")
                return final_answer
        
        return "未能在限定迭代次数内完成任务"


# ============================================================
# 第四部分：运行示例
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  ReAct 推理-行动循环 - 学习示例")
    print("=" * 60)
    
    # ──────────────────────────────────────────────
    # 方式一：纯 Prompt 驱动的 ReAct
    # ──────────────────────────────────────────────
    print("\n\n" + "🔵" * 30)
    print("  方式一：纯 Prompt 驱动的 ReAct Agent")
    print("🔵" * 30)
    
    agent_prompt = ReActAgentPrompt()
    
    # 示例1：需要搜索 + 推理
    agent_prompt.run("Python 是什么时候创建的？距今多少年了？")
    
    # 示例2：需要搜索 + 计算
    agent_prompt.run("Python 和 JavaScript 哪个更早创建？早了多少年？")
    
    # ──────────────────────────────────────────────
    # 方式二：Function Calling 驱动的 ReAct
    # ──────────────────────────────────────────────
    print("\n\n" + "🟢" * 30)
    print("  方式二：Function Calling 驱动的 ReAct Agent")
    print("🟢" * 30)
    
    agent_fc = ReActAgentFC()
    
    # 示例1：需要搜索 + 推理
    agent_fc.run("Python 是什么时候创建的？距今多少年了？")
    
    # 示例2：需要多步推理
    agent_fc.run("比较 Python 和 Rust，哪个更年轻？年轻几岁？")


"""
================================================================
📝 学习要点总结

1. ReAct 的核心循环：
   Thought → Action → Observation → Thought → ... → Final Answer
   每一步都有明确的"思考"，让决策过程可解释

2. 两种实现方式对比：
   ┌──────────────┬──────────────────┬──────────────────────┐
   │              │ 纯 Prompt 方式    │ Function Calling 方式 │
   ├──────────────┼──────────────────┼──────────────────────┤
   │ 可靠性       │ 较低（依赖格式）   │ 较高（结构化输出）     │
   │ 可解释性     │ 高（完整思考过程） │ 中（工具调用明确）     │
   │ 实现复杂度   │ 中（需要解析）     │ 低（API 原生支持）     │
   │ 适用场景     │ 学习/演示         │ 生产环境              │
   └──────────────┴──────────────────┴──────────────────────┘

3. stop 参数的作用：
   - 在纯 Prompt 方式中，用 stop=["Observation:"] 让 LLM 停在工具调用处
   - 这样我们才能插入真实的工具执行结果
   - 这是实现 ReAct 循环的关键技巧

4. ReAct 与 Agent 的关系：
   - ReAct 是 Agent 最基本的思维模式
   - 几乎所有 Agent 框架都内置了 ReAct 模式
   - 理解 ReAct 是理解更复杂 Agent 的基础

5. ReAct 的局限性：
   - 每次只能执行一个 Action（效率可能低）
   - 对于简单问题，ReAct 的开销不值得
   - 需要合理设置最大迭代次数，防止死循环

================================================================
"""