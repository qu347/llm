"""
第十二阶段补充：Docker 容器化部署

可直接运行，会生成所有 Docker 配置文件到 12_agent_deploy/deploy_output/ 目录：
  python 12_agent_deploy/02_docker_deploy.py
"""

import os
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

from pathlib import Path


def generate_dockerfile(output_dir: Path):
    """生成 Dockerfile"""
    content = '''# 基础镜像（使用 Python 3.11 slim 版本，体积小）
FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \\
    PYTHONUNBUFFERED=1

# 安装系统依赖
RUN apt-get update && \\
    apt-get install -y --no-install-recommends gcc curl && \\
    rm -rf /var/lib/apt/lists/*

# 先复制依赖文件（利用 Docker 缓存层）
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目代码
COPY . .

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \\
    CMD curl -f http://localhost:8000/health || exit 1

# 启动命令
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
'''
    (output_dir / "Dockerfile").write_text(content, encoding="utf-8")
    print("  [OK] Dockerfile 已生成")


def generate_dockerignore(output_dir: Path):
    """生成 .dockerignore"""
    content = '''__pycache__/
*.py[cod]
*.egg-info/
dist/
build/
.venv/
venv/
env/
.vscode/
.idea/
*.swp
.git/
.gitignore
.env
Dockerfile
docker-compose.yml
.dockerignore
tests/
*.test.py
*.md
docs/
'''
    (output_dir / ".dockerignore").write_text(content, encoding="utf-8")
    print("  [OK] .dockerignore 已生成")


def generate_docker_compose(output_dir: Path):
    """生成 docker-compose.yml"""
    content = '''version: "3.8"

services:
  agent-api:
    build: .
    container_name: agent-api
    ports:
      - "8000:8000"
    environment:
      - LLM_API_KEY=${LLM_API_KEY}
      - LLM_BASE_URL=${LLM_BASE_URL}
      - LLM_MODEL=${LLM_MODEL}
      - REDIS_URL=redis://redis:6379
      - DEBUG=false
    depends_on:
      redis:
        condition: service_healthy
    restart: unless-stopped
    deploy:
      resources:
        limits:
          memory: 512M
          cpus: "1.0"

  redis:
    image: redis:7-alpine
    container_name: agent-redis
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 3
    restart: unless-stopped

volumes:
  redis-data:
    driver: local
'''
    (output_dir / "docker-compose.yml").write_text(content, encoding="utf-8")
    print("  [OK] docker-compose.yml 已生成")


def generate_env_file(output_dir: Path):
    """生成 .env 示例文件"""
    content = '''# .env（本地开发用，不要提交到 Git！）

LLM_API_KEY=your-api-key-here
LLM_BASE_URL=https://your-api-base/v1
LLM_MODEL=gpt-3.5-turbo
DEBUG=true
API_KEY=your-secret-api-key-for-client-auth
'''
    (output_dir / ".env.example").write_text(content, encoding="utf-8")
    print("  [OK] .env.example 已生成")


def generate_requirements(output_dir: Path):
    """生成 requirements.txt"""
    content = '''fastapi==0.115.0
uvicorn==0.30.0
openai==1.50.0
pydantic==2.9.0
pydantic-settings==2.5.0
redis==5.1.0
httpx==0.27.0
'''
    (output_dir / "requirements.txt").write_text(content, encoding="utf-8")
    print("  [OK] requirements.txt 已生成")


def generate_nginx_conf(output_dir: Path):
    """生成 Nginx 反向代理配置"""
    conf_dir = output_dir / "nginx"
    conf_dir.mkdir(exist_ok=True)
    content = '''server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;

        # SSE 流式输出需要禁用缓冲
        proxy_buffering off;
        proxy_cache off;

        # WebSocket 支持
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
'''
    (conf_dir / "default.conf").write_text(content, encoding="utf-8")
    print("  [OK] nginx/default.conf 已生成")


# ============================================================
# 运行
# ============================================================

if __name__ == "__main__":
    output_dir = Path(__file__).parent / "deploy_output"
    output_dir.mkdir(exist_ok=True)

    print(f"\n正在生成 Docker 部署配置到: {output_dir}\n")

    generate_dockerfile(output_dir)
    generate_dockerignore(output_dir)
    generate_docker_compose(output_dir)
    generate_env_file(output_dir)
    generate_requirements(output_dir)
    generate_nginx_conf(output_dir)

    print(f"\n所有配置文件已生成！")
    print(f"\n部署步骤:")
    print(f"  1. cd {output_dir}")
    print(f"  2. 编辑 .env.example 为 .env，填入你的 API Key")
    print(f"  3. docker-compose up -d --build")
    print(f"  4. 访问 http://localhost:8000/health 验证")
    print(f"  5. 访问 http://localhost:8000/docs 查看 API 文档")