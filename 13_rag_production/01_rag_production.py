"""
第十三阶段：生产级 RAG 系统

可直接运行的生产级 RAG 系统，包括：
1. Chroma 向量数据库
2. 混合检索（向量 + BM25）
3. 重排序（Cross-Encoder）
4. HyDE 查询改写
5. 完整 RAG Pipeline

运行:
  python 13_rag_production/01_rag_production.py
"""

import os
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

import numpy as np

# ============================================================
# 第一部分：向量数据库 (Chroma)
# ============================================================

def demo_chroma():
    """Chroma 向量数据库演示"""
    import chromadb
    from chromadb.utils import embedding_functions

    print("\n" + "=" * 60)
    print("  1. Chroma 向量数据库")
    print("=" * 60)

    # 创建客户端（数据保存在本地目录）
    client = chromadb.PersistentClient(path="./chroma_data")

    # 使用 HuggingFace Embedding
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2",
    )

    # 创建/获取集合
    collection = client.get_or_create_collection(
        name="my_docs",
        embedding_function=ef,
    )

    # 添加文档
    collection.add(
        documents=[
            "AI Agent 是一种自主智能体，可以感知环境并采取行动",
            "RAG 是检索增强生成技术，结合检索和生成",
            "向量数据库用于存储和检索高维向量",
            "Function Calling 是 LLM 调用外部工具的机制",
        ],
        metadatas=[
            {"source": "wiki"},
            {"source": "blog"},
            {"source": "textbook"},
            {"source": "doc"},
        ],
        ids=["doc1", "doc2", "doc3", "doc4"],
    )

    # 查询
    results = collection.query(
        query_texts=["什么是 Agent？"],
        n_results=3,
    )

    print("\n查询: '什么是 Agent？'")
    print("-" * 40)
    for doc, dist, meta in zip(
        results["documents"][0],
        results["distances"][0],
        results["metadatas"][0],
    ):
        print(f"  相似度: {1 - dist:.4f}  来源: {meta['source']}")
        print(f"  内容: {doc[:80]}")
        print()


# ============================================================
# 第二部分：混合检索 (向量 + BM25)
# ============================================================

def demo_hybrid_retrieval():
    """混合检索演示"""
    print("\n" + "=" * 60)
    print("  2. 混合检索 (向量 + BM25)")
    print("=" * 60)

    from rank_bm25 import BM25Okapi
    import jieba
    from sentence_transformers import SentenceTransformer

    documents = [
        "AI Agent 是一种自主智能体，可以感知环境并采取行动",
        "RAG 是检索增强生成技术，通过检索外部知识来增强 LLM",
        "向量数据库用于存储和检索高维向量，支持相似度搜索",
        "Function Calling 让 LLM 能够调用外部工具和 API",
        "HyDE 是一种查询改写策略，先生成假设答案再检索",
        "BM25 是经典的关键词检索算法，基于词频和逆文档频率",
        "Cross-Encoder 用于对检索结果进行重排序，提升准确率",
        "Redis 是高性能的内存数据库，常用于缓存和会话存储",
    ]

    # 构建 BM25 索引
    tokenized_docs = [list(jieba.cut(doc)) for doc in documents]
    bm25 = BM25Okapi(tokenized_docs)

    # 构建向量索引
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = model.encode(documents)

    def hybrid_search(query: str, top_k: int = 3, alpha: float = 0.5):
        """混合检索：向量 + BM25"""
        # 向量检索得分
        query_emb = model.encode([query])[0]
        vector_scores = np.dot(embeddings, query_emb)

        # BM25 检索得分
        tokenized_query = list(jieba.cut(query))
        bm25_scores = bm25.get_scores(tokenized_query)

        # 归一化到 0-1
        vector_scores = (vector_scores - vector_scores.min()) / (
            vector_scores.max() - vector_scores.min() + 1e-8
        )
        bm25_scores = (bm25_scores - bm25_scores.min()) / (
            bm25_scores.max() - bm25_scores.min() + 1e-8
        )

        # 加权融合
        final_scores = alpha * vector_scores + (1 - alpha) * bm25_scores
        top_indices = final_scores.argsort()[-top_k:][::-1]

        return [
            {"text": documents[i], "score": final_scores[i]}
            for i in top_indices
        ]

    query = "什么是 AI Agent？"
    print(f"\n查询: '{query}' (alpha=0.5)")
    print("-" * 40)
    results = hybrid_search(query, top_k=3)
    for i, r in enumerate(results):
        print(f"  [{i+1}] 分数: {r['score']:.4f}")
        print(f"      {r['text'][:80]}")

    # 对比纯向量 vs 纯 BM25 vs 混合
    query2 = "Redis 缓存"
    print(f"\n查询: '{query2}' (对比不同检索方式)")
    print("-" * 40)
    for alpha_val, label in [(1.0, "纯向量"), (0.0, "纯BM25"), (0.5, "混合")]:
        res = hybrid_search(query2, top_k=2, alpha=alpha_val)
        print(f"  [{label}] Top1: {res[0]['text'][:50]}... (分数: {res[0]['score']:.4f})")


