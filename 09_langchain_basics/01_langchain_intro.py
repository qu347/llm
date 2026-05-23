"""
================================================================
LangChain 基础入门：用框架简化 Agent 开发
================================================================

🎯 什么是 LangChain？

LangChain 是最流行的 LLM 应用开发框架，它的核心价值：
- 封装了大量重复代码（API 调用、提示词管理、链式调用等）
- 提供统一的接口，方便切换不同的 LLM 提供商
- 内置了 Agent、RAG、Memory 等常用组件
- 拥有庞大的社区和丰富的生态

为什么要学 LangChain？
- 前面我们手写了 Agent 的所有组件，理解了原理
- LangChain 就是把这些组件"标准化、模块化"了
- 学会 LangChain = 用更少的代码实现同样的功能

⚠️ 学习前提：
- 已完成 00-08 阶段的学习（理解原理）
- 本教程将对比"手写方式"和"LangChain 方式"

================================================================

📦 LangChain 的核心组件：

┌─────────────────────────────────────────────────┐
│                  LangChain                       │
│                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────────┐   │
│  │  Models  │  │  Chains  │  │  Agents      │   │
│  │  模型层   │  │  链式调用  │  │  智能体      │   │
│  └──────────┘  └──────────┘  └──────────────┘   │
│                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────────┐   │
│  │  Memory  │  │  Tools   │  │  Retrievers  │   │
│  │  记忆层   │  │  工具层   │  │  检索层       │   │
│  └──────────┘  └──────────┘  └──────────────┘   │
│                                                  │
│  ┌──────────────────────────────────────────┐    │
│  │           Prompts (提示词模板)             │    │
│  └──────────────────────────────────────────┘    │
└─────────────────────────────────────────────────┘

================================================================

运行前请先安装：
  pip install langchain langchain-openai -i https://pypi.tuna.tsinghua.edu.cn/simple
"""

from openai import OpenAI
from langchain_openai import ChatOpenAI
from langchain_openai.chat_models.base import _convert_message_to_dict
from langchain_core.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.tools import tool
from langchain_core.messages import AIMessageChunk
from langchain.agents import create_tool_calling_agent, AgentExecutor


# ============================================================
# Monkey-patch: 让 BaseChatOpenAI._generate 支持 reasoning_content 回传
# ============================================================
# mimo-v2.5-pro 的思考模式需要将前序 AI 消息中的 reasoning_content
# 回传给 API。LangChain 原生不支持。
#
# 问题根源：LangChain 内部将 AIMessage 转换为 API dict 时会丢弃
# additional_kwargs 中的 reasoning_content。而且 _convert_message_to_dict
# 在模块内部通过闭包引用，无法通过简单 monkey-patch 生效。
#
# 解决方案：直接 patch _generate 方法，在调用原始 _generate 之前，
# 手动构建包含 reasoning_content 的 payload 并直接发送请求。
from langchain_core.messages import AIMessage as _AIMessage
from langchain_openai.chat_models.base import _convert_message_to_dict as _orig_convert


def _build_api_message(lc_msg):
    """将 LangChain 消息转换为 API dict，并保留 reasoning_content。"""
    msg_dict = _orig_convert(lc_msg)
    if (isinstance(lc_msg, _AIMessage)
            and "reasoning_content" in lc_msg.additional_kwargs
            and msg_dict.get("role") == "assistant"):
        msg_dict["reasoning_content"] = lc_msg.additional_kwargs["reasoning_content"]
    return msg_dict


# ============================================================
# API 配置（与之前教程保持一致）
# ============================================================

XIAOMI_API_KEY = "tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu"
XIAOMI_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"
XIAOMI_MODEL = "mimo-v2.5-pro"


def get_llm():
    """创建 LLM 实例（复用）"""
    return ChatOpenAI(
        model=XIAOMI_MODEL,
        api_key=XIAOMI_API_KEY,
        base_url=XIAOMI_BASE_URL,
        temperature=0.7,
    )


