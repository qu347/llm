"""
===============================================================
🏋️ 练习：手写一个「学习助手 Agent」
===============================================================

🎯 练习目标：
  根据 01_complete_agent.py 的代码，补全下面的 Agent 实现。
  你需要完成以下 5 个关键部分：

  ✏️ 任务1：补全 Tool 类的 execute 方法
  ✏️ 任务2：补全 ToolRegistry 的 execute 和 get_schemas 方法
  ✏️ 任务3：补全 Memory 类的 add_message 和 get_messages 方法
  ✏️ 任务4：补全 Agent 类的 chat 方法（Agent 主循环）
  ✏️ 任务5：补全 _handle_tool_calls 方法

  提示：
  - 参考 01_complete_agent.py 中的实现
  - 每个任务都有 TODO 标记和提示
  - 完成后运行 python 03_handwritten_agent/02_practice_agent.py 测试

===============================================================
"""

import json
import time
from datetime import datetime
from typing import Callable
from dataclasses import dataclass
from openai import OpenAI


# ============================================================
# 第一部分：工具系统
# ============================================================

@dataclass
class Tool:
    """工具定义"""
    name: str
    description: str
    func: Callable
    parameters: dict

    def execute(self, **kwargs) -> str:
        """
        ✏️ 任务1：执行工具并返回结果
        
        提示：
        - 调用 self.func(**kwargs) 执行实际函数
        - 用 try/except 捕获异常
        - 返回字符串类型的结果
        """
        # ──────────────────────────────────────────────
        # 📝 你的原始代码：
        # ──────────────────────────────────────────────
        # try:
        #     result=self.func(**kwargs)
        #     return result
        # except Exception as e :
        #     return f"程序出错  {self.name}:{e}"
        # # TODO: 在这里补全代码
        # pass
        #
        # ✅ 分析：你的代码逻辑是正确的！
        #    唯一的小问题是 pass 在 return 之后永远不会执行（无害但多余）
        #    建议用 str() 确保返回值是字符串类型
        # ──────────────────────────────────────────────

        try:
            result = self.func(**kwargs)
            return str(result)  # 确保返回字符串
        except Exception as e:
            return f"工具执行错误 [{self.name}]: {e}"

    def to_openai_schema(self) -> dict:
        """转换为 OpenAI Function Calling 格式（已提供）"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }


class ToolRegistry:
    """工具注册中心"""

    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, name: str, description: str, func: Callable, parameters: dict):
        """注册一个新工具（已提供）"""
        tool = Tool(name=name, description=description, func=func, parameters=parameters)
        self._tools[name] = tool
        return self

    def execute(self, name: str, arguments: dict) -> str:
        """
        ✏️ 任务2a：根据名称查找并执行工具
        
        提示：
        - 从 self._tools 中查找工具
        - 如果工具不存在，返回错误信息
        - 如果存在，调用 tool.execute(**arguments)
        """
        # ──────────────────────────────────────────────
        # 📝 你的原始代码：
        # ──────────────────────────────────────────────
        # tool=self._tools.get(name)
        # if tool is None:
        #     return f"出错"
        # return tool.execute(**arguments)
        # pass
        #
        # ✅ 分析：逻辑正确！
        #    建议改进：错误信息应该更详细，告诉用户哪个工具不存在
        #    另外 pass 在 return 后面永远不会执行（多余）
        # ──────────────────────────────────────────────

        tool = self._tools.get(name)
        if tool is None:
            available = list(self._tools.keys())
            return f"错误：工具 '{name}' 不存在。可用工具: {available}"
        return tool.execute(**arguments)

    def get_schemas(self) -> list[dict]:
        """
        ✏️ 任务2b：获取所有工具的 OpenAI Schema 列表
        
        提示：
        - 遍历 self._tools 中的所有工具
        - 对每个工具调用 to_openai_schema()
        - 返回列表
        """
        # ──────────────────────────────────────────────
        # 📝 你的原始代码：
        # ──────────────────────────────────────────────
        # return [Tool.to_openai_schema for tool in self._tools.values()]
        #
        # ❌ Bug 分析（2个错误）：
        #
        # 错误1: Tool 大写了！
        #   - Tool（大写）= 类本身（蓝图）
        #   - tool（小写）= 类的实例（具体的工具对象）
        #   - 你要调用的是每个实例的方法，不是类的方法
        #
        # 错误2: to_openai_schema 后面少了 ()
        #   - tool.to_openai_schema  → 只是拿到方法本身（不调用）
        #   - tool.to_openai_schema() → 调用方法，拿到返回值
        #
        # 类比理解：
        #   Tool.to_openai_schema   = "厨师的菜谱"（只是个东西，没有执行）
        #   tool.to_openai_schema() = "让厨师按菜谱做菜"（执行了，拿到结果）
        # ──────────────────────────────────────────────

        return [tool.to_openai_schema() for tool in self._tools.values()]

    def list_tools(self) -> list[str]:
        """列出所有工具名称（已提供）"""
        return list(self._tools.keys())


# ============================================================
# 第二部分：记忆系统
# ============================================================

class Memory:
    """Agent 的记忆系统"""

    def __init__(self, system_prompt: str, max_messages: int = 30):
        self.system_prompt = system_prompt
        self.max_messages = max_messages
        self.short_term: list[dict] = []

    def add_message(self, role: str, content: str, **extra):
        """
        ✏️ 任务3a：添加一条消息到短期记忆
        
        提示：
        - 构造一个消息字典 {"role": role, "content": content, **extra}
        - 添加到 self.short_term 列表
        """
        # ──────────────────────────────────────────────
        # 📝 你的原始代码：
        # ──────────────────────────────────────────────
        # msg={"role": role, "content": content, **extra}
        # self.short_term.append(msg)
        # pass
        #
        # ✅ 分析：完全正确！
        #    **extra 的作用：允许传入额外字段，比如 tool_call_id
        #    例如：add_message("tool", "结果", tool_call_id="call_123")
        #    会生成：{"role": "tool", "content": "结果", "tool_call_id": "call_123"}
        # ──────────────────────────────────────────────

        msg = {"role": role, "content": content, **extra}
        self.short_term.append(msg)

    def add_tool_call_message(self, assistant_message):
        """
        添加包含工具调用的助手消息（已提供）
        
        ⚠️ 重要：必须把 Pydantic 对象转为 dict！
        原因：assistant_message 是 OpenAI 返回的 ChatCompletionMessage 对象，
              它是 Pydantic 模型，没有 .get() 方法。
              后续 _summarize_messages 会调用 msg.get("role")，
              如果不转为 dict 就会报 AttributeError。
        """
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
        """添加工具执行结果（已提供）"""
        self.short_term.append({
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": content
        })

    def get_messages(self) -> list[dict]:
        """
        ✏️ 任务3b：获取完整的对话消息列表
        
        提示：
        - 第一条消息是 system 消息：{"role": "system", "content": self.system_prompt}
        - 然后加上 self.short_term 中的所有消息
        - 返回完整列表
        """
        # ──────────────────────────────────────────────
        # 📝 你的原始代码：
        # ──────────────────────────────────────────────
        # message=[{"role": "system", "content": self.system_prompt}]
        # message.extend(self.short_term)
        # return message
        # pass
        #
        # ✅ 分析：完全正确！
        #    extend() 把 short_term 列表中的所有消息追加到 message 中
        #    最终返回的格式：
        #    [
        #      {"role": "system", "content": "你是一个助手..."},  ← 系统提示
        #      {"role": "user", "content": "你好"},               ← 用户消息
        #      {"role": "assistant", "content": "你好！"},        ← 助手回复
        #      ...
        #    ]
        # ──────────────────────────────────────────────

        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(self.short_term)
        return messages

    def clear_short_term(self):
        """清除短期记忆（已提供）"""
        self.short_term.clear()

    @property
    def message_count(self) -> int:
        return len(self.short_term)


# ============================================================
# 第三部分：Agent 核心
# ============================================================

class Agent:
    """
    完整的 Agent 实现
    
    你需要补全 chat 方法和 _handle_tool_calls 方法，
    实现 Agent 的核心循环。
    """

    def __init__(
        self,
        name: str,
        system_prompt: str,
        model: str = "mimo-v2.5-pro",
        max_iterations: int = 10,
        verbose: bool = True,
    ):
        self.name = name
        self.model = model
        self.max_iterations = max_iterations
        self.verbose = verbose

        self.client = OpenAI(
            api_key="tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu",
            base_url="https://token-plan-cn.xiaomimimo.com/v1",
        )
        self.tools = ToolRegistry()
        self.memory = Memory(system_prompt=system_prompt)
        self._total_tool_calls = 0

    def add_tool(self, name: str, description: str, func: Callable, parameters: dict):
        """添加工具（已提供）"""
        self.tools.register(name, description, func, parameters)
        if self.verbose:
            print(f"  🔧 注册工具: {name} - {description}")
        return self

    def chat(self, user_input: str) -> str:
        """
        ✏️ 任务4：实现 Agent 主循环
        
        这是 Agent 的核心方法！你需要实现以下流程：
        
        1. 打印用户输入（如果 verbose 为 True）
        2. 将用户输入加入记忆（self.memory.add_message）
        3. 开始循环（最多 self.max_iterations 次）：
           a. 调用 LLM（self._call_llm()）
           b. 获取 assistant_message
           c. 如果 assistant_message.tool_calls 存在：
              → 调用 self._handle_tool_calls(assistant_message)
              → continue 继续循环
           d. 否则（最终回答）：
              → 获取 final_answer = assistant_message.content
              → 将回答加入记忆
              → 打印回答（如果 verbose）
              → return final_answer
        4. 如果循环结束还没返回，返回兜底消息
        
        提示：
        - 参考 01_complete_agent.py 第 294-353 行
        """
        # ──────────────────────────────────────────────
        # 📝 你的原始代码：
        # ──────────────────────────────────────────────
        # if self.verbose:
        #     self.memory.add_message("user",user_input)
        # for iteraction in range (self.max_iterations):
        #     if self.verbose:
        #         res=self._call_llm()
        #         assistant_message= res.choices[0].message
        #     if assistant_message.tool_calls:
        #         self._handle_tool_calls(assistant_message)
        #         continue
        #     else: 
        #         final_answer = assistant_message.content
        #         self.memory.add_message("assions",final_answer)
        #         return final_answer
        # else:
        #     fallback = "抱歉，我在处理这个问题时遇到了困难，请尝试简化您的问题。"
        #     self.memory.add_message("assions",fallback)
        #     return fallback    
        #
        # ❌ Bug 分析（5个错误）：
        #
        # 错误1: add_message 放在了 if self.verbose 里面
        #   if self.verbose:
        #       self.memory.add_message("user", user_input)  ← 只有 verbose=True 才存消息！
        #   正确做法：存记忆是核心逻辑，不应该受 verbose 控制
        #   verbose 只控制"是否打印调试信息"，不控制"是否执行核心逻辑"
        #
        # 错误2: _call_llm() 也放在了 if self.verbose 里面
        #   if self.verbose:
        #       res = self._call_llm()  ← 只有 verbose=True 才调用 LLM！
        #   正确做法：调用 LLM 是核心逻辑，必须无条件执行
        #
        # 错误3: role 写成了 "assions"
        #   self.memory.add_message("assions", final_answer)  ← 拼写错误！
        #   正确应该是 "assistant"
        #   OpenAI API 要求 role 必须是 "system"/"user"/"assistant"/"tool" 之一
        #
        # 错误4: for...else 的理解
        #   for ... in range():
        #       ...
        #   else:  ← 这个 else 是 for 循环的 else，不是 if 的 else！
        #   Python 中 for...else 的含义：
        #   - 如果 for 循环正常结束（没有 break）→ 执行 else
        #   - 如果 for 循环被 break 中断 → 不执行 else
        #   你这里没有 break，所以 else 总会执行，但逻辑上容易混淆
        #
        # 错误5: assistant_message.content 可能为 None
        #   当 LLM 调用工具时，content 通常是 None
        #   应该用 assistant_message.content or "" 来兜底
        #
        # 🔑 核心教训：
        #   verbose（调试开关）只控制 print 语句
        #   核心逻辑（存记忆、调LLM）必须无条件执行！
        # ──────────────────────────────────────────────

        if self.verbose:
            print(f"\n{'='*60}")
            print(f"👤 [{self.name}] 收到消息: {user_input}")
            print(f"{'='*60}")

        # 核心逻辑：无条件执行，不受 verbose 控制
        self.memory.add_message("user", user_input)

        for iteration in range(self.max_iterations):
            if self.verbose:
                print(f"\n  ── 迭代 {iteration + 1} ──")

            # 核心逻辑：无条件调用 LLM
            res = self._call_llm()
            assistant_message = res.choices[0].message

            if assistant_message.tool_calls:
                self._handle_tool_calls(assistant_message)
                continue
            else:
                final_answer = assistant_message.content or ""
                self.memory.add_message("assistant", final_answer)
                if self.verbose:
                    print(f"\n  ✅ 回答: {final_answer}")
                return final_answer

        # 循环结束还没返回 → 兜底消息
        fallback = "抱歉，我在处理这个问题时遇到了困难，请尝试简化您的问题。"
        self.memory.add_message("assistant", fallback)
        return fallback

    def _call_llm(self):
        """调用 LLM API（已提供）"""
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
        """
        ✏️ 任务5：处理 LLM 返回的工具调用请求
        
        提示：
        1. 将 assistant_message 加入记忆（self.memory.add_tool_call_message）
        2. 遍历 assistant_message.tool_calls
        3. 对每个 tool_call：
           a. 获取函数名：tool_call.function.name
           b. 获取参数：json.loads(tool_call.function.arguments)
           c. 执行工具：self.tools.execute(func_name, func_args)
           d. 将结果加入记忆：self.memory.add_tool_result(tool_call.id, result)
           e. 如果 verbose，打印调用信息和结果
        4. self._total_tool_calls += 1
        
        提示：
        - 参考 01_complete_agent.py 第 368-396 行
        """
        # ──────────────────────────────────────────────
        # 📝 你的原始代码：
        # ──────────────────────────────────────────────
        # self.memory.add_tool_call_message(assistant_message)
        # mun=len(assistant_message.tool_calls)
        # if self.verbose:
        #     print (f"需要调用[num]个工具")
        # for i, tool_calls in enumerate(assistant_message.tool_calls,1):
        #     fun_name=tool_calls.function.name
        #     fun_arg=json.loads(tool_calls.function.arguments) 
        # if self.verbose:
        #     result=self.tools.execute(fun_name,fun_arg)
        #     self._total_tool_calls += 1
        #     self.memory.add_tool_call_message(tool_calls.id,result)
        #
        # ❌ Bug 分析（4个错误）：
        #
        # 错误1: for 循环的缩进问题（最严重的 bug！）
        #   for i, tool_calls in enumerate(...):
        #       fun_name = tool_calls.function.name      ← 在循环内 ✅
        #       fun_arg = json.loads(...)                  ← 在循环内 ✅
        #   if self.verbose:                               ← 在循环外 ❌
        #       result = self.tools.execute(fun_name, fun_arg)  ← 只执行最后一个工具！
        #
        #   Python 用缩进表示代码块！
        #   for 循环体内的代码（缩进4格）会重复执行
        #   for 循环外的代码（缩进0格）只执行一次
        #
        #   你的代码等价于：
        #   for i, tool_calls in enumerate(...):
        #       fun_name = ...   # 每次循环都更新
        #       fun_arg = ...    # 每次循环都更新
        #   # 循环结束后，fun_name 和 fun_arg 只保留最后一组值
        #   result = self.tools.execute(fun_name, fun_arg)  # 只执行了最后一个工具！
        #
        #   如果 LLM 请求调用 3 个工具，你只执行了第 3 个，前 2 个被跳过了！
        #
        # 错误2: f-string 中的变量名写错
        #   print(f"需要调用[num]个工具")  ← [num] 不会被替换！
        #   应该用花括号：print(f"需要调用 {num_calls} 个工具")
        #   f-string 中用 {} 才是变量插值，[] 不是
        #
        # 错误3: 调用了错误的方法
        #   self.memory.add_tool_call_message(tool_calls.id, result)
        #   应该是 add_tool_result，不是 add_tool_call_message
        #   - add_tool_call_message: 存储"助手要调用工具"的消息
        #   - add_tool_result: 存储"工具执行结果"的消息
        #   这两个是不同的！
        #
        # 错误4: 变量名不一致
        #   mun = len(...)  ← 存到了 mun
        #   print(f"...[num]...")  ← 用了 num（而且没用 {}）
        #   应该统一用 num_calls
        #
        # 🔑 核心教训：
        #   Python 的缩进 = 代码块的边界！
        #   在 for 循环内执行 vs 在 for 循环外执行，效果完全不同：
        #
        #   for x in list:
        #       do_something(x)   ← 对每个元素都执行
        #   do_something(x)       ← 只对最后一个元素执行
        # ──────────────────────────────────────────────

        # 正确实现：
        self.memory.add_tool_call_message(assistant_message)
        num_calls = len(assistant_message.tool_calls)
        if self.verbose:
            print(f"  🔧 需要调用 {num_calls} 个工具")

        for i, tool_call in enumerate(assistant_message.tool_calls, 1):
            # ↓ 以下所有代码都在 for 循环内部（缩进4格）
            # ↓ 所以每个工具都会被执行
            func_name = tool_call.function.name
            func_args = json.loads(tool_call.function.arguments)

            if self.verbose:
                print(f"    [{i}/{num_calls}] 📞 {func_name}({json.dumps(func_args, ensure_ascii=False)})")

            result = self.tools.execute(func_name, func_args)
            self._total_tool_calls += 1

            if self.verbose:
                print(f"    [{i}/{num_calls}] 📊 结果: {result[:100]}{'...' if len(result) > 100 else ''}")

            self.memory.add_tool_result(tool_call.id, result)

    def reset(self):
        """重置记忆（已提供）"""
        self.memory.clear_short_term()
        if self.verbose:
            print(f"  🔄 [{self.name}] 记忆已重置")

    def get_stats(self) -> dict:
        """获取统计信息（已提供）"""
        return {
            "name": self.name,
            "total_tool_calls": self._total_tool_calls,
            "current_memory_size": self.memory.message_count,
        }


# ============================================================
# 第四部分：创建学习助手 Agent（已提供，用于测试你的实现）
# ============================================================

def create_study_assistant() -> Agent:
    """
    创建一个学习助手 Agent
    
    这个 Agent 具备以下能力：
    1. 编程知识查询
    2. 数学计算
    3. 学习计时器
    4. 知识点记录
    """

    agent = Agent(
        name="学习助手",
        system_prompt="""你是一个名叫"小学"的学习助手。

