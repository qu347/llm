"""
================================================================
LangChain RAG：用框架实现检索增强生成
================================================================

🎯 本教程目标：

用 LangChain 实现一个完整的 RAG 系统，并与手写版本对比。

回顾手写 RAG（04_memory_and_planning/02_rag_basics.py）：
- 手写分块逻辑
- 手写向量化（用字符频率模拟）
- 手写向量搜索（余弦相似度）
- 手写检索 + LLM 生成

LangChain RAG：
- 用 TextSplitter 分块（更智能的分块策略）
- 用 Embedding 模型向量化（真正的语义理解）
- 用 VectorStore 存储和检索（ChromaDB）
- 用 Chain 串联整个流程

================================================================

📐 LangChain RAG 的流程：

  ┌──────────────────────────────────────────────────────┐
  │                    离线准备阶段                        │
  │                                                      │
  │  文档 → TextSplitter → Embedding Model → VectorStore │
  │                                                      │
  │  TextSplitter: 更智能的分块（按句子/段落/语义）         │
  │  Embedding Model: 真正的语义向量（1536维）             │
  │  VectorStore: 专业的向量数据库（ChromaDB）             │
  └──────────────────────────────────────────────────────┘

  ┌──────────────────────────────────────────────────────┐
  │                    在线查询阶段                        │
  │                                                      │
  │  问题 → Retriever → Context → Prompt → LLM → 回答    │
  │                                                      │
  │  Retriever: 自动检索最相关的文档                       │
  │  Context: 将检索结果作为上下文                         │
  │  Prompt: 基于上下文回答问题                            │
  └──────────────────────────────────────────────────────┘

================================================================

运行前请先安装：
  pip install langchain langchain-openai langchain-community chromadb -i https://pypi.tuna.tsinghua.edu.cn/simple

chromadb 是一个轻量级向量数据库，适合本地开发和学习
"""

import os
import tempfile
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.documents import Document
from langchain_core.runnables import RunnablePassthrough
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma


# ============================================================
# API 配置
# ============================================================

XIAOMI_API_KEY = "tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu"
XIAOMI_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"
XIAOMI_MODEL = "mimo-v2.5-pro"


def get_llm():
    """创建 LLM 实例"""
    return ChatOpenAI(
        model=XIAOMI_MODEL,
        api_key=XIAOMI_API_KEY,
        base_url=XIAOMI_BASE_URL,
        temperature=0.3,
    )


def get_embeddings():
    """
    创建 Embedding 实例

    注意：小米 MiMo API 不支持 Embedding 接口（只支持 Chat），
    所以这里使用本地 HuggingFace 模型，完全离线运行，无需外部 API。
    首次运行会自动下载模型（约 90MB），之后从本地缓存加载。
    """
    from langchain_community.embeddings import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


# ============================================================
# 第一部分：文档加载（Document Loaders）
# ============================================================

