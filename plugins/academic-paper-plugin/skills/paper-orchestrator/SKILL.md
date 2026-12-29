---
name: paper-orchestrator
description: Plan a paper and its experiments from a project, notes or results, coordinate Song Paper and specialists, and manage formal LaTeX production. Use for 论文整体规划、实验设计、参考文献规划与核验、实验结果与章节对应、开始或继续论文、全文统筹.
---

# Paper Orchestrator

Own the project scope, evidence, experiment design, stage order and handoffs. [Song Paper](../song-paper/SKILL.md) owns the argument, structure inside each section and author voice. Call specialists for a defined question only. Reuse their results without sending the task back through intake.

## Choose the route first

| Request | Action and stopping point |
| --- | --- |
| Plan a paper, design experiments or assess existing results | Read available evidence and use the [experiment planner](references/experiment-planning.md). Map each contribution to its strongest test and section. Return the requested plan or assessment. No template creation, protocol lock, manuscript edits or runs unless requested. |
| Plan, find, add or verify references | Use the [shared citation rules](../song-paper/references/citation-rules.md). Use the existing paper and library. For review or discovery return findings only. Edit references only when requested. |
| Edit or polish an existing paper, including a language-only pass across all sections | Use the existing entry and Song Paper's [dispatch rules](../song-paper/references/tool-dispatch.md). Preserve science, verify edits and stop. No new experiment review or resubmission workflow. |
| Start drafting from materials | Review the study questions, resolve material conflicts, then write the requested scope. For an open-ended start, stop after the opening batch. |
| Full production or formal submission | Apply the locked workflow below. Resolve the evidence design before confirming the input. Use the existing state for ongoing projects. |

For a mixed request, start with the shared evidence. Keep new proposals separate from results. Ask once about a missing item only when it affects the requested decision and cannot be resolved from the project. Respect a decision to close experimentation.

## First action for manuscript writing

This applies even to a first title, paragraph, abstract or single section. Resolve the destination first. Reuse a folder already supplied or the existing manuscript in scope. Otherwise ask once where to write, offering the project root as default. Use the project root when the author has no preference or a reply is unavailable. Keep the destination separate from the plugin and raw data directories.

Resolve the plugin root from this skill. Run the following before writing. Omit the path only when the working directory is the project root.

```powershell
python "<resolved-plugin-root>/scripts/paper_plugin.py" prepare "<paper-root>"
```

Read the returned entry. For an empty project this installs `main.tex`, `IEEEtran.cls`, `IEEEtran_test.bst` and `ref.bib` from `assets/latex-templates/ieee-journal`. Respect existing files and author templates, including an existing `<paper-root>/template/`. Resolve ambiguous candidates with the author. An official venue template takes precedence. Use the bundled IEEE layout as a working draft until venue requirements are verified.

Write directly in the returned LaTeX master or its existing included files. Preserve the `% <paper-plugin:...>` boundary comments. Never generate parallel Markdown drafts, chapter copies or a second master. For a scoped edit, keep plans in memory, change only requested content and check it. No lock, `paper_input.md` or full pipeline is needed. Read-only advice, reviews, inventories and previews do not trigger initialization.

For a general request to begin writing, complete the **opening batch** together in three tasks. Write title and abstract, then introduction, then related work. Include only verified claims and citations. Omit pending results or mark the gap in a short LaTeX comment. Draft Method separately using its reviewed figure map. Then write experiments, discussion as appropriate and conclusion. Recheck the opening against the final results. Stop at the requested scope. Continue through the remaining passes for a full paper.

## Required reference

Read [stage contracts](references/stage-contracts.md) before starting, resuming or advancing a formal lifecycle. Use the [experiment planner](references/experiment-planning.md) for an initial study design or a material change to a contribution, comparator, data split or evaluation protocol.

## Start or resume

1. Identify the requested scope and the supplied materials. Accept a project directory, ordinary Markdown, individual results or a combination. A user need not prepare the protocol. For uploads or pasted notes, read them directly. If no materials or project are available, ask for the folder, notes or result files in one question.
2. Resolve the plugin root from this skill's location. For local inputs, use the read-only inventory below. Inspect the relevant contents, including the active configuration and its result records. A filename alone establishes no fact.

