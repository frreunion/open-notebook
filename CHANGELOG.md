# 更新日志（Changelog）

本文件记录 **ResearchNotebook（深度学习科研工作台）** 的核心版本演进。

## v1.0.0 — 深度学习科研工作台首版

### 新增核心模块
- **实验记录台账（Experiment Ledger）**：
  - 支持实验组（Benchmark、评估指标定义、消融因子）与实验 Run 管理
  - 自动计算实测指标与原论文报告值的复现差值 `Δ`
  - 记录模型架构、数据集、随机种子、硬件配置、GPU Hours、Git Commit 与超参数
  - 支持 W&B / MLflow CSV 与 JSON 批量导入、Python 训练回调 Webhook 及上报片段
  - 支持从论文来源自动提取 Baseline 实验数据，支持将实验台账注入 Notebook 对话上下文及起草实验分析
  - 一键导出论文级 **LaTeX `booktabs` 三线表**（自动 `\textbf{}` 最优、`\underline{}` 次优、`\checkmark` 与 `\cite{}`）、Markdown 与 CSV
- **arXiv / DOI / BibTeX 学术元数据**：
  - 一键解析 arXiv ID/URL 与 DOI，自动抓取作者、摘要、发表年份/会议、官方开源代码仓库链接与标准 BibTeX
  - 支持 `.bib` 全量导出以及笔记引用 `[source:xxx]` → `\cite{bib_key}` 自动转换
- **跨论文文献对比矩阵（Literature Matrix）**：
  - 内置 8 个 AI/深度学习默认对比列，支持自定义列与后台异步批量提取
  - 支持原文证据摘录、单元格人工锁定防覆盖、LaTeX/Markdown/CSV 导出以及 Related Work 草稿生成
- **数据库迁移 v30**：新增科研台账、学术元数据与文献矩阵 SurrealDB Schema（`30.surrealql` / `30_down.surrealql`）。

### 云端部署与文档体系
- 新增 Google Cloud Run 完整版容器部署方案（[Dockerfile.cloudrun](Dockerfile.cloudrun)、[cloudbuild.cloudrun.yaml](cloudbuild.cloudrun.yaml)、[scripts/cloudrun-entrypoint.sh](scripts/cloudrun-entrypoint.sh)），支持 Cloud Storage 持久化与原子备份恢复。
- 重构项目文档体系（[README.md](README.md)、[README_EN.md](README_EN.md) 与 [docs/](docs/index.md)）。
