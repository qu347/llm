"""
第十阶段（下）：LlamaIndex RAG -- 实际运行版本

用 LlamaIndex 构建完整的 RAG 系统并实际执行：
1. 创建示例文档
2. 构建向量索引
3. 查询引擎
4. Chat Engine（多轮对话）
5. 索引持久化

运行:
  python 10_llamaindex_basics/02_llamaindex_rag.py
"""

import os
import shutil
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

from rich.console import Console
from rich.rule import Rule

console = Console()

# ============================================================
# API 配置 + LlamaIndex 全局设置
# ============================================================

from llama_index.core import Settings
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

XIAOMI_API_KEY = "tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu"
XIAOMI_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"
XIAOMI_MODEL = "mimo-v2.5-pro"

# 配置全局 LLM
Settings.llm = OpenAI(
    model=XIAOMI_MODEL,
    api_key=XIAOMI_API_KEY,
    api_base=XIAOMI_BASE_URL,
    temperature=0.3,
)

# 配置全局 Embedding（本地模型，无需 API）
Settings.embed_model = HuggingFaceEmbedding(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
)

# 配置分块参数
Settings.chunk_size = 200
Settings.chunk_overlap = 50


# ============================================================
# 第一部分：创建示例文档
# ============================================================

SAMPLE_DOCS_DIR = "10_llamaindex_basics/sample_docs"
STORAGE_DIR = "10_llamaindex_basics/index_storage"


