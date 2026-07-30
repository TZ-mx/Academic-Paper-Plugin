# Third-party notices

Academic Paper Agent 的原创插件代码、控制 Skill、模板和文档使用 MIT License。

## Nature Skills

以下运行时 Skill 来源于
[Yuan1z0825/nature-skills](https://github.com/Yuan1z0825/nature-skills)，上游仓库使用
Apache License 2.0：

- `nature-writing`
- `nature-citation`
- `nature-polishing`
- `nature-figure`
- `nature-reviewer`

为适配 Codex 插件验证，本项目移除了这些 Skill Front Matter 中不受当前验证器支持的
`version`、`author` 或 `status` 字段；版本与来源保存在 `skill-lock.json`。

`nature-figure` 仅打包论文 Agent 实际使用的运行时指令、静态片段和参考资料。上游大型
演示图库及 `references/demos.md` 未再分发，其余内容仍受 Apache License 2.0 约束。
Apache License 2.0 全文见 [licenses/APACHE-2.0.txt](licenses/APACHE-2.0.txt)。

## Scientific Writing

`scientific-writing` 来源于
[K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills)，
其 Skill Front Matter 声明为 MIT License，作者为 K-Dense Inc.。本项目保留该声明，
并由 `song-paper` 覆盖其中与本插件图表职责、证据门禁或投稿目标冲突的规则。

## Visio Scientific Illustrator

Visio Scientific Illustrator 不包含在本仓库中。本插件只检测并调用其独立安装：

<https://github.com/TZ-mx/Visio-Illustrator>
