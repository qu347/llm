"""
================================================================
LlamaIndex 基础入门：专为 RAG 设计的框架
================================================================

🎯 什么是 LlamaIndex？

LlamaIndex（原名 GPT Index）是专注于数据连接和检索的 LLM 框架。
与 LangChain 的"通用框架"定位不同，LlamaIndex 的核心聚焦在：

- 数据连接：连接各种数据源（文件、数据库、API 等）
- 数据索引：高效地组织和索引数据
- 数据检索：智能地检索最相关的信息
- 查询引擎：将检索结果与 LLM 结合生成回答

LlamaIndex vs LangChain：
┌─────────────────┬─────────────────────┬─────────────────────┐
│     特性         │    LangChain         │    LlamaIndex        │
├─────────────────┼─────────────────────┼─────────────────────┤
│  定位            │ 通用 LLM 应用框架    │ 数据连接和检索框架   │
│  核心优势        │ Agent、Chain、生态   │ RAG、索引、查询引擎  │
│  Agent 能力      │ 强（多种 Agent 类型）│ 较弱（基础 Agent）    │
│  RAG 能力        │ 好                   │ 非常强（专精）⭐      │
│  数据连接        │ 中等                 │ 非常丰富（LlamaHub） │
│  学习曲线        │ 中等                 │ 较低（RAG 场景）     │
│  社区            │ 最大                 │ 大且活跃             │
└─────────────────┴─────────────────────┴─────────────────────┘

💡 建议：
- 如果主要做 RAG → 用 LlamaIndex
- 如果主要做 Agent → 用 LangChain
- 如果两者都做 → 可以混合使用

================================================================

📦 LlamaIndex 的核心概念：

┌─────────────────────────────────────────────────────────┐
│                  LlamaIndex                              │
│                                                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────┐   │
│  │ Readers  │  │  Index   │  │  Query Engine        │   │
│  │ 数据读取  │  │  索引层   │  │  查询引擎            │   │
│  └──────────┘  └──────────┘  └──────────────────────┘   │
│                                                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────┐   │
│  │ Ingestion│  │ Retriever│  │  Response Synthesizer│   │
│  │ 数据摄取  │  │  检索器   │  │  回答合成器           │   │
│  └──────────┘  └──────────┘  └──────────────────────┘   │
│                                                          │
│  ┌──────────────────────────────────────────────────┐    │
│  │           Settings (全局配置)                      │    │
│  └──────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘

================================================================
"""

# ============================================================
# 安装说明
# ============================================================
# 运行前请先安装：
#   pip install llama-index llama-index-llms-openai llama-index-embeddings-openai
#   pip install rich
#
# 如果使用国内镜像：
#   pip install llama-index -i https://pypi.tuna.tsinghua.edu.cn/simple
#
# 核心包说明：
#   llama-index              核心框架
#   llama-index-llms-openai  OpenAI 兼容的 LLM 集成
#   llama-index-embeddings-openai  OpenAI 兼容的 Embedding 集成

# ============================================================
# API 配置 + LlamaIndex 全局设置
# ============================================================

import os
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

from llama_index.core import Settings
from llama_index.llms.openai import OpenAI
from llama_index.llms.openai import utils as openai_utils
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

from rich.console import Console
from rich.syntax import Syntax
from rich.panel import Panel
from rich.markdown import Markdown
from rich.rule import Rule

console = Console()

XIAOMI_API_KEY = "tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu"
XIAOMI_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"
XIAOMI_MODEL = "mimo-v2.5-pro"

# 注册自定义模型到 LlamaIndex 的已知模型列表，避免报错
openai_utils.ALL_AVAILABLE_MODELS[XIAOMI_MODEL] = 128000

# 注册自定义模型到 tiktoken，避免 tokenizer 查找报错
import tiktoken
tiktoken.model.MODEL_TO_ENCODING[XIAOMI_MODEL] = "cl100k_base"

