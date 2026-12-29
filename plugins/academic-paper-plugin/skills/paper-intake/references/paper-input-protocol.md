# paper_input.md protocol

## Contents

1. Lifecycle
2. Required metadata
3. Required registries
4. Status rules
5. Path and evidence rules
6. Conflict and confirmation rules
7. Validation outputs

## Lifecycle

`paper_input.md` is both the first user-visible standard artifact and the only upstream input to
the formal paper pipeline.

```text
draft → review_required → confirmed → locked
```

Readiness is independent:

```text
planning → draft_ready → submission_ready
```

`draft_ready` permits a marked, zero-numeric-placeholder Demo manuscript. Only
`submission_ready` permits final submission artifacts. The lock hash normalizes UTF-8 line endings
and excludes lifecycle-only lock metadata.

## Required metadata

Keep these Front Matter keys:

```text
schema_version
project_id
working_title
paper_root
target_venue
venue_track
template_path
paper_language
paper_type
target_length_words
generated_by
input_status
readiness_level
updated_at
locked_at
locked_hash
```

Use `unknown:UNK-*` when a required semantic value is unknown. Do not use an empty string.

For a full manuscript the optional positive integer `target_reference_count` defaults to 30. It records a planning target. Put author ranges, hard venue limits, ranking system and source preferences in section 1. Distinguish explicit requirements from preferences. Use the [shared citation rules](../../song-paper/references/citation-rules.md).

## Required registries

Use the fifteen fixed top-level sections from
`../../assets/paper_input.template.md`. Keep table headers unchanged so the deterministic parser
can validate them.

Each method records purpose, typed input/output and dimensions, formula basis, implementation path,
claim links, and experiment links.

Each metric records definition, direction, unit, aggregation, statistical scope, calculation
source, and display precision.

Each experiment records type, purpose, status, dataset split, baselines, config paths, raw result
paths, generation scripts, metrics, claims, variables, fair-comparison constraints, statistical
plan, acceptance criteria, expected artifacts, failure or missing reason, and update time.

Each claim records an atomic statement, status, evidence IDs, key numeric values, allowed sections,
scope limits, and prohibited extensions.

Each asset records kind, path or legal source, ownership, editability, intended use, reference-only
status, and linked objects.

Each citation seed records title or query, DOI or URL, keywords, date range, allowed source,
intended claim or section, and verification stage.

## Status rules

Experiment status:

| Status | Meaning | Formal prose |
| --- | --- | --- |
| `verified` | Completed and backed by readable raw evidence | Allowed |
| `running` | Execution still in progress | Prohibited |
| `failed` | Execution failed | Prohibited |
| `placeholder` | Planned or layout-only placeholder | Prohibited |
| `retired` / `excluded` / `superseded` | Preserved historical object outside active scope | Prohibited |

Claim status:

| Status | Meaning | Formal prose |
| --- | --- | --- |
| `verified` | Evidence link passed | Allowed within registered scope |
| `author-claim` | Author judgement awaiting evidence | Verification list only |
| `placeholder` | Structural placeholder | Prohibited |
| `missing` | Required information absent | Prohibited |
| `retired` / `withdrawn` / `superseded` | Preserved historical claim outside active scope | Prohibited |

## Path and evidence rules

- Prefer paths relative to `paper_root`.
- Mark project-external absolute paths as portability warnings.
- Point to raw files, not only manually copied values.
- A verified experiment requires readable config, raw result, and generation-script paths.
- Do not interpret names such as `latest`, `best`, or `final2` as evidence of version precedence.
- When multiple versions exist, record the selected version and retired versions explicitly.
- Retain content hashes in downstream ledgers and manifests.
- At lock time, write `.paper-plugin/external_input_manifest.json` with normalized path, object,
  field, size, and SHA-256. Recompute it on status, advance, audit, and relock.
- Reject directories in fields that require config, raw-result, script, template-entry, or source
  files. Resolve `..` and symlinks before deciding whether a path is external.

## Conflict and confirmation rules

Create `CONFLICT-*` whenever sources disagree. Record both sources, affected objects, current status,
the author-selected value, reason, and confirmation time. Unresolved conflicts block locking.

Author confirmation must cover the semantic content and the exact diff, not merely file creation.
Record `CONFIRM-*`, confirmer, time, and scope in the confirmation table before invoking
`lock --confirm`. Silence and the CLI boolean alone are not confirmation evidence.

Unknowns must record the stage by which they must be resolved. Submission requires every unknown
affecting venue, template, method, experiment, claim, compliance, or delivery to be resolved or
covered by an explicit author waiver.

## Validation outputs

`validate` writes:

```text
.paper-plugin/paper_input.validation.json
.paper-plugin/input_validation_report.md
```

The human report must identify exact error code, object ID, field, effect, and required next input.
Do not suppress an error by deleting the corresponding object.
