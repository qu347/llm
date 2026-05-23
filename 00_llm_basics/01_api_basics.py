"""
================================================================
LLM API 基础：参数、流式输出、错误处理
================================================================

🎯 为什么从这里开始？

在学习 Agent 之前，你需要先掌握 LLM API 的基本用法。
这是一切的基础——Agent 的"大脑"就是 LLM。

本节涵盖：
  1. API 基本调用和参数详解
  2. 流式输出（Streaming）
  3. 对话管理（多轮对话）
  4. 错误处理和重试机制

================================================================

📐 LLM API 调用的基本流程：

  你的代码 ──HTTP请求──→ API 服务器 ──→ LLM 推理 ──→ 返回结果
     │                                              │
     │  需要提供：                                    │
     │  - api_key（身份认证）                         │
     │  - model（选择模型）                           │
     │  - messages（对话内容）                        │
     │  - temperature 等参数（控制输出）               │
     │                                              │
     └──────────────────────────────────────────────┘

================================================================
"""

import json
import time
from openai import OpenAI


# ============================================================
# API 配置
# ============================================================

XIAOMI_API_KEY = "tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu"
XIAOMI_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"
XIAOMI_MODEL = "mimo-v2.5-pro"


def get_client():
    """创建 OpenAI 客户端"""
    return OpenAI(api_key=XIAOMI_API_KEY, base_url=XIAOMI_BASE_URL)


# ============================================================
# 第一部分：API 基本调用和参数详解
# ============================================================

def demo_basic_call():
    """
    最基本的 API 调用
    
    messages 的格式：
    [
        {"role": "system", "content": "系统提示词"},    ← 定义 AI 的角色和行为
        {"role": "user", "content": "用户的问题"},      ← 用户输入
        {"role": "assistant", "content": "AI 的回复"},  ← AI 的历史回复（可选）
    ]
    
    role 的类型：
    - system: 系统提示词，定义 AI 的身份、能力、规则
    - user: 用户输入
    - assistant: AI 的回复（用于多轮对话）
    - tool: 工具调用结果（Function Calling 时使用）
    """
    print("=" * 60)
    print("  1. 基本 API 调用")
    print("=" * 60)
    
    client = get_client()
    
    response = client.chat.completions.create(
        model=XIAOMI_MODEL,
        messages=[
            {"role": "system", "content": "你是一个友好的助手，用简洁的中文回答。"},
            {"role": "user", "content": "什么是 AI Agent？用一句话解释。"}
        ],
    )
    
    # response 的结构：
    # response.choices[0].message.content  → AI 的回复文本
    # response.usage.prompt_tokens         → 输入 token 数
    # response.usage.completion_tokens     → 输出 token 数
    # response.usage.total_tokens          → 总 token 数
    
    print(f"回复: {response.choices[0].message.content}")
    print(f"Token 使用: {response.usage.total_tokens} "
          f"(输入:{response.usage.prompt_tokens} + 输出:{response.usage.completion_tokens})")


def demo_parameters():
    """
    关键参数详解
    
    temperature（温度）：控制输出的随机性
    - 0.0: 确定性输出，每次结果几乎一样（适合代码生成、数据提取）
    - 0.7: 适中的创造性（适合日常对话）
    - 1.0+: 高创造性，输出更随机（适合创意写作）
    
    max_tokens: 限制输出的最大 token 数
    - 防止输出过长
    - 节省 token 费用
    
    top_p: 另一种控制随机性的方式
    - 通常和 temperature 二选一使用
    - top_p=0.1 表示只考虑概率最高的前 10% 的 token
    """
    print("\n" + "=" * 60)
    print("  2. 参数对比演示")
    print("=" * 60)
    
    client = get_client()
    prompt = "用一个有趣的比喻解释什么是 Agent"
    
    for temp in [0.0, 0.7, 1.2]:
        print(f"\n--- temperature = {temp} ---")
        try:
            response = client.chat.completions.create(
                model=XIAOMI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=temp,
                max_tokens=200,
            )
            content = response.choices[0].message.content
            if content:
                print(f"回复: {content}")
            else:
                # 某些模型在特定 temperature 下可能返回空内容
                # 尝试用默认 temperature 重试
                print(f"回复为空，用默认 temperature 重试...")
                response2 = client.chat.completions.create(
                    model=XIAOMI_MODEL,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=20000,
                )
                print(f"回复: {response2.choices[0].message.content or '(仍然为空)'}")
        except Exception as e:
            print(f"调用出错: {e}")


