# Tool and Skill Dispatch

Use `song-paper` as the dispatcher. Specialist skills and tools should be called only for their subtask, while this skill controls structure, priority, naming, and consistency.

## Writing Tasks

- Title, abstract, introduction: call `nature-writing`; enforce the user's abstract/introduction chain from `section-framework.md`.
- Related work: call `nature-writing` or `scientific-writing`; enforce the user's taxonomy-first related-work structure and final gap paragraph.
- Method prose: call `nature-writing` or `scientific-writing`; enforce the overview-figure-first, module-by-module structure.
- Experiment prose: call `nature-writing` or `scientific-writing`; enforce the required experiment subsection pattern.
- Limitations and conclusion: call `nature-writing` or `scientific-writing`; avoid new unvalidated claims.
- Polishing or Chinese-to-English academic rewriting: call `nature-polishing` when available, then audit against `song-paper` consistency rules.

## Figure and Visualization Tasks

- Method framework diagram: draft with Mermaid first. Use Mermaid when the purpose is pipeline logic, module order, or subsection alignment.
- Method architecture details: use GPT Image, Mermaid, or a user-supplied image only as the explicitly selected composition reference; use `nature-figure` only for evidence and layout planning when useful; rebuild the final figure as editable VSDX with the separately installed Visio Scientific Illustrator plugin.
- Experimental result figures: write Matlab code in `matlabcode`; run Matlab locally when available; export final figures into the project's figure folder.
- Result tables: generate LaTeX tables directly.
- Do not use `generate-image`, `scientific-schematics`, or AI bitmap generation for experimental result plots.
- Do not insert a Mermaid or AI-generated method reference directly as the final editable source when Visio delivery is required.

## Citation Tasks

- Citation discovery and claim support: call `nature-citation`.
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
