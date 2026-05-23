"""
===============================================================
✅ 参考答案：手写「学习助手 Agent」
===============================================================

本文件是 02_practice_agent.py 的完整参考答案。
所有 TODO 部分已补全，可以直接运行。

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
        ✅ 任务1答案：执行工具并返回结果
        """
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
    """工具注册中心"""

    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, name: str, description: str, func: Callable, parameters: dict):
        """注册一个新工具"""
        tool = Tool(name=name, description=description, func=func, parameters=parameters)
        self._tools[name] = tool
        return self

    def execute(self, name: str, arguments: dict) -> str:
        """
        ✅ 任务2a答案：根据名称查找并执行工具
        """
        tool = self._tools.get(name)
        if tool is None:
            available = list(self._tools.keys())
            return f"错误：工具 '{name}' 不存在。可用工具: {available}"
        return tool.execute(**arguments)

    def get_schemas(self) -> list[dict]:
        """
        ✅ 任务2b答案：获取所有工具的 OpenAI Schema 列表
        """
        return [tool.to_openai_schema() for tool in self._tools.values()]

    def list_tools(self) -> list[str]:
        """列出所有工具名称"""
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
        ✅ 任务3a答案：添加一条消息到短期记忆
        """
        msg = {"role": role, "content": content, **extra}
        self.short_term.append(msg)

    def add_tool_call_message(self, assistant_message):
        """添加包含工具调用的助手消息"""
        self.short_term.append(assistant_message)

    def add_tool_result(self, tool_call_id: str, content: str):
        """添加工具执行结果"""
        self.short_term.append({
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": content
        })

    def get_messages(self) -> list[dict]:
        """
        ✅ 任务3b答案：获取完整的对话消息列表
        """
        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(self.short_term)
        return messages

    def clear_short_term(self):
        """清除短期记忆"""
        self.short_term.clear()

    @property
    def message_count(self) -> int:
        return len(self.short_term)


# ============================================================
# 第三部分：Agent 核心
# ============================================================

class Agent:
    """完整的 Agent 实现"""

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
        """添加工具"""
        self.tools.register(name, description, func, parameters)
        if self.verbose:
            print(f"  🔧 注册工具: {name} - {description}")
        return self

    def chat(self, user_input: str) -> str:
        """
        ✅ 任务4答案：实现 Agent 主循环
        """
        if self.verbose:
            print(f"\n{'='*60}")
            print(f"👤 [{self.name}] 收到消息: {user_input}")
            print(f"{'='*60}")

        # 将用户输入加入记忆
        self.memory.add_message("user", user_input)

        # Agent 主循环
        for iteration in range(self.max_iterations):
            if self.verbose:
                print(f"\n  ── 迭代 {iteration + 1} ──")

            # 步骤1：调用 LLM
            response = self._call_llm()
            assistant_message = response.choices[0].message

            # 步骤2：判断 LLM 的响应类型

            # 情况A：LLM 要调用工具
            if assistant_message.tool_calls:
                self._handle_tool_calls(assistant_message)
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
        """
        ✅ 任务5答案：处理 LLM 返回的工具调用请求
        """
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
            result = self.tools.execute(func_name, func_args)
            self._total_tool_calls += 1

            if self.verbose:
                print(f"    [{i}/{num_calls}] 📊 结果: {result[:100]}{'...' if len(result) > 100 else ''}")

            # 将工具结果加入记忆
            self.memory.add_tool_result(tool_call.id, result)

    def reset(self):
        """重置记忆"""
        self.memory.clear_short_term()
        if self.verbose:
            print(f"  🔄 [{self.name}] 记忆已重置")

    def get_stats(self) -> dict:
        """获取统计信息"""
        return {
            "name": self.name,
            "total_tool_calls": self._total_tool_calls,
            "current_memory_size": self.memory.message_count,
        }


# ============================================================
# 第四部分：创建学习助手 Agent
# ============================================================

def create_study_assistant() -> Agent:
    """创建一个学习助手 Agent"""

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

    # 工具1：编程知识查询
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

    # 工具2：计算器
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

    # 工具3：学习笔记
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

    # 工具4：获取当前时间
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
    """运行演示"""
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
    print("  ✅ 参考答案：手写学习助手 Agent")
    print("=" * 60)

    run_demo()


"""
===============================================================
📝 答案解析 - 每个任务的关键点

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ 任务1：Tool.execute()
   关键点：
   - 用 self.func(**kwargs) 调用实际函数
   - 用 try/except 包裹，防止工具崩溃导致 Agent 挂掉
   - 返回 str(result)，确保返回类型一致

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ 任务2a：ToolRegistry.execute()
   关键点：
   - 先用 self._tools.get(name) 查找工具
   - 找不到时返回友好的错误信息（列出可用工具）
   - 找到后调用 tool.execute(**arguments)

✅ 任务2b：ToolRegistry.get_schemas()
   关键点：
   - 列表推导式：[tool.to_openai_schema() for tool in self._tools.values()]
   - 这个 Schema 列表会传给 LLM 的 tools 参数

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ 任务3a：Memory.add_message()
   关键点：
   - 构造消息字典，支持 **extra 传入额外字段
   - 这样可以兼容 tool_call_id 等特殊字段

✅ 任务3b：Memory.get_messages()
   关键点：
   - 第一条必须是 system 消息
   - 然后拼接 short_term 中的所有消息
   - 这个列表就是每次调用 LLM 时的完整上下文

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ 任务4：Agent.chat() — Agent 主循环
   关键点：
   - 这是整个 Agent 的核心！理解这个就理解了 Agent
   - 循环结构：调用 LLM → 判断响应 → 执行工具/返回答案
   - tool_calls 存在 → 执行工具 → continue（继续循环）
   - tool_calls 不存在 → 这就是最终回答 → return
   - 必须有最大迭代次数限制，防止死循环

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ 任务5：Agent._handle_tool_calls()
   关键点：
   - 先把 assistant_message（含 tool_calls）加入记忆
   - 遍历每个 tool_call，逐个执行
   - 用 json.loads 解析参数（LLM 返回的是 JSON 字符串）
   - 结果用 add_tool_result 加入记忆（带 tool_call_id）

===============================================================
"""