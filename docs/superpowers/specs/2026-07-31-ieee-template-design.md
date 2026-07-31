# IEEE 内置 LaTeX 模板设计

## 目标

将用户提供的 IEEE 期刊 LaTeX 工程作为插件的默认可复制模板，使 Codex 和 Claude Code 在
IEEE 投稿场景中不再检索或猜测模板；其他期刊仍由作者提供官方模板并替换项目模板目录。

## 边界与隐私

- 仅保留可复用的 IEEE 工程结构、`IEEEtran.cls`、`IEEEtran_test.bst`、空 `ref.bib` 与
  `fig1.png`。
- 删除并不得恢复原论文的题目、作者、单位、联系方式、基金、数据集、方法名称、实验数值、
  正文段落、公式推导、图注和引用键。
- 新 `main.tex` 只包含中性、可编译的引导性文字，以及论文常见结构示例。
- 作者块保留 IEEEtran 的 `\IEEEmembership` 与三段 `\thanks` 标题页脚注，分别覆盖基金和
  通讯作者、作者单位和联系方式、数据与代码可用性；所有内容使用脱敏占位文字。
- `fig1.png` 保留为正式的图片目录和 `\\includegraphics` 用法示例，不代表实验结果。

## 目录与使用方式

模板位于：

```text
plugins/academic-paper-plugin/assets/latex-templates/ieee-journal/
├── main.tex
├── ref.bib
├── fig1.png
├── IEEEtran.cls
├── IEEEtran_test.bst
└── README.md
```

`paper-intake` 在目标为 IEEE 且作者未提供官方模板时，要求将该目录完整复制到
`<paper-root>/template/`；`paper-orchestrator` 以此目录中的 `main.tex` 为论文排版起点。
作者指定其他期刊时，必须自行取得对应官方模板并完整替换 `<paper-root>/template/`。

## 验收标准

1. 内置模板可被完整复制，且包含 IEEE 类文件、空文献库和图片示例。
2. `main.tex` 不包含旧论文的题目、作者、机构、基金、方法名、数值或正文句段。
3. README 与两个控制 Skill 明确默认 IEEE 模板规则，以及其他期刊的作者责任。
4. 自动化测试验证模板文件、图片引用、隐私清理和工作流说明；完整测试与打包检查通过。
5. `main.tex` 必须包含三段可编译 `\thanks`，且不得出现真实作者、机构、邮箱、基金编号或
   数据仓库地址。
