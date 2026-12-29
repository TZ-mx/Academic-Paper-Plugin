# Decisions in context

These are invented teaching examples. Borrow the reasoning, never the measurements, claims or labels. Choose the smallest edit that preserves meaning.

## Scope and study design

**Draft.** We do not claim that this detector works with every sensor.

**Edit.** The evaluation used two wrist accelerometers sampling at 50 Hz.

Use that edit only when the device count, placement and rate are known. If the preceding sentence already specifies them, delete the extra disclaimer. Keep any exclusion that changes the conclusion.

**Draft.** To ensure a fair comparison, we carefully considered possible differences in access to labeled data.

**Edit.** Each model used the same 40 labeled examples per class.

Identical budgets and identical examples are different controls. If only counts match, say “Each model used 40 labeled examples per class.” If allocation is unknown, ask about it outside the paper.

**Keep.** The test labels were never used for checkpoint selection.

A positive statement about the training set alone leaves this exclusion unresolved.

## Measurements and mechanisms

**Draft.** The result may potentially suggest that the narrower filter is able to reduce interference.

**Edit when interference was measured.** The narrower filter reduced the interference power by 3 dB.

**Edit when only detection error was measured.** Detection error fell from 8% to 6% with the narrower filter. Reduced interference may explain the change.

Use the second sentence only when a mechanism is supported by the signal model or independent observations. Report a decrease of two percentage points, or 25% relative to the original error. Keep the chosen quantity consistent throughout.

**Draft.** Unfortunately, our detector fails to lead on every metric, although it remains highly competitive.

**Edit.** The detector reduced median latency from 24 to 15 ms. Its recall was 0.91, compared with 0.94 for the baseline.

Keep the material exception with the main finding. A causal trade-off requires evidence linking the two changes.

## Null findings and physical limits

**Keep.** The difference in recall between the two receivers was not statistically significant.

This requires an actual test. An equivalence claim would require separate evidence. Preserve estimates and intervals if reported.

**Keep.** A single range measurement cannot uniquely determine a point in an unconstrained plane.

The negative states a geometric constraint. Replacing it with a vague possibility weakens the result.

## Flow and voice

**Draft.** It should be noted that packets arrive at irregular intervals. Therefore, we perform interpolation. Specifically, this step enables alignment with the reference samples.

**Edit.** Because packets arrive at irregular intervals, the alignment algorithm interpolates the measurements at the reference timestamps.

**Paper.** The noise floor, estimated from the training recordings, remained fixed during evaluation.

**Response to a reviewer.** We clarified in Section III-B which recordings were used to estimate the noise floor.

Keep revision history out of the paper. Preserve explicit exclusions, ethics and consent statements when they carry information.
