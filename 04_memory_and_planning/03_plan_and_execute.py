"""
================================================================
Plan-and-Execute 模式：先规划，再执行
================================================================

🎯 什么是 Plan-and-Execute？

ReAct 模式是"边想边做"——每一步都重新思考下一步做什么。
Plan-and-Execute 是"先想好再做"——先制定完整计划，然后逐步执行。

类比：
- ReAct = 逛街时临时决定去哪（灵活但可能走弯路）
- Plan-and-Execute = 出发前先看地图规划路线（高效但不够灵活）

================================================================

📐 两种模式对比：

  ReAct 模式：
  思考 → 行动 → 观察 → 思考 → 行动 → 观察 → ... → 回答
  （每一步都重新思考，灵活但可能迷失）

  Plan-and-Execute 模式：
  规划阶段：制定完整计划 [步骤1, 步骤2, 步骤3, ...]
  执行阶段：逐步执行计划，根据结果可能调整计划
  （先有全局视野，更高效）

================================================================

📐 Plan-and-Execute 的架构：

  ┌─────────────────────────────────────────────────┐
  │              Plan-and-Execute Agent              │
  │                                                 │
  │  用户输入 ──→ 📋 Planner（规划器）               │
  │                  │                              │
  │                  ↓                              │
  │           [步骤1, 步骤2, 步骤3, ...]             │
  │                  │                              │
  │                  ↓                              │
  │  ┌──────────────────────────────────┐           │
  │  │  🔄 执行循环                      │           │
  │  │                                  │           │
  │  │  当前步骤 ──→ 🔧 Executor         │           │
  │  │                  │               │           │
  │  │                  ↓               │           │
  │  │              执行结果             │           │
  │  │                  │               │           │
  │  │                  ↓               │           │
  │  │          📋 Replanner（重规划）   │           │
  │  │          是否需要调整计划？        │           │
  │  │                  │               │           │
  │  │                  ↓               │           │
  │  │          继续下一步 / 调整计划     │           │
  │  └──────────────────────────────────┘           │
  │                                                 │
  │                  ↓                              │
  │              最终回答                            │
  └─────────────────────────────────────────────────┘

================================================================
"""

import json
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
# 工具定义
# ============================================================

def search_web(query: str) -> str:
    """模拟网络搜索（返回详细信息，支持按关键词匹配）"""
    db = [
        # 匹配关键词越具体，越靠前
        ("guido", "python", "出生", 'Guido van Rossum（吉多·范罗苏姆），1956年1月31日出生于荷兰哈勒姆，Python 语言的创始人，被誉为"Python 之父"。'),
        ("guido", "python", None, 'Guido van Rossum（吉多·范罗苏姆），1956年1月31日出生于荷兰哈勒姆，Python 语言的创始人，被誉为"Python 之父"。Python 于 1991 年首次发布。'),
        ("guido", None, None, "Guido van Rossum（吉多·范罗苏姆），1956年1月31日出生于荷兰哈勒姆，是 Python 编程语言的创造者。"),
        ("graydon", "rust", None, "Graydon Hoare（格雷登·霍尔），1979年出生，加拿大程序员，Rust 编程语言的最初创建者。Rust 于 2010 年首次公开，2015 年发布 1.0 正式版。"),
        ("graydon", None, None, "Graydon Hoare（格雷登·霍尔），1979年出生，加拿大程序员，是 Rust 编程语言的最初创建者。"),
        ("hoare", "rust", None, "Graydon Hoare（格雷登·霍尔），1979年出生，加拿大程序员，Rust 编程语言的最初创建者。Rust 于 2010 年首次公开，2015 年发布 1.0 正式版。"),
        ("python", "创建", None, "Python 由 Guido van Rossum（1956年出生）于 1991 年创建，是一种解释型、面向对象的高级编程语言。"),
        ("python", "年份", None, "Python 由 Guido van Rossum（1956年出生）于 1991 年创建，是一种解释型、面向对象的高级编程语言。"),
        ("python", None, None, "Python 由 Guido van Rossum（1956年出生）于 1991 年创建，是一种解释型、面向对象的高级编程语言。"),
        ("rust", "创建", None, "Rust 由 Graydon Hoare（1979年出生）最初创建，后由 Mozilla 研究院开发，2015 年发布 1.0，以内存安全和零成本抽象著称。"),
        ("rust", None, None, "Rust 由 Graydon Hoare（1979年出生）最初创建，后由 Mozilla 研究院开发，2015 年发布 1.0，以内存安全和零成本抽象著称。"),
        ("javascript", None, None, "Brendan Eich 于 1995 年在 Netscape 创建了 JavaScript，他出生于 1961 年。JavaScript 是 Web 开发的核心语言。"),
        ("brendan", None, None, "Brendan Eich（布兰登·艾奇），1961年7月4日出生，美国程序员，JavaScript 语言的创造者，Mozilla 联合创始人。"),
        ("go", None, None, "Go（Golang）由 Google 的 Robert Griesemer、Rob Pike 和 Ken Thompson 于 2007 年开始设计，2009 年正式发布。"),
    ]
    
    query_lower = query.lower()
    
    # 计算每个条目的匹配度（匹配的关键词数量）
    scored = []
    for entry in db:
        keywords = entry[:3]
        result = entry[3]
        score = sum(1 for kw in keywords if kw and kw in query_lower)
        if score > 0:
            scored.append((score, result))
    
    # 按匹配度降序排列
    scored.sort(key=lambda x: -x[0])
    
    if scored:
        return scored[0][1]
    return f"未找到关于 '{query}' 的信息"


