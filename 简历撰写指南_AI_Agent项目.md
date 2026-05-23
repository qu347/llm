# 📝 AI Agent 项目 — 简历撰写指南

> 基于你学习的 AI Agent 从零到一项目，整理的简历写法建议。

---

## 一、项目名称建议

- **AI Agent 智能助手系统（从零手写）**
- **基于 LLM 的 AI Agent 平台**
- **基于 LangGraph 的多步骤 AI Agent 系统**（推荐 ⭐）

---

## 二、项目经历（多选一）

### 版本 A：偏工程实现

> **AI Agent 智能助手系统** &emsp; *个人项目*
>
> - 从零手写 AI Agent 核心框架，实现 Agent 四大组件：LLM 推理引擎、Function Calling 工具系统、多级记忆管理（短期/长期/工作记忆）、ReAct 主循环调度器
> - 基于 OpenAI API 实现 Function Calling 机制，支持多工具并行调用与结果聚合，工具包括天气查询、数学计算、待办管理等
> - 实现 RAG（检索增强生成）系统，包含文档分块（Chunking）、向量化（Embedding）、余弦相似度语义检索、上下文拼接与 LLM 生成的完整流程
> - 实现多 Agent 协作架构，支持任务分配与结果汇总
> - 设计 Agent 评估体系，采用 LLM-as-Judge、关键词匹配、工具使用 Precision/Recall/F1、一致性测试等多维度评估方法
> - 使用 Redis 实现 Agent 状态持久化与长期记忆存储，多线程处理并发请求
> - 封装 HTTP API、文件操作、命令行执行等实战工具，实现白名单机制、路径穿越防护、超时控制等安全设计
>
> **技术栈**：Python、OpenAI API、Function Calling、RAG、Redis、多线程

### 版本 B：偏研究/原理理解

> **AI Agent 技术研究与实现** &emsp; *个人项目*
>
> - 深入研究 AI Agent 核心原理，从零实现 ReAct（Reasoning + Acting）循环模式，理解"思考→行动→观察"的决策机制
> - 手写完整 Agent 框架，涵盖 LLM 推理、Function Calling、记忆管理、Agent Loop 等核心模块，深入理解 LangChain/LangGraph 等框架底层原理
> - 使用 LangGraph 实现带条件分支和循环的 Agent，理解 StateGraph（State/Node/Edge/条件边）的核心架构，掌握其相比 Chain 的优势（循环执行、状态管理、人机协作）
> - 实现 RAG 系统，掌握文档分块策略、向量语义检索（余弦相似度）、检索增强生成的完整技术链路
> - 研究 Plan-and-Execute 模式，对比 ReAct 与规划式执行的适用场景；掌握 LangGraph Checkpointer 持久化与 Human-in-the-Loop 机制
> - 建立 Agent 评估方法论，实现 LLM-as-Judge 自动化评估、工具调用准确率计算、一致性测试等评估手段

### 版本 C：偏 LangGraph / Agent 编排（推荐，更有亮点 ⭐）

> **基于 LangGraph 的多步骤 AI Agent 系统** &emsp; *个人项目*
>
> - 基于 LangGraph 的 StateGraph 构建有状态、可循环的 AI Agent，实现 ReAct 模式（思考→行动→观察→循环），替代传统 Chain 的线性执行限制
> - 设计条件路由（Conditional Edge）机制，实现 LLM 动态决策工具调用、多步骤任务分解、异常回退等复杂流程控制
> - 实现 Function Calling 工具系统（天气查询、数学计算等），通过 ToolNode 与 Agent 节点的循环编排，完成多工具串联调用与结果聚合
> - 使用 LangChain 构建 RAG 系统（文档加载→分块→向量化→检索→生成），集成 LangGraph 实现"检索-推理-再检索"的自适应 RAG Agent
> - 对比 LangChain AgentExecutor / LlamaIndex QueryEngine / LangGraph StateGraph 三种框架的适用场景，总结出"简单任务用 Chain、复杂编排用 Graph、RAG 用 LlamaIndex"的选型方法论
> - 使用 Redis 实现 Agent 状态持久化，多线程处理并发请求；建立 LLM-as-Judge 评估体系，覆盖工具调用准确率、回答质量、一致性等维度
>
> **技术栈**：Python、LangGraph、LangChain、LlamaIndex、OpenAI API、Function Calling、RAG、Redis

