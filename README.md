<div align="center">

**English** · [Español](README.es.md)

<img src="docs/img/cover.jpg" width="640" alt="A cat resting on a page marked m, among books, an inkwell and a cup">

# meowTeX

**Professional LaTeX documents in any language, with a compilation engine that does the thinking for you.**

Understated templates for work, university and research, citation styles
(APA, IEEE, Vancouver, Chicago, ISO 690…) ready to use, and a *skill* for
Claude, Codex, Gemini and other AI assistants that writes and compiles your
documents.

[![Build and test](https://github.com/meoowly/meowtex/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/meoowly/meowtex/actions/workflows/build.yml)
![LaTeX](https://img.shields.io/badge/LaTeX-pdf%20%7C%20Xe%20%7C%20Lua-1F3A5F)
![Languages](https://img.shields.io/badge/languages-es%20en%20pt%20fr%20de%20it%20ca%20ru%20ar%20%E2%80%A6-2E6DA4)
![License](https://img.shields.io/badge/license-MIT-5F6368)

</div>

---

> Everything in meowTeX is in English: package options, commands,
> environments, script flags, messages, templates and examples
> (`language=en`, `\cventry`, `\begin{code}`, `--output`). Your documents can
> be written in any language with `language=`.

## Templates

Templates grouped by what they are for. Every one compiles as is and takes the same language, font and palette options.

[Academic and research](#academic-and-research) · [Teaching and study](#teaching-and-study) · [Career](#career) · [Business and administration](#business-and-administration) · [Presentations and posters](#presentations-and-posters)

### Academic and research

| Template | Use it for | Based on |
|---|---|---|
| [`report`](skills/meowtex/templates/report/main.tex) | Technical or business reports: title page, contents, tables, charts and callout boxes. | `article` + `meowtex` |
| [`thesis`](skills/meowtex/templates/thesis/main.tex) | Bachelor's, master's or PhD thesis: front matter, bilingual abstract, chapters, bibliography, appendices. | `report` + `meowtex` |
| [`apa`](skills/meowtex/templates/apa/main.tex) | Academic paper with **APA 7 formatting and citations** (student title page, double spacing, APA headings). | `article` + `meowtex` |
| [`ieee-article`](skills/meowtex/templates/ieee-article/main.tex) | Conference paper with the **official IEEEtran class** and IEEE references. | `IEEEtran` |
| [`acm-article`](skills/meowtex/templates/acm-article/main.tex) | ACM proceedings paper with the **official acmart class** (sigconf; review and anonymous options). | `acmart` |
| [`lncs-paper`](skills/meowtex/templates/lncs-paper/main.tex) | Springer LNCS / LNAI / CCIS proceedings paper with the **official llncs class**. | `llncs` |
| [`elsevier-article`](skills/meowtex/templates/elsevier-article/main.tex) | Elsevier journal article with the **official elsarticle class** (preprint or journal layouts). | `elsarticle` |
| [`neurips-paper`](skills/meowtex/templates/neurips-paper/main.tex) | NeurIPS paper: uses the year's official style file, or a marked stand-in until you add it. | `neurips_YYYY` / `meowtex-mlconf` |
| [`article-2col`](skills/meowtex/templates/article-2col/main.tex) | Generic two-column journal or conference article with a full-width abstract and wide figures. | `article` + `meowtex` |
| [`lab-report`](skills/meowtex/templates/lab-report/main.tex) | Lab report: objective, method, data table, plot with a least-squares fit, uncertainty and conclusions. | `article` + `meowtex-charts` |
| [`book`](skills/meowtex/templates/book/main.tex) | Two-sided book: title, copyright and dedication pages, parts, chapters, appendix; running heads by page side. | `book` + `meowtex` |

<table>
  <tr>
    <td align="center"><img src="docs/img/academic/report.webp" width="170" alt="Report title page"><br><sub>report</sub></td>
    <td align="center"><img src="docs/img/academic/report-inside.webp" width="170" alt="Report inner page"><br><sub>report (inner page)</sub></td>
    <td align="center"><img src="docs/img/academic/thesis.webp" width="170" alt="Thesis title page"><br><sub>thesis</sub></td>
    <td align="center"><img src="docs/img/academic/thesis-chapter.webp" width="170" alt="Thesis chapter"><br><sub>thesis (chapter)</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/academic/apa.webp" width="170" alt="APA paper"><br><sub>apa</sub></td>
    <td align="center"><img src="docs/img/academic/ieee-article.webp" width="170" alt="IEEE paper"><br><sub>ieee-article</sub></td>
    <td align="center"><img src="docs/img/academic/article-2col.webp" width="170" alt="Two-column article"><br><sub>article-2col</sub></td>
    <td align="center"><img src="docs/img/academic/lab-report.webp" width="170" alt="Lab report"><br><sub>lab-report</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/academic/book.webp" width="170" alt="Book title page"><br><sub>book</sub></td>
    <td align="center"><img src="docs/img/academic/book-chapter.webp" width="170" alt="Book chapter"><br><sub>book (chapter)</sub></td>
    <td align="center"><img src="docs/img/academic/acm-article.webp" width="170" alt="ACM paper"><br><sub>acm-article</sub></td>
    <td align="center"><img src="docs/img/academic/lncs-paper.webp" width="170" alt="LNCS paper"><br><sub>lncs-paper</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/academic/elsevier-article.webp" width="170" alt="Elsevier article"><br><sub>elsevier-article</sub></td>
    <td align="center"><img src="docs/img/academic/neurips-paper.webp" width="170" alt="NeurIPS paper"><br><sub>neurips-paper</sub></td>
  </tr>
</table>

### Teaching and study

| Template | Use it for | Based on |
|---|---|---|
| [`exam`](skills/meowtex/templates/exam/main.tex) | Exam with a points table and an **answer key built from the same file**. | `exam` + `meowtex-exam` |
| [`homework`](skills/meowtex/templates/homework/main.tex) | Homework or problem set with worked solutions. | `article` + `meowtex-math` |
| [`notes`](skills/meowtex/templates/notes/main.tex) | Lecture notes with a wide margin for side notes, theorems, code and pseudocode. | `article` + `meowtex` |
| [`cheatsheet`](skills/meowtex/templates/cheatsheet/main.tex) | Formula sheet in three landscape columns with titled blocks. | `meowtex-cheatsheet` |
| [`cheatsheet-exam`](skills/meowtex/templates/cheatsheet-exam/main.tex) | Dense exam crib sheet: 7 pt type, three balanced columns. | `meowtex-cheatsheet` with `dense` |
| [`refcard`](skills/meowtex/templates/refcard/main.tex) | Command reference card (e.g. Git) with key/description tables. | `meowtex-cheatsheet` |

<table>
  <tr>
    <td align="center"><img src="docs/img/teaching/exam.webp" width="170" alt="Exam"><br><sub>exam</sub></td>
    <td align="center"><img src="docs/img/teaching/exam-solutions.webp" width="170" alt="Exam answer key"><br><sub>exam (answer key)</sub></td>
    <td align="center"><img src="docs/img/teaching/homework.webp" width="170" alt="Homework"><br><sub>homework</sub></td>
    <td align="center"><img src="docs/img/teaching/notes.webp" width="170" alt="Lecture notes"><br><sub>notes</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="docs/img/teaching/cheatsheet.webp" width="340" alt="Formula cheat sheet"><br><sub>cheatsheet</sub></td>
    <td align="center"><img src="docs/img/teaching/cheatsheet-exam.webp" width="170" alt="Exam crib sheet"><br><sub>cheatsheet-exam</sub></td>
    <td align="center"><img src="docs/img/teaching/refcard.webp" width="170" alt="Reference card"><br><sub>refcard</sub></td>
  </tr>
</table>

### Career

| Template | Use it for | Based on |
|---|---|---|
| [`cv`](skills/meowtex/templates/cv/main.tex) | One-page CV, clean and easy to read. | `article` + `meowtex-cv` |
| [`cv-ats`](skills/meowtex/templates/cv-ats/main.tex) | **ATS-friendly** CV, reverse chronological, for experienced profiles. | `meowtex-cv` with `ats` |
| [`cv-ats-junior`](skills/meowtex/templates/cv-ats-junior/main.tex) | ATS-friendly CV for recent graduates: education and projects first. | `meowtex-cv` with `ats` |
| [`cv-ats-en`](skills/meowtex/templates/cv-ats-en/main.tex) | US résumé, letter paper, hybrid format (skills first). | `meowtex-cv` with `ats` |
| [`cv-executive`](skills/meowtex/templates/cv-executive/main.tex) | Executive CV: summary, selected achievements with figures, scope of each role and board seats. | `meowtex-cv` with `ats` |
| [`cv-technical`](skills/meowtex/templates/cv-technical/main.tex) | Technical CV: skills grouped by area and selected projects before the experience. | `meowtex-cv` with `ats` |
| [`cv-academic`](skills/meowtex/templates/cv-academic/main.tex) | Academic CV: publications with your name in bold, grants, teaching, supervision and talks. | `meowtex-cv` |
| [`cover-letter`](skills/meowtex/templates/cover-letter/main.tex) | Job application letter with the same header and palette as the CVs. | `meowtex-letter` with `letterhead=cv` |

<table>
  <tr>
    <td align="center"><img src="docs/img/career/cv.webp" width="170" alt="CV"><br><sub>cv</sub></td>
    <td align="center"><img src="docs/img/career/cv-ats.webp" width="170" alt="ATS-friendly CV"><br><sub>cv-ats</sub></td>
    <td align="center"><img src="docs/img/career/cv-ats-junior.webp" width="170" alt="ATS-friendly CV for graduates"><br><sub>cv-ats-junior</sub></td>
    <td align="center"><img src="docs/img/career/cv-ats-en.webp" width="170" alt="US résumé"><br><sub>cv-ats-en</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/career/cv-academic.webp" width="170" alt="Academic CV"><br><sub>cv-academic</sub></td>
    <td align="center"><img src="docs/img/career/cover-letter.webp" width="170" alt="Cover letter"><br><sub>cover-letter</sub></td>
    <td align="center"><img src="docs/img/career/cv-executive.webp" width="170" alt="Executive CV"><br><sub>cv-executive</sub></td>
    <td align="center"><img src="docs/img/career/cv-technical.webp" width="170" alt="Technical CV"><br><sub>cv-technical</sub></td>
  </tr>
</table>

### Business and administration

| Template | Use it for | Based on |
|---|---|---|
| [`letter`](skills/meowtex/templates/letter/main.tex) | Formal letter with letterhead, date, subject, signature and enclosures. | `article` + `meowtex-letter` |
| [`invoice`](skills/meowtex/templates/invoice/main.tex) | Invoice or quote (`quote`) with **line amounts, tax, withholding and total computed by LaTeX**. | `meowtex-invoice` |
| [`one-pager`](skills/meowtex/templates/one-pager/main.tex) | One-page project or product sheet: title band, key figures sidebar and a chart. | `article` + `meowtex` |
| [`form`](skills/meowtex/templates/form/main.tex) | **Fillable PDF form** (registration, request, survey), or its paper version. | `meowtex-forms` |
| [`certificate`](skills/meowtex/templates/certificate/main.tex) | Certificate of attendance or completion, ready for a **mail merge** from a list of people. | `meowtex-dynamic` |

<table>
  <tr>
    <td align="center"><img src="docs/img/business/letter.webp" width="170" alt="Formal letter"><br><sub>letter</sub></td>
    <td align="center"><img src="docs/img/business/invoice.webp" width="170" alt="Invoice"><br><sub>invoice</sub></td>
    <td align="center"><img src="docs/img/business/one-pager.webp" width="170" alt="One-pager"><br><sub>one-pager</sub></td>
    <td align="center"><img src="docs/img/business/form.webp" width="170" alt="Fillable form"><br><sub>form</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="docs/img/business/certificate.webp" width="340" alt="Certificate"><br><sub>certificate</sub></td>
  </tr>
</table>

### Presentations and posters

| Template | Use it for | Based on |
|---|---|---|
| [`presentation`](skills/meowtex/templates/presentation/main.tex) | 16:9 slides with a sober Beamer theme. | `beamer` + `meowtex` theme |
| [`poster`](skills/meowtex/templates/poster/main.tex) | Two-column A0 scientific poster. | `tikzposter` + `meowtex-poster` |
| [`poster-landscape`](skills/meowtex/templates/poster-landscape/main.tex) | Three-column A0 landscape poster (or any board size). | `tikzposter` + `meowtex-poster` |

<table>
  <tr>
    <td colspan="2" align="center"><img src="docs/img/presentations/presentation.webp" width="340" alt="Presentation title slide"><br><sub>presentation</sub></td>
    <td colspan="2" align="center"><img src="docs/img/presentations/presentation-blocks.webp" width="340" alt="Slide with blocks"><br><sub>presentation (blocks)</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/presentations/poster.webp" width="170" alt="Scientific poster"><br><sub>poster</sub></td>
    <td colspan="2" align="center"><img src="docs/img/presentations/poster-landscape.webp" width="340" alt="Landscape poster"><br><sub>poster-landscape</sub></td>
  </tr>
</table>

PDFs of every template and example are built on each push: open the latest
**Build and test** run and download the `meowtex-pdf` artifact. To regenerate
these previews, run `scripts/previews.sh` from the top of the repository.

## Getting started

The toolkit is the folder `skills/meowtex/`. The commands in this README
are run from there.

```bash
git clone https://github.com/meoowly/meowtex.git && cd meowtex/skills/meowtex

python3 scripts/preferences.py ask                 # once: language, palette, font, paper…
scripts/new.sh report ~/documents/my-report       # copy a template with your preferences
python3 scripts/compile.py ~/documents/my-report     # compile (folder or .tex)
```

Your preferences are the base for every new document: language, font,
palette, paper size, citation style and LaTeX engine. Change one at any time
(`scripts/preferences.py set color=wine`), or ask for something else in a
single document. As a skill, meowTeX asks for them the first time you
use it. A `meowtex.json` in a project folder (`set … --project DIR`)
overrides them for that project.

## The compilation engine

`scripts/compile.py` is a self-contained compiler (Python, no dependencies)
that replaces `latexmk` and adds what is usually done by hand:

| What it does | How |
|---|---|
| **Picks the engine** | Reads the document: `% !TEX program`, packages (`fontspec`, `polyglossia`, `luacode`…), meowTeX's `language` and `font`, and the script of the text (CJK, Arabic, Hebrew…). Arabic and Hebrew go to LuaLaTeX, other non-Latin scripts to XeLaTeX, everything else to pdfLaTeX. |
| **Bibliography and indexes** | After the first pass it checks what LaTeX produced: `.bcf` → Biber, `\bibdata` → BibTeX, `.idx` → makeindex, `.glo` → makeglossaries. |
| **Just enough passes** | Repeats until `.aux`, contents and bibliography stop changing; stops after one pass when there is nothing to resolve. After an edit, one pass is usually enough; Biber and BibTeX run only when citations or `.bib` files change. |
| **No work twice** | If nothing the last build read has changed, the PDF is reused at once (`--force` rebuilds). |
| **Errors explained** | Turns common errors (unknown command, missing `$`, braces, environments, `&`, missing packages, Unicode characters, fonts…) into an explanation and a fix, with file, line and the offending code. |
| **Useful warnings** | Summarises undefined references and citations, lines that overflow the margin, **characters the font lacks** and **languages without hyphenation patterns**. |
| **Automatic recovery** | Deletes damaged auxiliary files and retries; retries with XeLaTeX when pdfLaTeX cannot handle a character; clears a broken Biber cache. Never touches your files. |
| **Previews** | `--preview` renders PNG pages (`--preview-dpi`, `--preview-pages 1-3`); documents of 5 pages or more get page 1 and one overview sheet with every page, which costs an agent one image instead of dozens. |
| **Variants** | `--define solutions` defines a macro before compiling, e.g. to build an exam's answer key from the same source. |
| **Archival and accessible PDF** | `--pdfa` builds PDF/A-2b (or 1b, 2u, 3b, 3u) and `--tagged` a tagged PDF for screen readers, without editing the document. |
| **Agent-friendly output** | `--json` returns engine, passes, pages, errors and warnings as one line of JSON, without empty fields. |

```bash
python3 scripts/compile.py thesis/main.tex --preview          # PDF + previews
python3 scripts/compile.py doc.tex --engine lualatex --json  # force engine, JSON output
python3 scripts/compile.py thesis/main.tex --pdfa           # PDF/A for the repository
```

To hand the sources to a co-author, a journal or Overleaf, `scripts/export.py`
packs exactly the files the build read, plus meowTeX's packages, into a zip
that compiles anywhere (`--define` keeps a variant such as the answer key):

```bash
python3 scripts/export.py thesis/main.tex          # thesis-overleaf.zip
```

## Reviewing a document

`scripts/review.py` reads the source (following `\input`/`\include`) and
reports problems with file and line before you compile or hand it in:

- **Errors:** `25%` (starts a comment), `&`, `_` or `^` in running text,
  `\ref` to missing labels, duplicate labels, citations with no `.bib`
  entry, duplicate `.bib` keys, packages that are not installed.
- **Warnings:** missing `~` before `\ref`/`\cite`, straight quotes, `\\`
  between paragraphs, `$$…$$`, `eqnarray`, `\bf`, `\label` before
  `\caption`, `.bib` entries missing required fields, obsolete packages.
- **Notes:** unused labels and entries, repeated words, `TODO`, very long
  sentences.
- **Statistics:** words (total and per section), sentences, reading time,
  readability score, figures, tables, equations and citations.

```bash
python3 scripts/review.py thesis/main.tex                 # report + statistics
python3 scripts/review.py thesis/main.tex --statistics  # word count only
```

Three more checks before a document leaves for good:

- **`review.py --final`** compiles and blocks what must not go out. That
  covers `??` in the PDF, draft watermarks, `\todo`, and page or word limits
  (`--pages`, `--words`). With `--anonymous` it also checks that authors,
  e-mails and acknowledgements are gone for blind review.
- **`grammar.py`** checks spelling and grammar with LanguageTool in the
  document's language. Only the prose is sent, never the LaTeX. It uses a
  local server by default.
- **`qa.py`** checks every page the way a reader would see it: text off the
  page or overlapping, lines past the margin, blurry images, half-empty
  pages and stranded headings. It gives a score and images of only the
  pages that need a look.

```bash
python3 scripts/review.py paper/main.tex --final --pages 8 --anonymous
python3 scripts/grammar.py paper/main.tex
python3 scripts/qa.py paper/main.tex --render qa/
```

## ATS-friendly CVs

Many companies screen CVs with an ATS (*applicant tracking system*) that reads
the text of the PDF. The `ats` option of `meowtex-cv` produces a layout these
systems parse well: one column, standard section names, no tables or icons,
text separators, no ligatures or hyphenation, and text mapped to Unicode. The
same commands (`\cventry`, `\cvskill`…) work for both the visual and
the ATS layout.

`scripts/check_ats.py` checks the PDF the way an ATS would and gives a
score: extractable text, fonts, odd characters, contact details, standard
sections, likely columns, images, pages and dates. With `--job` it compares
the CV with a job posting and lists the missing keywords.

```bash
python3 scripts/check_ats.py my-cv.pdf --job posting.txt
```

<img src="docs/img/career/cv-ats.webp" width="260" alt="ATS-friendly CV">

## Diagrams

`meowtex-diagrams` draws with short commands and the meowTeX palette:

- **Flowcharts** to explain code: `\startnode` (start), `\processnode`, `\decisionnode`,
  `\ionode` (input/output), `\subroutinenode`, `\endnode` (end). Nodes stack and connect
  automatically; `\connectyes`, `\connectno`, `\connectelbow` and
  `\connectback` handle branches and loops, with "Yes/No" in the document language.
- **Graphs:** `\vertex`, `\edge[weight]`, `\arc` (directed) and
  `\circulargraph{A,B,C}{A-B/3, B-C}`, which places vertices for you.
- **Trees:** `\tree{[Root [Child] [Child]]}` for hierarchies and `\binarytree` for data structures.
- **Automata:** `\state[initial, final]`, `\transition` and `\stateloop`.

<img src="docs/img/features/diagrams.webp" width="420" alt="Flowchart of a linear search">

Full gallery in [`examples/diagrams/`](skills/meowtex/examples/diagrams/main.tex).

Diagrams that already exist in **Mermaid, Graphviz or PlantUML** are included
as they are: `\externaldiagram{flow.mmd}` (also `.dot` and `.puml`), and the
compiler builds the PDF with `scripts/diagram.py` when the source changes, in
Latin Modern and the document's colour. Gallery in
[`examples/external-diagrams/`](skills/meowtex/examples/external-diagrams/main.tex).

<img src="docs/img/features/external-diagrams.webp" width="300" alt="Mermaid sequence diagram in a document">

## Mathematics

`meowtex-math` adds theorem environments **translated to the document
language** (`theorem`, `lemma`, `proposition`, `corollary`, `definition`,
`example`, `exercise`, `remark`, `proof`, `solution`), with a
coloured rule or in boxes (`boxed`), and matrix notation: `\mat`,
`\determinant`, `\augmented` (augmented, with a bar), `\rowops` (arrow with
row operations) and `\pivot`.

`scripts/matrices.py` does the arithmetic **with exact fractions** and writes
the LaTeX for every step: Gaussian elimination, Gauss-Jordan, inverse and
determinant, so the working has no arithmetic slips.

```bash
python3 scripts/matrices.py gauss-jordan "2 1 -1 8; -3 -1 2 -11; -2 1 2 -3" --augmented 1 --language en
```

<img src="docs/img/features/math.webp" width="420" alt="Step-by-step Gauss-Jordan reduction">

## Code and pseudocode

`meowtex-code` (loaded by `meowtex`) typesets code in pure LaTeX, with no
Pygments or `--shell-escape`, so it compiles anywhere:

- `\begin{code}[file=main.py, caption=..., from=10]{python}`: a box
  with file name, line numbers and a numbered caption ("Listing 1", "Código 1",
  "Quelltext 1"… by language). `\codefile` reads from a file.
- **Callouts** `(*@\callout{1}@*)` inside the code to explain it afterwards,
  and `(*@\label{lin:x}@*)` to reference lines with `\ref`.
- `terminal` for shell sessions, `codeoutput` for program output and `\inlinecode{...}` inline.
- Besides the `listings` languages: JavaScript, TypeScript, Go, Rust, Kotlin, Swift, JSON and YAML.

<img src="docs/img/features/code.webp" width="420" alt="Binary search in Python with numbered callouts">

**Pseudocode** uses the familiar `algpseudocode` syntax (`\If`, `\For`,
`\While`, `\Function`, `\Return`…), but the keywords come out in the document
language: "while … do / end while", "mientras … hacer", "pour tout … faire"…

<img src="docs/img/features/pseudocode.webp" width="420" alt="Euclid's algorithm in pseudocode">

Full gallery in [`examples/code/`](skills/meowtex/examples/code/main.tex).

## Teaching and academic documents

- **Exam with answer key.** Solutions are written next to each question and
  only appear in the teacher's version, built from the same file:

  ```bash
  python3 scripts/compile.py exam.tex                                     # students
  python3 scripts/compile.py exam.tex --define solutions --name exam-key
  ```

  Multiple choice, checkboxes, fill-in blanks, parts and answer lines.
  "Question", "points", "Solution", "Page 1 of 2" and the grade table follow
  the document language.
- **Homework:** `\compactheader` (title, course, student and date in one block)
  and `exercise` + `solution`, numbered 1, 2, 3.
- **Lecture notes:** the `marginnotes` option gives a wide margin for `\margintext{...}`.
- **Formal letter:** discreet letterhead, place and date in the letter's
  language, subject line, closing, signature, enclosures and copies.
- **Poster:** a sober `tikzposter` theme; `scaled` lets you reuse diagrams
  and tables designed for an article.

## Tables and charts from data

Give it a CSV, an Excel workbook or a JSON file and it writes the LaTeX for
you, instead of copying numbers by hand:

```bash
python3 scripts/table.py sales.csv --total --caption "Sales by region" -o table.tex
python3 scripts/chart.py sales.csv --type bars --ylabel "k€" -o chart.tex
```

- It detects the separator and whether numbers are written `1.234,5` or
  `1,234.5` (also with `%`, currency symbols or `(3)` negatives).
- Tables use `booktabs` and `siunitx` columns aligned on the decimal marker,
  with an optional total row or `longtable` for long data.
- Charts: fifteen types (bars, lines, distributions, relationships and
  proportions, listed below) plus error bars, styled by the `meowtex-charts`
  package (palette colours, light grid, markers that stay readable in black
  and white).
- Numbers are displayed with the document language's decimal marker.

<table>
  <tr>
    <td align="center"><img src="docs/img/charts/bars.webp" width="200" alt="Grouped bars"><br><sub>Grouped bars · <code>bars</code></sub></td>
    <td align="center"><img src="docs/img/charts/stacked.webp" width="200" alt="Stacked bars"><br><sub>Stacked bars · <code>stacked</code></sub></td>
    <td align="center"><img src="docs/img/charts/hbars.webp" width="200" alt="Horizontal bars"><br><sub>Horizontal bars · <code>bars-h</code></sub></td>
    <td align="center"><img src="docs/img/charts/combo.webp" width="200" alt="Bars + line"><br><sub>Bars + line · <code>combo</code></sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/charts/lines.webp" width="200" alt="Lines"><br><sub>Lines · <code>lines</code></sub></td>
    <td align="center"><img src="docs/img/charts/area.webp" width="200" alt="Stacked areas"><br><sub>Stacked areas · <code>area</code></sub></td>
    <td align="center"><img src="docs/img/charts/steps.webp" width="200" alt="Steps"><br><sub>Steps · <code>steps</code></sub></td>
    <td align="center"><img src="docs/img/charts/errors.webp" width="200" alt="Error bars"><br><sub>Error bars · <code>lines --error</code></sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/charts/histogram.webp" width="200" alt="Histogram"><br><sub>Histogram · <code>histogram</code></sub></td>
    <td align="center"><img src="docs/img/charts/boxplot.webp" width="200" alt="Box plot"><br><sub>Box plot · <code>boxplot</code></sub></td>
    <td align="center"><img src="docs/img/charts/scatter.webp" width="200" alt="Scatter"><br><sub>Scatter · <code>scatter</code></sub></td>
    <td align="center"><img src="docs/img/charts/bubble.webp" width="200" alt="Bubbles"><br><sub>Bubbles · <code>bubble</code></sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/charts/heatmap.webp" width="200" alt="Heat map"><br><sub>Heat map · <code>heatmap</code></sub></td>
    <td align="center"><img src="docs/img/charts/pie.webp" width="200" alt="Pie"><br><sub>Pie · <code>pie</code></sub></td>
    <td align="center"><img src="docs/img/charts/donut.webp" width="200" alt="Donut"><br><sub>Donut · <code>donut</code></sub></td>
    <td align="center"><img src="docs/img/charts/radar.webp" width="200" alt="Radar"><br><sub>Radar · <code>radar</code></sub></td>
  </tr>
</table>

Every chart above comes from the files in
[`examples/charts/data`](skills/meowtex/examples/charts/data); `examples/charts/generate.sh`
lists the exact commands.

## Dynamic documents

- **Mail merge.** Write `\field{name}` in a template and get one PDF per row of
  a CSV, Excel or JSON file, or a single PDF with all of them. Text can depend
  on the row (`\iffield`, `\iffieldis`).

  ```bash
  python3 scripts/merge.py templates/certificate/main.tex templates/certificate/participants.csv \
    --name "certificate-{codigo}"
  ```
- **Versions from one file.** `\when{teacher}{…}` and
  `\begin{variant}{long}…\end{variant}` are switched on in the document or
  with `compile.py --define teacher`.
- **Fillable PDF forms.** Text fields, text areas, check boxes, radio buttons
  and drop-down lists with labels above the fields, plus a paper version from
  the same source (`--define printable`).
- **Track changes.** `scripts/diff.py old.tex new.tex` (or `--git HEAD~3`)
  builds a PDF with additions underlined and deletions struck through, using
  `latexdiff`.

## PDF tools

`scripts/pdf.py` covers the everyday jobs on finished PDFs, with the same
clear messages as the compiler:

```bash
python3 scripts/pdf.py merge cover.pdf thesis.pdf annex.pdf -o full.pdf
python3 scripts/pdf.py extract thesis.pdf 1-3,10-z -o excerpt.pdf
python3 scripts/pdf.py compress report.pdf --quality screen      # for e-mail
python3 scripts/pdf.py protect contract.pdf --password "…" --no-copy
python3 scripts/pdf.py stamp report.pdf --text DRAFT
python3 scripts/pdf.py pdfa scanned.pdf                            # PDF/A-2b
```

It also fills in forms you received, with or without fields: `fields` lists
them, `fill` writes the values (or places text next to a printed label such as
"Date"), `--flatten` freezes the result, and `grid` draws a coordinate grid to
place text on a scanned form. It never signs for you.

```bash
python3 scripts/pdf.py fields application.pdf
python3 scripts/pdf.py fill application.pdf values.json --flatten -o filled.pdf
```

Also `split`, `rotate`, `unprotect` and `info`. Outputs never
overwrite the input, compression never returns a bigger file, and passwords
stay out of the process list.

## From scans and handwriting to LaTeX

For scanned PDFs, photos or handwritten notes, `scripts/transcribe.py`
prepares the pages for the assistant to read and transcribe in small batches, with
profiles for general text, handwritten notes, maths, business documents and
legal texts. Doubtful readings are marked (`\doubtful`, `\unreadable`) instead
of guessed, counted at the end of the working version and removed in the
final one.

```bash
python3 scripts/transcribe.py prepare notes.pdf --profile math --halves
python3 scripts/transcribe.py status notes-latex       # next batch and its images
python3 scripts/compile.py notes-latex/main.tex --define clean --name final
```

## Summaries and cheat sheets from long PDFs

`scripts/source.py` lets the assistant work from a 500-page book without reading
all of it: it shows the outline and page count first, gives the default
length for each kind of output (cheat sheet, executive summary, study
summary, full notes, slides), extracts plain text only for the pages
needed, lists the pages worth seeing as images, and splits big books into
chapter chunks for subagents. Extracted text is cached, so later edits
never read the PDF again.

```bash
python3 scripts/source.py outline physics.pdf                 # chapters, pages, cost
python3 scripts/source.py length --kind cheatsheet --pdf physics.pdf
python3 scripts/source.py text physics.pdf --pages 45-60
python3 scripts/source.py chunks physics.pdf --kind study     # one chunk per subagent
```

## From Markdown or Word to LaTeX

`scripts/convert.py` turns a `.md` or `.docx` file into a complete meowTeX
document: headings, lists, `booktabs` tables, images, links, footnotes,
maths, code blocks (`code`, `terminal`, `codeoutput`) and callouts. GitHub
alerts (`> [!NOTE]`, `> [!WARNING]`) and `::: note` divs become `note`,
`warning` and `tip` boxes.

```bash
python3 scripts/convert.py notes.md --compile               # notes.tex + PDF
python3 scripts/convert.py report.docx -o out/ --title-page      # images in out/img/
```

It uses pandoc when installed (which also reads `.odt`, `.html`, `.rtf`,
`.epub`). Otherwise it falls back to its own converter, standard library
only, which covers everyday Markdown and Word, equations included. The
language is detected from the text (`--language` to set it).

## Languages

Every template accepts `language=`: `es`, `es-mx` (Mexico: decimal point), `en`, `en-gb`, `pt`, `pt-br`, `fr`,
`de`, `it`, `ca`, `gl`, `eu`, `nl`, `pl`, `ru`, `uk`, `el`, `ar`, `he`, or any
`babel` language name. meowTeX adjusts hyphenation, names ("Table",
"Contents", "References"…), dates, quotes, the **decimal comma or point** of
`siunitx` and its own strings (boxes, keywords, theorem names, pseudocode,
exam and letter labels). `secondary=en/fr` mixes languages in one document, for
example for a thesis abstract.

<img src="docs/img/features/languages.webp" alt="The same report in French, Russian and Arabic">

[`examples/languages/`](skills/meowtex/examples/languages/) has the same report in eight
languages. For non-Latin scripts, pick a font that covers them
(`font={DejaVu Serif}`, `font={Noto Naskh Arabic}`…).

## Citation styles and formatting

```latex
\usepackage[language=en, citations=apa]{meowtex}     % citations and bibliography
\addbibresource{references.bib}
...
\textcite{knuth1984} · \parencite{lamport1994}
\printbibliography
```

| `citations=` | Style | Typical use |
|---|---|---|
| `apa` | APA 7th ed. | Psychology, education, social sciences |
| `ieee` | IEEE | Engineering, computer science |
| `vancouver` | Vancouver / ICMJE | Medicine and health sciences |
| `chicago` | Chicago author-date | Humanities, history |
| `iso690` | ISO 690 | National standards based on ISO |
| `harvard` | Generic author-year | Business, economics |
| `numeric` | Compact numeric | Sciences in general |

`format=apa` also applies the **APA 7 page format** (Times 12 pt, double
spacing, 2.54 cm margins, indentation, heading levels and student title
page), and the `ieee-article` template uses IEEE's official class.

Papers for ACM, Springer LNCS, Elsevier and NeurIPS have templates on the
official classes too. A paper rejected at one venue moves to the next with
`scripts/venue.py`, which rewrites the authors, affiliations, abstract,
keywords, bibliography style and citation commands for the new class and
lists what is left to do:

```bash
python3 scripts/venue.py paper/main.tex --to lncs    # IEEE -> Springer LNCS
```

Already have your own document and want only a table, a figure or a section
to paste in? Ask for "just the body". `scripts/snippet.py` compiles the
fragment inside your preamble and tells you which packages to add:

```bash
python3 scripts/snippet.py check table.tex --preamble thesis/main.tex
```

Have DOIs? `scripts/doi.py` writes the entries for you from the official
metadata (doi.org and Crossref), with acronyms protected, `--` page ranges
and readable keys, and never adds the same DOI twice:

```bash
python3 scripts/doi.py 10.1038/nature14539 10.1109/CVPR.2016.90 --bib references.bib
```

Using Zotero, Mendeley or EndNote? `scripts/bib.py` imports CSL-JSON, `.bib`
and `.ris` exports, or reads a running Zotero directly, keeping your citation
keys and skipping works you already have. `bib.py coverage` then checks how
the document cites: missing or unused entries, the same work under two keys,
sections with no sources and the age of the bibliography.

```bash
python3 scripts/bib.py zotero --collection "Thesis" --bib references.bib
python3 scripts/bib.py coverage main.tex
```

## Style

- **Typography:** Latin Modern, LaTeX's classic typeface (default, also for
  CVs and slides), TeX Gyre Termes (Times-like), Pagella (Palatino-like) or
  Heros (sans serif), with matching maths. With XeLaTeX or LuaLaTeX any system
  font works: `font={Source Serif 4}`.
- **Colour:** thirteen discreet palettes chosen with `color=NAME`. Two-tone
  ones with varied chart series: `blue` (default), `ocean` (used for CVs),
  `gray` (black and white), `green`, `burgundy`, `slate`, `teal`, `earth` and
  `navy-gold`. Shades of one hue, where headings, boxes and charts all match:
  `blues`, `greens`, `wine` (crimson and wine) and `plum`. Add your own with
  `\mtxdefinepalette`.

<table>
  <tr>
    <td align="center"><img src="docs/img/features/palettes.webp" width="400" alt="Two-tone palettes"></td>
    <td align="center" valign="top"><img src="docs/img/features/palettes-shades.webp" width="400" alt="Palettes in shades of one hue"></td>
  </tr>
</table>

- **Options:** `compact` (2 cm margins), `marginnotes` (wide margin for notes), `sans`.

Every option and command is documented in [`docs/reference.md`](skills/meowtex/docs/reference.md).

## Why meowTeX

A skill is paid for in context, so meowTeX keeps what the assistant loads small
(tokens estimated as bytes ÷ 4):

| Loaded | Tokens |
|---|--:|
| Description, in every conversation | ~220 |
| `SKILL.md`, when the skill starts | ~4,000 |
| An average guide, only when one is needed | ~870 |

- **Its own LaTeX packages (19),** so the 33 templates share one look and
  one set of options.
- **Any language** with `language=`, right-to-left and Cyrillic scripts
  included.
- **Python scripts that use only the standard library.** Most answer with
  one line of JSON instead of long instructions.
- **A CI that compiles every template** on each change.
- **One skill for every assistant.** It follows the open
  [Agent Skills](https://agentskills.io) format, and the same folder is
  installed for Claude, Codex, Gemini CLI and the rest.

## Install as a skill

meowTeX is one [Agent Skill](https://agentskills.io), the folder
[`skills/meowtex/`](skills/meowtex/), and every assistant takes that same
folder:

| Assistant | Install |
|---|---|
| Claude Code | `/plugin marketplace add meoowly/meowtex`, then `/plugin install meowtex@meowtex` |
| claude.ai, Claude desktop app | upload [`meowtex.zip`](https://github.com/meoowly/meowtex/releases/latest/download/meowtex.zip) under **Customize → Skills** |
| Codex (CLI, IDE extension, ChatGPT desktop app) | `codex plugin marketplace add meoowly/meowtex`, then `codex plugin add meowtex@meowtex` |
| Gemini CLI | `gemini extensions install https://github.com/meoowly/meowtex` |
| Cursor, GitHub Copilot, OpenCode and others | `npx skills add meoowly/meowtex` |
| Anything else that reads Agent Skills | unzip [`meowtex.zip`](https://github.com/meoowly/meowtex/releases/latest/download/meowtex.zip) in its skills folder, usually `~/.agents/skills/` |

Other ways for each one, updates and what was tested are in
[docs/install.md](docs/install.md).

## Requirements

TeX Live 2022 or later and Python 3.8+. On Debian/Ubuntu:

```bash
sudo apt install texlive-latex-recommended texlive-latex-extra texlive-fonts-recommended \
  texlive-science texlive-xetex texlive-luatex texlive-publishers texlive-bibtex-extra biber \
  texlive-lang-spanish texlive-lang-english texlive-lang-european texlive-lang-french \
  texlive-lang-german texlive-lang-italian texlive-lang-portuguese texlive-lang-cyrillic \
  lmodern tex-gyre fonts-texgyre fonts-texgyre-math poppler-utils pandoc latexdiff \
  qpdf ghostscript graphviz plantuml librsvg2-bin
npm install -g @mermaid-js/mermaid-cli   # Mermaid diagrams (optional)
```

`pandoc` is optional: only `convert.py` uses it, and it works without it.
`latexdiff` is only needed by `diff.py`, `qpdf` and Ghostscript by `pdf.py`, and
Graphviz, PlantUML and mermaid-cli by external diagrams.

`scripts/doctor.py` checks what each workflow needs (`--for citations,venues`,
`--all`) and names the package that provides what is missing; `--install`
installs it with apt.

On macOS, [MacTeX](https://tug.org/mactex/); on Windows, [TeX Live](https://tug.org/texlive/) or [MiKTeX](https://miktex.org/).

## What it runs and what it sends

meowTeX runs its own Python and shell scripts, TeX, and the PDF and diagram
tools listed above, on the machine where the assistant works. It has no
server, account or telemetry. It uses the network only for:

- **References by DOI:** `doi.py` sends the DOI to doi.org, or to
  api.crossref.org if that fails.
- **Web pictures** linked in a document you convert: `convert.py` downloads them.
- **Grammar on the public LanguageTool server:** only with `grammar.py
  --public`, which sends the text and needs your consent. By default it uses
  a server on your own machine.
- **Tools that are missing:** `doctor.py --install` installs system
  packages, and `diagram.py` gets a fixed version of mermaid-cli from npm if
  `mmdc` is not installed.

The details are in [PRIVACY.md](PRIVACY.md).

## As a skill

[`SKILL.md`](skills/meowtex/SKILL.md) is a router: depending on the request (a CV, a thesis,
an exam, converting a Word file, fixing a `.tex` that does not compile…) it
tells the assistant which workflow to follow, which template to use and which guide
from [`guides/`](skills/meowtex/guides/) to read. The guides (CVs and ATS, citation styles,
long documents, errors, tables, diagrams, maths, code, exams, posters,
presentations, languages, conversion, dynamic documents, PDF tools, scanned
documents, proofreading, venues, fragments and Overleaf) are only loaded when needed, so the
skill stays light.

To install it, see [Install as a skill](#install-as-a-skill).

Example requests: *"Make me a CV in English from this text"*, *"Turn these
notes into an APA paper"*, *"Prepare an IEEE paper with these results"*,
*"Write a 10-question exam with an answer key"*.

## Repository layout

```
meowtex/
├── skills/meowtex/              the skill: what every assistant installs
│   ├── SKILL.md                 instructions for the assistant (workflow router)
│   ├── guides/                  topic guides the assistant reads on demand
│   ├── scripts/
│   │   ├── compile.py           compilation engine
│   │   ├── new.sh               new document from a template
│   │   ├── check_ats.py         checks whether a CV PDF is ATS-readable
│   │   ├── matrices.py          Gauss, inverse and determinant steps in LaTeX
│   │   ├── convert.py           Markdown or Word → LaTeX (with or without pandoc)
│   │   ├── review.py            lint, citation check and statistics
│   │   ├── doi.py               .bib entries from DOIs
│   │   ├── qa.py                page-by-page visual check (overflow, overlaps, images)
│   │   ├── snippet.py           fragments for your own .tex: check, packages needed, body only
│   │   ├── venue.py             move a paper to another venue (IEEE, ACM, LNCS, Elsevier, NeurIPS)
│   │   ├── bib.py               Zotero / CSL-JSON / RIS import, citation coverage
│   │   ├── table.py             CSV, Excel or JSON → booktabs table
│   │   ├── chart.py             CSV, Excel or JSON → pgfplots chart
│   │   ├── merge.py             mail merge: one PDF per data row
│   │   ├── diff.py              PDF with the changes between two versions
│   │   ├── pdf.py               merge, extract, compress, protect, stamp, PDF/A
│   │   ├── transcribe.py        scans and handwriting: pages, batches, progress
│   │   ├── source.py            long source PDFs: outline, length, text by pages, chunks
│   │   ├── diagram.py           Mermaid, Graphviz and PlantUML → PDF
│   │   └── doctor.py            what is missing on this machine, and how to install it
│   ├── tex/                     packages: meowtex, meowtex-language, meowtex-citations,
│   │                            meowtex-cv, meowtex-diagrams, meowtex-math, meowtex-code,
│   │                            meowtex-exam, meowtex-letter, meowtex-poster,
│   │                            meowtex-charts, meowtex-cheatsheet, meowtex-invoice,
│   │                            meowtex-dynamic, meowtex-forms, meowtex-transcription,
│   │                            meowtex-base, meowtex-mlconf and the Beamer theme
│   ├── templates/               report, thesis, book, apa, ieee-article, acm-article,
│   │                            lncs-paper, elsevier-article, neurips-paper, article-2col,
│   │                            lab-report, cv, cv-ats*, cv-academic, cover-letter, letter,
│   │                            invoice, one-pager, presentation, poster, exam, homework,
│   │                            notes, cheatsheet, cheatsheet-exam, refcard, certificate,
│   │                            form
│   ├── examples/                galleries: languages, diagrams, external diagrams, maths, code,
│   │                            charts, conversion
│   ├── docs/reference.md        every option and command of the packages
│   └── agents/openai.yaml       name and blurb for Codex's skill list
├── scripts/                     for the repository, not part of the skill
│   ├── test.sh                  test suite (used by CI)
│   ├── build.sh                 builds every template into build/
│   ├── previews.sh              regenerates the README images
│   ├── package.sh               meowtex.zip, the Gemini CLI extension and the OpenAI zip
│   ├── assistants.sh            installs the skill with each assistant's tools and checks it
│   └── release.py               prepares a new version
├── tests/                       broken documents and sample data for the test suite
├── docs/                        install guide, roadmap and screenshots
├── .claude-plugin/              Claude Code plugin and marketplace (also read by Codex)
├── plugin.json                  Agent Plugins manifest (Codex and others)
└── gemini-extension.json        Gemini CLI extension
```

## Contributing

Bug fixes are welcome as pull requests. For a new feature, template or
script, open a feature request first. [CONTRIBUTING.md](CONTRIBUTING.md)
has the rules: English only, the Python standard library and TeX Live
only, a test for every change, and a 16 KB budget for `SKILL.md`.
Security issues go through [SECURITY.md](SECURITY.md), not public issues.

Upcoming work is listed in the [roadmap](docs/roadmap.md).

## Related projects

meowTeX took ideas from these projects. Thanks to their authors.

- [ndpvt-web/latex-document-skill](https://github.com/ndpvt-web/latex-document-skill): the general-purpose LaTeX skill that inspired meowTeX.
- [koppor/koppor-skills](https://github.com/koppor/koppor-skills): prose checks with LanguageTool and a final check for papers (`grammar.py`, `review.py --final`).
- [flonat/claude-research](https://github.com/flonat/claude-research): visual polish and moving a paper to another venue (`qa.py`, `venue.py`).
- [lingzhi227/agent-research-skills](https://github.com/lingzhi227/agent-research-skills): conference templates.
- [wenlzhang/beamer-skill](https://github.com/wenlzhang/beamer-skill): speaker notes and Gantt charts in Beamer.
- [hameefy/claude-latex-skill](https://github.com/hameefy/claude-latex-skill): snippet mode (`snippet.py`).

## License

[MIT](LICENSE).
