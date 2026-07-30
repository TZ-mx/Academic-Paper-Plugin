# Style Basis from User Papers

This reference summarizes recurring style patterns observed from the user's prior manuscripts. Use it to guide structure and logic, not to copy technical content.

## Abstract Pattern

The user's abstracts usually follow this chain:

1. State the application domain and why the sensing/recognition problem matters.
2. Identify limitations in existing methods or underexplored factors.
3. Introduce the proposed method or framework.
4. State the core technical components.
5. Report key quantitative results.
6. Mention public dataset availability when applicable.

The style is direct, engineering-oriented, and result-backed. Avoid purely promotional wording.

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

Each contribution must map to a method subsection and an experiment subsection.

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
- Frequent use of "To address this issue...", "Specifically...", "Experimental results demonstrate...".
- Quantitative results appear close to the claims they support.
- Practical constraints such as cost, deployment complexity, privacy, robustness, and real-world scenarios are emphasized.

Avoid:

- Disconnected literature review.
- Overly broad claims without experiments.
- Changing names for the same concept.
- Introducing a method module that is not evaluated or motivated.
