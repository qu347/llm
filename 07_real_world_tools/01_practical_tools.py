"""
================================================================
实战工具：让 Agent 连接真实世界
================================================================

🎯 为什么需要真实工具？

前面的示例用的都是模拟工具（假数据）。
真实项目中，Agent 需要：
- 调用 HTTP API 获取实时数据
- 读写文件系统
- 执行数据库查询
- 操作浏览器

本节展示如何封装真实世界的工具。

================================================================
"""

import json
import os
import subprocess
from datetime import datetime
from openai import OpenAI


# ============================================================
# API 配置
# ============================================================

XIAOMI_API_KEY = "tp-cgswi7ez8tpymhh0sj4qwhpynsnsthw58na1x0wv0rozcjfu"
XIAOMI_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"
XIAOMI_MODEL = "mimo-v2.5-pro"


# ============================================================
# 工具1：HTTP 请求工具
# ============================================================

def http_get(url: str) -> str:
    """
    发送 HTTP GET 请求
    
    这是最通用的工具——通过 HTTP 可以访问几乎任何 Web API。
    
    安全注意事项：
    - 生产环境应该限制可访问的域名（白名单）
    - 设置超时时间
    - 处理异常
    """
    import urllib.request
    import urllib.error
    
    try:
        # 安全限制：只允许特定域名
        allowed_domains = ["api.github.com", "httpbin.org", "jsonplaceholder.typicode.com"]
        
        from urllib.parse import urlparse
        parsed = urlparse(url)
        if parsed.hostname not in allowed_domains:
            return json.dumps({
                "status": "error",
                "message": f"域名 {parsed.hostname} 不在白名单中。允许: {allowed_domains}"
            })
        
        req = urllib.request.Request(url, headers={"User-Agent": "Agent-Bot/1.0"})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = response.read().decode("utf-8")
            # 限制返回长度
            if len(data) > 2000:
                data = data[:2000] + "\n... (截断)"
            return json.dumps({"status": "success", "data": data})
    except urllib.error.URLError as e:
        return json.dumps({"status": "error", "message": f"请求失败: {e}"})
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


# ============================================================
# 工具2：文件操作工具
# ============================================================

def file_operation(action: str, path: str = "", content: str = "") -> str:
    """
    文件操作工具
    
    支持的操作：
    - read: 读取文件内容
    - write: 写入文件
    - list: 列出目录内容
    - exists: 检查文件是否存在
    
    安全注意事项：
    - 限制可访问的目录（沙箱）
    - 禁止删除操作
    - 限制文件大小
    """
    # 安全限制：只允许在 agent_workspace 目录下操作
    workspace = os.path.join(os.path.dirname(__file__), "agent_workspace")
    os.makedirs(workspace, exist_ok=True)
    
    # 防止路径穿越攻击
    if path:
        full_path = os.path.normpath(os.path.join(workspace, path))
        if not full_path.startswith(os.path.normpath(workspace)):
            return json.dumps({"status": "error", "message": "路径越界！只能访问 agent_workspace 目录"})
    else:
        full_path = workspace
    
    try:
        if action == "read":
            if not os.path.exists(full_path):
                return json.dumps({"status": "error", "message": f"文件不存在: {path}"})
            with open(full_path, "r", encoding="utf-8") as f:
                text = f.read()
            return json.dumps({"status": "success", "content": text[:3000]})
        
        elif action == "write":
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(content)
            return json.dumps({"status": "success", "message": f"已写入 {path}"})
        
        elif action == "list":
            items = os.listdir(full_path)
            return json.dumps({"status": "success", "items": items})
        
        elif action == "exists":
            return json.dumps({"status": "success", "exists": os.path.exists(full_path)})
        
        else:
            return json.dumps({"status": "error", "message": f"未知操作: {action}"})
    
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


# ============================================================
# 工具3：命令行执行工具（受限）
# ============================================================

