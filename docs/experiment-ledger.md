# 实验记录台账（Experiment Ledger）使用指南

实验记录台账专为深度学习论文复现、消融实验与顶会论文制表打造，帮助研究者将「论文报告基线 → 本地复现结果 → 自研改进」串联在同一视图中。

## 1. 实验组（Experiment Group）与实验记录（Run）

每个研究课题（Notebook）下可按评测基准或消融主题创建多个实验组：

- **指标定义（Metric Definitions）**：为实验组声明核心指标（如 `Avg Acc (%) ↑`、`GSM8K (%) ↑`、`Peak VRAM (GB) ↓`），系统会根据指标优化方向自动判定最优与次优值。
- **消融因子（Ablation Factors）**：声明消融开关列（如 `Mag-Dir Decomp`、`Rank-Adaptive`、`Cosine LR`），在表格中自动渲染勾选状态，导出 LaTeX 时自动生成 `\checkmark` / `--`。
- **实验 Run 字段**：
  - 类型标记：`baseline`（基线）、`reproduction`（论文复现）、`ablation`（消融）、`ours`（自研改进）
  - 工程可复现字段：模型架构、数据集、随机种子（Seed）、GPU 硬件型号、算力耗时（GPU Hours）、Git Commit SHA、超参数摘要与复现备注
  - 文献联动：直接关联课题内的论文，自动带入标准 `bib_key`

## 2. 复现差值 `Δ` 自动对比

在记录复现实验时，同时填写 **实测值（Metrics）** 与 **论文原报告值（Paper Metrics）**：

- 界面自动计算并高亮展示 `Δ = 实测值 - 原论文值`（例如 `-0.3` 或 `+0.5`）。
- 导出 LaTeX 时可选择在指标旁附带差值注释，直观呈现复现对齐程度。

## 3. 多通道实验数据接入

### 3.1 W&B / MLflow CSV & JSON 批量导入
从 Weights & Biases 或 MLflow 导出 CSV / JSON 后，在实验组内点击「批量导入」，系统自动映射实验名、超参、随机种子与已定义的评估指标。

### 3.2 Python 训练脚本自动上报（Webhook）
通过 API 端点 `POST /api/experiments/groups/{group_id}/ingest`（或页面提供的 Python 代码片段），训练结束时可直接自动采集 Git Commit、超参与评测指标并写入台账：

```python
import requests, subprocess

commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"]).decode().strip()
payload = {
    "name": "ours-adaptive-dora-seed42",
    "run_type": "ours",
    "status": "completed",
    "model_name": "Llama-3-8B",
    "dataset": "Commonsense170K",
    "seed": 42,
    "hardware": "2x A100 80GB",
    "gpu_hours": 7.5,
    "git_commit": commit,
    "hyperparams": {"lr": 2e-4, "batch_size": 16, "rank": 32},
    "metrics": {"avg_acc": 86.1, "gsm8k": 68.4, "vram_gb": 24.8},
}
requests.post(
    "https://your-host/api/experiments/groups/<group_id>/ingest",
    headers={"Authorization": "Bearer <your-password>"},
    json=payload,
    timeout=15,
)
```

### 3.3 从论文原文 AI 自动提取 Baseline
选中课题内已导入的论文来源，调用「提取基线实验」工作流，由大模型自动从论文实验表格抽取方法名、数据集与报告指标，一键转为 Baseline 记录。

## 4. 论文级导出与分析辅助

- **LaTeX `booktabs` 三线表导出**：自动生成 `\toprule / \midrule / \bottomrule` 结构，按指标方向自动加粗最优值 `\textbf{}`、下划线次优值 `\underline{}`，并附加 `\cite{bib_key}` 与消融 `\checkmark`。
- **Markdown / CSV 导出**：方便粘贴至飞书、Notion、GitHub Issue 或二次绘图脚本。
- **对话上下文注入与分析起草**：在 Notebook 对话中开启「注入实验台账上下文」，让模型严格基于真实 Run 数据撰写实验分析段落或排查复现差异。

继续阅读：[学术文献与文献矩阵指南](literature-matrix.md) · [文档总览](index.md)
