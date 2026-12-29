# Song Paper Section Framework

## Global Structure

Use a top-down structure throughout the manuscript. Each major section starts with a short integrative paragraph that explains:

1. What this section solves.
2. Why this section is necessary for the paper's central claim.
3. How the following subsections are organized.

Each subsection also starts with a short general statement before technical details.

## Title, Abstract, and Introduction

Use `nature-writing` for title, abstract, and introduction drafting, while enforcing these requirements:

- Title should expose the task, method nature, and main contribution without overclaiming.
- Abstract should follow: background -> gap -> proposed method -> technical core -> dataset/experiment -> verified results when available -> contribution.
- Introduction should follow: broad application background -> current technical routes -> limitations -> specific research gap -> proposed method -> contributions -> paper organization.
- Contributions should be concrete, countable, and aligned with later method/experiment sections.
- Avoid claims in the introduction that are not validated in experiments.

## Related Work

Use a general-to-specific structure:

- First paragraph: briefly introduce the research area, explain the classification logic, and state how this section supports the paper's problem definition.
- Subsequent paragraphs: organize by methodology, signal type, task, scenario, or limitation. Choose the taxonomy that best supports the proposed method.
- End with a gap paragraph that connects directly to the method section. This paragraph must explain why the proposed design is needed.
- Avoid generic meta-review phrasing such as "the literature", "in the sensing literature", "existing research can be divided into", or "the first stream". Prefer claim-first academic prose: state the technical trend or design lesson first, then cite representative papers as evidence.

Use `nature-writing` or `scientific-writing` for prose generation, but keep the taxonomy and gap logic from this skill.

## Method

Use a single reviewed mapping between the system diagram and the manuscript. Read this section from either skill without restarting the other skill.

1. **Prepare.** `song-paper` checks the active run, confirmed method and terminology against the manuscript. Identify the task boundary and the input and output of each module. Ask for the specific missing run, operation or author decision when a conflict affects the diagram.
2. **Map.** [method-system-figure](../../method-system-figure/SKILL.md) maps the active procedure to one overview and, only if needed, one detail figure. In a full workflow, include the following fields in the existing `.paper-plugin/artifact_plan.json` before advancing `figure_plan`. For a local revision the same mapping can stay in memory.

| Panel and module title | Method ID and evidence | Input and producer | Operation | Output and consumer | Training or inference | Prose heading |
| --- | --- | --- | --- | --- | --- | --- |

3. **Render.** Draw the verified paths. Keep the title bars short, expand abbreviations on each figure and connect each loss to the correct feature or prediction and target. Inspect the result at manuscript width. For a preview-only request, return the requested static file and wait for the requested review. For a prose-only edit, reuse an accurate existing figure.
4. **Write.** `song-paper` uses the reviewed titles, symbols and flow for the headings, captions, equations and prose. Specialist language edits must preserve this mapping. A changed label requires checking every occurrence across figures and text. A changed operation, split, model or target requires reconciling the evidence first. Revisit the affected planning stage before changing a passed plan.
5. **Verify.** Follow one inference example and one training example end to end where applicable. Check every formula operand, producer, branch, dimension, loss and target against the implementation or approved procedure. Verify that the experiments evaluate the same configuration. Do not impose a training scheme on a method that has none.

Open with the task, the system input and output, and the overview. In the reading order of the diagram, use the panel titles as subsection headings and the numbered module titles as subheadings. Keep operation labels short in the panels and use the matched prose to explain the details. The number of headings follows the method.

For each method subsection:

- Start with the module purpose and its role in the whole framework.
- Define inputs and outputs, including dimensions when known.
- Explain the principle or motivation before formulas.
- Present formulas, algorithm steps, and implementation details.
- End by linking this module to the next subsection or to the experimental validation.

Method writing style:

- State technical facts and design logic directly. Avoid empty figure-navigation sentences such as "Figure X expands...", "Figure X shows the full pipeline...", or "as shown in the figure" unless the sentence also states a concrete technical mechanism or design decision.
- Describe implementation at the manuscript level, not at the project-file level. Mention signal types, synchronization rules, tensor shapes, sampling rates, model modules, losses, and hyperparameters when they affect reproducibility; avoid internal file names such as raw CSV names unless the file format itself is scientifically necessary.
- Keep each paragraph to one job: task definition, representation construction, model mechanism, training objective, or implementation detail. Split mixed paragraphs instead of adding long explanatory clauses.
- Prefer compact "purpose -> input/output -> mechanism -> equation/key parameter -> role in validation" ordering for each module. Do not repeat information already made clear by the figure caption.
- Keep the figure's numbered headings aligned with real operations in the pipeline. Use pseudocode when it makes a complex or iterative method easier to reproduce.
- Use figures to anchor the structure, but let the text explain principles, implementation choices, and why the design supports the paper's claims.

## Experiments

Use [the experiment rules](experiment-and-figure-rules.md) to choose the study order and result forms. Open with setup, verified dataset coverage, key settings, and metric definitions. Write each study as protocol, result, and grounded interpretation. Integrate matched qualitative evidence with the same study's quantitative results. Keep the prose concise and connect each comparison to the method or claim it tests.

## Limitations and Conclusion

Use `nature-writing` or `scientific-writing` for prose, while enforcing:

- Limitations should be honest, bounded, and connected to future work.
- Do not introduce new unvalidated claims in the conclusion.
- Conclusion should restate the problem, method, main quantitative findings, and practical meaning.
