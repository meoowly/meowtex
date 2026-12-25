# Guide: papers for a venue, and moving a paper between venues

## Templates

| Venue | Template | Class and bibliography | Notes |
|---|---|---|---|
| IEEE conferences | `ieee-article` | `IEEEtran`, `IEEEtran.bst` | Two columns. |
| ACM proceedings | `acm-article` | `acmart` sigconf, `ACM-Reference-Format` | Two columns. `acmsmall` for journals. `review,anonymous` for blind review. |
| Springer LNCS, LNAI, CCIS | `lncs-paper` | `llncs`, `splncs04` | One column. The layout must not be changed. |
| Elsevier journals | `elsevier-article` | `elsarticle`, `elsarticle-num` | `preprint,12pt` to submit, `5p` for a two-column look. |
| NeurIPS (a start for ICML, ICLR) | `neurips-paper` | the official `.sty` of the year, `plainnat` | Stand-in below. |
| Any other journal | `article-2col` or `report` | meowTeX | Use the journal's own class if it has one. |

Always ask for, or look up, the call for papers. It sets the page limit
(and whether references count), anonymity, the template year and extra
sections such as checklists, highlights or CRediT statements.

## The NeurIPS style file

The official style changes every year and TeX Live does not ship it. Ask
the person to download it, or download it yourself if you have network
access. Put `neurips_YYYY.sty` next to `main.tex` and set `\venuestyle` to
its name.

Until then the paper compiles with `meowtex-mlconf`. It has the same page
size, and every page says "Do not submit". `review.py --final` refuses it.

The official options are:

- no option: anonymous submission;
- `preprint`: arXiv, with authors;
- `final`: camera-ready.

## ACM fonts

`acmart` wants Linux Libertine, Inconsolata and newtx, which are in
`texlive-fonts-extra`. Without them it falls back to Computer Modern and
warns. That is fine for drafts, but not for the camera-ready version.
`scripts/doctor.py --for venues` checks for these fonts.

## Moving a paper to another venue

```bash
python3 <skill>/scripts/venue.py paper/main.tex --to lncs           # writes paper-lncs/
python3 <skill>/scripts/venue.py paper/main.tex --to acm -o acm-version --json
python3 <skill>/scripts/venue.py --list
```

It reads the title, authors (name, affiliation, e-mail), abstract,
keywords, acknowledgements, body and bibliography. It then writes them in
the target's form: `\IEEEauthorblockN`, `\affiliation{\institution…}`,
`\inst`/`\institute`, `\author[a]`+`\affiliation[a]`, `\And` blocks, or
`\thanks`.

It also changes:

- the bibliography style;
- citation commands the target lacks: `\citet`/`\textcite` and friends
  between natbib and biblatex, or `\cite` for IEEE and LNCS;
- `figure*` and `table*` when the target has one column;
- `\IEEEPARstart`.

It copies the whole folder (figures, `\input` files, the `.bib`). When the
paper used `meowtex` it adds `siunitx`, `tabularx`, `enumitem` or `tikz` if
the body needs them.

After converting:

1. Compile it (`compile.py`) and check it with `qa.py`. Two-column targets
   squeeze wide tables and one-column targets leave small figures.
2. Go through `todo` with the person. It lists what could not be carried
   over and what the venue needs: CCS concepts, rights block, highlights,
   checklist, running heads.
3. With a page limit, run `review.py --final --pages N`.