def demo_document_loaders():
    """
    LangChain 的文档加载器

    手写方式：手动读取文件内容
    LangChain：内置 100+ 种文档加载器
    """
    print("=" * 60)
    print("  1. 文档加载（Document Loaders）")
    print("=" * 60)

    print("""
  📄 LangChain 支持的文档类型：

  ┌─────────────────────┬────────────────────────────────┐
  │     文档类型          │     加载器                      │
  ├─────────────────────┼────────────────────────────────┤
  │ TXT 纯文本           │ TextLoader                     │
  │ PDF                  │ PyPDFLoader / PDFPlumberLoader  │
  │ Word                 │ Docx2txtLoader                 │
  │ CSV                  │ CSVLoader                      │
  │ HTML 网页            │ UnstructuredHTMLLoader         │
  │ Markdown             │ UnstructuredMarkdownLoader     │
  │ 网页爬取              │ WebBaseLoader / CheerioLoader  │
  │ Notion               │ NotionDirectoryLoader          │
  │ GitHub               │ GitLoader                      │
  └─────────────────────┴────────────────────────────────┘
    """)

    # ----- 真实执行：创建 Document 对象 -----
    print("  🔧 真实演示：创建 LangChain Document 对象")

    documents = [
        Document(
            page_content="Python 是一种高级编程语言，由 Guido van Rossum 于 1991 年创建。"
                         "Python 以简洁易读的语法著称，广泛应用于 Web 开发、数据科学、人工智能等领域。",
            metadata={"source": "Python 百科", "page": 1}
        ),
        Document(
            page_content="Rust 是一种系统编程语言，由 Mozilla 研究院开发，2015 年发布 1.0 版本。"
                         "Rust 以内存安全和高性能著称，无需垃圾回收器即可保证内存安全。",
            metadata={"source": "Rust 百科", "page": 1}
        ),
        Document(
            page_content="AI Agent（智能体）是能够感知环境、做出决策并采取行动来完成目标的系统。"
                         "现代 AI Agent 通常基于大语言模型（LLM），具备推理、规划和使用工具的能力。",
            metadata={"source": "AI Agent 概述", "page": 1}
        ),
        Document(
            page_content="LangChain 是最流行的 LLM 应用开发框架。它提供了统一的接口来调用不同的 LLM，"
                         "内置了 Agent、RAG、Memory 等常用组件，拥有庞大的社区和丰富的生态。",
            metadata={"source": "LangChain 介绍", "page": 1}
        ),
        Document(
            page_content="LlamaIndex 是一个专注于数据连接和检索增强生成（RAG）的框架。"
                         "它能将各种数据源（文档、数据库、API）连接到 LLM，特别适合构建知识问答系统。",
            metadata={"source": "LlamaIndex 介绍", "page": 1}
        ),
    ]

    print(f"\n  加载了 {len(documents)} 个文档：")
    for doc in documents:
        print(f"    📄 来源: {doc.metadata['source']}")
        print(f"       内容: {doc.page_content[:60]}...")
        print(f"       类型: {type(doc).__name__}（LangChain 标准文档对象）")

    print(f"\n  💡 Document 对象的属性：")
    print(f"     .page_content → 文本内容（str）")
    print(f"     .metadata     → 元数据（dict，来源、页码等）")

    return documents


# ============================================================
# 第二部分：文本分块（Text Splitters）
# ============================================================

def demo_text_splitters(documents):
    """
    LangChain 的文本分块器

    手写方式：按字符数简单切割（我们的 chunk_text 函数）
    LangChain：多种智能分块策略
    """
    print("\n" + "=" * 60)
    print("  2. 文本分块（Text Splitters）")
    print("=" * 60)

    print("""
  ✂️ LangChain 的分块策略：

  ┌──────────────────────────┬─────────────────────────────────┐
  │     分块器                 │     特点                         │
  ├──────────────────────────┼─────────────────────────────────┤
  │ CharacterTextSplitter    │ 按字符数分块（最简单）             │
  │ RecursiveCharacter...    │ 递归按分隔符分块（推荐 ⭐）        │
  │ TokenTextSplitter        │ 按 Token 数分块                  │
  │ MarkdownTextSplitter     │ 按 Markdown 标题分块             │
  │ PythonCodeTextSplitter   │ 按 Python 代码结构分块            │
  │ RecursiveJsonSplitter    │ 按 JSON 结构分块                 │
  └──────────────────────────┴─────────────────────────────────┘
    """)

    # ----- 真实执行 -----
    print("  🔧 真实演示：RecursiveCharacterTextSplitter（推荐 ⭐）")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=80,         # 每块最大字符数
        chunk_overlap=20,      # 重叠字符数
        separators=["\n\n", "\n", "。", "！", "？", "，", " "],  # 中文优化分隔符
        length_function=len,
    )

    chunks = splitter.split_documents(documents)

    print(f"\n  原始文档数: {len(documents)} 个")
    print(f"  分块后数量: {len(chunks)} 块")
    print(f"  chunk_size=80, chunk_overlap=20\n")

    for i, chunk in enumerate(chunks):
        print(f"  块{i+1}: [{chunk.metadata['source']}] {chunk.page_content}")

    print(f"\n  💡 RecursiveCharacterTextSplitter 的工作方式：")
    print(f"     1. 先尝试按 '\\n\\n'（段落）分割")
    print(f"     2. 如果段落太大，按 '\\n'（换行）分割")
    print(f"     3. 如果还是太大，按 '。'（句号）分割")
    print(f"     4. 最后按 ''（字符）分割")
    print(f"     这样能最大程度保持文本的语义完整性！")

    return chunks


