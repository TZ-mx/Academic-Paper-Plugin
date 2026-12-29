---
name: academic-anti-defensive-writing
description: Edit English scientific prose for direct claims, natural flow and calibrated uncertainty. Use for removing defensive disclaimers, stacked hedges, reviewer-facing prose or overclaims in papers, captions and abstracts, including 英文论文去防御性写作、减少套话、保留证据边界. Distinguish a requested audit from a rewrite.
license: MIT
---

# Academic English editing

Write for the scientist trying to use the result. Preserve what the authors measured, what they infer and what remains uncertain. A sentence that is already precise can stand.

## Work within the request

- **Draft or revise.** Apply the checks below as you write. For an existing paragraph, keep its technical point and the author's useful wording. Keep the manuscript in English. For a pasted excerpt return the requested text directly. For a LaTeX file follow the [project entry rules](../song-paper/SKILL.md#first-action-for-manuscript-writing) once and edit in place.
- **Audit only.** Leave files intact. Cite the location, explain the change in meaning or readability and give a replacement for each material issue. Stop when the remaining wording is defensible. No default score or quota.
- **Response letter.** Address the actual comment, what changed and where. Move the verified fact into the manuscript. Keep thanks, explanations of the revision process and replies to objections in the letter.
- **Inside the plugin.** Use the section purpose, terminology and comparison set supplied by Song Paper. This is the English pass on that text, including after translation. Return to the caller without reopening intake, planning, experiments or review. Respect an explicit request for a different voice, output form or edit scope.

## Edit in both directions

1. Read the paragraph, its local evidence and the sentence it leads into. For consequential claims, identify the subject, outcome, comparator, direction, magnitude, units, population, conditions, and source. Reuse existing records. A mental check is enough for one sentence.
2. Decide what each qualification contributes. Would deleting it change who or what was evaluated, how a reader could reproduce the work, or whether the conclusion holds? Keep that information close to the claim. When the reader can already infer the qualification, remove the repetition. If the main claim is too broad, narrow the claim itself instead of appending a disclaimer.
3. Lead with the physical constraint, operation or finding. Give the comparison and numbers together. Explain a mechanism only to the degree that the design tests it. Prefer one well-chosen verb to a cluster of modals. A measured difference can be stated directly even when its cause remains uncertain.
4. Read consecutive sentences together. Connect familiar information to the next new point. Combine choppy steps with the same subject when that clarifies the operation. Split a sentence when the comparison changes. Vary sentence structure while keeping the same names for the same technical objects. Remove a closing summary if it simply repeats the numbers.
5. Compare the revised claim with the original and its evidence in both directions. Check for lost conditions or negative results, newly implied causation, enlarged populations, new claims of priority, significance or equivalence, and changed reference groups. Restore any lost distinction. Flag an unresolved technical contradiction separately. Leave the science and protocol unchanged during a language edit.

## Decisions that matter in scientific English

Apply Song Paper's [voice and length](../song-paper/references/section-framework.md#voice-and-length) and [naming rules](../song-paper/references/section-framework.md#method-and-comparison-names) when drafting, polishing or proposing manuscript edits. Give the method, data or result a natural active verb. Use passive voice selectively. Remove repetition and development history. Retain the details that establish how the method works and whether evaluation was independent.

| Signal | Editorial decision |
| --- | --- |
| “We tried eight configurations and selected E3.” | Give the training procedure in Methods and the controlled contrast in Results. For example, “Source pretraining initializes the network. Fine-tuning updates all layers on the target recording.” Identify any evaluation data that also informed protocol development. |
| “E3 outperformed E4.” | Identify the changed factor and the matched conditions. For example, “With the same target labels and update budget, initializing all layers from the source model yielded higher mean IoU than initializing only the decoders.” Verify the measure and direction before using the comparison. |
| “We do not claim…”, “This does not imply…”, “cannot be generalized…” | Name the tested setting and time horizon. Keep an exclusion when its removal permits a material misreading. |
| “For a fair comparison…”, “It should be noted…”, “To avoid misunderstanding…” | Give the actual control, selection rule or fact. Drop the announcement. |
| “might possibly suggest”, “appears to potentially” | Identify which inference is uncertain. Use a single appropriate qualifier for that inference. |
| “only achieves”, “unfortunately”, “still encouraging” | Report the size and direction of the difference. Keep **only** if it restricts inputs, labels, eligibility or access. |
| “proves”, “robust”, “consistently”, “significantly”, “all” | Check the exact test, uncertainty, comparator and exceptions. Give the observed effect where the broader statement lacks support. |
| “cannot”, “no”, “without”, “did not” | Retain genuine impossibility, exclusions, null findings and missing evidence that affect inference. Absence of evidence, a negative effect and equivalence are distinct findings. |

Use the [English examples](references/english-edits.md) for difficult cases. For section structure use the [author's framework](../song-paper/references/section-framework.md). This skill never changes the study objective, recasts a post hoc finding as a primary outcome, or removes a material counterexample to improve the story.

## Check the finished passage

Read it once as a researcher deciding what the study found and once as a researcher trying to repeat it. Preserve numbers attached to the right methods, denominators, units, polarity, uncertainty, split names, exceptions, technical terms, math, citations, cross-references and labels. Check headline claims against the Results and Conclusion when an edit affects more than one section. Keep author queries and editorial reasoning outside the manuscript. For file edits report the changed scope and any unresolved scientific issue briefly.
