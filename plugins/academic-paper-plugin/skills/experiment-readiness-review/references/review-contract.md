# 实验完备性审查契约

## 输入

- `paper_input.md` 2.0
- 贡献、主张、方法、指标和实验登记
- 作者提供的成本、算力、数据与时间限制

## 四个产物的写入顺序

1. 写 `experiment_gap_matrix.json` 的语义内容。
2. 写面向作者的 `experiment_readiness_review.md`。
3. 请求作者逐项确认，并把接受项登记为 `EXP-*`。
4. 更新 `paper_input.md` 的实验、未知项、审查与待补实验章节。
5. 计算最终 `paper_input.md` 规范哈希。
6. 用该哈希写 `supplement_experiment_backlog.json` 与 gap matrix。
7. 运行确定性校验。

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

## 零虚构边界

审查输出只描述“要验证什么、为什么验证、怎样验收”。不得给出预测值、虚构误差条、模拟显著性或看似真实的 Demo 数据。
