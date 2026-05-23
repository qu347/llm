"""
================================================================
Agent 记忆系统深入学习
================================================================

🎯 记忆是 Agent 的核心能力之一

人类依赖记忆来学习和决策，Agent 也是如此。
一个没有记忆的 Agent，每次对话都是"失忆"的——
它不记得之前说过什么，也无法从经验中学习。

================================================================

🧠 记忆的三种类型（类比人类记忆）：

  ┌─────────────┬──────────────────────────────────────────┐
  │ 记忆类型     │ 说明                                      │
  ├─────────────┼──────────────────────────────────────────┤
  │ 感觉记忆     │ 当前对话的上下文（Context Window）          │
  │ (Sensory)   │ → 对应 LLM 的 messages 列表               │
  ├─────────────┼──────────────────────────────────────────┤
  │ 短期记忆     │ 当前会话的摘要和关键信息                    │
  │ (Short-term)│ → 对应对话摘要、滑动窗口                   │
  ├─────────────┼──────────────────────────────────────────┤
  │ 长期记忆     │ 跨会话的知识和经验                         │
  │ (Long-term) │ → 对应向量数据库、知识图谱                  │
  └─────────────┴──────────────────────────────────────────┘

================================================================
"""

import json
from datetime import datetime
from openai import OpenAI


# ============================================================
# 1. 基础记忆：对话历史管理
# ============================================================

class BasicMemory:
    """
    最基础的记忆系统：直接存储对话历史
    
    优点：简单、完整
    缺点：token 消耗大、有上下文长度限制
    """
    
    def __init__(self, system_prompt: str):
        self.messages = [{"role": "system", "content": system_prompt}]
    
    def add(self, role: str, content: str):
        self.messages.append({"role": role, "content": content})
    
    def get_messages(self) -> list:
        return self.messages
    
    def clear(self):
        system = self.messages[0]
        self.messages = [system]


# ============================================================
# 2. 滑动窗口记忆
# ============================================================

class SlidingWindowMemory:
    """
    滑动窗口记忆：只保留最近 N 轮对话
    
    策略：当消息超过限制时，丢弃最早的消息
    
    优点：token 消耗可控
    缺点：丢失早期信息
    """
    
    def __init__(self, system_prompt: str, max_turns: int = 10):
        self.system_prompt = system_prompt
        self.max_turns = max_turns
        self.messages = []
    
    def add(self, role: str, content: str):
        self.messages.append({"role": role, "content": content})
        # 保留最近的 max_turns * 2 条消息（每轮包含 user + assistant）
        max_messages = self.max_turns * 2
        if len(self.messages) > max_messages:
            self.messages = self.messages[-max_messages:]
    
    def get_messages(self) -> list:
        return [{"role": "system", "content": self.system_prompt}] + self.messages


# ============================================================
# 3. 摘要记忆
# ============================================================

class SummaryMemory:
    """
    摘要记忆：将旧对话压缩为摘要
    
    策略：
    - 当消息超过限制时，用 LLM 将旧消息总结为摘要
    - 摘要作为系统提示的一部分保留
    - 最近的消息保持完整
    
    优点：保留关键信息、控制 token 消耗
    缺点：摘要可能丢失细节、需要额外的 LLM 调用
    """
    
    def __init__(self, system_prompt: str, max_messages: int = 10):
        self.client = OpenAI(
            api_key="tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu",
            base_url="https://token-plan-cn.xiaomimimo.com/v1",
        )
        self.system_prompt = system_prompt
        self.max_messages = max_messages
        self.messages = []
        self.summaries = []  # 历史摘要列表
    
    def add(self, role: str, content: str):
        self.messages.append({"role": role, "content": content})
        if len(self.messages) > self.max_messages:
            self._summarize_old_messages()
    
    def _summarize_old_messages(self):
        """将旧消息总结为摘要"""
        # 取出前一半的消息进行摘要
        half = len(self.messages) // 2
        old_messages = self.messages[:half]
        
        # 构建摘要请求
        conversation_text = "\n".join(
            f"{msg['role']}: {msg['content']}" 
            for msg in old_messages 
            if msg.get('content')
        )
        
        try:
            response = self.client.chat.completions.create(
                model="mimo-v2.5-pro",
                messages=[
                    {"role": "system", "content": "请用一两句话总结以下对话的要点："},
                    {"role": "user", "content": conversation_text}
                ],
                max_tokens=200,
                temperature=0,
            )
            summary = response.choices[0].message.content
            self.summaries.append(summary)
        except Exception:
            # 如果摘要失败，用简单方式
            self.summaries.append(f"（{len(old_messages)} 条历史消息已被压缩）")
        
        # 只保留最近的消息
        self.messages = self.messages[half:]
    
    def get_messages(self) -> list:
        system_content = self.system_prompt
        if self.summaries:
            summaries_text = "\n".join(f"- {s}" for s in self.summaries)
            system_content += f"\n\n[历史对话摘要]\n{summaries_text}"
        
        return [{"role": "system", "content": system_content}] + self.messages