你的性格：耐心、鼓励、善于解释。

你的能力：
1. 查询编程语言和技术的知识
2. 进行数学计算
3. 记录和查看学习笔记
4. 查看当前时间

使用规则：
- 当用户的问题需要使用工具时，优先使用工具获取准确信息
- 不要编造数据，用工具获取真实结果
- 回答要简洁易懂，适合初学者""",
        model="mimo-v2.5-pro",
        max_iterations=8,
        verbose=True,
    )

    # ──────────────────────────────────────────────
    # 工具1：编程知识查询
    # ──────────────────────────────────────────────
    knowledge_db = {
        "python": "Python 是一种高级编程语言，由 Guido van Rossum 于 1991 年创建。以简洁易读的语法著称。",
        "rust": "Rust 是一种系统编程语言，由 Mozilla 研究院开发，2015 年发布 1.0。以内存安全和高性能著称。",
        "javascript": "JavaScript 是一种脚本语言，由 Brendan Eich 于 1995 年在 Netscape 创建。是 Web 开发的核心语言。",
        "agent": "AI Agent（智能体）是能够感知环境、做出决策并采取行动来完成目标的系统。通常基于 LLM。",
        "react": "ReAct 是 2022 年提出的 Agent 设计模式，让 LLM 交替进行推理（Reasoning）和行动（Acting）。",
        "function_calling": "Function Calling 是 OpenAI 在 2023 年推出的能力，让 LLM 能够返回结构化的函数调用请求。",
    }

    def search_knowledge(query: str) -> str:
        query_lower = query.lower()
        results = {}
        for key, value in knowledge_db.items():
            if key in query_lower:
                results[key] = value
        if results:
            return json.dumps({"status": "success", "results": results}, ensure_ascii=False)
        return json.dumps({"status": "not_found", "message": f"未找到关于 '{query}' 的知识"}, ensure_ascii=False)

    agent.add_tool(
        name="search_knowledge",
        description="搜索编程和技术知识库，支持查询编程语言、AI概念等",
        func=search_knowledge,
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词，如 Python、Rust、Agent"}
            },
            "required": ["query"]
        }
    )

    # ──────────────────────────────────────────────
    # 工具2：计算器
    # ──────────────────────────────────────────────
    def calculate(expression: str) -> str:
        try:
            result = eval(expression, {"__builtins__": {}}, {})
            return json.dumps({"status": "success", "expression": expression, "result": result}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False)

    agent.add_tool(
        name="calculate",
        description="计算数学表达式，支持加减乘除、括号等基本运算",
        func=calculate,
        parameters={
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "数学表达式，如 '(15+27)*3'"}
            },
            "required": ["expression"]
        }
    )

    # ──────────────────────────────────────────────
    # 工具3：学习笔记
    # ──────────────────────────────────────────────
    _notes: list[dict] = []

    def manage_notes(action: str, content: str = "", index: int = -1) -> str:
        if action == "add":
            _notes.append({"content": content, "time": datetime.now().strftime("%H:%M")})
            return json.dumps({"status": "success", "message": f"已记录笔记: {content}", "total": len(_notes)}, ensure_ascii=False)
        elif action == "list":
            if not _notes:
                return json.dumps({"status": "success", "message": "暂无学习笔记", "notes": []}, ensure_ascii=False)
            note_list = [{"index": i+1, "content": n["content"], "time": n["time"]} for i, n in enumerate(_notes)]
            return json.dumps({"status": "success", "notes": note_list}, ensure_ascii=False)
        elif action == "delete":
            if 0 <= index - 1 < len(_notes):
                removed = _notes.pop(index-1)
                return json.dumps({"status": "success", "message": f"已删除: {removed['content']}"}, ensure_ascii=False)
            return json.dumps({"status": "error", "message": f"无效索引: {index}"}, ensure_ascii=False)
        elif action == "clear":
            _notes.clear()
            return json.dumps({"status": "success", "message": "笔记已清空"}, ensure_ascii=False)
        return json.dumps({"status": "error", "message": f"未知操作: {action}"}, ensure_ascii=False)

    agent.add_tool(
        name="manage_notes",
        description="管理学习笔记。action 可选: add(添加), list(查看), delete(删除), clear(清空)",
        func=manage_notes,
        parameters={
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "操作类型: add, list, delete, clear"},
                "content": {"type": "string", "description": "笔记内容（仅 add 时需要）"},
                "index": {"type": "integer", "description": "笔记序号（delete 时需要，从1开始）"}
            },
            "required": ["action"]
        }
    )

    # ──────────────────────────────────────────────
    # 工具4：获取当前时间
    # ──────────────────────────────────────────────
    def get_current_time() -> str:
        now = datetime.now()
        return json.dumps({
            "status": "success",
            "datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
            "weekday": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][now.weekday()]
        }, ensure_ascii=False)

    agent.add_tool(
        name="get_current_time",
        description="获取当前的日期、时间和星期几",
        func=get_current_time,
        parameters={"type": "object", "properties": {}, "required": []}
    )

    return agent


# ============================================================
# 第五部分：测试运行
# ============================================================

def run_demo():
    """运行演示（测试你的实现是否正确）"""
    print("🤖 正在初始化学习助手 Agent...")
    agent = create_study_assistant()
    print(f"\n✅ {agent.name} 已就绪！开始测试...\n")

    # 测试1：简单问答（不需要工具）
    agent.chat("你好，你是谁？")

    # 测试2：单工具调用
    agent.chat("Python 是什么？")

    # 测试3：数学计算
    agent.chat("帮我算一下 123 * 456 + 789")

    # 测试4：多工具调用
    agent.chat("现在几点了？帮我记录一下：今天学习了 ReAct 模式")

    # 测试5：复合任务
    agent.chat("Python 和 Rust 哪个更年轻？年轻几岁？")

    # 打印统计
    stats = agent.get_stats()
    print(f"\n📊 Agent 统计:")
    print(f"  名称: {stats['name']}")
    print(f"  总工具调用次数: {stats['total_tool_calls']}")
    print(f"  当前记忆大小: {stats['current_memory_size']} 条消息")


if __name__ == "__main__":
    print("=" * 60)
    print("  🏋️ 练习：手写学习助手 Agent")
    print("=" * 60)
    print()
    print("  请先补全所有 TODO 部分，然后运行此文件测试。")
    print("  参考答案在 02_practice_agent_answer.py")
    print("=" * 60)

    # 取消下面的注释来运行测试：
    run_demo()


"""
================================================================
📝 你的代码 Bug 汇总与分析

