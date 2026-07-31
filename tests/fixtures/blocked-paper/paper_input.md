---
schema_version: "2.0"
project_id: "PAPER-BLOCKED-001"
working_title: "Blocked fixture"
paper_root: "."
target_venue: "Example Venue"
venue_track: "main"
template_path: "missing-template/main.tex"
paper_language: "en"
paper_type: "full-paper"
target_length_words: 8000
generated_by: "paper-intake"
input_status: "review_required"
readiness_level: "planning"
updated_at: "2026-07-30T12:00:00+08:00"
locked_at: null
locked_hash: null
---

# 1. 论文目标与投稿约束

- 用于验证阻断规则。

# 2. 研究问题与任务定义

- 研究问题：阻断样例。

# 3. 术语、缩写与符号

| term_id | 正式术语 | 缩写或符号 | 定义 | 禁止写法 |
| --- | --- | --- | --- | --- |
| TERM-001 | Example | EX | Example | 无 |

# 4. 方法模块

| method_id | 模块名称 | 目的 | 输入与维度 | 输出与维度 | 公式依据 | 实现路径 | 支持主张 | 验证实验 | 未知项 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MTH-001 | Method | Test | `[B,D]` | `[B,D]` | Test | missing.py | CLM-001 | EXP-MISSING-001 | 无 |

# 5. 候选贡献点

| contribution_id | 类型 | 候选贡献 | 状态 | 关联主张 |
| --- | --- | --- | --- | --- |
| CONTRIB-001 | method | Example | verified | CLM-001 |

# 6. 指标定义

| metric_id | 指标名称 | 数学定义 | 优劣方向 | 单位 | 聚合方式 | 统计口径 | 计算来源 | 保留精度 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MET-001 | Accuracy | correct / all | larger | % | mean | one run | missing-eval.py | 2 |

# 7. 实验登记

| experiment_id | 实验名称 | 类型 | 研究目的 | 状态 | 数据集与划分 | 对比方法 | 配置路径 | 原始结果路径 | 结果生成脚本 | 指标 | 主要发现 | 支持主张 | 失败或缺失说明 | 更新时间 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EXP-MAIN-001 | Main | main | Test | verified | split | Baseline | missing-config.json | missing-result.json | missing-plot.m | MET-001 | Test | CLM-001 | 无 | 2026-07-30 |

# 8. 主张登记

| claim_id | 主张 | 类型 | 状态 | 实验证据 | 文献证据 | 关键数值 | 允许章节 | 限制条件 | 禁止表述 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CLM-001 | First duplicate | experiment | verified | EXP-MAIN-001 | 无 | 1 | Experiments | test | 无 |
| CLM-001 | Second duplicate | experiment | verified | EXP-MISSING-001 | 无 | 2 | Abstract | test | 无 |

# 9. 图像、视频与绘图素材

| asset_id | 类型 | 路径或来源 | 所有者与版权 | 可编辑 | 用途 | reference_only | 关联对象 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AST-001 | image | missing.png | author | no | reference | true | MTH-001 |

# 10. 已有工作与检索计划

| citation_seed_id | 题名或检索线索 | DOI 或 URL | 检索关键词 | 时间范围 | 目标来源 | 支持主张或章节 | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CSEED-001 | Example | 无 | example | 2021-2026 | DOI | Related Work | lead |

# 11. 未知信息

| unknown_id | 未知内容 | 原因 | 需要谁或什么补充 | 阻断对象 | 是否允许其他部分继续 |
| --- | --- | --- | --- | --- | --- |
| UNK-001 | Missing baseline | unavailable | author | CLM-001 | no |

# 12. 禁止推断事项

| no_inference_id | 规则 | 影响范围 |
| --- | --- | --- |
| NOINF-001 | Do not infer missing values | all |

# 13. 实验完备性审查

| review_id | 输入哈希 | 结论 | 最低缺口 | 生成时间 |
| --- | --- | --- | --- | --- |

# 14. 待补实验清单

| recommendation_id | 等级 | 决策 | 映射实验 | 理由 |
| --- | --- | --- | --- | --- |

# 15. 输入冲突与作者确认记录

| conflict_id | 对象 | 来源 A | 来源 B | 影响 | 状态 | 采用值与理由 | 确认时间 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CONFLICT-001 | EXP-MAIN-001 Accuracy | results.csv: 90 | note.md: 91 | CLM-001 | unresolved | 无 | 无 |