class MiMoChatOpenAI(ChatOpenAI):
    """
    适配 MiMo-v2.5-pro 思考模式的 ChatOpenAI 封装。

    问题背景：mimo-v2.5-pro 默认开启思考模式，会在 response 中返回 reasoning_content。
    LangChain 的 AgentExecutor 在多轮工具调用时会将 AIMessage 转为 AgentAction 再重建，
    导致 additional_kwargs 中的 reasoning_content 丢失，API 报错。

    解决方案：
    1. 用实例变量 _reasoning_history 保存每轮的 reasoning_content
    2. 在 _generate 中，将丢失的 reasoning_content 重新注入到 assistant 消息中
    3. 直接构建 API payload 发送请求（绕过 LangChain 内部的消息转换）
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 保存每轮 assistant 消息的 reasoning_content（按顺序）
        self._reasoning_history = []

    def _build_payload_and_inject(self, messages, stop=None, **kwargs):
        """
        注入丢失的 reasoning_content，并构建 API payload。
        供 _generate 和 _stream 共用。
        返回 (payload, response)。
        """
        from langchain_core.outputs import ChatGeneration, ChatResult

        # 1. 注入丢失的 reasoning_content
        assistant_idx = 0
        for msg in messages:
            if isinstance(msg, AIMessage) and msg.tool_calls:
                if "reasoning_content" not in msg.additional_kwargs:
                    if assistant_idx < len(self._reasoning_history):
                        msg.additional_kwargs["reasoning_content"] = self._reasoning_history[assistant_idx]
                assistant_idx += 1

        # 2. 将 LangChain 消息转换为 API 格式
        api_messages = [_build_api_message(msg) for msg in messages]

        # 3. 手动构建请求 payload
        payload = {"messages": api_messages}
        if self.model_name:
            payload["model"] = self.model_name
        if self.temperature is not None:
            payload["temperature"] = self.temperature
        if self.max_tokens is not None:
            payload["max_tokens"] = self.max_tokens
        if stop:
            payload["stop"] = stop
        if self.model_kwargs:
            payload.update(self.model_kwargs)
        for key in ("tools", "tool_choice", "response_format"):
            if key in kwargs:
                payload[key] = kwargs[key]

        return payload

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        from langchain_core.outputs import ChatGeneration, ChatResult

        payload = self._build_payload_and_inject(messages, stop=stop, **kwargs)

        # 发送请求
        raw_response = self.client.with_raw_response.create(**payload)
        response = raw_response.parse()

        # 提取 reasoning_content
        reasoning_content = None
        text_content = ""
        if response.choices:
            choice = response.choices[0]
            resp_msg = choice.message
            if hasattr(resp_msg, "reasoning_content") and resp_msg.reasoning_content:
                reasoning_content = resp_msg.reasoning_content
            text_content = resp_msg.content or ""

        if reasoning_content:
            self._reasoning_history.append(reasoning_content)

        # 构建 AIMessage
        message = AIMessage(content=text_content)
        if reasoning_content:
            message.additional_kwargs["reasoning_content"] = reasoning_content

        # 构建 tool_calls（注意：arguments 是 JSON 字符串，需要解析为 dict）
        if response.choices and hasattr(response.choices[0].message, "tool_calls"):
            tool_calls = response.choices[0].message.tool_calls
            if tool_calls:
                import json as _json
                message.tool_calls = [
                    {
                        "name": tc.function.name,
                        "args": _json.loads(tc.function.arguments) if isinstance(tc.function.arguments, str) else tc.function.arguments,
                        "id": tc.id,
                        "type": "tool_call",
                    }
                    for tc in tool_calls
                ]

        generation = ChatGeneration(message=message)
        return ChatResult(generations=[generation])

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        """Override _stream to use our custom payload with reasoning_content injection."""
        from langchain_core.outputs import ChatGenerationChunk, ChatGeneration

        # 使用非流式请求（因为流式模式下 _stream 有自己的 payload 构建，会绕过 _generate）
        result = self._generate(messages, stop=stop, run_manager=run_manager, **kwargs)

        # 将结果包装为单个 chunk yield 出去
        gen = result.generations[0]
        msg = gen.message
        chunk = AIMessageChunk(
            content=msg.content,
            additional_kwargs=msg.additional_kwargs,
        )
        if hasattr(msg, 'tool_calls') and msg.tool_calls:
            chunk.tool_calls = msg.tool_calls
        yield ChatGenerationChunk(message=chunk)


# ============================================================
# 第一部分：LangChain vs 手写 —— 模型调用
# ============================================================

def demo_model_call_comparison():
    """
    对比：手写方式 vs LangChain 方式调用 LLM

    核心区别：
    - 手写：直接用 OpenAI SDK
    - LangChain：用 ChatOpenAI 封装，提供统一接口
    """
    print("=" * 60)
    print("  1. 模型调用对比")
    print("=" * 60)

    # ----- 手写方式（我们之前一直用的） -----
    print("\n📝 手写方式：")
    client = OpenAI(api_key=XIAOMI_API_KEY, base_url=XIAOMI_BASE_URL)
    response = client.chat.completions.create(
        model=XIAOMI_MODEL,
        messages=[{"role": "user", "content": "用一句话解释什么是AI Agent"}],
        temperature=0.7,
    )
    print(f"  回答: {response.choices[0].message.content}")

    # ----- LangChain 方式（真正执行） -----
    print("\n🔧 LangChain 方式：")
    llm = get_llm()
    response = llm.invoke("用一句话解释什么是AI Agent")
    print(f"  回答: {response.content}")

    print("\n  💡 关键区别：")
    print("  1. LangChain 返回的是 AIMessage 对象，不是原始 JSON")
    print(f"     返回类型: {type(response).__name__}")
    print(f"     .content 属性: {response.content[:50]}...")
    print("  2. 切换模型（如换成 GPT-4）只需修改参数，其他代码不变")
    print("  3. LangChain 内置了重试、超时、缓存等机制")


# ============================================================
# 第二部分：Prompt Templates（提示词模板）
# ============================================================

def demo_prompt_templates():
    """
    LangChain 的提示词模板系统

    手写方式：用 f-string 拼接提示词
    LangChain：用 PromptTemplate 类，更规范、可复用
    """
    print("\n" + "=" * 60)
    print("  2. Prompt Templates（提示词模板）")
    print("=" * 60)

    # ----- 手写方式 -----
    print("\n📝 手写方式：")
    topic = "AI Agent"
    prompt = f"请用简单的语言解释什么是{topic}，举一个生活中的例子。"
    print(f"  prompt = f\"请用简单的语言解释什么是{topic}，举一个生活中的例子。\"")
    print(f"  结果: {prompt}")

    # ----- LangChain 方式：简单模板 -----
    print("\n🔧 LangChain 方式1：简单模板")
    prompt_template = ChatPromptTemplate.from_template(
        "请用简单的语言解释什么是{topic}，举一个生活中的例子。"
    )
    messages = prompt_template.invoke({"topic": "AI Agent"})
    print(f"  模板变量: topic = 'AI Agent'")
    print(f"  渲染后的消息: {messages}")

    # ----- LangChain 方式：带系统消息的模板 -----
    print("\n🔧 LangChain 方式2：带系统消息的模板（多轮对话）")
    chat_prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个{role}，用{style}的方式回答问题。"),
        ("user", "{question}"),
    ])
    messages = chat_prompt.invoke({
        "role": "技术专家",
        "style": "通俗易懂",
        "question": "什么是向量数据库？",
    })
    print(f"  系统消息角色: 技术专家")
    print(f"  回答风格: 通俗易懂")
    print(f"  渲染后的消息列表:")
    for msg in messages.messages:
        print(f"    [{msg.type}] {msg.content}")

    # ----- LangChain 方式：Few-shot 模板 -----
    print("\n🔧 LangChain 方式3：Few-shot 示例模板")
    examples = [
        {"input": "高兴", "output": "happy"},
        {"input": "悲伤", "output": "sad"},
    ]
    example_prompt = ChatPromptTemplate.from_messages([
        ("human", "{input}"),
        ("ai", "{output}"),
    ])
    few_shot_prompt = FewShotChatMessagePromptTemplate(
        example_prompt=example_prompt,
        examples=examples,
    )
    final_prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个中英翻译助手。只输出英文翻译结果，不要输出其他内容。"),
        few_shot_prompt,
        ("human", "{input}"),
    ])

    # 先展示渲染后的模板结构
    messages = final_prompt.invoke({"input": "愤怒"})
    print(f"  Few-shot 示例: 高兴→happy, 悲伤→sad")
    print(f"  新输入: 愤怒")
    print(f"  渲染后的消息列表（提示词结构）:")
    for msg in messages.messages:
        print(f"    [{msg.type}] {msg.content}")

    # 用 Chain 实际调用 LLM 获取翻译结果
    print(f"\n  📤 实际调用 LLM 翻译：")
    llm = get_llm()
    parser = StrOutputParser()
    translate_chain = final_prompt | llm | parser
    result = translate_chain.invoke({"input": "愤怒"})
    print(f"  输入: 愤怒")
    print(f"  翻译结果: {result}")

    print("\n  💡 Prompt Template 的好处：")
    print("  1. 变量用 {xxx} 占位，调用时传入，避免拼接错误")
    print("  2. 可以复用同一个模板，传入不同参数")
    print("  3. 支持系统消息、Few-shot 等复杂结构")
    print("  4. Few-shot 示例让模型通过'举一反三'来学习，不需要训练")


# ============================================================
# 第三部分：Chains（链式调用）
# ============================================================

def demo_chains():
    """
    LangChain 的核心概念：Chain（链）

    Chain = 将多个组件串联起来，形成一个处理管道
    例如：Prompt → LLM → 输出解析器
    """
    print("\n" + "=" * 60)
    print("  3. Chains（链式调用）—— LangChain 的核心")
    print("=" * 60)

    print("\n  🔗 Chain 的概念：")
    print("  ┌────────────┐    ┌─────────┐    ┌──────────────┐")
    print("  │   Prompt   │ →  │   LLM   │ →  │ OutputParser │")
    print("  │  提示词模板  │    │  模型    │    │  输出解析器    │")
    print("  └────────────┘    └─────────┘    └──────────────┘")

    # ----- 真实执行 -----
    llm = get_llm()

    # Chain 1：翻译
    print("\n📝 示例1：翻译 Chain")
    translate_prompt = ChatPromptTemplate.from_template(
        "请将以下文本翻译成英文，只输出翻译结果：\n{text}"
    )
    parser = StrOutputParser()
    translate_chain = translate_prompt | llm | parser

    result = translate_chain.invoke({"text": "人工智能正在改变世界"})
    print(f"  输入: 人工智能正在改变世界")
    print(f"  输出: {result}")

    # Chain 2：总结
    print("\n📝 示例2：总结 Chain")
    summarize_prompt = ChatPromptTemplate.from_template(
        "请用一句话总结以下内容：\n{text}"
    )
    summarize_chain = summarize_prompt | llm | parser

    text = """人工智能（AI）是计算机科学的一个分支，致力于创建能够执行通常需要人类智能的任务的系统。
    近年来，随着深度学习和大语言模型的发展，AI 在自然语言处理、计算机视觉、语音识别等领域取得了突破性进展。"""
    result = summarize_chain.invoke({"text": text})
    print(f"  输入: {text[:60]}...")
    print(f"  输出: {result}")

    # Chain 3：多步 Chain（串联）
    print("\n📝 示例3：多步 Chain（先翻译，再总结）")
    full_chain = translate_chain | summarize_chain
    result = full_chain.invoke({"text": "AI Agent 是一种能够感知环境、做出决策并采取行动的智能系统。"})
    print(f"  输入: AI Agent 是一种能够感知环境、做出决策并采取行动的智能系统。")
    print(f"  翻译 → 总结: {result}")

    print("\n  💡 Chain 的好处：")
    print("  1. 代码更简洁，用 | 管道符一目了然")
    print("  2. 每个步骤可复用、可替换")
    print("  3. LangChain 自动处理步骤间的数据传递")


# ============================================================
# 第四部分：Agents（智能体）
# ============================================================

def demo_agents():
    """
    LangChain 的 Agent 系统

    回顾：我们在 03_handwritten_agent 中手写了完整的 Agent
    LangChain 把 Agent 的核心逻辑封装好了，几行代码就能创建
    """
    print("\n" + "=" * 60)
    print("  4. Agents（智能体）—— 用 LangChain 创建 Agent")
    print("=" * 60)

    print("\n  🤖 手写 Agent（约200行） vs LangChain Agent（约20行）")

    # 定义工具（用 @tool 装饰器）
    @tool
    def get_weather(city: str) -> str:
        """获取指定城市的天气信息。输入参数为城市名称，返回该城市的天气情况。"""
        weather_data = {
            "北京": "北京：晴天，25°C，空气质量良好",
            "上海": "上海：多云，22°C，有轻微雾霾",
            "深圳": "深圳：阵雨，28°C，注意带伞",
        }
        return weather_data.get(city, f"{city}：天气数据暂不可用")

    @tool
    def calculate(expression: str) -> str:
        """计算数学表达式。输入参数为数学表达式字符串，返回计算结果。例如：'2 + 3 * 4'"""
        try:
            result = eval(expression)
            return f"计算结果: {expression} = {result}"
        except Exception as e:
            return f"计算错误: {e}"

    try:
        # 创建模型和提示词
        # 注意：mimo-v2.5-pro 默认开启思考模式，会在 response 中返回 reasoning_content。
        # LangChain 的 AgentExecutor 多轮工具调用时不会自动回传 reasoning_content，
        # 导致 API 报错。使用自定义的 MiMoChatOpenAI 自动处理 reasoning_content 的回传。
        llm = MiMoChatOpenAI(
            model=XIAOMI_MODEL,
            api_key=XIAOMI_API_KEY,
            base_url=XIAOMI_BASE_URL,
            temperature=0.7,
        )
        prompt = ChatPromptTemplate.from_messages([
            ("system", "你是一个有用的助手，可以查询天气和进行数学计算。请使用工具来回答问题。"),
            ("user", "{input}"),
            ("placeholder", "{agent_scratchpad}"),
        ])

        # 创建 Agent
        agent = create_tool_calling_agent(llm, [get_weather, calculate], prompt)

        # 创建执行器
        executor = AgentExecutor(
            agent=agent,
            tools=[get_weather, calculate],
            verbose=False,  # 设为 True 可以看到详细执行过程
            max_iterations=5,
        )

        # 测试 1：天气查询
        print("\n📝 测试1：天气查询")
        result = executor.invoke({"input": "北京今天天气怎么样？"})
        print(f"  问题: 北京今天天气怎么样？")
        print(f"  回答: {result['output']}")

        # 测试 2：数学计算
        print("\n📝 测试2：数学计算")
        result = executor.invoke({"input": "请计算 123 * 456 + 789"})
        print(f"  问题: 请计算 123 * 456 + 789")
        print(f"  回答: {result['output']}")

        # 测试 3：多工具组合
        print("\n📝 测试3：多工具组合（天气 + 推理）")
        result = executor.invoke({"input": "深圳今天下雨吗？如果下雨，温度是多少度的立方等于21952？"})
        print(f"  问题: 深圳今天下雨吗？如果下雨，温度是多少度的立方等于21952？")
        print(f"  回答: {result['output']}")

        print("\n  🔑 关键概念：")
        print("  - @tool 装饰器：自动从函数签名和 docstring 生成工具的 JSON Schema")
        print("  - Agent：负责思考和决策（大脑）")
        print("  - AgentExecutor：负责执行循环（自动调用工具、处理结果、判断结束）")
        print("  - agent_scratchpad：Agent 的工作记忆（中间思考过程）")
    except Exception as e:
        print(f"\n⚠️  Agent 部分因 API 错误而跳过: {e}")
        print("  可能原因：您使用的模型（如 DeepSeek R1）支持思考模式，但标准 LangChain 封装不支持传递 reasoning_content。")
        print("  建议：使用不支持思考模式的模型，或者自行扩展 LangChain 的 ChatOpenAI 封装以处理 reasoning_content。")


# ============================================================
# 第五部分：Memory（记忆系统）
# ============================================================

def demo_memory():
    """
    LangChain 的记忆管理

    回顾：我们在 04_memory_and_planning 中手写了记忆系统
    LangChain 提供了多种记忆管理方式
    """
    print("\n" + "=" * 60)
    print("  5. Memory（记忆系统）")
    print("=" * 60)

    llm = get_llm()

    # ----- 方式1：手动管理消息列表（最灵活，推荐） -----
    print("\n🧠 方式1：手动管理消息列表")

    chat_history = []

    # 第一轮对话
    question1 = "你好，我叫小明，我是一个程序员"
    chat_history.append(HumanMessage(content=question1))
    response1 = llm.invoke(chat_history)
    chat_history.append(response1)
    print(f"  用户: {question1}")
    print(f"  AI: {response1.content}")

    # 第二轮对话（AI 能看到历史）
    question2 = "你还记得我的名字和职业吗？"
    chat_history.append(HumanMessage(content=question2))
    response2 = llm.invoke(chat_history)
    chat_history.append(response2)
    print(f"  用户: {question2}")
    print(f"  AI: {response2.content}")

    print(f"\n  📊 当前消息列表长度: {len(chat_history)} 条")

    # ----- 方式2：用 Chain 实现带记忆的对话 -----
    print("\n🧠 方式2：用 Chain + 消息列表实现多轮对话")

    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个友好的助手，名叫小助手。请记住用户告诉你的信息。"),
        ("placeholder", "{chat_history}"),
        ("user", "{input}"),
    ])

    chain = prompt | llm | StrOutputParser()

    history = []
    inputs = [
        "我喜欢吃火锅，特别是麻辣锅底",
        "我最喜欢的运动是篮球",
        "你还记得我喜欢吃什么和什么运动吗？",
    ]

    for inp in inputs:
        result = chain.invoke({"input": inp, "chat_history": history})
        history.append(HumanMessage(content=inp))
        history.append(AIMessage(content=result))
        print(f"  用户: {inp}")
        print(f"  AI: {result}")

    print("\n  💡 记忆管理对比：")
    print("  ┌─────────────────┬──────────────────┬─────────────────┐")
    print("  │     方式         │     优点          │     缺点         │")
    print("  ├─────────────────┼──────────────────┼─────────────────┤")
    print("  │ 手动管理         │ 最灵活，完全可控   │ 代码较多         │")
    print("  │ Chain + history  │ 结合模板，规范     │ 需手动维护列表   │")
    print("  │ Redis 持久化     │ 跨进程、跨会话     │ 需要 Redis 服务  │")
    print("  └─────────────────┴──────────────────┴─────────────────┘")


# ============================================================
# 第六部分：LangChain 生态概览
# ============================================================

def demo_ecosystem():
    """LangChain 生态系统概览"""
    print("\n" + "=" * 60)
    print("  6. LangChain 生态系统概览")
    print("=" * 60)

    print("""
  🌐 LangChain 不只是一个库，而是一个生态系统：

  ┌─────────────────────────────────────────────────────────┐
  │                    LangChain 生态                        │
  │                                                          │
  │  langchain-core        核心抽象和接口（必装）              │
  │  ├── Chat Models       对话模型（OpenAI、本地模型等）       │
  │  ├── Prompts           提示词模板                         │
  │  ├── Output Parsers    输出解析器                         │
  │  └── Runnables         可运行组件（Chain 的基础）           │
  │                                                          │
  │  langchain             认知架构（Agents、Chains）          │
  │  ├── Agents            智能体（ReAct、Tool Calling）       │
  │  ├── Chains            链式调用                           │
  │  └── Retrieval         RAG 相关                          │
  │                                                          │
  │  langchain-community   第三方集成                         │
  │  ├── Vector Stores     向量数据库（Chroma、FAISS等）       │
  │  ├── Document Loaders  文档加载器（PDF、网页等）           │
  │  └── Tools             各种工具集成                       │
  │                                                          │
  │  langchain-openai      OpenAI 专用集成                    │
  │  langchain-anthropic   Anthropic 专用集成                 │
  │  ...                     更多提供商                       │
  │                                                          │
  │  LangGraph ⭐          图状态机（复杂 Agent 工作流）       │
  │  LangSmith             可观测性和调试平台                  │
  │  LangServe             部署为 API 服务                   │
  └─────────────────────────────────────────────────────────┘
    """)

    print("  📦 安装建议：")
    print("  基础安装：  pip install langchain langchain-openai")
    print("  RAG 相关：  pip install langchain-community chromadb")
    print("  完整安装：  pip install langchain langchain-openai langchain-community chromadb")
    print("  LangGraph： pip install langgraph")


# ============================================================
# 第七部分：手写 vs LangChain 总结
# ============================================================

def demo_summary():
    """总结对比"""
    print("\n" + "=" * 60)
    print("  7. 手写 vs LangChain 总结")
    print("=" * 60)

    print("""
  📊 功能对比：

  ┌────────────────┬────────────────────┬─────────────────────┐
  │     功能        │    手写方式         │    LangChain 方式    │
  ├────────────────┼────────────────────┼─────────────────────┤
  │ 调用 LLM       │ 直接用 SDK          │ ChatOpenAI 统一接口  │
  │ 提示词管理      │ f-string 拼接       │ PromptTemplate       │
  │ 工具定义        │ 手写 JSON Schema    │ @tool 装饰器         │
  │ Agent 循环      │ while 循环（200行） │ AgentExecutor（20行）│
  │ 记忆管理        │ 手动维护列表        │ 多种内置方案          │
  │ RAG            │ 手写分块+检索       │ 内置完整 RAG 链      │
  │ 切换模型        │ 改很多代码          │ 改一个参数           │
  │ 学习成本        │ 需要理解原理        │ 需要学框架 API       │
  └────────────────┴────────────────────┴─────────────────────┘

  🎯 什么时候用什么？

  ✅ 用 LangChain：
     - 快速原型开发
     - 需要频繁切换模型
     - 需要 RAG、记忆等复杂功能
     - 团队协作（统一的代码风格）

  ✅ 手写方式：
     - 学习原理（就像我们之前做的）
     - 需要极致的性能优化
     - 项目很简单，不需要框架
     - 需要完全控制每个细节

  💡 最佳实践：
     先理解原理（00-08 阶段），再用框架提高效率
     这样遇到问题时，你知道底层发生了什么
    """)


# ============================================================
# 运行
# ============================================================

if __name__ == "__main__":
    demo_model_call_comparison()
    demo_prompt_templates()
    demo_chains()
    demo_agents()
    demo_memory()
    demo_ecosystem()
    demo_summary()


"""
================================================================
📝 学习要点总结

1. LangChain 的核心价值：
   - 统一接口：切换模型只需改参数
   - 模块化：Prompt、LLM、Parser、Tool 可自由组合
   - Chain：用 | 管道符串联组件
   - 生态丰富：大量第三方集成

2. LangChain 的核心组件：
   - Chat Models：对话模型封装
   - Prompts：提示词模板
   - Chains：链式调用
   - Agents：智能体（自动调用工具）
   - Memory：记忆管理
   - Retrievers：文档检索

3. 学习路径：
   - 先学原理（00-08 阶段）✅ 你已经完成了！
   - 学 LangChain 基础（本教程）
   - 学 LangChain RAG（下一教程）
   - 学 LangGraph（复杂工作流）

4. 下一步：
   - 安装 langchain：pip install langchain langchain-openai
   - 运行 02_langchain_rag.py 学习 LangChain 的 RAG 实现
   - 对比手写 RAG（04_memory_and_planning/02_rag_basics.py）

================================================================
"""