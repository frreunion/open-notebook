# 快速开始与配置指南

本文介绍如何在本地通过 Docker 或源码启动 **ResearchNotebook**，并完成 AI 模型与安全参数配置。

## 1. Docker Compose 部署（推荐）

前置条件：安装 Docker 与 Docker Compose。

```bash
git clone https://github.com/frreunion/open-notebook.git
cd open-notebook
cp .env.example .env
```

编辑 `.env` 并设置以下关键参数：

| 环境变量 | 必填 | 说明 |
| --- | --- | --- |
| `OPEN_NOTEBOOK_ENCRYPTION_KEY` | 是 | 用于加密数据库中保存的 AI Provider API Key，建议通过 `openssl rand -hex 32` 生成 |
| `OPEN_NOTEBOOK_PASSWORD` | 建议 | Web UI 与 REST API 访问密码；公网环境务必设置 |
| `SURREAL_USER` / `SURREAL_PASSWORD` | 是 | SurrealDB 认证账号与密码（Compose 中前后端自动保持一致） |
| `API_URL` | 视代理而定 | 反向代理或云端单端口托管时设置为 `/api`，由 Next.js 内部代理转发到 FastAPI `5055` |

启动服务：

```bash
docker compose up -d
```

打开浏览器访问 `http://localhost:8502`。

## 2. 单容器一体化构建与运行

如果你希望将 SurrealDB v2、FastAPI、异步 Worker 与 Next.js 前端打包在单个容器中运行：

```bash
docker build --target single -t research-notebook:single .
docker run -d --name research-notebook \
  -p 8502:8502 \
  -e OPEN_NOTEBOOK_ENCRYPTION_KEY="$(openssl rand -hex 32)" \
  -e OPEN_NOTEBOOK_PASSWORD="change-this-password" \
  -e API_URL="/api" \
  -v "$(pwd)/notebook_data:/app/data" \
  -v "$(pwd)/surreal_data:/mydata" \
  research-notebook:single
```

## 3. 配置 AI 模型与凭据

服务启动后，在左侧菜单进入 **Manage → Models**（模型管理）：

1. 添加一个或多个 AI 服务商凭据（支持 OpenAI、Anthropic、Google Gemini、DeepSeek、Groq、Ollama 及任意 OpenAI 兼容接口）。
2. 为不同任务分配默认模型：
   - **默认对话模型**：用于 Notebook 问答、实验分析草稿、Related Work 生成
   - **默认抽取模型**：用于论文 Baseline 实验提取、文献矩阵批量抽取
   - **默认向量模型（Embedding）**：用于跨文献语义与混合检索
3. 所有 API Key 均在写入数据库前通过 `OPEN_NOTEBOOK_ENCRYPTION_KEY` 加密，无需明文写入配置文件。

## 4. 本地源码开发模式

前置环境：Python 3.12+、[uv](https://docs.astral.sh/uv/)、Node.js 22+、SurrealDB v2。

```bash
# 1. 安装依赖
uv sync
cd frontend && npm ci && cd ..

# 2. 启动 SurrealDB
surreal start --user root --pass root rocksdb:./surreal_data/mydatabase.db

# 3. 分别启动 API、Worker 与前端
uv run uvicorn api.main:app --host 0.0.0.0 --port 5055 --reload
uv run surreal-commands-worker --import-modules commands
cd frontend && npm run dev
```

## 常见问题排查

- **页面提示「无法连接到 API 服务器」**：在反向代理或单端口容器环境中，请确认已设置环境变量 `API_URL=/api`，且 `INTERNAL_API_URL=http://localhost:5055`（单容器默认值）。
- **无法保存 API Key**：确认环境变量 `OPEN_NOTEBOOK_ENCRYPTION_KEY` 已设置且非空。
- **后台提取任务一直排队**：确认 `surreal-commands-worker` 进程处于运行状态，且与 API 使用了相同的 `SURREAL_NAMESPACE` 与 `SURREAL_DATABASE`。

返回 [文档总览](index.md) 或继续阅读 [实验记录台账指南](experiment-ledger.md)。
