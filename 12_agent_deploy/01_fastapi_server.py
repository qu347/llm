"""
第十二阶段：Agent 部署 -- FastAPI 服务化

可直接运行的 FastAPI Agent 服务：
  python 12_agent_deploy/01_fastapi_server.py
  然后访问 http://localhost:8000/docs 查看 API 文档

启动命令:
  uvicorn 12_agent_deploy.01_fastapi_server:app --host 0.0.0.0 --port 8000 --reload
  或直接: python 12_agent_deploy/01_fastapi_server.py
"""

import os
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

import json
import time
import uuid
import logging
from pathlib import Path

from fastapi import FastAPI, Request, Depends, HTTPException, Header
from fastapi.responses import JSONResponse, StreamingResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI
import uvicorn
import asyncio

# 文件目录
BASE_DIR = Path(__file__).resolve().parent

# ============================================================
# 日志配置
# ============================================================
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================
# 配置 (从环境变量读取，也可改为 pydantic-settings)
# ============================================================

# --- 踩坑记录 (Bug #1): 模型名称错误 ---
# 原始代码使用 "mimo-v2-flash"，小米 API 返回 400: "Not supported model mimo-v2-flash"
# 原因：不同 API 提供商支持的模型名不同，必须与其官方文档一致。
# 本项目其他文件统一使用 "mimo-v2.5-pro"，这里保持一致。
# 排查方法：查看 API 返回的 400 错误信息，对比项目中其他文件的模型名。
LLM_API_KEY = os.getenv("LLM_API_KEY", "tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://token-plan-cn.xiaomimimo.com/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "mimo-v2.5-pro")
API_KEY = os.getenv("API_KEY", "")  # 客户端认证用，为空则不校验
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))


# ============================================================
# 数据模型
# ============================================================

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"


class ChatResponse(BaseModel):
    reply: str
    session_id: str
    steps: list[str] = []


# ============================================================
# 自定义异常
# ============================================================

class AgentError(Exception):
    def __init__(self, message: str, code: str = "AGENT_ERROR"):
        self.message = message
        self.code = code


class SessionNotFoundError(AgentError):
    def __init__(self, session_id: str):
        super().__init__(f"会话 {session_id} 不存在", "SESSION_NOT_FOUND")


class LLMTimeoutError(AgentError):
    def __init__(self):
        super().__init__("LLM 调用超时，请稍后重试", "LLM_TIMEOUT")


# ============================================================
# Agent 核心
# ============================================================