# ============================================================
# 第三部分：Embedding + VectorStore（向量化 + 向量数据库）
# ============================================================

def demo_embedding_and_vectorstore(chunks):
    """
    LangChain 的 Embedding 和 VectorStore

    手写方式：用字符频率模拟 + SimpleVectorStore
    LangChain：用真正的 Embedding 模型 + ChromaDB
    """
    print("\n" + "=" * 60)
    print("  3. Embedding + VectorStore（向量化 + 向量数据库）")
    print("=" * 60)

    print("""
  🔢 手写 vs LangChain 的向量化：

  手写方式（我们的 get_embedding_simple）：
    - 用字符频率生成 26 维向量
    - 只能做简单的字符匹配
    - 不理解语义（"高兴" 和 "快乐" 的向量差异大）

  LangChain 方式（真正的 Embedding 模型）：
    - 用深度学习模型生成 1536 维向量
    - 能理解语义（"高兴" 和 "快乐" 的向量很接近）
    - 支持多种模型和提供商
    """)

    # ----- 真实执行 -----
    print("  🔧 真实演示：创建 ChromaDB 向量数据库")

    embeddings = get_embeddings()

    # 测试 Embedding
    print("\n  📊 测试 Embedding 模型：")
    test_texts = ["AI Agent 是智能体", "AI Agent is an intelligent agent", "今天天气不错"]
    vectors = embeddings.embed_documents(test_texts)
    print(f"  模型: sentence-transformers/all-MiniLM-L6-v2（本地 HuggingFace 模型）")
    print(f"  向量维度: {len(vectors[0])}")
    for text, vec in zip(test_texts, vectors):
        print(f"  '{text}' → [{vec[0]:.4f}, {vec[1]:.4f}, {vec[2]:.4f}, ...] ({len(vec)}维)")

    # 计算语义相似度（用余弦相似度）
    import numpy as np
    def cosine_similarity(a, b):
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

    print(f"\n  📊 语义相似度计算：")
    sim_12 = cosine_similarity(vectors[0], vectors[1])
    sim_13 = cosine_similarity(vectors[0], vectors[2])
    sim_23 = cosine_similarity(vectors[1], vectors[2])
    print(f"  'AI Agent 是智能体' vs 'AI Agent is an intelligent agent': {sim_12:.4f} ← 同义句，高相似度")
    print(f"  'AI Agent 是智能体' vs '今天天气不错':                     {sim_13:.4f} ← 不同话题，低相似度")
    print(f"  'AI Agent is an intelligent agent' vs '今天天气不错':       {sim_23:.4f} ← 不同话题，低相似度")

    # 创建 ChromaDB 向量数据库
    print(f"\n  🔧 创建 ChromaDB 向量数据库：")
    persist_dir = os.path.join(tempfile.gettempdir(), "langchain_demo_chroma")
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=persist_dir,
    )
    print(f"  ✅ 向量数据库创建成功！")
    print(f"  📁 持久化目录: {persist_dir}")
    print(f"  📄 文档块数: {len(chunks)}")

    # 检索测试
    print(f"\n  🔍 检索测试：")
    queries = [
        "什么是 AI Agent？",
        "哪个框架适合做 RAG？",
        "Python 语言有什么特点？",
    ]
    for query in queries:
        results = vectorstore.similarity_search_with_score(query, k=2)
        print(f"\n  查询: '{query}'")
        for doc, score in results:
            print(f"    📄 [{doc.metadata['source']}] 相似度={score:.4f}")
            print(f"       {doc.page_content[:60]}...")

    return vectorstore


# ============================================================
# 第四部分：完整的 LangChain RAG Chain
# ============================================================

