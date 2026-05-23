# 🤖 AI Agent 从零到一学习路线

> **目标**：从最基础的 API 调用开始，一步步理解 AI Agent 的核心原理，最终能手写一个完整的 Agent。
> 
> **核心理念**：先理解原理，再用框架。框架会变，原理不变。

---

## 📁 项目结构

```
llm/
├── 00_llm_basics/                    # 🆕 LLM 基础
│   └── 01_api_basics.py              # API 调用基础（OpenAI SDK 入门）
│
├── 01_function_calling/              # 第一阶段：Function Calling
│   ├── 01_basic.py                   # 单个工具调用
│   └── 02_multi_tools_parallel.py    # 多工具并行调用
│
├── 02_react_pattern/                 # 第二阶段：ReAct 模式
│   └── 01_react_agent.py             # ReAct 循环实现
│
├── 03_handwritten_agent/             # 第三阶段：手写 Agent
│   ├── 01_complete_agent.py          # 完整 Agent（带记忆和多工具）
│   └── 02_practice_agent.py          # 练习题（自己实现）
│   └── 02_practice_agent_answer.py   # 练习题参考答案
│
├── 04_memory_and_planning/           # 第四阶段：记忆与规划
│   ├── 01_memory_system.py           # 记忆系统（短期/长期/工作记忆）
│   ├── 02_rag_basics.py              # 🆕 RAG 基础（检索增强生成）
│   └── 03_plan_and_execute.py        # 🆕 Plan-and-Execute 模式
│
├── 05_multi_agent/                   # 第五阶段：多 Agent 协作
│   └── 01_multi_agent_collaboration.py
│
├── 06_redis_and_threading/           # 第六阶段：存储与并发
│   ├── 01_redis_basics.py            # Redis 基础
│   └── 02_threading_basics.py        # 多线程基础
│
├── 07_real_world_tools/              # 🆕 第七阶段：实战工具
│   └── 01_practical_tools.py         # HTTP/文件/命令行工具封装
│
├── 08_agent_evaluation/              # 🆕 第八阶段：Agent 评估
│   └── 01_eval_basics.py             # 评估方法（LLM-as-Judge 等）
│
├── 09_langchain_basics/              # 🆕 第九阶段：LangChain 框架
│   ├── 01_langchain_intro.py         # LangChain 基础入门（核心组件对比）
│   └── 02_langchain_rag.py           # LangChain RAG 实现
│
├── 10_llamaindex_basics/             # 🆕 第十阶段：LlamaIndex 框架
│   ├── 01_llamaindex_intro.py        # LlamaIndex 基础入门（核心概念）
│   └── 02_llamaindex_rag.py          # LlamaIndex RAG 实现
│
├── 11_langgraph_basics/              # 🆕 第十一阶段：LangGraph 框架
│   └── 01_langgraph_intro.py         # LangGraph 入门（图结构 Agent）
│
├── 12_agent_deploy/                  # 🆕 第十二阶段：Agent 部署
│   ├── 01_fastapi_server.py          # FastAPI 服务化（API + 流式输出 + 会话管理）
│   └── 02_docker_deploy.py           # Docker 容器化部署
│
├── 13_rag_production/                # 🆕 第十三阶段：生产级 RAG
│   └── 01_rag_production.py          # 向量数据库 + 高级检索 + RAG 评估
│
├── 14_agent_with_ui/                 # 🆕 第十四阶段：Agent 界面
│   └── 01_streamlit_ui.py            # Streamlit 聊天界面 + 知识库管理
│
├── openai_api_reference.md           # OpenAI API 参考文档
└── README.md                         # 本文件
```

---

## 🗺️ 学习路线

### 🟢 第零阶段：LLM 基础（预备知识）

> **目标**：理解 LLM 是什么，学会基本的 API 调用

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `00_llm_basics/01_api_basics.py` | OpenAI SDK 安装、Chat Completions API、消息角色（system/user/assistant）、temperature 参数、流式输出 | 30 分钟 |

