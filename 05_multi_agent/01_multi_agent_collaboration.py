"""
================================================================
多 Agent 协作系统
================================================================

🎯 什么是多 Agent 系统？

当任务足够复杂时，单个 Agent 可能力不从心。
多 Agent 系统让多个专业化的 Agent 协作完成任务——
就像一个团队，每个人负责自己擅长的部分。

================================================================

🏗️ 常见的多 Agent 架构模式：

1. 顺序模式（Sequential）
   Agent A → Agent B → Agent C → 最终结果
   适用：流水线式任务（如：策划→写作→审稿）

2. 辩论模式（Debate）
   Agent A ⇄ Agent B → 裁判 Agent → 最终结论
   适用：需要多角度分析的问题

3. 分工模式（Division）
        ┌→ Agent A ─┐
   任务 →├→ Agent B ─├→ 汇总 Agent → 最终结果
        └→ Agent C ─┘
   适用：可以并行处理的任务

4. 层级模式（Hierarchical）
   管理者 Agent → 分配任务给工人 Agents → 收集结果
   适用：项目管理类任务

================================================================
"""

import json
from openai import OpenAI


# ============================================================
# 基础 Agent 类（简化版，专注于角色扮演）
# ============================================================

class SimpleAgent:
    """简化版 Agent，专注于角色扮演和思考"""
    
    def __init__(self, name: str, role_prompt: str, model: str = "mimo-v2.5-pro"):
        self.name = name
        self.role_prompt = role_prompt
        self.model = model
        self.client = OpenAI(
            api_key="tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu",
            base_url="https://token-plan-cn.xiaomimimo.com/v1",
        )
        self.history: list[dict] = []
    
    def think(self, input_message: str) -> str:
        """Agent 思考并回复"""
        messages = [
            {"role": "system", "content": self.role_prompt},
            *self.history,
            {"role": "user", "content": input_message}
        ]
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
        )
        
        reply = response.choices[0].message.content
        
        # 记录历史
        self.history.append({"role": "user", "content": input_message})
        self.history.append({"role": "assistant", "content": reply})
        
        return reply
    
    def reset(self):
        self.history.clear()


# ============================================================
# 模式1：顺序协作 —— 写作团队
# ============================================================

class WritingTeam:
    """
    顺序协作模式：策划 → 写作 → 审稿 → 定稿
    
    就像真实的写作团队：
    - 策划师制定大纲
    - 写手根据大纲写作
    - 审稿员检查质量
    - 主编做最终修改
    """
    
    def __init__(self):
        self.planner = SimpleAgent(
            "策划师",
            "你是一个资深内容策划师。根据用户需求制定详细的文章大纲，包含标题、各段落主题和关键要点。"
        )
        self.writer = SimpleAgent(
            "写手",
            "你是一个优秀的写手。根据大纲撰写高质量文章，语言流畅、逻辑清晰、内容丰富。"
        )
        self.reviewer = SimpleAgent(
            "审稿员",
            "你是一个严格的审稿员。审查文章的逻辑性、准确性、可读性，提出具体可操作的修改建议。"
        )
        self.editor = SimpleAgent(
            "主编",
            "你是一个经验丰富的主编。根据审稿意见修改文章，输出最终完善版本。"
        )
    
    def write(self, topic: str) -> str:
        """团队协作完成一篇文章"""
        print(f"\n{'='*60}")
        print(f"📝 写作任务: {topic}")
        print(f"{'='*60}")
        
        # 第1步：策划
        print(f"\n📋 [策划师] 制定大纲...")
        outline = self.planner.think(f"请为以下主题制定文章大纲：{topic}")
        print(f"   {outline[:200]}...")
        
        # 第2步：写作
        print(f"\n✍️ [写手] 撰写文章...")
        draft = self.writer.think(f"请根据以下大纲撰写文章：\n\n{outline}")
        print(f"   {draft[:200]}...")
        
        # 第3步：审稿
        print(f"\n🔍 [审稿员] 审查文章...")
        review = self.reviewer.think(f"请审查以下文章并提出修改建议：\n\n{draft}")
        print(f"   {review[:200]}...")
        
        # 第4步：定稿
        print(f"\n📋 [主编] 最终修改...")
        final = self.editor.think(
            f"请根据审稿意见修改文章。\n\n原文：\n{draft}\n\n审稿意见：\n{review}\n\n请输出修改后的完整文章。"
        )
        
        print(f"\n{'='*60}")
        print(f"📄 最终文章:")
        print(f"{'='*60}")
        print(final)
        return final


# ============================================================
# 模式2：辩论模式
# ============================================================