def demo_rag_chain(vectorstore):
    """
    用 LangChain 组装完整的 RAG 流程

    这是本教程的核心！
    """
    print("\n" + "=" * 60)
    print("  4. 完整的 LangChain RAG Chain")
    print("=" * 60)

    print("""
  🔗 LangChain RAG 的三种实现方式：

  方式1：基础 RAG（手动组装 Retriever + LLM）
  方式2：LCEL RAG（用 | 管道符，推荐 ⭐）
  方式3：内置 RAG Chain（开箱即用）
    """)

    llm = get_llm()
    retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

    # ----- 方式1：基础 RAG -----
    print("  📝 方式1：基础 RAG（手动组装）")
    query = "什么是 AI Agent？它有什么能力？"
    relevant_docs = retriever.invoke(query)
    context = "\n".join([doc.page_content for doc in relevant_docs])

    response = llm.invoke(f"请根据以下参考资料回答用户的问题。如果资料中没有相关信息，请如实说明。\n\n参考资料：\n{context}\n\n问题：{query}")
    print(f"  查询: {query}")
    print(f"  检索到 {len(relevant_docs)} 个相关文档块")
    print(f"  回答: {response.content}")

    # ----- 方式2：LCEL RAG（推荐 ⭐） -----
    print("\n  📝 方式2：LCEL RAG（用 | 管道符，推荐 ⭐）")

    prompt = ChatPromptTemplate.from_template("""请根据以下参考资料回答用户的问题。
如果参考资料中没有相关信息，请如实说明，不要编造。

参考资料：
{context}

用户问题：{question}""")

    def format_docs(docs):
        return "\n\n".join([doc.page_content for doc in docs])

    # 用 | 管道符组装 RAG Chain ⭐
    rag_chain = (
        {
            "context": retriever | format_docs,    # 检索 → 格式化
            "question": RunnablePassthrough(),      # 直接传递问题
        }
        | prompt     # 填充模板
        | llm        # 调用 LLM
        | StrOutputParser()  # 提取文本
    )

    queries = [
        "LlamaIndex 框架的主要功能是什么？",
        "Python 语言是什么时候创建的？",
        "Rust 语言有什么优势？",
    ]
    for q in queries:
        answer = rag_chain.invoke(q)
        print(f"\n  查询: {q}")
        print(f"  回答: {answer}")

    # ----- 方式3：内置 RAG Chain -----
    print("\n  📝 方式3：内置 RAG Chain（create_retrieval_chain）")

    from langchain.chains import create_retrieval_chain
    from langchain.chains.combine_documents import create_stuff_documents_chain

    prompt3 = ChatPromptTemplate.from_template(
        "请根据以下参考资料回答问题。如果资料中没有相关信息，请如实说明。\n\n{context}\n\n问题：{input}"
    )
    document_chain = create_stuff_documents_chain(llm, prompt3)
    rag_chain3 = create_retrieval_chain(retriever, document_chain)

    queries3 = [
        "什么是 AI Agent？",
        "Python 是谁创造的？",
    ]
    for q in queries3:
        result = rag_chain3.invoke({"input": q})
        print(f"\n  查询: {q}")
        print(f"  回答: {result['answer']}")


# ============================================================
# 第五部分：手写 RAG vs LangChain RAG 对比
# ============================================================

def demo_comparison():
    """手写 RAG vs LangChain RAG 完整对比"""
    print("\n" + "=" * 60)
    print("  5. 手写 RAG vs LangChain RAG 对比")
    print("=" * 60)

    print("""
  📊 代码量对比：

  ┌─────────────────┬─────────────────┬─────────────────┐
  │     步骤          │   手写方式       │  LangChain 方式  │
  ├─────────────────┼─────────────────┼─────────────────┤
  │ 文档加载          │ 手动读文件       │ TextLoader 1行   │
  │ 文档分块          │ chunk_text 15行  │ Splitter 2行     │
  │ 向量化            │ 字符频率（不准确）│ Embeddings 2行   │
  │ 向量存储          │ SimpleStore 40行 │ Chroma 2行       │
  │ 向量检索          │ 遍历+余弦 20行   │ retriever 1行    │
  │ 生成回答          │ 手动拼 prompt    │ Chain 1行        │
  │ 总计              │ ~100 行          │ ~15 行           │
  └─────────────────┴─────────────────┴─────────────────┘

  🔍 功能对比：

  ┌─────────────────┬─────────────────┬─────────────────┐
  │     功能          │   手写方式       │  LangChain 方式  │
  ├─────────────────┼─────────────────┼─────────────────┤
  │ 分块策略          │ 按字符数切割     │ 多种智能策略     │
  │ 向量质量          │ 字符频率（差）   │ 深度学习（好）    │
  │ 搜索效率          │ O(n) 遍历       │ HNSW 索引（快）  │
  │ 持久化            │ ❌ 内存中        │ ✅ 磁盘存储      │
  │ 元数据过滤        │ ❌ 不支持        │ ✅ 支持          │
  │ 切换模型          │ 改很多代码       │ 改一个参数       │
  │ 适用场景          │ 学习原理         │ 生产开发         │
  └─────────────────┴─────────────────┴─────────────────┘

  💡 结论：
  - 手写方式帮助你理解 RAG 的底层原理
  - LangChain 帮助你快速构建高质量的 RAG 系统
  - 两者结合 = 既懂原理，又能高效开发
    """)


