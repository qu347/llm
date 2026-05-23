"""
================================================================
图片理解：让 LLM "看懂" 图片
================================================================

🎯 为什么需要图片理解？

很多 Agent 场景需要理解视觉信息：
- 识别截图中的 UI 元素 → 自动化测试 Agent
- 分析文档图片 → 文档处理 Agent
- 理解图表数据 → 数据分析 Agent

本节涵盖：
  1. 通过图片 URL 传入图片
  2. 通过 Base64 编码传入本地图片
  3. 多图输入与对比分析
  4. 实际应用场景示例

================================================================

📐 图片理解的基本原理：

  传统 LLM 只能处理文本：
    "请描述这张图片" → ❌ 我看不到图片

  多模态 LLM 可以同时处理文本和图片：
    [图片数据] + "请描述这张图片" → ✅ 描述图片内容

  图片传入方式：
  ┌─────────────────────────────────────────────┐
  │  方式 1: 图片 URL                            │
  │    用户消息 → [image_url: https://.../a.png] │
  │           → [text: "描述这张图"]              │
  │    适用于：图片在公网可访问                    │
  ├─────────────────────────────────────────────┤
  │  方式 2: Base64 编码                         │
  │    用户消息 → [image_url: data:image/png;     │
  │               base64,iVBORw0KGgo...]         │
  │           → [text: "描述这张图"]              │
  │    适用于：本地图片，无法通过 URL 访问         │
  └─────────────────────────────────────────────┘

================================================================

⚠️ 关键概念：messages 中的 content 不再是纯字符串！

  纯文本调用：
    {"role": "user", "content": "你好"}

  带图片的调用：
    {"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": "图片地址"}},
        {"type": "text", "text": "请描述图片"}
    ]}

  content 从 string 变成了 list（数组），每个元素指定 type

================================================================
"""

import os
import base64
import httpx
from openai import OpenAI


# ============================================================
# API 配置
# ============================================================

XIAOMI_API_KEY = "tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu"
XIAOMI_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"

# 图片理解使用的模型（根据官方文档，mimo-v2.5 支持图片理解）
VISION_MODEL = "mimo-v2.5"


def get_client():
    """创建 OpenAI 客户端"""
    return OpenAI(api_key=XIAOMI_API_KEY, base_url=XIAOMI_BASE_URL)


# ============================================================
# 第一部分：通过图片 URL 传入图片
# ============================================================

def demo_image_url():
    """
    最简单的图片理解方式：直接传入图片的 URL 地址

    适用场景：图片已经存储在公网可访问的服务器上
    限制：单张图片不超过 50MB，支持 JPEG/PNG/GIF/WebP/BMP

    messages 格式变化：
    ┌──────────────────────────────────────────────────────┐
    │  content 从单个字符串 → 变成一个数组（list）          │
    │                                                      │
    │  [                                                   │
    │    {                                                 │
    │      "type": "image_url",       ← 指定这是图片       │
    │      "image_url": {                                  │
    │        "url": "https://xxx.png" ← 图片地址           │
    │      }                                               │
    │    },                                                │
    │    {                                                 │
    │      "type": "text",            ← 指定这是文本       │
    │      "text": "请描述这张图片"   ← 用户的问题         │
    │    }                                                 │
    │  ]                                                   │
    └──────────────────────────────────────────────────────┘
    """
    print("=" * 60)
    print("  1. 通过图片 URL 理解图片")
    print("=" * 60)

    client = get_client()

    # 使用官方示例图片
    image_url = "https://example-files.cnbj1.mi-fds.com/example-files/image/image_example.png"

    response = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {
                "role": "system",
                "content": "你是一个图片分析助手，用简洁的中文描述图片内容。"
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": image_url
                        }
                    },
                    {
                        "type": "text",
                        "text": "请描述这张图片的内容"
                    }
                ]
            }
        ],
        max_completion_tokens=1024,
    )

    print(f"\n图片 URL: {image_url}")
    print(f"\n模型回复:\n{response.choices[0].message.content}")
    print(f"\nToken 使用: 输入={response.usage.prompt_tokens}, "
          f"输出={response.usage.completion_tokens}, "
          f"总计={response.usage.total_tokens}")


# ============================================================
# 第二部分：通过 Base64 编码传入本地图片
# ============================================================