class SimpleAgent:
    """简单 Agent（演示用）"""

    def __init__(self, api_key: str, base_url: str, model: str):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        self.tools = self._define_tools()

    def _define_tools(self):
        return [
            {
                "type": "function",
                "function": {
                    "name": "get_weather",
                    "description": "获取城市的天气信息",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "city": {"type": "string", "description": "城市名称"},
                        },
                        "required": ["city"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "calculate",
                    "description": "计算数学表达式",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "expression": {
                                "type": "string",
                                "description": "数学表达式",
                            },
                        },
                        "required": ["expression"],
                    },
                },
            },
        ]

    def _execute_tool(self, name: str, args: dict) -> str:
        if name == "get_weather":
            weather_data = {
                "北京": "晴天，25度，湿度 40%",
                "上海": "多云，22度，湿度 65%",
                "深圳": "阵雨，28度，湿度 80%",
            }
            return weather_data.get(args["city"], f"未找到{args['city']}的天气数据")

        elif name == "calculate":
            try:
                result = eval(args["expression"])  # 生产环境请用安全的计算库
                return f"计算结果: {result}"
            except Exception as e:
                return f"计算错误: {e}"

        return f"未知工具: {name}"

    def chat(self, message: str, history: list[dict] = None) -> dict:
        """与 Agent 对话，返回 {reply, steps}"""
        if history is None:
            history = []

        messages = [
            {
                "role": "system",
                "content": "你是一个有用的 AI 助手，可以查询天气和进行计算。",
            },
            *history,
            {"role": "user", "content": message},
        ]

        steps = []

        for _ in range(5):  # Agent 循环，最多 5 轮
            response = self.client.chat.completions.create(
                model=self.model, messages=messages, tools=self.tools,
            )
            msg = response.choices[0].message

            if not msg.tool_calls:
                return {"reply": msg.content or "", "steps": steps}

            messages.append(msg)
            for tool_call in msg.tool_calls:
                name = tool_call.function.name
                args = json.loads(tool_call.function.arguments)
                result = self._execute_tool(name, args)
                steps.append(f"调用 {name}({args}) -> {result}")
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })

        return {"reply": "达到最大轮次限制", "steps": steps}

    async def chat_stream(self, message: str, history: list[dict] = None):
        """流式返回 Agent 回复 (SSE)"""
        if history is None:
            history = []

        messages = [
            {
                "role": "system",
                "content": "你是一个有用的 AI 助手，可以查询天气和进行计算。",
            },
            *history,
            {"role": "user", "content": message},
        ]

        for _ in range(5):
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=self.tools,
                stream=True,
            )

            full_content = ""
            tool_calls_data = {}

            for chunk in stream:
                # --- 踩坑记录 (Bug #2): 流式 chunk 的 choices 为空列表 ---
                # 小米 API 在流式返回时，某些 chunk 的 choices 为空列表 []。
                # 直接访问 chunk.choices[0] 会抛出 IndexError: list index out of range。
                # 原因：部分 API 提供商会在流式传输中发送 metadata 类型的 chunk
                # (如 usage 统计信息、心跳包等)，这类 chunk 不包含实际内容，
                # choices 为空是正常的，应该跳过而不是崩溃。
                # 排查方法：看 traceback 定位到 chat_stream 第 217 行，
                # 结合 API 返回 200 但 choices 为空的事实，加上空列表保护即可。
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta

                if delta.content:
                    full_content += delta.content
                    yield (
                        "data: "
                        + json.dumps(
                            {"type": "token", "content": delta.content},
                            ensure_ascii=False,
                        )
                        + "\n\n"
                    )

                if delta.tool_calls:
                    for tc in delta.tool_calls:
                        idx = tc.index
                        if idx not in tool_calls_data:
                            tool_calls_data[idx] = {
                                "id": tc.id or "",
                                "name": tc.function.name or "",
                                "arguments": "",
                            }
                        if tc.function.arguments:
                            tool_calls_data[idx]["arguments"] += tc.function.arguments

            if not tool_calls_data:
                yield (
                    "data: "
                    + json.dumps(
                        {"type": "done", "content": full_content},
                        ensure_ascii=False,
                    )
                    + "\n\n"
                )
                return

            # 执行工具
            assistant_msg = {"role": "assistant", "content": full_content or None}
            tool_calls_list = []
            tool_results = []

            for idx, tc_data in tool_calls_data.items():
                tool_name = tc_data["name"]
                tool_args = (
                    json.loads(tc_data["arguments"]) if tc_data["arguments"] else {}
                )

                yield (
                    "data: "
                    + json.dumps(
                        {
                            "type": "tool_call",
                            "content": f"调用工具: {tool_name}({tool_args})",
                        },
                        ensure_ascii=False,
                    )
                    + "\n\n"
                )

                if tool_name == "get_weather":
                    result = self._execute_tool(tool_name, tool_args)
                elif tool_name == "calculate":
                    result = self._execute_tool(tool_name, tool_args)
                else:
                    result = f"未知工具: {tool_name}"

                yield (
                    "data: "
                    + json.dumps(
                        {"type": "tool_result", "content": result},
                        ensure_ascii=False,
                    )
                    + "\n\n"
                )

                tool_calls_list.append({
                    "id": tc_data["id"],
                    "type": "function",
                    "function": {
                        "name": tool_name,
                        "arguments": json.dumps(tool_args, ensure_ascii=False),
                    },
                })
                tool_results.append({
                    "role": "tool",
                    "tool_call_id": tc_data["id"],
                    "content": result,
                })

            assistant_msg["tool_calls"] = tool_calls_list
            messages.append(assistant_msg)
            messages.extend(tool_results)

        yield (
            "data: "
            + json.dumps(
                {"type": "done", "content": "达到最大轮次限制"},
                ensure_ascii=False,
            )
            + "\n\n"
        )


# ============================================================
# 会话管理
# ============================================================