def run_command(command: str) -> str:
    """
    执行系统命令（受限）
    
    安全注意事项：
    - 白名单机制：只允许执行预定义的安全命令
    - 禁止 rm, sudo, chmod 等危险命令
    - 设置超时时间
    - 限制输出长度
    """
    # 安全白名单
    safe_commands = ["dir", "echo", "python --version", "date", "whoami"]
    
    # 检查命令是否安全
    command_lower = command.strip().lower()
    is_safe = any(command_lower.startswith(safe) for safe in safe_commands)
    
    if not is_safe:
        return json.dumps({
            "status": "error",
            "message": f"命令 '{command}' 不在安全白名单中。允许: {safe_commands}"
        })
    
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
        output = result.stdout[:1000] if result.stdout else ""
        error = result.stderr[:500] if result.stderr else ""
        return json.dumps({
            "status": "success",
            "output": output,
            "error": error,
            "return_code": result.returncode,
        })
    except subprocess.TimeoutExpired:
        return json.dumps({"status": "error", "message": "命令执行超时（5秒）"})
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


# ============================================================
# 工具 Schema 定义
# ============================================================

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "http_get",
            "description": "发送 HTTP GET 请求获取网页或 API 数据。支持的域名: api.github.com, httpbin.org, jsonplaceholder.typicode.com",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "要请求的 URL"}
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "file_operation",
            "description": "文件操作。action 可选: read(读取), write(写入), list(列目录), exists(检查存在)",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "description": "操作类型: read, write, list, exists"},
                    "path": {"type": "string", "description": "文件路径（相对于 agent_workspace）"},
                    "content": {"type": "string", "description": "写入的内容（仅 write 时需要）"}
                },
                "required": ["action"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "执行安全的系统命令。只允许: dir, echo, python --version, date, whoami",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "要执行的命令"}
                },
                "required": ["command"]
            }
        }
    },
]

TOOL_FUNCTIONS = {
    "http_get": http_get,
    "file_operation": file_operation,
    "run_command": run_command,
}


# ============================================================
# 演示
# ============================================================

def demo():
    """演示真实工具的使用"""
    print("=" * 60)
    print("  实战工具演示")
    print("=" * 60)
    
    # 测试文件操作
    print("\n--- 1. 文件写入 ---")
    result = file_operation("write", "test.txt", "Hello from Agent!\n这是 Agent 写入的测试文件。")
    print(f"  结果: {result}")
    
    print("\n--- 2. 文件读取 ---")
    result = file_operation("read", "test.txt")
    print(f"  结果: {result}")
    
    print("\n--- 3. 列出目录 ---")
    result = file_operation("list")
    print(f"  结果: {result}")
    
    print("\n--- 4. 检查文件是否存在 ---")
    result = file_operation("exists", "test.txt")
    print(f"  结果: {result}")
    
    result = file_operation("exists", "not_exist.txt")
    print(f"  结果: {result}")
    
    # 测试安全限制
    print("\n--- 5. 安全限制演示 ---")
    print("  路径穿越攻击防护:")
    result = file_operation("read", "../../../etc/passwd")
    print(f"    结果: {result}")
    
    print("  危险命令拦截:")
    result = run_command("rm -rf /")
    print(f"    结果: {result}")
    
    print("  安全命令执行:")
    result = run_command("echo Hello Agent")
    print(f"    结果: {result}")
    
    # 测试 HTTP 工具（Schema 展示）
    print("\n--- 6. 工具 Schema 定义 ---")
    for schema in TOOL_SCHEMAS:
        func = schema["function"]
        print(f"  工具: {func['name']}")
        print(f"    描述: {func['description']}")
        params = func["parameters"]["properties"]
        for pname, pinfo in params.items():
            print(f"    参数 {pname}: {pinfo['description']}")
    
    print(f"\n{'='*60}")
    print("  ✅ 所有演示完成！")
    print(f"{'='*60}")


if __name__ == "__main__":
    demo()


"""
================================================================
📝 学习要点总结

1. 真实工具 vs 模拟工具：
   - 模拟工具：返回假数据，用于学习和测试
   - 真实工具：调用真实 API，用于生产环境
   - 封装方式相同，只是内部实现不同

2. 安全是第一要务：
   - 白名单机制：只允许访问已知安全的资源
   - 路径穿越防护：防止访问系统敏感文件
   - 超时控制：防止命令卡死
   - 输出限制：防止内存溢出

3. 常见真实工具：
   - HTTP 请求：调用 Web API
   - 文件操作：读写本地文件
   - 数据库查询：SQL 查询
   - 浏览器操作：网页自动化

4. 工具设计原则：
   - 单一职责：每个工具做一件事
   - 输入输出都是字符串：方便 LLM 处理
   - 错误处理：返回清晰的错误信息
   - 安全限制：防止误操作

================================================================
"""