# Paper lifecycle stage contracts

## Contents

1. Common contract
2. Evidence stages
3. Planning stages
4. Writing stages
5. Verification and delivery stages

## Common contract

Every stage has:

- exact upstream artifacts;
- one primary output;
- a deterministic or reviewer gate;
- a run-state entry;
- a rule for invalidation after input changes.

Do not advance a stage merely because prose was produced.

`run_state.json` stores `profile` and per-component input hashes. A result-only update invalidates
experiment-dependent stages but preserves an unchanged Method stage. Any input change still makes
the lock stale and requires explicit revalidation and relocking before advancement.

The deterministic controller requires these canonical outputs:

| Stage | Canonical output |
| --- | --- |
| `evidence_ledger` | `.paper-plugin/evidence_ledger.jsonl` |
| `claim_ledger` | `.paper-plugin/claim_ledger.jsonl` |
| `story` | `.paper-plugin/story.md` |
| `figure_plan` | `.paper-plugin/figure_plan.md`, `.paper-plugin/artifact_manifest.json` |
| `method` | `.paper-plugin/sections/method.tex` |
| `experiments` | `.paper-plugin/sections/experiments.tex` |
| `related_work` | `.paper-plugin/sections/related_work.tex` |
| `introduction` | `.paper-plugin/sections/introduction.tex` |
| `abstract` | `.paper-plugin/sections/abstract.tex` |
| `title` | `.paper-plugin/sections/title.tex` |
| `conclusion` | `.paper-plugin/sections/conclusion.tex` |
| `polish` | `.paper-plugin/manuscript_pre_review.tex` |
| `latex_compile` | `.paper-plugin/builds/pre_review/main.pdf`, `.paper-plugin/builds/pre_review/main.log` |
| `independent_review` | `.paper-plugin/independent_review_report.md` |
| `correction` | `.paper-plugin/manuscript_corrected.tex`, `.paper-plugin/correction_report.md` |
| `final_review` | `.paper-plugin/final_audit_report.md` with result `pass`, final `main.tex`, `ref.bib`, `main.pdf`, `main.log` |
| `delivery` | `.paper-plugin/delivery_manifest.json` |

`advance` hashes all canonical outputs. If a passed output is later changed or removed, that stage
becomes `stale` and every downstream stage returns to `pending`.

## Evidence stages

### evidence_ledger

Input: locked `paper_input.md` and registered raw files.

Output: `.paper-plugin/evidence_ledger.jsonl`.

Each row records evidence ID, source path or verified URL, hash, experiment, metric, value, unit,
scope, status, and verification time.

Gate: every `verified` experiment has readable evidence and no unresolved conflict.

### claim_ledger

Input: input claims and evidence ledger.

Output: `.paper-plugin/claim_ledger.jsonl`.

Gate: every formal claim has evidence, scope, allowed sections, and prohibited extensions.

## Planning stages

### story

Output: a problem-gap-method-evidence-conclusion chain and final contribution candidates.

Gate: no contribution exceeds its verified claims.

### figure_plan

Output: `.paper-plugin/artifact_manifest.json` and figure/table plan.

Assign:

- method diagrams to editable Visio;
- numeric experiment figures to MATLAB;
- result tables to LaTeX;
- composition reference to the selected image, Mermaid, or user-reference mode.

Gate: each planned artifact has source, destination, evidence links, and review method.

Every `artifacts` entry in `artifact_manifest.json` must contain:

- `artifact_id`;
- `kind`, including `method_diagram`, `numeric_figure`, or `latex_table`;
- `source_path`;
- `source_sha256`;
- `export_paths`;
- `latex_path`;
- evidence and claim IDs;
- generating tool and version.

A `method_diagram` source must be `.vsdx`. A `numeric_figure` source must be a MATLAB `.m` file.

## Writing stages

### method

Input: story, method registry, terminology, formulas, and figure plan.

Gate: every module has purpose, input/output, implementation basis, and validation link.

### experiments

Input: evidence and claim ledgers.

Gate: no unverified status or undocumented value enters prose, table, or figure.

In Demo mode, incomplete experiments may appear only as `TBD: EXP-*` structure placeholders. No
numeric cell, plotted point, error bar, significance mark, or quantitative conclusion may be
invented.

### related_work

Input: actual method and results.

Gate: each citation is verified and supports a specific sentence.

### introduction

Input: final gap, contribution set, and verified evidence.

Gate: contributions match Method and Experiments.

### abstract, title, conclusion

Input: completed body and final results.

Gate: every quantitative abstract statement maps to a verified claim.

### polish

Input: complete manuscript.

Gate: language editing introduces no new fact, number, citation, or scope.

## Verification and delivery stages

### latex_compile

Output: PDF and retained log.

Gate: no compile error, missing figure, missing BibTeX entry, or undefined reference.

### independent_review

Output: `.paper-plugin/independent_review_report.md`.

Gate: findings are recorded before correction.

### correction

Input: reviewer and deterministic audit findings.

Gate: every changed claim and artifact is revalidated.

### final_review

Output: new audit report after correction.

Canonical output: `.paper-plugin/final_audit_report.md`.

Gate: zero hard blocker.

### delivery

Output:

- sources;
- PDF;
- `ref.bib`;
- raw-to-figure mappings;
- MATLAB scripts;
- VSDX and exports;
- ledgers;
- manifests;
- final audit.

Gate: artifact manifest contains every delivered file and content hash.
