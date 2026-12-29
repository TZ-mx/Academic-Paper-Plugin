---
name: song-paper
description: Plan the scientific argument and write the requested sections in Mingxin Song’s engineering-paper style. Use for 论文框架、摘要、引言、相关工作、方法、实验分析、结论、论文改写、参考文献筛选、补引用、核对 DOI 和 BibTeX. Coordinate chapter details with the plugin and apply its English editing rules.
---

# Song Paper

## Scope

Use the [chapter framework](references/section-framework.md) for the whole argument and for the requested section. Outline-only, planning, pasted text, chat examples and review requests stay in the requested medium. For a request to design studies, consult the [experiment planner](../paper-orchestrator/references/experiment-planning.md) and let the orchestrator sequence the studies. For manuscript files use the entry rules below. When another plugin skill has already resolved the entry, reuse it.

## First action for manuscript writing

This applies even to a first title, paragraph, abstract or single section. Resolve the destination first. Reuse a folder already supplied or the existing manuscript in scope. Otherwise ask once where to write, offering the project root as default. Use the project root when the author has no preference or a reply is unavailable. Keep the destination separate from the plugin and raw data directories.

Resolve the plugin root from this skill. Run the following before writing. Omit the path only when the working directory is the project root.

```powershell
python "<resolved-plugin-root>/scripts/paper_plugin.py" prepare "<paper-root>"
```

Read the returned entry. For an empty project this installs `main.tex`, `IEEEtran.cls`, `IEEEtran_test.bst` and `ref.bib` from `assets/latex-templates/ieee-journal`. Respect existing files and author templates, including an existing `<paper-root>/template/`. Resolve ambiguous candidates with the author. An official venue template takes precedence. Use the bundled IEEE layout as a working draft until venue requirements are verified.

Write directly in the returned LaTeX master or its existing included files. Preserve the `% <paper-plugin:...>` boundary comments. Never generate parallel Markdown drafts, chapter copies or a second master. For a scoped edit, keep plans in memory, change only requested content and check it. No lock, `paper_input.md` or full pipeline is needed. Read-only advice, reviews, inventories and previews do not trigger initialization.

For a general request to begin writing, complete the **opening batch** together in three tasks. Write title and abstract, then introduction, then related work. Include only verified claims and citations. Omit pending results or mark the gap in a short LaTeX comment. Draft Method separately using its reviewed figure map. Then write experiments, discussion as appropriate and conclusion. Recheck the opening against the final results. Stop at the requested scope. Continue through the remaining passes for a full paper.

## Editorial responsibilities

[Paper Orchestrator](../paper-orchestrator/SKILL.md) coordinates evidence, experiment design, scheduling and production. Song Paper owns the paper's argument, heading choices, terminology and final wording. Apply the [dispatch rules](references/tool-dispatch.md) only for the detail in question. When called from a workflow, return to the caller after that detail. For a direct request for a full project, enter the orchestrator once. A request for one passage stays local.

## Write from the evidence

Apply the [voice and length rules](references/section-framework.md#voice-and-length) and [method and comparison naming rules](references/section-framework.md#method-and-comparison-names) throughout the manuscript. Write in objective third person with concrete subjects and natural verbs. Prefer concise findings over a narrative of the authors' decisions. Explain the final design through controlled comparisons and ablations. Use descriptive method names that readers can understand without the project files. Keep run identifiers and development history in the evidence records.

1. Read the relevant material and identify the active study. Establish the engineering problem, the unresolved challenge, the design response, evidence for its effect and the practical implication. For missing decisions affecting the whole paper, use the [experiment planner](../paper-orchestrator/references/experiment-planning.md). Resolve the smallest material uncertainty with the author. Leave a language edit within its original scope.
2. For each new section, select its job in the [framework](references/section-framework.md). Use the author's [style notes](references/style-basis-from-user-papers.md) and supplied examples for voice. Write the abstract in the order **background → challenge → approach → measured results → conclusion**. Keep the contribution and terminology consistent across the opening and closing.
3. For a new Method use [method-system-figure](../method-system-figure/SKILL.md) and the [shared Method workflow](references/section-framework.md#method). For Section IV use the [experiment rules](references/experiment-and-figure-rules.md). Place corresponding quantitative and qualitative evidence together. Apply [citation rules](references/citation-rules.md) when adding or changing references.
4. For English drafting, translation into English and revisions, apply [academic-anti-defensive-writing](../academic-anti-defensive-writing/SKILL.md) to the affected text as part of the writing pass. If using another language specialist, apply this check to its result once. Check the meaning against the evidence before accepting a rewrite. Preserve informative negatives, conditions, missing evidence and unfavorable comparisons.
5. Reconcile cross-references, numbers with their comparators, and the claims that depend on the changed passage. For file edits verify the changed manuscript in its actual template. Use the requested delivery form without extra reports.

## Internal checks

Keep these checks in memory for local edits. In formal production reuse the structured controller records. Do not save outline or manuscript Markdown files.

- A section-by-section outline whose headings match the method pipeline and experiment logic.
- A terminology ledger mapping internal identifiers to descriptive method and control names, established abbreviations, notation and first-use requirements. Use only the reader-facing names in the manuscript and its figures.
- A figure/table plan that states which results use LaTeX tables and which use Matlab-generated figures.
- A [citation plan](references/citation-rules.md) for the whole paper. Start with 30 distinct works unless directed otherwise. Prefer relevant first- and second-tier journals and leading conferences. Verify publication identity and actual support before inserting a citation. Keep scoped edits local.
- A standalone reading of each table, figure and caption. Check that the condition names identify the operations, that the reader can recover the controls and outcome, and that the text uses objective third person. Keep private run codes out of all visible text.
- A project asset map when a working directory is provided: main `.tex`, included section files, `ref.bib`, figure folders, original figure folders, and Matlab code folder.

## Responsibilities and precedence

The author’s request and verified venue requirements guide presentation. The evidence and author-approved scientific scope constrain every assertion. Use the [dispatch rules](references/tool-dispatch.md) to resolve conflicts. Keep names, abbreviations, symbols and labels consistent across text, equations and figures. A specialist may recommend an edit, never silently change the research question, evaluation protocol, headline metric or target population.

For formal work, follow the controller’s evidence and Demo rules. Use verified results in quantitative prose and LaTeX tables. Retain the editable Method sources and the MATLAB entry points for experimental figures. Missing measurements remain unfilled.

## Scripts

- `scripts/init_song_paper_project.py <latex_project_dir>` prepares the same LaTeX project and adds the optional `matlabcode` and `figures` folders.
- `scripts/check_abbreviations.py <tex-or-md-file> [more files...]` checks likely abbreviation first-use issues.
- `scripts/check_matlab_figures.py <latex_project_dir> --figure figures/result.pdf` checks a same-basename MATLAB source. Repeat `--figure` for experimental exports when the figure directory also contains Method diagrams.

Run these scripts as audits; use their output to guide revisions.
