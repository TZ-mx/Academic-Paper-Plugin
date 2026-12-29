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

Use the [orchestrator's stage order](../SKILL.md#fixed-execution-order) and `status "<paper-root>" --brief` to locate the next required output. Verify each gate before advancement.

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

Use one JSON object per observation. Set a unique `evidence_id` (`EVD-*`), `experiment_id`, `metric_id`, `source_path` and `source_sha256`. Include the value, unit, scope, status and verification time. For verified evidence, match the registered experiment's metric and raw result file, recompute its SHA-256 and check the value at the stated split and aggregation. Keep literature sources in the citation ledger.

Gate: every `verified` experiment has readable evidence and no unresolved conflict.

### citation_verification

Read the [shared reference policy](../../song-paper/references/citation-rules.md) for selection and verification. Keep unverified candidates in the citation seeds. Only after checking each publication and its relevant passage, enter the verified BibTeX record in `ref.bib` and run the following read-only checks from the plugin root.

~~~powershell
python scripts/paper_plugin.py references "<paper-root>"
python scripts/paper_plugin.py references "<paper-root>" --ledger
~~~

The first command returns `metadata_sha256` for every parsed BibTeX entry. Use it to bind each verification to the exact entry, including before first citation. The lookup command's `source_sha256` identifies the fetched source, a different object. Preserve the evidence for that source. A changed entry calls for rechecking its metadata.

Use one JSON object per verified work in `.paper-plugin/citation_ledger.jsonl`. Required fields are the stable `cite_key`, `status` set to `verified`, a direct `verification_url` for the publisher, DOI or proceedings, the actual `verified_at` date in YYYY-MM-DD form, the matching `metadata_sha256` and a nonempty `uses` list. Reuse an existing `citation_id` if present. Each use gives the `claim` (registered CLM ID or precise section purpose), `support` (direct, partial, background or limiting) and `location` in the source, such as an abstract, section or table. Record a short reason and any update or ranking evidence relevant to the decision. Never mark a metadata-only lookup as verified. Upgrade old records from checked evidence before a formal audit.

At assembly and after final compilation run the second command. Reconcile the reported keys with the compiled references and resolve duplicate versions. The submission audit runs this check automatically for the formal single-file project. Count is advisory. The tool checks records and their consistency, while the authoring and audit passes confirm authenticity and support. For a custom template, multi-file project or nonstandard citation macro inspect the compiled bibliography and source directly before reporting a total.

### claim_ledger

Output: `.paper-plugin/claim_ledger.jsonl`. Use one row per registered formal `claim_id`, with scope, allowed sections and prohibited extensions. Link to the evidence already verified above.

- For experimental claims, `evidence_ids` must cover every registered `EXP-*` and each explicit `MET-*` for that claim. Match the reported population, comparator, unit, direction and value.
- For literature-only claims, use verified citation records whose `uses[].claim` names the exact `CLM-*`. Do not invent an experiment or observation to represent literature.
- For mixed claims verify both parts. Include a numerical result in the abstract only when the corresponding `verified` claim permits the Abstract or full text and lists that value.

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

## Writing stages

### title, abstract, introduction and related_work

Write title and abstract together, then introduction and related work in the same pass. Check numerical claims against the [claim ledger](#claim_ledger) and each citation against the relevant source passage. Advance these sections before planning figures.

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
LaTeX and record their source and inclusion path. Match planned and delivered IDs and kinds.
Keep the final source and exports inside the manuscript root. Use project-relative paths.
Keep raw evidence in its authorized location. Register any change of plan before final audit.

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

### compliance

Output: venue-aware Data/Code Availability, ethics, conflicts of interest, author contributions,
and supplement declarations. Gate: every applicable declaration is present and every unavailable
item is explicit.

### assembly

Check `main.tex` in place, including the template, bibliography and artifact manifest. Resolve examples, placeholders, keys and references. Retain one working manuscript through polish and correction.

### polish

Apply the [English check](../../academic-anti-defensive-writing/SKILL.md) once to revised English. Match results with population, comparator, metric, uncertainty and conditions. Retain material exceptions. Reconcile the abstract, highlights, captions and conclusion. Preserve scientific claims and citations.

## Verification and delivery stages

### latex_compile

Retain the compiled PDF and log in `.paper-plugin/builds/pre_review/`. Preserve these copies when building the final files.

Check that the log records a successful build of `main.pdf` and that the PDF and log postdate
their inputs. Resolve missing figures, unresolved references and outstanding rerun requests.
Inspect the pages after compilation.

### independent_review

For formal submission only, freeze the review in `.paper-plugin/independent_review_report.md` before correction. Record one issue per line, with a unique numbered ID, severity, precise location and evidence. Use `REV-1 [major] Section ... finding`, with severity `[major]`, `[minor]` or `[blocker]`. A leading `- ` is optional. Replace example text with the actual finding. If an independent review found no issues, write the single line `No findings` or `无问题`.

### correction

Work from the independent review and pre-review checks. Obtain approval for scientific changes and verify revised claims and artifacts. Record one line per finding in `.paper-plugin/correction_report.md`, for example `REV-1 [resolved] ...` with the same ID and actual change and verification evidence or reason. Allowed statuses are `[resolved]`, `[addressed]`, `[open]` and `[deferred]`. A leading `- ` is optional. Major and blocker findings require resolution or a verified response. Use a single `No changes` or `无修改` only for a review with no findings. Advance correction before the submission audit.

### final_review

Recompile the final manuscript at the project root, check the PDF and log, then run [the submission audit](../../paper-auditor/SKILL.md#final-deterministic-audit) with a confirmed `submission` lock. Require a fresh `.paper-plugin/final_audit_report.md`, matching `final_audit_attestation.json` and no hard blockers before advancing `final_review`.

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

After `final_review` passes, run `delivery-manifest "<paper-root>"`. Verify that the manifest covers the audited deliverables and hashes match the files. Then run `advance "<paper-root>" --stage delivery`. Keep project delivery separate from any external submission.