┌─────┬──────────────────────┬──────────────────────────────────────────┐
│ 编号 │ 位置                  │ 问题                                     │
├─────┼──────────────────────┼──────────────────────────────────────────┤
│  1  │ get_schemas          │ Tool（大写）应该是 tool（小写）             │
│     │                      │ to_openai_schema 缺少 () 没有调用方法      │
├─────┼──────────────────────┼──────────────────────────────────────────┤
│  2  │ chat                 │ add_message 放在 if verbose 里             │
│     │                      │ → 不打印就不存记忆（核心逻辑丢失）          │
├─────┼──────────────────────┼──────────────────────────────────────────┤
│  3  │ chat                 │ _call_llm() 放在 if verbose 里             │
│     │                      │ → 不打印就不调用 LLM（Agent 无法工作）      │
├─────┼──────────────────────┼──────────────────────────────────────────┤
│  4  │ chat                 │ role 写成 "assions"（拼写错误）             │
│     │                      │ → 应该是 "assistant"                       │
├─────┼──────────────────────┼──────────────────────────────────────────┤
│  5  │ _handle_tool_calls   │ execute 和 add_tool_result 在 for 循环外   │
│     │                      │ → 只执行了最后一个工具（缩进错误！）        │
├─────┼──────────────────────┼──────────────────────────────────────────┤
│  6  │ _handle_tool_calls   │ 调用了 add_tool_call_message               │
│     │                      │ → 应该是 add_tool_result（方法名搞混了）    │
├─────┼──────────────────────┼──────────────────────────────────────────┤
│  7  │ _handle_tool_calls   │ f-string 用了 [num] 而不是 {num_calls}     │
│     │                      │ → 变量不会被替换                           │
└─────┴──────────────────────┴──────────────────────────────────────────┘

🔑 三个最重要的教训：

1. 【缩进决定代码块】
   for 循环内的代码重复执行，循环外的代码只执行一次
   一个缩进错误就能让程序行为完全不同

2. 【verbose 只控制打印】
   verbose = 是否显示调试信息
   核心逻辑（存记忆、调LLM、执行工具）必须无条件执行
   不要把核心逻辑放在 if verbose 里面！

3. 【方法名要准确】
   add_tool_call_message vs add_tool_result 是两个不同的方法
   一个存"我要调用工具"，一个存"工具的执行结果"

================================================================
"""