**学完后你应该能**：
- 理解 LLM 的工作原理（输入消息 → 输出回复）
- 会用 Python 调用 LLM API
- 理解 system prompt 的作用
- 理解 temperature 如何影响输出

---

### 🟡 第一阶段：Function Calling（工具调用）

> **目标**：理解 LLM 如何"使用工具"

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `01_function_calling/01_basic.py` | 单个工具调用的完整流程 | 45 分钟 |
| `01_function_calling/02_multi_tools_parallel.py` | 多工具并行调用 | 30 分钟 |

**学完后你应该能**：
- 理解 Function Calling 的工作原理
- 会定义工具的 JSON Schema
- 理解 LLM 返回的 `tool_calls` 是什么
- 会处理工具调用的结果并继续对话

**核心概念**：
```
用户: "北京今天天气怎么样？"
  ↓
LLM 分析 → 需要调用 get_weather 工具
  ↓
返回 tool_calls: [{name: "get_weather", args: {city: "北京"}}]
  ↓
你的代码执行工具，拿到结果
  ↓
把结果发回 LLM
  ↓
LLM 生成最终回答: "北京今天晴，25°C"
```

---

### 🟠 第二阶段：ReAct 模式

> **目标**：理解 Agent 的核心循环模式

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `02_react_pattern/01_react_agent.py` | ReAct 循环：思考→行动→观察→循环 | 45 分钟 |

**学完后你应该能**：
- 理解 ReAct（Reasoning + Acting）模式
- 理解 Agent 为什么需要循环
- 会实现"思考→行动→观察"的循环逻辑

**核心概念**：
```
用户: "帮我查一下北京天气，如果下雨就提醒我带伞"
  ↓
思考: 需要先查天气
行动: 调用 get_weather("北京")
观察: "北京，小雨，18°C"
  ↓
思考: 天气是下雨，需要提醒用户
行动: 调用 send_notification("记得带伞！")
观察: "通知已发送"
  ↓
回答: "北京今天小雨，18°C，已提醒你带伞 ☂️"
```

---

### 🔴 第三阶段：手写完整 Agent

> **目标**：把前面学到的所有概念组合起来，手写一个完整的 Agent

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `03_handwritten_agent/01_complete_agent.py` | 完整 Agent 实现（记忆 + 多工具 + 错误处理） | 60 分钟 |
| `03_handwritten_agent/02_practice_agent.py` | 练习题（自己动手实现） | 60 分钟 |
| `03_handwritten_agent/02_practice_agent_answer.py` | 练习题参考答案 | 参考用 |

**学完后你应该能**：
- 手写一个完整的 Agent 类
- 理解 Agent 的四大组件：LLM、Tools、Memory、Loop
- 理解 system prompt 如何定义 Agent 的行为

**Agent 架构**：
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

---

### 🟣 第四阶段：记忆与规划

> **目标**：让 Agent 拥有长期记忆和规划能力

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `04_memory_and_planning/01_memory_system.py` | 短期记忆、长期记忆、工作记忆 | 45 分钟 |
| `04_memory_and_planning/02_rag_basics.py` | 🆕 RAG 基础：文档分块、向量化、语义检索 | 45 分钟 |
| `04_memory_and_planning/03_plan_and_execute.py` | 🆕 Plan-and-Execute 模式：先规划再执行 | 45 分钟 |

**学完后你应该能**：
- 理解三种记忆类型的区别和用途
- 理解 RAG 的完整流程（分块→向量化→检索→生成）
- 理解向量搜索的原理（余弦相似度）
- 理解 Plan-and-Execute 与 ReAct 的区别
- 会实现一个简单的 RAG 系统

**记忆系统**：
```
短期记忆 = 当前对话的上下文（会话结束后消失）
长期记忆 = 持久化存储的知识（跨会话保留）
工作记忆 = 当前任务的临时信息（任务完成后清除）
```

**RAG 流程**：
```
离线：文档 → 分块 → 向量化 → 向量数据库
在线：问题 → 向量化 → 检索相似文档 → 拼接上下文 → LLM 回答
```

