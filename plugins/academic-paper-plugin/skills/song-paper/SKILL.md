---
name: song-paper
description: Personal manuscript framework and dispatcher for Mingxin Song's academic paper writing. Use when the user asks to plan, write, polish, revise, audit, or organize a journal/conference manuscript, LaTeX paper project, working directory with .tex/.bib/figures/source files, abstract, introduction, related work, method, experiment, limitation, conclusion, references, framework diagrams, tables, Matlab result figures, or manuscript consistency according to the user's own paper style. This skill has priority over other writing, citation, figure, and Nature-style skills when its rules conflict with them, and should orchestrate nature-writing, scientific-writing, nature-citation, nature-figure, Mermaid, Matlab, LaTeX, and browser-based reference verification through Google Scholar or legitimate metadata/publisher sources as needed.
---

# Song Paper

## Core Rule

Use this skill as the top-level controller for the user's papers. If this skill conflicts with another skill, follow `song-paper` first, then call the other skill only for the subtask it is best at.

The user usually provides a working directory containing all LaTeX source files, `.tex` files, `.bib` files, original figures, generated figures, and figure-generation source code. Treat that directory as the single source of truth for the paper project. Do not scatter manuscript assets outside it.

When running inside Academic Paper Plugin, treat `paper_input.md` 2.0 as the only upstream fact protocol. Let `paper-intake` standardize it, `experiment-readiness-review` assess the minimum and recommended experiments, `paper-orchestrator` control lifecycle stages, and `paper-auditor` perform the independent gates. Do not bypass their state, user-decision, or evidence rules.

Always preserve full-paper consistency:

- Keep terminology, abbreviations, notation, dataset names, method names, figure/table labels, and claims consistent across the whole manuscript.
- Make theory, related work, method design, experiments, and conclusions strongly connected. Do not let the literature review describe one problem while the method and experiments validate another.
- Use a top-down "general-to-specific" structure for every major section and subsection unless the user explicitly asks for a different structure.
- Do not use fallback logic in generated project code or helper code.
- Prefer the user's explicit project directory, file names, figure names, and existing LaTeX structure over newly invented organization.

## Workflow

1. Identify the paper working directory first. Read the relevant `.tex`, `.bib`, figure folders, and Matlab source folders before editing or auditing.
2. Clarify manuscript context only when required: target venue, paper type, core contribution, dataset, method modules, comparison methods, and available experimental details.
3. Build or audit the global logical chain: problem gap -> literature limitations -> proposed method -> experimental design -> result interpretation -> conclusion.
4. Use the section rules in `references/section-framework.md` to plan or write the manuscript.
5. Use `references/tool-dispatch.md` to decide which specialist skill or tool handles each subtask.
6. For a new Method section or system diagram, use [method-system-figure](../method-system-figure/SKILL.md) to draw and review the evidence-based overview before drafting Method prose. Use `nature-writing` or `scientific-writing` for the prose within the resulting structure.
7. Use [experiment-and-figure-rules.md](references/experiment-and-figure-rules.md) for Section IV ordering, comparison design, result writing, and reproducible MATLAB and LaTeX artifacts.
8. Use `nature-citation` for citation discovery, then verify candidate references through Google Scholar at `https://scholar.google.com.hk/?hl=zh-CN` with a browser tool before adding them to `ref.bib`. If Google Scholar blocks automated access, verify through legitimate metadata or publisher sources such as DOI landing pages, IEEE Xplore, ACM Digital Library, Springer, Elsevier, Crossref, DBLP, Semantic Scholar, arXiv, PubMed, or the official conference/journal page.
9. Use the scripts in `scripts/` when initializing a paper project or auditing consistency.

## Mandatory Outputs

When planning or drafting a paper, produce these artifacts when relevant:

- A section-by-section outline whose headings match the method pipeline and experiment logic.
- A terminology ledger covering full names, abbreviations, notation, and first-use requirements.
- A figure/table plan that states which results use LaTeX tables and which use Matlab-generated figures.
- A citation plan with target count, recency, venue quality, and Google Scholar verification status.
- A consistency audit before finalizing a manuscript section.
- A project asset map when a working directory is provided: main `.tex`, included section files, `ref.bib`, figure folders, original figure folders, and Matlab code folder.

## Conflict Resolution with Other Skills

`song-paper` is the controlling skill. Other skills are assistants.

- Use `nature-writing` for Nature-style title, abstract, introduction, related work, method prose, experiment prose, discussion, conclusion, and broad manuscript argument.
- Use `scientific-writing` for general scientific clarity, IMRAD discipline conventions, reporting-guideline awareness, and paragraph-level scientific expression.
- Do not inherit `scientific-writing` requirements that conflict with this skill, especially mandatory graphical abstracts, mandatory AI-generated figures, or figure-count quotas.
- Use `nature-citation` for citation discovery and claim-to-reference matching, but enforce `song-paper` reference count, recency, quality, Google Scholar verification, and `ref.bib` rules.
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
- Verify each candidate reference in Google Scholar with the browser before treating it as real. If Google Scholar is unavailable, use at least one legitimate metadata/publisher source and record that fallback verification mentally before adding the BibTeX entry.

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

- `scripts/init_song_paper_project.py <latex_project_dir>` creates `ref.bib`, `matlabcode`, and `figures` if they do not exist.
- `scripts/check_abbreviations.py <tex-or-md-file> [more files...]` checks likely abbreviation first-use issues.
- `scripts/check_matlab_figures.py <latex_project_dir> --figure figures/result.pdf` checks a same-basename MATLAB source. Repeat `--figure` for experimental exports when the figure directory also contains Method diagrams.

Run these scripts as audits; use their output to guide revisions.
