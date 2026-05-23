"""
================================================================
RAG 基础：检索增强生成（Retrieval-Augmented Generation）
================================================================

🎯 什么是 RAG？

RAG 是让 LLM "开卷考试"的技术：
- 没有 RAG：LLM 只能用自己训练时学到的知识（闭卷）
- 有了 RAG：LLM 可以先检索相关资料，再回答问题（开卷）

为什么需要 RAG？
1. LLM 的知识有截止日期（训练数据的时间点）
2. LLM 不知道你的私有数据（公司文档、个人笔记等）
3. LLM 可能会"幻觉"（编造不存在的信息）
4. RAG 让 LLM 基于真实数据回答，更准确、更可信

================================================================

📐 RAG 的工作流程：

  ┌──────────────────────────────────────────────────────┐
  │                    离线准备阶段                        │
  │                                                      │
  │  文档 → 分块(Chunking) → 向量化(Embedding) → 向量数据库 │
  └──────────────────────────────────────────────────────┘

  ┌──────────────────────────────────────────────────────┐
  │                    在线查询阶段                        │
  │                                                      │
  │  用户问题 → 向量化 → 检索相似文档 → 拼接上下文 → LLM 回答 │
  └──────────────────────────────────────────────────────┘

================================================================
"""

import json
import math
from openai import OpenAI


# ============================================================
# API 配置
# ============================================================

XIAOMI_API_KEY = "tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu"
XIAOMI_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"
XIAOMI_MODEL = "mimo-v2.5-pro"


def get_client():
    return OpenAI(api_key=XIAOMI_API_KEY, base_url=XIAOMI_BASE_URL)


# ============================================================
# 第一部分：文档分块（Chunking）
# ============================================================

def chunk_text(text: str, chunk_size: int = 200, overlap: int = 50) -> list[str]:
    """
    将长文本分成小块
    
    为什么要分块？
    - LLM 的上下文窗口有限，不能把整本书塞进去
    - 检索时需要精确匹配，小块比大块更精准
    - 但也不能太小，太小会丢失上下文
    
    参数说明：
    - chunk_size: 每块的最大字符数
    - overlap: 相邻块的重叠字符数（保持上下文连贯）
    
    例如：chunk_size=10, overlap=3
    "Hello World Python" → ["Hello Wo", "o World P", "d Python"]
    """
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap  # 重叠部分
    return chunks


def demo_chunking():
    """演示文档分块"""
    print("=" * 60)
    print("  1. 文档分块（Chunking）")
    print("=" * 60)
    
    # 模拟一篇长文档
    document = """
    人工智能（AI）是计算机科学的一个分支，致力于创建能够执行通常需要人类智能的任务的系统。
    机器学习是 AI 的一个子领域，它使计算机能够从数据中学习，而无需显式编程。
    深度学习是机器学习的一个子集，使用多层神经网络来处理复杂的数据模式。
    自然语言处理（NLP）是 AI 的另一个重要分支，专注于让计算机理解和生成人类语言。
    大语言模型（LLM）是 NLP 领域的最新突破，通过在海量文本数据上训练获得强大的语言能力。
    AI Agent 是一种能够感知环境、做出决策并采取行动来完成目标的智能系统。
    """
    
    chunks = chunk_text(document.strip(), chunk_size=100, overlap=20)
    
    print(f"\n原文长度: {len(document)} 字符")
    print(f"分块数量: {len(chunks)} 块")
    for i, chunk in enumerate(chunks):
        print(f"\n  块{i+1}: {chunk[:60]}...")


# ============================================================
# 第二部分：向量化（Embedding）
# ============================================================

