# 学术文献与跨论文文献矩阵指南

本指南介绍如何在 **ResearchNotebook** 中高效管理 arXiv / DOI / BibTeX 文献，并通过跨论文对比矩阵加速调研与 Related Work 撰写。

## 1. 一键导入学术论文（arXiv / DOI / BibTeX）

在课题的「论文与来源」面板中支持多种学术导入方式：

- **arXiv ID / 链接**：输入 `2402.09353` 或 `https://arxiv.org/abs/2402.09353`，后端自动从 arXiv Atom API 解析标题、作者、发表年份、分类标签与摘要，并自动提取摘要或备注中的 **GitHub / GitLab / Hugging Face 官方代码仓库链接**。
- **DOI**：输入 `10.1145/...` 或 `https://doi.org/...`，通过 Crossref 自动抓取会议/期刊名、作者与规范 BibTeX。
- **PDF 与本地文献**：上传 PDF 后同样可以补充或自动绑定学术元数据（`bib_key`、Venue、Code URL）。

## 2. BibTeX 管理与引用自动转换

- **全量 `.bib` 导出**：支持按课题一键导出规范的 `references.bib`，直接上传到 Overleaf 工程。
- **笔记引用自动转 `\cite{}`**：撰写实验分析或 Related Work 笔记时，系统可将内部来源引用 `[source:xxx]` 或 `[paper:bib_key]` 自动转换为标准 LaTeX `\cite{bib_key}`，无需逐条人工核对引用键。

## 3. 跨论文文献对比矩阵（Literature Matrix）

### 内置 8 大 AI/深度学习对比列

创建课题文献矩阵时，默认提供 8 个贴合深度学习论文阅读习惯的结构化列（也可随时增删自定义列）：

1. **研究问题 / Motivation**
2. **核心方法 / Method**
3. **模型架构 / Backbone**
4. **数据集 / Datasets**
5. **关键指标 / Key Results**
6. **消融结论 / Ablation**
7. **局限性 / Limitations**
8. **开源与复现 / Code**

### 异步批量提取、证据溯源与人工锁定

- **后台批量 AI 抽取**：选中多篇论文与目标列后提交异步任务，由 Worker 在后台并行完成结构化抽取，不阻塞前端浏览。
- **原文证据摘录（Evidence Quotes）**：每个单元格可保存对应的论文原句或表格编号（如 `Table 1`、`Section 4.2`），写作时随时溯源核查。
- **人工核对锁定（Cell Lock）**：人工核准修改后的单元格可开启锁定；后续重新运行批量提取时会自动跳过已锁定单元格，避免覆盖人工精修成果。

### 导出与 Related Work 草稿生成

- 支持导出为 **LaTeX `table*` 宽表**（自动带 `\cite{bib_key}`）、**Markdown 表格** 与 **CSV**。
- 支持基于矩阵中已核对的列与原文证据，一键生成结构化的 **Related Work** 初稿并保存为课题笔记。

继续阅读：[Google Cloud Run 云端部署指南](deployment-cloudrun.md) · [文档总览](index.md)
