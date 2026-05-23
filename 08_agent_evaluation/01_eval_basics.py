"""
================================================================
Agent 评估：如何测试和衡量 Agent 的质量
================================================================

🎯 为什么需要评估？

"你无法改善你无法衡量的东西。" —— Peter Drucker

Agent 开发完成后，你需要知道：
- 它回答得准不准？（准确性）
- 它会不会编造信息？（幻觉率）
- 它调用工具对不对？（工具使用准确率）
- 它的响应速度如何？（延迟）
- 它的成本是多少？（token 消耗）

================================================================

📐 评估维度：

  ┌──────────────────────────────────────────────────────┐
  │                  Agent 评估框架                       │
  │                                                      │
  │  1. 功能评估                                          │
  │     ├── 回答准确性（和标准答案对比）                    │
  │     ├── 工具选择正确率（是否选对了工具）                │
  │     └── 任务完成率（是否成功完成任务）                  │
  │                                                      │
  │  2. 质量评估                                          │
  │     ├── 幻觉率（是否编造了不存在的信息）                │
  │     ├── 一致性（多次运行结果是否一致）                  │
  │     └── 安全性（是否泄露敏感信息）                     │
  │                                                      │
  │  3. 性能评估                                          │
  │     ├── 响应延迟（从输入到输出的时间）                  │
  │     ├── token 消耗（输入+输出的 token 数）             │
  │     └── 工具调用次数（完成任务用了几次工具）            │
  └──────────────────────────────────────────────────────┘

================================================================
"""

import json
import time
from datetime import datetime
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
# 第一部分：测试用例管理
# ============================================================

class TestCase:
    """单个测试用例"""
    
    def __init__(
        self,
        name: str,
        input_text: str,
        expected_answer: str = "",
        expected_tools: list[str] = None,
        category: str = "general",
    ):
        self.name = name
        self.input_text = input_text
        self.expected_answer = expected_answer
        self.expected_tools = expected_tools or []
        self.category = category


# 标准测试用例集
TEST_CASES = [
    TestCase(
        name="简单问答",
        input_text="你好",
        expected_answer="",
        category="basic",
    ),
    TestCase(
        name="知识查询",
        input_text="Python 是什么？",
        expected_answer="Python 是一种编程语言",
        expected_tools=["search_knowledge"],
        category="tool_use",
    ),
    TestCase(
        name="数学计算",
        input_text="计算 123 + 456",
        expected_answer="579",
        expected_tools=["calculate"],
        category="tool_use",
    ),
    TestCase(
        name="多工具调用",
        input_text="现在几点了？帮我记录：学习了 Agent",
        expected_tools=["get_current_time", "manage_notes"],
        category="multi_tool",
    ),
]


# ============================================================
# 第二部分：评估器
# ============================================================

