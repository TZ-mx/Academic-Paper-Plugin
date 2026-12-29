# Paper type: methods

A methods paper proposes a technique and must convince the reader it works, is reproducible, and is better than alternatives under a fair test.

## Argument chain

`task / problem -> limits of existing methods -> proposed method -> evaluation showing advantage -> reproducibility evidence -> boundary`

## LaTeX workflow

Use the [song-paper LaTeX workflow](../../../../song-paper/SKILL.md#first-action-for-manuscript-writing). Draft title and abstract, introduction and related work together from verified evidence. Write Method separately, followed by experiments, interpretation and conclusion. Cross-check opening claims against the final results. For a targeted edit, revise only the requested content.

## Results section discipline

In a methods paper, Results must answer:

- Is it more reliable?
- Is it faster / cheaper / smaller?
- Does it require fewer resources or data?
- Is the comparison fair and reproducible?

Bare "we obtain higher accuracy" without baseline + setup + statistical handling is insufficient.

## Methods section depth

Be explicit about:

- axioms, conditions, and assumptions
- hardware and software environment
- mathematical derivations
- evaluation protocol: datasets, baselines, metrics, splits, hyperparameters
- failure modes and out-of-scope conditions

When drafting a method, also open `references/method.md` for module-motivation and three-elements patterns.
