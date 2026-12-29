---
name: song-paper
description: Primary LaTeX manuscript writer for Mingxin Song. Use for 论文起草、题目与摘要、引言、相关工作、方法、实验与结论、改稿. Select the destination and prepare or reuse the template even for partial work. Own the wording, claims and scientific consistency.
---

# Song Paper

## First action for manuscript writing

This applies even to a first title, paragraph, abstract or single section. Resolve the destination first. Reuse a folder already supplied or the existing manuscript in scope. Otherwise ask once where to write, offering the project root as default. Use the project root when the author has no preference or a reply is unavailable. Keep the destination separate from the plugin and raw data directories.

Resolve the plugin root from this skill. Run the following before writing. Omit the path only when the working directory is the project root.

```powershell
python "<resolved-plugin-root>/scripts/paper_plugin.py" prepare "<paper-root>"
```

Read the returned entry. For an empty project this installs `main.tex`, `IEEEtran.cls`, `IEEEtran_test.bst` and `ref.bib` from `assets/latex-templates/ieee-journal`. Respect existing files and author templates, including an existing `<paper-root>/template/`. Resolve ambiguous candidates with the author. An official venue template takes precedence. Use the bundled IEEE layout as a working draft until venue requirements are verified.

Write directly in the returned LaTeX master or its existing included files. Preserve the `% <paper-plugin:...>` boundary comments. Never generate parallel Markdown drafts, chapter copies or a second master. For a scoped edit, keep plans in memory, change only requested content and check it. No lock, `paper_input.md` or full pipeline is needed. Read-only advice, reviews, inventories and previews do not trigger initialization.

For a general request to begin writing, complete the **opening batch** together in three tasks. Write title and abstract, then introduction, then related work. Include only verified claims and citations. Omit pending results or mark the gap in a short LaTeX comment. Draft Method separately using its reviewed figure map. Then write experiments, discussion as appropriate and conclusion. Recheck the opening against the final results. Stop at the requested scope. Continue through the remaining passes for a full paper.

## Core Rule

Use `song-paper` as the primary writer and editorial authority. Preserve the author's terminology, argument and preferred structure. Specialists help with explicit subtasks. They must not introduce new headings, claims, abbreviations or figure quotas independently.

For a full paper, [paper-orchestrator](../paper-orchestrator/SKILL.md) controls stage order and readiness. [paper-intake](../paper-intake/SKILL.md) reads the project, Markdown and experimental outputs, asks the author for missing facts, and prepares `paper_input.md` 2.0. Locked facts and confirmed decisions constrain all writing. A direct request to this skill enters the same workflow when needed. When already called by the orchestrator, complete only the assigned step and return control.

Always preserve full-paper consistency:

- Keep terminology, abbreviations, notation, dataset names, method names, figure/table labels, and claims consistent across the whole manuscript.
- Make theory, related work, method design, experiments, and conclusions strongly connected. Do not let the literature review describe one problem while the method and experiments validate another.
- Use a top-down "general-to-specific" structure for every major section and subsection unless the user explicitly asks for a different structure.
- Do not use fallback logic in generated project code or helper code.
- Prefer the user's explicit project directory, file names, figure names, and existing LaTeX structure over newly invented organization.

## Workflow

