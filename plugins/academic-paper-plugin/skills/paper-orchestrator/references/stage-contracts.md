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
| `story` | `.paper-plugin/story.json` |
| `section_contracts` | `.paper-plugin/section_contracts.json` |
| `title`, `abstract`, `introduction`, `related_work` | Corresponding ranges in `main.tex`, one optional `opening` batch |
| `figure_plan` | `.paper-plugin/artifact_plan.json` |
| `method` | `method` range in `main.tex`, separately reviewed |
| `experiments`, `discussion`, `conclusion` | Corresponding ranges in `main.tex` |
| `compliance` | Author and declarations range in `main.tex` |
| `assembly`, `polish` | `main.tex` |
| `latex_compile` | `.paper-plugin/builds/pre_review/main.pdf`, `.paper-plugin/builds/pre_review/main.log` |
| `independent_review` | `.paper-plugin/independent_review_report.md` |
| `correction` | `main.tex`, `.paper-plugin/correction_report.md` |
| `final_review` | `.paper-plugin/final_audit_report.md`, `.paper-plugin/final_audit_attestation.json`, final `main.tex`, `ref.bib`, `main.pdf`, `main.log` |
| `delivery` | `.paper-plugin/delivery_manifest.json` |

For formal work keep one pair of LaTeX comments per writing stage, for example `% <paper-plugin:title>` and `% </paper-plugin:title>`. The `compliance` pair covers the author block. Keep a checked limitations paragraph in the `discussion` range if it belongs inside Experiments. Formal tracking uses a self-contained `main.tex` with these comments and `ref.bib`. A scoped edit needs no markers or conversion. Preserve custom projects. An older workflow needs an explicit migration of its content and a fresh check before formal advancement.

The opening fields can pass together via `advance "<paper-root>" --stage opening`. A missing or unchanged example fails the batch. Each section has its own digest until assembly. Unplanned edits make the affected stage stale. During deliberate polish or correction, check status before editing, revalidate changes, then advance that stage directly to record the revised manuscript. If facts change, return to intake. Compile `main.tex` and retain the pre-review PDF and log in `.paper-plugin/builds/pre_review/`.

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

Gate: each contribution maps to a question and its supporting comparison or analysis. Apply the [experiment planner](experiment-planning.md) to identify confounds, existing evidence and essential gaps. Reuse approved decisions.

### section_contracts

Output: `.paper-plugin/section_contracts.json`. Gate: the venue-aware section list, source objects,
allowed claim IDs, required figures/tables, Demo behavior, and completion criteria are explicit.

### figure_plan

Output: `.paper-plugin/artifact_plan.json` and figure/table plan. This planning artifact is immutable
after the stage passes; production writes a separate final `artifact_manifest.json`.

Use the [shared Method workflow](../../song-paper/references/section-framework.md#method) in `artifact_plan.json`. Record the module titles, evidence, edges and prose headings there before advancing. The writer and illustrator use the same map.
Plan a readable overview, plus one detail figure when the method needs it. Select TikZ or Visio
according to the paper's sources and the author's requirements. Plan the experimental figures and
tables according to the comparisons described in the Section IV rules.

Gate: assign each planned artifact an `artifact_id`, `kind`, source policy, destination, evidence
and claim links, and review method. Use `method_diagram`, `numeric_figure`,
`qualitative_figure` (including setup or scene plates), or `latex_table`.

The final manifest maps the actual `source_path` and its hash, `export_paths` and their hashes,
`latex_path`, and the generating tool and version. Use `.tex` (TikZ) or `.vsdx` for Method
figures and a same-basename `.m` entry point for experimental figures. Keep result tables in
LaTeX and record their source and inclusion path.

## Writing stages

### title, abstract, introduction and related_work

Write title and abstract together, then the introduction and related work in the same pass. Every quantitative claim needs verified evidence. Each citation must support its sentence.

### method

Input: story, method registry, terminology, formulas, and figure plan. Render and review the
Method figure or figure pair before `song-paper` drafts the section. Preview-only requests do not advance production. Check every abbreviation, branch, prediction, target and feature tap against the shared map.

Gate: the panel titles and numbered module titles match the prose headings in order. Each
cross-stage artifact has a named source and consumer. Each module has a purpose, input and output,
implementation basis, and validation link.

### experiments

Input: evidence and claim ledgers and the Section IV rules. Present setup, dataset, and metrics
before study-specific protocol, results, and interpretation. Pair qualitative comparisons with
the quantitative study that uses the same protocol.

Gate: the text and artifacts agree on data, splits, method order, aggregation and precision. Each
experimental figure has a reproducible MATLAB source. Tables are readable at the venue's width.
Use verified values and assets.

In Demo mode, incomplete experiments may appear only as `TBD: EXP-*` structure placeholders. No
numeric cell, plotted point, error bar, significance mark, or quantitative conclusion may be
invented.

### discussion and conclusion

Work from verified results, limitations and scope. Introduce no unsupported claim or new quantitative result. Check opening claims after the conclusion.

### polish

Input: complete manuscript.

Gate: apply the [English check](../../academic-anti-defensive-writing/SKILL.md) to revised English once. Match every result with its population, comparator, metric, uncertainty and conditions. Retain material exceptions. Reconcile the abstract, highlights, captions and conclusion. A language edit changes no scientific claim or citation.

### compliance

Output: venue-aware Data/Code Availability, ethics, conflicts of interest, author contributions,
and supplement declarations. Gate: every applicable declaration is present and every unavailable
item is explicit.

### assembly

Check `main.tex` in place, including the template, bibliography and artifact manifest. Resolve examples, placeholders, keys and references. Retain one working manuscript through polish and correction.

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
- editable TikZ or Visio sources and their exports;
- ledgers;
- manifests;
- final audit.

Gate: delivery manifest enumerates every delivered file, kind, origin, and content hash and all
hashes match the current bytes.