---

## 三、技能点提炼（可写入技能栏）

| 分类 | 技能点 |
|------|--------|
| **LLM 应用** | OpenAI API、Chat Completions、Function Calling、System Prompt 工程、流式输出、Temperature 调优 |
| **Agent 技术** | ReAct 模式、Agent Loop、Tool Registry、Plan-and-Execute、多 Agent 协作 |
| **Agent 框架** | **LangGraph**（StateGraph、条件边、循环 Agent、Checkpointer、Human-in-the-Loop）、**LangChain**（Chain、LCEL、AgentExecutor）、**LlamaIndex**（Index、Query Engine、Chat Engine） |
| **RAG 技术** | 文档分块（Chunking）、向量化（Embedding）、语义检索、余弦相似度、向量数据库、自适应 RAG |
| **记忆系统** | 短期记忆、长期记忆、工作记忆、对话历史管理、摘要压缩 |
| **评估方法** | LLM-as-Judge、关键词匹配、工具使用 F1、一致性测试、测试用例集 |
| **工程能力** | Redis、多线程并发、工具安全设计（白名单/超时/路径防护）、Python |

---

## 四、加分项建议

1. **放到 GitHub**：简历中加上项目链接，比纯文字描述有说服力得多
2. **框架重构**：如果后续用 LangChain/LangGraph 重构过，可以加上"基于 LangGraph 重构 Agent 架构"，体现从原理到框架的完整理解
3. **关键词覆盖**：HR 筛简历时常用关键词包括 `AI Agent`、`LLM`、`Function Calling`、`RAG`、`LangChain`、`LangGraph`、`LlamaIndex`、`Prompt Engineering`，尽量在项目描述中自然覆盖
4. **量化成果**：加上数据会更好，比如"实现 X 个工具调用"、"评估覆盖 X 个测试用例"、"回答准确率达到 X%"
5. **框架选型能力**：展示你用过多个框架（LangChain + LangGraph + LlamaIndex），并能说出各自适用场景，体现技术深度
6. **LangGraph 是加分亮点**：目前市场上熟悉 LangGraph 的候选人较少，掌握 LangGraph（图结构 Agent、条件路由、循环执行、人机协作）可以成为面试中的差异化优势

---

## 五、面试准备重点

这个项目涉及的知识点，面试官大概率会问：

1. **Agent 架构**：Agent 的核心架构是什么？四大组件（LLM、Tools、Memory、Loop）分别起什么作用？
2. **Function Calling**：完整流程是怎样的？从定义 JSON Schema 到执行工具到结果回传？
3. **ReAct vs Plan-and-Execute**：有什么区别？各适用于什么场景？
4. **RAG 链路**：完整链路是什么？分块策略怎么选？chunk_size 和 overlap 如何影响效果？
5. **Agent 评估**：怎么评估一个 Agent 的好坏？LLM-as-Judge 的优缺点？
6. **记忆系统**：怎么设计？超出上下文窗口怎么办？短期/长期/工作记忆的区别？
7. **安全设计**：工具调用的安全限制有哪些？白名单、路径穿越防护、超时控制？

### LangGraph 专项面试题（高频 ⭐）

8. **LangGraph vs LangChain**：LangGraph 的核心优势是什么？为什么需要图结构而不是 Chain？
   > **参考答案**：LangChain Chain 只能线性执行，不支持循环；LangGraph 的 StateGraph 支持条件边实现循环（ReAct 模式的核心），内置 State 管理、持久化（Checkpointer）、人机协作（interrupt）等能力。LangChain 是组件库，LangGraph 是编排层，两者互补。

