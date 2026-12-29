# Song Paper Section Framework

## Start from the research question

This is the author’s engineering-paper default. Preserve the required venue structure and any existing section numbering. Read a supplied accepted paper for paragraph rhythm, choice of technical subjects and level of detail. Use its style only. Ground facts, methods, datasets and claims in the current work.

Before a new draft, connect each important question to its design decision, controlled comparison, measured outcome and implication. Use the [experiment planner](../../paper-orchestrator/references/experiment-planning.md) when the evidence design is open. For a language edit use the existing argument. A useful transition is the unresolved technical fact that motivates the next choice. Avoid a paragraph announcing topics when the heading and first sentence already do that job.

## Title and index terms

Name the output or decision, the source signal and the distinctive mechanism if useful. Keep the intended operating condition when it changes the task. Prefer a short, searchable technical title. An acronym earns space when it helps readers track the contribution. Choose index terms for the task, sensing modality, main method and relevant setting. Check them against the abstract and formal nomenclature.

## Abstract

Use the following five moves in this order for a complete research abstract. Combine or split sentences to match the information the reader needs. Use a single coherent paragraph unless the venue requests headings.

1. **Background.** Begin with the concrete application and what must be measured, estimated or recognized. Prefer a technical fact over broad claims about popularity.
2. **Challenge.** Identify the obstacle, why it affects the output and which operating condition makes it important. A sentence may combine the motivation and the obstacle.
3. **Method.** Introduce the named approach at the point where the reader needs it. “To address this issue, this paper proposes …” works when the antecedent is clear. Explain how the decisive operation addresses the obstacle. In a multistage system identify the handoff. Keep layer inventories in Method.
4. **Evidence.** Give the evaluation setting and the decisive measured result with units and a meaningful comparator or condition. Name calibration, data access or latency when essential to interpretation. Preserve an important exception when it qualifies the headline. Choose evidence that answers the challenge, not a list of all metrics.
5. **Conclusion.** Close with what the result means for the specific engineering task. If the best-supported takeaway is a condition under which one design is preferable, state that condition. Avoid a second method summary, a generic promise of impact or an unsupported deployment claim.

Check the abstract independently of the main text. Define abbreviations again at first use in the body where the venue requires it. Define needed abbreviations, honor the verified word limit, and ensure the last sentence answers the opening problem. The opening draft can leave pending findings out. Reconcile every abstract result with the final tables and the conclusion. Include a resource statement only for a verified release when relevant.

## Introduction

Build the argument from application to research question. Adjacent moves may share a paragraph.

- **Operating need.** Identify the user, system or measurement constraint and its consequence. Explain why this sensing modality or technical route is suitable in that setting.
- **Existing solutions.** Introduce representative approaches by the information they exploit. Give credit for what each achieves. Keep the detailed comparison for Related Work.
- **Unresolved challenges.** Derive the specific gap from the signal, assumptions or observed failure. Explain what becomes ambiguous, costly or inaccurate and why a simple alternative is insufficient. Name the affected quantity.
- **Approach.** Introduce the proposed system and connect each central challenge to a design choice. Explain the mechanism at a level that motivates the later equations. Mention essential supervision and inputs. Avoid an inventory of blocks.
- **Contributions.** Where appropriate use a short numbered list. Each item states one technical advance, the problem it addresses and how readers can evaluate it. Make a dataset contribution only when its construction or verified availability is part of the work. Treat performance as evidence attached to a contribution.
- **Navigation.** Use a compact roadmap when customary in the author’s IEEE papers and helpful for the structure. Check all section references after layout.

Read the challenges and contributions side by side. Every promised advance needs a destination in the paper. Drop repeated motivation before cutting a material experimental condition.

## Related Work

Use the manuscript-wide [reference policy](citation-rules.md). Reserve space for original methods, metrics, datasets and baselines cited later. Reuse each verified work where it contributes evidence. Do not allocate the whole target to this section.

Choose the comparison axis that explains the design, such as output representation, measurement assumptions, supervision or deployment requirements. Introduce the axis through a technical observation. Organize subsections by approaches that solve the same subproblem.

Within a paragraph, start with the technical principle. Cite specific studies at the claims they support. Then compare how their inputs, labels, outputs or evaluation protocols affect the task. End with the design implication when it advances the argument. Avoid a sequence of author names and disconnected summaries. Use a compact comparison table only when several verified dimensions are hard to follow in prose.

Separate original published systems, public implementations and adaptations under a shared framework. Use the source's terminology and credit prior capabilities. Mark an unreported property as unreported. Define the remaining gap as a precise question under named conditions. Close with the design requirement that opens Method. Check priority claims against the closest verified work.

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

Use the [experiment and figure rules](experiment-and-figure-rules.md) and the study order agreed with the orchestrator. Reuse the existing evidence and artifact records. Write the following components at the level needed for reproduction.

1. **Testbed and data.** Describe the equipment, deployment, acquisition, participants, coverage and ground truth. Explain unequal coverage, alignment or exclusions where they affect comparisons. State applicable ethics and consent facts with the verified scope.
2. **Evaluation protocol.** Define what is held out, the unit of independence and how calibration, training, validation and test data are separated. Name information available at each step. Identify which estimates are averaged over samples, runs, subjects or environments.
3. **Models and metrics.** Define comparable baselines, controlled budgets, implementation differences and key settings. Explain each main metric's relation to the task. Give equations for unfamiliar measures, including denominator, direction and edge cases. State operating assumptions behind any cost claim.
4. **Main comparison.** State the question and setting. Give the most informative contrast with its reference and magnitude. Explain why the contrast matters. Use an adjacent qualitative example when it clarifies the metric. Leave the complete ranking in the table.
5. **Further evidence.** Test the next unresolved claim. For transfer separate data access from generalization. For ablation state exactly what changed, what was held fixed and which outcome responds. For sensitivity identify the useful range and uncertainty. Include a robustness or cost study only if it answers a claim.
6. **Interpretation.** Within each study move from protocol to observation to explanation. Label a plausible mechanism as such. When the cause is unknown explain the engineering consequence or the evidence needed to distinguish explanations. Report a counterexample where it changes the conclusion. Compare like quantities, schedules and populations.

For integrated Results and Discussion, place the interpretation beside the evidence. Avoid another section that repeats the same comparisons.

## Discussion and limitations

Start from the answer to the central question. Explain how the combined findings support or constrain the mechanism and relate to the closest prior work. Distinguish an observation from a proposed cause. Discuss deployment implications only under measured or explicitly stated assumptions. Identify the limitation that most changes how the result can be used, the particular inference it affects and, where useful, a concrete way to test it. Keep essential conditions with their claims. Use a separate discussion only when it contributes synthesis or the venue requires one.

## Conclusion

Return to the original engineering problem. Summarize the decisive design choice, the strongest verified comparison and its practical meaning in a compact paragraph. Keep the condition that changes the answer. Give a quantitative anchor when it improves recall. If relevant, end with one testable next step motivated by a specific result. Avoid a second abstract, a catalog of modules, generic promises or new results.

## Final reading

Read the title, abstract, last paragraph of the introduction, contribution list, main result captions and conclusion together. Check that each describes the same output, comparison family, access to labels, test population, metric and limitations. Apply the [English editing rules](../../academic-anti-defensive-writing/SKILL.md) to the affected text once. Keep the strongest sentence when two perform the same function.
