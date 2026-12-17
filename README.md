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
| [`informe`](templates/informe/main.tex) | Technical or business reports: title page, contents, tables, charts and callout boxes. | `article` + `meowtex` |
| [`tesis`](templates/tesis/main.tex) | Bachelor's, master's or PhD thesis: front matter, bilingual abstract, chapters, bibliography, appendices. | `report` + `meowtex` |
| [`apa`](templates/apa/main.tex) | Academic paper with **APA 7 formatting and citations** (student title page, double spacing, APA headings). | `article` + `meowtex` |
| [`articulo-ieee`](templates/articulo-ieee/main.tex) | Conference paper with the **official IEEEtran class** and IEEE references. | `IEEEtran` |
| [`cv`](templates/cv/main.tex) | One-page CV, clean and easy to read. | `article` + `meowtex-cv` |
| [`cv-ats`](templates/cv-ats/main.tex) | **ATS-friendly** CV, reverse chronological, for experienced profiles. | `meowtex-cv` with `ats` |
| [`cv-ats-junior`](templates/cv-ats-junior/main.tex) | ATS-friendly CV for recent graduates: education and projects first. | `meowtex-cv` with `ats` |
| [`cv-ats-en`](templates/cv-ats-en/main.tex) | US résumé, letter paper, hybrid format (skills first). | `meowtex-cv` with `ats` |
| [`presentacion`](templates/presentacion/main.tex) | 16:9 slides with a sober Beamer theme. | `beamer` + `meowtex` theme |
| [`examen`](templates/examen/main.tex) | Exam with a points table and an **answer key built from the same file**. | `exam` + `meowtex-examen` |
| [`tarea`](templates/tarea/main.tex) | Homework or problem set with worked solutions. | `article` + `meowtex-mate` |
| [`apuntes`](templates/apuntes/main.tex) | Lecture notes with a wide margin for side notes, theorems, code and pseudocode. | `article` + `meowtex` |
| [`carta`](templates/carta/main.tex) | Formal letter with letterhead, date, subject, signature and enclosures. | `article` + `meowtex-carta` |
| [`poster`](templates/poster/main.tex) | Two-column A0 scientific poster. | `tikzposter` + `meowtex-poster` |

<table>
  <tr>
    <td align="center"><img src="docs/img/informe.png" width="180" alt="Report title page"><br><sub>informe</sub></td>
    <td align="center"><img src="docs/img/informe-interior.png" width="180" alt="Report inner page"><br><sub>informe (inner page)</sub></td>
    <td align="center"><img src="docs/img/tesis.png" width="180" alt="Thesis title page"><br><sub>tesis</sub></td>
    <td align="center"><img src="docs/img/cv.png" width="180" alt="CV"><br><sub>cv</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/apa.png" width="180" alt="APA paper"><br><sub>apa</sub></td>
    <td align="center"><img src="docs/img/articulo-ieee.png" width="180" alt="IEEE paper"><br><sub>articulo-ieee</sub></td>
    <td colspan="2" align="center"><img src="docs/img/presentacion.png" width="360" alt="Presentation title slide"><br><sub>presentacion</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/examen.png" width="180" alt="Exam"><br><sub>examen</sub></td>
    <td align="center"><img src="docs/img/examen-soluciones.png" width="180" alt="Exam answer key"><br><sub>examen (answer key)</sub></td>
    <td align="center"><img src="docs/img/tarea.png" width="180" alt="Homework"><br><sub>tarea</sub></td>
    <td align="center"><img src="docs/img/apuntes.png" width="180" alt="Lecture notes"><br><sub>apuntes</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/carta.png" width="180" alt="Formal letter"><br><sub>carta</sub></td>
    <td align="center"><img src="docs/img/poster.png" width="180" alt="Scientific poster"><br><sub>poster</sub></td>
    <td></td><td></td>
  </tr>
</table>

PDFs of every template and example are built on each push: open the latest
**Compilar y probar** run and download the `meowtex-pdf` artifact.

## Getting started

```bash
git clone https://github.com/meoowly/meowtex.git && cd meowtex

scripts/nuevo.sh informe ~/documents/my-report       # copy a template
python3 scripts/compilar.py ~/documents/my-report     # compile (folder or .tex)
```

## The compilation engine

`scripts/compilar.py` is a self-contained compiler (Python, no dependencies)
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
| **Agent-friendly output** | `--json` returns engine, passes, pages, errors and warnings as JSON. |

