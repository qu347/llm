"""
================================================================
LangGraph 基础入门：用图结构构建 AI Agent
================================================================

🎯 本教程目标：

理解 LangGraph 的核心概念，学会用图（Graph）构建 AI Agent。

LangGraph 是 LangChain 团队推出的图框架，专门用于构建：
- 有状态的 Agent（Stateful Agent）
- 多步骤工作流（Multi-step Workflow）
- 多 Agent 协作系统（Multi-Agent System）

核心理念：
  LangChain → Chain（线性链）
  LangGraph → Graph（图，支持循环、分支、条件）

================================================================

📐 LangGraph 核心概念：

  ┌──────────────────────────────────────────────────────┐
  │                   LangGraph 核心概念                   │
  │                                                      │
  │  State（状态）: Agent 的共享数据（类似全局变量）         │
  │  Node（节点）: 处理数据的函数                          │
  │  Edge（边）:  节点之间的连接                           │
  │  条件边:     根据条件决定下一步去哪里                    │
  │  StateGraph: 把所有东西组装起来的图                    │
  └──────────────────────────────────────────────────────┘

================================================================

运行前请先安装：
  pip install langgraph langchain langchain-openai -i https://pypi.tuna.tsinghua.edu.cn/simple

"""

import operator
from typing import TypedDict, Annotated, Sequence
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode


# ============================================================
# API 配置
# ============================================================

XIAOMI_API_KEY = "tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu"
XIAOMI_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"
XIAOMI_MODEL = "mimo-v2.5-pro"


def get_llm(thinking: bool = True):
    """创建 LLM 实例"""
    kwargs = {}
    if not thinking:
        kwargs["extra_body"] = {"enable_thinking": False}
    return ChatOpenAI(
        model=XIAOMI_MODEL,
        api_key=XIAOMI_API_KEY,
        base_url=XIAOMI_BASE_URL,
        temperature=0.3,
        **kwargs,
    )


# ============================================================
# 第一部分：StateGraph 基础 —— 最简单的图
# ============================================================

def demo_basic_graph():
    """
    最简单的 LangGraph：两个节点，一条边

    流程：开始 → 节点A（打招呼）→ 节点B（告别）→ 结束
    """
    print("=" * 60)
    print("  1. StateGraph 基础 —— 最简单的图")
    print("=" * 60)

    print("""
  📐 图的结构：

  ┌──────────┐     ┌──────────┐     ┌──────────┐
  │  START   │ ──→ │ 节点A    │ ──→ │ 节点B    │ ──→ END
  │ (开始)    │     │ (打招呼)  │     │ (告别)   │
  └──────────┘     └──────────┘     └──────────┘
    """)

    # --- 步骤1: 定义 State（状态）---
    # State 是所有节点共享的数据结构，类似全局变量
    class SimpleState(TypedDict):
        messages: Annotated[list[str], operator.add]  # 消息列表（追加模式）

    # --- 步骤2: 定义 Node（节点）函数 ---
    # 节点就是普通的 Python 函数，接收 state，返回更新
    def node_a(state: SimpleState) -> dict:
        """节点A：打招呼"""
        print("    🔵 执行节点A：打招呼")
        return {"messages": ["你好！我是节点A 🙋"]}

    def node_b(state: SimpleState) -> dict:
        """节点B：告别"""
        print("    🟢 执行节点B：告别")
        return {"messages": ["再见！我是节点B 👋"]}

    # --- 步骤3: 创建 StateGraph 并组装 ---
    graph = StateGraph(SimpleState)

    # 添加节点
    graph.add_node("node_a", node_a)
    graph.add_node("node_b", node_b)

    # 添加边（定义执行顺序）
    graph.set_entry_point("node_a")        # 入口：从 node_a 开始
    graph.add_edge("node_a", "node_b")     # node_a → node_b
    graph.add_edge("node_b", END)           # node_b → END（结束）

    # --- 步骤4: 编译并运行 ---
    app = graph.compile()

    print("\n  🚀 运行图：")
    result = app.invoke({"messages": ["开始！"]})

    print(f"\n  📋 最终状态（所有消息）：")
    for msg in result["messages"]:
        print(f"    • {msg}")

    print(f"\n  💡 关键概念：")
    print(f"     • State: TypedDict 定义共享数据结构")
    print(f"     • Node: Python 函数，处理数据并返回更新")
    print(f"     • Edge: 定义节点之间的执行顺序")
    print(f"     • Annotated[list, operator.add]: 消息追加模式（不覆盖）")
    print(f"     • END: 图的终止节点")


# ============================================================
# 第二部分：条件边 —— 根据条件分支
# ============================================================