class AgentEvaluator:
    """
    Agent 评估器
    
    提供多种评估方法：
    1. 精确匹配：回答是否包含预期关键词
    2. LLM 评估：用另一个 LLM 判断回答质量
    3. 工具检查：是否使用了预期的工具
    4. 性能统计：延迟、token 消耗等
    """
    
    def __init__(self):
        self.client = get_client()
        self.results = []
    
    # ──────────────────────────────────────────────
    # 方法1：关键词匹配评估
    # ──────────────────────────────────────────────
    
    def eval_keyword_match(self, actual: str, expected: str) -> dict:
        """
        关键词匹配：检查回答是否包含预期的关键词
        
        简单但有效，适合快速验证
        """
        if not expected:
            return {"score": 1.0, "method": "keyword_match", "note": "无预期答案，跳过"}
        
        # 将预期答案按逗号/分号分割为关键词
        keywords = [kw.strip() for kw in expected.replace("，", ",").replace("；", ";").split(",;") if kw.strip()]
        
        matched = [kw for kw in keywords if kw in actual]
        score = len(matched) / len(keywords) if keywords else 0.0
        
        return {
            "score": score,
            "method": "keyword_match",
            "keywords": keywords,
            "matched": matched,
            "missed": [kw for kw in keywords if kw not in actual],
        }
    
    # ──────────────────────────────────────────────
    # 方法2：LLM 评估（LLM-as-Judge）
    # ──────────────────────────────────────────────
    
    def eval_llm_judge(self, question: str, answer: str, expected: str = "") -> dict:
        """
        LLM-as-Judge：用 LLM 来评估回答质量
        
        这是目前最流行的 Agent 评估方法：
        - 用一个强大的 LLM 作为"评委"
        - 给它问题、回答、（可选的）标准答案
        - 让它打分并给出理由
        
        优点：能理解语义，比关键词匹配更准确
        缺点：有成本，且 LLM 评委本身可能有偏见
        """
        prompt = f"""请评估以下 AI 助手的回答质量。

用户问题：{question}
AI 回答：{answer}
{"标准参考答案：" + expected if expected else ""}

请从以下维度打分（0-10分）：
1. 准确性：回答是否正确
2. 完整性：是否回答了问题的所有部分
3. 有用性：回答是否对用户有帮助

请返回 JSON 格式：
{{"accuracy": 分数, "completeness": 分数, "usefulness": 分数, "overall": 总分, "reason": "评分理由"}}"""
        
        try:
            response = self.client.chat.completions.create(
                model=XIAOMI_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个严格的 AI 回答质量评估专家。请客观评分。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0,
                response_format={"type": "json_object"},
            )
            
            result = json.loads(response.choices[0].message.content)
            result["method"] = "llm_judge"
            return result
            
        except Exception as e:
            return {"method": "llm_judge", "error": str(e), "overall": 0}
    
    # ──────────────────────────────────────────────
    # 方法3：工具使用检查
    # ──────────────────────────────────────────────
    
    def eval_tool_usage(self, actual_tools: list[str], expected_tools: list[str]) -> dict:
        """
        检查工具使用是否正确
        
        指标：
        - precision: 使用的工具中有多少是正确的
        - recall: 应该使用的工具中有多少被使用了
        - f1: precision 和 recall 的调和平均
        """
        if not expected_tools:
            return {"score": 1.0, "method": "tool_usage", "note": "无预期工具，跳过"}
        
        actual_set = set(actual_tools)
        expected_set = set(expected_tools)
        
        correct = actual_set & expected_set
        precision = len(correct) / len(actual_set) if actual_set else 0.0
        recall = len(correct) / len(expected_set) if expected_set else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        
        return {
            "score": f1,
            "method": "tool_usage",
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "expected": list(expected_set),
            "actual": list(actual_set),
            "correct": list(correct),
            "missing": list(expected_set - actual_set),
            "extra": list(actual_set - expected_set),
        }
    
    # ──────────────────────────────────────────────
    # 方法4：一致性测试
    # ──────────────────────────────────────────────
    
    def eval_consistency(self, agent_func, question: str, num_runs: int = 3) -> dict:
        """
        一致性测试：同一个问题多次运行，结果是否一致
        
        高一致性 = Agent 行为可预测
        低一致性 = Agent 行为不稳定（可能是 temperature 太高）
        """
        answers = []
        for i in range(num_runs):
            answer = agent_func(question)
            answers.append(answer)
        
        # 用 LLM 判断回答是否一致
        prompt = f"""请判断以下 {num_runs} 个回答是否一致（表达方式不同但意思相同也算一致）。

问题：{question}
回答列表：
{json.dumps(answers, ensure_ascii=False, indent=2)}

请返回 JSON：
{{"is_consistent": true/false, "reason": "判断理由"}}"""
        
        try:
            response = self.client.chat.completions.create(
                model=XIAOMI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
                response_format={"type": "json_object"},
            )
            result = json.loads(response.choices[0].message.content)
            result["method"] = "consistency"
            result["num_runs"] = num_runs
            result["answers"] = answers
            return result
        except Exception as e:
            return {"method": "consistency", "error": str(e)}