# 配置全局 LLM（小米 MiMo API，OpenAI 兼容）
# max_tokens 显式设置后，LlamaIndex 不再尝试用 tiktoken 查找模型的 tokenizer
Settings.llm = OpenAI(
    model=XIAOMI_MODEL,
    api_key=XIAOMI_API_KEY,
    api_base=XIAOMI_BASE_URL,
    temperature=0.3,
    max_tokens=512,
    is_chat_model=True,
)

# 配置全局 Embedding（本地 HuggingFace 模型，无需 API）
Settings.embed_model = HuggingFaceEmbedding(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
)


def truncate(text: str, max_len: int = 200) -> str:
    """截断过长的回答，避免模型幻觉污染输出"""
    text = text.strip()
    if len(text) <= max_len:
        return text
    return text[:max_len] + "..."


def show_code(code: str, title: str = "Python"):
    """用 rich 语法高亮展示代码"""
    syntax = Syntax(code, "python", theme="monokai", line_numbers=False, word_wrap=True)
    console.print(Panel(syntax, title=title, border_style="cyan", expand=True))


def show_text(text: str):
    """用 rich 展示 Markdown 格式的文本"""
    console.print(Markdown(text))


# ============================================================
# 第一部分：LlamaIndex 核心概念
# ============================================================

def demo_core_concepts():
    """
    LlamaIndex 的核心概念
    
    理解这些概念是使用 LlamaIndex 的基础
    """
    console.print(Rule("  1. LlamaIndex 核心概念", style="bold magenta"))
    
    show_text("""
🧱 **LlamaIndex 的核心概念：**

1. **Document（文档）**
   - LlamaIndex 的基本数据单元
   - 包含文本内容和元数据
   - 对应 LangChain 的 Document

2. **Node（节点）**
   - Document 被分割后的片段
   - 包含文本、元数据、以及与其他 Node 的关系
   - 对应 LangChain 的 Document（分块后）

3. **Index（索引）**
   - 数据的组织方式，决定了如何检索
   - 多种索引类型，适用于不同场景

4. **Query Engine（查询引擎）**
   - 接收查询，返回回答
   - 内部包含：检索 → 上下文构建 → LLM 生成

5. **Retriever（检索器）**
   - 负责从索引中检索相关节点
   - 对应 LangChain 的 Retriever
""")
    
    show_text("""
📐 **LlamaIndex 的工作流程：**

```
┌──────────────────────────────────────────────────────┐
│                    数据摄取（Ingestion）               │
│                                                      │
│  数据源 → Reader → Documents → Node Parser → Nodes   │
│                                                      │
│  Reader: 读取各种格式的数据                            │
│  Node Parser: 将 Document 分割为 Node                │
└──────────────────────────────────────────────────────┘
                        ↓
┌──────────────────────────────────────────────────────┐
│                    索引构建（Indexing）                │
│                                                      │
│  Nodes → Embedding → Index（索引结构）                 │
│                                                      │
│  Index 类型：                                        │
│  - VectorIndex: 向量索引（最常用 ⭐）                  │
│  - SummaryIndex: 摘要索引（遍历所有节点）              │
│  - TreeIndex: 树索引（层次化检索）                    │
│  - KeywordTableIndex: 关键词索引                     │
└──────────────────────────────────────────────────────┘
                        ↓
┌──────────────────────────────────────────────────────┐
│                    查询（Querying）                    │
│                                                      │
│  Query → Retriever → Node Postprocessor → Synthesizer│
│                                                      │
│  Retriever: 检索相关节点                              │
│  Postprocessor: 过滤、重排序                          │
│  Synthesizer: 将节点内容合成最终回答                   │
└──────────────────────────────────────────────────────┘
```
""")


# ============================================================
# 第二部分：Document 和 Node
# ============================================================

