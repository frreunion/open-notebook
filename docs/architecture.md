# 系统架构、数据模型与 API 参考

本文档概述 **ResearchNotebook** 的代码组织结构、核心数据库表以及主要后端 API 端点，方便二次开发与扩展。

## 1. 目录结构

```text
.
├── api/                         # FastAPI 路由与认证层
│   └── routers/
│       ├── papers.py            # arXiv/DOI 元数据解析、BibTeX 与引用转换
│       ├── experiments.py       # 实验组、Run、CSV/JSON 导入、Webhook 与 LaTeX 导出
│       ├── matrix.py            # 跨论文文献矩阵、异步批量提取与导出
│       └── ...                  # notebooks / sources / notes / chat / models / podcasts
├── open_notebook/               # 核心领域模型、服务与 LangGraph 工作流
│   ├── domain/
│   │   ├── paper_meta.py        # 学术论文元数据模型
│   │   ├── experiment.py        # ExperimentGroup / ExperimentRun 领域模型
│   │   └── matrix.py            # LiteratureMatrix 领域模型
│   ├── services/
│   │   ├── academic_fetcher.py  # arXiv Atom API & Crossref DOI 解析与代码链接提取
│   │   ├── experiment_export.py # LaTeX booktabs / Markdown / CSV / Python 片段生成
│   │   └── matrix_export.py     # 文献矩阵 LaTeX / Markdown / CSV 导出
│   ├── graphs/
│   │   ├── experiment_extract.py # 从论文来源抽取 Baseline 实验工作流
│   │   └── matrix_extract.py    # 文献矩阵字段抽取与 Related Work 起草工作流
│   └── database/
│       └── migrations/
│           ├── 30.surrealql     # v30 科研工作台表结构迁移
│           └── 30_down.surrealql
├── commands/
│   └── matrix_commands.py       # 文献矩阵批量提取异步 Worker 任务
├── prompts/                     # Jinja2 提示词模板（experiments / matrix / chat 等）
├── frontend/                    # Next.js + TypeScript + Tailwind CSS 前端
│   └── src/components/research/ # 实验台账、文献矩阵、arXiv/BibTeX 导入与导出组件
└── scripts/
    └── cloudrun-entrypoint.sh   # Cloud Run GCS 持久化启动与备份脚本
```

## 2. 数据库模型（Migration v30）

除基础的知识库表（`notebook`、`source`、`note`、`source_embedding`、`model`、`credential` 等）外，科研模块在 `30.surrealql` 中扩展了以下核心结构：

- **`paper_meta` / `source` 学术字段**：存储 `arxiv_id`、`doi`、`bib_key`、`bibtex`、`authors`、`year`、`venue`、`code_url`，与课题内文献来源关联。
- **`experiment_group`**：记录实验组名称、Benchmark、指标定义（`metric_defs`：键、标签、单位、优化方向）及消融因子列表（`ablation_factors`）。
- **`experiment_run`**：记录 `run_type`、`status`、关联论文与 `bib_key`、模型/数据集/Seed/硬件/GPU Hours/Git Commit、超参数、`ablation_flags`、实测 `metrics` 与论文原报告 `paper_metrics`。
- **`literature_matrix` & 单元格数据**：存储列定义（默认 8 个 AI/DL 列 + 自定义列）、单元格内容、原文证据摘录（`evidence`）以及人工锁定标记（`locked`）。

## 3. 科研模块核心 REST API

所有受保护接口支持 `Authorization: Bearer <OPEN_NOTEBOOK_PASSWORD>` 认证（未设置密码时默认开放本地访问）。

| 路由前缀 | 主要接口能力 |
| --- | --- |
| `/api/papers` | arXiv / DOI 元数据查询与一键入库、课题 `.bib` 全量导出、笔记引用转 `\cite{}` |
| `/api/experiments` | 实验组 CRUD、实验 Run CRUD 与克隆、CSV/JSON 批量导入、Python Webhook 上报、AI 基线提取、LaTeX/Markdown/CSV 导出与分析草稿生成 |
| `/api/matrix` | 文献矩阵初始化与列管理、单元格编辑与锁定、异步批量 AI 提取任务触发、LaTeX/Markdown/CSV 导出与 Related Work 起草 |
| `/api/notebooks` & `/api/chat` | 课题管理、混合检索、可选携带实验台账上下文的 Notebook 对话 |

## 4. 质量保障

本地完整测试与静态检查命令：

```bash
# 后端：代码规范、类型检查与 pytest 测试套件
uv run ruff check . && uv run ruff format --check .
uv run python -m mypy .
uv run pytest tests/

# 前端：ESLint、Vitest 单元测试与 Next.js 生产构建
cd frontend && npm run lint && npm run test && npm run build
```

返回 [文档总览](index.md) · 查看 [贡献指南](../CONTRIBUTING.md)。