def demo_conditional_edge():
    """
    带条件分支的图：根据 LLM 的回答决定走哪条路

    流程：
    ┌──────────┐     ┌──────────┐     ┌──────────┐
    │  START   │ ──→ │ 分析问题  │ ──→ │ 回答问题  │ ──→ END
    └──────────┘     └──────────┘     └──────────┘
                          │
                          ↓
                     ┌──────────┐
                     │ 说不知道  │ ──→ END
                     └──────────┘
    """
    print("\n" + "=" * 60)
    print("  2. 条件边 —— 根据条件分支")
    print("=" * 60)

    print("""
  📐 条件分支图：

  ┌──────────┐     ┌──────────┐     ┌──────────┐
  │  START   │ ──→ │ 分析问题  │ ──→ │ 回答问题  │ ──→ END
  └──────────┘     └──────────┘     └──────────┘
                        │
                        ↓ (无法回答)
                   ┌──────────┐
                   │ 说不知道  │ ──→ END
                   └──────────┘
    """)

    llm = get_llm()

    # --- 定义 State ---
    class QAState(TypedDict):
        question: str
        can_answer: bool
        answer: str

    # --- 定义节点 ---
    def analyze_question(state: QAState) -> dict:
        """分析问题是否可以回答"""
        print("    🔍 分析问题...")
        question = state["question"]

        # 用 LLM 判断是否能回答
        response = llm.invoke([
            SystemMessage(content="你是一个判断助手。判断以下问题是否与'AI Agent'相关。只回答'是'或'否'。"),
            HumanMessage(content=question),
        ])

        can_answer = "是" in response.content
        print(f"    📊 能否回答: {can_answer}")
        return {"can_answer": can_answer}

    def answer_question(state: QAState) -> dict:
        """回答问题"""
        print("    💬 正在回答...")
        response = llm.invoke([
            SystemMessage(content="你是一个 AI Agent 专家。请简洁回答用户的问题。"),
            HumanMessage(content=state["question"]),
        ])
        return {"answer": response.content}

    def say_dont_know(state: QAState) -> dict:
        """无法回答"""
        print("    🤷 无法回答")
        return {"answer": "抱歉，这个问题超出了我的专业范围。我主要回答 AI Agent 相关的问题。"}

    # --- 条件路由函数 ---
    def route_by_can_answer(state: QAState) -> str:
        """根据 can_answer 决定下一步"""
        if state["can_answer"]:
            return "answer"
        else:
            return "dont_know"

    # --- 组装图 ---
    graph = StateGraph(QAState)

    graph.add_node("analyze", analyze_question)
    graph.add_node("answer", answer_question)
    graph.add_node("dont_know", say_dont_know)

    graph.set_entry_point("analyze")

    # 条件边：根据 analyze 的结果决定下一步
    graph.add_conditional_edges(
        "analyze",                    # 从哪个节点出发
        route_by_can_answer,          # 路由函数
        {
            "answer": "answer",       # 返回 "answer" → 走 answer 节点
            "dont_know": "dont_know", # 返回 "dont_know" → 走 dont_know 节点
        }
    )

    graph.add_edge("answer", END)
    graph.add_edge("dont_know", END)

    app = graph.compile()

    # --- 测试 ---
    print("\n  🚀 测试1：AI Agent 相关问题")
    result1 = app.invoke({"question": "什么是 AI Agent？", "can_answer": False, "answer": ""})
    print(f"  💡 回答: {result1['answer'][:100]}...")

    print("\n  🚀 测试2：非 AI Agent 问题")
    result2 = app.invoke({"question": "今天天气怎么样？", "can_answer": False, "answer": ""})
    print(f"  💡 回答: {result2['answer'][:100]}...")

    print(f"\n  💡 关键概念：")
    print(f"     • add_conditional_edges(): 添加条件分支")
    print(f"     • 路由函数：接收 state，返回下一步的名称")
    print(f"     • 映射表：路由结果 → 节点名称的对应关系")


# ============================================================
# 第三部分：循环图 —— Agent 的核心模式
# ============================================================

