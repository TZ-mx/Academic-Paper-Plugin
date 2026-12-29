# IEEE Journal LaTeX Template

This directory is the bundled default template for an IEEE journal manuscript.
Use `python "<plugin-root>/scripts/paper_plugin.py" prepare "<paper-root>"` to install the four working files directly in the selected folder. Edit the returned entry. Preserve the paired comment markers when tracking formal stages.

The files serve these purposes:

- `main.tex`: sanitized IEEE manuscript structure with instructional prose;
- `ref.bib`: empty bibliography database for verified references;
- a visible LaTeX-only `NON-SUBMISSION PLACEHOLDER` that cannot be mistaken for evidence;
- `IEEEtran.cls`: IEEE journal document class;
- `IEEEtran_test.bst`: bibliography style supplied with the source template.

The `\author` block intentionally preserves the complete IEEE title-page
footnote structure in sanitized form:

- author names and `\IEEEmembership` markers;
- funding sources, grant numbers, and the corresponding author;
- affiliations, postal addresses, and author email;
- verified data and code availability locations.

Replace every bracketed placeholder with verified manuscript information.
Delete an inapplicable statement instead of inventing content. Keep the
`\thanks` commands inside `\author` so IEEEtran renders them as title-page
footnotes.

Replace all instructional text before submission. Do not put predicted or
placeholder numerical results into the manuscript. For a non-IEEE venue,
obtain the official template from the venue and use a separate official working package instead of adapting this IEEE class.
