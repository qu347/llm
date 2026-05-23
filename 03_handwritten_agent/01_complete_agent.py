"""
================================================================
手写一个完整的 Agent（从零构建）
================================================================

🎯 本节目标：

从零构建一个功能完整的 Agent，包含 Agent 的四大核心组件：
  1. 🧠 大脑（LLM）     — 推理和决策的核心
  2. 🔧 工具系统（Tools）— 与外部世界交互的能力
  3. 💾 记忆系统（Memory）— 存储和检索信息
  4. 🔄 主循环（Agent Loop）— 将所有组件串联起来

为什么手写很重要？
  - 框架（LangChain 等）帮你封装了底层细节
  - 不理解底层，用框架就是"黑盒"
  - 手写一遍后，你会真正理解 Agent 的工作原理
  - 之后用框架时，你知道它在做什么，能更好地调试和优化

================================================================

📐 Agent 的整体架构：

  ┌─────────────────────────────────────────────────────┐
  │                    Agent 主循环                      │
  │                                                     │
  │   用户输入 ──→ LLM 推理 ──→ 是否需要工具？           │
  │                  ↑              │                    │
  │                  │         ┌────┴────┐              │
  │                  │         ↓         ↓              │
  │                  │       需要      不需要            │
  │                  │         │         │              │
  │                  │    执行工具    返回答案            │
  │                  │         │                        │
  │                  │    结果加入记忆                   │
  │                  │         │                        │
  │                  └─────────┘                        │
  │                                                     │
  │   ┌──────────┐  ┌──────────┐  ┌──────────┐        │
  │   │  工具注册 │  │  记忆管理 │  │  会话管理 │        │
  │   │  ToolReg │  │  Memory  │  │  Session │        │
  │   └──────────┘  └──────────┘  └──────────┘        │
  └─────────────────────────────────────────────────────┘

================================================================
"""

import json
import time
from datetime import datetime
from typing import Callable, Optional
from dataclasses import dataclass, field
from openai import OpenAI


# ============================================================
# 第一部分：工具系统（Tool System）
# ============================================================
# Agent 的"手和脚"——让 Agent 能与外部世界交互