# ============================================================
# 第六部分：进阶 RAG 技巧
# ============================================================

def demo_advanced_rag():
    """进阶 RAG 技巧"""
    print("\n" + "=" * 60)
    print("  6. 进阶 RAG 技巧")
    print("=" * 60)

    print("""
  🚀 基础 RAG 的问题和改进方向：

  问题1：检索不准确
  ├── 解决：使用 MMR（最大边际相关性）检索
  │   retriever = vectorstore.as_retriever(
  │       search_type="mmr",  # 增加结果多样性
  │       search_kwargs={"k": 5, "fetch_k": 20},
  │   )
  └── 解决：使用混合检索（向量 + 关键词）
      ensemble_retriever = EnsembleRetriever(
          retrievers=[bm25_retriever, vector_retriever],
          weights=[0.5, 0.5],
      )

  问题2：上下文太长，LLM 处理不了
  └── 解决：使用 Map-Reduce / Refine 策略

  问题3：多轮对话中 RAG 不知道上下文
  └── 解决：将历史对话融入检索查询
      用 LLM 将 follow-up 问题转为独立问题
      "它有什么优点？" → "AI Agent 有什么优点？"

  问题4：检索结果包含无关信息
  └── 解决：使用 Reranker（重排序）
      先检索 20 个候选，再用模型精选 Top 3
    """)

    print("""
  🎯 RAG 优化清单：

  ✅ 分块策略优化：
     - 尝试不同的 chunk_size（200-1000）
     - 使用重叠（overlap）保持上下文
     - 按文档结构分块（Markdown 标题、代码块等）

  ✅ 检索优化：
     - 调整 top_k（太多会引入噪音，太少会遗漏）
     - 使用 MMR 增加多样性
     - 使用混合检索（向量 + BM25）

  ✅ 生成优化：
     - 优化 Prompt（明确指示只用提供的资料）
     - 添加引用来源
     - 处理"无相关信息"的情况

  ✅ 评估：
     - 建立测试用例集
     - 测量检索准确率（Retrieval Precision）
     - 测量回答质量（用 LLM-as-Judge）
    """)


# ============================================================
# 运行
# ============================================================

if __name__ == "__main__":
    # 第一部分：文档加载
    documents = demo_document_loaders()

    # 第二部分：文本分块
    chunks = demo_text_splitters(documents)

    # 第三部分：向量化 + 向量数据库
    vectorstore = demo_embedding_and_vectorstore(chunks)

    # 第四部分：完整的 RAG Chain
    demo_rag_chain(vectorstore)

    # 第五部分：对比总结
    demo_comparison()

    # 第六部分：进阶技巧
    demo_advanced_rag()


"""
================================================================
📝 学习要点总结

1. LangChain RAG 的核心组件：
   - Document Loaders：加载各种格式的文档
   - Text Splitters：智能分块（推荐 RecursiveCharacterTextSplitter）
   - Embeddings：真正的语义向量（不是字符频率）
   - Vector Stores：专业的向量数据库（推荐 ChromaDB）
   - Retrievers：统一的检索接口
   - Chains：将组件串联成完整的 RAG 流程

2. 三种 RAG 实现方式：
   - 基础 RAG：手动组装（最灵活）
   - LCEL RAG：用 | 管道符（推荐，最优雅）
   - 内置 RAG Chain：开箱即用（最简单）

3. 进阶优化方向：
   - 分块策略：按文档结构分块
   - 检索策略：MMR、混合检索、Reranker
   - 生成策略：Prompt 优化、引用来源
   - 评估：建立测试集、测量准确率

4. 下一步：
   - 安装并运行本教程的代码
   - 尝试用 LangChain 重构 02_rag_basics.py
   - 学习 LlamaIndex（另一个流行的 RAG 框架）

================================================================
"""