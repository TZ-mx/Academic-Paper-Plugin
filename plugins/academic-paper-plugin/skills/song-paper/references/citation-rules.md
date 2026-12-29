# Citation Rules

## Search and Verification Workflow

Use domain and venue sources for discovery. Use `nature-citation` only when the author requests Nature/CNS restrictions. Begin verification at the following address when available.

`https://scholar.google.com.hk/?hl=zh-CN`

If Google Scholar blocks automated access or requires additional verification, use legitimate metadata or publisher sources instead, such as DOI landing pages, IEEE Xplore, ACM Digital Library, Springer, Elsevier, Crossref, DBLP, Semantic Scholar, arXiv, PubMed, or the official conference/journal page. Do not use unauthorized full-text mirrors as the verification source for manuscript references.

For each candidate reference:

1. Search the exact title in Google Scholar.
2. If Google Scholar is unavailable, search the exact title or DOI in one of the legitimate fallback sources above.
3. Confirm that the title, authors, year, venue, volume/issue/pages, and DOI match.
4. Prefer the publisher, DOI, arXiv, IEEE, ACM, Springer, Elsevier, Nature, Science, Cell, DBLP, Semantic Scholar, Crossref, or official conference page when available.
5. Record only verified references in `ref.bib`.

Do not cite a paper that cannot be verified.

## Reference Selection

For a full-length engineering paper, the author often uses 30–38 references. Treat this as a planning range. Follow the venue and include the sources needed to support the actual claims.

Selection priority:

1. Recent 5-year papers closely related to the topic.
2. SCI Q1/Q2 journals, Nature/Science/Cell family, IEEE/ACM top journals, and recognized top conferences.
3. Classic or foundational older papers only when they define a method, dataset, theory, or task that the paper depends on.
4. The user's own prior work only when it is technically necessary and not excessive.

Avoid low-quality, weakly related, unverified, or inflated citations.

## Placement Logic

References must support specific claims:

- Background claims need representative survey or application papers.
- Methodology claims need technical papers on the method class.
- Dataset or benchmark claims need original dataset/benchmark papers.
- Comparison baselines need original method papers.
- Limitation or gap claims need citations showing what existing work did not solve.

Do not place multiple citations after a sentence unless each citation supports that sentence.

## BibTeX Rules

Save references in the LaTeX project file:

`ref.bib`

BibTeX entries should include:

- `title`
- `author`
- `journal` or `booktitle`
- `year`
- `volume`, `number`, `pages` when available
- `doi` when available

Use stable citation keys, preferably:

`FirstAuthorYearShortTopic`

Example:

```bibtex
@article{Wang2024WiFiSensing,
  title = {...},
  author = {...},
  journal = {...},
  year = {2024},
  doi = {...}
}
```
