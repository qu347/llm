"""
第十四阶段：Agent 带界面 -- Streamlit UI

可直接运行的 Streamlit Agent 聊天界面：
  streamlit run 14_agent_with_ui/01_streamlit_ui.py

然后浏览器会自动打开 http://localhost:8501
"""

import os
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

import json
import streamlit as st
from openai import OpenAI

# ============================================================
# 页面配置
# ============================================================

st.set_page_config(
    page_title="AI Agent 助手",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# 侧边栏：配置
# ============================================================

with st.sidebar:
    st.title("⚙️ Agent 配置")
    st.divider()

    # 模型选择
    model = st.selectbox(
        "选择模型",
        ["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo", "gpt-4o"],
        index=0,
    )

    # API 配置
    api_key = st.text_input(
        "API Key",
        type="password",
        value=os.getenv("LLM_API_KEY", ""),
    )
    base_url = st.text_input(
        "API Base URL",
        value=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
    )

    # 温度参数
    temperature = st.slider("Temperature", 0.0, 2.0, 0.7, 0.1)

    # 最大轮次
    max_rounds = st.slider("最大工具调用轮次", 1, 10, 5)

    st.divider()

    # 工具开关
    st.subheader("🔧 工具设置")
    enable_weather = st.checkbox("天气查询", value=True)
    enable_calculator = st.checkbox("计算器", value=True)
    enable_search = st.checkbox("知识检索", value=False)

    st.divider()

    # 清空对话
    if st.button("🗑️ 清空对话", type="secondary", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    # 统计信息
    st.divider()
    st.subheader("📊 统计")
    msg_count = len(st.session_state.get("messages", []))
    st.metric("消息数", msg_count)


# ============================================================
# 主界面
# ============================================================

st.title("🤖 AI Agent 助手")
st.caption("支持工具调用的智能助手 | Function Calling + 多轮对话 + 流式输出")


# ============================================================
# 初始化会话状态
# ============================================================

if "messages" not in st.session_state:
    st.session_state.messages = []


# ============================================================
# 工具定义
# ============================================================

def get_weather(city: str) -> str:
    """模拟天气查询"""
    weather = {
        "北京": "晴天 25°C，湿度 40%",
        "上海": "多云 22°C，湿度 65%",
        "深圳": "阵雨 28°C，湿度 80%",
    }
    return weather.get(city, f"未找到 {city} 的天气数据")


def calculate(expr: str) -> str:
    """安全计算"""
    try:
        # 只允许数学运算
        allowed = set("0123456789+-*/.() ")
        if not all(c in allowed for c in expr):
            return "不支持的表达式"
        result = eval(expr)
        return f"计算结果: {result}"
    except Exception as e:
        return f"计算错误: {e}"


def search_knowledge(query: str) -> str:
    """模拟知识检索"""
    return f"关于「{query}」的检索结果: 这是一条模拟的检索结果，实际使用时可接入向量数据库。"


TOOL_MAP = {
    "get_weather": get_weather,
    "calculate": calculate,
    "search_knowledge": search_knowledge,
}


def get_tools():
    """根据侧边栏开关返回可用工具"""
    tools = []
    if enable_weather:
        tools.append({
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "获取城市的天气信息",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {"type": "string", "description": "城市名称"},
                    },
                    "required": ["city"],
                },
            },
        })
    if enable_calculator:
        tools.append({
            "type": "function",
            "function": {
                "name": "calculate",
                "description": "计算数学表达式",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": "数学表达式",
                        },
                    },
                    "required": ["expression"],
                },
            },
        })
    if enable_search:
        tools.append({
            "type": "function",
            "function": {
                "name": "search_knowledge",
                "description": "从知识库中检索信息",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "检索关键词"},
                    },
                    "required": ["query"],
                },
            },
        })
    return tools


# ============================================================
# Agent 对话函数（流式输出）
# ============================================================