def image_to_base64(image_path: str) -> str:
    """
    将本地图片文件转换为 Base64 编码字符串

    为什么需要 Base64？
    - URL 方式只能传入公网可访问的图片
    - 本地文件、内网图片无法通过 URL 访问
    - Base64 将二进制图片数据编码为文本，可以嵌入 JSON 请求中

    编码格式：data:{MIME_TYPE};base64,{BASE64_DATA}
    例如：data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA...

    ⚠️ 注意：Base64 编码会比原始文件大约 33%
    """
    # 根据文件扩展名确定 MIME 类型
    ext = os.path.splitext(image_path)[1].lower()
    mime_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
        ".bmp": "image/bmp",
    }
    mime_type = mime_types.get(ext, "image/png")

    # 读取文件并编码
    with open(image_path, "rb") as f:
        base64_data = base64.b64encode(f.read()).decode("utf-8")

    return f"data:{mime_type};base64,{base64_data}"


def demo_base64_image():
    """
    通过 Base64 编码传入本地图片

    适用场景：
    - 图片存储在本地，无法通过公网 URL 访问
    - 需要分析本地截图、文档图片等

    限制：
    - Base64 编码后的字符串不超过 50MB
    - 编码会使文件体积增大约 33%
    """
    print("\n" + "=" * 60)
    print("  2. 通过 Base64 编码传入本地图片")
    print("=" * 60)

    client = get_client()

    # 创建一个测试图片（如果没有本地图片，用 PIL 生成一个简单的）
    test_image_path = "test_image.png"
    try:
        from PIL import Image, ImageDraw

        # 创建一个简单的测试图片
        img = Image.new("RGB", (200, 100), color="white")
        draw = ImageDraw.Draw(img)
        draw.rectangle([10, 10, 190, 90], outline="blue", width=3)
        draw.text((50, 35), "Hello AI!", fill="blue")
        img.save(test_image_path)
        print(f"  ✅ 已生成测试图片: {test_image_path}")
    except ImportError:
        print("  ⚠️ 未安装 PIL，跳过测试图片生成")
        print("  请准备一张本地图片，修改 test_image_path 变量后运行")
        return

    # 方式一：使用 OpenAI SDK 的辅助方法（推荐）
    # OpenAI SDK 支持直接传入本地文件路径
    # 但我们这里手动演示 Base64 编码过程，帮助理解原理
    base64_url = image_to_base64(test_image_path)
    print(f"  📎 Base64 编码长度: {len(base64_url)} 字符")
    print(f"  📎 编码前缀: {base64_url[:50]}...")

    response = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": base64_url  # data:image/png;base64,...
                        }
                    },
                    {
                        "type": "text",
                        "text": "请描述这张图片中有什么内容"
                    }
                ]
            }
        ],
        max_completion_tokens=1024,
    )

    print(f"\n模型回复:\n{response.choices[0].message.content}")

    # 清理测试文件
    if os.path.exists(test_image_path):
        os.remove(test_image_path)
        print(f"\n  🗑️ 已清理测试图片: {test_image_path}")


# ============================================================
# 第三部分：多图输入与对比分析
# ============================================================

def demo_multi_image():
    """
    同时传入多张图片，让模型进行对比分析

    适用场景：
    - 对比两张图片的差异
    - 分析一系列相关图片
    - 图片分类和聚类

    content 数组中可以包含多个 image_url 元素
    """
    print("\n" + "=" * 60)
    print("  3. 多图输入与对比分析")
    print("=" * 60)

    client = get_client()

    # 使用两张不同的图片 URL
    image_url_1 = "https://example-files.cnbj1.mi-fds.com/example-files/image/image_example.png"
    image_url_2 = "https://example-files.cnbj1.mi-fds.com/example-files/image/image_example.png"

    response = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": image_url_1
                        }
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": image_url_2
                        }
                    },
                    {
                        "type": "text",
                        "text": "请描述这两张图片的联系和区别"
                    }
                ]
            }
        ],
        max_completion_tokens=1024,
    )

    print(f"\n图片 1: {image_url_1}")
    print(f"图片 2: {image_url_2}")
    print(f"\n模型回复:\n{response.choices[0].message.content}")


# ============================================================
# 第四部分：实际应用场景——截图分析 Agent
# ============================================================