def get_embedding_simple(text: str) -> list[float]:
    """
    简化版向量化：用字符频率模拟
    
    真实项目中应该用 Embedding API：
    - OpenAI: text-embedding-3-small
    - 本地模型: sentence-transformers
    
    这里用简化版让你理解原理，不依赖额外 API
    """
    # 简单的字符频率向量（实际项目用 embedding 模型）
    # 维度 = 26（每个字母一个维度）
    vector = [0.0] * 26
    text_lower = text.lower()
    for char in text_lower:
        if 'a' <= char <= 'z':
            idx = ord(char) - ord('a')
            vector[idx] += 1.0
    
    # 归一化
    norm = math.sqrt(sum(v * v for v in vector))
    if norm > 0:
        vector = [v / norm for v in vector]
    
    return vector


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """
    计算余弦相似度
    
    余弦相似度衡量两个向量的方向是否一致：
    - 1.0: 完全相同的方向（非常相似）
    - 0.0: 垂直（无关）
    - -1.0: 完全相反
    
    这是向量搜索的核心算法！
    """
    dot_product = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot_product / (norm_a * norm_b)


# ============================================================
# 第三部分：向量数据库（简化版）
# ============================================================

class SimpleVectorStore:
    """
    简化版向量数据库
    
    真实项目中使用：
    - ChromaDB: 轻量级，适合本地开发和原型
    - FAISS: Facebook 出品，高性能
    - Milvus: 分布式，适合生产环境
    - Pinecone: 云服务，开箱即用
    
    本类的核心功能：
    1. add(): 存储文本及其向量
    2. search(): 根据查询找到最相似的文本
    """
    
    def __init__(self):
        self.documents = []  # 存储原始文本
        self.vectors = []    # 存储向量
    
    def add(self, text: str, metadata: dict = None):
        """添加文档到向量数据库"""
        vector = get_embedding_simple(text)
        self.documents.append({
            "text": text,
            "metadata": metadata or {},
        })
        self.vectors.append(vector)
    
    def search(self, query: str, top_k: int = 3) -> list[dict]:
        """
        语义搜索：找到与查询最相似的文档
        
        流程：
        1. 将查询文本向量化
        2. 计算查询向量与所有文档向量的相似度
        3. 返回相似度最高的 top_k 个文档
        """
        query_vector = get_embedding_simple(query)
        
        # 计算所有文档的相似度
        similarities = []
        for i, doc_vector in enumerate(self.vectors):
            score = cosine_similarity(query_vector, doc_vector)
            similarities.append((score, i))
        
        # 按相似度降序排序
        similarities.sort(reverse=True)
        
        # 返回 top_k 结果
        results = []
        for score, idx in similarities[:top_k]:
            results.append({
                "text": self.documents[idx]["text"],
                "metadata": self.documents[idx]["metadata"],
                "score": score,
            })
        return results


# ============================================================
# 第四部分：完整的 RAG 系统
# ============================================================

