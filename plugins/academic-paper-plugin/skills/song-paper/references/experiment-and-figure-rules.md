# Experiments and Result Figures

## Design the result sequence

Start with the experimental setup. Introduce the dataset and its recording or collection conditions, key training settings, splits, and metrics. For sensing studies, use a compact coverage table when the subject or scene distribution matters. Give key settings in a separate table only when it improves readability. Use a scenario plate when authentic views clarify the setup. Reuse the corresponding Method reference for preprocessing details.

Order the studies to match the contributions. A useful sequence is the main comparison with complexity where relevant, transfer or robustness, sensitivity, strategy comparisons, and ablation. Choose studies that validate claims or design choices. For each study, write three parts in order:

1. State the question, dataset, split, comparison, controlled factors, and relevant metrics.
2. State the main result and point to the table or figure. Report the comparisons needed for the claim.
3. Explain a supported mechanism or the practical meaning of the observed difference. Use a qualified interpretation for an association. Report the finding directly if the evidence leaves its cause open.

Place qualitative comparisons with the quantitative results for the same protocol. Use the same methods, order, conditions, and canonical names across paired figures when the comparison supports them. Captions identify the scenario, metric direction and scale, uncertainty, or sampling rule needed to read the artifact.

## Choose a form for each comparison

| Reader's task | Form |
| --- | --- |
| Look up exact metrics, model costs, dataset coverage, or the comparison of training strategies | A compact LaTeX table |
| Compare method-by-condition values across scenes or subjects | An annotated heatmap with a sequential scale and shared limits for meaningfully comparable panels |
| See sensitivity to an ordered variable | A line figure with the actual spacing of the settings. Group compatible metrics. Use separate panels for different units or scales |
| Compare each ablation to one reference | Horizontal paired bars or dots for signed changes, optionally with aligned exact values for other metrics |
| Inspect stability across runs or subjects | A distribution or paired plot when individual observations exist. Report the aggregation unit and sample count |
| Inspect reconstruction or prediction quality | A frame or sample grid with the reference first, the methods in rows, shared sample IDs in columns, and concise condition labels |

Use each artifact for a different reading task. Annotate a heatmap with exact values or supply a table, depending on which preserves readability. For absolute and delta metrics, identify the reference and sign, and distinguish percentage points from percentages. Report mean and dispersion only when the underlying observations support their calculation. Report metric-specific winners, ties, and trade-offs honestly.

For sequences, use representative actions or events sampled from the reference. Select meaningful changes and give frame IDs or timestamps. Match the reference and prediction inputs across methods, with the same crop, display range, and rendering. Use sparse headers and light divider lines. Keep raw results, source run identifiers, and figure assets traceable.

## MATLAB output

Generate every experimental figure in MATLAB, including scene plates, annotated heatmaps, curves, ablations, and qualitative grids. Use real measurements and actual image assets. Use `matlabcode/` (or the project’s existing equivalent), one executable `<figure>.m` entry point per figure, and PDF/PNG outputs sharing that base name. A shared style helper and data or asset files may support several scripts. Resolve paths relative to the script. Make dimensions, scales, categories and units explicit. Prefer vector PDF for lines and text, and preserve resolution for image content. Generate the final figure through the script. Verify it both alone and in the compiled paper.

For a new paper without a style helper, adapt [the MATLAB style function](../assets/paper_figure_style.m). Use a white background, dark labels, fine neutral rules, and restrained blue, teal, and warm accents. Keep method colors and order across comparable panels. Use marker or line style as well as color. For heatmaps, use a luminance-ordered palette with readable cell labels. Apply the venue’s type sizes and inspect the export at its final manuscript width. Retain the `.m` files and source data or asset mappings for every exported figure.

## LaTeX tables

Use `booktabs` rules and no vertical divisions. Align numeric columns at the decimal with `siunitx` or an equivalent venue-compatible format. Use consistent precision within a column, short headers with units or metric direction, and concise notes for definitions and statistics. Group closely related conditions only when the grouping clarifies the comparison. Highlight verified best values by metric and direction. Keep the table to the fields needed to read the experiment. Give it enough width for labels and values, then inspect the compiled layout.

## Demo mode

Follow the controller's evidence rules. Keep missing results as `TBD: EXP-*` structure in the watermarked Demo. Trace every number, image, uncertainty estimate, and comparison in a formal artifact to its verified inputs.