# ============================================================
# 4. 向量记忆（长期记忆）
# ============================================================

class VectorMemory:
    """
    向量记忆：用向量数据库存储和检索长期记忆
    
    这是生产级 Agent 最常用的长期记忆方案。
    
    工作原理：
    1. 将重要信息转换为向量（embedding）
    2. 存储到向量数据库
    3. 查询时，将问题也转换为向量
    4. 找到最相似的向量（语义搜索）
    5. 将检索到的信息作为上下文提供给 LLM
    
    本示例用简单的余弦相似度模拟，实际项目使用：
    - ChromaDB（轻量级，适合本地开发）
    - FAISS（Facebook 出品，高性能）
    - Milvus（分布式，适合生产环境）
    - Pinecone（云服务，易用）
    """
    
    def __init__(self):
        self.memories = []  # 存储记忆条目
    
    def store(self, content: str, metadata: dict = None):
        """存储一条记忆"""
        self.memories.append({
            "content": content,
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat(),
        })
        print(f"  💾 存储记忆: {content[:50]}...")
    
    def search(self, query: str, top_k: int = 3) -> list:
        """
        搜索相关记忆
        
        简化版：用关键词匹配模拟语义搜索
        实际项目中应该用 embedding + 向量相似度
        """
        results = []
        query_lower = query.lower()
        
        for memory in self.memories:
            content_lower = memory["content"].lower()
            # 简单的关键词匹配评分
            score = sum(1 for word in query_lower.split() if word in content_lower)
            if score > 0:
                results.append((score, memory))
        
        # 按分数排序，返回 top_k
        results.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in results[:top_k]]


# ============================================================
# 5. 综合演示
# ============================================================

def demo_memory_comparison():
    """对比不同记忆策略"""
    print("=" * 60)
    print("  记忆系统对比演示")
    print("=" * 60)
    
    system_prompt = "你是一个友好的助手。"
    
    # 创建三种记忆
    basic = BasicMemory(system_prompt)
    sliding = SlidingWindowMemory(system_prompt, max_turns=3)
    vector = VectorMemory()
    
    # 模拟对话
    conversations = [
        ("user", "我叫张三，是一名程序员"),
        ("assistant", "你好张三！很高兴认识你。"),
        ("user", "我喜欢用 Python 写代码"),
        ("assistant", "Python 是个很好的选择！"),
        ("user", "我最近在学习 AI Agent"),
        ("assistant", "Agent 是当前 AI 领域的热门方向！"),
        ("user", "我住在北京"),
        ("assistant", "北京是个好城市！"),
        ("user", "我有一只猫叫小白"),
        ("assistant", "小白是个可爱的名字！"),
    ]
    
    # 写入记忆
    for role, content in conversations:
        basic.add(role, content)
        sliding.add(role, content)
        vector.store(content, {"role": role})
    
    print(f"\n📊 记忆状态对比:")
    print(f"  基础记忆: {len(basic.get_messages())} 条消息")
    print(f"  滑动窗口: {len(sliding.get_messages())} 条消息")
    print(f"  向量记忆: {len(vector.memories)} 条记忆")
    
    # 测试检索
    print(f"\n🔍 向量记忆搜索 '程序员':")
    results = vector.search("程序员")
    for r in results:
        print(f"  - {r['content']}")
    
    print(f"\n🔍 向量记忆搜索 '宠物 猫':")
    results = vector.search("宠物 猫")
    for r in results:
        print(f"  - {r['content']}")


# ============================================================
# 运行
# ============================================================

if __name__ == "__main__":
    demo_memory_comparison()


"""
================================================================
📝 学习要点总结

1. 记忆是 Agent 的核心能力：
   - 没有记忆的 Agent 每次都是"失忆"状态
   - 记忆决定了 Agent 能处理多复杂的任务

2. 三种记忆策略各有优劣：
   - 基础记忆：简单但受限于上下文长度
   - 滑动窗口：控制 token 但丢失早期信息
   - 摘要记忆：保留关键信息但需要额外调用
   - 向量记忆：支持语义搜索，适合长期记忆

3. 实际项目中的最佳实践：
   - 短期：滑动窗口 + 摘要
   - 长期：向量数据库（ChromaDB / FAISS）
   - 结合使用效果最好

4. 向量记忆的工作原理：
   - 文本 → Embedding（向量化）→ 存储
   - 查询 → Embedding → 相似度搜索 → 返回结果
   - 这就是 RAG（检索增强生成）的基础

================================================================
"""