@dataclass
class Tool:
    """
    工具定义
    
    每个工具包含：
    - name: 工具名称（LLM 通过这个名字来调用）
    - description: 工具描述（LLM 根据这个来决定何时使用）
    - func: 实际执行的函数
    - parameters: 参数的 JSON Schema 定义
    """
    name: str
    description: str
    func: Callable
    parameters: dict

    def execute(self, **kwargs) -> str:
        """执行工具并返回结果"""
        try:
            result = self.func(**kwargs)
            return str(result)
        except Exception as e:
            return f"工具执行错误 [{self.name}]: {e}"

    def to_openai_schema(self) -> dict:
        """转换为 OpenAI Function Calling 格式"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }


class ToolRegistry:
    """
    工具注册中心
    
    职责：
    - 注册和管理所有可用工具
    - 根据名称查找和执行工具
    - 生成工具的 Schema 列表（供 Function Calling 使用）
    """
    
    def __init__(self):
        self._tools: dict[str, Tool] = {}
    
    def register(self, name: str, description: str, func: Callable, parameters: dict):
        """注册一个新工具"""
        tool = Tool(name=name, description=description, func=func, parameters=parameters)
        self._tools[name] = tool
        return self  # 支持链式调用
    
    def execute(self, name: str, arguments: dict) -> str:
        """根据名称执行工具"""
        tool = self._tools.get(name)
        if tool is None:
            available = list(self._tools.keys())
            return f"错误：工具 '{name}' 不存在。可用工具: {available}"
        return tool.execute(**arguments)
    
    def get_schemas(self) -> list[dict]:
        """获取所有工具的 OpenAI Schema"""
        return [tool.to_openai_schema() for tool in self._tools.values()]
    
    def list_tools(self) -> list[str]:
        """列出所有工具名称"""
        return list(self._tools.keys())


# ============================================================
# 第二部分：记忆系统（Memory System）
# ============================================================
# Agent 的"大脑"——存储对话历史和重要信息

class Memory:
    """
    Agent 的记忆系统
    
    三种记忆类型：
    1. 系统记忆（System）：Agent 的身份、规则、能力描述（不变）
    2. 短期记忆（Short-term）：当前对话的消息历史（会话级别）
    3. 长期记忆（Long-term）：跨会话的重要信息（持久化存储）
    
    本实现中：
    - 系统记忆：通过 system_prompt 配置
    - 短期记忆：用列表存储消息历史
    - 长期记忆：用摘要方式实现（简化版）
    """
    
    def __init__(self, system_prompt: str, max_messages: int = 30):
        self.system_prompt = system_prompt
        self.max_messages = max_messages
        self.short_term: list[dict] = []      # 短期记忆
        self.long_term_summaries: list[str] = []  # 长期记忆摘要
        self._turn_count = 0
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           
    def add_message(self, role: str, content: str, **extra):
        """添加一条消息到短期记忆"""
        msg = {"role": role, "content": content, **extra}
        self.short_term.append(msg)
        self._turn_count += 1
        self._manage_capacity()
    
    def add_tool_call_message(self, assistant_message):
        """添加包含工具调用的助手消息"""
        # 将 Pydantic 对象转为 dict，避免后续 .get() 报错
        msg = {
            "role": "assistant",
            "content": assistant_message.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    }
                }
                for tc in assistant_message.tool_calls
            ]
        }
        self.short_term.append(msg)
    
    def add_tool_result(self, tool_call_id: str, content: str):
        """添加工具执行结果"""
        self.short_term.append({
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": content
        })
    
    def get_messages(self) -> list[dict]:
        """获取完整的对话消息列表（用于 API 调用）"""
        messages = [{"role": "system", "content": self._build_system_prompt()}]
        messages.extend(self.short_term)
        return messages
    
    def _build_system_prompt(self) -> str:
        """构建系统提示词（包含长期记忆摘要）"""
        prompt = self.system_prompt
        if self.long_term_summaries:
            summaries = "\n".join(f"- {s}" for s in self.long_term_summaries)
            prompt += f"\n\n[历史对话摘要]\n{summaries}"
        return prompt
    
    def _manage_capacity(self):
        """管理记忆容量：超出限制时将旧消息转为摘要"""
        if len(self.short_term) > self.max_messages:
            # 取出最早的几条消息进行摘要
            old_messages = self.short_term[:6]
            summary = self._summarize_messages(old_messages)
            self.long_term_summaries.append(summary)
            self.short_term = self.short_term[6:]
    
    def _summarize_messages(self, messages: list[dict]) -> str:
        """将消息摘要为一句话（简化版，实际项目可用 LLM 做更好的摘要）"""
        parts = []
        for msg in messages:
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role == "user" and content:
                parts.append(f"用户问: {content[:40]}")
            elif role == "assistant" and content:
                parts.append(f"助手答: {content[:40]}")
        return " | ".join(parts) if parts else "（空对话）"
    
    def clear_short_term(self):
        """清除短期记忆（保留长期记忆）"""
        self.short_term.clear()
        self._turn_count = 0
    
    def clear_all(self):
        """清除所有记忆"""
        self.short_term.clear()
        self.long_term_summaries.clear()
        self._turn_count = 0
    
    @property
    def message_count(self) -> int:
        return len(self.short_term)


# ============================================================
# 第三部分：Agent 核心（将所有组件组合在一起）
# ============================================================

class Agent:
    """
    完整的 Agent 实现
    
    这是整个系统的核心类，它将 LLM、工具、记忆组合在一起，
    通过 Agent Loop（主循环）实现自主决策和任务执行。
    
    Agent Loop 的工作流程：
    1. 接收用户输入
    2. 将输入加入记忆
    3. 调用 LLM 进行推理
    4. 如果 LLM 要调用工具：
       a. 执行工具
       b. 将结果加入记忆
       c. 回到步骤 3
    5. 如果 LLM 给出最终回答：
       a. 将回答加入记忆
       b. 返回给用户
    """
    
    def __init__(
        self,
        name: str,
        system_prompt: str,
        model: str = "gpt-4o-mini",
        max_iterations: int = 10,
        verbose: bool = True,
    ):
        self.name = name
        self.model = model
        self.max_iterations = max_iterations
        self.verbose = verbose
        
        # 初始化组件（使用小米 MiMo 模型）
        self.client = OpenAI(
            api_key="tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu",
            base_url="https://token-plan-cn.xiaomimimo.com/v1",
        )
        self.tools = ToolRegistry()
        self.memory = Memory(system_prompt=system_prompt)
        
        # 统计信息
        self._total_tokens_used = 0
        self._total_tool_calls = 0
    
    # ──────────────────────────────────────────────
    # 工具注册（便捷方法）
    # ──────────────────────────────────────────────
    
    def add_tool(self, name: str, description: str, func: Callable, parameters: dict):
        """添加工具的便捷方法"""
        self.tools.register(name, description, func, parameters)
        if self.verbose:
            print(f"  🔧 注册工具: {name} - {description}")
        return self
    
    # ──────────────────────────────────────────────
    # 核心方法：与 Agent 对话
    # ──────────────────────────────────────────────
    
    def chat(self, user_input: str) -> str:
        """
        与 Agent 对话（单轮）
        
        这是 Agent 的主入口。用户输入一个问题，
        Agent 会自主决定如何使用工具来回答。
        
        Args:
            user_input: 用户输入的文本
            
        Returns:
            Agent 的最终回复
        """
        if self.verbose:
            print(f"\n{'='*60}")
            print(f"👤 [{self.name}] 收到消息: {user_input}")
            print(f"{'='*60}")
        
        # 将用户输入加入记忆
        self.memory.add_message("user", user_input)
        
        # ──────────────────────────────────────────
        # Agent 主循环
        # ──────────────────────────────────────────
        for iteration in range(self.max_iterations):
            if self.verbose:
                print(f"\n  ── 迭代 {iteration + 1} ──")
            
            # 步骤1：调用 LLM
            response = self._call_llm()
            assistant_message = response.choices[0].message
            
            # 统计 token 使用量
            if response.usage:
                self._total_tokens_used += response.usage.total_tokens
            
            # 步骤2：判断 LLM 的响应类型
            
            # 情况A：LLM 要调用工具
            if assistant_message.tool_calls:
                self._handle_tool_calls(assistant_message)
                # 继续循环，让 LLM 处理工具结果
                continue
            
            # 情况B：LLM 给出最终回答
            else:
                final_answer = assistant_message.content or ""
                self.memory.add_message("assistant", final_answer)
                
                if self.verbose:
                    print(f"\n  ✅ 回答: {final_answer}")
                
                return final_answer
        
        # 超过最大迭代次数
        fallback = "抱歉，我在处理这个问题时遇到了困难，请尝试简化您的问题。"
        self.memory.add_message("assistant", fallback)
        if self.verbose:
            print(f"\n  ⚠️ 达到最大迭代次数 ({self.max_iterations})")
        return fallback
    
    def _call_llm(self):
        """调用 LLM API"""
        messages = self.memory.get_messages()
        tools_schemas = self.tools.get_schemas() if self.tools.list_tools() else None
        
        return self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=tools_schemas,
            tool_choice="auto" if tools_schemas else None,
            temperature=0,
        )
    
    def _handle_tool_calls(self, assistant_message):
        """处理 LLM 返回的工具调用请求"""
        # 将助手消息（含工具调用请求）加入记忆
        self.memory.add_tool_call_message(assistant_message)
        
        num_calls = len(assistant_message.tool_calls)
        if self.verbose:
            print(f"  🔧 需要调用 {num_calls} 个工具")
        
        # 逐个执行工具调用
        for i, tool_call in enumerate(assistant_message.tool_calls, 1):
            func_name = tool_call.function.name
            func_args = json.loads(tool_call.function.arguments)
            
            if self.verbose:
                print(f"    [{i}/{num_calls}] 📞 {func_name}({json.dumps(func_args, ensure_ascii=False)})")
            
            # 执行工具
            start = time.time()
            result = self.tools.execute(func_name, func_args)
            elapsed = time.time() - start
            self._total_tool_calls += 1
            
            if self.verbose:
                print(f"    [{i}/{num_calls}] 📊 结果: {result[:100]}{'...' if len(result) > 100 else ''}")
                print(f"    [{i}/{num_calls}] ⏱️ 耗时: {elapsed:.2f}s")
            
            # 将工具结果加入记忆
            self.memory.add_tool_result(tool_call.id, result)
    
    # ──────────────────────────────────────────────
    # 辅助方法
    # ──────────────────────────────────────────────
    
    def reset(self):
        """重置 Agent 的短期记忆"""
        self.memory.clear_short_term()
        if self.verbose:
            print(f"  🔄 [{self.name}] 记忆已重置")
    
    def get_stats(self) -> dict:
        """获取 Agent 的统计信息"""
        return {
            "name": self.name,
            "total_tokens": self._total_tokens_used,
            "total_tool_calls": self._total_tool_calls,
            "current_memory_size": self.memory.message_count,
        }
    
    def print_stats(self):
        """打印统计信息"""
        stats = self.get_stats()
        print(f"\n📊 Agent 统计:")
        print(f"  名称: {stats['name']}")
        print(f"  总 Token 消耗: {stats['total_tokens']}")
        print(f"  总工具调用次数: {stats['total_tool_calls']}")
        print(f"  当前记忆大小: {stats['current_memory_size']} 条消息")


# ============================================================
# 第四部分：创建一个具体的 Agent 实例
# ============================================================

def create_smart_assistant() -> Agent:
    """
    创建一个智能助手 Agent
    
    这个 Agent 具备以下能力：
    1. 天气查询
    2. 数学计算
    3. 待办事项管理
    4. 当前时间查询
    5. 文本翻译（模拟）
    """
    
    agent = Agent(
        name="智能助手",
        system_prompt="""你是一个名叫"小智"的智能助手。

