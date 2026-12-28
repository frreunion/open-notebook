<div align="center">

# ResearchNotebook — 深度学习科研工作台

**面向深度学习与 AI 研究者的开源自托管科研平台：打通「文献调研 → 论文复现 → 实验台账 → 论文写作」全闭环**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB.svg)](pyproject.toml)
[![Next.js](https://img.shields.io/badge/Frontend-Next.js-000000.svg)](frontend/package.json)
[![SurrealDB v2](https://img.shields.io/badge/Database-SurrealDB%20v2-FF00A0.svg)](docker-compose.yml)

**简体中文** · [English](README_EN.md) · [在线轻量体验](https://dl-paper-ledger.cloud.run) · [完整文档](docs/index.md)

</div>

---

## 为什么做 ResearchNotebook？

在深度学习与 AI 论文复现及投稿过程中，研究资料常常割裂在多个工具里：PDF 和 arXiv 论文散落在文件夹中、实验超参与指标记在零散的表格或 W&B 面板里、Related Work 的横向对比靠手动整理、写论文时还要反复对齐 BibTeX 引用键和 LaTeX 三线表格式。

**ResearchNotebook** 将 **私有化多模型 AI 知识库** 与 **面向深度学习的结构化科研工具** 融合在一个可完全自托管的工作台中：

- **实验记录台账（Experiment Ledger）**：专门面向论文复现与消融实验设计，自动计算实测结果与论文原报告指标的复现差值 `Δ`，支持 W&B/MLflow 批量导入、Python 训练脚本自动上报，以及一键导出顶会论文级 **LaTeX `booktabs` 三线表**。
- **arXiv / DOI / BibTeX 学术文献管理**：一键解析论文元数据、自动提取 GitHub / Hugging Face 官方代码库地址、管理统一 `bib_key`，支持批量导出 `.bib` 并将笔记中的内部引用自动转换为 `\cite{bib_key}`。
- **跨论文文献对比矩阵（Literature Matrix）**：内置 8 个 AI/DL 默认对比维度，支持自定义列、后台 AI 批量抽取、原文证据摘录、人工核对锁定，以及一键生成 Related Work 草稿与 LaTeX / Markdown / CSV 对比表。
- **多源多模型知识库与写作辅助**：支持 PDF、网页、音视频、笔记与实验记录统一检索与问答，支持 OpenAI、Anthropic、Google Gemini、DeepSeek、Ollama 及任意 OpenAI 兼容接口，所有 API 凭据加密存储在私有数据库中。

---

## 核心功能全景

| 模块 | 核心能力 | 典型科研收益 |
| --- | --- | --- |
| **实验记录台账** | 实验组管理、论文复现差值 `Δ` 自动计算、消融因子勾选矩阵、超参/Seed/硬件/GPUh/Git Commit 记录、一键克隆 Run | 快速定位复现偏差，防止实验记录遗失与超参混乱 |
| **自动化数据接入** | W&B / MLflow CSV 与 JSON 批量导入、Python 训练回调 Webhook 与上报代码片段、AI 从论文原文自动抽取 Baseline 指标 | 训练结束即入库，省去手动抄表 |
| **论文级 LaTeX 导出** | 一键生成 `booktabs` 三线表，自动为最优值加粗 `\textbf{}`、次优值下划线 `\underline{}`、消融项 `\checkmark` 与 `\cite{}` 引用 | 直接粘贴至 Overleaf，零手工排版错误 |
| **学术文献与 BibTeX** | arXiv ID/URL 与 DOI 一键抓取元数据、自动提取开源代码链接、`.bib` 批量导出、引用 `[source:xxx]` 自动转 `\cite{bib_key}` | 统一参考文献键，贯通阅读、实验与写作 |
| **跨论文文献矩阵** | 内置 8 个 DL 核心列（研究问题、核心方法、模型架构、数据集、关键指标、消融结论、局限性、开源代码），支持自定义列、AI 批量提取、人工锁定与原文证据溯源 | 快速梳理领域脉络，一键起草 Related Work |
| **AI 知识库与对话** | 混合检索（全文 + 向量）、支持将实验台账注入 Notebook 对话上下文、支持基于实验数据起草分析段落、支持多角色播客生成 | 围绕真实实验数据与论文原文开展有据可查的科研对话 |

### LaTeX 三线表导出样例

从实验台账一键导出的 `booktabs` 表格可直接编译（自动标注最优加粗、次优下划线、复现差值与文献引用）：

```latex
% Requires \usepackage{booktabs,amssymb}
\begin{table}[t]
  \centering
  \caption{Commonsense Reasoning (Llama-3-8B) on 8-Task Commonsense Avg.}
  \label{tab:commonsense_reasoning}
  \begin{tabular}{lccrrr}
    \toprule
    Method & Mag-Dir & Rank-Adapt & Avg Acc (\%) $\uparrow$ & GSM8K (\%) $\uparrow$ & Peak VRAM (GB) $\downarrow$ \\
    \midrule
    LoRA (r=32)~\cite{hu2022lora} & -- & -- & 80.5 {\scriptsize (-0.3)} & 62.1 {\scriptsize (-0.4)} & \underline{26.4} \\
    DoRA (r=32)~\cite{liu2024dora} & \checkmark & -- & \underline{84.9} {\scriptsize (-0.3)} & \underline{66.8} {\scriptsize (-0.2)} & 29.1 \\
    Ours (Adaptive-DoRA) & \checkmark & \checkmark & \textbf{86.1} & \textbf{68.4} & \textbf{24.8} \\
    \bottomrule
  \end{tabular}
\end{table}
```

---

## 系统架构

```mermaid
flowchart LR
    U["研究者浏览器"] --> FE["Next.js 前端 (:8502)\n实验台账 · 文献矩阵 · 知识库对话"]
    FE -->|"/api/* 内部代理"| API["FastAPI 后端 (:5055)\nPapers · Experiments · Matrix · Chat"]
    API --> DB[("SurrealDB v2\n结构化台账 + 向量检索")]
    API --> CK[("SQLite Checkpoints\nLangGraph 会话状态")]
    API --> WK["异步任务 Worker\n批量文献抽取 · 内容解析 · 播客生成"]
    WK --> DB
    API --> EXT["外部学术与模型服务\narXiv · Crossref · 多厂商 LLM/Embedding"]
    WK --> EXT
```

- **前端**：Next.js + React + TypeScript + Tailwind CSS + TanStack Query（完整支持中英文在内的多语言切换）
- **后端**：Python 3.12 + FastAPI + LangGraph + Esperanto（多模型统一抽象）
- **存储**：SurrealDB v2（图/文档/向量一体化，包含面向科研台账与文献矩阵的 v30 数据库迁移）+ 本地/云端对象存储

---

## 快速开始

### 方式一：Docker Compose 本地部署（推荐）

1. 克隆仓库并准备环境变量：

```bash
git clone https://github.com/frreunion/open-notebook.git
cd open-notebook
cp .env.example .env
```

2. 在 `.env` 中生成并填入加密密钥（必填）及可选访问密码：

```bash
# 生成 32 字节加密密钥，写入 OPEN_NOTEBOOK_ENCRYPTION_KEY
openssl rand -hex 32
```

3. 启动完整服务（包含 SurrealDB、FastAPI、Worker 与 Next.js）：

```bash
docker compose up -d
```

启动后访问 `http://localhost:8502`，进入 **Manage → Models** 配置你的大模型 API Key（如 OpenAI、Gemini、Anthropic、DeepSeek 或本地 Ollama）即可开始使用。

### 方式二：单容器镜像本地构建运行

```bash
docker build --target single -t research-notebook:single .
docker run -d --name research-notebook \
  -p 8502:8502 \
  -e OPEN_NOTEBOOK_ENCRYPTION_KEY="$(openssl rand -hex 32)" \
  -e API_URL="/api" \
  -v "$(pwd)/notebook_data:/app/data" \
  -v "$(pwd)/surreal_data:/mydata" \
  research-notebook:single
```

### 方式三：部署到 Google Cloud Run

本仓库内置了完整的 Google Cloud Run 生产部署配置（[Dockerfile.cloudrun](Dockerfile.cloudrun)、[cloudbuild.cloudrun.yaml](cloudbuild.cloudrun.yaml)、[scripts/cloudrun-entrypoint.sh](scripts/cloudrun-entrypoint.sh)），支持 Cloud Build 构建、Secret Manager 密钥托管与 Cloud Storage 自动持久化备份恢复。

详细部署步骤请查阅：[Google Cloud Run 部署指南](docs/deployment-cloudrun.md)。

> 如果你只想免部署快速体验「实验台账 + 文献矩阵 + BibTeX」核心交互，可直接访问轻量示例版：[https://dl-paper-ledger.cloud.run](https://dl-paper-ledger.cloud.run)。

### 方式四：源码本地开发

前置依赖：Python 3.12+、[uv](https://docs.astral.sh/uv/)、Node.js 22+、SurrealDB v2。

```bash
# 安装后端与前端依赖
uv sync
cd frontend && npm ci && cd ..

# 运行后端检查与测试
uv run ruff check .
uv run python -m mypy .
uv run pytest tests/

# 运行前端检查与测试
cd frontend && npm run lint && npm run test && npm run build
```

更多环境配置说明见 [快速开始与配置指南](docs/quick-start.md)。

---

## 项目文档

- [文档总览](docs/index.md)
- [快速开始与模型配置](docs/quick-start.md)
- [实验记录台账使用指南](docs/experiment-ledger.md)
- [学术文献（arXiv / DOI / BibTeX）与文献矩阵指南](docs/literature-matrix.md)
- [Google Cloud Run 云端部署指南](docs/deployment-cloudrun.md)
- [系统架构、数据模型与 API 参考](docs/architecture.md)
- [项目愿景与设计原则](VISION.md) · [贡献指南](CONTRIBUTING.md) · [安全策略](SECURITY.md)

---

## 许可证与致谢

本项目采用 [MIT License](LICENSE) 开源发布。

本项目基于 MIT 开源项目 [open-notebook](https://github.com/lfnovo/open-notebook) 进行二次开发与深度定制，在此向原项目作者及开源社区致谢。