---

### 🔵 第五阶段：多 Agent 协作

> **目标**：理解多个 Agent 如何协作完成复杂任务

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `05_multi_agent/01_multi_agent_collaboration.py` | 多 Agent 协作模式 | 60 分钟 |

**学完后你应该能**：
- 理解多 Agent 协作的架构
- 理解任务分配和结果汇总的机制

---

### ⚫ 第六阶段：存储与并发

> **目标**：让 Agent 具备生产环境的能力

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `06_redis_and_threading/01_redis_basics.py` | Redis 基础操作 | 30 分钟 |
| `06_redis_and_threading/02_threading_basics.py` | 多线程并发 | 30 分钟 |

**学完后你应该能**：
- 用 Redis 存储 Agent 的记忆和状态
- 用多线程处理并发请求

---

### 🟤 第七阶段：实战工具封装

> **目标**：学会封装真实世界的工具，让 Agent 连接外部系统

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `07_real_world_tools/01_practical_tools.py` | HTTP 请求、文件操作、命令行执行（含安全限制） | 45 分钟 |

**学完后你应该能**：
- 封装 HTTP API 为 Agent 工具
- 实现安全的文件操作工具
- 理解工具安全设计（白名单、路径穿越防护、超时控制）

**安全设计要点**：
```
✅ 白名单机制：只允许访问已知安全的资源
✅ 路径穿越防护：防止访问系统敏感文件
✅ 超时控制：防止命令卡死
✅ 输出限制：防止内存溢出
```

---

### 🟢 第八阶段：Agent 评估

> **目标**：学会评估 Agent 的质量，用数据驱动迭代

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `08_agent_evaluation/01_eval_basics.py` | 关键词匹配、LLM-as-Judge、工具使用检查、一致性测试 | 45 分钟 |

**学完后你应该能**：
- 建立 Agent 测试用例集
- 用 LLM-as-Judge 方法评估回答质量
- 计算工具使用的 precision/recall/F1
- 理解一致性测试的意义

**四种评估方法**：
```
1. 关键词匹配：简单快速，适合初筛
2. LLM-as-Judge：最准确，但有成本
3. 工具使用检查：验证 Function Calling 是否正确
4. 一致性测试：验证 Agent 行为是否稳定
```

---

### 🟡 第九阶段：LangChain 框架

> **目标**：学会用 LangChain 框架简化 Agent 和 RAG 开发

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `09_langchain_basics/01_langchain_intro.py` | LangChain 核心组件（Models、Prompts、Chains、Agents、Memory） | 45 分钟 |
| `09_langchain_basics/02_langchain_rag.py` | LangChain RAG 完整实现（文档加载、分块、向量数据库、检索链） | 45 分钟 |

**学完后你应该能**：
- 理解 LangChain 的核心组件和架构
- 用 LangChain 快速构建 Agent（从 200 行→20 行）
- 用 LangChain 构建高质量的 RAG 系统
- 理解 Chain、LCEL 管道符、AgentExecutor 等核心概念

**LangChain 核心架构**：
```
Prompt Template → LLM → Output Parser   （Chain）
                    ↕
          Tools + Memory + Agent          （Agent）
```

---

### 🟠 第十阶段：LlamaIndex 框架

> **目标**：学会用 LlamaIndex 构建专业的 RAG 系统

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `10_llamaindex_basics/01_llamaindex_intro.py` | LlamaIndex 核心概念（Document、Node、Index、Query Engine） | 30 分钟 |
| `10_llamaindex_basics/02_llamaindex_rag.py` | LlamaIndex RAG 完整实现（多种索引、检索策略、持久化） | 45 分钟 |

**学完后你应该能**：
- 理解 LlamaIndex 的核心概念（Document → Node → Index → Query Engine）
- 用 LlamaIndex 用约 10 行代码构建 RAG 系统
- 理解不同索引类型（向量、摘要、树、关键词）的适用场景
- 掌握索引持久化、高级检索策略、Chat Engine 等进阶功能