1. Read supplied Markdown, run records and project files in scope. Inspect existing manuscript, bibliography, figures and plotting sources when present.
2. Clarify manuscript context only when required: target venue, paper type, core contribution, dataset, method modules, comparison methods, and available experimental details.
3. Build or audit the global logical chain: problem gap -> literature limitations -> proposed method -> experimental design -> result interpretation -> conclusion.
4. Use the section rules in `references/section-framework.md` to plan or write the manuscript.
5. Use `references/tool-dispatch.md` to decide which specialist skill or tool handles each subtask.
6. For a new Method section or system diagram, use [method-system-figure](../method-system-figure/SKILL.md) to draw and review the evidence-based overview before drafting Method prose. Write the prose using the [shared Method workflow](references/section-framework.md#method).
7. Use [experiment-and-figure-rules.md](references/experiment-and-figure-rules.md) for Section IV ordering, comparison design, result writing, and reproducible MATLAB and LaTeX artifacts.
8. Verify references using [the citation rules](references/citation-rules.md). Use `nature-citation` only for explicitly requested Nature/CNS restrictions.

9. Use the scripts in `scripts/` when initializing a paper project or auditing consistency.

## Internal checks

Keep these checks in memory for local edits. In formal production reuse the structured controller records. Do not save outline or manuscript Markdown files.

- A section-by-section outline whose headings match the method pipeline and experiment logic.
- A terminology ledger covering full names, abbreviations, notation, and first-use requirements.
- A figure/table plan that states which results use LaTeX tables and which use Matlab-generated figures.
- A citation plan with target count, recency, venue quality, and Google Scholar verification status.
- A consistency audit before finalizing a manuscript section.
- A project asset map when a working directory is provided: main `.tex`, included section files, `ref.bib`, figure folders, original figure folders, and Matlab code folder.

## Conflict Resolution with Other Skills

Apply the following division of writing responsibilities within the evidence and workflow rules above.

- Use `nature-writing` for Nature-style title, abstract, introduction, related work, method prose, experiment prose, discussion, conclusion, and broad manuscript argument.
- Use `scientific-writing` for general scientific clarity, IMRAD discipline conventions, reporting-guideline awareness, and paragraph-level scientific expression.
- Do not inherit `scientific-writing` requirements that conflict with this skill, especially mandatory graphical abstracts, mandatory AI-generated figures, or figure-count quotas.
- Follow the venue-specific source policy. Verify each reference against the claim it supports.
- Use `method-system-figure` for the structure, source, and editorial review of Method figures.
- Use MATLAB for experimental figures and retain each generating source, including for scene and qualitative comparison plates.
- Use LaTeX directly for result tables.

For detailed dispatch rules, read `references/tool-dispatch.md`.

## Citation Rules

Read `references/citation-rules.md` before adding or changing references.

Hard constraints:

- Keep references in BibTeX format in the LaTeX project file `ref.bib`.
- Target 30-38 references for a full paper unless the user gives a venue-specific limit.
- Prefer papers from the most recent 5 years.
- Use older papers only for classic/foundational work.
- Prefer SCI Q1/Q2 journals, Nature/Science/Cell family papers, IEEE/ACM top journals, or recognized top conferences.
- Verify each candidate reference in Google Scholar with the browser before treating it as real. If Google Scholar is unavailable, use at least one legitimate metadata/publisher source and record the verification source and date in the citation ledger before adding the BibTeX entry.

## Figures, Tables, and Code

Read `references/experiment-and-figure-rules.md` before designing experiments or result visualizations.

Hard constraints:

- Generate experimental figures from verified inputs with MATLAB. Keep a same-basename `.m` entry point under `matlabcode` or the project's existing MATLAB folder.
- Tables should be generated directly in LaTeX.
- Use varied result expressions according to experimental purpose; do not overuse one chart type.
- Keep editable TikZ or Visio sources for formal Method figures. Use `method-system-figure` to decide whether one overview is sufficient or a detail figure is needed and to align the diagram with Method headings.
- When experiments are incomplete, write only an explicitly watermarked Demo structure. Use `TBD: EXP-*` placeholders without numeric values; do not estimate trends, uncertainty, significance, table cells, or figure coordinates from an expected result.

## Reference Style Basis

The user's prior papers show a preferred IEEE-style logic:

- Abstract: background/problem -> gap -> proposed method -> core technical design -> key quantitative results -> dataset/resource statement when applicable.
- Introduction: application background -> limitations of traditional methods -> wireless sensing/deep learning motivation -> unsolved challenges -> proposed framework -> contributions -> paper organization.
- Method: draw the system overview first, then map panel titles to subsections and numbered module titles to subheadings.
- Experiments: establish setup, dataset and metrics, then present the comparisons in the order needed to support the claims. Within each study, give the protocol, the result, and a grounded interpretation.

For detailed style notes, read `references/style-basis-from-user-papers.md`.

## Scripts

- `scripts/init_song_paper_project.py <latex_project_dir>` prepares the same LaTeX project and adds the optional `matlabcode` and `figures` folders.
- `scripts/check_abbreviations.py <tex-or-md-file> [more files...]` checks likely abbreviation first-use issues.
- `scripts/check_matlab_figures.py <latex_project_dir> --figure figures/result.pdf` checks a same-basename MATLAB source. Repeat `--figure` for experimental exports when the figure directory also contains Method diagrams.

Run these scripts as audits; use their output to guide revisions.