你的性格：友好、专业、简洁。

你的能力：
1. 查询天气信息
2. 进行数学计算
3. 管理待办事项（添加、查看、删除）
4. 查询当前时间
5. 翻译文本

使用规则：
- 当用户的问题需要使用工具时，优先使用工具获取准确信息
- 不要编造数据，用工具获取真实结果
- 回答要简洁友好
- 如果用户的问题不需要工具，直接回答即可""",
        model="mimo-v2.5-pro",
        max_iterations=8,
        verbose=True,
    )
    
    # ──────────────────────────────────────────────
    # 注册工具
    # ──────────────────────────────────────────────
    
    # 工具1：天气查询
    def get_weather(city: str) -> str:
        weather_db = {
            "北京": {"weather": "晴天", "temp": 25, "humidity": "40%", "wind": "北风3级"},
            "上海": {"weather": "多云", "temp": 22, "humidity": "65%", "wind": "东南风2级"},
            "深圳": {"weather": "阵雨", "temp": 28, "humidity": "80%", "wind": "南风4级"},
            "广州": {"weather": "雷阵雨", "temp": 30, "humidity": "85%", "wind": "西南风3级"},
            "成都": {"weather": "阴天", "temp": 20, "humidity": "70%", "wind": "微风"},
            "杭州": {"weather": "晴朗", "temp": 24, "humidity": "55%", "wind": "东风2级"},
        }
        data = weather_db.get(city)
        if data:
            return json.dumps({"status": "success", "city": city, **data}, ensure_ascii=False)
        return json.dumps({"status": "error", "message": f"未找到 {city} 的天气数据"}, ensure_ascii=False)
    
    agent.add_tool(
        name="get_weather",
        description="获取指定城市的当前天气信息，包括天气状况、温度、湿度和风力",
        func=get_weather,
        parameters={
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "城市名称，如 北京、上海、深圳"}
            },
            "required": ["city"]
        }
    )
    
    # 工具2：计算器
    def calculate(expression: str) -> str:
        try:
            result = eval(expression, {"__builtins__": {}}, {})
            return json.dumps({"status": "success", "expression": expression, "result": result}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False)
    
    agent.add_tool(
        name="calculate",
        description="计算数学表达式，支持加减乘除、括号、幂运算等",
        func=calculate,
        parameters={
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "数学表达式，如 '(15+27)*3'"}
            },
            "required": ["expression"]
        }
    )
    
    # 工具3：待办事项管理
    _todos: list[dict] = []
    
    def manage_todo(action: str, item: str = "", index: int = -1) -> str:
        if action == "add":
            _todos.append({"task": item, "done": False, "created": datetime.now().strftime("%H:%M")})
            return json.dumps({"status": "success", "message": f"已添加待办: {item}", "total": len(_todos)}, ensure_ascii=False)
        elif action == "list":
            if not _todos:
                return json.dumps({"status": "success", "message": "待办列表为空", "todos": []}, ensure_ascii=False)
            todo_list = [{"index": i+1, "task": t["task"], "done": t["done"], "created": t["created"]} for i, t in enumerate(_todos)]
            return json.dumps({"status": "success", "todos": todo_list}, ensure_ascii=False)
        elif action == "done":
            if 0 <= index - 1 < len(_todos):
                _todos[index-1]["done"] = True
                return json.dumps({"status": "success", "message": f"已完成: {_todos[index-1]['task']}"}, ensure_ascii=False)
            return json.dumps({"status": "error", "message": f"无效索引: {index}"}, ensure_ascii=False)
        elif action == "delete":
            if 0 <= index - 1 < len(_todos):
                removed = _todos.pop(index-1)
                return json.dumps({"status": "success", "message": f"已删除: {removed['task']}"}, ensure_ascii=False)
            return json.dumps({"status": "error", "message": f"无效索引: {index}"}, ensure_ascii=False)
        elif action == "clear":
            _todos.clear()
            return json.dumps({"status": "success", "message": "待办列表已清空"}, ensure_ascii=False)
        return json.dumps({"status": "error", "message": f"未知操作: {action}"}, ensure_ascii=False)
    
    agent.add_tool(
        name="manage_todo",
        description="管理待办事项。action 可选: add(添加), list(查看), done(标记完成), delete(删除), clear(清空)",
        func=manage_todo,
        parameters={
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "操作类型: add, list, done, delete, clear"},
                "item": {"type": "string", "description": "待办内容（仅 add 时需要）"},
                "index": {"type": "integer", "description": "待办序号（done/delete 时需要，从1开始）"}
            },
            "required": ["action"]
        }
    )
    
    # 工具4：获取当前时间
    def get_current_time() -> str:
        now = datetime.now()
        return json.dumps({
            "status": "success",
            "datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
            "weekday": ["周一","周二","周三","周四","周五","周六","周日"][now.weekday()]
        }, ensure_ascii=False)
    
    agent.add_tool(
        name="get_current_time",
        description="获取当前的日期、时间和星期几",
        func=get_current_time,
        parameters={"type": "object", "properties": {}, "required": []}
    )
    
    # 工具5：文本翻译（模拟）
    def translate(text: str, target_lang: str = "en") -> str:
        translations = {
            ("你好", "en"): "Hello",
            ("hello", "zh"): "你好",
            ("谢谢", "en"): "Thank you",
            ("thank you", "zh"): "谢谢",
            ("早上好", "en"): "Good morning",
            ("good morning", "zh"): "早上好",
        }
        key = (text.lower(), target_lang)
        result = translations.get(key)
        if result:
            return json.dumps({"status": "success", "original": text, "translated": result, "target_lang": target_lang}, ensure_ascii=False)
        return json.dumps({"status": "info", "message": f"模拟翻译: '{text}' → [{target_lang}] (这是模拟结果)"}, ensure_ascii=False)
    
    agent.add_tool(
        name="translate",
        description="将文本翻译为目标语言",
        func=translate,
        parameters={
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "要翻译的文本"},
                "target_lang": {"type": "string", "description": "目标语言代码: zh(中文), en(英文), ja(日文)"}
            },
            "required": ["text"]
        }
    )
    
    return agent


# ============================================================
# 第五部分：交互式运行
# ============================================================

def run_interactive():
    """启动交互式对话模式"""
    print("🤖 正在初始化 Agent...")
    agent = create_smart_assistant()
    
    print(f"\n{'='*60}")
    print(f"  ✅ {agent.name} 已就绪！")
    print(f"  输入 'quit' 退出 | 'reset' 重置记忆 | 'stats' 查看统计")
    print(f"{'='*60}")
    
    while True:
        try:
            user_input = input(f"\n👤 你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 再见！")
            break
        
        if not user_input:
            continue
        
        if user_input.lower() == 'quit':
            print("👋 再见！")
            break
        elif user_input.lower() == 'reset':
            agent.reset()
            continue
        elif user_input.lower() == 'stats':
            agent.print_stats()
            continue
        
        agent.chat(user_input)


# ============================================================
# 第六部分：自动演示
# ============================================================

def run_demo():
    """运行自动演示（不需要用户输入）"""
    print("🤖 正在初始化 Agent...")
    agent = create_smart_assistant()
    print(f"\n✅ {agent.name} 已就绪！开始演示...\n")
    
    # 演示1：简单问答（不需要工具）
    agent.chat("你好，你是谁？")
    
    # 演示2：单工具调用
    agent.chat("北京今天天气怎么样？")
    
    # 演示3：数学计算
    agent.chat("帮我算一下 (125 + 375) * 2 等于多少")
    
    # 演示4：多工具并行调用
    agent.chat("现在几点了？另外帮我查一下上海和深圳的天气")
    
    # 演示5：多轮交互（待办管理）
    agent.chat("帮我添加三个待办事项：学习 Python、写 Agent 代码、看论文")
    agent.chat("查看一下我的待办列表")
    agent.chat("把第一个标记为完成")
    
    # 演示6：需要推理的复合任务
    agent.chat("北京和上海的温差是多少度？")
    
    # 打印统计
    agent.print_stats()


# ============================================================
# 运行入口
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  手写完整 Agent - 学习示例")
    print("=" * 60)
    
    # 选择运行模式：
    # run_demo()        # 自动演示（推荐先看这个）
    # run_interactive() # 交互式对话
    
    # 默认运行演示
    run_demo()


"""
================================================================
📝 学习要点总结

