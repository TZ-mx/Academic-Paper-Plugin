# Tool and Skill Dispatch

Use `song-paper` as the dispatcher. Specialist skills and tools should be called only for their subtask, while this skill controls structure, priority, naming, and consistency.

## Writing Tasks

Before writing, use the selected LaTeX project as described in [the entry rules](../SKILL.md#first-action-for-manuscript-writing). Use the following specialists for advice in the same source. Keep the opening together, Method separate, then experiments and conclusion. No specialist creates a separate manuscript or Markdown draft.

- Title, abstract, introduction: call `nature-writing`; enforce the user's abstract/introduction chain from `section-framework.md`.
- Related work: call `nature-writing` or `scientific-writing`; enforce the user's taxonomy-first related-work structure and final gap paragraph.
- Before drafting new Method prose, use [method-system-figure](../../method-system-figure/SKILL.md) to draw and review the overview and decide whether a detail figure is needed. Return the reviewed mapping to `song-paper` for prose and captions. Use the [Method workflow](section-framework.md#method) once per revision.
- Experiment prose: call `nature-writing` or `scientific-writing` with the protocol, result, and interpretation sequence in [the experiment rules](experiment-and-figure-rules.md).
- Limitations and conclusion: call `nature-writing` or `scientific-writing`; avoid new unvalidated claims.
- Polishing or Chinese-to-English academic rewriting: call `nature-polishing` when available, then audit against `song-paper` consistency rules.

## Figure and Visualization Tasks

- For a requested static preview, deliver the preview only. For formal diagrams, use `method-system-figure` and the appropriate editable backend. Compile TikZ in the paper project or use the separately installed Visio workflow when Visio is selected.
- Experimental figures: generate with MATLAB and retain the `.m` entry points and asset mappings. Run MATLAB to verify final exports, including scene and qualitative plates.
- Result tables: generate LaTeX tables directly.

## Citation Tasks

- For citation discovery and claim support, apply [the citation rules](citation-rules.md).
- Citation verification: use browser automation to visit Google Scholar at `https://scholar.google.com.hk/?hl=zh-CN`. If Google Scholar blocks access, verify through legitimate DOI, publisher, Crossref, DBLP, Semantic Scholar, arXiv, PubMed, or official venue pages instead.
- Bibliography writing: update the working directory's `ref.bib`.
- Reference count, quality, and recency are controlled by `song-paper`, not by the called citation skill.

## LaTeX Project Tasks

When the user gives a working directory:

1. Locate the main `.tex` file and included section files.
2. Locate `ref.bib` or create it only when absent and the task requires references.
3. Locate figure folders and original figure assets.
4. Locate or create `matlabcode` for Matlab plotting scripts.
5. Keep all generated or edited paper assets inside the working directory.
6. Before broad edits, identify the minimal files required by the current task.

## Conflict Rules

- If `scientific-writing` asks for mandatory graphical abstracts or mandatory AI-generated figures, ignore those requirements unless the user explicitly requests them.
- If `nature-writing` suggests a structure that conflicts with the user's requested section order, keep the user's `song-paper` structure.
- If any skill suggests citations that are older, low quality, unverifiable, or excessive in number, filter them using `citation-rules.md`.
- If any plotting skill suggests Python/R/AI-generated result figures, translate the final result-plot plan into Matlab code.