def demo_screenshot_analysis():
    """
    实际应用：让 Agent 分析网页截图

    这是一个 Agent 应用场景的演示：
    1. 用户提供一张截图
    2. Agent 分析截图中的 UI 元素
    3. Agent 给出操作建议

    这种模式可以用于：
    - 自动化测试：分析 UI 截图，判断页面状态
    - 辅助工具：帮助视障用户理解界面内容
    - 设计审查：分析设计稿，给出改进建议
    """
    print("\n" + "=" * 60)
    print("  4. 实际应用：截图分析")
    print("=" * 60)

    client = get_client()

    image_url = "https://example-files.cnbj1.mi-fds.com/example-files/image/image_example.png"

    # 用 system prompt 定义 Agent 的分析能力
    response = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {
                "role": "system",
                "content": """你是一个专业的图片分析助手。请按照以下格式分析图片：

1. **场景描述**：简要描述图片的整体场景
2. **关键元素**：列出图片中的主要元素（物体、人物、文字等）
3. **细节分析**：注意到的有趣细节
4. **总结**：一句话总结图片内容"""
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": image_url
                        }
                    },
                    {
                        "type": "text",
                        "text": "请按照系统提示中的格式，详细分析这张图片"
                    }
                ]
            }
        ],
        max_completion_tokens=2048,
    )

    print(f"\n图片: {image_url}")
    print(f"\n{'─' * 40}")
    print("📊 分析结果：")
    print(f"{'─' * 40}")
    print(response.choices[0].message.content)


# ============================================================
# 第五部分：便捷工具函数
# ============================================================

def ask_about_image(
    image_source: str,
    question: str,
    system_prompt: str = "你是一个图片分析助手，用简洁的中文回答。",
    max_tokens: int = 1024,
    is_local_file: bool = False,
) -> str:
    """
    便捷函数：一行代码完成图片理解

    参数：
        image_source: 图片 URL 或本地文件路径
        question: 对图片提出的问题
        system_prompt: 系统提示词
        max_tokens: 最大输出 token 数
        is_local_file: 是否为本地文件（自动进行 Base64 编码）

    使用示例：
        # URL 方式
        answer = ask_about_image("https://example.com/cat.jpg", "这是什么动物？")

        # 本地文件方式
        answer = ask_about_image("./photo.png", "图片里有几个人？", is_local_file=True)
    """
    client = get_client()

    # 处理图片来源
    if is_local_file:
        image_url = image_to_base64(image_source)
    else:
        image_url = image_source

    response = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": image_url}
                    },
                    {"type": "text", "text": question}
                ]
            }
        ],
        max_completion_tokens=max_tokens,
    )

    return response.choices[0].message.content


# ============================================================
# 运行所有演示
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  图片理解 - 学习示例")
    print("=" * 60)

    # 1. 图片 URL 方式
    demo_image_url()

    # 2. Base64 编码方式（需要 PIL 库）
    # demo_base64_image()

    # 3. 多图对比
    demo_multi_image()

    # 4. 实际应用场景
    demo_screenshot_analysis()

    # 5. 便捷函数示例
    print("\n" + "=" * 60)
    print("  5. 便捷函数示例")
    print("=" * 60)
    answer = ask_about_image(
        "https://example-files.cnbj1.mi-fds.com/example-files/image/image_example.png",
        "这张图片是什么季节的场景？"
    )
    print(f"\n问题: 这张图片是什么季节的场景？")
    print(f"回答: {answer}")

    print("\n" + "=" * 60)
    print("  ✅ 所有演示完成！")
    print("=" * 60)


"""
================================================================
📝 学习要点总结

1. 图片理解的核心：content 从 string 变成 list
   - 纯文本: {"content": "你好"}
   - 带图片: {"content": [{"type": "image_url", ...}, {"type": "text", ...}]}

2. 两种图片传入方式：
   - URL 方式：图片在公网可访问，直接传 URL
   - Base64 方式：本地图片，编码为 Base64 字符串后传入
   - 格式：data:{MIME_TYPE};base64,{BASE64_DATA}

3. 多图输入：
   - content 数组中放入多个 image_url 元素
   - 模型可以同时理解多张图片并进行对比分析

4. 图片限制：
   - 支持格式：JPEG, PNG, GIF, WebP, BMP
   - 单张大小：不超过 50MB
   - 图片数量：受模型上下文长度限制

5. Agent 应用场景：
   - 截图分析 → 自动化测试 Agent
   - 文档图片识别 → 文档处理 Agent
   - 图表分析 → 数据分析 Agent
   - UI 理解 → 界面自动化 Agent

================================================================
"""