class SimpleRAG:
    """
    简化版 RAG 系统
    
    将所有组件组合在一起：
    1. 离线阶段：文档 → 分块 → 向量化 → 存储
    2. 在线阶段：问题 → 检索 → 拼接上下文 → LLM 回答
    """
    
    def __init__(self):
        self.client = get_client()
        self.store = SimpleVectorStore()
    
    def ingest(self, documents: list[dict]):
        """
        离线阶段：导入文档
        
        Args:
            documents: [{"text": "...", "source": "..."}, ...]
        """
        print("\n📚 开始导入文档...")
        for doc in documents:
            # 分块
            chunks = chunk_text(doc["text"], chunk_size=200, overlap=50)
            for chunk in chunks:
                self.store.add(chunk, {"source": doc.get("source", "未知")})
            print(f"  ✅ {doc.get('source', '文档')}: {len(chunks)} 个块")
        print(f"  📊 总计: {len(self.store.documents)} 个文档块")
    
    def query(self, question: str, top_k: int = 3) -> str:
        """
        在线阶段：回答问题
        
        流程：
        1. 检索相关文档
        2. 将文档作为上下文拼入 prompt
        3. 调用 LLM 生成回答
        """
        # 步骤1：检索
        results = self.store.search(question, top_k=top_k)
        
        # 步骤2：拼接上下文
        context_parts = []
        for i, r in enumerate(results, 1):
            context_parts.append(f"[文档{i}] (来源: {r['metadata'].get('source', '未知')})\n{r['text']}")
        context = "\n\n".join(context_parts)
        
        # 步骤3：调用 LLM
        prompt = f"""请根据以下参考资料回答用户的问题。
如果参考资料中没有相关信息，请如实说明，不要编造。

参考资料：
{context}

用户问题：{question}"""
        
        response = self.client.chat.completions.create(
            model=XIAOMI_MODEL,
            messages=[
                {"role": "system", "content": "你是一个基于文档回答问题的助手。只根据提供的参考资料回答，不要编造信息。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0,
        )
        
        return response.choices[0].message.content


# ============================================================
# 第五部分：综合演示
# ============================================================

def demo_rag():
    """完整的 RAG 演示"""
    print("=" * 60)
    print("  RAG 系统演示")
    print("=" * 60)
    
    # 创建 RAG 系统
    rag = SimpleRAG()
    
    # 准备知识库文档
    documents = [
        {
            "text": "Python 是一种高级编程语言，由 Guido van Rossum 于 1991 年创建。"
                    "Python 以简洁易读的语法著称，广泛应用于 Web 开发、数据科学、人工智能等领域。"
                    "Python 的设计哲学强调代码的可读性和简洁性。",
            "source": "Python 百科"
        },
        {
            "text": "Rust 是一种系统编程语言，由 Mozilla 研究院开发，2015 年发布 1.0 版本。"
                    "Rust 以内存安全和高性能著称，无需垃圾回收器即可保证内存安全。"
                    "Rust 连续多年被 Stack Overflow 评为最受喜爱的编程语言。",
            "source": "Rust 百科"
        },
        {
            "text": "AI Agent（智能体）是能够感知环境、做出决策并采取行动来完成目标的系统。"
                    "现代 AI Agent 通常基于大语言模型（LLM），具备推理、规划和使用工具的能力。"
                    "Agent 的核心组件包括：LLM（大脑）、Tools（工具）、Memory（记忆）和 Loop（主循环）。",
            "source": "AI Agent 概述"
        },
        {
            "text": "RAG（检索增强生成）是一种让 LLM 先检索相关文档再回答问题的技术。"
                    "RAG 可以减少 LLM 的幻觉问题，让回答更加准确和可信。"
                    "RAG 的核心流程：文档分块 → 向量化 → 存储 → 检索 → 生成回答。",
            "source": "RAG 技术介绍"
        },
    ]
    
    # 离线阶段：导入文档
    rag.ingest(documents)
    
    # 在线阶段：回答问题
    questions = [
        "Python 是谁创建的？",
        "什么是 AI Agent？它有哪些核心组件？",
        "RAG 技术有什么作用？",
    ]
    
    for q in questions:
        print(f"\n❓ 问题: {q}")
        answer = rag.query(q)
        print(f"💡 回答: {answer}")


# ============================================================
# 运行
# ============================================================

if __name__ == "__main__":
    demo_chunking()
    print("\n")
    demo_rag()


"""
================================================================
📝 学习要点总结

1. RAG 的核心思想：
   - 让 LLM "开卷考试"
   - 先检索相关资料，再基于资料回答
   - 减少幻觉，提高准确性

2. RAG 的三个关键步骤：
   - 分块（Chunking）：将长文档切成小块
   - 向量化（Embedding）：将文本转为数字向量
   - 检索（Retrieval）：找到与问题最相关的文档块

3. 分块策略：
   - chunk_size: 块的大小（太大不精准，太小丢上下文）
   - overlap: 重叠部分（保持上下文连贯）
   - 一般 200-500 字符，overlap 50-100 字符

4. 向量搜索的原理：
   - 文本 → Embedding → 高维向量
   - 余弦相似度衡量方向一致性
   - 相似度越高，语义越接近

5. 生产环境建议：
   - 使用专业的 Embedding 模型（text-embedding-3-small）
   - 使用向量数据库（ChromaDB / FAISS / Milvus）
   - 结合 RAG 和 Agent，让 Agent 能检索知识库

================================================================
"""