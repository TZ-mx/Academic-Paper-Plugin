---
name: experiment-readiness-review
description: 从专业审稿人视角审查 paper_input.md 的贡献、主张、方法和实验覆盖，生成最低、推荐和可选补实验建议；必须在用户逐项确认后才能形成待补实验账本。用于实验不完整但希望安全并行写 Demo 稿的论文项目。
---

# 实验完备性审查

本 Skill 只审查证据覆盖并登记作者决策，不生成、猜测或补写任何实验数值。

## 固定流程

1. 读取 `paper_input.md`，要求 `schema_version: "2.0"`。
2. 建立贡献—主张—方法—实验矩阵，检查每个 `CONTRIB-*` 和 `CLM-*` 的证据链。
3. 调用已打包的 `nature-reviewer`，从新颖性、必要性、公平性、统计充分性、泛化性、鲁棒性和复杂度提出质疑。
4. 将缺口分为 `minimum`、`recommended`、`optional`，为每项分配 `EXPREC-*`。
5. 向用户逐项呈现理由、成本、验收条件与不补的影响；不得自动代替用户接受。
6. 把用户决定记录为 `accepted`、`deferred` 或 `rejected`。接受项必须映射到 `paper_input.md` 中已登记的 `EXP-*`。
7. 最后更新 `paper_input.md`，再计算规范输入哈希并写出四个标准产物。
8. 调用 `paper_plugin.py validate --profile draft`；存在 `proposed` 决策时必须停止。

## 标准产物

- `.paper-plugin/experiment_gap_matrix.json`
- `.paper-plugin/experiment_readiness_review.md`
- `.paper-plugin/supplement_experiment_backlog.json`
- 已更新的 `paper_input.md`

详细字段、决策矩阵和顺序见 [review-contract.md](references/review-contract.md)。

## 硬规则

- 不得根据趋势、历史经验或论文故事线推断结果。
- 不得把 `proposed` 自动改成 `accepted`。
- 用户拒绝或暂缓最低实验时，不得把项目标为 `submission_ready`。
- 运行中、失败和占位实验只能支撑带明确 Demo 标记的结构草稿。
- 任何推荐项都必须回溯到贡献 ID 或主张 ID。
