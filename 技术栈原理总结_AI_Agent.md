# 📚 AI Agent 技术栈原理总结

> 本文档系统梳理 AI Agent 开发中涉及的所有核心技术原理。
> 从最底层的 LLM 调用到最上层的多框架编排，逐层递进。
>
> **核心理念**：框架会变，原理不变。理解原理后，用任何框架都是"换一种写法"。

---

## 目录

1. [LLM 基础原理](#1-llm-基础原理)
2. [Function Calling 原理](#2-function-calling-原理)
3. [ReAct 模式原理](#3-react-模式原理)
4. [Agent 架构原理](#4-agent-架构原理)
5. [记忆系统原理](#5-记忆系统原理)
6. [RAG（检索增强生成）原理](#6-rag检索增强生成原理)
7. [Plan-and-Execute 模式原理](#7-plan-and-execute-模式原理)
8. [多 Agent 协作原理](#8-多-agent-协作原理)
9. [Redis 存储原理](#9-redis-存储原理)
10. [Agent 安全设计原理](#10-agent-安全设计原理)
11. [Agent 评估原理](#11-agent-评估原理)
12. [LangChain 框架原理](#12-langchain-框架原理)
13. [LlamaIndex 框架原理](#13-llamaindex-框架原理)
14. [LangGraph 框架原理](#14-langgraph-框架原理)
15. [框架对比与选型指南](#15-框架对比与选型指南)

---

## 1. LLM 基础原理

### 1.1 什么是 LLM

LLM（Large Language Model，大语言模型）是一个**超大规模的概率语言模型**。它的本质是：

```
给定一段文本（输入），预测下一个最可能的 token（输出）
```

**工作原理**：
- 模型在海量文本数据上训练，学习了语言的统计规律
- 输入一段文字，模型计算每个可能的下一个词的概率分布
- 从中采样出一个词，加入输入，继续预测下一个词
- 如此反复，直到生成完整的回答

### 1.2 Chat Completions API

OpenAI 的 Chat Completions API 是与 LLM 交互的标准接口：

```python
response = client.chat.completions.create(
    model="gpt-4",                    # 选择模型
    messages=[                        # 对话历史（消息列表）
        {"role": "system", "content": "你是一个助手"},    # 系统提示：定义角色
        {"role": "user", "content": "你好"},              # 用户消息
        {"role": "assistant", "content": "你好！"},       # 助手回复（历史）
        {"role": "user", "content": "今天天气怎么样？"},   # 新的用户消息
    ],
    temperature=0.7,                  # 温度参数
    max_tokens=1000,                  # 最大输出长度
)
```

### 1.3 三种消息角色

| 角色 | 作用 | 示例 |
|------|------|------|
| **system** | 定义 AI 的角色、行为规则、能力边界 | "你是一个专业的客服助手，只回答产品相关问题" |
| **user** | 用户的输入 | "我的订单什么时候到？" |
| **assistant** | AI 之前生成的回复（用于多轮对话） | "您的订单预计明天到达" |

**system prompt 的重要性**：
- 它是 Agent 的"灵魂"，决定了 Agent 的行为方式
- 可以定义角色、限制范围、设定输出格式、指定工具使用规则
- Agent 的所有能力都是通过 system prompt + tools 定义的

### 1.4 Temperature 参数

Temperature 控制输出的**随机性**：

```
Temperature = 0.0 → 输出最确定的结果（每次几乎一样）
Temperature = 0.7 → 适度随机（平衡创造性和准确性）
Temperature = 1.0 → 高度随机（更有创造性，但可能不稳定）
Temperature = 2.0 → 非常随机（可能语无伦次）
```

**数学原理**：模型输出一个 logits 向量，通过 softmax 转换为概率：
```
P(token_i) = exp(logit_i / T) / Σ exp(logit_j / T)
```
- T 越小 → 概率分布越集中 → 越确定
- T 越大 → 概率分布越均匀 → 越随机

### 1.5 流式输出（Streaming）

```
普通模式：等待全部生成完毕 → 一次性返回（延迟高）
流式模式：边生成边返回 → 实时显示（体验好）
```

**原理**：服务器使用 SSE（Server-Sent Events）协议，每生成一个 token 就推送一次：

```python
stream = client.chat.completions.create(..., stream=True)
for chunk in stream:
    print(chunk.choices[0].delta.content, end="")  # 逐 token 打印
```

---

## 2. Function Calling 原理

### 2.1 核心问题

LLM 本身只能生成文本，无法执行任何操作（查天气、调 API、读文件等）。Function Calling 就是让 LLM **"决定调用什么工具、传什么参数"**，由你的代码负责**实际执行**。

### 2.2 完整流程

```
步骤 1：定义工具（JSON Schema）
    ↓
步骤 2：用户提问 + 工具定义 → 发给 LLM
    ↓
步骤 3：LLM 分析问题，决定是否需要调用工具
    ↓
   ┌─────────────────────────────────────┐
   │ 不需要工具 → 直接返回文本回答        │
   │ 需要工具   → 返回 tool_calls        │
   └─────────────────────────────────────┘
    ↓ (需要工具)
步骤 4：解析 tool_calls，执行对应函数
    ↓
步骤 5：把工具返回值发回给 LLM
    ↓
步骤 6：LLM 基于工具结果，生成最终回答
```

### 2.3 工具定义（JSON Schema）

每个工具用 JSON Schema 描述其名称、用途、参数：

```python
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",                    # 函数名
            "description": "查询指定城市的天气",       # 功能描述（LLM 靠这个决定何时调用）
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，如北京、上海"
                    }
                },
                "required": ["city"]                  # 必填参数
            }
        }
    }
]
```

**关键点**：`description` 写得越好，LLM 越能准确判断何时调用这个工具。

### 2.4 tool_calls 返回格式

当 LLM 决定调用工具时，返回的不是普通文本，而是结构化的 tool_calls：

```json
{
    "choices": [{
        "message": {
            "content": null,
            "tool_calls": [
                {
                    "id": "call_abc123",
                    "type": "function",
                    "function": {
                        "name": "get_weather",
                        "arguments": "{\"city\": \"北京\"}"
                    }
                }
            ]
        }
    }]
}
```

### 2.5 多工具并行调用

LLM 可以在一次回复中返回**多个 tool_calls**，表示需要同时调用多个工具：

```json
"tool_calls": [
    {"function": {"name": "get_weather", "arguments": "{\"city\": \"北京\"}"}},
    {"function": {"name": "get_weather", "arguments": "{\"city\": \"上海\"}"}}
]
```

**为什么能并行**：因为 LLM 理解了这些调用之间没有依赖关系，可以同时执行。

---

## 3. ReAct 模式原理

### 3.1 核心思想

ReAct = **Re**asoning + **Act**ing（推理 + 行动）

传统 LLM 只能一次性回答，遇到复杂问题容易出错。ReAct 让 LLM 可以**分步思考、逐步行动**：

```
思考（Thought）→ 行动（Action）→ 观察（Observation）→ 思考 → 行动 → ... → 最终回答
```

### 3.2 为什么需要循环

**单次调用的问题**：
```
用户：帮我查北京和上海的天气，然后告诉我温差

单次调用 LLM：
→ LLM 没有天气数据，只能编造答案 ❌
→ 或者只能调用一次工具，无法获取两个城市的天气 ❌
```

**ReAct 循环解决**：
```
第 1 轮：
  思考：需要查两个城市的天气
  行动：调用 get_weather("北京")、get_weather("上海")
  观察：北京 25°C，上海 22°C

第 2 轮：
  思考：两个温度都有了，需要计算温差
  行动：调用 calculate("25 - 22")
  观察：结果是 3

第 3 轮：
  思考：所有信息都有了，可以回答了
  回答：北京 25°C，上海 22°C，温差 3°C
```

### 3.3 ReAct 的数学/逻辑模型

ReAct 本质上是一个**有限状态机**：

```
状态集合 = {思考中, 需要工具, 有工具结果, 可以回答}
初始状态 = 接收用户问题
终止状态 = 生成最终回答

转移规则：
  思考中 → (LLM 决定需要工具) → 需要工具
  需要工具 → (执行工具) → 有工具结果
  有工具结果 → (结果回传 LLM) → 思考中
  思考中 → (LLM 判断信息足够) → 可以回答
```

---

## 4. Agent 架构原理

### 4.1 Agent 的四大组件

```
┌─────────────────────────────────────────┐
│                 Agent                    │
│                                         │
│  ┌─────────┐  ┌─────────┐  ┌────────┐  │
│  │   LLM   │  │  Tools  │  │ Memory │  │
│  │ (大脑)   │  │ (工具)   │  │ (记忆)  │  │
│  └────┬────┘  └────┬────┘  └───┬────┘  │
│       │            │           │        │
│       └────────────┼───────────┘        │
│                    │                    │
│              ┌─────┴─────┐              │
│              │   Loop    │              │
│              │ (主循环)   │              │
│              └───────────┘              │
└─────────────────────────────────────────┘
```

| 组件 | 作用 | 技术实现 |
|------|------|---------|
| **LLM（大脑）** | 理解用户意图、推理决策、生成回答 | OpenAI API、Chat Completions |
| **Tools（工具）** | 执行具体操作（查天气、调 API、读文件） | Function Calling + Python 函数 |
| **Memory（记忆）** | 存储对话历史、长期知识、任务上下文 | 消息列表、Redis、向量数据库 |
| **Loop（主循环）** | 协调 LLM、Tools、Memory 的交互流程 | while 循环 + 状态判断 |

### 4.2 Agent 主循环（Agent Loop）

```python
def agent_loop(user_input):
    # 初始化
    messages = [{"role": "system", "content": system_prompt}]
    messages.append({"role": "user", "content": user_input})
    
    while True:  # 主循环
        # 1. 调用 LLM
        response = call_llm(messages, tools)
        
        # 2. 检查 LLM 是否要调用工具
        if response.tool_calls:
            # 3. 执行工具
            for tool_call in response.tool_calls:
                result = execute_tool(tool_call)
                messages.append(tool_result_message(result))
            # 4. 回到循环顶部，让 LLM 处理工具结果
            continue
        else:
            # 5. LLM 不需要工具，返回最终回答
            return response.content
```

**关键**：这个 `while True` 循环就是 Agent 的核心——它让 LLM 可以反复思考、反复调用工具，直到获得足够信息来回答问题。

---

## 5. 记忆系统原理

### 5.1 三种记忆类型

```
┌──────────────────────────────────────────────────────┐
│                    记忆系统                            │
│                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────┐  │
│  │  短期记忆      │  │  长期记忆      │  │  工作记忆    │  │
│  │  (Short-term) │  │  (Long-term)  │  │ (Working)  │  │
│  │              │  │              │  │            │  │
│  │ 当前会话的     │  │ 跨会话持久化   │  │ 当前任务的   │  │
│  │ 对话历史       │  │ 的知识和偏好   │  │ 临时信息     │  │
│  │              │  │              │  │            │  │
│  │ 会话结束即消失 │  │ 永久保留      │  │ 任务完成即清除│  │
│  └──────────────┘  └──────────────┘  └────────────┘  │
└──────────────────────────────────────────────────────┘
```

| 类比 | 短期记忆 | 长期记忆 | 工作记忆 |
|------|---------|---------|---------|
| 人类 | 今天聊了什么 | 你的名字、生日 | 正在算的数学题 |
| 计算机 | 内存（RAM） | 硬盘（Disk） | CPU 缓存 |

### 5.2 短期记忆实现

短期记忆 = **对话历史消息列表**

```python
messages = [
    {"role": "system", "content": "你是助手"},
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "你好！有什么可以帮你？"},
    {"role": "user", "content": "北京天气怎么样？"},
    # ... 每次对话追加
]
```

**问题**：上下文窗口有长度限制（如 4K、8K、32K、128K tokens），超出后需要压缩。

### 5.3 长期记忆实现

**方案一：摘要压缩**
```
长对话 → LLM 生成摘要 → 用摘要替代早期消息 → 节省 token
```

**方案二：向量检索（RAG）**
```
历史对话 → 分块 → 向量化 → 存入向量数据库
新问题 → 向量化 → 检索最相关的历史片段 → 注入上下文
```

**方案三：键值存储**
```python
# Redis 存储用户偏好
redis.set("user:123:preference:language", "中文")
redis.get("user:123:preference:language")  # → "中文"
```

### 5.4 工作记忆实现

工作记忆 = 当前任务的中间状态

```python
working_memory = {
    "task": "比较北京和上海天气",
    "partial_results": {
        "北京": "晴天，25°C",
        "上海": "多云，22°C"
    },
    "remaining_steps": ["计算温差"],
    "status": "进行中"
}
```

---

## 6. RAG（检索增强生成）原理

### 6.1 核心问题

LLM 的知识有两个局限：
1. **知识截止**：训练数据有时间截止点，不知道最新信息
2. **幻觉**：面对不知道的问题，可能编造答案

RAG 的解决方案：**先检索相关文档，再让 LLM 基于检索结果回答**。

### 6.2 完整流程

```
┌─────────────────── 离线阶段（Indexing）───────────────────┐
│                                                          │
│  原始文档 → 文档分块(Chunking) → 向量化(Embedding) → 向量数据库 │
│  (PDF/网页/...)  (切小段)        (转为数字向量)       (存储)   │
│                                                          │
└──────────────────────────────────────────────────────────┘

┌─────────────────── 在线阶段（Retrieval + Generation）─────┐
│                                                          │
│  用户问题 → 向量化 → 在向量数据库中搜索最相似的文档块          │
│                        ↓                                 │
│              检索到相关文档块                               │
│                        ↓                                 │
│         拼接 Prompt: "根据以下信息回答：{文档块} 问题：{问题}" │
│                        ↓                                 │
│              LLM 基于文档内容生成回答                        │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

### 6.3 文档分块（Chunking）

为什么要分块？
- 文档太长，无法一次性放入上下文窗口
- 需要精确匹配问题和相关段落

**分块策略**：

| 策略 | 原理 | 适用场景 |
|------|------|---------|
| 固定大小分块 | 每 N 个字符切一刀 | 通用文本 |
| 按句子/段落分块 | 在句子边界切分 | 文章、报告 |
| 重叠分块 | 相邻块有重叠部分 | 需要上下文连贯的场景 |

**关键参数**：
```python
chunk_size = 500      # 每块的字符数
chunk_overlap = 50    # 相邻块重叠的字符数
```

- chunk_size 太大 → 检索不精确（包含了太多无关信息）
- chunk_size 太小 → 丢失上下文（每块信息不完整）
- chunk_overlap → 确保切分边界处的信息不丢失

### 6.4 向量化（Embedding）

向量化 = 把文本转换为**数字向量**（一组浮点数），使得可以用数学方法计算"语义相似度"。

```
"今天天气怎么样？" → [0.12, -0.34, 0.56, ..., 0.78]  (1536 维向量)
"今天气候如何？"   → [0.11, -0.33, 0.57, ..., 0.77]  (非常相似！)
"帮我订个披萨"     → [0.89, 0.12, -0.45, ..., 0.23]  (完全不同)
```

**原理**：Embedding 模型（如 OpenAI text-embedding-ada-002）在海量文本上训练，学会了把语义相近的文本映射到向量空间中相近的位置。

### 6.5 语义检索（余弦相似度）

```
cosine_similarity(A, B) = (A · B) / (|A| × |B|)
```

- 值为 1 → 完全相同方向 → 语义完全一致
- 值为 0 → 正交 → 无关
- 值为 -1 → 完全相反 → 语义相反

```python
# 简化示例
query_vec = embed("北京天气怎么样？")
doc_vecs = [embed("北京今天晴天25°C"), embed("上海明天有雨"), ...]

# 计算相似度
similarities = [cosine_similarity(query_vec, v) for v in doc_vecs]
top_k = sorted(enumerate(similarities), key=lambda x: x[1], reverse=True)[:3]
# → 最相关的 3 个文档块
```

### 6.6 为什么 RAG 有效

```
没有 RAG：
  问题 → LLM（靠训练知识回答）→ 可能过时或编造 ❌

有 RAG：
  问题 → 检索相关文档 → LLM（基于文档回答）→ 有据可依 ✅
```

---

## 7. Plan-and-Execute 模式原理

### 7.1 与 ReAct 的对比

```
ReAct（边想边做）：
  思考 → 行动 → 观察 → 思考 → 行动 → 观察 → ...
  特点：每一步都重新思考下一步做什么
  优点：灵活，可以应对意外情况
  缺点：可能迷失方向，忘记最终目标

Plan-and-Execute（先想后做）：
  规划阶段：制定完整计划 [步骤1, 步骤2, 步骤3, ...]
  执行阶段：按计划逐步执行
  特点：先有全局规划，再逐步执行
  优点：目标明确，步骤清晰
  缺点：计划可能需要调整
```

### 7.2 架构设计

```
┌──────────┐
│  Planner │ ← 用 LLM 生成完整计划
└────┬─────┘
     │ 计划：[步骤1, 步骤2, 步骤3]
     ↓
┌──────────┐     ┌──────────┐
│ Executor │ ──→ │ Re-planner│ ← 执行完每步后，检查是否需要调整计划
└──────────┘     └──────────┘
```

### 7.3 适用场景

| 场景 | 推荐模式 |
|------|---------|
| 简单的单步查询 | 直接 LLM 调用 |
| 需要调用 1-2 个工具 | ReAct |
| 复杂的多步骤任务 | Plan-and-Execute ⭐ |
| 需要保持全局目标 | Plan-and-Execute ⭐ |

---

## 8. 多 Agent 协作原理

### 8.1 为什么需要多 Agent

单个 Agent 的局限：
- 一个 system prompt 难以覆盖所有能力
- 工具太多时，LLM 选择工具的准确率下降
- 复杂任务需要不同的"专家"角色

### 8.2 协作模式

**模式一：主从模式（Orchestrator-Worker）**
```
┌──────────────┐
│ Orchestrator │ ← 任务分配者
└──────┬───────┘
       │ 分配任务
  ┌────┼────┬────────┐
  ↓    ↓    ↓        ↓
┌──┐ ┌──┐ ┌──┐   ┌──────┐
│W1│ │W2│ │W3│   │Worker│
└──┘ └──┘ └──┘   └──────┘
  │    │    │
  └────┼────┘
       ↓ 汇总结果
  ┌──────────┐
  │  结果汇总  │
  └──────────┘
```

**模式二：管道模式（Pipeline）**
```
Agent A → Agent B → Agent C → 最终结果
(分析)    (处理)    (输出)
```

**模式三：辩论模式（Debate）**
```
Agent A ←→ Agent B ←→ Agent C
  各自给出观点，互相质疑，最终达成共识
```

---

## 9. Redis 存储原理

### 9.1 为什么用 Redis

| 需求 | 方案 |
|------|------|
| 会话内记忆 | Python 列表（内存） |
| 跨会话持久化 | Redis / 数据库 |
| 高速读写 | Redis（内存数据库，微秒级响应） |
| 并发安全 | Redis 原子操作 |

### 9.2 Redis 在 Agent 中的应用

```python
import redis
r = redis.Redis(host='localhost', port=6379, db=0)

# 1. 存储对话历史
r.rpush("session:abc:messages", json.dumps(message))   # 追加消息
messages = r.lrange("session:abc:messages", 0, -1)      # 获取全部消息

# 2. 存储用户偏好（长期记忆）
r.set("user:123:language", "中文")
r.expire("user:123:language", 86400 * 30)               # 30 天过期

# 3. 存储 Agent 状态
r.hset("agent:state", mapping={
    "current_task": "查询天气",
    "step": "2",
    "partial_result": "北京 25°C"
})
```

### 9.3 核心数据结构

| 结构 | 用途 | 命令 |
|------|------|------|
| **String** | 简单键值存储 | `SET` / `GET` |
| **List** | 对话历史（有序列表） | `RPUSH` / `LRANGE` |
| **Hash** | Agent 状态（对象） | `HSET` / `HGET` |
| **Set** | 去重存储 | `SADD` / `SMEMBERS` |
| **Sorted Set** | 排序数据 | `ZADD` / `ZRANGE` |

---

## 10. Agent 安全设计原理

### 10.1 为什么要安全设计

Agent 有能力执行代码、调用 API、操作文件——如果 LLM 被诱导执行恶意操作，后果严重。

### 10.2 安全机制

**1. 白名单机制**
```python
ALLOWED_DOMAINS = ["api.weather.com", "api.example.com"]

def safe_http_request(url):
    domain = urlparse(url).netloc
    if domain not in ALLOWED_DOMAINS:
        raise SecurityError(f"域名 {domain} 不在白名单中")
    return requests.get(url)
```

**2. 路径穿越防护**
```python
import os

SAFE_DIR = "/data/agent_files/"

def safe_file_read(filepath):
    # 规范化路径，防止 ../../../etc/passwd
    real_path = os.path.realpath(filepath)
    if not real_path.startswith(SAFE_DIR):
        raise SecurityError("路径穿越攻击！")
    return open(real_path).read()
```

**3. 超时控制**
```python
import subprocess

def safe_command(cmd, timeout=10):
    result = subprocess.run(
        cmd, shell=True, capture_output=True,
        timeout=timeout,  # 防止命令卡死
        cwd=SAFE_DIR       # 限制工作目录
    )
    return result.stdout[:10000]  # 限制输出大小，防止内存溢出
```

---

## 11. Agent 评估原理

### 11.1 为什么需要评估

Agent 有随机性（LLM + Temperature），相同输入可能得到不同输出。需要量化评估来：
- 验证 Agent 是否正常工作
- 比较不同版本的 Agent
- 发现问题并改进

### 11.2 四种评估方法

**方法一：关键词匹配**
```python
def keyword_eval(answer, expected_keywords):
    """检查回答中是否包含期望的关键词"""
    hits = sum(1 for kw in expected_keywords if kw in answer)
    return hits / len(expected_keywords)
```
- 优点：简单快速，无成本
- 缺点：只能检查表面，无法理解语义

**方法二：LLM-as-Judge**
```python
def llm_judge(question, answer, reference):
    """用另一个 LLM 来评判回答质量"""
    prompt = f"""
    问题：{question}
    参考答案：{reference}
    实际回答：{answer}
    
    请评判回答质量（1-10分），并说明理由。
    """
    score = call_judge_llm(prompt)
    return score
```
- 优点：最准确，能理解语义
- 缺点：有 API 调用成本，评判 LLM 本身也可能有偏差

**方法三：工具使用检查**
```python
def tool_usage_eval(expected_tools, actual_tools):
    """检查工具调用是否正确"""
    precision = len(expected & actual) / len(actual) if actual else 0
    recall = len(expected & actual) / len(expected) if expected else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0
    return {"precision": precision, "recall": recall, "f1": f1}
```

**方法四：一致性测试**
```python
def consistency_eval(question, n_runs=5):
    """同一个问题问多次，检查回答是否一致"""
    answers = [agent.run(question) for _ in range(n_runs)]
    # 计算回答之间的相似度
    return similarity_score(answers)
```

---

## 12. LangChain 框架原理

### 12.1 LangChain 是什么

LangChain 是一个**组件库**，把 Agent 开发中常用的功能封装成可复用的模块：

```
手写 Agent: 200+ 行代码
用 LangChain: 20 行代码（调用现成组件）
```

### 12.2 核心组件

```
┌─────────────────────────────────────────────────────┐
│                    LangChain                         │
│                                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐          │
│  │  Models  │  │  Prompts │  │  Chains  │          │
│  │ (模型)    │  │ (提示词)  │  │ (链条)    │          │
│  └──────────┘  └──────────┘  └──────────┘          │
│                                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐          │
│  │  Agents  │  │  Memory  │  │  Tools   │          │
│  │ (智能体)  │  │ (记忆)    │  │ (工具)    │          │
│  └──────────┘  └──────────┘  └──────────┘          │
│                                                     │
│  ┌──────────────────────────────────────┐           │
│  │  LCEL (LangChain Expression Language)│           │
│  │  管道符：prompt | llm | parser        │           │
│  └──────────────────────────────────────┘           │
└─────────────────────────────────────────────────────┘
```

### 12.3 LCEL（管道符语法）

LCEL 是 LangChain 的链式调用语法，用 `|` 连接组件：

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

prompt = ChatPromptTemplate.from_template("解释 {concept} 的原理")
llm = ChatOpenAI(model="gpt-4")

# LCEL 管道符
chain = prompt | llm

# 调用
result = chain.invoke({"concept": "量子计算"})
```

**原理**：`|` 运算符把前一个组件的输出作为后一个组件的输入，形成数据流水线。

### 12.4 AgentExecutor

LangChain 的 Agent 执行器，自动实现了 ReAct 循环：

```python
from langchain.agents import AgentExecutor, create_tool_calling_agent

agent = create_tool_calling_agent(llm, tools, prompt)
executor = AgentExecutor(agent=agent, tools=tools)

# 自动处理：LLM → 工具调用 → 结果回传 → 再次调用 LLM → ...
result = executor.invoke({"input": "北京天气怎么样？"})
```

**本质**：AgentExecutor 就是前面手写的 `agent_loop` 的封装版。

### 12.5 LangChain RAG Pipeline

```python
from langchain_community.document_loaders import TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain.chains import RetrievalQA

# 1. 加载文档
loader = TextLoader("data.txt")
docs = loader.load()

# 2. 分块
splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
chunks = splitter.split_documents(docs)

# 3. 向量化 + 存储
vectorstore = Chroma.from_documents(chunks, OpenAIEmbeddings())

# 4. 创建检索链
qa_chain = RetrievalQA.from_chain_type(llm=llm, retriever=vectorstore.as_retriever())

# 5. 提问
answer = qa_chain.invoke({"query": "什么是 Agent？"})
```

---

## 13. LlamaIndex 框架原理

### 13.1 LlamaIndex 是什么

LlamaIndex 是一个**专注于 RAG 的框架**，比 LangChain 更简洁、更强大：

```
LangChain 做 RAG：需要自己组装多个组件
LlamaIndex 做 RAG：几行代码搞定（内置了最佳实践）
```

### 13.2 核心架构

```
Document → Node → Index → Query Engine → 回答
  (文档)   (节点)  (索引)   (查询引擎)

Document: 原始文档（PDF、网页、文本等）
Node:     文档被分块后的单元（类似 LangChain 的 Chunk）
Index:    数据结构，用于高效检索（向量索引、树索引等）
Query Engine: 接收问题，检索 Node，调用 LLM 生成回答
```

### 13.3 多种索引类型

| 索引类型 | 原理 | 适用场景 |
|---------|------|---------|
| **Vector Index** | 文本向量化，余弦相似度检索 | 最常用，语义搜索 |
| **Summary Index** | 对每个 Node 生成摘要，遍历摘要 | 需要全局理解 |
| **Tree Index** | 从叶节点（原文）逐层生成父节点（摘要） | 需要层次化理解 |
| **Keyword Index** | 关键词倒排索引 | 精确关键词匹配 |

### 13.4 LlamaIndex vs LangChain 做 RAG

```python
# LlamaIndex：5 行代码
from llama_index.core import VectorStoreIndex, SimpleDirectoryReader
documents = SimpleDirectoryReader("data").load_data()
index = VectorStoreIndex.from_documents(documents)
query_engine = index.as_query_engine()
answer = query_engine.query("什么是 Agent？")

# LangChain：15+ 行代码（需要手动组装 loader、splitter、embedding、vectorstore、chain）
```

---

## 14. LangGraph 框架原理

### 14.1 核心问题：Chain 的局限

LangChain 的 Chain 是**线性**的：A → B → C，不支持循环。

但 Agent 的核心模式（ReAct）需要**循环**：思考 → 行动 → 观察 → 思考 → ...

LangGraph 用**图结构**解决了这个问题。

### 14.2 核心概念

```
StateGraph = State + Nodes + Edges

State（状态）: TypedDict 定义的共享数据结构（类似全局变量）
Node（节点）: 处理数据的 Python 函数
Edge（边）: 节点之间的连接（数据流向）
条件边: 根据运行时状态决定下一步走哪个节点
```

### 14.3 图的执行模型

```python
# 定义状态
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

# 定义节点
def agent_node(state: AgentState) -> dict:
    response = llm.invoke(state["messages"])
    return {"messages": [response]}

# 定义条件路由
def should_continue(state: AgentState) -> str:
    if state["messages"][-1].tool_calls:
        return "tools"    # 有工具调用 → 走 tools 节点
    return END            # 没有 → 结束

# 组装图
graph = StateGraph(AgentState)
graph.add_node("agent", agent_node)
graph.add_node("tools", ToolNode(tools))
graph.set_entry_point("agent")
graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
graph.add_edge("tools", "agent")  # Tools → Agent（形成循环！）

app = graph.compile()
result = app.invoke({"messages": [HumanMessage(content="...")]})
```

### 14.4 循环是怎么实现的

```
LangGraph 的图执行引擎：

1. 从 entry_point 开始执行
2. 执行当前节点的函数
3. 检查当前节点是否有条件边
   - 有条件边 → 调用路由函数，根据返回值决定下一个节点
   - 无条件边 → 直接走到下一个节点
4. 如果下一个节点是 END → 停止
5. 否则 → 回到步骤 2，执行下一个节点

循环 = 条件边（Agent→Tools）+ 普通边（Tools→Agent）
```

### 14.5 LangGraph 进阶特性

**Checkpointer（持久化）**：
```python
from langgraph.checkpoint.memory import MemorySaver

checkpointer = MemorySaver()
app = graph.compile(checkpointer=checkpointer)

config = {"configurable": {"thread_id": "user-123"}}
result = app.invoke(input_data, config)
# 状态自动保存，下次可以用同一个 thread_id 恢复
```

**Human-in-the-Loop（人机协作）**：
```python
app = graph.compile(
    checkpointer=checkpointer,
    interrupt_before=["tools"],  # 在执行工具前暂停
)

# 人类审核后继续
app.invoke(None, config)
```

---

## 15. 框架对比与选型指南

### 15.1 三大框架定位

```
LangChain  = 组件库（提供 LLM、Prompt、Tool、Memory 等可复用组件）
LlamaIndex = RAG 专家（专注于文档索引和检索）
LangGraph  = 编排层（用图结构组装组件，支持循环和条件分支）
```

### 15.2 选型决策树

```
你的需求是什么？
│
├── 简单的 LLM 调用（Prompt → LLM → 输出）
│   └── 直接用 OpenAI API（不需要框架）
│
├── 需要 RAG（文档检索 + 生成）
│   ├── 简单 RAG → LlamaIndex ⭐（5 行代码）
│   └── RAG + Agent → LangChain + LlamaIndex 混合
│
├── 需要 Agent（工具调用 + 循环）
│   ├── 简单 Agent（1-2 个工具）→ LangChain AgentExecutor
│   └── 复杂 Agent（循环、条件、多步骤）→ LangGraph ⭐
│
└── 需要多 Agent 协作
    └── LangGraph ⭐（图结构天然支持）
```

### 15.3 详细对比表

| 能力 | LangChain | LlamaIndex | LangGraph |
|------|-----------|------------|-----------|
| LLM 调用 | ✅ | ✅ | ✅（依赖 LangChain） |
| Prompt 管理 | ✅ 丰富 | ✅ 基础 | ✅（依赖 LangChain） |
| Tool/Function Calling | ✅ | ⚠️ 有限 | ✅ |
| RAG | ✅ 需组装 | ✅ 最强 ⭐ | ✅（依赖 LangChain） |
| Agent（循环） | ⚠️ AgentExecutor | ❌ | ✅ StateGraph ⭐ |
| 状态管理 | ⚠️ 手动 | ❌ | ✅ 内置 State ⭐ |
| 条件分支 | ❌ 困难 | ❌ | ✅ 条件边 ⭐ |
| 持久化/恢复 | ❌ | ❌ | ✅ Checkpointer ⭐ |
| 人机协作 | ❌ | ❌ | ✅ interrupt ⭐ |
| 多 Agent | ⚠️ 基础 | ❌ | ✅ 图结构 ⭐ |
| 学习曲线 | 中等 | 简单 | 中等 |

### 15.4 一句话总结

> **先理解原理（手写 Agent），再用框架。**
> **简单任务用 LangChain，RAG 用 LlamaIndex，复杂编排用 LangGraph。**
> **三者互补，不是竞争关系。**

---

## 附录：技术栈全景图

```
┌─────────────────────────────────────────────────────────────┐
│                    AI Agent 技术栈全景                        │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐    │
│  │ 应用层：Agent 产品（客服、助手、自动化工具）            │    │
│  └─────────────────────────┬───────────────────────────┘    │
│                            │                                │
│  ┌─────────────────────────┴───────────────────────────┐    │
│  │ 编排层：LangGraph（图结构编排、循环、条件、持久化）     │    │
│  └─────────────────────────┬───────────────────────────┘    │
│                            │                                │
│  ┌────────────┬────────────┴──────────┬──────────────┐      │
│  │            │                       │              │      │
│  │ LangChain  │    LlamaIndex         │   评估体系    │      │
│  │ (Agent/    │    (RAG/              │  (LLM-as-    │      │
│  │  Chain/    │     Index/            │   Judge/     │      │
│  │  Tool)     │     Query Engine)     │   F1/一致性)  │      │
│  │            │                       │              │      │
│  └─────┬──────┴───────────┬───────────┴──────┬───────┘      │
│        │                  │                  │              │
│  ┌─────┴──────────────────┴──────────────────┴───────┐      │
│  │ 基础层：OpenAI API / Function Calling / Embedding  │      │
│  └─────────────────────────┬─────────────────────────┘      │
│                            │                                │
│  ┌─────────────────────────┴─────────────────────────┐      │
│  │ 存储层：Redis（状态持久化）/ 向量数据库（语义检索）    │      │
│  └───────────────────────────────────────────────────┘      │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

*生成时间：2026-05-19*
*基于 AI Agent 从零到一学习路线（11 个阶段）整理*