```powershell
python "<resolved-plugin-root>/scripts/paper_plugin.py" inventory "<folder-or-file>" "<another-source>"
```

3. For a full project with new evidence, a missing protocol or an unlocked protocol, call [paper-intake](../paper-intake/SKILL.md) **before** draft validation or status. Ask focused questions about missing or contradictory facts in the user's language. State the affected claim or figure and the smallest useful file or decision. Continue independent preparation. Route unanswered questions back to intake when the author responds.
4. For a scoped preview or local edit, use only the relevant evidence and [song-paper](../song-paper/SKILL.md) rules. Do not advance formal submission status. No new approval or watermark is needed for an edit of verified material. A preview request alone never starts full production, runs a submission audit, or advances formal state.
5. For a full workflow, check eligibility and planning validation at intake. Call experiment-readiness-review for missing experiment decisions. Obtain explicit confirmation before locking. For existing projects check the lock, its canonical hash and run-state file before resuming. If the state is absent, use the documented lock procedure to initialize it with confirmation.
6. With a locked input and initialized state run the following commands. Inspect changed external paths, changed components and stage status. Reconcile changed facts through intake before continuing. If blocked, ask for the missing evidence or decision. Report tool errors separately.

```powershell
python "<resolved-plugin-root>/scripts/paper_plugin.py" doctor "<paper-root>" --stage planning
python "<resolved-plugin-root>/scripts/paper_plugin.py" validate "<paper-root>" --profile draft
python "<resolved-plugin-root>/scripts/paper_plugin.py" status "<paper-root>"
```

Use the recorded state to resume. Never reconstruct passed stages from chat history.

## Template checks

For a non-IEEE submission, use the official venue package. If migration is needed, preserve the original, transfer approved text once and recheck the layout. Remove `NON-SUBMISSION PLACEHOLDER` and every instructional example before delivery.

## Planning handoff

For each central question, agree on the tested condition, observed quantity, comparison, independent unit and strongest supportable conclusion. Connect these to the corresponding challenge, mechanism, study and artifact in the existing story and section contracts. For incomplete evidence, distinguish a missing result file from a genuine experimental gap. Use the readiness skill for formal gap decisions. For a planning request alone, give a ranked set of essential and optional comparisons with the reason and cost of each. Never use an imagined result to plan an assertion.

## Controller priority

Apply rules in this order:

1. `paper_input.md` facts, unknowns, prohibited inference, and locked hash;
2. `paper-orchestrator` stage and gate rules;
3. [song-paper](../song-paper/SKILL.md) owns the writing, terminology, heading choices and consistency review across sections.
4. [method-system-figure](../method-system-figure/SKILL.md) owns the verified diagram layout, labels and connections. Other specialists assist within their assigned task.

