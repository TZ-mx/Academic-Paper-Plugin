# Third-party notices

Academic Paper Plugin 的原创插件代码、控制 Skill、模板引导文本和文档使用 MIT License。

## IEEEtran

内置 IEEE journal 模板包含未经修改的 `IEEEtran.cls` 1.8b 和源模板提供的
`IEEEtran_test.bst`（文件头声明为 IEEEtran bibliography style 1.14）。这两个文件的
版权声明保留在文件头中，由 Michael Shell 及列明贡献者依据
LaTeX Project Public License 1.3 分发：

<https://www.latex-project.org/lppl/lppl-1-3c/>

保留原类文件。2026-12-25 修正衍生样式文件 `IEEEtran_test.bst` 末尾多余的 X，沿用原模板的作者列名和标点设置。模板中的 `main.tex`、`README.md` 和
示例图片不代表 IEEE 官方背书；作者仍需在投稿前核对目标 IEEE 期刊当前的官方要求。

## Nature Skills

以下运行时 Skill 来源于
[Yuan1z0825/nature-skills](https://github.com/Yuan1z0825/nature-skills)，上游仓库使用
Apache License 2.0：

- `nature-writing`
- `nature-citation`
- `nature-polishing`
- `nature-figure`
- `nature-reviewer`

本地运行版依据 [上游提交 f8896bc3](https://github.com/Yuan1z0825/nature-skills/tree/f8896bc3cd762aedb1cd5297174574ea9e36da18) 更新。
共享参考资料和一致性检查脚本来自 nature-shared 1.6.0，作为依赖加载。
各技能版本及文件摘要见 skill-lock.json。图表技能继续省略第三方演示图库和 demos.md，
相关说明改指绘图素材适配指南。引文与图表脚本按本地规则明确报告输入和解析错误。写作与润色入口接入所选 LaTeX 工程，科学写作技能按投稿要求选择图表。
Apache License 2.0 全文见 [licenses/APACHE-2.0.txt](licenses/APACHE-2.0.txt)。

## Scientific Writing

`scientific-writing` 来源于
[K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills)，
其 Skill Front Matter 声明为 MIT License，作者为 K-Dense Inc.。本项目保留该声明，
并由 `song-paper` 覆盖其中与本插件图表职责、证据门禁或投稿目标冲突的规则。

## Visio Scientific Illustrator

Visio Scientific Illustrator 不包含在本仓库中。本插件只检测并调用其独立安装：

<https://github.com/TZ-mx/Visio-Illustrator>

## Academic English editing

The local English editing skill combines and adapts editorial guidance from these MIT-licensed projects. The wording, examples and integration are specific to Academic Paper Plugin. No third-party installer or scanner runs as part of this skill.

- [Academic Defensive Writing Auditor](https://github.com/Worigin0314/academic-defensive-writing-auditor/tree/89f26b8a7f8149e6458f657010d354587d42cfe9) — Copyright (c) 2026
- [Anti-Defensive Writing](https://github.com/Kiterlin/anti-defensive-writing/tree/f516147d017a3fe43ae99192cb89d8261b0c8679) — Copyright (c) 2026 Kiterlin
- [Anti-Defensive Writing Two-Way](https://github.com/RealFoye/anti-defensive-writing-two-way/tree/023d8301fdcaf71567edea84007d0210201d624b) — Copyright (c) 2026 RealFoye

The [MIT license text](LICENSE) applies to each of these notices. Local changes to the Nature writing and polishing entry points, English sentence guidance and output formats on 2026-12-29 coordinate the author's section structure and the English pass.
