# 项目愿景与设计原则（Vision）

## 愿景

**ResearchNotebook** 致力于成为深度学习与 AI 研究者的私有化科研工作台，让「读论文、做复现、记实验、写论文」在同一套数据模型下自然流转，而非在十几个零散工具之间反复复制粘贴。

## 核心设计原则

1. **科研可复现优先（Reproducibility First）**
   - 每次实验 Run 都显式承载模型架构、数据集、随机种子、超参数、硬件配置、算力耗时与 Git Commit，并与原论文报告指标并排对比，自动量化复现差值 `Δ`。
2. **证据可溯源（Grounded & Traceable）**
   - 文献矩阵单元格支持原文证据摘录与人工锁定；实验分析与 Related Work 辅助写作严格引用真实记录与文献键，避免无依据的幻觉数据。
3. **直通论文投稿（Publication-Ready Outputs）**
   - 实验台账与文献矩阵原生输出符合顶会格式的 LaTeX `booktabs` 三线表、`\cite{bib_key}` 与标准 `.bib` 文件，尽量减少从实验结果到 Overleaf 的手工排版损耗。
4. **隐私可控与模型中立（Private & Provider-Agnostic）**
   - 支持完全自托管部署（本地 Docker 或个人云端 Cloud Run），不绑定单一商业大模型厂商；所有 API Key 均在落库前加密保护。
5. **异步非阻塞架构（Async-First）**
   - 批量文献解析、跨论文矩阵 AI 抽取与播客音频生成等耗时操作交由后台 Worker 异步执行，保证主界面交互流畅。

## 演进方向

- 进一步完善多实验组对比图表与训练曲线可视化
- 拓展对更多训练日志平台（TensorBoard、SwanLab 等）的直接导入
- 增强与 GitHub / Overleaf 工作流的协同导出能力

详见 [文档总览](docs/index.md) 与 [系统架构](docs/architecture.md)。
