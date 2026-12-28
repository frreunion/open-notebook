# 安全策略（Security Policy）

## 安全设计要点

- **凭据加密存储**：通过 `OPEN_NOTEBOOK_ENCRYPTION_KEY` 对数据库中保存的 AI Provider API Key 进行对称加密（支持 `_FILE` 或云端 Secret Manager 注入）。
- **访问认证保护**：公网部署时请务必配置高强度 `OPEN_NOTEBOOK_PASSWORD`（并通过环境变量或 Secret Manager 注入），避免未授权访问界面与 REST API。
- **查询防注入**：所有 SurrealQL 查询均采用参数化绑定（`$param`），禁止字符串拼接用户输入。
- **最小暴露面**：生产环境建议仅通过 HTTPS（如 Cloud Run 或反向代理）对外暴露前端端口 `8502`，由 Next.js 内部代理 `/api/*` 到 FastAPI `5055`，不要将 SurrealDB `8000` 或内部端口直接暴露到公网。

## 部署安全检查清单

1. 使用 `openssl rand -hex 32` 生成独立的 `OPEN_NOTEBOOK_ENCRYPTION_KEY` 与 `OPEN_NOTEBOOK_PASSWORD`。
2. 切勿将 `.env`、私钥文件或数据库快照提交至 Git 仓库。
3. 在 Google Cloud Run 等云平台部署时，使用 **Secret Manager** 挂载敏感环境变量，参考 [Google Cloud Run 部署指南](docs/deployment-cloudrun.md)。

## 漏洞反馈

如发现潜在安全漏洞，请勿在公开 Issue 中直接披露可复现利用细节，请通过仓库的 Private Vulnerability Reporting 功能或直接联系仓库维护者私下反馈，我们将在核实后尽快修复。
