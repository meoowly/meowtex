# Guide: citation and formatting styles

## Which option to use

| The person asks for | Template | Options |
|---|---|---|
| "APA style" (paper, essay, thesis in psychology or education) | `apa` | `format=apa, citations=apa` |
| IEEE article | `ieee-article` | IEEEtran class, `\bibliographystyle{IEEEtran}` |
| Vancouver (health sciences) | `report` or `thesis` | `citations=vancouver` |
| Chicago author-date (humanities, history) | `report` or `thesis` | `citations=chicago` |
| ISO 690 (many European universities) | `report` or `thesis` | `citations=iso690` |
| Harvard | `report` or `thesis` | `citations=harvard` |
| "Numbered", no specific style | `report` | `citations=numeric` |

`format=apa` changes the whole page (Times 12, double spacing, 2.54 cm
margins, APA headings, student title page). `citations=` only changes
citations and bibliography. They can be combined.

If they ask for their university's guide and it is not on the list, start
from the closest style, adjust margins, line spacing and font, and say what
you assumed.

## Citing

```latex
\addbibresource{references.bib}   % in the preamble
...
\textcite{garcia2024} showed ...   % narrative: García (2024) showed
... as seen before \parencite{garcia2024}.   % (García, 2024)
... \parencite[p.~12]{garcia2024}             % with a page
\printbibliography                 % where the bibliography goes
```

In IEEE (BibTeX): `\cite{key}` and at the end
`\bibliographystyle{IEEEtran}\bibliography{references}`.

## The .bib file

| Type | For | Minimum fields |
|---|---|---|
| `@article` | journal article | author, title, journal, year, volume, pages, doi |
| `@book` | book | author, title, publisher, year |
| `@incollection` | book chapter | author, title, booktitle, editor, publisher, year, pages |
| `@inproceedings` | conference paper | author, title, booktitle, year, pages |
| `@thesis` | thesis | author, title, institution, year, type |
| `@online` | web page | author or organization, title, url, urldate, year |
| `@report` | technical report | author, title, institution, year, number |

Rules:

- Authors separated by `and`: `author = {García López, Ana and Smith, John}`.
- Organisations in double braces: `author = {{World Health Organization}}`.
- Capitals that must be kept, in braces: `title = {{LSTM} networks in {Spain}}`.
- Include the DOI when there is one; APA and IEEE show it.

## References from DOIs

If the person gives DOIs (or `https://doi.org/…` links), do not write the
entry by hand:

```bash
python3 <skill>/scripts/doi.py 10.1038/nature14539 10.1109/CVPR.2016.90 --bib references.bib
```

It queries the official metadata (doi.org and Crossref), protects acronyms
with braces, puts `--` in page ranges and generates keys such as
`lecun2015deep`. It does not duplicate a DOI already in the `.bib`. With
`--format bibtex` it uses classic BibTeX fields (`journal`, `year`, `month`)
for `IEEEtran` or natbib. It needs the network; if there is none, say so
and ask for the details of the reference.

## References from Zotero, Mendeley, EndNote…

If the person keeps the sources in a reference manager, bring them in
instead of retyping them:

```bash
python3 <skill>/scripts/bib.py import library.json refs.ris --bib references.bib
python3 <skill>/scripts/bib.py zotero --list                       # Zotero 7 running here
python3 <skill>/scripts/bib.py zotero --collection "Thesis" --bib references.bib
```

- `import` reads CSL-JSON (Zotero, Mendeley, Paperpile: *Export → CSL
  JSON*), `.bib` (Better BibTeX, JabRef) and `.ris` (EndNote, databases).
- Citation keys from the manager are kept, so existing `\cite` commands keep
  working. A key that already names another entry gets a letter, and the
  script says so.
- A work already in the `.bib` (same DOI, or same title and year) is left
  out, and the script names the key to cite instead.
- `zotero` reads the desktop app through its local API, on this computer
  only. The person must enable *Settings → Advanced → Allow other
  applications on this computer to communicate with Zotero*. If Zotero is
  closed (exit 3), ask for a CSL JSON export instead.

## Citation coverage

Before handing in anything with references, run:

```bash
python3 <skill>/scripts/bib.py coverage main.tex
```

It reports:

- citations without an entry, and entries never cited;
- the same work under two keys;
- missing required fields, articles without a DOI or URL, and entries
  without a year;
- sections with at least 150 words of prose and no citation (conclusions,
  acknowledgements and abstracts are not counted);
- a source that carries more than a quarter of all citations;
- the age of the sources (oldest, newest, median, share from the last five
  years).

Exit code 1 means a missing entry or a duplicate. Fix those, then mention
the rest to the person: whether a section needs sources is their call.

## Never invent references

Use only the sources you are given. If the person asks to "add a
bibliography" without giving sources, ask for them or offer to look for
them and have them confirmed. An invented reference in academic work is a
serious problem for whoever submits it.

## Common errors

- **Citations shown as `[?]` or a bold key:** the `.bib` does not have that
  key or Biber was not run. `compile.py` runs Biber on its own; check the
  key.
- **"Empty bibliography":** `\addbibresource` is missing or there is no
  citation.
- **Odd characters in the bibliography:** save the `.bib` as UTF-8.
- `scripts/review.py` compares the citations with the `.bib`: missing keys,
  duplicate keys, uncited entries and missing required fields;
  `bib.py coverage` goes further (see above).
