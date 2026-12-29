---
name: paper-auditor
description: Independently audit an academic paper project for unsupported claims, untraceable numbers, unverified citations, method-experiment gaps, terminology drift, missing MATLAB or editable method figure sources, artifact mismatches, and LaTeX failures. Use before final delivery, after manuscript corrections, or whenever the user asks for an evidence, consistency, citation, figure, or pre-submission audit.
---

# Paper Auditor

Audit independently from the writing step. Report defects first; do not edit the manuscript in the
same audit pass.

## Required reference

Read [references/audit-rules.md](references/audit-rules.md) before evaluating a project.

For advisory review, work read-only on the available manuscript. Respect the requested number of reviewers and target venue. Report a location, reason, concrete revision and verification criterion for each finding. Separate experiments from re-analysis and writing changes. No template or formal workflow is required for advisory review.

## Formal audit inputs

Read:

- locked `paper_input.md`;
- `.paper-plugin/evidence_ledger.jsonl`;
- `.paper-plugin/claim_ledger.jsonl`;
- `.paper-plugin/citation_ledger.jsonl`;
- `.paper-plugin/terminology_ledger.json`;
- `.paper-plugin/section_contracts.json`;
- `.paper-plugin/artifact_manifest.json`;
- `.paper-plugin/independent_review_report.md`;
- LaTeX sources, `ref.bib`, build log, figure exports, editable TikZ or VSDX sources, MATLAB scripts, and raw results.

If an expected artifact does not exist, report it as missing. Do not reconstruct it during audit.

Use these canonical final artifact paths:

```text
main.tex
ref.bib
main.pdf
main.log
```

If a venue build system uses other filenames, the orchestrator must create these canonical final
artifacts or explicitly normalize the project before final audit.

## Final deterministic audit

Run:

```powershell
python "<resolved-plugin-root>/scripts/paper_plugin.py" audit <paper-root> --profile submission
```

Run this command only after independent reviewer findings and author-approved corrections have
been recorded. Treat a nonzero result as a hard block; do not relabel the project as passed.

Resolve `<resolved-plugin-root>` from this `SKILL.md` location. For a marked structure draft, run
`audit --profile demo`; it writes `demo_audit_report.md`, never the formal report. Demo pass means
only that placeholders are explicit and contain no fabricated numbers; it never means submission
readiness or permission to advance `final_review`.

## Audit passes

### 1. Claim and number traceability

- Map every Abstract, Introduction contribution, result interpretation, and Conclusion claim to
  `CLM-*`.
- Map every quantitative value to `EXP-*`, `MET-*`, a raw result path, and a table or figure source.
- Reject broader wording than the registered scope permits.
- Reject formal use of `author-claim`, `running`, `failed`, `placeholder`, or `missing`.
- Reject every active `TBD: EXP-*`, `DEMO_ONLY`, `[[DEMO`, `\DemoPlaceholder`, numeric placeholder,
  watermark, and unresolved Demo manifest from a submission artifact. Preserve archived Demo
  history after `demo-finalize`.

### 2. Method and experiment closure

- Confirm every claimed method module has a motivation, explicit input/output, formula basis or
  declared unknown, implementation source, and validating experiment.
- Confirm every experiment answers a registered research question.
- Flag untested modules, orphan experiments, omitted baselines, and inconsistent dataset splits.

### 3. Citation integrity

- Apply the [shared citation rules](../song-paper/references/citation-rules.md). Check each cited work against an authoritative record, the version actually read and publication notices. Treat the full-paper target as adjustable. Only an explicit count constraint warrants a count finding.
- Confirm the cited paper supports the exact sentence.
- Flag metadata-only matches, title-only inference, duplicate works, retracted work, and fabricated
  fields.
- Confirm each formal citation maps to a claim or section purpose.

### 4. Figure and table integrity

- Compare numeric figure and table values with raw evidence.
- Require a MATLAB source for each experimental figure and trace any plotted numbers or images to the source run.
- Verify Method figure structure with [method-system-figure](../method-system-figure/SKILL.md). Compare the [shared Method map](../song-paper/references/section-framework.md#method) with the implementation, figure and text. Trace training and inference separately. Flag isolated dependent modules, unexplained inputs, missing feature paths, disconnected targets, undefined abbreviations and mismatched headings. Check title bars, straight routing and readability at publication width.
- Confirm the formal exports map to the audited TikZ or VSDX sources and that the tables and labels are readable in the compiled paper.
- Confirm captions, panel labels, units, legends, and manuscript references agree.

### 5. LaTeX and presentation

- Compile from a clean build state.
- Flag compilation errors, missing files, undefined references, undefined citations, duplicate
  labels, overflow that hides content, and blank or malformed pages.
- Check the actual main.tex, venue template, author block, keywords and every section for remaining examples. Verify the rendered PDF came from this source.

### 6. Language and consistency

- Check terminology, abbreviation first use, symbols, tense, dataset names, method names, and
  capitalization.
- Flag overclaiming, causal language unsupported by design, and new claims introduced during
  polishing.

## Output

Write `.paper-plugin/final_audit_report.md` with:

- overall result: `pass` or `blocked`;
- hard blockers;
- warnings;
- affected claim, experiment, citation, figure, table, and file IDs;
- evidence used to identify each issue;
- minimal correction required;
- stage that must be rerun.

The deterministic controller also writes `final_audit_attestation.json` containing the submission
profile, locked input hash, auditor version, and SHA-256 of every reviewed canonical file. Any file
change invalidates `final_review` and delivery.

Use severity:

- `critical`: fabricated or unverifiable evidence, corrupted source, or invalid final artifact;
- `important`: unsupported claim, wrong number, missing source, or broken LaTeX reference;
- `minor`: clarity, style, or non-blocking presentation issue.

## Reviewer-corrector separation

Run the independent reviewer before the final deterministic audit. Give every finding a stable ID
and affected `CLM-*`, `EXP-*`, citation, artifact, and file IDs. Return findings to a separate
author-approved correction step. After corrections:

1. rerun deterministic audit;
2. recompile LaTeX;
3. recheck changed claims, citations, figures, tables, and cross-references;
4. issue a new report.

Do not approve based on a prior report.

## Pass rule

Pass only when:

- all formal claims are supported;
- all numbers are traceable;
- all references are verified;
- all figure and table sources exist and match;
- LaTeX compiles without blocking errors;
- an independent reviewer finds no hard blocker.