def calculate(expression: str) -> str:
    """数学计算"""
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return str(result)
    except Exception as e:
        return f"计算错误: {e}"


TOOLS = {
    "search_web": search_web,
    "calculate": calculate,
}


# ============================================================
# Plan-and-Execute Agent
# ============================================================

class PlanAndExecuteAgent:
    """
    Plan-and-Execute Agent 实现
    
    核心组件：
    1. Planner: 分析任务，制定计划
    2. Executor: 执行单个步骤
    3. Replanner: 根据执行结果决定是否调整计划
    """
    
    def __init__(self, verbose: bool = True):
        self.client = get_client()
        self.verbose = verbose
    
    def _log(self, msg: str):
        if self.verbose:
            print(msg)
    
    # ──────────────────────────────────────────────
    # 第一步：规划
    # ──────────────────────────────────────────────
    
    def plan(self, task: str) -> list[str]:
        """
        规划器：分析任务，制定执行计划
        
        让 LLM 将复杂任务分解为可执行的步骤
        """
        self._log(f"\n📋 [规划器] 分析任务: {task}")
        
        response = self.client.chat.completions.create(
            model=XIAOMI_MODEL,
            messages=[
                {"role": "system", "content": """你是一个任务规划器。将用户的任务分解为具体的执行步骤。

可用工具：
- search_web(query): 搜索信息
- calculate(expression): 数学计算

请返回 JSON 格式的计划：
{"steps": ["步骤1的描述", "步骤2的描述", ...]}

要求：
- 每个步骤应该是独立可执行的
- 步骤要具体明确
- 如果需要计算，先搜索数据再计算"""},
                {"role": "user", "content": f"请为以下任务制定执行计划：{task}"}
            ],
            temperature=0,
            response_format={"type": "json_object"},
        )
        
        plan_text = response.choices[0].message.content
        plan_data = json.loads(plan_text)
        steps = plan_data.get("steps", [])
        
        self._log(f"\n  📝 计划（共 {len(steps)} 步）:")
        for i, step in enumerate(steps, 1):
            self._log(f"    {i}. {step}")
        
        return steps
    
    # ──────────────────────────────────────────────
    # 第二步：执行单个步骤
    # ──────────────────────────────────────────────
    
    def execute_step(self, step: str, context: str) -> str:
        """
        执行器：执行单个步骤
        
        让 LLM 决定如何执行当前步骤（使用什么工具）
        """
        self._log(f"\n  🔧 [执行器] 执行: {step}")
        
        response = self.client.chat.completions.create(
            model=XIAOMI_MODEL,
            messages=[
                {"role": "system", "content": """你是一个任务执行器。根据当前步骤和已有信息，决定如何执行。

可用工具：
- search_web(query): 搜索信息
- calculate(expression): 数学计算

请返回 JSON 格式：
{"tool": "工具名", "args": "参数"} 或 {"tool": "none", "result": "直接回答"}

如果已有足够信息可以直接回答，使用 tool: none。"""},
                {"role": "user", "content": f"当前步骤: {step}\n\n已有信息:\n{context}"}
            ],
            temperature=0,
            response_format={"type": "json_object"},
        )
        
        action = json.loads(response.choices[0].message.content)
        
        if action.get("tool") == "none":
            result = action.get("result", "无法完成此步骤")
        else:
            tool_name = action.get("tool", "")
            tool_args = action.get("args", "")
            if tool_name in TOOLS:
                result = TOOLS[tool_name](tool_args)
            else:
                result = f"未知工具: {tool_name}"
        
        self._log(f"    📊 结果: {result[:100]}")
        return result
    
    # ──────────────────────────────────────────────
    # 第三步：重规划（可选）
    # ──────────────────────────────────────────────
    
    def replan(self, task: str, plan: list[str], results: dict, current_step: int) -> list[str]:
        """
        重规划器：根据执行结果决定是否调整计划
        
        如果某个步骤的结果出乎意料，可能需要调整后续计划
        """
        completed = [f"步骤{i+1}: {plan[i]} → {results.get(i, '未执行')}" 
                     for i in range(current_step)]
        
        remaining = [f"步骤{i+1}: {plan[i]}" for i in range(current_step, len(plan))]
        
        response = self.client.chat.completions.create(
            model=XIAOMI_MODEL,
            messages=[
                {"role": "system", "content": """你是一个计划审查器。根据已完成步骤的结果，判断是否需要调整剩余计划。

返回 JSON：
- 如果计划不需要调整: {"keep_plan": true}
- 如果需要调整: {"keep_plan": false, "new_steps": ["新步骤1", "新步骤2", ...]}"""},
                {"role": "user", "content": f"""原始任务: {task}

已完成的步骤:
{json.dumps(completed, ensure_ascii=False)}

剩余计划:
{json.dumps(remaining, ensure_ascii=False)}

请判断是否需要调整剩余计划。"""}
            ],
            temperature=0,
            response_format={"type": "json_object"},
        )
        
        decision = json.loads(response.choices[0].message.content)
        
        if decision.get("keep_plan", True):
            return plan[current_step:]
        else:
            new_steps = decision.get("new_steps", [])
            self._log(f"\n  🔄 [重规划器] 计划已调整！新步骤:")
            for i, step in enumerate(new_steps, 1):
                self._log(f"    {i}. {step}")
            return new_steps
    
    # ──────────────────────────────────────────────
    # 主流程
    # ──────────────────────────────────────────────
    
    def run(self, task: str) -> str:
        """
        运行 Plan-and-Execute Agent
        
        流程：
        1. 规划：制定计划
        2. 执行：逐步执行
        3. 重规划：根据结果调整（可选）
        4. 汇总：生成最终回答
        """
        self._log(f"\n{'='*60}")
        self._log(f"🎯 任务: {task}")
        self._log(f"{'='*60}")
        
        # 第1步：制定计划
        plan = self.plan(task)
        if not plan:
            return "无法为该任务制定计划"
        
        # 第2步：逐步执行
        results = {}
        context_parts = []
        
        for i, step in enumerate(plan):
            context = "\n".join(context_parts) if context_parts else "暂无已有信息"
            result = self.execute_step(step, context)
            results[i] = result
            context_parts.append(f"步骤{i+1}({step}): {result}")
            
            # 每执行一步后，检查是否需要调整计划
            if i < len(plan) - 1:
                remaining = self.replan(task, plan, results, i + 1)
                if len(remaining) != len(plan) - i - 1:
                    # 计划被调整了，更新剩余步骤
                    plan = plan[:i+1] + remaining
        
        # 第3步：汇总结果
        self._log(f"\n📋 [汇总器] 整合所有结果...")
        
        summary_context = "\n".join(context_parts)
        response = self.client.chat.completions.create(
            model=XIAOMI_MODEL,
            messages=[
                {"role": "system", "content": "你是一个结果汇总器。根据任务和各步骤的执行结果，生成一个清晰、完整的最终回答。"},
                {"role": "user", "content": f"任务: {task}\n\n执行结果:\n{summary_context}\n\n请生成最终回答。"}
            ],
            temperature=0,
        )
        
        final_answer = response.choices[0].message.content
        
        self._log(f"\n{'='*60}")
        self._log(f"✅ 最终回答:")
        self._log(f"{'='*60}")
        self._log(final_answer)
        
        return final_answer