def demo_documents_and_nodes():
    """
    LlamaIndex 的 Document 和 Node
    
    这是数据的基本单元
    """
    console.print(Rule("  2. Document 和 Node", style="bold magenta"))
    
    show_text("📄 **Document（文档）：**")
    
    show_code('''from llama_index.core import Document

# 方式1：从文本创建
doc = Document(
    text="Python 是一种高级编程语言...",
    metadata={"source": "Python 百科", "page": 1},
)

# 方式2：从文件加载（使用 SimpleDirectoryReader）
from llama_index.core import SimpleDirectoryReader

# 加载单个文件
reader = SimpleDirectoryReader(input_files=["data.txt"])
documents = reader.load_data()

# 加载整个目录
reader = SimpleDirectoryReader(input_dir="./documents")
documents = reader.load_data()

# 支持的文件格式：txt, pdf, docx, csv, json, md 等
# SimpleDirectoryReader 会自动识别文件类型''', title="Document 示例")
    
    show_text("🧩 **Node（节点）：**")
    
    show_code('''from llama_index.core.node_parser import SentenceSplitter

# 创建分块器
splitter = SentenceSplitter(
    chunk_size=200,      # 每块最大字符数
    chunk_overlap=50,    # 重叠字符数
)

# 将 Document 分割为 Node
nodes = splitter.get_nodes_from_documents(documents)

# 每个 Node 包含：
# - text: 文本内容
# - metadata: 元数据（继承自 Document）
# - relationships: 与其他 Node 的关系
# - embedding: 向量（索引时生成）

print(f"文档数量: {len(documents)}")
print(f"节点数量: {len(nodes)}")
print(f"节点内容: {nodes[0].text[:100]}")''', title="Node 示例")
    
    # 实际演示
    console.print("\n  🔧 实际演示（使用真实 LlamaIndex）：", style="bold yellow")
    
    from llama_index.core import Document
    from llama_index.core.node_parser import SentenceSplitter

    # 创建 LlamaIndex Document
    doc = Document(
        text="Python 是一种高级编程语言，由 Guido van Rossum 于 1991 年创建。"
             "Python 以简洁易读的语法著称。"
             "Python 广泛应用于 Web 开发、数据科学、人工智能等领域。"
             "Python 的设计哲学强调代码的可读性和简洁性。",
        metadata={"source": "Python 百科"},
    )
    
    # 使用 SentenceSplitter 分块
    splitter = SentenceSplitter(chunk_size=100, chunk_overlap=20)
    nodes = splitter.get_nodes_from_documents([doc])
    
    console.print(f"  文档数量: 1")
    console.print(f"  节点数量: {len(nodes)}")
    for i, node in enumerate(nodes):
        console.print(f"    节点{i}: [green]{node.text}[/green]")


# ============================================================
# 第三部分：Index 类型
# ============================================================

