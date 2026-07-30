# Academic Paper Agent

[中文说明](README.md)

Academic Paper Agent is an evidence-gated Codex plugin that turns experiment results, source
code, visual assets, method specifications, and venue constraints into a standardized
`paper_input.md` before drafting a manuscript. Its definition of automation is strict:

> Continue without intervention when evidence is sufficient; otherwise stop and report the exact
> missing or conflicting inputs.

It bundles ten Skills for intake, lifecycle orchestration, independent audit, scientific writing,
Nature-style writing, citation verification, polishing, figures, and review. Visio Scientific
Illustrator remains a separately installed plugin.

## Requirements

Base installation:

- Windows 10/11 x64
- Codex desktop or Codex CLI
- Python 3.11+
- Node.js 22+
- Git

Full manuscript production additionally requires:

- TeX Live and the target venue's LaTeX template
- MATLAB and the toolboxes explicitly required by the project's plotting scripts
- Microsoft Visio desktop
- [TZ-mx/Visio-Illustrator](https://github.com/TZ-mx/Visio-Illustrator)

Missing capabilities are hard workflow gates. The plugin does not replace MATLAB plots with
invented graphics, rasterize an editable diagram requirement, or claim that LaTeX passed without
compiling it.

## Install prerequisites

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.11 -e
winget install --id OpenJS.NodeJS.LTS -e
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

## Install Academic Paper Agent

```powershell
git clone https://github.com/TZ-mx/Academic-Paper-Agent.git
Set-Location Academic-Paper-Agent
.\install.ps1
```

Preflight only:

```powershell
.\install.ps1 -CheckOnly
```

Manual Codex installation:

```powershell
npx --yes @openai/codex@latest plugin marketplace add (Get-Location).Path
npx --yes @openai/codex@latest plugin add academic-paper-agent@academic-paper-tools
```

Restart Codex or open a new task after installation.

## Use

Start with intake:

```text
$paper-intake Inspect my experiment results, code, and assets, then create paper_input.md.
```

The protocol registers venue constraints, the task definition, method modules, candidate
contributions, metrics, experiments, raw file paths, assets, literature seeds, unknowns,
prohibited inferences, and stable IDs for every formal claim.

Validate and lock only after explicit author confirmation:

```powershell
python plugins\academic-paper-agent\scripts\paper_agent.py validate D:\papers\my-paper
python plugins\academic-paper-agent\scripts\paper_agent.py lock D:\papers\my-paper --confirm
```

Run the lifecycle:

```text
$paper-orchestrator Start from the locked paper_input.md and complete the evidence-gated paper workflow.
```

Run independent review:

```text
$paper-auditor Audit the manuscript independently and report defects before correction.
```

Deterministic commands:

```powershell
python plugins\academic-paper-agent\scripts\paper_agent.py --help
python plugins\academic-paper-agent\scripts\paper_agent.py status D:\papers\my-paper
python plugins\academic-paper-agent\scripts\paper_agent.py audit D:\papers\my-paper
```

Each `advance` command requires the stage's canonical output and records its aggregate SHA-256.
Changing or deleting a passed output makes that stage `stale` and resets every downstream stage to
`pending`.

Final audit uses canonical files `main.tex`, `ref.bib`, `main.pdf`, and `main.log`, plus the
evidence, claim, citation, terminology, section, artifact, and independent-review records under
`.paper-agent`.

## Figure policy

GPT Image may create a composition reference only when the host exposes image generation.
Mermaid may be selected when no image model exists, or the author may provide a reference image.
The selected mode never changes silently. The formal editable method figure must be rebuilt and
reviewed in Visio, saved as VSDX, exported to PDF/SVG/PNG, and mapped into LaTeX. Numeric result
figures must be generated from real results by MATLAB.

## Verification and release

```powershell
python -m unittest discover -s tests -v
.\scripts\verify-package.ps1
.\scripts\build-release.ps1
```

The release archive is written to `dist\Academic-Paper-Agent-<version>.zip`.

## License

Original repository code is MIT licensed. Bundled third-party Skills retain their licenses; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [licenses](licenses/).
