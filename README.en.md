# Academic Paper Plugin

[中文说明](README.md)

Start with a project folder, Markdown notes, results, or any combination. The plugin reads the supplied materials and asks focused questions about missing or conflicting evidence. It prepares `paper_input.md` for you. The orchestrator controls workflow state. `song-paper` owns the writing. It shares a heading, symbol and data-flow map with `method-system-figure`. A preview request can end with a static figure.

It bundles thirteen skills, including a code-grounded method diagram workflow, experiment-readiness
review, lifecycle orchestration, independent audit, scientific writing, and citation verification.
Visio Scientific Illustrator is installed separately when Visio is selected.

## Planning, writing and editing

Use the [experiment planner](plugins/academic-paper-plugin/skills/paper-orchestrator/references/experiment-planning.md) to match each contribution to a comparison, an outcome and a section. A planning request ends with the plan. Existing results, new analyses and proposed runs stay distinct.

The [reference policy](plugins/academic-paper-plugin/skills/song-paper/references/citation-rules.md) starts at **30 distinct cited works** for a full paper. Set `target_reference_count` in `paper_input.md` or give a preference in the request. Adjust to evidence and venue limits. Favor relevant top-tier conferences and journals in the first two tiers under the specified ranking system. Preserve original sources. Check record identity, publication status and claim support separately.

The controller's `lookup-doi` command sends supplied DOI identifiers to Crossref for metadata and update notices. The local `references` command checks the single-file IEEE manuscript, BibTeX entries and compiled bibliography. Use `--ledger` for [formal verification records](plugins/academic-paper-plugin/skills/paper-orchestrator/references/stage-contracts.md#citation_verification). Submission audit includes this consistency check. Reading the source remains essential.

[Song Paper](plugins/academic-paper-plugin/skills/song-paper/references/section-framework.md) owns the argument and chapter structure. Its abstract moves from background and challenge to approach, findings and conclusion. [Academic English Editing](plugins/academic-paper-plugin/skills/academic-anti-defensive-writing/SKILL.md) checks the changed passages for unnecessary disclaimers, stacked hedges and overclaims. It keeps scientific uncertainty, counterexamples and the conditions needed to interpret a result. Request an audit for findings only or an edit for direct revision in the original LaTeX file.

## Requirements

Base installation:

- Windows 10/11 x64
- Codex desktop/CLI, or Claude Code 2.1.218+
- Python 3.11+
- Node.js 22+
- Git

Full manuscript production additionally requires:

- TeX Live; IEEE journal projects may use the bundled template, while other venues require the
  author to provide the official LaTeX template
