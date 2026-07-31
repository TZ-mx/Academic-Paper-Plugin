---
name: paper-orchestrator
description: Coordinate the complete evidence-gated academic paper lifecycle from a locked paper_input.md through ledgers, story, figures, section writing, verified literature, LaTeX compilation, independent review, correction, and final delivery. Use when the user asks to automatically write a full paper, continue or resume a long paper task, generate a LaTeX manuscript from experiments, or run the Academic Paper Agent end to end.
---

# Paper Orchestrator

Control when each paper stage may run. Delegate domain writing to `song-paper`; do not invent
independent manuscript rules.

## Required reference

Read [references/stage-contracts.md](references/stage-contracts.md) before starting, resuming, or
advancing a paper lifecycle.

## Start gate

1. Locate the paper root.
2. Run:

```powershell
python ../../scripts/paper_plugin.py doctor <paper-root>
python ../../scripts/paper_plugin.py validate <paper-root>
python ../../scripts/paper_plugin.py status <paper-root>
```

3. Confirm that `paper_input.md` has `input_status: "locked"` and its canonical hash matches
   `locked_hash`.
4. If the file is missing or unlocked, call `paper-intake`.
5. If a command reports a hard gate, stop the affected stage and return the exact missing list.

Never use chat history as the run-state source.

## Controller priority

Apply rules in this order:

1. `paper_input.md` facts, unknowns, prohibited inference, and locked hash;
2. `paper-orchestrator` stage and gate rules;
3. `song-paper` structure, argument, terminology, figure, table, and citation rules;
4. specialist Skills for their assigned subtask.

Use bundled specialists:

- `nature-writing` for section argument and drafting;
- `scientific-writing` for scientific clarity and reporting discipline;
- `nature-citation` for claim-targeted candidate discovery;
- `nature-polishing` for final academic language and LaTeX layout refinement;
- `nature-figure` only for scientific visual evidence planning that does not conflict with the
  MATLAB and Visio boundaries;
- `nature-reviewer` as one reviewer perspective;
- `paper-auditor` as the final independent evidence and artifact gate.

## Fixed execution order

Do not draft in reading order. Execute:

```text
evidence_ledger
→ claim_ledger
→ story
→ figure_plan
→ method
→ experiments
→ related_work
→ introduction
→ abstract
→ title
→ conclusion
→ polish
→ latex_compile
→ independent_review
→ correction
→ final_review
→ delivery
```

Before a stage, read its contract and current upstream artifacts. After it passes, record:

```powershell
python ../../scripts/paper_plugin.py advance <paper-root> --stage <stage-id>
```

Never mark a stage passed before its output exists and its gate has been checked.

## Evidence and writing

- Build evidence and claim ledgers before choosing contributions.
- Write Method from verified method modules, dimensions, code paths, and formula basis.
- Write Experiments from registered experiments and raw evidence.
- Search Related Work only after the actual method and results are stable.
- Write Introduction after the gap, contribution, and evidence chain is stable.
- Write Abstract, Title, and Conclusion last.
- Keep every quantitative statement traceable to `CLM-*`, `EXP-*`, and `MET-*`.
- Keep terminology, symbols, dataset names, method names, labels, and units consistent.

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

## Figure mode resolution

Resolve method-figure reference mode once before drawing:

- use an available host image-generation model only when that capability exists;
- use Mermaid when the host has no image-generation model and Mermaid was selected;
- use a user-provided reference when that mode was selected.

Do not switch mode silently after execution failure.

The final editable method figure must be produced by the separately installed
Visio Scientific Illustrator plugin:

```text
semantic specification
→ composition reference
→ Visio Designer
→ Visio Drawer
→ Visio Reviewer
→ Visio Corrector
→ VSDX
→ PDF/SVG/PNG
→ LaTeX
```

Record every VSDX-to-export-to-LaTeX mapping in `artifact_manifest.json`.

Experimental numeric figures must come from MATLAB source. Result tables must be LaTeX. Image
generation and Mermaid must never fabricate experimental values.

## Review loop

1. Compile LaTeX and retain the log.
2. Run `paper-auditor`.
3. Obtain independent reviewer findings.
4. Correct only identified issues.
5. Recompile and rerun all relevant audits.
6. Mark `final_review` passed only when no hard blocking issue remains.

## Resume behavior

Read `.paper-agent/run_state.json`. Reuse a passed stage only when its recorded inputs and the locked
input hash are unchanged. When input changes, require revalidation and relocking before continuing.

## Completion

Deliver:

- `paper_input.md`;
- LaTeX source and `ref.bib`;
- final PDF and compilation log;
- MATLAB source for every numeric result figure;
- VSDX and exported method figures;
- ledgers and artifact manifest;
- final independent audit report.

Do not claim completion when any hard gate remains.