def create_sample_documents():
    """创建示例文档目录和文件"""
    os.makedirs(SAMPLE_DOCS_DIR, exist_ok=True)

    docs = {
        "ai_agent.txt": """AI Agent（人工智能代理）是一种能够自主感知环境、做出决策并采取行动的智能系统。
Agent 的核心能力包括：推理（Reasoning）、规划（Planning）、记忆（Memory）和工具使用（Tool Use）。
Agent 通常由大语言模型（LLM）作为核心引擎，结合外部工具和知识库来完成复杂任务。
常见的 Agent 架构包括 ReAct（Reasoning + Acting）、Plan-and-Execute 等模式。
AI Agent 可以应用于客服、编程助手、数据分析、自动化办公等多种场景。""",

        "rag_intro.txt": """RAG（Retrieval-Augmented Generation，检索增强生成）是一种将检索与生成相结合的技术。
RAG 的核心流程是：首先从知识库中检索与问题相关的文档，然后将检索到的文档作为上下文，交给 LLM 生成回答。
RAG 的优势在于：减少幻觉（Hallucination）、知识可更新、回答可溯源。
RAG 系统的关键组件包括：文档加载器、文本分块器、向量化模型、向量数据库、检索器和生成器。
生产级 RAG 还需要考虑：混合检索（向量+BM25）、重排序（Reranker）、查询改写（HyDE）等高级技术。""",

        "vector_db.txt": """向量数据库是专门用于存储和检索高维向量的数据库系统。
常见的向量数据库包括：Chroma（轻量级）、Milvus（生产级）、Pinecone（云端）、Weaviate、Qdrant 等。
向量数据库的核心操作是相似度搜索（Similarity Search），常用的相似度度量包括余弦相似度、欧氏距离等。
向量数据库在 AI 领域的主要应用是 RAG 系统中的知识检索，以及推荐系统中的相似物品检索。
Chroma 是一个轻量级的嵌入式向量数据库，适合开发和测试环境使用。""",

        "llm_basics.txt": """大语言模型（Large Language Model, LLM）是基于 Transformer 架构的深度学习模型。
主流的 LLM 包括：GPT-4、Claude、Llama、Qwen（通义千问）、DeepSeek 等。
LLM 的核心能力是理解和生成自然语言文本，通过大规模预训练获得广泛的知识。
LLM 的使用方式通常通过 API 调用，遵循 OpenAI 兼容的 Chat Completions 接口格式。
Function Calling（函数调用）是 LLM 的重要能力，让模型能够调用外部工具和 API 来获取实时信息或执行操作。""",
    }

    for filename, content in docs.items():
        filepath = os.path.join(SAMPLE_DOCS_DIR, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

    console.print(f"[green]✅ 创建了 {len(docs)} 个示例文档到 {SAMPLE_DOCS_DIR}/[/green]")
    return list(docs.keys())


# ============================================================
# 第二部分：完整 RAG 流程（实际执行）
# ============================================================

def demo_complete_rag():
    """用 LlamaIndex 构建完整的 RAG 系统并实际运行"""
    console.print(Rule("  1. 完整的 LlamaIndex RAG 流程（实际执行）", style="bold magenta"))

    from llama_index.core import VectorStoreIndex, SimpleDirectoryReader

    # 步骤 1: 加载文档
    console.print("[cyan]📄 步骤 1: 加载文档...[/cyan]")
    documents = SimpleDirectoryReader(
        input_dir=SAMPLE_DOCS_DIR,
        recursive=True,
    ).load_data()
    console.print(f"  加载了 {len(documents)} 个文档")
    for doc in documents:
        console.print(f"    - {doc.metadata.get('file_name', 'unknown')}: {len(doc.text)} 字符")

    # 步骤 2: 创建索引（自动分块 + 向量化）
    console.print("[cyan]🔨 步骤 2: 构建向量索引（自动分块 + Embedding）...[/cyan]")
    index = VectorStoreIndex.from_documents(documents)
    console.print("  索引构建完成！")

    # 步骤 3: 创建查询引擎
    console.print("[cyan]⚙️ 步骤 3: 创建查询引擎...[/cyan]")
    query_engine = index.as_query_engine(
        similarity_top_k=3,
    )

    # 步骤 4: 查询
    questions = [
        "什么是 AI Agent？它有哪些核心能力？",
        "RAG 技术的核心流程是什么？",
        "有哪些常见的向量数据库？",
    ]

    for q in questions:
        console.print(f"\n[bold yellow]❓ 问题: {q}[/bold yellow]")
        response = query_engine.query(q)
        console.print(f"[bold cyan]💬 回答:[/bold cyan] {response.response}")

        # 显示源节点
        console.print("  [dim]参考来源:[/dim]")
        for node in response.source_nodes:
            fname = node.node.metadata.get("file_name", "unknown")
            console.print(f"    [dim]相似度: {node.score:.4f} | 来源: {fname}[/dim]")


# ============================================================
# 第三部分：Chat Engine（多轮对话）
# ============================================================

def demo_chat_engine():
    """带记忆的多轮对话"""
    console.print(Rule("  2. Chat Engine -- 带记忆的多轮对话", style="bold magenta"))

    from llama_index.core import VectorStoreIndex, SimpleDirectoryReader

    # 重新加载文档并构建索引
    documents = SimpleDirectoryReader(
        input_dir=SAMPLE_DOCS_DIR,
        recursive=True,
    ).load_data()
    index = VectorStoreIndex.from_documents(documents)

    # 创建聊天引擎
    chat_engine = index.as_chat_engine(
        chat_mode="condense_plus_context",
        similarity_top_k=3,
    )

    # 多轮对话
    conversations = [
        "什么是 AI Agent？",
        "它和 RAG 有什么关系？",  # "它" 指代 AI Agent
        "那向量数据库在其中起什么作用？",
    ]

    for i, question in enumerate(conversations, 1):
        console.print(f"\n[bold yellow]👤 用户[{i}]: {question}[/bold yellow]")
        response = chat_engine.chat(question)
        console.print(f"[bold cyan]🤖 助手[{i}]:[/bold cyan] {response.response}")

    # 重置对话
    chat_engine.reset()
    console.print("\n[dim]对话已重置[/dim]")


# ============================================================
# 第四部分：索引持久化
# ============================================================

def demo_persistence():
    """索引的持久化和加载"""
    console.print(Rule("  3. 索引持久化（保存 & 加载）", style="bold magenta"))

    from llama_index.core import VectorStoreIndex, SimpleDirectoryReader
    from llama_index.core import StorageContext, load_index_from_storage

    # 清理旧的存储
    if os.path.exists(STORAGE_DIR):
        shutil.rmtree(STORAGE_DIR)

    # 构建索引
    console.print("[cyan]🔨 构建新索引...[/cyan]")
    documents = SimpleDirectoryReader(
        input_dir=SAMPLE_DOCS_DIR,
        recursive=True,
    ).load_data()
    index = VectorStoreIndex.from_documents(documents)

    # 保存索引
    index.storage_context.persist(persist_dir=STORAGE_DIR)
    console.print(f"[green]✅ 索引已保存到 {STORAGE_DIR}/[/green]")

    # 列出持久化文件
    for f in os.listdir(STORAGE_DIR):
        fpath = os.path.join(STORAGE_DIR, f)
        size = os.path.getsize(fpath)
        console.print(f"    {f} ({size:,} bytes)")

    # 从磁盘加载索引
    console.print("\n[cyan]📂 从磁盘加载索引...[/cyan]")
    storage_context = StorageContext.from_defaults(persist_dir=STORAGE_DIR)
    loaded_index = load_index_from_storage(storage_context)

    # 用加载的索引查询
    query_engine = loaded_index.as_query_engine()
    response = query_engine.query("Function Calling 是什么？")
    console.print(f"[bold cyan]💬 查询结果:[/bold cyan] {response.response}")
    console.print("[green]✅ 从磁盘加载索引并查询成功！[/green]")


# ============================================================
# 第五部分：三种 RAG 实现方式对比
# ============================================================

def demo_comparison():
    """RAG 实现方式对比"""
    console.print(Rule("  4. RAG 实现方式对比", style="bold magenta"))

    console.print("""
📊 手写 vs LangChain vs LlamaIndex：

| 方面 | 手写方式 | LangChain | LlamaIndex |
|-----|---------|-----------|------------|
| 代码量 | ~100 行 | ~25 行 | ~10 行 ⭐ |
| 学习原理 | ⭐⭐⭐ | ⭐⭐ | ⭐ |
| RAG 质量 | ⭐ | ⭐⭐ | ⭐⭐⭐⭐ |
| Agent 能力 | ⭐⭐ | ⭐⭐⭐⭐ | ⭐ |
| 适用场景 | 学习原理 | 通用开发 | RAG 专项 |

🎯 选择建议：
  - 学习 RAG 原理 → 手写方式 → LlamaIndex
  - 快速搭建 RAG 系统 → LlamaIndex ⭐
  - 构建 Agent → LangChain ⭐
  - RAG + Agent → LlamaIndex + LangChain
""")


# ============================================================
# 清理
# ============================================================

def cleanup():
    """清理临时文件"""
    if os.path.exists(SAMPLE_DOCS_DIR):
        shutil.rmtree(SAMPLE_DOCS_DIR)
        console.print(f"[dim]🗑️ 清理临时文档: {SAMPLE_DOCS_DIR}[/dim]")
    if os.path.exists(STORAGE_DIR):
        shutil.rmtree(STORAGE_DIR)
        console.print(f"[dim]🗑️ 清理索引存储: {STORAGE_DIR}[/dim]")


# ============================================================
# 运行
# ============================================================

if __name__ == "__main__":
    console.print(Rule("第十阶段（下）：LlamaIndex RAG 实战", style="bold green"))

    # 创建示例文档
    create_sample_documents()

    try:
        demo_complete_rag()
        demo_chat_engine()
        demo_persistence()
        demo_comparison()

        console.print(Rule("学习要点总结", style="bold green"))
        console.print("""
  1. LlamaIndex RAG 核心流程（4 步）：
     - 加载文档：SimpleDirectoryReader
     - 创建索引：VectorStoreIndex.from_documents()
     - 创建查询引擎：index.as_query_engine()
     - 查询：query_engine.query("问题")

  2. Chat Engine：带记忆的多轮对话，能理解指代关系

  3. 索引持久化：save/load 避免重复构建，省时省钱

  4. 框架选择：
     - 学原理 → 手写方式
     - 做 RAG → LlamaIndex
     - 做 Agent → LangChain
""")
    finally:
        cleanup()