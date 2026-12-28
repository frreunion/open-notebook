# 贡献指南（Contributing）

欢迎为 **ResearchNotebook** 提交问题反馈、功能建议或代码改进。

## 开发环境准备

前置工具：

- Python 3.12+ 与 [uv](https://docs.astral.sh/uv/)
- Node.js 22+ 与 npm
- SurrealDB v2（或 Docker）

安装依赖：

```bash
uv sync
cd frontend && npm ci
```

## 开发与验证流程

提交 Pull Request 前，请确保本地检查全部通过：

```bash
# 后端代码风格、类型与单元测试
uv run ruff check .
uv run ruff format --check .
uv run python -m mypy .
uv run pytest tests/

# 前端规范、单元测试与生产构建
cd frontend
npm run lint
npm run test
npm run build
cd ..

# 文档相对链接校验
python3 scripts/check_md_links.py
```

## 编码约定

- **后端**：遵循异步优先与清晰分层（`api/routers/` 负责接口、`open_notebook/domain/` 负责领域模型、`open_notebook/services/` 与 `open_notebook/graphs/` 负责业务逻辑与工作流）；SurrealQL 查询一律使用参数绑定，禁止拼接用户输入。
- **前端**：所有界面文案需纳入多语言词典并保持各语言键完整一致；尽量复用现有组件与语义化样式 Token。
- **文档**：新增功能或配置项时同步更新 `docs/` 对应指南。

## 提交建议

- 每个 PR 聚焦单一主题，附带清晰的动机描述与测试覆盖。
- 不要提交 `.env`、个人 API Key 或真实数据库文件。

更多项目设计原则请参考 [项目愿景](VISION.md) 与 [系统架构](docs/architecture.md)。