def demo_index_types():
    """
    LlamaIndex 的索引类型
    
    不同的索引类型适用于不同的场景
    """
    console.print(Rule("  3. Index 类型", style="bold magenta"))
    
    show_text("""
📊 **LlamaIndex 的索引类型：**

| 索引类型 | 特点和适用场景 |
|---------|--------------|
| **VectorStoreIndex** ⭐ | 最常用！基于向量相似度检索，适合语义搜索、问答系统 |
| **SummaryIndex** | 遍历所有节点生成摘要，适合文档总结、全局问答 |
| **TreeIndex** | 构建树状层次结构，适合层次化文档、多级摘要 |
| **KeywordTableIndex** | 基于关键词匹配，适合精确关键词搜索 |
| **KnowledgeGraphIndex** | 知识图谱索引，适合实体关系查询 |
""")

    # 准备测试文档和查询
    from llama_index.core import Document

    documents = [
        Document(
            text="Python 是一种高级编程语言，由 Guido van Rossum 于 1991 年创建。"
                 "Python 以简洁易读的语法著称，广泛应用于 Web 开发、数据科学、人工智能等领域。",
            metadata={"source": "Python 百科"},
        ),
        Document(
            text="JavaScript 是 Web 开发的核心语言，最初由 Brendan Eich 于 1995 年创建。"
                 "JavaScript 可以在浏览器和服务器端（Node.js）运行，是全栈开发的重要工具。",
            metadata={"source": "JavaScript 百科"},
        ),
        Document(
            text="机器学习是人工智能的一个分支，通过算法让计算机从数据中学习规律。"
                 "常见的机器学习方法包括监督学习、无监督学习和强化学习。"
                 "深度学习是机器学习的一个子集，使用多层神经网络处理复杂数据。",
            metadata={"source": "AI 百科"},
        ),
    ]

    test_query = "Python 是什么？"

    # ---- 1. VectorStoreIndex（向量索引）----
    console.print("\n  📝 [bold yellow]1. VectorStoreIndex（向量索引）⭐ 最常用[/bold yellow]")
    console.print("     基于向量相似度检索，适合语义搜索、问答系统\n", style="dim")

    from llama_index.core import VectorStoreIndex

    vector_index = VectorStoreIndex.from_documents(documents)
    vector_query_engine = vector_index.as_query_engine()
    vector_response = vector_query_engine.query(test_query)

    console.print(f"     查询: [cyan]{test_query}[/cyan]")
    console.print(f"     回答: [green]{truncate(vector_response.response)}[/green]")
    console.print(f"     检索到节点数: {len(vector_response.source_nodes)}")
    for i, node in enumerate(vector_response.source_nodes):
        console.print(f"       节点{i} 相似度: {node.score:.4f}, 来源: {node.node.metadata.get('source', '未知')}")

    # ---- 2. SummaryIndex（摘要索引）----
    console.print("\n  📝 [bold yellow]2. SummaryIndex（摘要索引）[/bold yellow]")
    console.print("     遍历所有节点生成摘要，适合文档总结、全局问答\n", style="dim")

    from llama_index.core import SummaryIndex

    summary_index = SummaryIndex.from_documents(documents)
    summary_query_engine = summary_index.as_query_engine()
    summary_response = summary_query_engine.query(test_query)

    console.print(f"     查询: [cyan]{test_query}[/cyan]")
    console.print(f"     回答: [green]{truncate(summary_response.response)}[/green]")
    console.print(f"     检索到节点数: {len(summary_response.source_nodes)}（遍历所有节点）")

    # ---- 3. TreeIndex（树索引）----
    console.print("\n  📝 [bold yellow]3. TreeIndex（树索引）[/bold yellow]")
    console.print("     构建树状层次结构，适合层次化文档、多级摘要\n", style="dim")

    from llama_index.core import TreeIndex

    tree_index = TreeIndex.from_documents(documents)
    tree_query_engine = tree_index.as_query_engine()
    tree_response = tree_query_engine.query(test_query)

    console.print(f"     查询: [cyan]{test_query}[/cyan]")
    console.print(f"     回答: [green]{truncate(tree_response.response)}[/green]")

    # ---- 4. KeywordTableIndex（关键词索引）----
    console.print("\n  📝 [bold yellow]4. KeywordTableIndex（关键词索引）[/bold yellow]")
    console.print("     基于关键词匹配，适合精确关键词搜索\n", style="dim")

    from llama_index.core import KeywordTableIndex

    keyword_index = KeywordTableIndex.from_documents(documents)
    keyword_query_engine = keyword_index.as_query_engine()
    keyword_response = keyword_query_engine.query(test_query)

    console.print(f"     查询: [cyan]{test_query}[/cyan]")
    console.print(f"     回答: [green]{truncate(keyword_response.response)}[/green]")

    # ---- 总结对比 ----
    console.print("\n  📊 [bold]索引类型对比总结：[/bold]")
    show_text("""
| 索引类型 | 回答特点 | 适用场景 |
|---------|---------|---------|
| **VectorStoreIndex** ⭐ | 找到最相关的节点回答 | 语义搜索、问答系统（默认选择）|
| **SummaryIndex** | 综合所有节点回答 | 文档总结、全局问答 |
| **TreeIndex** | 层次化检索回答 | 层次化文档、多级摘要 |
| **KeywordTableIndex** | 关键词匹配回答 | 精确关键词搜索 |

💡 **建议：** 不确定用什么时，选 **VectorStoreIndex** ⭐
""")


# ============================================================
# 第四部分：Query Engine（查询引擎）
# ============================================================

