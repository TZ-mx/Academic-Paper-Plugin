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

The method section is the core of the paper.

Required order:

1. Start with an overview paragraph that states the full pipeline, input, output, and design motivation.
2. Create an overall framework figure before writing detailed subsections.
3. Make each module in the framework figure correspond to one method subsection.
4. Write subsections in the same order as the pipeline.
5. Add additional figures only when they clarify signal processing, model architecture, data flow, or algorithm logic.
6. Use pseudocode for complex algorithms, especially the paper's innovation points.

The overview figure should be planned as Mermaid first when the structure is still being refined. Export it to PNG for insertion into the paper when the user approves the structure.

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
- When a subsection uses small technical subpoints, make them correspond to real operations in the pipeline rather than rhetorical categories. Counts in prose must match the actual number of modules or steps.
- Use figures to anchor the structure, but let the text explain principles, implementation choices, and why the design supports the paper's claims.

## Experiments

Use this default section order:

1. Experiment setup.
2. Dataset description.
3. Evaluation metrics.
4. Performance comparison with similar methods.
5. Ablation study.
6. Robustness/generalization analysis.
7. Parameter/sensitivity/complexity analysis when relevant.
8. Limitations and discussion when the venue or paper logic benefits from it.

Each experiment subsection must follow this local pattern:

1. Briefly describe how the experiment is conducted.
2. State the dataset, compared methods, settings, and evaluation metrics.
3. Analyze the experimental results.
4. Explain the likely reason behind the observed results.
5. End with a short conclusion that connects back to the paper's claim.

The experiment setup should include the real scenario figure supplied by the user. Describe the collection scene, device placement, participants/objects, signal type, collection protocol, and preprocessing only from provided facts.

## Limitations and Conclusion

Use `nature-writing` or `scientific-writing` for prose, while enforcing:

- Limitations should be honest, bounded, and connected to future work.
- Do not introduce new unvalidated claims in the conclusion.
- Conclusion should restate the problem, method, main quantitative findings, and practical meaning.
