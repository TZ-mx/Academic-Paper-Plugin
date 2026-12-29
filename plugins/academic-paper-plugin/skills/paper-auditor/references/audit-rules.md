# Independent audit rules

## Contents

1. Evidence
2. Citations
3. Figures and tables
4. LaTeX
5. Consistency
6. Severity

## Evidence

Trace each claim to the evidence type that supports it. Use both paths for mixed claims.

```text
Experimental result → CLM-* → EVD-* → registered EXP-* and MET-* → raw file and hash
Literature claim → CLM-* → verified citation uses[].claim → source passage
```

Also check reverse coverage: a claimed contribution must appear in Method and be tested in
Experiments; an experiment included in the paper must answer a registered question.

For a formal abstract match each value to a verified claim whose permitted sections include the Abstract or the whole manuscript. Check scope, unit, split and comparison even when the number matches.

Submission audit fails on every active Demo marker or unresolved Demo manifest. A finalized Demo
manifest is archived under `.paper-plugin/history/` and remains audit history. Demo audit permits
only explicit structure placeholders, requires the watermark to be mounted in `main.tex`, and
fails if a placeholder payload or result-dependent prose contains a quantitative assertion.

## Citations

Verify:

- exact title;
- all authors in correct order;
- year;
- journal or conference;
- volume, issue, pages or article number when applicable;
- DOI where assigned and a stable official record for work without one;
- publisher or legitimate academic metadata URL;
- verification time;
- sentence-level support strength.

Metadata validity does not prove claim support. Read the abstract, result, method, or full text
needed for the cited sentence. Verify the references actually used, including in tables and captions. Reconcile the canonical work, author order and DOI across the bibliography, compiled list and [formal ledger](../../paper-orchestrator/references/stage-contracts.md#citation_verification). Resolve updates and duplicate versions. A local consistency check cannot replace reading a source. Check claimed tiers against the requested system, edition and category. Apply the [shared reference policy](../../song-paper/references/citation-rules.md).

## Figures and tables

For numeric artifacts, compare source values, ordering, units, rounding, error bars, statistical
annotations, legend, caption, and正文 interpretation.

Require one MATLAB source mapping per experimental figure. For qualitative comparisons, verify
sample IDs, method order, protocol and rendering across rows. Check table precision, metric
direction and layout in the rendered manuscript.

For method diagrams, require:

```text
verified workflow and heading map
→ editable TikZ or VSDX revision
→ exported PDF/SVG/PNG
→ LaTeX figure path
```

Check label and heading agreement, connector endpoints and direction, editability, and the source
and export hashes. For TikZ, inspect the editable nodes and paths and confirm that the PDF builds
from the figure source, shared style and assets. For Visio, check the native shapes and connectors.

The deterministic artifact manifest uses:

```json
{
  "schema_version": "1.0",
  "artifacts": [
    {
      "artifact_id": "FIG-METHOD-001",
      "kind": "method_diagram",
      "source_path": "figures/method.tex",
      "source_sha256": "<sha256>",
      "export_paths": ["figures/method.pdf"],
      "export_sha256": {"figures/method.pdf": "<sha256>"},
      "latex_path": "figures/method.pdf",
      "claim_ids": ["CLM-001"],
      "evidence_ids": ["EVD-001"],
      "tool": {
        "name": "TikZ",
        "version": "<installed-version>"
      }
    }
  ]
}
```

Method diagrams use editable `.tex` or `.vsdx` sources. Register MATLAB outputs as
`numeric_figure` or `qualitative_figure`, both with a same-basename `.m` entry point. A
`latex_table` points to its `.tex` source and the corresponding LaTeX input. Missing files,
hash mismatches, and LaTeX paths outside the formal artifact's mappings are audit errors.

Final audit writes a machine-readable submission attestation over the locked input, external-input
manifest, report, manuscript, bibliography, PDF, log, ledgers, and manifests. Recompute every hash
at `final_review` and delivery; a Demo-profile or stale attestation can never satisfy either gate.

## LaTeX

Inspect the clean compilation log for:

- fatal errors;
- missing files;
- undefined references or citations;
- multiply defined labels;
- float loss;
- overfull boxes that hide or overlap content;
- broken bibliography;
- template mismatch.

Visual inspection is still required after successful compilation.

## Consistency

Read the abstract, methods, comparisons, figures, tables and conclusion without consulting the run log. Flag private experiment codes, development chronology, vague references to a chosen variant and comparisons that require a codebook. Follow [Song Paper's naming rules](../../song-paper/references/section-framework.md#method-and-comparison-names) for replacement wording. Check the editable labels and the rendered PDF. Preserve any material selection rule or reuse of evaluation data, and distinguish initialization, frozen layers and updated layers. Verify each claim of a best result within its stated metric and comparison set.

Apply [the manuscript voice and length checks](../../song-paper/references/section-framework.md#voice-and-length). Inspect first-person wording in context and revise repeated passive constructions or generic subjects where a technical subject improves clarity. Flag redundant table narration and unsupported explanations of ablations. Confirm that compression retains reproducible procedures, relevant counterexamples and required disclosures.

Check:

- first-use abbreviation expansion;
- method, dataset, split, baseline, and metric naming;
- mathematical symbol definitions;
- figure, table, equation, section, and appendix labels;
- tense and claim strength;
- significant digits and units;
- contribution order across Abstract, Introduction, Method, Experiments, and Conclusion.

## Severity

`critical` blocks submission and indicates fabricated, corrupted, unverifiable, or materially wrong
evidence.

`important` blocks completion and indicates unsupported claims, wrong numbers, missing source
artifacts, invalid citations, or broken LaTeX references.

`minor` does not independently block completion but must be considered in final presentation.
