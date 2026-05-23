# OpenAI Python SDK (v2.33.0) — `from openai import OpenAI` 完整 API 参考

> 自动生成于 2026/05/08，基于 `openai==2.33.0`

---

## 目录

1. [OpenAI 客户端顶层方法](#1-openai-客户端顶层方法)
2. [audio — 音频处理](#2-audio--音频处理)
3. [batches — 批处理](#3-batches--批处理)
4. [beta — Beta 功能](#4-beta--beta-功能)
5. [chat — 聊天补全](#5-chat--聊天补全)
6. [completions — 文本补全（Legacy）](#6-completions--文本补全legacy)
7. [containers — 容器管理](#7-containers--容器管理)
8. [conversations — 对话管理](#8-conversations--对话管理)
9. [embeddings — 文本嵌入](#9-embeddings--文本嵌入)
10. [evals — 评估](#10-evals--评估)
11. [files — 文件管理](#11-files--文件管理)
12. [fine_tuning — 微调](#12-fine_tuning--微调)
13. [images — 图像生成](#13-images--图像生成)
14. [models — 模型管理](#14-models--模型管理)
15. [moderations — 内容审核](#15-moderations--内容审核)
16. [realtime — 实时通信](#16-realtime--实时通信)
17. [responses — Responses API](#17-responses--responses-api)
18. [skills — 技能管理](#18-skills--技能管理)
19. [uploads — 分块上传](#19-uploads--分块上传)
20. [vector_stores — 向量存储](#20-vector_stores--向量存储)
21. [videos — 视频生成](#21-videos--视频生成)
22. [webhooks — Webhook 验证](#22-webhooks--webhook-验证)

---

## 1. OpenAI 客户端顶层方法

```python
from openai import OpenAI
client = OpenAI(api_key="sk-...")
```

### 1.1 HTTP 请求方法

| 方法 | 说明 |
|------|------|
| `client.request(...)` | 发送底层 HTTP 请求 |
| `client.get(...)` | 发送 GET 请求 |
| `client.post(...)` | 发送 POST 请求 |
| `client.put(...)` | 发送 PUT 请求 |
| `client.patch(...)` | 发送 PATCH 请求 |
| `client.delete(...)` | 发送 DELETE 请求 |
| `client.get_api_list(...)` | 获取 API 列表分页数据 |

### 1.2 客户端管理

| 方法/属性 | 说明 |
|-----------|------|
| `client.close()` | 关闭客户端连接 |
| `client.is_closed()` | 检查客户端是否已关闭 |
| `client.copy(...)` | 复制客户端实例 |
| `client.with_options(...)` | 创建带新选项的客户端副本 |

### 1.3 属性

| 属性 | 说明 |
|------|------|
| `client.base_url` | API 基础 URL |
| `client.auth_headers` | 认证头信息 |
| `client.custom_auth` | 自定义认证 |
| `client.default_headers` | 默认请求头 |
| `client.default_query` | 默认查询参数 |
| `client.user_agent` | User-Agent 字符串 |
| `client.qs` | 查询字符串工具 |
| `client.platform_headers` | 平台头信息（方法） |

### 1.4 响应包装器

| 属性 | 说明 |
|------|------|
| `client.with_raw_response` | 获取原始响应（含 headers/status_code） |
| `client.with_streaming_response` | 获取流式响应 |

---

## 2. audio — 音频处理

```python
client.audio
```

### 2.1 audio.speech — 语音合成 (TTS)

```python
client.audio.speech.create(
    model="tts-1",           # 模型: tts-1, tts-1-hd
    voice="alloy",           # 声音: alloy, echo, fable, onyx, nova, shimmer
    input="要转换的文本",      # 输入文本
    response_format="mp3",   # 输出格式: mp3, opus, aac, flac, wav, pcm
    speed=1.0                # 语速: 0.25 ~ 4.0
)
```

### 2.2 audio.transcriptions — 语音转文字 (STT)

```python
client.audio.transcriptions.create(
    model="whisper-1",       # 模型
    file=open("audio.mp3", "rb"),  # 音频文件
    language="zh",           # 语言代码（可选）
    prompt="",               # 提示文本（可选）
    response_format="json",  # 输出格式: json, text, srt, verbose_json, vtt
    temperature=0.0          # 温度
)
```

### 2.3 audio.translations — 语音翻译

```python
client.audio.translations.create(
    model="whisper-1",
    file=open("audio.mp3", "rb"),
    prompt="",
    response_format="json",
    temperature=0.0
)
```

---

## 3. batches — 批处理

```python
client.batches
```

| 方法 | 说明 |
|------|------|
| `client.batches.create(...)` | 创建批处理任务 |
| `client.batches.retrieve(batch_id)` | 获取批处理任务详情 |
| `client.batches.list(...)` | 列出所有批处理任务 |
| `client.batches.cancel(batch_id)` | 取消批处理任务 |

---

## 4. beta — Beta 功能

```python
client.beta
```

### 4.1 beta.assistants — 助手管理

| 方法 | 说明 |
|------|------|
| `client.beta.assistants.create(...)` | 创建助手 |
| `client.beta.assistants.retrieve(assistant_id)` | 获取助手详情 |
| `client.beta.assistants.update(assistant_id, ...)` | 更新助手 |
| `client.beta.assistants.delete(assistant_id)` | 删除助手 |
| `client.beta.assistants.list(...)` | 列出所有助手 |

### 4.2 beta.chat — Beta 聊天补全

```python
client.beta.chat.completions
```

| 方法 | 说明 |
|------|------|
| `client.beta.chat.completions.create(...)` | 创建聊天补全（支持结构化输出） |
| `client.beta.chat.completions.parse(...)` | 解析聊天补全（结构化输出） |
| `client.beta.chat.completions.stream(...)` | 流式聊天补全 |
| `client.beta.chat.completions.retrieve(...)` | 获取补全详情 |
| `client.beta.chat.completions.list(...)` | 列出补全记录 |
| `client.beta.chat.completions.update(...)` | 更新补全记录 |
| `client.beta.chat.completions.delete(...)` | 删除补全记录 |
| `client.beta.chat.completions.messages.list(...)` | 列出补全消息 |

### 4.3 beta.chatkit — ChatKit

```python
client.beta.chatkit.sessions
```

| 方法 | 说明 |
|------|------|
| `client.beta.chatkit.sessions.create(...)` | 创建 ChatKit 会话 |
| `client.beta.chatkit.sessions.cancel(...)` | 取消 ChatKit 会话 |

```python
client.beta.chatkit.threads
```

| 方法 | 说明 |
|------|------|
| `client.beta.chatkit.threads.retrieve(...)` | 获取线程详情 |
| `client.beta.chatkit.threads.list(...)` | 列出线程 |
| `client.beta.chatkit.threads.list_items(...)` | 列出线程项目 |
| `client.beta.chatkit.threads.delete(...)` | 删除线程 |

### 4.4 beta.realtime — Beta 实时通信

| 方法 | 说明 |
|------|------|
| `client.beta.realtime.connect(...)` | 建立 WebSocket 实时连接 |
| `client.beta.realtime.sessions.create(...)` | 创建实时会话 |
| `client.beta.realtime.transcription_sessions.create(...)` | 创建转录会话 |

### 4.5 beta.threads — 线程管理（Assistants API）

| 方法 | 说明 |
|------|------|
| `client.beta.threads.create(...)` | 创建线程 |
| `client.beta.threads.retrieve(thread_id)` | 获取线程详情 |
| `client.beta.threads.update(thread_id, ...)` | 更新线程 |
| `client.beta.threads.delete(thread_id)` | 删除线程 |
| `client.beta.threads.create_and_run(...)` | 创建线程并运行 |
| `client.beta.threads.create_and_run_poll(...)` | 创建线程并运行（轮询等待完成） |
| `client.beta.threads.create_and_run_stream(...)` | 创建线程并运行（流式） |

#### beta.threads.messages — 线程消息

| 方法 | 说明 |
|------|------|
| `client.beta.threads.messages.create(thread_id, ...)` | 创建消息 |
| `client.beta.threads.messages.retrieve(thread_id, message_id)` | 获取消息 |
| `client.beta.threads.messages.update(thread_id, message_id, ...)` | 更新消息 |
| `client.beta.threads.messages.delete(thread_id, message_id)` | 删除消息 |
| `client.beta.threads.messages.list(thread_id, ...)` | 列出消息 |

#### beta.threads.runs — 线程运行

| 方法 | 说明 |
|------|------|
| `client.beta.threads.runs.create(thread_id, ...)` | 创建运行 |
| `client.beta.threads.runs.retrieve(thread_id, run_id)` | 获取运行详情 |
| `client.beta.threads.runs.update(thread_id, run_id, ...)` | 更新运行 |
| `client.beta.threads.runs.cancel(thread_id, run_id)` | 取消运行 |
| `client.beta.threads.runs.list(thread_id, ...)` | 列出运行 |
| `client.beta.threads.runs.create_and_poll(...)` | 创建并轮询等待完成 |
| `client.beta.threads.runs.create_and_stream(...)` | 创建并流式输出 |
| `client.beta.threads.runs.poll(thread_id, run_id)` | 轮询运行状态 |
| `client.beta.threads.runs.stream(...)` | 流式运行 |
| `client.beta.threads.runs.submit_tool_outputs(...)` | 提交工具输出 |
| `client.beta.threads.runs.submit_tool_outputs_and_poll(...)` | 提交工具输出并轮询 |
| `client.beta.threads.runs.submit_tool_outputs_stream(...)` | 提交工具输出并流式 |

#### beta.threads.runs.steps — 运行步骤

| 方法 | 说明 |
|------|------|
| `client.beta.threads.runs.steps.list(thread_id, run_id, ...)` | 列出运行步骤 |
| `client.beta.threads.runs.steps.retrieve(thread_id, run_id, step_id)` | 获取步骤详情 |

---

## 5. chat — 聊天补全

```python
client.chat.completions
```

| 方法 | 说明 |
|------|------|
| `client.chat.completions.create(...)` | **创建聊天补全（最常用）** |
| `client.chat.completions.stream(...)` | 流式聊天补全 |
| `client.chat.completions.parse(...)` | 结构化输出解析 |
| `client.chat.completions.retrieve(...)` | 获取补全详情 |
| `client.chat.completions.list(...)` | 列出补全记录 |
| `client.chat.completions.update(...)` | 更新补全记录 |
| `client.chat.completions.delete(...)` | 删除补全记录 |
| `client.chat.completions.messages.list(...)` | 列出补全消息 |

### 常用示例

```python
# 基本聊天补全
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[
        {"role": "system", "content": "你是一个有帮助的助手"},
        {"role": "user", "content": "你好！"}
    ],
    temperature=0.7,
    max_tokens=1000
)

# 流式输出
stream = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "你好！"}],
    stream=True
)
for chunk in stream:
    print(chunk.choices[0].delta.content or "", end="")

# 结构化输出（Structured Outputs）
from pydantic import BaseModel

class CalendarEvent(BaseModel):
    name: str
    date: str
    participants: list[str]

completion = client.beta.chat.completions.parse(
    model="gpt-4o",
    messages=[{"role": "user", "content": "帮我创建一个日历事件"}],
    response_format=CalendarEvent
)
event = completion.choices[0].message.parsed
```

---

## 6. completions — 文本补全（Legacy）

```python
client.completions
```

| 方法 | 说明 |
|------|------|
| `client.completions.create(...)` | 创建文本补全（旧版 API） |

> ⚠️ 建议使用 `chat.completions` 替代

---

## 7. containers — 容器管理

```python
client.containers
```

| 方法 | 说明 |
|------|------|
| `client.containers.create(...)` | 创建容器 |
| `client.containers.retrieve(container_id)` | 获取容器详情 |
| `client.containers.list(...)` | 列出容器 |
| `client.containers.delete(container_id)` | 删除容器 |

#### containers.files — 容器文件

| 方法 | 说明 |
|------|------|
| `client.containers.files.create(...)` | 上传文件到容器 |
| `client.containers.files.retrieve(...)` | 获取文件详情 |
| `client.containers.files.list(...)` | 列出容器文件 |
| `client.containers.files.delete(...)` | 删除容器文件 |
| `client.containers.files.content.retrieve(...)` | 获取文件内容 |

---

## 8. conversations — 对话管理

```python
client.conversations
```

| 方法 | 说明 |
|------|------|
| `client.conversations.create(...)` | 创建对话 |
| `client.conversations.retrieve(conversation_id)` | 获取对话详情 |
| `client.conversations.update(conversation_id, ...)` | 更新对话 |
| `client.conversations.delete(conversation_id)` | 删除对话 |

#### conversations.items — 对话项目

| 方法 | 说明 |
|------|------|
| `client.conversations.items.create(...)` | 创建对话项目 |
| `client.conversations.items.retrieve(...)` | 获取对话项目 |
| `client.conversations.items.list(...)` | 列出对话项目 |
| `client.conversations.items.delete(...)` | 删除对话项目 |

---

## 9. embeddings — 文本嵌入

```python
client.embeddings
```

| 方法 | 说明 |
|------|------|
| `client.embeddings.create(...)` | 创建文本嵌入向量 |

### 常用示例

```python
response = client.embeddings.create(
    model="text-embedding-3-small",  # 或 text-embedding-3-large, text-embedding-ada-002
    input="要嵌入的文本",
    encoding_format="float"  # 或 "base64"
)
embedding = response.data[0].embedding  # 获取嵌入向量
```

---

## 10. evals — 评估

```python
client.evals
```

| 方法 | 说明 |
|------|------|
| `client.evals.create(...)` | 创建评估 |
| `client.evals.retrieve(eval_id)` | 获取评估详情 |
| `client.evals.list(...)` | 列出评估 |
| `client.evals.update(eval_id, ...)` | 更新评估 |
| `client.evals.delete(eval_id)` | 删除评估 |

#### evals.runs — 评估运行

| 方法 | 说明 |
|------|------|
| `client.evals.runs.create(...)` | 创建评估运行 |
| `client.evals.runs.retrieve(...)` | 获取运行详情 |
| `client.evals.runs.list(...)` | 列出运行 |
| `client.evals.runs.cancel(...)` | 取消运行 |
| `client.evals.runs.delete(...)` | 删除运行 |

#### evals.runs.output_items — 评估输出项

| 方法 | 说明 |
|------|------|
| `client.evals.runs.output_items.list(...)` | 列出输出项 |
| `client.evals.runs.output_items.retrieve(...)` | 获取输出项 |

---

## 11. files — 文件管理

```python
client.files
```

| 方法 | 说明 |
|------|------|
| `client.files.create(...)` | 上传文件 |
| `client.files.retrieve(file_id)` | 获取文件详情 |
| `client.files.list(...)` | 列出文件 |
| `client.files.delete(file_id)` | 删除文件 |
| `client.files.content(file_id)` | 获取文件内容 |
| `client.files.retrieve_content(file_id)` | 获取文件内容（别名） |
| `client.files.wait_for_processing(file_id)` | 等待文件处理完成 |

### 常用示例

```python
# 上传文件
file = client.files.create(
    file=open("data.jsonl", "rb"),
    purpose="fine-tune"  # 或 "assistants", "batch" 等
)

# 列出文件
files = client.files.list()

# 获取文件内容
content = client.files.content(file.id)
```

---

## 12. fine_tuning — 微调

```python
client.fine_tuning
```

### 12.1 fine_tuning.jobs — 微调任务

| 方法 | 说明 |
|------|------|
| `client.fine_tuning.jobs.create(...)` | 创建微调任务 |
| `client.fine_tuning.jobs.retrieve(job_id)` | 获取任务详情 |
| `client.fine_tuning.jobs.list(...)` | 列出任务 |
| `client.fine_tuning.jobs.cancel(job_id)` | 取消任务 |
| `client.fine_tuning.jobs.pause(job_id)` | 暂停任务 |
| `client.fine_tuning.jobs.resume(job_id)` | 恢复任务 |
| `client.fine_tuning.jobs.list_events(job_id, ...)` | 列出任务事件 |

#### fine_tuning.jobs.checkpoints — 微调检查点

| 方法 | 说明 |
|------|------|
| `client.fine_tuning.jobs.checkpoints.list(job_id, ...)` | 列出检查点 |

### 12.2 fine_tuning.alpha — Alpha 功能

#### fine_tuning.alpha.graders — 评分器

| 方法 | 说明 |
|------|------|
| `client.fine_tuning.alpha.graders.run(...)` | 运行评分器 |
| `client.fine_tuning.alpha.graders.validate(...)` | 验证评分器 |

### 12.3 fine_tuning.checkpoints — 检查点权限

#### fine_tuning.checkpoints.permissions

| 方法 | 说明 |
|------|------|
| `client.fine_tuning.checkpoints.permissions.create(...)` | 创建权限 |
| `client.fine_tuning.checkpoints.permissions.retrieve(...)` | 获取权限 |
| `client.fine_tuning.checkpoints.permissions.list(...)` | 列出权限 |
| `client.fine_tuning.checkpoints.permissions.delete(...)` | 删除权限 |

### 常用示例

```python
# 创建微调任务
job = client.fine_tuning.jobs.create(
    training_file="file-abc123",
    model="gpt-4o-mini-2024-07-18",
    hyperparameters={
        "n_epochs": 3
    }
)

# 查看微调事件
events = client.fine_tuning.jobs.list_events(job_id=job.id)
```

---

## 13. images — 图像生成

```python
client.images
```

| 方法 | 说明 |
|------|------|
| `client.images.generate(...)` | **生成图像（DALL·E）** |
| `client.images.edit(...)` | 编辑图像 |
| `client.images.create_variation(...)` | 创建图像变体 |

### 常用示例

```python
# 生成图像
response = client.images.generate(
    model="dall-e-3",           # 或 "dall-e-2"
    prompt="一只可爱的猫咪在花园里",
    size="1024x1024",           # 1024x1024, 1792x1024, 1024x1792
    quality="standard",         # "standard" 或 "hd"
    n=1,                        # 生成数量
    response_format="url"       # "url" 或 "b64_json"
)
image_url = response.data[0].url

# 编辑图像
response = client.images.edit(
    model="dall-e-2",
    image=open("original.png", "rb"),
    mask=open("mask.png", "rb"),
    prompt="添加一只猫",
)

# 创建变体
response = client.images.create_variation(
    image=open("original.png", "rb"),
    model="dall-e-2",
    n=1
)
```

---

## 14. models — 模型管理

```python
client.models
```

| 方法 | 说明 |
|------|------|
| `client.models.list(...)` | 列出可用模型 |
| `client.models.retrieve(model_id)` | 获取模型详情 |
| `client.models.delete(model_id)` | 删除微调模型 |

### 常用示例

```python
# 列出所有模型
models = client.models.list()
for model in models:
    print(model.id)

# 获取特定模型信息
model = client.models.retrieve("gpt-4o")
```

---

## 15. moderations — 内容审核

```python
client.moderations
```

| 方法 | 说明 |
|------|------|
| `client.moderations.create(...)` | 创建内容审核请求 |

### 常用示例

```python
response = client.moderations.create(
    model="text-moderation-latest",  # 或 "text-moderation-stable"
    input="需要审核的文本"
)
result = response.results[0]
print(result.flagged)           # 是否被标记
print(result.categories)        # 分类结果
print(result.category_scores)   # 分类分数
```

---

## 16. realtime — 实时通信

```python
client.realtime
```

| 方法 | 说明 |
|------|------|
| `client.realtime.connect(...)` | 建立 WebSocket 实时连接 |

#### realtime.calls — 电话呼叫

| 方法 | 说明 |
|------|------|
| `client.realtime.calls.create(...)` | 创建呼叫 |
| `client.realtime.calls.accept(...)` | 接受呼叫 |
| `client.realtime.calls.reject(...)` | 拒绝呼叫 |
| `client.realtime.calls.hangup(...)` | 挂断呼叫 |
| `client.realtime.calls.refer(...)` | 转接呼叫 |

#### realtime.client_secrets — 客户端密钥

| 方法 | 说明 |
|------|------|
| `client.realtime.client_secrets.create(...)` | 创建客户端密钥 |

---

## 17. responses — Responses API

```python
client.responses
```

| 方法 | 说明 |
|------|------|
| `client.responses.create(...)` | **创建响应（新 API）** |
| `client.responses.retrieve(response_id)` | 获取响应详情 |
| `client.responses.delete(response_id)` | 删除响应 |
| `client.responses.cancel(response_id)` | 取消响应 |
| `client.responses.parse(...)` | 解析响应（结构化输出） |
| `client.responses.stream(...)` | 流式响应 |
| `client.responses.connect(...)` | 建立连接 |
| `client.responses.compact(...)` | 压缩响应上下文 |

#### responses.input_items — 输入项

| 方法 | 说明 |
|------|------|
| `client.responses.input_items.list(response_id, ...)` | 列出输入项 |

#### responses.input_tokens — 输入 Token 计数

| 方法 | 说明 |
|------|------|
| `client.responses.input_tokens.count(...)` | 计算输入 Token 数 |

### 常用示例

```python
# Responses API（新接口）
response = client.responses.create(
    model="gpt-4o",
    input="你好！请介绍一下你自己。"
)
print(response.output_text)

# 流式响应
with client.responses.stream(
    model="gpt-4o",
    input="写一首关于春天的诗"
) as stream:
    for event in stream:
        print(event)
```

---

## 18. skills — 技能管理

```python
client.skills
```

| 方法 | 说明 |
|------|------|
| `client.skills.create(...)` | 创建技能 |
| `client.skills.retrieve(skill_id)` | 获取技能详情 |
| `client.skills.list(...)` | 列出技能 |
| `client.skills.update(skill_id, ...)` | 更新技能 |
| `client.skills.delete(skill_id)` | 删除技能 |

#### skills.content — 技能内容

| 方法 | 说明 |
|------|------|
| `client.skills.content.retrieve(...)` | 获取技能内容 |

#### skills.versions — 技能版本

| 方法 | 说明 |
|------|------|
| `client.skills.versions.create(...)` | 创建版本 |
| `client.skills.versions.retrieve(...)` | 获取版本 |
| `client.skills.versions.list(...)` | 列出版本 |
| `client.skills.versions.delete(...)` | 删除版本 |
| `client.skills.versions.content.retrieve(...)` | 获取版本内容 |

---

## 19. uploads — 分块上传

```python
client.uploads
```

| 方法 | 说明 |
|------|------|
| `client.uploads.create(...)` | 创建上传任务 |
| `client.uploads.cancel(upload_id)` | 取消上传 |
| `client.uploads.complete(upload_id, ...)` | 完成上传 |
| `client.uploads.upload_file_chunked(...)` | 分块上传文件 |

#### uploads.parts — 上传分片

| 方法 | 说明 |
|------|------|
| `client.uploads.parts.create(upload_id, ...)` | 创建上传分片 |

---

## 20. vector_stores — 向量存储

```python
client.vector_stores
```

| 方法 | 说明 |
|------|------|
| `client.vector_stores.create(...)` | 创建向量存储 |
| `client.vector_stores.retrieve(vector_store_id)` | 获取向量存储详情 |
| `client.vector_stores.list(...)` | 列出向量存储 |
| `client.vector_stores.update(vector_store_id, ...)` | 更新向量存储 |
| `client.vector_stores.delete(vector_store_id)` | 删除向量存储 |
| `client.vector_stores.search(...)` | 搜索向量存储 |

#### vector_stores.files — 向量存储文件

| 方法 | 说明 |
|------|------|
| `client.vector_stores.files.create(...)` | 添加文件 |
| `client.vector_stores.files.retrieve(...)` | 获取文件详情 |
| `client.vector_stores.files.list(...)` | 列出文件 |
| `client.vector_stores.files.update(...)` | 更新文件 |
| `client.vector_stores.files.delete(...)` | 删除文件 |
| `client.vector_stores.files.content(...)` | 获取文件内容 |
| `client.vector_stores.files.upload(...)` | 上传文件 |
| `client.vector_stores.files.create_and_poll(...)` | 添加并轮询 |
| `client.vector_stores.files.upload_and_poll(...)` | 上传并轮询 |
| `client.vector_stores.files.poll(...)` | 轮询状态 |

#### vector_stores.file_batches — 文件批次

| 方法 | 说明 |
|------|------|
| `client.vector_stores.file_batches.create(...)` | 创建文件批次 |
| `client.vector_stores.file_batches.retrieve(...)` | 获取批次详情 |
| `client.vector_stores.file_batches.cancel(...)` | 取消批次 |
| `client.vector_stores.file_batches.list_files(...)` | 列出批次文件 |
| `client.vector_stores.file_batches.create_and_poll(...)` | 创建并轮询 |
| `client.vector_stores.file_batches.upload_and_poll(...)` | 上传并轮询 |
| `client.vector_stores.file_batches.poll(...)` | 轮询状态 |

### 常用示例

```python
# 创建向量存储
vector_store = client.vector_stores.create(
    name="我的知识库",
    file_ids=["file-abc123", "file-def456"]
)

# 搜索
results = client.vector_stores.search(
    vector_store_id=vector_store.id,
    query="搜索内容"
)
```

---

## 21. videos — 视频生成

```python
client.videos
```

| 方法 | 说明 |
|------|------|
| `client.videos.create(...)` | 创建视频生成任务 |
| `client.videos.create_and_poll(...)` | 创建并轮询等待完成 |
| `client.videos.retrieve(video_id)` | 获取视频详情 |
| `client.videos.list(...)` | 列出视频 |
| `client.videos.delete(video_id)` | 删除视频 |
| `client.videos.poll(video_id)` | 轮询视频状态 |
| `client.videos.download_content(...)` | 下载视频内容 |
| `client.videos.edit(...)` | 编辑视频 |
| `client.videos.extend(...)` | 延长视频 |
| `client.videos.remix(...)` | 混编视频 |
| `client.videos.create_character(...)` | 创建角色 |
| `client.videos.get_character(...)` | 获取角色 |

---

## 22. webhooks — Webhook 验证

```python
client.webhooks
```

| 方法 | 说明 |
|------|------|
| `client.webhooks.unwrap(...)` | 解包 Webhook 负载 |
| `client.webhooks.verify_signature(...)` | 验证 Webhook 签名 |

---

## 快速参考：最常用 API 速查表

| 功能 | 调用方式 |
|------|----------|
| **聊天补全** | `client.chat.completions.create(model, messages)` |
| **流式聊天** | `client.chat.completions.create(model, messages, stream=True)` |
| **结构化输出** | `client.beta.chat.completions.parse(model, messages, response_format)` |
| **文本嵌入** | `client.embeddings.create(model, input)` |
| **图像生成** | `client.images.generate(model, prompt)` |
| **语音合成** | `client.audio.speech.create(model, voice, input)` |
| **语音转文字** | `client.audio.transcriptions.create(model, file)` |
| **文件上传** | `client.files.create(file, purpose)` |
| **微调** | `client.fine_tuning.jobs.create(training_file, model)` |
| **内容审核** | `client.moderations.create(input)` |
| **列出模型** | `client.models.list()` |
| **向量存储** | `client.vector_stores.create(name, file_ids)` |
| **Responses API** | `client.responses.create(model, input)` |
| **视频生成** | `client.videos.create(...)` |
| **批处理** | `client.batches.create(...)` |