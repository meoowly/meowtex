<div align="center">

**English** · [Español](README.es.md)

# meowTeX

**Professional LaTeX documents in any language, with a compilation engine that does the thinking for you.**

Understated templates for work, university and research, citation styles
(APA, IEEE, Vancouver, Chicago, ISO 690…) ready to use, and a Claude
*skill* that writes and compiles your documents.

[![Build and test](https://github.com/meoowly/meowtex/actions/workflows/build.yml/badge.svg?branch=Dev)](https://github.com/meoowly/meowtex/actions/workflows/build.yml)
![LaTeX](https://img.shields.io/badge/LaTeX-pdf%20%7C%20Xe%20%7C%20Lua-1F3A5F)
![Languages](https://img.shields.io/badge/languages-es%20en%20pt%20fr%20de%20it%20ca%20ru%20ar%20%E2%80%A6-2E6DA4)
![License](https://img.shields.io/badge/license-MIT-5F6368)

</div>

---

> meowTeX was born in Spanish, so template folders, package options and
> commands use Spanish names (`idioma=en`, `\cventrada`, `\begin{codigo}`).
> Every document can be written in any language: the names only matter to
> whoever edits the source.

## Templates

| Template | Use it for | Based on |
|---|---|---|
| [`report`](templates/report/main.tex) | Technical or business reports: title page, contents, tables, charts and callout boxes. | `article` + `meowtex` |
| [`thesis`](templates/thesis/main.tex) | Bachelor's, master's or PhD thesis: front matter, bilingual abstract, chapters, bibliography, appendices. | `report` + `meowtex` |
| [`apa`](templates/apa/main.tex) | Academic paper with **APA 7 formatting and citations** (student title page, double spacing, APA headings). | `article` + `meowtex` |
| [`ieee-article`](templates/ieee-article/main.tex) | Conference paper with the **official IEEEtran class** and IEEE references. | `IEEEtran` |
| [`cv`](templates/cv/main.tex) | One-page CV, clean and easy to read. | `article` + `meowtex-cv` |
| [`cv-ats`](templates/cv-ats/main.tex) | **ATS-friendly** CV, reverse chronological, for experienced profiles. | `meowtex-cv` with `ats` |
| [`cv-ats-junior`](templates/cv-ats-junior/main.tex) | ATS-friendly CV for recent graduates: education and projects first. | `meowtex-cv` with `ats` |
| [`cv-ats-en`](templates/cv-ats-en/main.tex) | US résumé, letter paper, hybrid format (skills first). | `meowtex-cv` with `ats` |
| [`presentation`](templates/presentation/main.tex) | 16:9 slides with a sober Beamer theme. | `beamer` + `meowtex` theme |
| [`exam`](templates/exam/main.tex) | Exam with a points table and an **answer key built from the same file**. | `exam` + `meowtex-exam` |
| [`homework`](templates/homework/main.tex) | Homework or problem set with worked solutions. | `article` + `meowtex-math` |
| [`notes`](templates/notes/main.tex) | Lecture notes with a wide margin for side notes, theorems, code and pseudocode. | `article` + `meowtex` |
| [`letter`](templates/letter/main.tex) | Formal letter with letterhead, date, subject, signature and enclosures. | `article` + `meowtex-letter` |
| [`poster`](templates/poster/main.tex) | Two-column A0 scientific poster. | `tikzposter` + `meowtex-poster` |
| [`book`](templates/book/main.tex) | Two-sided book: title, copyright and dedication pages, parts, chapters, appendix; running heads by page side. | `book` + `meowtex` |
| [`article-2col`](templates/article-2col/main.tex) | Generic two-column journal or conference article with a full-width abstract and wide figures. | `article` + `meowtex` |
| [`lab-report`](templates/lab-report/main.tex) | Lab report: objective, method, data table, plot with a least-squares fit, uncertainty and conclusions. | `article` + `meowtex-charts` |
| [`cv-academic`](templates/cv-academic/main.tex) | Academic CV: publications with your name in bold, grants, teaching, supervision and talks. | `meowtex-cv` |
| [`cover-letter`](templates/cover-letter/main.tex) | Job application letter with the same header and palette as the CVs. | `meowtex-letter` with `membrete=cv` |
| [`invoice`](templates/invoice/main.tex) | Invoice or quote (`presupuesto`) with **line amounts, tax, withholding and total computed by LaTeX**. | `meowtex-invoice` |
| [`one-pager`](templates/one-pager/main.tex) | One-page project or product sheet: title band, key figures sidebar and a chart. | `article` + `meowtex` |
| [`cheatsheet`](templates/cheatsheet/main.tex) | Formula sheet in three landscape columns with titled blocks. | `meowtex-cheatsheet` |
| [`cheatsheet-exam`](templates/cheatsheet-exam/main.tex) | Dense exam crib sheet: 7 pt type, three balanced columns. | `meowtex-cheatsheet` with `denso` |
| [`refcard`](templates/refcard/main.tex) | Command reference card (e.g. Git) with key/description tables. | `meowtex-cheatsheet` |
| [`certificate`](templates/certificate/main.tex) | Certificate of attendance or completion, ready for a **mail merge** from a list of people. | `meowtex-dynamic` |
| [`form`](templates/form/main.tex) | **Fillable PDF form** (registration, request, survey), or its paper version. | `meowtex-forms` |

<table>
  <tr>
    <td align="center"><img src="docs/img/report.png" width="180" alt="Report title page"><br><sub>report</sub></td>
    <td align="center"><img src="docs/img/report-inside.png" width="180" alt="Report inner page"><br><sub>report (inner page)</sub></td>
    <td align="center"><img src="docs/img/thesis.png" width="180" alt="Thesis title page"><br><sub>thesis</sub></td>
    <td align="center"><img src="docs/img/cv.png" width="180" alt="CV"><br><sub>cv</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/apa.png" width="180" alt="APA paper"><br><sub>apa</sub></td>
    <td align="center"><img src="docs/img/ieee-article.png" width="180" alt="IEEE paper"><br><sub>ieee-article</sub></td>
    <td colspan="2" align="center"><img src="docs/img/presentation.png" width="360" alt="Presentation title slide"><br><sub>presentation</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/exam.png" width="180" alt="Exam"><br><sub>exam</sub></td>
    <td align="center"><img src="docs/img/exam-solutions.png" width="180" alt="Exam answer key"><br><sub>exam (answer key)</sub></td>
    <td align="center"><img src="docs/img/homework.png" width="180" alt="Homework"><br><sub>homework</sub></td>
    <td align="center"><img src="docs/img/notes.png" width="180" alt="Lecture notes"><br><sub>notes</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/letter.png" width="180" alt="Formal letter"><br><sub>letter</sub></td>
    <td align="center"><img src="docs/img/poster.png" width="180" alt="Scientific poster"><br><sub>poster</sub></td>
    <td></td><td></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/book.png" width="180" alt="Book title page"><br><sub>book</sub></td>
    <td align="center"><img src="docs/img/book-chapter.png" width="180" alt="Book chapter"><br><sub>book (chapter)</sub></td>
    <td align="center"><img src="docs/img/article-2col.png" width="180" alt="Two-column article"><br><sub>article-2col</sub></td>
    <td align="center"><img src="docs/img/lab-report.png" width="180" alt="Lab report"><br><sub>lab-report</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/cv-academic.png" width="180" alt="Academic CV"><br><sub>cv-academic</sub></td>
    <td align="center"><img src="docs/img/cover-letter.png" width="180" alt="Cover letter"><br><sub>cover-letter</sub></td>
    <td align="center"><img src="docs/img/invoice.png" width="180" alt="Invoice"><br><sub>invoice</sub></td>
    <td align="center"><img src="docs/img/one-pager.png" width="180" alt="One-pager"><br><sub>one-pager</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="docs/img/cheatsheet.png" width="360" alt="Formula cheat sheet"><br><sub>cheatsheet</sub></td>
    <td align="center"><img src="docs/img/cheatsheet-exam.png" width="180" alt="Exam crib sheet"><br><sub>cheatsheet-exam</sub></td>
    <td align="center"><img src="docs/img/refcard.png" width="180" alt="Reference card"><br><sub>refcard</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="docs/img/certificate.png" width="360" alt="Certificate"><br><sub>certificate</sub></td>
    <td align="center"><img src="docs/img/form.png" width="180" alt="Fillable form"><br><sub>form</sub></td>
    <td></td>
  </tr>
</table>

PDFs of every template and example are built on each push: open the latest
**Build and test** run and download the `meowtex-pdf` artifact.

## Getting started

```bash
git clone https://github.com/meoowly/meowtex.git && cd meowtex

scripts/new.sh report ~/documents/my-report       # copy a template
python3 scripts/compile.py ~/documents/my-report     # compile (folder or .tex)
```

## The compilation engine

`scripts/compile.py` is a self-contained compiler (Python, no dependencies)
that replaces `latexmk` and adds what is usually done by hand:

| What it does | How |
|---|---|
| **Picks the engine** | Reads the document: `% !TEX program`, packages (`fontspec`, `polyglossia`, `luacode`…), meowTeX's `idioma` and `fuente`, and the script of the text (CJK, Arabic, Hebrew…). Arabic and Hebrew go to LuaLaTeX, other non-Latin scripts to XeLaTeX, everything else to pdfLaTeX. |
| **Bibliography and indexes** | After the first pass it checks what LaTeX produced: `.bcf` → Biber, `\bibdata` → BibTeX, `.idx` → makeindex, `.glo` → makeglossaries. |
| **Just enough passes** | Repeats until `.aux`, contents and bibliography stop changing; stops after one pass when there is nothing to resolve. |
| **Errors explained in your language** | Turns common errors (unknown command, missing `$`, braces, environments, `&`, missing packages, Unicode characters, fonts…) into an explanation and a fix, with file, line and the offending code. Messages in Spanish, English or Portuguese. |
| **Useful warnings** | Summarises undefined references and citations, lines that overflow the margin, **characters the font lacks** and **languages without hyphenation patterns**. |
| **Automatic recovery** | Deletes damaged auxiliary files and retries; retries with XeLaTeX when pdfLaTeX cannot handle a character; clears a broken Biber cache. Never touches your files. |
| **Previews** | `--vista` renders PNG pages (`--vista-dpi`, `--vista-paginas 1-3`). |
| **Variants** | `--definir soluciones` defines a macro before compiling, e.g. to build an exam's answer key from the same source. |
| **Archival and accessible PDF** | `--pdfa` builds PDF/A-2b (or 1b, 2u, 3b, 3u) and `--etiquetado` a tagged PDF for screen readers, without editing the document. |
| **Agent-friendly output** | `--json` returns engine, passes, pages, errors and warnings as JSON. |

```bash
python3 scripts/compile.py thesis/main.tex --vista          # PDF + previews
python3 scripts/compile.py paper.tex --mensajes en          # messages in English
python3 scripts/compile.py doc.tex --motor lualatex --json  # force engine, JSON output
python3 scripts/compile.py thesis/main.tex --pdfa           # PDF/A for the repository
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
python3 scripts/review.py thesis/main.tex --estadisticas  # word count only
```

## ATS-friendly CVs

Many companies screen CVs with an ATS (*applicant tracking system*) that reads
the text of the PDF. The `ats` option of `meowtex-cv` produces a layout these
systems parse well: one column, standard section names, no tables or icons,
text separators, no ligatures or hyphenation, and text mapped to Unicode. The
same commands (`\cventrada`, `\cvhabilidad`…) work for both the visual and
the ATS layout.

`scripts/check_ats.py` checks the PDF the way an ATS would and gives a
score: extractable text, fonts, odd characters, contact details, standard
sections, likely columns, images, pages and dates. With `--oferta` it compares
the CV with a job posting and lists the missing keywords.

```bash
python3 scripts/check_ats.py my-cv.pdf --oferta posting.txt --mensajes en
```

<img src="docs/img/cv-ats.png" width="260" alt="ATS-friendly CV">

## Diagrams

`meowtex-diagrams` draws with short commands and the meowTeX palette:

- **Flowcharts** to explain code: `\inicio` (start), `\proceso`, `\decision`,
  `\es` (input/output), `\subrutina`, `\fin` (end). Nodes stack and connect
  automatically; `\conectasi`, `\conectano`, `\conectacodo` and
  `\conectaretorno` handle branches and loops, with "Yes/No" in the document language.
- **Graphs:** `\vertice`, `\arista[weight]`, `\arco` (directed) and
  `\grafocircular{A,B,C}{A-B/3, B-C}`, which places vertices for you.
- **Trees:** `\arbol{[Root [Child] [Child]]}` for hierarchies and `\arbolbinario` for data structures.
- **Automata:** `\estado[inicial, final]`, `\transicion` and `\bucle`.

<img src="docs/img/diagrams.png" width="420" alt="Flowchart of a linear search">

Full gallery in [`examples/diagrams/`](examples/diagrams/main.tex).

Diagrams that already exist in **Mermaid, Graphviz or PlantUML** are included
as they are: `\diagramaexterno{flow.mmd}` (also `.dot` and `.puml`), and the
compiler builds the PDF with `scripts/diagram.py` when the source changes, in
Latin Modern and the document's colour. Gallery in
[`examples/external-diagrams/`](examples/external-diagrams/main.tex).

<img src="docs/img/external-diagrams.png" width="300" alt="Mermaid sequence diagram and Graphviz graph in a document">

## Mathematics

`meowtex-math` adds theorem environments **translated to the document
language** (`teorema`, `lema`, `proposicion`, `corolario`, `definicion`,
`ejemplo`, `ejercicio`, `observacion`, `demostracion`, `solucion`), with a
coloured rule or in boxes (`recuadros`), and matrix notation: `\matriz`,
`\determinante`, `\aumentada` (augmented, with a bar), `\opfilas` (arrow with
row operations) and `\pivote`.

`scripts/matrices.py` does the arithmetic **with exact fractions** and writes
the LaTeX for every step: Gaussian elimination, Gauss-Jordan, inverse and
determinant, so the working has no arithmetic slips.

```bash
python3 scripts/matrices.py gauss-jordan "2 1 -1 8; -3 -1 2 -11; -2 1 2 -3" --aumentada 1 --idioma en
```

<img src="docs/img/math.png" width="420" alt="Step-by-step Gauss-Jordan reduction">

## Code and pseudocode

`meowtex-code` (loaded by `meowtex`) typesets code in pure LaTeX, with no
Pygments or `--shell-escape`, so it compiles anywhere:

- `\begin{codigo}[archivo=main.py, leyenda=..., desde=10]{python}`: a box
  with file name, line numbers and a numbered caption ("Listing 1", "Código 1",
  "Quelltext 1"… by language). `\codigoarchivo` reads from a file.
- **Callouts** `(*@\llamada{1}@*)` inside the code to explain it afterwards,
  and `(*@\label{lin:x}@*)` to reference lines with `\ref`.
- `terminal` for shell sessions, `salida` for program output and `\cod{...}` inline.
- Besides the `listings` languages: JavaScript, TypeScript, Go, Rust, Kotlin, Swift, JSON and YAML.

<img src="docs/img/code.png" width="420" alt="Binary search in Python with numbered callouts">

**Pseudocode** uses the familiar `algpseudocode` syntax (`\If`, `\For`,
`\While`, `\Function`, `\Return`…), but the keywords come out in the document
language: "while … do / end while", "mientras … hacer", "pour tout … faire"…

<img src="docs/img/pseudocode.png" width="420" alt="Euclid's algorithm with Spanish keywords">

Full gallery in [`examples/code/`](examples/code/main.tex).

## Teaching and academic documents

- **Exam with answer key.** Solutions are written next to each question and
  only appear in the teacher's version, built from the same file:

  ```bash
  python3 scripts/compile.py exam.tex                                     # students
  python3 scripts/compile.py exam.tex --definir soluciones --nombre exam-key
  ```

  Multiple choice, checkboxes, fill-in blanks, parts and answer lines.
  "Question", "points", "Solution", "Page 1 of 2" and the grade table follow
  the document language.
- **Homework:** `\cabecera` (title, course, student and date in one block)
  and `ejercicio` + `solucion`, numbered 1, 2, 3.
- **Lecture notes:** the `margen` option gives a wide margin for `\notamargen{...}`.
- **Formal letter:** discreet letterhead, place and date in the letter's
  language, subject line, closing, signature, enclosures and copies.
- **Poster:** a sober `tikzposter` theme; `escalado` lets you reuse diagrams
  and tables designed for an article.

## Tables and charts from data

Give it a CSV, an Excel workbook or a JSON file and it writes the LaTeX for
you, instead of copying numbers by hand:

```bash
python3 scripts/table.py sales.csv --total --leyenda "Sales by region" -o table.tex
python3 scripts/chart.py sales.csv --tipo barras --ylabel "k€" -o chart.tex
```

- It detects the separator and whether numbers are written `1.234,5` or
  `1,234.5` (also with `%`, currency symbols or `(3)` negatives).
- Tables use `booktabs` and `siunitx` columns aligned on the decimal marker,
  with an optional total row or `longtable` for long data.
- Charts: grouped, stacked and horizontal bars, lines, areas, scatter and pie,
  styled by the `meowtex-charts` package (palette colours, light grid,
  markers that stay readable in black and white).
- Numbers are displayed with the document language's decimal marker.

<img src="docs/img/charts.png" alt="Charts generated from CSV and JSON files">

Gallery in [`examples/charts/`](examples/charts/main.tex).

## Dynamic documents

- **Mail merge.** Write `\dato{name}` in a template and get one PDF per row of
  a CSV, Excel or JSON file, or a single PDF with all of them. Text can depend
  on the row (`\sidato`, `\siigual`).

  ```bash
  python3 scripts/merge.py templates/certificate/main.tex templates/certificate/participants.csv \
    --nombre "certificate-{codigo}"
  ```
- **Versions from one file.** `\cuando{teacher}{…}` and
  `\begin{variante}{long}…\end{variante}` are switched on in the document or
  with `compile.py --definir teacher`.
- **Fillable PDF forms.** Text fields, text areas, check boxes, radio buttons
  and drop-down lists with labels above the fields, plus a paper version from
  the same source (`--definir imprimir`).
- **Track changes.** `scripts/diff.py old.tex new.tex` (or `--git HEAD~3`)
  builds a PDF with additions underlined and deletions struck through, using
  `latexdiff`.

## PDF tools

`scripts/pdf.py` covers the everyday jobs on finished PDFs, with the same
clear messages as the compiler:

```bash
python3 scripts/pdf.py unir cover.pdf thesis.pdf annex.pdf -o full.pdf
python3 scripts/pdf.py extraer thesis.pdf 1-3,10-z -o excerpt.pdf
python3 scripts/pdf.py comprimir report.pdf --calidad pantalla      # for e-mail
python3 scripts/pdf.py proteger contract.pdf --clave "…" --sin-copiar
python3 scripts/pdf.py sellar report.pdf --texto DRAFT
python3 scripts/pdf.py pdfa scanned.pdf                            # PDF/A-2b
```

Also `dividir` (split), `rotar`, `desproteger` and `info`. Outputs never
overwrite the input, compression never returns a bigger file, and passwords
stay out of the process list.

## From scans and handwriting to LaTeX

For scanned PDFs, photos or handwritten notes, `scripts/transcribe.py`
prepares the pages for Claude to read and transcribe in small batches, with
profiles for general text, handwritten notes, maths, business documents and
legal texts. Doubtful readings are marked (`\dudoso`, `\ilegible`) instead
of guessed, counted at the end of the working version and removed in the
final one.

```bash
python3 scripts/transcribe.py preparar notes.pdf --perfil matematicas --mitades
python3 scripts/transcribe.py estado notes-latex       # next batch and its images
python3 scripts/compile.py notes-latex/main.tex --definir limpio --nombre final
```

## From Markdown or Word to LaTeX

`scripts/convert.py` turns a `.md` or `.docx` file into a complete meowTeX
document: headings, lists, `booktabs` tables, images, links, footnotes,
maths, code blocks (`codigo`, `terminal`, `salida`) and callouts. GitHub
alerts (`> [!NOTE]`, `> [!WARNING]`) and `::: nota` divs become `nota`,
`aviso` and `idea` boxes.

```bash
python3 scripts/convert.py notes.md --compilar               # notes.tex + PDF
python3 scripts/convert.py report.docx -o out/ --portada      # images in out/img/
```

It uses pandoc when installed (which also reads `.odt`, `.html`, `.rtf`,
`.epub`). Otherwise it falls back to its own converter, standard library
only, which covers everyday Markdown and Word, equations included. The
language is detected from the text (`--idioma` to set it).

## Languages

Every template accepts `idioma=`: `es`, `en`, `en-gb`, `pt`, `pt-br`, `fr`,
`de`, `it`, `ca`, `gl`, `eu`, `nl`, `pl`, `ru`, `uk`, `el`, `ar`, `he`, or any
`babel` language name. meowTeX adjusts hyphenation, names ("Table",
"Contents", "References"…), dates, quotes, the **decimal comma or point** of
`siunitx` and its own strings (boxes, keywords, theorem names, pseudocode,
exam and letter labels). `otros=en/fr` mixes languages in one document, for
example for a thesis abstract.

<img src="docs/img/languages.png" alt="The same report in French, Russian and Arabic">

[`examples/languages/`](examples/languages/) has the same report in eight
languages. For non-Latin scripts, pick a font that covers them
(`fuente={DejaVu Serif}`, `fuente={Noto Naskh Arabic}`…).

## Citation styles and formatting

```latex
\usepackage[idioma=en, citas=apa]{meowtex}     % citations and bibliography
\addbibresource{references.bib}
...
\textcite{knuth1984} · \parencite{lamport1994}
\printbibliography
```

| `citas=` | Style | Typical use |
|---|---|---|
| `apa` | APA 7th ed. | Psychology, education, social sciences |
| `ieee` | IEEE | Engineering, computer science |
| `vancouver` | Vancouver / ICMJE | Medicine and health sciences |
| `chicago` | Chicago author-date | Humanities, history |
| `iso690` | ISO 690 | National standards based on ISO |
| `harvard` | Generic author-year | Business, economics |
| `numerica` | Compact numeric | Sciences in general |

`formato=apa` also applies the **APA 7 page format** (Times 12 pt, double
spacing, 2.54 cm margins, indentation, heading levels and student title
page), and the `ieee-article` template uses IEEE's official class.

Have DOIs? `scripts/doi.py` writes the entries for you from the official
metadata (doi.org and Crossref), with acronyms protected, `--` page ranges
and readable keys, and never adds the same DOI twice:

```bash
python3 scripts/doi.py 10.1038/nature14539 10.1109/CVPR.2016.90 --bib references.bib
```

## Style

- **Typography:** Latin Modern, LaTeX's classic typeface (default, also for
  CVs and slides), TeX Gyre Termes (Times-like), Pagella (Palatino-like) or
  Heros (sans serif), with matching maths. With XeLaTeX or LuaLaTeX any system
  font works: `fuente={Source Serif 4}`.
- **Colour:** discreet palettes `azul`, `oceano` (used for CVs), `gris`,
  `verde` and `burdeos` (`color=gris` for black-and-white documents).
- **Options:** `compacto` (2 cm margins), `margen` (wide margin for notes), `sans`.

Every option and command is documented in [`docs/reference.md`](docs/reference.md) (Spanish).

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

On macOS, [MacTeX](https://tug.org/mactex/); on Windows, [TeX Live](https://tug.org/texlive/) or [MiKTeX](https://miktex.org/).

## As a Claude skill

[`SKILL.md`](SKILL.md) is a router: depending on the request (a CV, a thesis,
an exam, converting a Word file, fixing a `.tex` that does not compile…) it
tells Claude which workflow to follow, which template to use and which guide
from [`guides/`](guides/) to read. The guides (CVs and ATS, citation styles,
long documents, errors, tables, diagrams, maths, code, exams, posters,
presentations, languages, conversion, dynamic documents, PDF tools and
scanned documents) are only loaded when needed, so the
skill stays light.

- **Claude Code:** clone the repository into `~/.claude/skills/meowtex` (or
  `.claude/skills/meowtex` inside your project).
- **Claude.ai:** zip the folder and upload it as a custom skill in Claude's settings.

Example requests: *"Make me a CV in English from this text"*, *"Turn these
notes into an APA paper"*, *"Prepare an IEEE paper with these results"*,
*"Write a 10-question exam with an answer key"*.

## Repository layout

```
meowtex/
├── SKILL.md                 instructions for Claude (workflow router)
├── guides/                  topic guides Claude reads on demand
├── scripts/
│   ├── compile.py           compilation engine
│   ├── new.sh               new document from a template
│   ├── check_ats.py         checks whether a CV PDF is ATS-readable
│   ├── matrices.py          Gauss, inverse and determinant steps in LaTeX
│   ├── convert.py           Markdown or Word → LaTeX (with or without pandoc)
│   ├── review.py            lint, citation check and statistics
│   ├── doi.py               .bib entries from DOIs
│   ├── table.py             CSV, Excel or JSON → booktabs table
│   ├── chart.py             CSV, Excel or JSON → pgfplots chart
│   ├── merge.py             mail merge: one PDF per data row
│   ├── diff.py              PDF with the changes between two versions
│   ├── pdf.py               merge, extract, compress, protect, stamp, PDF/A
│   ├── transcribe.py        scans and handwriting: pages, batches, progress
│   ├── diagram.py           Mermaid, Graphviz and PlantUML → PDF
│   ├── build.sh             builds every template into build/
│   └── test.sh              test suite (used by CI)
├── tex/                     packages: meowtex, meowtex-language, meowtex-citations,
│                            meowtex-cv, meowtex-diagrams, meowtex-math, meowtex-code,
│                            meowtex-exam, meowtex-letter, meowtex-poster,
│                            meowtex-charts, meowtex-cheatsheet, meowtex-invoice,
│                            meowtex-dynamic, meowtex-forms, meowtex-transcription,
│                            meowtex-base and the Beamer theme
├── templates/               report, thesis, book, apa, ieee-article, article-2col,
│                            lab-report, cv, cv-ats*, cv-academic, cover-letter, letter,
│                            invoice, one-pager, presentation, poster, exam, homework,
│                            notes, cheatsheet, cheatsheet-exam, refcard, certificate,
│                            form
├── examples/                galleries: languages, diagrams, external diagrams, maths, code,
│                            charts, conversion
├── tests/                   broken documents and sample data for the test suite
└── docs/                    reference, roadmap and screenshots
```

## Contributing

1. Work on the `Dev` branch.
2. A new template is a folder `templates/<name>/main.tex`; CI compiles it automatically.
3. To translate meowTeX's strings into another language, add a `\mtx@str{...}`
   line in `tex/meowtex-language.sty`; for compiler messages, an entry in `UI`
   and `ERRORES` in `scripts/compile.py`.
4. Before opening a PR, `scripts/test.sh` must end with "Todo correcto".
5. Commits, PR descriptions and code comments in English; user-facing
   messages may be in several languages.

Upcoming work is listed in the [roadmap](docs/roadmap.md) (Spanish).

## License

[MIT](LICENSE).