def demo_loop_agent():
    """
    带循环的 Agent：思考 → 行动 → 观察 → 循环...

    这是 LangGraph 最强大的能力：
    Chain 只能线性执行，Graph 可以循环！

    ┌──────────┐     ┌──────────┐     ┌──────────┐
    │  START   │ ──→ │  Agent   │ ──→ │  Tools   │ ──→ Agent → ...
    └──────────┘     └──────────┘     └──────────┘
                          │                          ↑
                          ↓                          │
                         END                    (循环直到完成)
    """
    print("\n" + "=" * 60)
    print("  3. 循环图 —— ReAct Agent（LangGraph 的核心能力 ⭐）")
    print("=" * 60)

    print("""
  📐 ReAct Agent 图：

  ┌──────────┐     ┌──────────┐     ┌──────────┐
  │  START   │ ──→ │  Agent   │ ←→ │  Tools   │
  └──────────┘     └──────────┘     └──────────┘
                        │
                        ↓ (没有 tool_calls)
                       END

  Agent 节点：调用 LLM，决定是否使用工具
  Tools 节点：执行工具调用
  条件边：LLM 有 tool_calls → 继续循环；没有 → 结束
    """)

    # --- 定义工具 ---
    @tool
    def get_weather(city: str) -> str:
        """查询指定城市的天气信息"""
        weather_data = {
            "北京": "晴天，25°C，微风",
            "上海": "多云，22°C，东南风",
            "深圳": "小雨，28°C，湿度较高",
        }
        return weather_data.get(city, f"{city}：未知城市，无法查询天气")

    @tool
    def calculate(expression: str) -> str:
        """计算数学表达式"""
        try:
            result = eval(expression)
            return f"计算结果: {expression} = {result}"
        except Exception as e:
            return f"计算错误: {e}"

    tools = [get_weather, calculate]

    # --- 创建带工具的 LLM ---
    # 注意：MiMo 模型的思考模式要求在多轮回传 reasoning_content
    # 在工具调用场景中禁用思考模式以避免此问题
    llm = get_llm(thinking=False).bind_tools(tools)

    # --- 定义 State ---
    class AgentState(TypedDict):
        messages: Annotated[list[BaseMessage], add_messages]

    # --- 定义节点 ---
    def agent_node(state: AgentState) -> dict:
        """Agent 节点：调用 LLM"""
        print("    🧠 Agent 思考中...")
        response = llm.invoke(state["messages"])
        print(f"    📤 LLM 返回: {'调用工具' if response.tool_calls else '直接回答'}")
        if response.tool_calls:
            for tc in response.tool_calls:
                print(f"       🔧 工具: {tc['name']}({tc['args']})")
        return {"messages": [response]}

    # 使用 LangGraph 内置的 ToolNode
    tool_node = ToolNode(tools)

    # --- 条件路由 ---
    def should_continue(state: AgentState) -> str:
        """判断是否继续调用工具"""
        last_message = state["messages"][-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"   # 有工具调用 → 继续
        return END            # 没有 → 结束

    # --- 组装图 ---
    graph = StateGraph(AgentState)

    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)

    graph.set_entry_point("agent")

    # 条件边：Agent 输出有 tool_calls → tools；否则 → END
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    # Tools 执行完 → 回到 Agent（形成循环！）
    graph.add_edge("tools", "agent")

    app = graph.compile()

    # --- 测试 ---
    print("\n  🚀 测试：多步骤任务（需要循环调用工具）")
    print("  ─────────────────────────────────────────")
    result = app.invoke({
        "messages": [
            SystemMessage(content="你是一个有用的助手，可以查询天气和做计算。请用中文回答。"),
            HumanMessage(content="北京和上海的天气分别怎么样？温度差多少度？"),
        ]
    })

    # 打印最终回答
    final_answer = result["messages"][-1].content
    print(f"\n  💡 最终回答: {final_answer}")

    print(f"\n  📋 消息历史（共 {len(result['messages'])} 条）：")
    for i, msg in enumerate(result["messages"]):
        msg_type = type(msg).__name__
        content = msg.content[:80] if msg.content else str(getattr(msg, 'tool_calls', ''))
        print(f"    {i}. [{msg_type}] {content}...")

    print(f"\n  💡 关键概念：")
    print(f"     • 循环是 LangGraph 相比 Chain 的最大优势")
    print(f"     • 条件边 + 普通边 = 循环")
    print(f"     • ToolNode: LangGraph 内置的工具执行节点")
    print(f"     • add_messages: 消息追加注解（内置的 reducer）")


# ============================================================
# 第四部分：LangChain Agent vs LangGraph Agent 对比
# ============================================================

