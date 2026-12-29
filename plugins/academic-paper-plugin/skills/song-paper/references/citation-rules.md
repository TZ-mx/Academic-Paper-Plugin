# Selecting and verifying references

Use this policy for the paper's bibliography, including when a specialist recommends sources. For a search, give only the requested results. For an audit, report findings without editing. For a language or format pass, preserve the cited works unless the author also requests a reference change.

## Set a working target

- Plan **30 distinct cited works for a complete research paper**. Count each work once across the manuscript. Exclude unused library records, repeated citations, uncited entries and duplicate versions. A short passage, a search result list or a targeted edit has no manuscript-wide quota.
- Read the author's instructions, project notes and verified venue limits first. A requested count or range replaces the default. If it conflicts with a hard venue limit, explain the conflict and ask which submission plan to use. If useful at intake, ask once with other questions, “全文默认约 30 篇。对数量、年份、分区体系或会议目录有特别要求吗？” Proceed with the default when there is no material conflict. Do not interrupt writing for an optional preference.
- Adjust for article type, length and actual coverage. Stop when each material external claim has suitable evidence. Add relevant sources for uncovered claims. Remove redundant support from the manuscript, preserving original attribution and counterevidence. Keep the author's library intact. A defensible 27 or 33 can be complete. Never use padding, artificial deletion or uncited entries to hit a number.

## Select by contribution to the paper

1. Identify the specific question each source must answer. Search using task, modality, output, supervision and evaluation conditions. Use the author's papers, Zotero, scholarly indexes and citation trails for leads. Search beyond the provided list when the task calls for new literature. Use the Nature/CNS specialist only for an explicitly restricted search.
2. Among comparably direct, credible sources, prioritize **high-quality first- and second-tier journals and leading conferences in the field**. Prefer recent work from the last five years for current comparisons. Retain original method, dataset, benchmark, metric, theory and standard references regardless of age or ranking. Include the strongest competing work and material counterexamples. Apply the same relevance test to self-citations.
3. Honor the requested ranking system. Keep CAS zones 1 and 2 distinct from JCR Q1 and Q2. For a ranking claim record the system, edition, category or subject, applicable tier and authoritative source. For a conference verify the field, year, venue and track against the proceedings and any required list. Distinguish main-track articles from workshop papers, abstracts and demonstrations. Unconfirmed rankings remain unclassified. Clarify the system only if it changes eligibility. Publisher brand, citation counts and search rank cannot establish a tier.
4. Use surveys for context and the original research for specific findings. In Related Work compare like tasks and protocols. Cite the original method when adapting a baseline and identify the adaptation. Cite each source next to the exact claim it supports. Narrow statements to the evidence available.

## Verify each work before citing it

1. **Identity.** Open the canonical article, publisher record or official proceedings. For a DOI, resolve it and compare the registered record with the publication. Check the exact title and subtitle, author list and order, source, year, publication type, volume, issue, pages or article number when applicable. Confirm early access versus the version of record. For works without a DOI, use a stable official record or proceedings URL. Use preprints only where appropriate, clearly identified as such. Resolve duplicate versions to the cited edition.
2. **Publication status.** Check the publisher's notices, updates and any linked correction, retraction or expression of concern. Read the applicable corrected version. Exclude withdrawn or retracted work as supporting evidence. A notice or an unresolved conflict requires inspection. An empty database field gives no assurance of current standing.
3. **Support.** Read the relevant abstract or passage. For quantitative, comparison, mechanism, scope, novelty or limitation claims, inspect the exact method, result, table or figure. Record the location and distinguish direct, partial, background and limiting evidence for each use. Adjust the wording to match partial support. A limiting result supports a statement of the actual boundary. A title, search snippet, plausible DOI, metadata match or generated summary alone is insufficient.
4. **Disposition.** Only verified items enter formal citations. Keep unresolved material in the search notes or existing citation seeds. If verification is unavailable, use an accessible verified source, narrow or omit the unsupported claim, or identify the specific missing record to the author. Do not invent any paper, missing field, quotation, ranking or verification result. During review, flag existing suspect entries without silently deleting them.

## Verify and deliver

For registered DOIs, use the controller's read-only lookup when online verification is authorized. It sends only the supplied DOI identifiers to [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) and returns metadata, a record digest and [update notices](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/). It cannot establish that a claim is supported. A failed lookup leaves the record unresolved until an authoritative source is checked.

~~~powershell
python "<resolved-plugin-root>/scripts/paper_plugin.py" lookup-doi <doi> [<doi> ...]
~~~

Reuse the project's bibliography and stable keys. For new formal projects use `ref.bib`. Copy fields from the verified record and leave unavailable optional fields absent. Preserve author order, accents, technical capitalization and the version of record. For the single-file IEEE workflow, run `python "<resolved-plugin-root>/scripts/paper_plugin.py" references "<paper-root>"` for a local count and key check after compiling. For formal production use the [citation record contract](../../paper-orchestrator/references/stage-contracts.md#citation_verification). A local edit needs no formal ledger.

Check the compiled references against actual citations, including captions and tables. Resolve duplicate works, missing keys, incorrect DOI assignments, uncited padding, stale records and missing attribution. When references are the requested deliverable, report the distinct count, any meaningful adjustment and unresolved cases briefly. Keep ranking and verification notes outside the manuscript.