**LangChain vs LlamaIndex**：
```
做 RAG  → LlamaIndex ⭐（更简洁、更强大）
做 Agent → LangChain ⭐（更灵活、更多 Agent 类型）
两者都做 → 混合使用
```

---

### 🔴 第十一阶段：LangGraph 框架

> **目标**：学会用 LangGraph 的图结构构建有状态、可循环的 Agent

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `11_langgraph_basics/01_langgraph_intro.py` | LangGraph 核心概念（State、Node、Edge、条件边、循环 Agent） | 60 分钟 |

**学完后你应该能**：
- 理解 LangGraph 的核心概念（State、Node、Edge、条件边）
- 用 StateGraph 构建带条件分支和循环的 Agent
- 理解 LangGraph 相比 LangChain Chain 的核心优势（循环、状态管理、人机协作）
- 了解 Checkpointer、Human-in-the-Loop 等进阶特性

**LangGraph 核心架构**：
```
START → Node A → Node B ←→ Node C → END
              ↓ (条件边)
           Node D → END

LangChain = 组件库（LLM、Prompt、Tool）
LangGraph = 编排层（用图组装组件）
```

---

### 🟤 第十二阶段：Agent 部署

> **目标**：把 Agent 部署为可访问的 API 服务

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `12_agent_deploy/01_fastapi_server.py` | FastAPI 服务化（API 接口、流式输出、会话管理、错误处理） | 60 分钟 |
| `12_agent_deploy/02_docker_deploy.py` | Docker 容器化部署（Dockerfile、docker-compose、Nginx） | 30 分钟 |

**学完后你应该能**：
- 用 FastAPI 将 Agent 部署为 HTTP API 服务
- 实现 SSE 流式输出（逐 token 返回）
- 用 Docker 容器化部署 Agent 服务
- 理解生产环境的配置管理和安全实践

**部署架构**：
```
客户端 --HTTP/SSE--> FastAPI --> Agent (LLM + Tools + Memory)
                                    |-- Redis (会话存储)
                                    |-- Nginx (反向代理 + HTTPS)
```

---

### 🟢 第十三阶段：生产级 RAG

> **目标**：构建高质量的 RAG 系统

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `13_rag_production/01_rag_production.py` | 向量数据库（Chroma/Milvus/FAISS）、高级检索（HyDE/Multi-Query/混合检索/重排序）、RAG 评估 | 60 分钟 |

**学完后你应该能**：
- 选择合适的向量数据库（Chroma/FAISS/Milvus）
- 实现 HyDE、Multi-Query、混合检索、重排序等高级策略
- 构建完整的生产级 RAG Pipeline
- 用 RAGAS / LLM-as-Judge 评估 RAG 质量

**生产级 RAG 流程**：
```
问题 → HyDE改写 → 混合检索(向量+BM25) → 重排序 → LLM生成 → 引用溯源
```

---

### 🔵 第十四阶段：Agent 界面

> **目标**：为 Agent 构建可视化前端界面

| 文件 | 学习内容 | 预计时间 |
|------|----------|----------|
| `14_agent_with_ui/01_streamlit_ui.py` | Streamlit 聊天界面、流式输出、侧边栏配置、知识库管理 | 45 分钟 |

**学完后你应该能**：
- 用 Streamlit 快速构建 Agent 的 Web 界面
- 实现聊天界面（流式输出、历史消息、工具调用展示）
- 构建知识库管理界面（上传文档、测试检索）
- 部署 Streamlit 应用（Streamlit Cloud / Docker）

**界面架构**：
```
侧边栏（配置）     主界面（聊天）
  - 模型选择         - 聊天气泡
  - API 配置         - 流式输出
  - 温度参数         - 工具调用展示
  - 工具开关         - 输入框
```

---

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install openai redis
```

### 2. 配置 API Key

每个文件顶部都有 API 配置，直接运行即可（已内置测试用 API Key）。

### 3. 按顺序学习

```bash
# 第零阶段：LLM 基础
python 00_llm_basics/01_api_basics.py

