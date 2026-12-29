# 实验完备性审查契约

## 输入

- `paper_input.md` 2.0
- 贡献、主张、方法、指标和实验登记
- 作者提供的成本、算力、数据与时间限制

## 原子提交顺序

1. 生成只读 proposal gap matrix 与面向作者的 proposal report。
2. 请求作者逐项确认，并把接受项登记为 `EXP-*`；记录拒绝、替代证据或主张收缩。
3. 完成总确认后，一次性更新 `paper_input.md` 的实验、未知项、审查、待补实验和确认章节。
4. 在上述更新后运行 `python "<resolved-plugin-root>/scripts/paper_plugin.py" validate "<paper-root>" --profile planning`。通过后取输出中的 `input_hash` 作为最终规范哈希。此后再改变语义内容需重新核对。
5. 用同一哈希原子写最终 gap matrix、final decision report 和
   `supplement_experiment_backlog.json`。
6. 运行确定性校验。任一写入失败不得留下混合版本。

## 等级

| 等级 | 定义 | Draft | Submission |
| --- | --- | --- | --- |
| minimum | 缺少时主要贡献或核心主张无法成立 | 可暂缓并警告 | 必须完成 |
| recommended | 显著提升说服力或降低审稿风险 | 可暂缓 | 可暂缓并披露 |
| optional | 增强展示但不决定核心结论 | 可暂缓 | 可暂缓 |

## 决策

- `proposed`：等待作者决定，阻断 Draft。
- `accepted`：必须映射已登记 `EXP-*`。
- `deferred`：保留理由与后续计划。
- `rejected`：保留作者理由和对主张范围的影响。
- `resolved_by_scope_reduction`：撤回或缩小相关主张/贡献后重算缺口；不能只改决定标签。

每条最终决定必须包含决定人、时间、作者理由、成本、验收条件、影响的贡献/主张、
scope delta、替代组和 `supersedes`。Markdown 只投影 canonical backlog；两者不一致时阻断。

## 零虚构边界

审查输出只描述“要验证什么、为什么验证、怎样验收”。不得给出预测值、虚构误差条、模拟显著性或看似真实的 Demo 数据。
