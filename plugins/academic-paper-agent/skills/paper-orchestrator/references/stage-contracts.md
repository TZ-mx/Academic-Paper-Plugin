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

The deterministic controller requires these canonical outputs:

| Stage | Canonical output |
| --- | --- |
| `evidence_ledger` | `.paper-agent/evidence_ledger.jsonl` |
| `claim_ledger` | `.paper-agent/claim_ledger.jsonl` |
| `story` | `.paper-agent/story.md` |
| `figure_plan` | `.paper-agent/figure_plan.md`, `.paper-agent/artifact_manifest.json` |
| `method` | `.paper-agent/sections/method.tex` |
| `experiments` | `.paper-agent/sections/experiments.tex` |
| `related_work` | `.paper-agent/sections/related_work.tex` |
| `introduction` | `.paper-agent/sections/introduction.tex` |
| `abstract` | `.paper-agent/sections/abstract.tex` |
| `title` | `.paper-agent/sections/title.tex` |
| `conclusion` | `.paper-agent/sections/conclusion.tex` |
| `polish` | `.paper-agent/manuscript_pre_review.tex` |
| `latex_compile` | `.paper-agent/builds/pre_review/main.pdf`, `.paper-agent/builds/pre_review/main.log` |
| `independent_review` | `.paper-agent/independent_review_report.md` |
| `correction` | `.paper-agent/manuscript_corrected.tex`, `.paper-agent/correction_report.md` |
| `final_review` | `.paper-agent/final_audit_report.md` with result `pass`, final `main.tex`, `ref.bib`, `main.pdf`, `main.log` |
| `delivery` | `.paper-agent/delivery_manifest.json` |

`advance` hashes all canonical outputs. If a passed output is later changed or removed, that stage
becomes `stale` and every downstream stage returns to `pending`.

## Evidence stages

### evidence_ledger

Input: locked `paper_input.md` and registered raw files.

Output: `.paper-agent/evidence_ledger.jsonl`.

Each row records evidence ID, source path or verified URL, hash, experiment, metric, value, unit,
scope, status, and verification time.

Gate: every `verified` experiment has readable evidence and no unresolved conflict.

### claim_ledger

Input: input claims and evidence ledger.

Output: `.paper-agent/claim_ledger.jsonl`.

Gate: every formal claim has evidence, scope, allowed sections, and prohibited extensions.

## Planning stages

### story

Output: a problem-gap-method-evidence-conclusion chain and final contribution candidates.

Gate: no contribution exceeds its verified claims.

### figure_plan

Output: `.paper-agent/artifact_manifest.json` and figure/table plan.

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

Output: `.paper-agent/independent_review_report.md`.

Gate: findings are recorded before correction.

### correction

Input: reviewer and deterministic audit findings.

Gate: every changed claim and artifact is revalidated.

### final_review

Output: new audit report after correction.

Canonical output: `.paper-agent/final_audit_report.md`.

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
