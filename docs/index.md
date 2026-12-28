# ResearchNotebook 文档总览

欢迎查阅 **ResearchNotebook（深度学习科研工作台）** 官方中文文档。

## 文档导航

| 文档 | 内容简介 |
| --- | --- |
| [快速开始与配置指南](quick-start.md) | Docker Compose、单容器、本地开发环境启动，以及 AI 模型凭据与核心环境变量说明 |
| [实验记录台账指南](experiment-ledger.md) | 实验组与 Run 管理、复现差值 `Δ`、消融开关、W&B/MLflow 导入、Python 自动上报与 LaTeX 三线表导出 |
| [学术文献与文献矩阵指南](literature-matrix.md) | arXiv / DOI / BibTeX 导入与导出、8 维跨论文对比矩阵、AI 批量提取、人工锁定与 Related Work 草稿 |
| [Google Cloud Run 云端部署指南](deployment-cloudrun.md) | 基于 Cloud Build、Artifact Registry、Cloud Storage 与 Secret Manager 的完整云端部署与持久化方案 |
| [系统架构与 API 参考](architecture.md) | 前后端与异步 Worker 分层、SurrealDB 数据模型（含 Migration v30）以及核心 REST 接口说明 |

## 推荐科研工作流

1. **导入课题文献**：通过 arXiv ID / DOI / PDF 导入核心论文，自动建立标准 `bib_key` 与代码库索引。
2. **构建跨论文文献矩阵**：使用内置 8 个 AI/DL 维度执行批量提取并人工复核锁定关键结论，沉淀为 Related Work 草稿。
3. **记录复现与消融实验**：创建实验组，录入论文原报告 Baseline 与本地复现结果，自动计算 `Δ` 差值并追踪 GPU 算力与 Commit。
4. **一键导出投稿材料**：直接导出 `booktabs` LaTeX 三线表、`references.bib` 与带 `\cite{}` 的分析段落至 Overleaf。