# ============================================================
# 第三部分：重排序 (Reranker)
# ============================================================

def demo_reranker():
    """重排序演示"""
    print("\n" + "=" * 60)
    print("  3. 重排序 (Cross-Encoder Reranker)")
    print("=" * 60)

    from sentence_transformers import CrossEncoder

    reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

    query = "什么是 AI Agent？"
    docs = [
        "AI Agent 是一种自主智能体，可以感知环境并采取行动",
        "Python 是一种通用编程语言",
        "Agent 通常具有记忆系统，包括短期记忆和长期记忆",
        "Redis 是内存数据库",
        "智能体通过工具调用与外部世界交互",
    ]

    # 构造 (query, doc) 对
    pairs = [(query, doc) for doc in docs]
    scores = reranker.predict(pairs)

    # 按分数排序
    ranked = sorted(zip(docs, scores), key=lambda x: x[1], reverse=True)

    print(f"\n查询: '{query}'")
    print("-" * 40)
    for i, (doc, score) in enumerate(ranked):
        print(f"  [{i+1}] 分数: {score:.4f}  {doc[:60]}")


# ============================================================
# 第四部分：完整 RAG Pipeline
# ============================================================

def demo_rag_pipeline():
    """完整 RAG Pipeline"""
    print("\n" + "=" * 60)
    print("  4. 完整 RAG Pipeline")
    print("=" * 60)

    from sentence_transformers import CrossEncoder
    import chromadb
    from chromadb.utils import embedding_functions

    class ProductionRAG:
        """
        生产级 RAG 系统
        流程: 问题 -> 向量检索 -> 重排序 -> 返回结果
        """

        def __init__(self, persist_dir: str = "./rag_data"):
            # 向量数据库
            self.chroma_client = chromadb.PersistentClient(path=persist_dir)
            self.ef = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name="all-MiniLM-L6-v2",
            )
            self.collection = self.chroma_client.get_or_create_collection(
                name="knowledge_base",
                embedding_function=self.ef,
            )

            # 重排序模型
            self.reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

        def add_documents(self, documents: list[dict]):
            """添加文档到知识库"""
            self.collection.add(
                ids=[d["id"] for d in documents],
                documents=[d["text"] for d in documents],
                metadatas=[d.get("metadata", {}) for d in documents],
            )

        def retrieve(self, query: str, n_results: int = 10) -> list[dict]:
            """向量检索"""
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
            )
            docs = []
            for text, dist, meta in zip(
                results["documents"][0],
                results["distances"][0],
                results["metadatas"][0],
            ):
                docs.append({
                    "text": text,
                    "score": 1 - dist,
                    "metadata": meta,
                })
            return docs

        def rerank(self, query: str, docs: list[dict], top_k: int = 3) -> list[dict]:
            """重排序"""
            pairs = [(query, d["text"]) for d in docs]
            scores = self.reranker.predict(pairs)
            for doc, score in zip(docs, scores):
                doc["rerank_score"] = float(score)
            docs.sort(key=lambda x: x["rerank_score"], reverse=True)
            return docs[:top_k]

        def query(self, question: str) -> dict:
            """完整 RAG 查询流程"""
            # Step 1: 向量检索
            docs = self.retrieve(question, n_results=10)

            # Step 2: 重排序
            top_docs = self.rerank(question, docs, top_k=3)

            return {
                "question": question,
                "results": top_docs,
            }

    # 使用示例
    rag = ProductionRAG()

    # 添加文档
    rag.add_documents([
        {"id": "1", "text": "AI Agent 是一种自主智能体，可以感知环境并采取行动", "metadata": {"source": "wiki"}},
        {"id": "2", "text": "RAG 是检索增强生成技术，结合检索和生成来回答问题", "metadata": {"source": "blog"}},
        {"id": "3", "text": "向量数据库用于存储和检索高维向量，支持相似度搜索", "metadata": {"source": "doc"}},
        {"id": "4", "text": "Function Calling 让 LLM 能够调用外部工具和 API", "metadata": {"source": "doc"}},
        {"id": "5", "text": "Agent 的记忆系统包括短期记忆（对话历史）和长期记忆（知识库）", "metadata": {"source": "wiki"}},
        {"id": "6", "text": "HyDE 查询改写先让 LLM 生成假设答案，再用假设答案检索", "metadata": {"source": "paper"}},
    ])

    # 查询
    result = rag.query("什么是 AI Agent？")
    print(f"\n查询: '{result['question']}'")
    print("-" * 40)
    for i, doc in enumerate(result["results"]):
        print(f"  [{i+1}] 重排序分数: {doc['rerank_score']:.4f}  向量分数: {doc['score']:.4f}")
        print(f"      内容: {doc['text'][:60]}")
        print(f"      来源: {doc['metadata'].get('source', 'unknown')}")


