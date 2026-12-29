# Tool and Skill Dispatch

The orchestrator sets scope, study order and evidence readiness. Song Paper controls the manuscript argument and voice. Specialists resolve specific details. Keep a single LaTeX source and one editing pass for each requested change.

## Writing Tasks

For files, use the [project entry rules](../SKILL.md#first-action-for-manuscript-writing) once. Select the smallest appropriate route.

| Reader or author need | Responsibility |
| --- | --- |
| Which evidence can support the paper? | [Orchestrator](../../paper-orchestrator/SKILL.md) with intake and experiment readiness. Plan the studies before committing to claims. |
| Title, abstract, introduction, related work, conclusion | Song Paper uses the [author's section framework](section-framework.md). Consult Nature Writing when narrative structure needs work and Scientific Writing for a reporting convention. |
| Method or system diagram | [Method System Figure](../../method-system-figure/SKILL.md) and Song Paper use one [module map](section-framework.md#method). |
| Experiment design versus experiment prose | Orchestrator selects the comparisons. Song Paper explains protocol, outcome and interpretation under the [experiment rules](experiment-and-figure-rules.md). |
| Translation, substantial English polish or dense passages | [Nature Polishing](../../nature-polishing/SKILL.md) assists with grammar, precision and flow. The integrated English check below finishes that edit. |
| Defensive wording, excessive hedging, scope or overclaim audit | [Academic English Editing](../../academic-anti-defensive-writing/SKILL.md) inspects the passage in place or returns findings for an audit-only request. |
| Final technical consistency | Song Paper reconciles claims and terms. Independent evidence audit stays with Paper Auditor when requested or in formal production. |

For every English passage apply the [English check](../../academic-anti-defensive-writing/SKILL.md) once after substantive wording changes. If the caller already did it, use that result. Skip it for unchanged text, figure-only, bibliography-only, layout-only and purely Chinese output. Do not launch another writing workflow from a specialist.

## Figure and Visualization Tasks

- For a requested static preview, deliver the preview only. For formal diagrams, use `method-system-figure` and the appropriate editable backend. Compile TikZ in the paper project or use the separately installed Visio workflow when Visio is selected.
- Experimental figures: generate with MATLAB and retain the `.m` entry points and asset mappings. Run MATLAB to verify final exports, including scene and qualitative plates.
- Result tables: generate LaTeX tables directly.

## Citation Tasks

- For citation discovery and claim support, apply [the citation rules](citation-rules.md).
- Citation verification: use browser automation to visit Google Scholar at `https://scholar.google.com.hk/?hl=zh-CN`. If Google Scholar blocks access, verify through legitimate DOI, publisher, Crossref, DBLP, Semantic Scholar, arXiv, PubMed, or official venue pages instead.
- Bibliography writing: update the working directory's `ref.bib`.
- Use the verified venue limits and the author’s [citation preferences](citation-rules.md). Add sources for a claim, never to fill a quota.

## LaTeX Project Tasks

When the user gives a working directory:

1. Locate the main `.tex` file and included section files.
2. Locate `ref.bib` or create it only when absent and the task requires references.
3. Locate figure folders and original figure assets.
4. Locate or create `matlabcode` only for a requested experimental figure.
5. Keep all generated or edited paper assets inside the working directory.
6. Before broad edits, identify the minimal files required by the current task.

## Conflict Rules

- A verified venue format takes precedence over a default structure. Reuse the original section numbering and author voice for a scoped edit. Keep necessary scientific qualifications even when an expression appears on a style checklist.
- When a specialist proposes new evidence, a wider claim, new headings or a different metric, give the verified issue to the orchestrator. Limit a language edit to wording. Keep optional style audits internal unless explicitly requested.

- If `scientific-writing` asks for mandatory graphical abstracts or mandatory AI-generated figures, ignore those requirements unless the user explicitly requests them.
- If `nature-writing` suggests a structure that conflicts with the user's requested section order, keep the user's `song-paper` structure.
- If any skill suggests citations that are older, low quality, unverifiable, or excessive in number, filter them using `citation-rules.md`.
- If any plotting skill suggests Python/R/AI-generated result figures, translate the final result-plot plan into Matlab code.