# 第一阶段：Function Calling
python 01_function_calling/01_basic.py
python 01_function_calling/02_multi_tools_parallel.py

# 第二阶段：ReAct 模式
python 02_react_pattern/01_react_agent.py

# 第三阶段：手写 Agent
python 03_handwritten_agent/01_complete_agent.py

# 第四阶段：记忆与规划
python 04_memory_and_planning/01_memory_system.py
python 04_memory_and_planning/02_rag_basics.py
python 04_memory_and_planning/03_plan_and_execute.py

# 第五阶段：多 Agent
python 05_multi_agent/01_multi_agent_collaboration.py

# 第六阶段：存储与并发
python 06_redis_and_threading/01_redis_basics.py
python 06_redis_and_threading/02_threading_basics.py

# 第七阶段：实战工具
python 07_real_world_tools/01_practical_tools.py

# 第八阶段：Agent 评估
python 08_agent_evaluation/01_eval_basics.py

# 第九阶段：LangChain（需先安装：pip install langchain langchain-openai）
python 09_langchain_basics/01_langchain_intro.py
python 09_langchain_basics/02_langchain_rag.py

# 第十阶段：LlamaIndex（需先安装：pip install llama-index llama-index-llms-openai llama-index-embeddings-openai）
python 10_llamaindex_basics/01_llamaindex_intro.py
python 10_llamaindex_basics/02_llamaindex_rag.py

# 第十一阶段：LangGraph（需先安装：pip install langgraph langchain langchain-openai）
python 11_langgraph_basics/01_langgraph_intro.py
```

---

## 📚 学习建议

### ⏰ 时间安排
- **总计约 11-13 小时**，建议分 6-7 天完成
- 每天 2 小时，先看代码注释理解原理，再运行代码看效果
- 最后尝试修改代码，加深理解

### 📖 学习方法
1. **先读注释**：每个文件顶部都有详细的原理说明
2. **运行代码**：看实际输出，理解每一步发生了什么
3. **修改参数**：改改 temperature、chunk_size 等参数，观察变化
4. **做练习**：`02_practice_agent.py` 是练习题，先自己写再看答案
5. **画架构图**：用自己的话画出 Agent 的架构图

### 🎯 学完后你能做什么
- ✅ 理解 AI Agent 的完整技术栈
- ✅ 手写一个功能完整的 Agent
- ✅ 理解 RAG、记忆系统、多 Agent 协作
- ✅ 知道如何评估和优化 Agent
- ✅ 掌握 LangChain 框架（Agent + RAG）
- ✅ 掌握 LlamaIndex 框架（专业 RAG）
- ✅ 掌握 LangGraph 框架（图结构 Agent）
- ✅ 能根据需求选择合适的框架

> **💡 核心理念**：先理解原理（阶段 0-8），再用框架（阶段 9-11）。
> 框架会变，原理不变。掌握了原理，用任何框架都是"换一种写法"。

---

## 🔗 参考资源

- [OpenAI Function Calling 文档](https://platform.openai.com/docs/guides/function-calling)
- [ReAct 论文](https://arxiv.org/abs/2210.03629)
- [LangChain 官方文档](https://python.langchain.com/)
- [LangGraph 官方文档](https://langchain-ai.github.io/langgraph/)
- [LlamaIndex 官方文档](https://docs.llamaindex.ai/)
- [LlamaHub 数据连接器](https://llamahub.ai/)
- [OpenAI API 参考](./openai_api_reference.md) - 项目中的 API 参考文档

---

## 💡 核心思想

> **"框架会变，原理不变。"**
>
> LangChain、LlamaIndex、LangGraph、CrewAI 这些框架的 API 会不断变化，
> 但 Agent 的核心原理永远是：
> - **LLM**（大脑）：负责理解、推理、决策
> - **Tools**（工具）：负责执行具体操作
> - **Memory**（记忆）：负责存储和检索信息
> - **Loop**（循环）：负责协调整个流程
>
> 理解了原理，用任何框架都是"换一种写法"而已。