For Method use the [shared figure and writing workflow](../song-paper/references/section-framework.md#method). The orchestrator schedules work. It does not impose a second writing style.

## Specialist handoffs

Use [Song Paper's dispatch rules](../song-paper/references/tool-dispatch.md) for drafting, specialist language help, Method diagrams and evidence presentation. The orchestrator adds three decisions.

- Ask experiment-readiness-review to evaluate the coverage of proposed contributions and record author-confirmed supplement experiments for formal production.
- For new or changed English passages, Song Paper applies [academic-anti-defensive-writing](../academic-anti-defensive-writing/SKILL.md) once after the wording is settled. A language check changes neither the protocol nor the stage sequence.
- Route a requested panel to nature-reviewer using the specified number and venue. Use paper-auditor for final independent verification. Keep private review findings separate from reader-facing text.

## Fixed execution order

The full locked workflow follows this order. Scoped writing uses only `prepare` and the requested edits.

```text
evidence_ledger → citation_verification → claim_ledger → terminology_ledger
→ story → section_contracts
→ title → abstract → introduction → related_work
→ figure_plan → method
→ experiments → discussion → conclusion
→ compliance → assembly → polish → latex_compile
→ independent_review → correction → final_review → delivery
```

Use `advance "<paper-root>" --stage opening` once for the four opening fields, or confirm them individually in order. The controller checks existing content.

Before a stage, read its contract and current upstream artifacts. After it passes, record:

```powershell
python "<resolved-plugin-root>/scripts/paper_plugin.py" advance <paper-root> --stage <stage-id>
```

Never mark a stage passed before its output exists and its gate has been checked.

## Evidence and writing

- For formal production, build evidence and claim ledgers before choosing contributions. For a scoped edit, use the relevant evidence in memory.
- Draw and review the Method figures from verified method modules, dimensions, code paths, or
  author-approved procedures. Then draft Method in the panel and module order.
- Write Experiments from registered experiments and raw evidence in protocol, result, and
  interpretation order. Follow [the Section IV rules](../song-paper/references/experiment-and-figure-rules.md).
- Verify each source in Related Work. Write the opening in the template and recheck it after experiments. Keep the conclusion within the verified results.
- Keep quantitative statements traceable to the original results. In formal production retain the corresponding claim, experiment and metric IDs.
- Keep terminology, symbols, dataset names, method names, labels, and units consistent.

## Parallel Demo mode

When the project is `draft_ready` but not `submission_ready`:

1. run `demo-init`;
2. draft complete structure and non-result prose;
3. use only `TBD: EXP-*` and explicit `DEMO_ONLY — NOT FOR SUBMISSION` markings;
4. never create numeric placeholders, mock error bars, mock significance, or plausible-looking
   tables;
5. run `audit --profile demo`.

After real results arrive, verify the selected raw files and runs, update the matching `EXP-*`,
review `changed_external_paths` and `changed_components`, then relock. Run `demo-finalize` to archive
the Demo manifest and watermark without deleting history. Regenerate only dependent stages, then
run `validate --profile submission` and `audit --profile submission`.

## Citation gate

For a full paper use [Song Paper's reference policy](../song-paper/references/citation-rules.md) from intake through delivery. Plan around 30 distinct works by default and adjust to the author's instructions, verified venue rules and coverage. Prioritize high-quality journals in the top two tiers and leading field conferences. Apply the same authenticity standard to existing entries, suggestions and new searches.

Treat each `CSEED-*` as a lead. Verify the publication, status and claim-specific support before citing. For formal production follow the [citation record contract](references/stage-contracts.md#citation_verification). Reconcile the compiled bibliography at submission. Count alone never determines readiness.

## Figures and tables

Use `method-system-figure` during `figure_plan` to trace the data flow, choose one overview or an
overview plus a detail figure, and record the panel and module names. Use the current project's
editable backend or the author's choice. For production, run `doctor <paper-root> --stage method --method-backend tikz`
for TikZ or use `--method-backend visio` for Visio, using the controller path above. Compile or
export the editable figures and review them before drafting Method. Keep the same notation and
order in the figure, captions, and subsection headings.

Plan experimental figures and tables around the comparison each study needs. Generate numeric,
scene, and qualitative figures with MATLAB and build compact tables in LaTeX. Use the selected
study order and verified results when writing the prose.

Record planned artifacts and evidence links in `artifact_plan.json`. Add source and export
hashes and the LaTeX mapping to `artifact_manifest.json` after production.

## Review loop

1. Compile LaTeX and retain the log.
2. Obtain independent reviewer findings with stable finding IDs.
3. Ask the author to approve an action map for scientific changes. Automatically apply only pure
   language and layout corrections.
4. Apply approved corrections; new experiments, changed statistics, or claim scope changes return
   to intake/readiness.
5. Recompile and rerun all relevant audits.
6. Mark `final_review` passed only when no hard blocking issue remains.

## Resume behavior

Read `.paper-plugin/run_state.json`. Reuse a passed stage only when its recorded inputs, external
file hashes, canonical outputs, and locked input hash are unchanged. Relocking preserves unaffected
passed stages and invalidates only stages whose declared components changed.

## Completion

For a scoped edit, report the entry, edited sections, checks and any missing evidence. For a complete paper deliver the following items.

- `paper_input.md`;
- LaTeX source and `ref.bib`;
- final PDF and compilation log;
- MATLAB source for every experimental figure;
- editable TikZ or Visio sources and exported Method figures;
- ledgers and artifact manifest;
- final independent audit report.

Do not claim completion when any hard gate remains.
