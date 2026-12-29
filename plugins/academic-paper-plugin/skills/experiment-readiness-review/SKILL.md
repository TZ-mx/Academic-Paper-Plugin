---
name: experiment-readiness-review
description: 从专业审稿人视角审查 paper_input.md 的贡献、主张、方法和实验覆盖，生成最低、推荐和可选补实验建议；必须在用户逐项确认后才能形成待补实验账本。用于实验不完整但希望安全并行写 Demo 稿的论文项目。
---

# 实验完备性审查

本 Skill 只审查证据覆盖并登记作者决策，不生成、猜测或补写任何实验数值。

## 与论文规划衔接

沿用 [统筹技能的实验规划](../paper-orchestrator/references/experiment-planning.md) 和已有实验。按影响主结论的程度排序，区分缺文件、可复用预测重算和必须新增采集或训练的情况。对已有等价证据不重复提实验。仅咨询实验设计时，由统筹技能直接输出计划。以下流程适用于正式登记。作者明确结束实验后，说明证据能支持的范围，不自行重启实验。

## 固定流程

1. 读取 `paper_input.md`，要求 `schema_version: "2.0"`。
2. 建立贡献—主张—方法—实验矩阵，检查每个 `CONTRIB-*` 和 `CLM-*` 的证据链。
3. 先按通用实验严谨性检查数据泄漏、划分、baseline 公平性、seed/fold/重复、统计检验、多重比较、排除规则、硬件与环境；仅在目标 venue 为 Nature 系列时补充调用 `nature-reviewer`。
4. 将缺口分为 `minimum`、`recommended`、`optional`，为每项分配 `EXPREC-*`。
5. 向用户逐项呈现理由、成本、验收条件与不补的影响；不得自动代替用户接受。
6. 把用户决定记录为 `accepted`、`deferred`、`rejected` 或
   `resolved_by_scope_reduction`。接受项必须映射到已登记 `EXP-*`；收缩项必须撤回或缩小相应 `CLM-*`/`CONTRIB-*` 并重算缺口矩阵。
7. 一次性提交全部逐项决定、总确认和 Markdown 更新，然后只计算一次最终规范哈希；用同一哈希写 gap matrix、最终决定报告和 backlog。不得在哈希后追加确认行。
8. 每条决定保留 `decided_by`、`decided_at`、作者理由、影响范围、验收条件和被取代决定。
9. 将核对结果交回 [材料接收](../paper-intake/SKILL.md#7-request-author-confirmation) 统一校验与锁定。有未决的 `proposed` 时，仅暂停依赖这些决定的正式流程。已有明确决定且证据和范围未变时直接复用。

## 标准产物

- `.paper-plugin/experiment_gap_matrix.json`
- `.paper-plugin/experiment_readiness_review.md`
- `.paper-plugin/supplement_experiment_backlog.json`
- 已更新的 `paper_input.md`

详细字段、决策矩阵和顺序见 [review-contract.md](references/review-contract.md)。

## 硬规则

- 不得根据趋势、历史经验或论文故事线推断结果。
- 不得把 `proposed` 自动改成 `accepted`。
- 用户拒绝或暂缓最低实验时，不得把项目标为 `submission_ready`；只有等价证据或经作者确认的主张收缩并重新审查后才能关闭该缺口。
- 运行中、失败和占位实验只能支撑带明确 Demo 标记的结构草稿。
- 任何推荐项都必须回溯到贡献 ID 或主张 ID。
