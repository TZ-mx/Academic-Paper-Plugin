---
name: paper-orchestrator
description: Coordinate the complete Academic Paper Plugin lifecycle from paper_input.md 2.0 and experiment-readiness review through safe Demo drafting, real-result replacement, verified literature, LaTeX, independent review, and final delivery.
---

# Paper Orchestrator

Control when each paper stage may run. Delegate domain writing to `song-paper`; do not invent
independent manuscript rules.

## Required reference

Read [references/stage-contracts.md](references/stage-contracts.md) before starting, resuming, or
advancing a paper lifecycle.

## Start gate

1. Locate the paper root.
2. Resolve this plugin's root from the current `SKILL.md` location, then run the controller by its
   absolute path. Do not resolve `../../scripts` from the paper project's working directory.

```powershell
python "<resolved-plugin-root>/scripts/paper_plugin.py" doctor <paper-root> --stage planning
python "<resolved-plugin-root>/scripts/paper_plugin.py" validate <paper-root> --profile draft
python "<resolved-plugin-root>/scripts/paper_plugin.py" status <paper-root>
```

3. Confirm that `paper_input.md` has `input_status: "locked"` and its canonical hash matches
   `locked_hash`.
4. If the file is missing or unlocked, call `paper-intake`.
5. Before readiness, confirm scope eligibility: the project must be an empirical, computational,
   simulation, systems, hardware, or hybrid STEM study with reproducible validation. Stop as
   unsupported for humanities, essays, commentary, pure reviews, or theory without validation.
6. If readiness review or its author decisions are missing, call `experiment-readiness-review`.
7. If a command reports a hard gate, stop the affected stage and return the exact missing list.

Never use chat history as the run-state source.

## LaTeX template gate

Use `assets/latex-templates/ieee-journal` as the bundled source only for an IEEE target venue.
The working template must be the complete directory at `<paper-root>/template/`, with
`<paper-root>/template/main.tex` as its entry point.

If an IEEE project has no template directory, call `paper-intake` to copy the complete bundled
directory. Never overwrite an existing author template silently. For any non-IEEE venue, the
author must replace the complete template directory with the venue's official package before
LaTeX drafting or compilation can pass. Do not search for, approximate, or synthesize a venue
template.

Treat the bundled LaTeX `NON-SUBMISSION PLACEHOLDER` as instructional content. Replace the complete
figure environment before final review and never treat it as a result artifact.

## Controller priority

Apply rules in this order:

1. `paper_input.md` facts, unknowns, prohibited inference, and locked hash;
2. `paper-orchestrator` stage and gate rules;
3. `song-paper` structure, argument, terminology, figure, table, and citation rules;
4. specialist Skills for their assigned subtask.

Use bundled specialists:

- `experiment-readiness-review` for contribution-to-experiment coverage and author-confirmed
  supplement experiments;
- [method-system-figure](../method-system-figure/SKILL.md) for the code-grounded overview and
  optional detail figure that determine the Method headings;
- `nature-writing` for section argument and drafting;
- `nature-citation` only when the author explicitly selects Nature/CNS source restrictions;
  otherwise use domain- and venue-appropriate publisher/DOI sources and write the same citation
  ledger contract;
- `nature-polishing` for final academic language and LaTeX layout refinement;
- `nature-figure` for scientific visual evidence planning within the MATLAB output requirement;
- `nature-reviewer` as one reviewer perspective;
- `paper-auditor` as the final independent evidence and artifact gate.

## Fixed execution order

Do not draft in reading order. Execute:

```text
evidence_ledger
→ citation_verification
→ claim_ledger
→ terminology_ledger
→ story
→ section_contracts
→ figure_plan
→ method
→ experiments
→ discussion
→ related_work
→ introduction
→ abstract
→ title
→ conclusion
→ compliance
→ assembly
→ polish
→ latex_compile
→ independent_review
→ correction
→ final_review
→ delivery
```

Before a stage, read its contract and current upstream artifacts. After it passes, record:

```powershell
python "<resolved-plugin-root>/scripts/paper_plugin.py" advance <paper-root> --stage <stage-id>
```

Never mark a stage passed before its output exists and its gate has been checked.

## Evidence and writing

- Build evidence and claim ledgers before choosing contributions.
- Draw and review the Method figures from verified method modules, dimensions, code paths, or
  author-approved procedures. Then draft Method in the panel and module order.
- Write Experiments from registered experiments and raw evidence in protocol, result, and
  interpretation order. Follow [the Section IV rules](../song-paper/references/experiment-and-figure-rules.md).
- Search Related Work only after the actual method and results are stable.
- Write Introduction after the gap, contribution, and evidence chain is stable.
- Write Abstract, Title, and Conclusion last.
- Keep every quantitative statement traceable to `CLM-*`, `EXP-*`, and `MET-*`.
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

Use `CSEED-*` only as search seeds. For each candidate:

1. search by exact title, DOI, or claim-focused query;
2. verify title, authors, year, venue, pages, and DOI through a publisher, DOI resolver, or
   legitimate academic metadata source;
3. read enough of the paper to determine support strength;
4. associate the citation with a specific `CLM-*`;
5. record verification URL and date;
6. only then add it to `ref.bib`.

Do not cite a paper merely because its title sounds relevant.

## Figures and tables

Use `method-system-figure` during `figure_plan` to trace the data flow, choose one overview or an
overview plus a detail figure, and record the panel and module names. Use the current project's
editable backend or the author's choice. Before drawing, run `doctor <paper-root> --stage method --method-backend tikz`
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

Deliver:

- `paper_input.md`;
- LaTeX source and `ref.bib`;
- final PDF and compilation log;
- MATLAB source for every experimental figure;
- editable TikZ or Visio sources and exported Method figures;
- ledgers and artifact manifest;
- final independent audit report.

Do not claim completion when any hard gate remains.