1. Agent 的四大组件：
   ┌─────────────┬──────────────────────────────────────┐
   │ 组件         │ 作用                                  │
   ├─────────────┼──────────────────────────────────────┤
   │ LLM（大脑）  │ 推理、决策、生成回答                    │
   │ Tools（工具） │ 与外部世界交互（查询、计算、操作等）     │
   │ Memory（记忆）│ 存储对话历史、管理上下文                │
   │ Loop（主循环）│ 串联所有组件，实现自主决策              │
   └─────────────┴──────────────────────────────────────┘

2. Agent Loop 的关键：
   - 这是一个 while 循环，直到 LLM 给出最终回答
   - 每次循环：调用 LLM → 判断是否需要工具 → 执行/返回
   - 必须设置最大迭代次数，防止死循环

3. 记忆管理的重要性：
   - 每次调用 LLM 都要带上完整对话历史（成本高）
   - 需要管理记忆容量，超出时做摘要或截断
   - 长期记忆可以让 Agent 跨会话记住重要信息

4. 工具系统的设计：
   - 用 JSON Schema 描述工具，LLM 才能正确使用
   - description 写得好不好直接影响工具选择的准确性
   - 工具执行结果要结构化，方便 LLM 理解

5. 与框架的关系：
   - LangChain 的 Agent 本质上就是这个结构
   - LangGraph 用图来组织 Agent Loop，更灵活
   - 理解了手写版本，用框架就是"换一种写法"而已

================================================================
"""