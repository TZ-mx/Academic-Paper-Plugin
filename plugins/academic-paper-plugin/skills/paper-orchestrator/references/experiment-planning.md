# Planning experiments with the manuscript

Use this when the author asks for a plan or when a new paper needs an evidence design. Work from supplied protocols and data. For a planning-only request keep the plan in the reply unless the author requests a file. In production reuse the existing claim, experiment, gap and artifact records. Do not create an additional specification or start training from this guide.

## Decide what needs testing

1. State the intended decision in one sentence. Identify the population, unit of generalization, inputs at inference, output, available supervision and operating constraint. Separate a deployment claim from what the evaluation observes.
2. Translate each proposed contribution into a falsifiable question. Ask which simpler explanation or comparator would change the conclusion. Combine questions that the same comparison can answer. Identify the smallest adequate set of studies.
3. Read the actual runs. Check data identity, configuration, split IDs, model selection, weights, preprocessing, measurement code and aggregation. Classify the evidence as sufficient, requiring re-analysis, requiring new data or runs, or outside the paper's scope. Use these categories for reasoning and keep the controller’s existing status values for storage.
4. Design the comparison before choosing favorable outcomes. Rank unresolved items by their effect on the central conclusion and cost. Prefer existing outcomes when protocols match. Re-score compatible predictions before proposing retraining. Retain negative findings. Distinguish planned work from completed results.
5. Return the plan to Song Paper. Each accepted claim needs a place in the introduction, a technical explanation, an experiment or analysis and a defensible concluding statement. Deliver the smallest useful plan for the task.

A compact working row can contain the question, comparator, sole intended change, fixed controls, primary outcome and direction, independent unit, evidence source, remaining gap and destination in the paper. Do not generate a table if one sentence is sufficient.

## Choose controls by claim

| Question | Comparison and check |
| --- | --- |
| Does the system work? | Include a simple reference and the closest credible alternative. Match the test population, available inputs and information budget. State departures from published systems. |
| What causes the gain? | Replace or remove one mechanism with a viable alternative. Match training and selection. If capacity or compute changes, report it and limit attribution. |
| Does training transfer? | Separate pooled, held-out person, setting, session and time protocols as appropriate. Contrast source initialization with a matched target-only run when claiming a source effect. Forbid target labels in a zero-label protocol. Count calibration and model-selection labels separately. |
| Is an effect reliable? | Define the independent unit before averaging. Match folds and seeds when possible. Report the relevant uncertainty, including exceptions. Adjacent frames from one recording do not create independent participants. |
| Does it work in deployment? | Distinguish parameter counts, operations, measured latency, preprocessing and lookahead. Specify the inference path, device, precision, batch size and measurement unit. Include these only when relevant. |
| Does a visual result support the metric? | Fix sample IDs, display coordinates and preprocessing across rows. Identify illustrative or selected cases. Include an informative failure when it changes interpretation. |

## Keep comparisons interpretable

- For time series, check overlap of raw support across splits, context and interpolation, fitted statistics and information used for stopping. Record what happens before and after model lock.
- Choose an established metric that measures the stated output. For a task-specific measure state the formula, handling of empty cases, scale, direction and aggregation. Disclose any alignment or normalization that removes an error source. Compare the corresponding unaligned result when spatial accuracy is a claim.
- If a headline finding reverses across groups, describe the conditions of the reversal. Limit an aggregate claim to the tested estimand. Distinguish relative percent change from a difference in percentage points.
- Separate essential evidence from useful optional studies. When the author closes experimentation, preserve the results, identify a narrower interpretation if necessary and stop. An audit, plan or edit alone grants no authorization to launch runs or publish project data.