- MATLAB and the required toolboxes for experiment figures, including scene and qualitative plates
- For the Visio backend, Microsoft Visio desktop and [TZ-mx/Visio-Illustrator](https://github.com/TZ-mx/Visio-Illustrator)

Missing capabilities are hard workflow gates. The plugin does not replace MATLAB plots with
invented graphics, rasterize an editable diagram requirement, or claim that LaTeX passed without
compiling it.

## Install prerequisites

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.11 -e
winget install --id OpenJS.NodeJS.LTS -e
python -m pip install -r plugins\academic-paper-plugin\requirements.txt
npm install --global @anthropic-ai/claude-code@2.1.218
```

Install TeX Live from [the official Windows page](https://www.tug.org/texlive/windows.html),
MATLAB from [MathWorks Downloads](https://www.mathworks.com/downloads/), and Microsoft Visio
desktop through Microsoft 365 or your organization. Launch Visio once before plugin use.

## Install Visio Scientific Illustrator

```powershell
git clone https://github.com/TZ-mx/Visio-Illustrator.git
Set-Location Visio-Illustrator
.\install.ps1
```

If the WindowsApps `codex.exe` cannot execute:

```powershell
npx --yes @openai/codex@latest plugin marketplace add (Get-Location).Path
npx --yes @openai/codex@latest plugin add visio-scientific-illustrator@visio-scientific-tools
```

See the [official Visio Scientific Illustrator repository](https://github.com/TZ-mx/Visio-Illustrator)
for its complete requirements and troubleshooting guide.

## Install Academic Paper Plugin

```powershell
git clone https://github.com/TZ-mx/Academic-Paper-Plugin.git
Set-Location Academic-Paper-Plugin
.\install.ps1 -Target Codex
.\install.ps1 -Target Claude
.\install.ps1 -Target Both
```

Choose exactly one target. `Both` executes both native adapters and fails if either host fails.
Preflight only:

```powershell
.\install.ps1 -Target Codex -CheckOnly
.\install.ps1 -Target Claude -CheckOnly
.\install.ps1 -Target Both -CheckOnly
```

Manual Codex installation:

```powershell
npx --yes @openai/codex@latest plugin marketplace add (Get-Location).Path
npx --yes @openai/codex@latest plugin add academic-paper-plugin@academic-paper-tools
claude plugin marketplace add (Get-Location).Path --scope user
claude plugin install academic-paper-plugin@academic-paper-tools --scope user
```

Restart Codex or open a new task after installation.

## Bundled IEEE LaTeX template

The sanitized IEEE journal template is included at:

```text
plugins/academic-paper-plugin/assets/latex-templates/ieee-journal/
```

It contains `IEEEtran.cls`, `IEEEtran_test.bst`, an empty `ref.bib`, and an instructional
`main.tex` with a visible `NON-SUBMISSION PLACEHOLDER`. The `main.tex` file also preserves
`\IEEEmembership` markers and three sanitized `\thanks` footnote patterns covering funding and
correspondence, affiliation and contact details, and data and code availability. It contains no
manuscript body, personal identity, actual funding information, experimental values, or citations
from the source paper.

Use the author's chosen directory. Ask once if unspecified and default to the project root. Prepare a LaTeX project even for a first abstract or a single section. From the plugin repository run the following.

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py prepare "D:\papers\my-paper"
```

An empty project gets the four working files with `main.tex` at the root. Reuse an existing master, including a unique entry under `<paper-root>/template/`. Prefer the venue's official template. Never overwrite a manuscript or bibliography. Write directly in LaTeX without Markdown drafts. Read-only reviews and figure previews do not initialize a project.

Write title and abstract, introduction and related work together. Write Method separately. Then write experiments, discussion and conclusion and recheck the opening. For a narrow task edit only the requested part. In formal projects keep the paired range comments in `main.tex`. Use `advance "<paper-root>" --stage opening` for the entire opening after the evidence and section contracts pass. Existing single-section edits need no protocol or migration.

## Use

Start directly from your materials, or resume an existing project.

```text
$paper-orchestrator Read the method notes and results folder. Ask me about unresolved evidence and write with song-paper.
```

An optional read-only inventory lists candidates by extension. It skips hidden entries and links during directory traversal, inspects up to 20,000 entries and shows up to 20 paths per category. Narrow the scope when `more` or `scan_limit_reached` is true. Missing paths or directory access errors return partial results and exit code 4. The skill checks the actual content.

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py inventory "D:\papers\notes.md" "D:\runs\results"
```

For intake alone, use this prompt.

```text
$paper-intake Inspect my experiment results, code, and assets, then create paper_input.md.
```

The protocol registers venue constraints, the task definition, method modules, candidate
contributions, metrics, experiments, raw file paths, assets, literature seeds, unknowns,
prohibited inferences, and stable IDs for every formal claim.

Use planning validation and `experiment-readiness-review` to identify genuine gaps. Keep approved decisions when the scope and evidence remain unchanged. Select the current profile, validate it, and lock only with the author's confirmation. A complete project may start directly at submission.

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py validate "D:\papers\my-paper" --profile planning
```

For a working draft use the following pair. When active experiments are incomplete, use `demo-init "<paper-root>"` for a requested structure draft, insert the watermark and placeholders, then run `audit "<paper-root>" --profile demo`. Keep results blank until verified.

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py validate "D:\papers\my-paper" --profile draft
python plugins\academic-paper-plugin\scripts\paper_plugin.py lock "D:\papers\my-paper" --confirm --profile draft
```

For submission, verify the evidence and decisions, refresh the backlog hash and set `submission_ready`. Use the following pair for a new submission lock or to promote a draft. Resume directly when a valid submission lock exists.

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py validate "D:\papers\my-paper" --profile submission
python plugins\academic-paper-plugin\scripts\paper_plugin.py lock "D:\papers\my-paper" --confirm --profile submission
python plugins\academic-paper-plugin\scripts\paper_plugin.py status "D:\papers\my-paper" --brief
```

If a Demo is active, archive the manifest with `demo-finalize "<paper-root>"` and remove the watermark and placeholders from the source. Promotion rechecks the assembled paper and all subsequent stages. Every new lock requires a fresh audit and delivery check.

Run the lifecycle:

```text
$paper-orchestrator Start from the locked paper_input.md and complete the evidence-gated paper workflow.
```

Run independent review:

```text
$paper-auditor Audit the manuscript independently and report defects before correction.
```

For formal work preserve the pre-review PDF and log. Record each [review finding and response](plugins/academic-paper-plugin/skills/paper-orchestrator/references/stage-contracts.md#independent_review), advance the review and correction stages, rebuild and inspect the final PDF. Keep artifact sources and exports within the project. Run the following in order and stop on a failed check.

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py audit "D:\papers\my-paper" --profile submission
python plugins\academic-paper-plugin\scripts\paper_plugin.py advance "D:\papers\my-paper" --stage final_review
python plugins\academic-paper-plugin\scripts\paper_plugin.py delivery-manifest "D:\papers\my-paper"
python plugins\academic-paper-plugin\scripts\paper_plugin.py advance "D:\papers\my-paper" --stage delivery
```

Use `status "<paper-root>" --brief` to locate the next step or stale inputs. Use the local delivery manifest for traceability. Share only the files required by the venue. The plugin performs no external submission.

Final audit uses canonical files `main.tex`, `ref.bib`, `main.pdf`, and `main.log`, plus the
evidence, claim, citation, terminology, section, artifact, and independent-review records under
`.paper-plugin`.
The submission audit also writes `final_audit_attestation.json`; `final_review` and delivery
recompute every attested file hash and reject stale or Demo-profile reports.

## Method and experiments

Use [method-system-figure](plugins/academic-paper-plugin/skills/method-system-figure/SKILL.md)
to draw the system overview from code or verified procedures before drafting Method. Give stages
titles, arrange numbered modules with short operation labels, and label the tensors or weights
carried by the arrows. Add a detail figure when a stage's architecture or training paths need
room. The panel and module titles become the Method headings. Keep editable TikZ or Visio
sources and review the export at its final manuscript size.

Present each experiment as protocol, result, and interpretation. Use compact LaTeX tables for
exact comparisons and select plots for trends, matrices, or changes from a reference. Present
matched qualitative examples with the quantitative results from the same protocol. Generate
all experiment figures with MATLAB, keeping same-basename source scripts and a consistent
[style](plugins/academic-paper-plugin/skills/song-paper/assets/paper_figure_style.m).

## Verification and release

```powershell
python -m unittest discover -s tests -v
.\scripts\verify-package.ps1
.\scripts\build-release.ps1
```

The release archive is written to `dist\Academic-Paper-Plugin-<version>.zip`.

## License

Original repository code is MIT licensed. Bundled third-party Skills retain their licenses; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [licenses](licenses/).
