# Docker Compose 部署示例

本目录提供多种适用于不同场景的 `docker-compose.yml` 配置模板。

## 可用模板

- **`docker-compose-full-local.yml`**：纯本地离线部署（Ollama + Speaches 本地语音，无需云端 API）
- **`docker-compose-speaches.yml`**：云端 LLM + 本地 Speaches 语音处理
- **`docker-compose-ollama.yml`**：内置 Ollama 本地大模型与向量模型
- **`docker-compose-dev.yml`**：前后端热重载开发配置
- **`docker-compose-single.yml`**：单容器配置示例

## 使用方式

1. 复制所需模板到仓库根目录：
   ```bash
   cp examples/docker-compose-ollama.yml docker-compose.yml
   ```
2. 参考 [`.env.example`](../.env.example) 在同目录创建 `.env` 并设置 `OPEN_NOTEBOOK_ENCRYPTION_KEY` 与可选的 `OPEN_NOTEBOOK_PASSWORD`。
3. 启动服务：
   ```bash
   docker compose up -d
   ```

## 相关文档

- [快速开始与配置指南](../docs/quick-start.md)
- [Google Cloud Run 云端部署指南](../docs/deployment-cloudrun.md)
- [问题反馈（GitHub Issues）](https://github.com/frreunion/open-notebook/issues)
