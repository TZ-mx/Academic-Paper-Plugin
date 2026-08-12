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
| `citation_verification` | `.paper-plugin/citation_ledger.jsonl` |
| `claim_ledger` | `.paper-plugin/claim_ledger.jsonl` |
| `terminology_ledger` | `.paper-plugin/terminology_ledger.json` |
| `story` | `.paper-plugin/story.md` |
| `section_contracts` | `.paper-plugin/section_contracts.json` |
| `figure_plan` | `.paper-plugin/figure_plan.md`, `.paper-plugin/artifact_plan.json` |
| `method` | `.paper-plugin/sections/method.tex` |
| `experiments` | `.paper-plugin/sections/experiments.tex` |
| `discussion` | `.paper-plugin/sections/discussion.tex` |
| `related_work` | `.paper-plugin/sections/related_work.tex` |
| `introduction` | `.paper-plugin/sections/introduction.tex` |
| `abstract` | `.paper-plugin/sections/abstract.tex` |
| `title` | `.paper-plugin/sections/title.tex` |
| `conclusion` | `.paper-plugin/sections/conclusion.tex` |
| `compliance` | `.paper-plugin/sections/compliance.tex` |
| `assembly` | `.paper-plugin/manuscript_assembled.tex` |
| `polish` | `.paper-plugin/manuscript_pre_review.tex` |
| `latex_compile` | `.paper-plugin/builds/pre_review/main.pdf`, `.paper-plugin/builds/pre_review/main.log` |
| `independent_review` | `.paper-plugin/independent_review_report.md` |
| `correction` | `.paper-plugin/manuscript_corrected.tex`, `.paper-plugin/correction_report.md` |
| `final_review` | `.paper-plugin/final_audit_report.md`, `.paper-plugin/final_audit_attestation.json`, final `main.tex`, `ref.bib`, `main.pdf`, `main.log` |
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

### citation_verification

Input: citation seeds and literature-dependent claims.

Output: `.paper-plugin/citation_ledger.jsonl` and verified BibTeX candidates.

Gate: every novelty, gap, comparison, and background claim has a claim-specific support grade,
verification URL, date, metadata hash, and stable citation ID before claim/story planning.

### terminology_ledger

Output: `.paper-plugin/terminology_ledger.json`. Gate: every method, dataset, metric, abbreviation,
symbol, and unit has one canonical form and no unresolved collision.

## Planning stages

### story

Output: a problem-gap-method-evidence-conclusion chain and final contribution candidates.

Gate: no contribution exceeds its verified claims.

### section_contracts

Output: `.paper-plugin/section_contracts.json`. Gate: the venue-aware section list, source objects,
allowed claim IDs, required figures/tables, Demo behavior, and completion criteria are explicit.

### figure_plan

Output: `.paper-plugin/artifact_plan.json` and figure/table plan. This planning artifact is immutable
after the stage passes; production writes a separate final `artifact_manifest.json`.

Assign:

- method diagrams to editable Visio;
- numeric experiment figures to MATLAB;
- result tables to LaTeX;
- composition reference to the selected image, Mermaid, or user-reference mode.

Gate: each planned artifact has source, destination, evidence links, and review method.

Every `artifacts` entry in `artifact_plan.json` must contain planned kind, linked evidence/claims,
source policy, target exports, and review method. Actual source/export hashes belong only to
`artifact_manifest.json` after production.

- `artifact_id`;
- `kind`, including `method_diagram`, `numeric_figure`, or `latex_table`;
- `source_path`;
- `source_sha256`;
- `export_paths`;
- `latex_path`;
- evidence and claim IDs;
- generating tool and version.

A final `method_diagram` source must be `.vsdx`. A final `numeric_figure` source must be a MATLAB
`.m` file.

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

### discussion

Input: verified results, limitations, deviations from the analysis plan, and scope constraints.

Gate: interpretation introduces no new quantitative result or unsupported generalization.

### introduction

Input: final gap, contribution set, and verified evidence.

Gate: contributions match Method and Experiments.

### abstract, title, conclusion

Input: completed body and final results.

Gate: every quantitative abstract statement maps to a verified claim.

### polish

Input: complete manuscript.

Gate: language editing introduces no new fact, number, citation, or scope.

### compliance

Output: venue-aware Data/Code Availability, ethics, conflicts of interest, author contributions,
and supplement declarations. Gate: every applicable declaration is present and every unavailable
item is explicit.

### assembly

Input: versioned section sources, official template, bibliography, and final artifact manifest.

Output: `.paper-plugin/manuscript_assembled.tex`, the single derived build input. Section files
remain canonical; correction patches them and assembly regenerates the manuscript. Do not maintain
parallel monolithic source truths.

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

Gate: delivery manifest enumerates every delivered file, kind, origin, and content hash and all
hashes match the current bytes.
