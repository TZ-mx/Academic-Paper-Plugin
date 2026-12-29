---
name: paper-auditor
description: Audit scientific papers for claim support, data, citations, method and experiment consistency, figures and LaTeX. Use for 论文审阅、投稿前检查、数值核对、图表和术语一致性、独立审稿 or formal verification after corrections.
---

# Paper Auditor

Audit independently from the writing step. Report defects first; do not edit the manuscript in the
same audit pass.

## Required reference

Read [references/audit-rules.md](references/audit-rules.md) before evaluating a project.

For advisory review, inspect only the supplied materials and requested scope. Respect the target venue and reviewer count. Use separate contexts for independent reviewers and keep a subsequent numerical audit distinct from reviewer agreement. If isolation is unavailable, identify the review as a shared assessment. Report a location, reason, concrete revision and verification criterion for each material finding. Separate experiments from re-analysis and writing changes. Return the requested findings and stop. No project initialization, files, mandatory report format or submission commands apply.

## Formal audit inputs

Read:

- `paper_input.md` locked with the `submission` profile;
- `.paper-plugin/evidence_ledger.jsonl`;
- `.paper-plugin/claim_ledger.jsonl`;
- `.paper-plugin/citation_ledger.jsonl`;
- `.paper-plugin/terminology_ledger.json`;
- `.paper-plugin/section_contracts.json`;
- `.paper-plugin/artifact_manifest.json`;
- `.paper-plugin/independent_review_report.md`;
- `.paper-plugin/correction_report.md`;
- LaTeX sources, `ref.bib`, build log, figure exports, editable TikZ or VSDX sources, MATLAB scripts, and raw results.

These inputs apply to the final audit. For the preceding independent review, inspect the pre-review PDF, log and evidence before any corrective edit. Preserve that review. Report missing artifacts at the stage that requires them.

Use these canonical final artifact paths:

```text
main.tex
ref.bib
main.pdf
main.log
```

If a venue build system uses other filenames, resolve the entry with the orchestrator before formal production. Preserve custom projects during a scoped review.

## Final deterministic audit

After the controller records a passed `correction` stage, recompile the final files and verify the rendered PDF. Resolve the plugin root from this skill and run:

```powershell
python "<resolved-plugin-root>/scripts/paper_plugin.py" audit "<paper-root>" --profile submission
```

Stop on a nonzero result. For a marked structure draft, use only `audit "<paper-root>" --profile demo`. Its `demo_audit_report.md` checks placeholders and watermark. It cannot authorize `final_review`.

## Audit passes

### 1. Claim and number traceability

- Map every Abstract, Introduction contribution, result interpretation, and Conclusion claim to
  `CLM-*`.
- Check experimental values against the precise registered `EXP-*`, `MET-*`, raw result path, hash and aggregation. Trace literature claims to verified `uses[].claim` and the cited passage.
- For each abstract number, verify that the corresponding claim is `verified`, explicitly lists the value and allows the Abstract or full manuscript. Confirm units, population and comparator.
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

The controller generates `.paper-plugin/final_audit_report.md` and its attestation. Leave generated files intact. In the handoff summarize:

- overall result: `pass` or `blocked`;
- hard blockers;
- warnings;
- affected claim, experiment, citation, figure, table, and file IDs;
- evidence used to identify each issue;
- minimal correction required;
- stage that must be rerun.

The `final_audit_attestation.json` binds the review to the submission profile, locked input hash and audited files. Changes to these files require a fresh check before delivery.

Use severity:

- `critical`: fabricated or unverifiable evidence, corrupted source, or invalid final artifact;
- `important`: unsupported claim, wrong number, missing source, or broken LaTeX reference;
- `minor`: clarity, style, or non-blocking presentation issue.

## Reviewer-corrector separation

Use the [formal report contract](../paper-orchestrator/references/stage-contracts.md#independent_review) only for formal submission. A leading `- ` is optional on each item.

1. Freeze `independent_review_report.md` before edits. Write one line per actual finding, such as `REV-1 [major] Section ... finding`, with location and supporting evidence. Map critical to `[blocker]`, important to `[major]` and minor to `[minor]`. If the review found no issues, write one line `No findings` or `无问题`.
2. The corrector records each ID once in `correction_report.md`, for example `REV-1 [resolved] ...`, with evidence of the change or a reasoned disposition. Use `[resolved]` or `[addressed]` for verified responses. Only minor items may remain `[open]` or `[deferred]`. A clean review takes one line `No changes` or `无修改`.
3. Recheck changes, compile and inspect the final files, then perform the deterministic audit. The orchestrator may advance `final_review` only after both scientific and deterministic checks pass.

## Pass rule

Pass only when:

- all formal claims are supported;
- all numbers are traceable;
- all references are verified;
- all figure and table sources exist and match;
- LaTeX compiles without blocking errors;
- an independent reviewer finds no hard blocker.