def demo_comparison():
    """LangChain Agent vs LangGraph Agent 对比"""
    print("\n" + "=" * 60)
    print("  4. LangChain Agent vs LangGraph Agent 对比")
    print("=" * 60)

    print("""
  📊 为什么选择 LangGraph？

  ┌─────────────────────┬─────────────────┬─────────────────┐
  │     能力              │  LangChain      │  LangGraph      │
  ├─────────────────────┼─────────────────┼─────────────────┤
  │ 线性流程              │ ✅ Chain         │ ✅ Graph         │
  │ 条件分支              │ ❌ 困难          │ ✅ 条件边         │
  │ 循环执行              │ ❌ 不支持        │ ✅ 核心能力 ⭐    │
  │ 状态管理              │ ⚠️ 手动管理     │ ✅ 内置 State ⭐  │
  │ 持久化/恢复           │ ❌ 需要自己实现   │ ✅ Checkpointer  │
  │ 人机协作              │ ❌ 困难          │ ✅ interrupt ⭐   │
  │ 流式输出              │ ⚠️ 有限支持     │ ✅ 节点级流式     │
  │ 可视化调试            │ ❌              │ ✅ 图可视化       │
  │ 多 Agent 编排         │ ⚠️ 基础         │ ✅ 强大 ⭐        │
  │ 学习曲线              │ 简单             │ 中等             │
  └─────────────────────┴─────────────────┴─────────────────┘

  🎯 选择建议：

  ┌──────────────────────────────────────────────────────────┐
  │  场景                        推荐                        │
  ├──────────────────────────────────────────────────────────┤
  │  简单的 Chain（Prompt→LLM）   LangChain                  │
  │  需要循环的 Agent              LangGraph ⭐               │
  │  需要人机协作                   LangGraph ⭐               │
  │  复杂的多步骤工作流             LangGraph ⭐               │
  │  多 Agent 系统                 LangGraph ⭐               │
  │  简单 RAG                      LangChain / LlamaIndex    │
  └──────────────────────────────────────────────────────────┘

  💡 LangGraph 不是取代 LangChain，而是补充：
     LangChain = 组件库（LLM、Prompt、Tool 等可复用组件）
     LangGraph = 编排层（如何把这些组件组装成复杂的 Agent）
     两者通常一起使用！
    """)


# ============================================================
# 第五部分：LangGraph 进阶特性概览
# ============================================================

def demo_advanced_features():
    """LangGraph 进阶特性"""
    print("\n" + "=" * 60)
    print("  5. LangGraph 进阶特性概览")
    print("=" * 60)

    print("""
  🚀 LangGraph 的进阶特性：

  1. 持久化（Checkpointer）
  ─────────────────────────
  from langgraph.checkpoint.memory import MemorySaver

  checkpointer = MemorySaver()
  app = graph.compile(checkpointer=checkpointer)

  # 运行时指定 thread_id（类似会话ID）
  config = {"configurable": {"thread_id": "user-123"}}
  result = app.invoke(input_data, config)

  # 可以随时恢复之前的对话状态！

  2. 人机协作（Human-in-the-Loop）
  ─────────────────────────────────
  # 在特定节点前暂停，等待人类审核
  app = graph.compile(
      checkpointer=checkpointer,
      interrupt_before=["tools"],  # 在执行工具前暂停
  )

  # 暂停后，人类可以：
  # - 审核工具调用参数
  # - 修改参数
  # - 跳过或取消
  # 然后用 app.invoke(None, config) 继续执行

  3. 流式输出（Streaming）
  ─────────────────────────
  # 逐节点流式输出
  for event in app.stream(input_data, config):
      for node_name, output in event.items():
          print(f"节点 {node_name} 输出: {output}")

  4. 子图（Subgraph）
  ─────────────────────
  # 可以把一个图作为节点嵌入另一个图
  # 实现模块化的多 Agent 系统

  5. 并行执行
  ──────────────
  # 多个独立节点可以并行执行
  # LangGraph 自动处理并行和同步

  📐 多 Agent 系统架构示意：

  ┌──────────┐
  │  Router  │ ← 根据任务类型路由
  └─────┬────┘
        │
   ┌────┼────┬────────┐
   ↓    ↓    ↓        ↓
  ┌──┐ ┌──┐ ┌──┐   ┌──────┐
  │A1│ │A2│ │A3│   │Human │
  └──┘ └──┘ └──┘   └──────┘
   │    │    │
   └────┼────┘
        ↓
  ┌──────────┐
  │ Synthesizer│ ← 汇总结果
  └──────────┘
    """)


# ============================================================
# 运行
# ============================================================

if __name__ == "__main__":
    # 第一部分：最简单的图
    demo_basic_graph()

    # 第二部分：条件边
    demo_conditional_edge()

    # 第三部分：循环 Agent（核心！）
    demo_loop_agent()

    # 第四部分：对比
    demo_comparison()

    # 第五部分：进阶特性
    demo_advanced_features()


"""
================================================================
📝 学习要点总结

1. LangGraph 的核心概念：
   - State（状态）: TypedDict 定义的共享数据结构
   - Node（节点）: 处理数据的 Python 函数
   - Edge（边）: 节点之间的连接
   - 条件边: 根据条件决定下一步
   - StateGraph: 把所有东西组装起来的图

2. LangGraph 的核心优势：
   - 循环执行（Chain 做不到！）
   - 内置状态管理
   - 条件分支
   - 持久化和恢复
   - 人机协作

3. 典型使用场景：
   - ReAct Agent（思考→行动→观察→循环）
   - 多步骤工作流（有分支和循环）
   - 多 Agent 协作系统
   - 需要人机协作的任务

4. 下一步：
   - 用 LangGraph 实现 Plan-and-Execute Agent
   - 用 LangGraph 构建多 Agent 协作系统
   - 学习 Checkpointer 实现持久化
   - 学习 Human-in-the-Loop 实现人机协作

================================================================
"""