def demo_query_engine():
    """
    LlamaIndex 的查询引擎
    
    查询引擎 = Retriever + Response Synthesizer
    """
    console.print(Rule("  4. Query Engine（查询引擎）", style="bold magenta"))
    
    show_text("""
🔍 **Query Engine 的工作流程：**

```
用户问题
    ↓
Retriever（检索相关节点）
    ↓
Node Postprocessor（过滤、重排序）
    ↓
Response Synthesizer（合成回答）
    ↓
最终回答
```
""")
    
    console.print("  📝 代码示例：", style="bold yellow")
    
    show_code('''from llama_index.core import VectorStoreIndex, SimpleDirectoryReader

# 创建索引
documents = SimpleDirectoryReader("./documents").load_data()
index = VectorStoreIndex.from_documents(documents)

# 方式1：直接查询（最简单）
query_engine = index.as_query_engine()
response = query_engine.query("什么是AI Agent？")
print(response.response)           # 回答文本
print(response.source_nodes)       # 检索到的节点（含相似度分数）

# 方式2：自定义查询引擎
query_engine = index.as_query_engine(
    similarity_top_k=5,            # 检索 Top 5 个节点
    response_mode="compact",       # 回答模式
    streaming=True,                # 流式输出
)

# 方式3：流式查询
query_engine = index.as_query_engine(streaming=True)
response = query_engine.query("什么是AI Agent？")
for text in response.response_gen:
    print(text, end="", flush=True)''', title="Query Engine 示例")
    
    show_text("""
📊 **Response Mode（回答模式）：**

| 模式 | 说明 |
|-----|------|
| **compact** ⭐ | 将所有节点压缩到一个 prompt 中 |
| **refine** | 逐个节点精炼回答（迭代改进） |
| **tree_summarize** | 用树结构层次化总结 |
| **simple_summarize** | 简单拼接所有节点内容 |
| **accumulate** | 分别对每个节点生成回答，最后合并 |

💡 **建议：**
- 一般问答：compact（效率高，质量好）
- 长文档总结：tree_summarize
- 需要高精度：refine（逐节点精炼）
""")

    # 实际演示
    console.print("\n  🔧 实际演示（使用真实 LlamaIndex）：", style="bold yellow")

    from llama_index.core import Document, VectorStoreIndex

    documents = [
        Document(
            text="Python 是一种高级编程语言，由 Guido van Rossum 于 1991 年创建。"
                 "Python 以简洁易读的语法著称，广泛应用于 Web 开发、数据科学、人工智能等领域。",
            metadata={"source": "Python 百科"},
        ),
        Document(
            text="机器学习是人工智能的一个分支，通过算法让计算机从数据中学习规律。"
                 "深度学习是机器学习的一个子集，使用多层神经网络处理复杂数据。",
            metadata={"source": "AI 百科"},
        ),
    ]

    index = VectorStoreIndex.from_documents(documents)
    test_query = "Python 是什么？"

    # 方式1：默认查询（compact 模式）
    qe1 = index.as_query_engine()
    r1 = qe1.query(test_query)
    console.print(f"  [bold]方式1：默认查询（compact）[/bold]")
    console.print(f"     回答: [green]{truncate(r1.response)}[/green]")
    console.print(f"     检索节点数: {len(r1.source_nodes)}")

    # 方式2：自定义 similarity_top_k
    qe2 = index.as_query_engine(similarity_top_k=1)
    r2 = qe2.query(test_query)
    console.print(f"\n  [bold]方式2：只检索 Top 1 节点[/bold]")
    console.print(f"     回答: [green]{truncate(r2.response)}[/green]")
    console.print(f"     检索节点数: {len(r2.source_nodes)}")

    # 方式3：simple_summarize 模式
    qe3 = index.as_query_engine(response_mode="simple_summarize")
    r3 = qe3.query(test_query)
    console.print(f"\n  [bold]方式3：simple_summarize 模式[/bold]")
    console.print(f"     回答: [green]{truncate(r3.response)}[/green]")


