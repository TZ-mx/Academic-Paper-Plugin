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
- Abstract should follow: background -> gap -> proposed method -> technical core -> dataset/experiment -> key numerical results -> contribution.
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

Before drafting Method, use [method-system-figure](../../method-system-figure/SKILL.md) to construct the overview from the active code or verified procedure and render it at manuscript width. Add a detail figure only where one stage needs room for its internal flow, such as a two-stage network. A prose-only edit can use the existing figure.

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
