---
schema_version: "2.0"
project_id: "PAPER-VALID-001"
working_title: "Cross-person sensing with stable representations"
paper_root: "."
target_venue: "IEEE Transactions on Mobile Computing"
venue_track: "main"
template_path: "template/main.tex"
paper_language: "en"
paper_type: "full-paper"
target_length_words: 8000
generated_by: "paper-intake"
input_status: "review_required"
readiness_level: "submission_ready"
updated_at: "2026-07-30T12:00:00+08:00"
locked_at: null
locked_hash: null
---

# 1. 论文目标与投稿约束

- 目标期刊：IEEE Transactions on Mobile Computing
- 正文语言：英文
- 目标篇幅：8000 词

# 2. 研究问题与任务定义

- 研究问题：跨人场景下的无线感知表示稳定性。
- 任务输入：预处理后的 CSI 张量。
- 任务输出：动作类别。
- 任务边界：仅验证已登记数据集与人员划分。

# 3. 术语、缩写与符号

| term_id | 正式术语 | 缩写或符号 | 定义 | 禁止写法 |
| --- | --- | --- | --- | --- |
| TERM-001 | Channel State Information | CSI | 无线信道状态信息 | channel signal |

# 4. 方法模块

| method_id | 模块名称 | 目的 | 输入与维度 | 输出与维度 | 公式依据 | 实现路径 | 支持主张 | 验证实验 | 未知项 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MTH-ENC-001 | Stable Encoder | 提取跨人稳定表示 | CSI `[B,C,T]` | 表示 `[B,D]` | 对比学习目标 | src/model.py | CLM-001 | EXP-MAIN-001 | 无 |

# 5. 候选贡献点

| contribution_id | 类型 | 候选贡献 | 状态 | 关联主张 |
| --- | --- | --- | --- | --- |
| CONTRIB-001 | method | 跨人稳定编码器 | verified | CLM-001 |

# 6. 指标定义

| metric_id | 指标名称 | 数学定义 | 优劣方向 | 单位 | 聚合方式 | 统计口径 | 计算来源 | 保留精度 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MET-F1-MACRO | Macro F1 | 各类别 F1 的算术平均 | higher_is_better | % | mean | 3 seeds | scripts/evaluate.py | 2 |

# 7. 实验登记

| experiment_id | 实验名称 | 类型 | 研究目的 | 状态 | 数据集与划分 | 对比方法 | 配置路径 | 原始结果路径 | 结果生成脚本 | 指标 | 主要发现 | 支持主张 | 失败或缺失说明 | 更新时间 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EXP-MAIN-001 | 跨人主实验 | main | 验证跨人性能 | verified | dataset-v1 subject split | Baseline-A | configs/main.json | results/main.json | matlabcode/main_figure.m | MET-F1-MACRO | Macro F1 提高 2.4 个百分点 | CLM-001 | 无 | 2026-07-30T11:00:00+08:00 |

# 8. 主张登记

| claim_id | 主张 | 类型 | 状态 | 实验证据 | 文献证据 | 关键数值 | 允许章节 | 限制条件 | 禁止表述 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CLM-001 | Stable Encoder 在已登记跨人划分上提高 Macro F1 | experiment | verified | EXP-MAIN-001 | CSEED-001 | +2.4 percentage points; MET-F1-MACRO; results/main.json | Experiments, Introduction, Abstract, Conclusion | dataset-v1 subject split | 不得推广到未测试数据集 |

# 9. 图像、视频与绘图素材

| asset_id | 类型 | 路径或来源 | 所有者与版权 | 可编辑 | 用途 | reference_only | 关联对象 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AST-001 | mermaid | assets/method-overview.mmd | 作者自有 | yes | 方法图构图参考 | true | MTH-ENC-001 |

# 10. 已有工作与检索计划

| citation_seed_id | 题名或检索线索 | DOI 或 URL | 检索关键词 | 时间范围 | 目标来源 | 支持主张或章节 | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CSEED-001 | Cross-person wireless sensing | 无 | cross-person WiFi sensing representation | 2021-2026 | IEEE, ACM, DOI | Related Work, CLM-001 | lead |

# 11. 未知信息

| unknown_id | 未知内容 | 原因 | 需要谁或什么补充 | 阻断对象 | 是否允许其他部分继续 |
| --- | --- | --- | --- | --- | --- |

# 12. 禁止推断事项

| no_inference_id | 规则 | 影响范围 |
| --- | --- | --- |
| NOINF-001 | 不得推广到未测试数据集 | 全文 |
| NOINF-002 | 不得把三次运行描述为统计显著 | Abstract、Experiments、Conclusion |

# 13. 实验完备性审查

| review_id | 输入哈希 | 结论 | 最低缺口 | 生成时间 |
| --- | --- | --- | --- | --- |

# 14. 待补实验清单

| recommendation_id | 等级 | 决策 | 映射实验 | 理由 |
| --- | --- | --- | --- | --- |

# 15. 输入冲突与作者确认记录

| conflict_id | 对象 | 来源 A | 来源 B | 影响 | 状态 | 采用值与理由 | 确认时间 |
| --- | --- | --- | --- | --- | --- | --- | --- |

| confirmation_id | 确认内容 | 确认者 | 确认时间 |
| --- | --- | --- | --- |
| CONFIRM-001 | 输入事实和边界已确认 | author | 2026-07-30T12:00:00+08:00 |