# ============================================================
# 第五部分：Retriever（检索器）
# ============================================================

def demo_retriever():
    """
    LlamaIndex 的检索器
    
    检索器负责从索引中找到最相关的节点
    """
    console.print(Rule("  5. Retriever（检索器）", style="bold magenta"))
    
    show_text("""
🔎 **LlamaIndex 的检索器类型：**

| 检索器 | 说明 |
|-------|------|
| **VectorIndexRetriever** ⭐ | 基于向量相似度检索（默认） |
| **ListIndexRetriever** | 遍历所有节点 |
| **TreeSelectLeafRetriever** | 树结构叶子节点检索 |
| **KeywordTableRetriever** | 关键词匹配检索 |
| **KnowledgeGraphRetriever** | 知识图谱检索 |
| **AutoMergingRetriever** ⭐ | 自动合并父子节点 |
| **RecursiveRetriever** | 递归检索 |
""")
    
    console.print("  📝 代码示例：", style="bold yellow")
    
    show_code('''from llama_index.core import VectorStoreIndex

# 创建索引
index = VectorStoreIndex.from_documents(documents)

# 基础检索器
retriever = index.as_retriever(similarity_top_k=3)
nodes = retriever.retrieve("什么是AI Agent？")

for node in nodes:
    print(f"相似度: {node.score:.4f}")
    print(f"内容: {node.node.text[:100]}")
    print(f"来源: {node.node.metadata.get('source', '未知')}")''', title="Retriever 示例")
    
    show_code('''# 高级检索策略：

# 1. 混合检索（向量 + 关键词）
from llama_index.core.retrievers import QueryFusionRetriever

# 2. 自动合并检索（小块匹配 → 合并为大块返回）
from llama_index.core.retrievers import AutoMergingRetriever

# 3. 递归检索（先检索摘要，再深入细节）
from llama_index.core.retrievers import RecursiveRetriever

# 4. 路由检索（自动选择最合适的索引）
from llama_index.core.query_engine import RouterQueryEngine
from llama_index.core.selectors import LLMSingleSelector''', title="高级检索策略")

    # 实际演示
    console.print("\n  🔧 实际演示（使用真实 LlamaIndex）：", style="bold yellow")

    from llama_index.core import Document, VectorStoreIndex

    documents = [
        Document(
            text="Python 是一种高级编程语言，由 Guido van Rossum 于 1991 年创建。"
                 "Python 以简洁易读的语法著称，广泛应用于 Web 开发、数据科学、人工智能等领域。",
            metadata={"source": "Python 百科"},
        ),
        Document(
            text="JavaScript 是 Web 开发的核心语言，最初由 Brendan Eich 于 1995 年创建。"
                 "JavaScript 可以在浏览器和服务器端（Node.js）运行，是全栈开发的重要工具。",
            metadata={"source": "JavaScript 百科"},
        ),
        Document(
            text="机器学习是人工智能的一个分支，通过算法让计算机从数据中学习规律。"
                 "深度学习是机器学习的一个子集，使用多层神经网络处理复杂数据。",
            metadata={"source": "AI 百科"},
        ),
    ]

    index = VectorStoreIndex.from_documents(documents)
    test_query = "Python 是什么？"

    # 基础检索器：similarity_top_k=3
    retriever = index.as_retriever(similarity_top_k=3)
    nodes = retriever.retrieve(test_query)

    console.print(f"  [bold]检索器查询: [cyan]{test_query}[/cyan][/bold]")
    console.print(f"  [bold]检索到 {len(nodes)} 个节点：[/bold]")
    for i, node in enumerate(nodes):
        console.print(f"     节点{i}: 相似度={node.score:.4f}, 来源={node.node.metadata.get('source', '未知')}")
        console.print(f"            内容: [green]{node.node.text[:80]}...[/green]")

    # 只检索 Top 1
    retriever_top1 = index.as_retriever(similarity_top_k=1)
    nodes_top1 = retriever_top1.retrieve(test_query)
    console.print(f"\n  [bold]Top 1 检索：[/bold]")
    console.print(f"     最相关: 相似度={nodes_top1[0].score:.4f}, 来源={nodes_top1[0].node.metadata.get('source', '未知')}")