# ============================================================
# 第五部分：简易 RAG 评估
# ============================================================

def demo_rag_evaluation():
    """简易 RAG 评估"""
    print("\n" + "=" * 60)
    print("  5. RAG 评估方法")
    print("=" * 60)

    print("""
RAG 评估指标:
  | 指标               | 评估对象 | 说明                           |
  |-------------------|---------|-------------------------------|
  | Context Precision | 检索质量 | 检索到的文档是否相关             |
  | Context Recall    | 检索覆盖 | 相关文档是否都被检索到           |
  | Faithfulness      | 生成质量 | 回答是否忠于检索到的文档         |
  | Answer Relevancy  | 回答相关性 | 回答是否和问题相关             |

评估框架:
  - RAGAS: pip install ragas
  - DeepEval: pip install deepeval
  - LangSmith: 云端评估平台

简易评估方法 (LLM-as-Judge):
  用 GPT-4 对 RAG 回答进行打分，评估忠实度、相关性、完整性。
""")


# ============================================================
# 运行
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  第十三阶段：生产级 RAG 系统")
    print("=" * 60)

    demo_chroma()
    demo_hybrid_retrieval()
    demo_reranker()
    demo_rag_pipeline()
    demo_rag_evaluation()

    print("\n" + "=" * 60)
    print("  学习要点总结")
    print("=" * 60)
    print("""
  1. 向量数据库: Chroma（开发）、Milvus（生产）
  2. 混合检索: 向量 + BM25，兼顾语义和精确匹配
  3. 重排序: Cross-Encoder 精排，提升准确率
  4. RAG Pipeline: 检索 -> 重排序 -> 返回结果
  5. RAG 评估: RAGAS / LLM-as-Judge
""")