# ============================================================
# 演示
# ============================================================

def demo():
    """Plan-and-Execute 演示"""
    agent = PlanAndExecuteAgent(verbose=True)
    
    # 示例1：需要多步推理的任务
    agent.run("Python 和 Rust 分别是谁创建的？它们的年龄差是多少？")
    
    print("\n" + "=" * 60 + "\n")
    
    # 示例2：需要搜索+计算的任务
    agent.run("搜索 JavaScript 的创建年份，然后计算它已经诞生了多少年")


if __name__ == "__main__":
    demo()


"""
================================================================
📝 学习要点总结

1. Plan-and-Execute vs ReAct：
   - ReAct: 边想边做，灵活但可能走弯路
   - Plan-and-Execute: 先想好再做，高效但可能不够灵活
   - 复杂任务适合 Plan-and-Execute，简单任务适合 ReAct

2. 三个核心组件：
   - Planner（规划器）: 将任务分解为步骤
   - Executor（执行器）: 执行单个步骤
   - Replanner（重规划器）: 根据结果调整计划

3. 重规划的重要性：
   - 执行过程中可能出现意外
   - 某些步骤的结果可能改变后续计划
   - 动态调整让 Agent 更智能

4. 适用场景：
   - 需要多步推理的复杂任务
   - 需要先收集信息再计算的任务
   - 项目管理、研究分析等

5. 与框架的关系：
   - LangGraph 的 Plan-and-Execute 模板
   - LlamaIndex 的 SubQuestionQueryEngine
   - 理解了手写版本，用框架就是"换一种写法"

================================================================
"""