```bash
python3 scripts/compilar.py thesis/main.tex --vista          # PDF + previews
python3 scripts/compilar.py paper.tex --mensajes en          # messages in English
python3 scripts/compilar.py doc.tex --motor lualatex --json  # force engine, JSON output
```

## ATS-friendly CVs

Many companies screen CVs with an ATS (*applicant tracking system*) that reads
the text of the PDF. The `ats` option of `meowtex-cv` produces a layout these
systems parse well: one column, standard section names, no tables or icons,
text separators, no ligatures or hyphenation, and text mapped to Unicode. The
same commands (`\cventrada`, `\cvhabilidad`…) work for both the visual and
the ATS layout.

`scripts/revisar_ats.py` checks the PDF the way an ATS would and gives a
score: extractable text, fonts, odd characters, contact details, standard
sections, likely columns, images, pages and dates. With `--oferta` it compares
the CV with a job posting and lists the missing keywords.

```bash
python3 scripts/revisar_ats.py my-cv.pdf --oferta posting.txt --mensajes en
```

<img src="docs/img/cv-ats.png" width="260" alt="ATS-friendly CV">

## Diagrams

`meowtex-diagramas` draws with short commands and the meowTeX palette:

- **Flowcharts** to explain code: `\inicio` (start), `\proceso`, `\decision`,
  `\es` (input/output), `\subrutina`, `\fin` (end). Nodes stack and connect
  automatically; `\conectasi`, `\conectano`, `\conectacodo` and
  `\conectaretorno` handle branches and loops, with "Yes/No" in the document language.
- **Graphs:** `\vertice`, `\arista[weight]`, `\arco` (directed) and
  `\grafocircular{A,B,C}{A-B/3, B-C}`, which places vertices for you.
- **Trees:** `\arbol{[Root [Child] [Child]]}` for hierarchies and `\arbolbinario` for data structures.
- **Automata:** `\estado[inicial, final]`, `\transicion` and `\bucle`.

<img src="docs/img/diagramas.png" width="420" alt="Flowchart of a linear search">

Full gallery in [`ejemplos/diagramas/`](ejemplos/diagramas/main.tex).

## Mathematics

`meowtex-mate` adds theorem environments **translated to the document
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

<img src="docs/img/matematicas.png" width="420" alt="Step-by-step Gauss-Jordan reduction">

## Code and pseudocode

`meowtex-codigo` (loaded by `meowtex`) typesets code in pure LaTeX, with no
Pygments or `--shell-escape`, so it compiles anywhere:

- `\begin{codigo}[archivo=main.py, leyenda=..., desde=10]{python}`: a box
  with file name, line numbers and a numbered caption ("Listing 1", "Código 1",
  "Quelltext 1"… by language). `\codigoarchivo` reads from a file.
- **Callouts** `(*@\llamada{1}@*)` inside the code to explain it afterwards,
  and `(*@\label{lin:x}@*)` to reference lines with `\ref`.
- `terminal` for shell sessions, `salida` for program output and `\cod{...}` inline.
- Besides the `listings` languages: JavaScript, TypeScript, Go, Rust, Kotlin, Swift, JSON and YAML.

<img src="docs/img/codigo.png" width="420" alt="Binary search in Python with numbered callouts">

**Pseudocode** uses the familiar `algpseudocode` syntax (`\If`, `\For`,
`\While`, `\Function`, `\Return`…), but the keywords come out in the document
language: "while … do / end while", "mientras … hacer", "pour tout … faire"…

<img src="docs/img/pseudocodigo.png" width="420" alt="Euclid's algorithm with Spanish keywords">

Full gallery in [`ejemplos/codigo/`](ejemplos/codigo/main.tex).

## Teaching and academic documents

- **Exam with answer key.** Solutions are written next to each question and
  only appear in the teacher's version, built from the same file:

  ```bash
  python3 scripts/compilar.py exam.tex                                     # students
  python3 scripts/compilar.py exam.tex --definir soluciones --nombre exam-key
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

## From Markdown or Word to LaTeX

`scripts/convertir.py` turns a `.md` or `.docx` file into a complete meowTeX
document: headings, lists, `booktabs` tables, images, links, footnotes,
maths, code blocks (`codigo`, `terminal`, `salida`) and callouts. GitHub
alerts (`> [!NOTE]`, `> [!WARNING]`) and `::: nota` divs become `nota`,
`aviso` and `idea` boxes.

```bash
python3 scripts/convertir.py notes.md --compilar               # notes.tex + PDF
python3 scripts/convertir.py report.docx -o out/ --portada      # images in out/img/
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