class SessionManager:
    def __init__(self):
        self.sessions: dict[str, list[dict]] = {}

    def get_history(self, session_id: str) -> list[dict]:
        return self.sessions.get(session_id, [])

    def add_message(self, session_id: str, role: str, content: str):
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        self.sessions[session_id].append({"role": role, "content": content})

    def clear(self, session_id: str):
        self.sessions.pop(session_id, None)

    def list_sessions(self) -> list[str]:
        return list(self.sessions.keys())


# ============================================================
# FastAPI 应用
# ============================================================

app = FastAPI(
    title="AI Agent API",
    description="基于 Function Calling 的 AI Agent 服务",
    version="1.0.0",
)


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化 Agent 和 SessionManager
agent = SimpleAgent(
    api_key=LLM_API_KEY,
    base_url=LLM_BASE_URL,
    model=LLM_MODEL,
)
sessions = SessionManager()


# ============================================================
# 全局异常处理
# ============================================================

@app.exception_handler(AgentError)
async def agent_error_handler(request: Request, exc: AgentError):
    logger.error(f"Agent 错误: {exc.code} - {exc.message}")
    return JSONResponse(
        status_code=400,
        content={"error": exc.code, "message": exc.message},
    )


@app.exception_handler(Exception)
async def global_error_handler(request: Request, exc: Exception):
    logger.error(f"未预期错误: {type(exc).__name__}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "INTERNAL_ERROR", "message": "服务器内部错误，请稍后重试"},
    )


# ============================================================
# 中间件: 请求日志 + 计时
# ============================================================

@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    start = time.time()
    logger.info(f"-> {request.method} {request.url.path}")
    response = await call_next(request)
    elapsed = time.time() - start
    logger.info(
        f"<- {request.method} {request.url.path} "
        f"[{response.status_code}] {elapsed:.2f}s"
    )
    response.headers["X-Process-Time"] = f"{elapsed:.3f}"
    return response


# ============================================================
# API Key 认证 (可选)
# ============================================================

async def verify_api_key(authorization: str = Header(None)):
    if API_KEY and authorization != f"Bearer {API_KEY}":
        raise HTTPException(status_code=401, detail="无效的 API Key")


# ============================================================
# API 路由
# ============================================================

@app.get("/")
async def root():
    """聊天界面"""
    return FileResponse(str(BASE_DIR / "templates" / "index.html"), media_type="text/html")


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "version": "1.0.0"}


@app.post("/chat", response_model=ChatResponse, dependencies=[Depends(verify_api_key)])
async def chat(request: ChatRequest):
    """与 Agent 对话"""
    history = sessions.get_history(request.session_id)
    result = agent.chat(request.message, history)
    sessions.add_message(request.session_id, "user", request.message)
    sessions.add_message(request.session_id, "assistant", result["reply"])
    return ChatResponse(
        reply=result["reply"],
        session_id=request.session_id,
        steps=result["steps"],
    )


@app.post("/chat/stream", dependencies=[Depends(verify_api_key)])
async def chat_stream(request: ChatRequest):
    """流式聊天接口 (SSE)"""
    history = sessions.get_history(request.session_id)
    sessions.add_message(request.session_id, "user", request.message)

    async def stream_with_save():
        full_reply = ""
        async for event in agent.chat_stream(request.message, history):
            # 解析 SSE 数据以保存完整回复
            if event.startswith("data: "):
                data = json.loads(event[6:].strip())
                if data["type"] == "token":
                    full_reply += data["content"]
            yield event
        sessions.add_message(request.session_id, "assistant", full_reply)

    return StreamingResponse(
        stream_with_save(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/session/new")
async def new_session():
    """创建新会话"""
    session_id = str(uuid.uuid4())
    return {"session_id": session_id}


@app.delete("/session/{session_id}")
async def clear_session(session_id: str):
    """清空会话"""
    sessions.clear(session_id)
    return {"message": f"会话 {session_id} 已清空"}


@app.get("/sessions")
async def list_sessions():
    """列出所有会话"""
    return {"sessions": sessions.list_sessions()}


# ============================================================
# 启动
# ============================================================

if __name__ == "__main__":
    logger.info(f"启动 AI Agent API 服务...")
    logger.info(f"聊天界面: http://localhost:{PORT}/")
    logger.info(f"API 文档:  http://localhost:{PORT}/docs")
    logger.info(f"健康检查:  http://localhost:{PORT}/health")
    uvicorn.run(
        "01_fastapi_server:app",
        host=HOST,
        port=PORT,
        reload=True,
    )