# ============================================================
# 第六部分：LlamaIndex vs LangChain RAG 对比
# ============================================================

def demo_comparison():
    """LlamaIndex vs LangChain 的 RAG 实现对比"""
    console.print(Rule("  6. LlamaIndex vs LangChain RAG 对比", style="bold magenta"))
    
    console.print("  📊 同一个 RAG 任务的代码对比：", style="bold yellow")
    
    console.print("\n  [bold]LangChain 实现（约 25 行）：[/bold]", style="dim")
    show_code('''from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

# 加载、分块
splitter = RecursiveCharacterTextSplitter(chunk_size=200)
chunks = splitter.split_documents(documents)

# 向量数据库
embeddings = OpenAIEmbeddings(...)
vectorstore = Chroma.from_documents(chunks, embeddings)
retriever = vectorstore.as_retriever()

# RAG Chain
prompt = ChatPromptTemplate.from_template(
    "根据{context}回答：{question}"
)
chain = (
    {"context": retriever, "question": RunnablePassthrough()}
    | prompt | llm | StrOutputParser()
)
answer = chain.invoke("什么是AI Agent？")''', title="LangChain RAG")
    
    console.print("\n  [bold]LlamaIndex 实现（约 10 行）⭐[/bold]", style="dim")
    show_code('''from llama_index.core import VectorStoreIndex, SimpleDirectoryReader

# 加载文档
documents = SimpleDirectoryReader("./documents").load_data()

# 创建索引（自动完成：分块 + 向量化 + 索引构建）
index = VectorStoreIndex.from_documents(documents)

# 查询
query_engine = index.as_query_engine()
response = query_engine.query("什么是AI Agent？")
print(response.response)''', title="LlamaIndex RAG ⭐")
    
    show_text("""
🔍 **核心区别：**

| 方面 | LangChain | LlamaIndex |
|-----|-----------|------------|
| RAG 代码量 | ~25 行 | ~10 行 ⭐ |
| 自动化程度 | 需要手动组装各组件 | 自动完成大部分步骤 |
| 灵活度 | 非常灵活 ⭐ | 较灵活 |
| 索引类型 | 只有向量 | 多种索引类型 ⭐ |
| 检索策略 | 基础 | 丰富 ⭐ |
| Agent 能力 | 强 ⭐ | 基础 |
| 生态集成 | 非常丰富 ⭐ | 丰富（LlamaHub） |
| 学习曲线 | 中等 | 低（RAG 场景）⭐ |

💡 **总结：**
- LlamaIndex 在 RAG 场景下更简洁、更强大
- LangChain 在 Agent 和通用场景下更灵活
- 两者可以混合使用（LlamaIndex 做 RAG，LangChain 做 Agent）
""")

    # 实际演示：用 LlamaIndex 实现 RAG（约 10 行代码）
    console.print("\n  🔧 实际演示：LlamaIndex RAG（约 10 行代码）：", style="bold yellow")

    from llama_index.core import Document, VectorStoreIndex

    documents = [
        Document(
            text="Python 是一种高级编程语言，由 Guido van Rossum 于 1991 年创建。"
                 "Python 以简洁易读的语法著称，广泛应用于 Web 开发、数据科学、人工智能等领域。",
            metadata={"source": "Python 百科"},
        ),
        Document(
            text="机器学习是人工智能的一个分支，通过算法让计算机从数据中学习规律。"
                 "深度学习是机器学习的一个子集，使用多层神经网络处理复杂数据。",
            metadata={"source": "AI 百科"},
        ),
    ]

    # 这就是 LlamaIndex 的全部代码！自动完成：分块 + 向量化 + 索引构建
    index = VectorStoreIndex.from_documents(documents)
    query_engine = index.as_query_engine()
    response = query_engine.query("Python 是什么？")

    console.print(f"  查询: [cyan]Python 是什么？[/cyan]")
    console.print(f"  回答: [green]{truncate(response.response)}[/green]")
    console.print(f"  检索节点数: {len(response.source_nodes)}")
    console.print(f"\n  [dim]👆 只用了 4 行核心代码就完成了 RAG！[/dim]")