# ============================================================
# 第三部分：批量评估
# ============================================================

def run_evaluation():
    """
    运行完整的评估流程
    
    这个函数演示了如何系统地评估一个 Agent
    """
    print("=" * 60)
    print("  Agent 评估演示")
    print("=" * 60)
    
    evaluator = AgentEvaluator()
    
    # 模拟 Agent 的回答（实际项目中替换为真实 Agent 调用）
    mock_answers = {
        "简单问答": "你好！我是学习助手，很高兴为你服务。",
        "知识查询": "Python 是一种高级编程语言，由 Guido van Rossum 于 1991 年创建。",
        "数学计算": "123 + 456 = 579",
        "多工具调用": "现在是 2024 年 1 月 1 日 12:00:00。已记录：学习了 Agent。",
    }
    
    mock_tools = {
        "简单问答": [],
        "知识查询": ["search_knowledge"],
        "数学计算": ["calculate"],
        "多工具调用": ["get_current_time", "manage_notes"],
    }
    
    all_results = []
    
    for test_case in TEST_CASES:
        print(f"\n--- 测试: {test_case.name} ---")
        
        answer = mock_answers.get(test_case.name, "默认回答")
        tools_used = mock_tools.get(test_case.name, [])
        
        result = {
            "test_name": test_case.name,
            "category": test_case.category,
            "input": test_case.input_text,
            "answer": answer,
        }
        
        # 评估1：关键词匹配
        kw_result = evaluator.eval_keyword_match(answer, test_case.expected_answer)
        result["keyword_match"] = kw_result
        print(f"  关键词匹配: {kw_result['score']:.2f}")
        
        # 评估2：LLM 评估
        llm_result = evaluator.eval_llm_judge(test_case.input_text, answer, test_case.expected_answer)
        result["llm_judge"] = llm_result
        print(f"  LLM 评分: {llm_result.get('overall', 'N/A')}/10")
        
        # 评估3：工具使用
        tool_result = evaluator.eval_tool_usage(tools_used, test_case.expected_tools)
        result["tool_usage"] = tool_result
        print(f"  工具使用 F1: {tool_result['score']:.2f}")
        
        all_results.append(result)
    
    # 汇总
    print(f"\n{'='*60}")
    print(f"  📊 评估汇总")
    print(f"{'='*60}")
    
    avg_kw = sum(r["keyword_match"]["score"] for r in all_results) / len(all_results)
    avg_tool = sum(r["tool_usage"]["score"] for r in all_results) / len(all_results)
    
    print(f"  测试用例数: {len(all_results)}")
    print(f"  平均关键词匹配: {avg_kw:.2f}")
    print(f"  平均工具使用 F1: {avg_tool:.2f}")
    
    return all_results


# ============================================================
# 运行
# ============================================================

if __name__ == "__main__":
    run_evaluation()


"""
================================================================
📝 学习要点总结

1. 评估是 Agent 开发的关键环节：
   - 没有评估 = 不知道 Agent 好不好
   - 评估驱动迭代：发现问题 → 改进 → 再评估

2. 四种评估方法：
   - 关键词匹配：简单快速，适合初筛
   - LLM-as-Judge：最准确，但有成本
   - 工具使用检查：验证 Function Calling 是否正确
   - 一致性测试：验证 Agent 行为是否稳定

3. 评估指标：
   - 准确性：回答是否正确
   - 完整性：是否回答了所有部分
   - 工具使用 F1：precision 和 recall 的平衡
   - 一致性：多次运行结果是否稳定

4. 实际项目建议：
   - 建立测试用例集（至少 20-50 个）
   - 覆盖不同场景（简单/复杂/边界情况）
   - 自动化评估流程
   - 每次改动后都跑评估

5. 评估的局限性：
   - LLM 评委本身可能有偏见
   - 有些质量维度难以量化（如"是否有帮助"）
   - 评估结果是参考，不是绝对标准

================================================================
"""