# ============================================================
# 第二部分：流式输出（Streaming）
# ============================================================

def demo_streaming():
    """
    流式输出：逐字显示回复，而不是等全部生成完再显示
    
    为什么需要流式？
    - 用户体验更好：看到文字逐字出现，而不是等待几秒后突然出现一大段
    - 减少感知延迟：第一个字很快就出现
    - ChatGPT 网页版就是用的流式输出
    
    实现方式：设置 stream=True
    返回的不再是完整的 response，而是一个迭代器
    每次迭代返回一小段文本（delta）
    """
    print("\n" + "=" * 60)
    print("  3. 流式输出（Streaming）")
    print("=" * 60)
    
    client = get_client()
    
    print("\n回复（逐字显示）: ", end="", flush=True)
    
    stream = client.chat.completions.create(
        model=XIAOMI_MODEL,
        messages=[
            {"role": "user", "content": "用3句话介绍 Python 语言的特点"}
        ],
        stream=True,  # 开启流式输出
    )
    
    full_response = ""
    for chunk in stream:
        # chunk.choices[0].delta.content 是这一小段的文本
        # 可能为 None（流的开始和结束时）
        # 某些 API 在流结束时会发送空 choices 列表，需要先检查
        if not chunk.choices:
            continue
        content = chunk.choices[0].delta.content
        if content:
            print(content, end="", flush=True)  # flush=True 立即显示
            full_response += content
    
    print()  # 换行
    print(f"\n完整回复长度: {len(full_response)} 字符")


# ============================================================
# 第三部分：多轮对话管理
# ============================================================

def demo_multi_turn():
    """
    多轮对话：维护对话历史
    
    关键理解：
    - LLM 没有"记忆"！每次请求都是独立的
    - 所谓"多轮对话"，是我们把历史消息一起发送给 LLM
    - LLM 看到的是完整的历史，然后生成回复
    
    消息列表的增长：
    第1轮: [system, user1]
    第2轮: [system, user1, assistant1, user2]
    第3轮: [system, user1, assistant1, user2, assistant2, user3]
    
    ⚠️ 这就是为什么需要记忆管理！
    消息越多 → token 越多 → 成本越高 → 可能超出上下文限制
    """
    print("\n" + "=" * 60)
    print("  4. 多轮对话管理")
    print("=" * 60)
    
    client = get_client()
    
    # 对话历史
    messages = [
        {"role": "system", "content": "你是一个友好的助手。记住用户的名字和喜好。"}
    ]
    
    # 模拟多轮对话
    conversations = [
        "你好，我叫张三，我喜欢编程",
        "我最喜欢什么编程语言？",
        "我的名字是什么？",
    ]
    
    for user_input in conversations:
        print(f"\n👤 用户: {user_input}")
        
        # 添加用户消息到历史
        messages.append({"role": "user", "content": user_input})
        
        # 调用 API（带上完整历史）
        response = client.chat.completions.create(
            model=XIAOMI_MODEL,
            messages=messages,
        )
        
        assistant_reply = response.choices[0].message.content
        print(f"🤖 助手: {assistant_reply}")
        
        # 将助手回复加入历史（下一轮对话时 LLM 能看到）
        messages.append({"role": "assistant", "content": assistant_reply})
        
        # 显示当前消息数量
        print(f"   📊 当前历史: {len(messages)} 条消息")


# ============================================================
# 第四部分：错误处理和重试机制
# ============================================================

