# Style Basis from User Papers

This reference summarizes recurring style patterns observed from the user's prior manuscripts. Use it to guide structure and logic, not to copy technical content.

## Abstract Pattern

Use the [five moves](section-framework.md#abstract). The author's sensing papers typically open with an engineering application, pinpoint the measurement or deployment problem, introduce a concrete solution and tie the operating conditions to a quantitative finding. In a comparison paper, the final sentence can identify which approach suits each setting. In a system paper, it can relate task performance to the measured deployment constraint.

## Introduction Pattern

Common paragraph order:

1. Broad application background such as ITS, smart cities, elderly care, or practical sensing needs.
2. Existing technology categories and their practical limitations.
3. Motivation for wireless sensing or WiFi/CSI/RSS-based sensing.
4. Specific unresolved challenges.
5. Proposed framework/method and why it addresses the challenges.
6. Numbered contributions.
7. Paper organization.

The introduction should make the proposed method feel necessary, not merely incremental.

## Contribution Pattern

Contribution bullets should be concrete:

- Dataset construction or public release.
- New framework, algorithm, module, or theoretical analysis.
- Clarification of relationships among signal features, scenarios, or performance.
- Quantitative performance, robustness, deployment, or efficiency evidence.

Map each contribution to a method, experiment, analysis or verified resource that establishes it. Use the author’s own examples for voice, without transferring a study design or a scientific claim from another paper.

## Section Structure Pattern

Observed section structures include:

- `Introduction`
- `Related Work` or `Theoretical Analysis`
- `Preliminaries` or `Theoretical Analysis`
- `Implementation`
- `Experimental Results and Analysis` or `Experimental Validation and Performance`
- `Conclusion`

Subsections usually use descriptive technical titles, such as system overview, data collection, preprocessing, model design, experiment setup, dataset description, performance comparison, robustness analysis, and limitations.

## Writing Style

Preferred style:

- Clear technical claims.
- Moderate sentence length.
- Use familiar transitions such as “To address this issue” at a genuine change of direction. Prefer a concrete subject and verb when the link is already clear. Vary rhythm and sentence lengths without varying established names.
- Quantitative results appear close to the claims they support.
- Practical constraints such as cost, deployment complexity, privacy, robustness, and real-world scenarios are emphasized.

Avoid:

- Disconnected literature review.
- Overly broad claims without experiments.
- Changing names for the same concept.
- Introducing a method module that is not evaluated or motivated.