<img src="docs/img/idiomas.png" alt="The same report in French, Russian and Arabic">

[`ejemplos/idiomas/`](ejemplos/idiomas/) has the same report in eight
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
page), and the `articulo-ieee` template uses IEEE's official class.

## Style

- **Typography:** Latin Modern, LaTeX's classic typeface (default, also for
  CVs and slides), TeX Gyre Termes (Times-like), Pagella (Palatino-like) or
  Heros (sans serif), with matching maths. With XeLaTeX or LuaLaTeX any system
  font works: `fuente={Source Serif 4}`.
- **Colour:** discreet palettes `azul`, `oceano` (used for CVs), `gris`,
  `verde` and `burdeos` (`color=gris` for black-and-white documents).
- **Options:** `compacto` (2 cm margins), `margen` (wide margin for notes), `sans`.

Every option and command is documented in [`docs/referencia.md`](docs/referencia.md) (Spanish).

## Requirements

TeX Live 2022 or later and Python 3.8+. On Debian/Ubuntu:

```bash
sudo apt install texlive-latex-recommended texlive-latex-extra texlive-fonts-recommended \
  texlive-science texlive-xetex texlive-luatex texlive-publishers texlive-bibtex-extra biber \
  texlive-lang-spanish texlive-lang-english texlive-lang-european texlive-lang-french \
  texlive-lang-german texlive-lang-italian texlive-lang-portuguese texlive-lang-cyrillic \
  lmodern tex-gyre fonts-texgyre fonts-texgyre-math poppler-utils pandoc
```

`pandoc` is optional: only `convertir.py` uses it, and it works without it.

On macOS, [MacTeX](https://tug.org/mactex/); on Windows, [TeX Live](https://tug.org/texlive/) or [MiKTeX](https://miktex.org/).

## As a Claude skill

[`SKILL.md`](SKILL.md) is a router: depending on the request (a CV, a thesis,
an exam, converting a Word file, fixing a `.tex` that does not compile…) it
tells Claude which workflow to follow, which template to use and which guide
from [`guias/`](guias/) to read. The guides (CVs and ATS, citation styles,
long documents, errors, tables, diagrams, maths, code, exams, posters,
presentations, languages and conversion) are only loaded when needed, so the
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
├── guias/                   topic guides Claude reads on demand
├── scripts/
│   ├── compilar.py          compilation engine
│   ├── nuevo.sh             new document from a template
│   ├── revisar_ats.py       checks whether a CV PDF is ATS-readable
│   ├── matrices.py          Gauss, inverse and determinant steps in LaTeX
│   ├── convertir.py         Markdown or Word → LaTeX (with or without pandoc)
│   ├── build.sh             builds every template into build/
│   └── probar.sh            test suite (used by CI)
├── tex/                     packages: meowtex, meowtex-idioma, meowtex-citas,
│                            meowtex-cv, meowtex-diagramas, meowtex-mate, meowtex-codigo,
│                            meowtex-examen, meowtex-carta, meowtex-poster,
│                            meowtex-base and the Beamer theme
├── templates/               informe, tesis, apa, articulo-ieee, cv, cv-ats*, presentacion,
│                            examen, tarea, apuntes, carta, poster
├── ejemplos/                galleries: languages, diagrams, maths, code, conversion
├── pruebas/errores/         deliberately broken documents to test diagnostics
└── docs/                    reference, roadmap and screenshots
```

## Contributing

1. Work on the `Dev` branch.
2. A new template is a folder `templates/<name>/main.tex`; CI compiles it automatically.
3. To translate meowTeX's strings into another language, add a `\mtx@str{...}`
   line in `tex/meowtex-idioma.sty`; for compiler messages, an entry in `UI`
   and `ERRORES` in `scripts/compilar.py`.
4. Before opening a PR, `scripts/probar.sh` must end with "Todo correcto".
5. Commits, PR descriptions and code comments in English; user-facing
   messages may be in several languages.

Upcoming work is listed in the [roadmap](docs/hoja-de-ruta.md) (Spanish).

## License

[MIT](LICENSE).