# ============================================================
# 第七部分：LlamaIndex 生态系统
# ============================================================

def demo_ecosystem():
    """LlamaIndex 生态系统概览"""
    console.print(Rule("  7. LlamaIndex 生态系统", style="bold magenta"))
    
    show_text("""
🌐 **LlamaIndex 生态系统：**

```
┌─────────────────────────────────────────────────────────┐
│                  LlamaIndex 生态                         │
│                                                          │
│  llama-index              核心框架                        │
│  ├── Document Readers     文档读取器                      │
│  ├── Node Parsers         节点解析器（分块）               │
│  ├── Index Types          索引类型                        │
│  ├── Retrievers           检索器                          │
│  └── Query Engines        查询引擎                        │
│                                                          │
│  llama-index-llms-openai  OpenAI 兼容 LLM                │
│  llama-index-llms-anthropic  Anthropic LLM               │
│  llama-index-llms-huggingface  HuggingFace 本地模型       │
│  ...                     更多 LLM 集成                    │
│                                                          │
│  llama-index-embeddings-openai  OpenAI Embedding          │
│  llama-index-embeddings-huggingface  本地 Embedding       │
│  ...                     更多 Embedding 集成              │
│                                                          │
│  llama-index-vector-stores-chroma   ChromaDB             │
│  llama-index-vector-stores-faiss    FAISS                │
│  llama-index-vector-stores-milvus   Milvus               │
│  ...                     更多向量数据库集成               │
│                                                          │
│  LlamaHub ⭐             社区贡献的数据加载器和工具        │
│  LlamaParse              文档解析服务（PDF 等）            │
│  LlamaCloud              云服务                           │
└─────────────────────────────────────────────────────────┘
```
""")
    
    console.print("  📦 安装建议：", style="bold yellow")
    show_code('''# 最小安装
pip install llama-index

# 完整安装
pip install llama-index llama-index-llms-openai llama-index-embeddings-openai

# 本地模型
pip install llama-index llama-index-llms-huggingface llama-index-embeddings-huggingface

# 向量数据库
pip install llama-index-vector-stores-chroma''', title="安装命令")


# ============================================================
# 运行
# ============================================================

if __name__ == "__main__":
    demo_core_concepts()
    demo_documents_and_nodes()
    demo_index_types()
    demo_query_engine()
    demo_retriever()
    demo_comparison()
    demo_ecosystem()


"""
================================================================
📝 学习要点总结

1. LlamaIndex 的核心概念：
   - Document: 基本数据单元
   - Node: Document 分割后的片段
   - Index: 数据的组织方式（推荐 VectorStoreIndex）
   - Query Engine: 接收查询，返回回答
   - Retriever: 从索引中检索相关节点

2. LlamaIndex 的核心优势：
   - RAG 场景下代码最简洁（~10 行）
   - 多种索引类型（向量、摘要、树、关键词、知识图谱）
   - 丰富的检索策略（混合、自动合并、递归、路由）
   - 自动完成分块、向量化、索引构建

3. LlamaIndex vs LangChain：
   - RAG 场景 → LlamaIndex（更简洁、更强大）
   - Agent 场景 → LangChain（更灵活、更多 Agent 类型）
   - 两者可以混合使用

4. 学习路径：
   - 本教程：理解 LlamaIndex 的核心概念
   - 下一教程：用 LlamaIndex 构建完整的 RAG 系统
   - 实践：对比 LlamaIndex 和 LangChain 的 RAG 实现

5. 下一步：
   - 运行 02_llamaindex_rag.py 学习完整的 RAG 实现
   - 安装 LlamaIndex 并尝试运行代码
   - 对比 LangChain RAG（09_langchain_basics/02_langchain_rag.py）

================================================================
"""