def agent_chat_stream(user_message: str):
    """
    Agent 对话（带工具调用 + 流式输出）

    Yields: 事件字典 {type, content}
    """
    if not api_key:
        yield {"type": "error", "content": "⚠️ 请在侧边栏输入 API Key"}
        return

    client = OpenAI(api_key=api_key, base_url=base_url)
    tools = get_tools()

    # 构建消息列表
    messages = [
        {
            "role": "system",
            "content": (
                "你是一个有用的 AI 助手。"
                "请根据需要使用工具来帮助用户。"
                "回答时使用 Markdown 格式。"
            ),
        },
        *[
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state.messages
        ],
        {"role": "user", "content": user_message},
    ]

    # Agent 循环
    for _ in range(max_rounds):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                tools=tools if tools else None,
                temperature=temperature,
                stream=True,
            )
        except Exception as e:
            yield {"type": "error", "content": f"❌ API 调用失败: {e}"}
            return

        # 收集完整响应
        full_content = ""
        tool_calls_data = {}

        for chunk in response:
            delta = chunk.choices[0].delta

            # 文本内容
            if delta.content:
                full_content += delta.content
                yield {"type": "token", "content": delta.content}

            # 工具调用
            if delta.tool_calls:
                for tc in delta.tool_calls:
                    idx = tc.index
                    if idx not in tool_calls_data:
                        tool_calls_data[idx] = {
                            "id": tc.id or "",
                            "name": tc.function.name or "",
                            "arguments": "",
                        }
                    if tc.function.arguments:
                        tool_calls_data[idx]["arguments"] += tc.function.arguments

        # 如果没有工具调用，结束
        if not tool_calls_data:
            yield {"type": "done", "content": full_content}
            return

        # 执行工具调用
        yield {"type": "token", "content": "\n\n---\n\n"}

        assistant_msg = {"role": "assistant", "content": full_content or None}
        tool_calls_list = []
        tool_results = []

        for idx, tc_data in tool_calls_data.items():
            tool_name = tc_data["name"]
            tool_args = json.loads(tc_data["arguments"]) if tc_data["arguments"] else {}

            # 显示工具调用
            yield {
                "type": "tool_call",
                "content": f"🔧 **调用工具:** `{tool_name}`\n```json\n{json.dumps(tool_args, ensure_ascii=False, indent=2)}\n```\n",
            }

            # 执行工具
            if tool_name in TOOL_MAP:
                result = TOOL_MAP[tool_name](**tool_args)
            else:
                result = f"未知工具: {tool_name}"

            yield {
                "type": "tool_result",
                "content": f"📋 **工具结果:** {result}\n\n",
            }

            tool_calls_list.append({
                "id": tc_data["id"],
                "type": "function",
                "function": {
                    "name": tool_name,
                    "arguments": json.dumps(tool_args, ensure_ascii=False),
                },
            })
            tool_results.append({
                "role": "tool",
                "tool_call_id": tc_data["id"],
                "content": result,
            })

        assistant_msg["tool_calls"] = tool_calls_list
        messages.append(assistant_msg)
        messages.extend(tool_results)

    yield {"type": "done", "content": "⚠️ 达到最大轮次限制"}


# ============================================================
# 显示历史消息
# ============================================================

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


# ============================================================
# 用户输入 + Agent 回复
# ============================================================

if prompt := st.chat_input("请输入你的问题..."):
    # 显示用户消息
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Agent 流式回复
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""

        for event in agent_chat_stream(prompt):
            if event["type"] == "token":
                full_response += event["content"]
                message_placeholder.markdown(full_response + " |")
            elif event["type"] == "tool_call":
                full_response += f"\n\n{event['content']}"
                message_placeholder.markdown(full_response + " |")
            elif event["type"] == "tool_result":
                full_response += event["content"]
                message_placeholder.markdown(full_response + " |")
            elif event["type"] == "error":
                full_response = event["content"]
                message_placeholder.error(full_response)
            elif event["type"] == "done":
                if event["content"] and not full_response:
                    full_response = event["content"]

        # 去掉光标
        message_placeholder.markdown(full_response)

    # 保存助手回复
    st.session_state.messages.append(
        {"role": "assistant", "content": full_response}
    )


# ============================================================
# 页脚
# ============================================================

st.divider()
st.caption(
    "💡 提示: 在侧边栏配置 API Key 和模型，然后开始对话。"
    "支持天气查询、计算器、知识检索等工具。"
)