def demo_error_handling():
    """
    生产环境必须有错误处理！
    
    常见错误：
    1. RateLimitError: 请求太频繁，被限流
    2. APIError: 服务器内部错误
    3. Timeout: 请求超时
    4. AuthenticationError: API Key 无效
    
    重试策略：
    - 指数退避：每次重试等待时间翻倍（1s → 2s → 4s → 8s）
    - 设置最大重试次数
    - 区分可重试错误和不可重试错误
    """
    print("\n" + "=" * 60)
    print("  4. 错误处理和重试机制")
    print("=" * 60)
    
    from openai import (
        APIError,
        RateLimitError,
        APITimeoutError,
        APIConnectionError,
    )
    
    def call_with_retry(client, messages, max_retries=3, **kwargs):
        """
        带重试机制的 API 调用
        
        这是生产环境的标准做法：
        1. 尝试调用 API
        2. 如果失败，等待一段时间后重试
        3. 等待时间指数增长（避免频繁重试被封）
        4. 超过最大重试次数后放弃
        """
        for attempt in range(max_retries):
            try:
                response = client.chat.completions.create(
                    model=XIAOMI_MODEL,
                    messages=messages,
                    **kwargs,
                )
                return response
                
            except RateLimitError:
                # 被限流：等待后重试
                wait_time = 2 ** attempt  # 1s, 2s, 4s
                print(f"  ⚠️ 被限流，等待 {wait_time}s 后重试 ({attempt+1}/{max_retries})")
                time.sleep(wait_time)
                
            except APITimeoutError:
                # 超时：等待后重试
                wait_time = 2 ** attempt
                print(f"  ⚠️ 请求超时，等待 {wait_time}s 后重试 ({attempt+1}/{max_retries})")
                time.sleep(wait_time)
                
            except APIConnectionError:
                # 网络连接问题
                wait_time = 2 ** attempt
                print(f"  ⚠️ 网络连接失败，等待 {wait_time}s 后重试 ({attempt+1}/{max_retries})")
                time.sleep(wait_time)
                
            except APIError as e:
                # 其他 API 错误
                print(f"  ❌ API 错误: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise
                    
            except Exception as e:
                # 未知错误（不重试）
                print(f"  ❌ 未知错误: {e}")
                raise
        
        print(f"  ❌ 达到最大重试次数 ({max_retries})")
        return None
    
    # 测试正常调用
    client = get_client()
    result = call_with_retry(
        client,
        [{"role": "user", "content": "你好，简短回复"}]
    )
    if result:
        print(f"  ✅ 调用成功: {result.choices[0].message.content}")


# ============================================================
# 第五部分：Token 计数和成本控制
# ============================================================

def demo_token_awareness():
    """
    Token 是 LLM 的计费单位
    
    基本概念：
    - 1 个中文字 ≈ 1-2 个 token
    - 1 个英文单词 ≈ 1 个 token
    - API 按 token 数收费（输入 + 输出）
    
    成本控制技巧：
    1. 精简 system prompt（但不要影响效果）
    2. 管理对话历史长度（滑动窗口、摘要）
    3. 设置 max_tokens 限制输出长度
    4. 选择合适的模型（小模型便宜但能力弱）
    """
    print("\n" + "=" * 60)
    print("  5. Token 计数和成本控制")
    print("=" * 60)
    
    client = get_client()
    
    # 不同长度的输入
    test_cases = [
        ("短文本", "你好"),
        ("中等文本", "请详细解释什么是人工智能，包括它的定义、历史和应用领域"),
        ("长文本", "请写一篇500字的文章，主题是人工智能的发展历程，从图灵测试开始，"
                   "到专家系统，再到深度学习和大语言模型时代"),
    ]
    
    for name, prompt in test_cases:
        response = client.chat.completions.create(
            model=XIAOMI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200,  # 限制输出长度
        )
        
        usage = response.usage
        print(f"\n  {name}:")
        print(f"    输入: {usage.prompt_tokens} tokens")
        print(f"    输出: {usage.completion_tokens} tokens")
        print(f"    总计: {usage.total_tokens} tokens")


# ============================================================
# 运行所有演示
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  LLM API 基础 - 学习示例")
    print("=" * 60)
    
    demo_basic_call()
    demo_parameters()
    demo_streaming()
    demo_multi_turn()
    demo_error_handling()
    demo_token_awareness()
    
    print("\n" + "=" * 60)
    print("  ✅ 所有演示完成！")
    print("=" * 60)


"""
================================================================
📝 学习要点总结

1. messages 是 LLM API 的核心：
   - system: 定义 AI 的身份和规则
   - user: 用户输入
   - assistant: AI 的历史回复
   - tool: 工具调用结果
   - LLM 没有记忆，"多轮对话"靠的是发送完整历史

2. 关键参数：
   - temperature: 控制随机性（0=确定，1+=创造性）
   - max_tokens: 限制输出长度
   - stream: 流式输出

3. 流式输出（Streaming）：
   - 设置 stream=True
   - 逐 chunk 接收，逐字显示
   - 大幅改善用户体验

4. 错误处理是必须的：
   - 指数退避重试
   - 区分错误类型
   - 设置最大重试次数

5. Token 是计费单位：
   - 1 中文字 ≈ 1-2 tokens
   - 管理对话历史长度控制成本
   - 用 max_tokens 限制输出

================================================================
"""