class DebateSystem:
    """
    辩论模式：正方 ⇄ 反方 → 裁判
    
    两个 Agent 就一个话题进行辩论，
    最后由裁判 Agent 做总结判断。
    """
    
    def __init__(self):
        self.pro = SimpleAgent(
            "正方",
            "你是一个辩论选手（正方）。支持给定观点，提供有力论据。每次发言3-5句话，逻辑清晰。"
        )
        self.con = SimpleAgent(
            "反方",
            "你是一个辩论选手（反方）。反对给定观点，提供有力反驳。每次发言3-5句话，逻辑清晰。"
        )
        self.judge = SimpleAgent(
            "裁判",
            "你是一个公正的辩论裁判。总结双方论点，评估各自论据强弱，给出最终判断和理由。保持客观。"
        )
    
    def debate(self, topic: str, rounds: int = 2) -> str:
        """进行辩论"""
        print(f"\n{'='*60}")
        print(f"🎙️ 辩论话题: {topic}")
        print(f"{'='*60}")
        
        history = []
        
        for r in range(1, rounds + 1):
            print(f"\n--- 第 {r} 轮 ---")
            
            # 正方
            ctx = f"话题：{topic}\n\n" + ("\n".join(history) if history else "请发表开场观点。")
            a = self.pro.think(ctx)
            history.append(f"【正方】{a}")
            print(f"\n🔴 正方: {a}")
            
            # 反方
            ctx = f"话题：{topic}\n\n" + "\n".join(history)
            b = self.con.think(ctx)
            history.append(f"【反方】{b}")
            print(f"\n🔵 反方: {b}")
        
        # 裁判
        print(f"\n⚖️ [裁判] 评判中...")
        full = "\n".join(history)
        verdict = self.judge.think(f"话题：{topic}\n\n辩论记录：\n{full}\n\n请做出评判。")
        
        print(f"\n{'='*60}")
        print(f"⚖️ 裁判评判:")
        print(f"{'='*60}")
        print(verdict)
        return verdict


# ============================================================
# 模式3：分工协作
# ============================================================

class ResearchTeam:
    """
    分工协作模式：多个研究员并行研究 → 汇总
    
    每个研究员负责一个子课题，
    最后由汇总 Agent 整合所有研究成果。
    """
    
    def __init__(self):
        self.researchers = {
            "技术": SimpleAgent("技术研究员", "你是技术领域研究员。从技术角度分析问题，提供技术细节和趋势。简洁专业。"),
            "市场": SimpleAgent("市场研究员", "你是市场领域研究员。从市场角度分析问题，提供市场规模、竞争格局等信息。简洁专业。"),
            "社会": SimpleAgent("社会研究员", "你是社会领域研究员。从社会影响角度分析问题，提供社会意义和伦理考量。简洁专业。"),
        }
        self.synthesizer = SimpleAgent(
            "汇总分析师",
            "你是一个资深分析师。将多个角度的研究报告整合为一份全面、结构化的分析报告。"
        )
    
    def research(self, topic: str) -> str:
        """分工研究并汇总"""
        print(f"\n{'='*60}")
        print(f"🔬 研究课题: {topic}")
        print(f"{'='*60}")
        
        reports = {}
        for area, researcher in self.researchers.items():
            print(f"\n📊 [{area}研究员] 研究中...")
            report = researcher.think(f"请从{area}角度分析以下课题：{topic}")
            reports[area] = report
            print(f"   {report[:150]}...")
        
        # 汇总
        print(f"\n📋 [汇总分析师] 整合报告...")
        all_reports = "\n\n".join(f"【{area}报告】\n{rpt}" for area, rpt in reports.items())
        final = self.synthesizer.think(
            f"请将以下多角度研究报告整合为一份全面的分析报告：\n\n{all_reports}"
        )
        
        print(f"\n{'='*60}")
        print(f"📄 综合分析报告:")
        print(f"{'='*60}")
        print(final)
        return final


# ============================================================
# 运行示例
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  多 Agent 协作系统 - 学习示例")
    print("=" * 60)
    
    # 示例1：顺序协作（写作团队）
    team = WritingTeam()
    team.write("AI Agent 的未来发展趋势")
    
    # 示例2：辩论模式
    debate = DebateSystem()
    debate.debate("AI 是否会取代程序员？")
    
    # 示例3：分工协作
    research = ResearchTeam()
    research.research("大语言模型在教育领域的应用")


"""
================================================================
📝 学习要点总结

1. 多 Agent 系统的核心思想：
   - 分工协作：每个 Agent 专注自己擅长的领域
   - 角色扮演：通过 system prompt 定义不同角色
   - 信息传递：Agent 之间通过文本交换信息

2. 三种协作模式的适用场景：
   - 顺序模式：流水线任务（写作、翻译、数据处理）
   - 辩论模式：需要多角度分析的决策问题
   - 分工模式：可以并行处理的复杂任务

3. 设计多 Agent 系统的关键：
   - 角色定义要清晰（system prompt 很重要）
   - 信息传递要结构化（避免信息丢失）
   - 合理控制 Agent 数量（太多会增加成本和延迟）

4. 与框架的关系：
   - AutoGen：微软的多 Agent 对话框架
   - CrewAI：基于角色的多 Agent 协作框架
   - LangGraph：用图来组织多 Agent 工作流
   - 理解了手写版本，用框架就是"换一种写法"

================================================================
"""