9. **StateGraph 的核心概念**：State、Node、Edge、条件边分别是什么？怎么实现循环？
   > **参考答案**：State 用 TypedDict 定义共享数据结构，Node 是处理数据的函数，Edge 定义节点连接，条件边通过 `add_conditional_edges()` 根据运行时状态动态决定下一步。循环 = 条件边（Agent→Tools）+ 普通边（Tools→Agent）。

10. **LangGraph 的 Checkpointer 和 Human-in-the-Loop**：怎么实现？有什么用？
    > **参考答案**：Checkpointer（如 MemorySaver）实现状态持久化，配合 `thread_id` 可恢复对话状态。Human-in-the-Loop 通过 `interrupt_before`/`interrupt_after` 在特定节点暂停，等待人类审核后继续执行，适合需要人工审批的敏感操作。

11. **LangGraph 怎么构建多 Agent 系统？**
    > **参考答案**：每个 Agent 作为一个 Node，通过 Router 节点做任务路由（条件边），Synthesizer 节点汇总结果。可以嵌套子图实现模块化。LangGraph 的状态管理和并行执行能力天然适合多 Agent 编排。

---

## 六、项目与主流技术的对应关系

| 你学的内容 | 对应的业界概念/框架 | 你已掌握的框架 |
|-----------|-------------------|--------------|
| 手写 Agent Loop | LangChain AgentExecutor / LangGraph StateGraph | ✅ LangChain + LangGraph |
| Function Calling + ToolRegistry | LangChain Tools / OpenAI Function Calling | ✅ OpenAI + LangChain |
| ReAct 模式 | LangChain ReAct Agent / LangGraph ReAct Agent | ✅ LangGraph（循环图实现） |
| Memory 系统 | LangChain Memory 模块 / MemGPT | ✅ 手写实现 |
| RAG 基础 | LangChain RAG Pipeline / LlamaIndex | ✅ LangChain + LlamaIndex |
| Plan-and-Execute | LangGraph Plan-and-Execute Agent | ✅ 手写实现 |
| 多 Agent 协作 | CrewAI / AutoGen / LangGraph Multi-Agent | ✅ 手写实现 |
| Redis 存储 | LangChain Redis Memory Backend | ✅ Redis |
| Agent 评估 | LangSmith / RAGAS / AgentBench | ✅ 手写实现 |
| 图结构 Agent 编排 | **LangGraph** StateGraph（条件边、循环、持久化） | ✅ LangGraph |
| 多框架对比选型 | LangChain vs LangGraph vs LlamaIndex | ✅ 三个框架都用过 |

---

## 七、简历写法示范（LangGraph 版，直接可用）

> 如果你时间有限，可以直接复制下面这段，根据实际情况微调：
>
> ---
>
> **基于 LangGraph 的 AI Agent 智能助手系统** &emsp; *个人项目*
>
> 基于 LangGraph 框架构建有状态、可循环的 AI Agent 系统，核心功能包括：
> - **图结构 Agent**：使用 StateGraph 构建 ReAct 模式 Agent，通过条件边（Conditional Edge）实现"思考→工具调用→观察→再思考"的循环决策流程
> - **工具系统**：封装天气查询、数学计算等 Function Calling 工具，通过 ToolNode 实现多工具并行调用与结果自动回传
> - **RAG 系统**：基于 LangChain + LlamaIndex 实现文档检索增强生成，支持向量语义检索与多轮自适应检索
> - **框架对比**：对比 LangChain Chain（线性）、LangGraph StateGraph（图结构）、LlamaIndex QueryEngine（RAG 专用）三种框架的适用场景，形成选型方法论
> - **评估体系**：实现 LLM-as-Judge 自动化评估，覆盖工具调用准确率、回答质量、一致性等维度
>
> **技术栈**：Python、LangGraph、LangChain、LlamaIndex、OpenAI API、Function Calling、RAG、Redis
>
> **GitHub**：https://github.com/your-username/your-repo

---

*更新时间：2026-05-19 — 新增 LangGraph 版本 C 简历写法、框架对比、LangGraph 专项面试题*