# meowTeX reference

## Packages

| Package | Use |
|---|---|
| `meowtex` | Document style (`article`, `report`, `book`). Loads `meowtex-language` and, when asked, `meowtex-citations`. |
| `meowtex-language` | Language, typeface and number format. Use it on its own only with Beamer, IEEE or other classes that bring their own layout. |
| `meowtex-citations` | Citation styles with biblatex + Biber. Loaded by `meowtex` with `citations=`. |
| `meowtex-cv` | CV / résumé components. |
| `meowtex-diagrams` | Flowcharts, graphs, trees and automata. |
| `meowtex-math` | Translated theorem environments and step-by-step matrices. |
| `meowtex-code` | Code and pseudocode. Loaded by `meowtex`. |
| `meowtex-exam` | Exams with the `exam` class and an answer key. |
| `meowtex-letter` | Formal letters. |
| `meowtex-poster` | Poster theme for `tikzposter`. |
| `meowtex-charts` | `pgfplots` styles for data charts. |
| `meowtex-cheatsheet` | Cheat sheets, formula sheets and reference cards. |
| `meowtex-invoice` | Invoices and quotes with computed totals. |
| `meowtex-dynamic` | Fields for mail merge, conditional text and version switches. |
| `meowtex-forms` | Fillable PDF forms (or their printable version). |
| `meowtex-transcription` | Doubtful and unreadable marks for transcriptions. |
| `meowtex-base` | Colour palettes. |
| `beamerthememeowtex` | Beamer theme: `\usetheme[color=blue]{meowtex}`. |

## `meowtex` options

```latex
\usepackage[language=en, secondary=es, citations=apa, format=standard,
            color=blue, font=pagella, compact]{meowtex}
```

| Option | Values | Default |
|---|---|---|
| `language` | `en` `en-gb` `en-us` `es` `es-mx` `pt` `pt-br` `fr` `de` `it` `ca` `gl` `eu` `nl` `pl` `ru` `uk` `el` `ar` `he` or a babel name | `en` |
| `secondary` | secondary languages separated by `/` (`es/fr`) | — |
| `font` | `lmodern` (Latin Modern) `termes` (Times-like) `pagella` `heros` or a system family (XeLaTeX/LuaLaTeX only) | `lmodern` (`termes` with `format=apa`) |
| `sans` | sans-serif body text | no |
| `citations` | `apa` `ieee` `vancouver` `chicago` `iso690` `harvard` `numeric` | no bibliography |
| `format` | `standard`, `apa` | `standard` |
| `color` | `blue` `ocean` `gray` `green` `burgundy` `slate` `teal` `earth` `navy-gold` `blues` `greens` `wine` `plum` (see [palettes](#palettes)) | `blue` (`ocean` for CVs) |
| `paper` | `a4` `letter` `a5` `legal` | `a4` (`letter` with `format=apa`) |
| `compact` | 2 cm margins | no |
| `marginnotes` | wide right margin for `\margintext` | no |
| `watermark` | diagonal text on every page (`DRAFT`, `CONFIDENTIAL`…) | — |

### `format=apa`

Letter paper, 2.54 cm margins, Times (TeX Gyre Termes) 12 pt, double
spacing, 1.27 cm indent, page number at the top right, APA table and figure
titles and the five heading levels:

| Command | APA level |
|---|---|
| `\section` | 1: centred, bold |
| `\subsection` | 2: flush left, bold |
| `\subsubsection` | 3: flush left, bold italic |
| `\paragraph` | 4: indented, bold, ends with a period |
| `\subparagraph` | 5: indented, bold italic, ends with a period |

## `meowtex` commands

| Command / environment | Description |
|---|---|
| `\subtitle{…}` | Title page subtitle. |
| `\institution{…}` | Institution or company. |
| `\titlepageinfo{…}` | Extra title page lines (course, supervisor, version…). Accepts `\\`. |
| `\shorttitle{…}` | Title for the running head (in `article`). |
| `\compactheader` | Compact title block (title and `\subtitle` on the left; `\author` and `\date` on the right). For homework and notes. |
| `\margintext{…}` | Margin note; the `marginnotes` option makes room for them. |
| `\mtxtitlepage` | Title page (in APA, the student title page). |
| `\mtxtitle` | Centred bold title at the start of the text (APA). |
| `\keywords{…}` | "Keywords:" translated to the active language. |
| `note`, `warning`, `tip` | Boxes. Optional title: `\begin{note}[Title]`. |
| `\mtxstring{keywords}` | Translated strings: `note`, `warning`, `tip`, `keywords`, `listing`. |
| `\mtxdefinestrings{language}{note}{warning}{tip}{keywords}{listing}` | Adds or changes translations. |
| `\mtxpalette{name}` | Switches the palette at any point. |
| `\mtxdefinepalette{name}{primary}{accent}{s3}{s4}{s5}{s6}` | Creates a palette (HTML colours without `#`); then `color=name`. |

Colours: `mtxText`, `mtxPrimary`, `mtxAccent`, `mtxGray`, `mtxRule`,
`mtxBackground`, the series `mtxSeries3`…`mtxSeries6` and, for text on top
of each fill, `mtxOnPrimary`, `mtxOnAccent`, `mtxOnSeries3`…`mtxOnSeries6`
(white or `mtxText` depending on how dark the fill is).

### Palettes

| Palette | Primary | Accent | Character |
|---|---|---|---|
| `blue` | `#1F3A5F` | `#2E6DA4` | Default: navy with varied series. |
| `ocean` | `#14628F` | `#14628F` | A single blue; the CV palette. |
| `gray` | `#2B2B2B` | `#6B6B6B` | Greys: for black-and-white printing. |
| `green` | `#1E4D3B` | `#3C7A5E` | Dark green. |
| `burgundy` | `#5C1A1B` | `#8C2F2F` | Burgundy. |
| `slate` | `#2F3E4E` | `#5C7A99` | Slate with copper series. |
| `teal` | `#0F4C5C` | `#2A8C82` | Teal with ochre. |
| `earth` | `#4E3426` | `#A0522D` | Brown and sienna, warm tones. |
| `navy-gold` | `#1B2A4A` | `#B08D2E` | Navy and gold: certificates, formal title pages. |
| `blues` | `#0B2545` | `#1F5F8B` | Range of blues: everything in one hue. |
| `greens` | `#1B4332` | `#2D6A4F` | Range of greens. |
| `wine` | `#5E1224` | `#A4161A` | Crimson and wine. |
| `plum` | `#3C1E4F` | `#6F4A8E` | Plum and lavender. |

The single-hue palettes (`blues`, `greens`, `wine`, `plum`) draw every chart
series in the same family: very unified, but with more than four series
they are hard to tell apart; use a two-tone palette then. Samples of all of
them in [`examples/palettes`](../examples/palettes/main.tex).

| Command or environment | Use |
|---|---|
| `\watermark{TEXT}` | Sets (or, when empty, removes) the watermark from the current page on. |
| `\begin{landscapepage}` … `\end{landscapepage}` | Landscape pages for wide tables or figures; viewers show them rotated. |

With the `book` class (or `twoside`), the page number goes on the outer
edge, the chapter on even pages and the section on odd pages, and blank
pages before a chapter have no header. In `\frontmatter` and `\backmatter`
the header shows only the chapter title.

Packages already loaded: `amsmath` (+ `amssymb` or `unicode-math`), `graphicx`,
`booktabs`, `tabularx`, `enumitem`, `caption`, `siunitx`, `listings`, `tikz`,
`tcolorbox`, `titlesec`, `fancyhdr`, `setspace`, `microtype`, `csquotes`, `hyperref`.
`tcolorbox` comes with its `skins`, `breakable`, `hooks` and `listings` libraries only,
which load faster than `most`; add others with `\tcbuselibrary{theorems,raster}`.

## Citation styles (`citations=`)

| Value | biblatex style | Typical citation |
|---|---|---|
| `apa` | `apa` | (Knuth, 1984) |
| `ieee` | `ieee` | [1] |
| `vancouver` | `vancouver` | (1) |
| `chicago` | `biblatex-chicago`, author-date | (Knuth 1984) |
| `iso690` | `iso-authoryear` | (KNUTH, 1984) |
| `harvard` | `authoryear` | (Knuth, 1984) |
| `numeric` | `numeric-comp` | [1–3] |

## `meowtex-cv`

```latex
\usepackage[language=en, color=blue, font=heros, ats, paper=letter]{meowtex-cv}
```

| Option | Effect |
|---|---|
| `ats` | Layout for applicant tracking systems: one column, no two-column rows or level boxes, text separators, no ligatures or hyphenation. |
| `paper` | `a4` (default) or `letter`. |
| `color`, `language`, `font`… | As in `meowtex`. |

The name and role in `\cvheader` go into the PDF metadata (author and title).

| Command | Description |
|---|---|
| `\cvheader{Name}{Role}{Contact}` | Header; separate the items with `\cvsep`. |
| `\cvsection{Title}` | Section. |
| `\cventry{Dates}{Role}{Organisation}{Place}{Description}` | Experience or education (accepts `itemize`). |
| `\cvskill{Category}{Items}` | Skills row. |
| `\cvlevel{Language}{1-5}{Text}` | Language level. |
| `\cvcompetencies{A, B, C}` | Key skills on one line, bold and separated by "\|". |
| `\cvlabelwidth` | Width of the left column (2.9 cm). |
| `\cvitem{Label}{Text}` | Simple row (projects, talks, awards, teaching). |
| `\myname{Last, F.}` | Your name as it appears in author lists. |
| `\begin{cvpublications}` `\cvpub{Authors}{Title}{Journal, vol., pp.}{Year}{DOI}` | Numbered publications; your name in bold and the DOI linked. |

## `scripts/check_ats.py`

```
check_ats.py CV.pdf [--job POSTING.txt] [--json] [--minimum N]
```

Checks: extractable text, embedded fonts with a Unicode map, ligatures or
unreadable glyphs, email and phone, standard sections (experience,
education, skills in several languages), headings that share a line (a
sign of columns), images, page count and dates. With `--job`, it compares
the most frequent keywords of the job posting with the CV. `--minimum`
makes it exit with code 1 when the score is lower.

## `meowtex-diagrams`

```latex
\usepackage{meowtex-diagrams}
```

### Flowcharts

```latex
\begin{flowchart}
  \startnode{start}{Start}
  \processnode{p}{$i \gets 0$}
  \decisionnode{d}{$i < n$}
  \processnode{q}{Process $a_i$}           % not joined automatically after a decision
  \endnode{stop}{End}
  \connectyes{d}{q}
  \connectno{d}{stop}
\end{flowchart}
```

| Command | Shape |
|---|---|
| `\startnode`, `\endnode` | Terminal (rounded rectangle) |
| `\processnode` | Rectangle |
| `\subroutinenode` | Rectangle with a double border |
| `\decisionnode` | Diamond |
| `\ionode` | Input/output (parallelogram) |

All of them take `[position]` (`right=of d`, `left=of d`…) as the first
optional argument; without a position, the node goes below the previous one
and is joined to it with an arrow (except after a decision). Connections:
`\connect[label]{a}{b}`, `\connectyes`, `\connectno`, `\connectelbow`
(horizontal, then vertical) and `\connectback` (returns on the left). For
special cases any TikZ `\draw[mtx/arrow] …` works.

### Graphs, trees and automata

| Command | Description |
|---|---|
| `\begin{graphdiagram}…\end{graphdiagram}` | Canvas for graphs. |
| `\vertex[opt]{id}{(x,y)}{label}` | Vertex. |
| `\edge[weight][opt]{a}{b}` / `\arc[weight][opt]{a}{b}` | Edge / directed edge (`opt`: `bend left`…). |
| `\graphloop[weight]{a}` | Loop on a vertex. |
| `\circulargraph[directed, radius=2cm]{A,B,C}{A-B/3, B-C}` | Graph with its vertices on a circle; the weight goes after `/`. |
| `\tree{[A [B] [C]]}` | Hierarchical tree (`forest` syntax). |
| `\binarytree{[8 [3] [10]]}` | Tree with circular nodes; `[,phantom]` leaves a gap. |
| `\begin{automaton}…\end{automaton}` | Canvas for automata. |
| `\state[initial, final, right=of q0]{id}{label}` | State. |
| `\transition[bend left]{a}{b}{symbols}` | Transition. |
| `\stateloop[above]{a}{symbols}` | Transition to itself. |

`\mtxyes` and `\mtxno` give "Yes" and "No" in the active language. The TikZ
styles (`mtx/process`, `mtx/arrow`, `mtx/vertex`…) can be used directly.

### External diagrams

`\externaldiagram[includegraphics options]{file.mmd|.dot|.gv|.puml}`
includes `file.pdf`. Without options, at natural size, scaled down to the
line width and to 45 % of the text height if larger. If the PDF does not
exist, it shows a box with the file name. `compile.py` generates the PDFs
that are missing or older than their source, in the colour of the
document's `color=` option.

```
diagram.py SOURCE... [-o OUTPUT] [--format pdf|png|svg] [--color PALETTE|#RRGGBB]
           [--no-style] [--json]
```

Mermaid with `mmdc` (or `npx`, which gets a fixed version of mermaid-cli) and Chrome/Chromium
(`PUPPETEER_EXECUTABLE_PATH` if it is not found); Graphviz with `dot`
(honours `layout=`); PlantUML with `plantuml` and `rsvg-convert` for the PDF.
Attributes written in the source take precedence over the meowTeX style.

## `meowtex-math`

```latex
\usepackage[boxed, bychapter]{meowtex-math}
```

| Option | Effect |
|---|---|
| `boxed` | Theorems and definitions in soft boxes (default: coloured line on the left). |
| `bychapter` | Numbering by chapter instead of by section. |
| `continuous` | Plain numbering 1, 2, 3 (homework, exams). |

Environments (named in the active language; optional title in brackets):
`theorem`, `lemma`, `proposition`, `corollary` (italic); `definition`,
`example`, `exercise` (upright); `remark` (unnumbered); `proof` and
`solution` (end with □). They share one counter. For another language:
`\mtxdefinenames{language}{Theorem}{Lemma}…{Proof}{Solution}`.

| Command | Result |
|---|---|
| `\mat{1 & 2 \\ 3 & 4}` | Matrix in brackets. |
| `\determinant{…}` | Determinant (bars). |
| `\augmented{k}{…}` | Augmented matrix with the bar before the last `k` columns. |
| `\rowops{R_2 \to R_2 - 3R_1, R_3 \to R_3 + R_1}` | Arrow with the row operations. |
| `\pivot{x}` | Highlights a pivot. |

### `scripts/matrices.py`

```
matrices.py gauss|gauss-jordan|inverse|determinant MATRIX [--augmented K] [--language en|es|pt] [--by-line N]
```

`MATRIX`: rows separated by `;` (fractions such as `1/2` are accepted) or
JSON (`[[1,2],[3,4]]`). It returns an `align*` ready to paste. Rows are
called R (en), F (es) or L (pt).

## `meowtex-code`

```latex
\usepackage[nonumbers, noend, nopseudocode]{meowtex-code}   % meowtex already loads it
```

| Option | Effect |
|---|---|
| `nonumbers` | No line numbers by default. |
| `noend` | Pseudocode without "end if", "end for" lines (Cormen style). |
| `nopseudocode` | Does not load `algorithm` or `algpseudocode`. |

| Environment or command | Use |
|---|---|
| `\begin{code}[keys]{language}` | Code in a box. |
| `\begin{codetext}[keys]` | The same, without highlighting. |
| `\codefile[keys]{language}{path}` | Code read from a file. |
| `\begin{terminal}` | Console session (dark background). |
| `\begin{codeoutput}` | Program output. |
| `\inlinecode{...}` or `\inlinecode\|...\|` | Inline code (not inside headings or captions). |
| `\callout{n}` | Numbered marker; inside code, `(*@\callout{1}@*)`. |

Keys: `file=` (box title), `caption=` (numbered caption, listed in
`\lstlistoflistings`), `from=` (first line number), `lines=3-8` (only those
lines), `nonumbers`, and any tcolorbox key. `(*@\label{lin:x}@*)` on a line
lets you refer to it with `\ref{lin:x}`.

Languages added to those of `listings`: JavaScript, TypeScript, Go, Rust,
Kotlin, Swift, JSON, YAML.

### Pseudocode

`\begin{algo}[Title][label][placement]` creates an "Algorithm n" float with
rules and numbered lines; `pseudocode` is the non-floating version. Inside,
the `algpseudocode` commands: `\Require`/`\Input`, `\Ensure`/`\Output`,
`\State`, `\If`/`\ElsIf`/`\Else`/`\EndIf`, `\For`/`\ForAll`/`\EndFor`,
`\While`/`\EndWhile`, `\Repeat`/`\Until`, `\Loop`/`\EndLoop`,
`\Function`/`\EndFunction`, `\Procedure`/`\EndProcedure`, `\Call`,
`\Return`, `\Comment`. `\kw{a}` gives another word the same style.
`\listofalgorithms` prints the list.

Keywords follow the active language (es, en, pt, fr, de, it, ca, gl). For
another one: `\mtxdefinepseudocode{language}{if, then, else, end, for, for all,
do, while, repeat, until, loop, procedure, function, return, Input, Output}`.

## `meowtex-exam`

```latex
\documentclass[11pt,a4paper]{exam}
\usepackage[language=en, color=blue, solutions]{meowtex-exam}
```

`solutions` (or `compile.py --define solutions`) prints the answer key:
solutions, correct choices and filled blanks, with "SOLUTIONS" in the
header.

| Command | Use |
|---|---|
| `\institution`, `\course`, `\title`, `\date`, `\duration` | Header data. |
| `\examheader` | Title block with duration and total points. |
| `\studentfields[name,id,group]` | Line for name, ID and group. Unknown keys are printed as written: `[name, Student number]`. |
| `instructions` | Box with a list of instructions (`\item`). |
| `\scoretable` | Table of points per question; it adds a bonus row when there are bonus questions and wraps when there are many questions. |

Everything in the `exam` class still works: `\question[2]`, `parts`/`\part`,
`choices`/`checkboxes` with `\CorrectChoice`, `\fillin[answer]`,
`solution`, `solutionorlines`, `solutionorbox`, `\bonusquestion`.
Points may be whole or half, with a point or a comma: `\question[1.5]`,
`\part[0,5]`.
Strings translated for es, es-mx, en, en-gb, pt, pt-br, fr, de, it, ca, gl;
others with `\mtxdefineexam{language}{...}` (see the package).

## `meowtex-letter`

```latex
\documentclass[11pt]{article}
\usepackage[language=en, paper=a4, color=blue]{meowtex-letter}
```

`letterhead=cv` replaces the letterhead with the CV header (centred name
and contact details on one line): use it with `color=ocean` so that letter
and CV match. `noletterhead` removes it (pre-printed paper).

| Command | Use |
|---|---|
| `\sender{Name}{Address \\ with line breaks}` | Letterhead (`noletterhead` option for pre-printed paper). |
| `\contact{phone \| email}` | Contact line; `\|` separates the items. |
| `\recipient{…}` | Recipient block. |
| `\place{London}`, `\letterdate{…}` | Place and date (default: today, in the letter's language). |
| `\reference{…}`, `\subject{…}` | Reference and subject. |
| `\closing{…}`, `\signature{Name}{Role}` | Closing and signature. |
| `\enclosures{…}`, `\copyto{…}` | Enclosures and copies. |
| `\begin{letter}{Salutation}` … `\end{letter}` | Letter body. |

## `meowtex-poster`

```latex
\documentclass[25pt, a0paper, portrait, margin=0mm, innermargin=20mm]{tikzposter}
\usepackage[language=en, color=blue]{meowtex-poster}
```

`serif` option for Latin Modern Roman (default: Latin Modern Sans).
`\title`, `\author`, `\institute`, `\posterinfo{conference · place · date}`,
`\maketitle`; blocks with `\block{Title}{Text}` inside
`\begin{columns}\column{0.5}…\end{columns}`. `\keyresult{…}` highlights a
result. `\begin{scaled}[2.5]…\end{scaled}` draws its content at 10 pt and
enlarges it: use it for diagrams and figures designed for a paper.

## `meowtex-cheatsheet`

```latex
\documentclass{article}
\usepackage[language=en, columns=3, landscape]{meowtex-cheatsheet}
```

| Option | Effect |
|---|---|
| `columns=N` | Number of columns (3). |
| `landscape` | Landscape page. |
| `dense` | 7 pt type, 0.7 cm margins, blocks without background and rules between columns. |
| `balanced` | Balances the columns (for content shorter than a page; blocks are not split). |
| `color`, `paper` | Palette and `a4`/`letter`. |

| Command | Use |
|---|---|
| `\sheetheader{Title}{Subtitle}` | Full-width title. |
| `\begin{block}{Title}` | Block with a title; split across columns except with `balanced`. |
| `\begin{keylist}[width]` `\keyitem{command}{description}` | Table of commands, shortcuts or terms. |
| `\formula{Name}{\(…\)}` | Formula with its name on the left. |
| `\sheetfooter{Text}` | Small closing line. |

## `meowtex-invoice`

```latex
\documentclass[11pt]{article}
\usepackage[language=en-gb, currency=GBP]{meowtex-invoice}
```

Options: `currency=EUR|USD|GBP|CHF|MXN|ARS|COP|CLP|BRL|JPY` (any other code
is printed as is), `symbol=…`, `quote` (a quote instead of an invoice),
`color`, `paper`.

| Command | Use |
|---|---|
| `\issuer{Name}{Address\\Tax ID}`, `\issuercontact{…}` | Who issues the invoice. |
| `\client{Name}{Address\\Tax ID}` | Who is billed. |
| `\invoicenumber{…}`, `\letterdate{…}`, `\duedate{…}` | Invoice data (in a quote, `\duedate` is the validity date). |
| `\tax{VAT}{20}` | Tax on the subtotal. |
| `\withholding{IRPF}{15}` | Withholding that is subtracted. |
| `\begin{lineitems}` `\lineitem[unit]{Description}{quantity}{price}` | Line items; at the end it prints subtotal, tax, withholding and total. |
| `\payment{…}`, `\notes{…}` | Closing text. |

Amounts are computed with `l3fp` and rounded to the cent (halves up). Write
numbers with a decimal point; they are printed in the language's format
(`1 929,90 €`, `€1,929.90`). Check the legal requirements of your country.

## `meowtex-charts`

```latex
\usepackage{meowtex-charts}   % after meowtex
```

Loads `pgfplots` (`compat=1.18`) and defines axis styles that combine with
any `pgfplots` option:

| Style | Chart |
|---|---|
| `mtx` | Base: axes on the left, soft horizontal grid, legend without a frame. |
| `mtx/bars`, `mtx/stacked`, `mtx/bars-h` | Grouped, stacked and horizontal bars. Legend below. |
| `mtx/lines` | Lines with distinct markers (readable in black and white). |
| `mtx/combo` | Bars and lines on the same axis: the bar series uses `\addplot[mtx/bar]`. |
| `mtx/steps` | Step lines, without markers. |
| `mtx/scatter` | Points only, grid on both axes. |
| `mtx/bubble` | Bubbles: each point with its own `mark size`. |
| `mtx/area` | Stacked areas (`\addplot … \closedcycle;`). |
| `mtx/histogram` | Histogram with `ybar interval`: points `(edge,frequency)`, the last one repeated. |
| `mtx/boxplot` | Vertical box plots; each box with `\addplot[mtx/box=colour, boxplot prepared={…}]`. |
| `mtx/heatmap` | Heat map with `matrix plot*`, a colour map from the palette and a colour bar. |
| `mtx/errors` | Adds error bars: `\addplot+[mtx/errors] coordinates {(x,y) +- (0,e)};` |
| `mtx/legend below` | Legend centred below the axis, in one row. |

Series colours: `mtxPrimary`, `mtxAccent`, `mtxSeries3`…`mtxSeries6`. Cycle
lists: `mtx-lines`, `mtx-fill`, `mtx-points`, `mtx-area`. With a
decimal-comma language (`es`, `fr`, `de`, `pt`…) axis numbers use a comma,
and a thin space as thousands separator from 10 000 on.

## `scripts/table.py` and `scripts/chart.py`

```
table.py DATA [--sheet S] [--columns A,B] [--decimals N] [--total]
         [--caption T] [--label K] [--position P] [--long] [--width]
         [--language L] [--document] [-o OUTPUT]
chart.py DATA --type bars|bars-h|stacked|combo|lines|steps|area|scatter|
                bubble|heatmap|histogram|boxplot|pie|donut|radar
         [--x COL] [--y A,B] [--error A,B] [--size COL] [--bins N]
         [--max N] [--center T] [--title T] [--xlabel T] [--ylabel T]
         [--width L] [--height L] [--labels] [--no-legend]
         [--caption T] [--label K] [--position P] [--document] [-o OUTPUT]
```

`DATA` can be `.csv`/`.tsv` (separator `,` `;` `|` or tab), `.xlsx` (first
sheet or `--sheet name|number`), `.json` (list of objects, object of columns
or `{"x": […], "series": {…}}`) or `-` to read standard input. Numbers are
accepted as `1.234,5` or `1,234.5`, with `%`, currency symbols, thousands
spaces or accounting negatives `(3)`; the generated code uses a decimal
point and LaTeX prints them according to the language. `--document` writes
a complete document that compiles on its own, handy to check the result.

`histogram` and `boxplot` use every numeric column (the first one too)
unless you give `--x`; `bubble` takes x, y and size from the first three
numeric columns and labels each bubble with the first text column;
`heatmap` uses the first column as rows and the rest as columns; `radar`
draws one axis per row and one polygon per series. Pie, donut and radar are
drawn in TikZ, without `pgfplots`.

Layout is checked for you: horizontal bars and heat maps with long names
shrink the plot so the names stay inside the margin (unless you give
`--width`), heat map column names turn when they do not fit their cell,
bubble names go to the side of each bubble where they cover no other
bubble or name, value labels get room after the longest bar, and radar
rings fall on round steps (1 to 5 on a 0–5 scale).

## `scripts/review.py`

```
review.py DOCUMENT [--json] [--statistics] [--level error|warning|note]
          [--strict] [--no-packages]
          [--final [--pages N] [--words N] [--anonymous]]
```

Follows `\input` and `\include`. Exits with 1 when there are errors (or
warnings, with `--strict`). A line that ends with `% review: ignore` is not
checked.

| Level | Checks |
|---|---|
| `error` | `25%` (starts a comment), `&` outside tables and alignments, `_`/`^`/`#` in text, `\ref` to missing labels, duplicate labels, citations without a `.bib` entry, duplicate `.bib` keys, missing `.bib` or `\input` files, packages or class not installed. |
| `warning` | Missing `~` before `\ref`/`\cite`, straight quotes, `\\` to separate paragraphs, `$$…$$`, `eqnarray`, `\bf`/`\it`…, space before `\footnote`, `\label` before `\caption`, floats without `\caption`, `.bib` entries missing required fields, obsolete packages (`subfigure`, `times`, `a4wide`…). |
| `note` | Unreferenced labels, uncited `.bib` entries, repeated words, `TODO`/`FIXME`, sentences longer than 45 words, floats without `\label`. |

`--final` is the check before a version leaves the authors (submission,
delivery to a client, deposit). It compiles the document (cached when
nothing changed) and adds `"ready": true|false` to the JSON. Errors:
`??`/`[?]` in the PDF (undefined references or citations), `TODO`/`FIXME`,
unresolved `\doubtful`/`\unreadable`, draft settings (`watermark=`,
`\watermark{}`, class option `draft`, `\todo`), more pages than `--pages`
or words than `--words`, and with `--anonymous` (blind review) a non-empty
`\author`, e-mail addresses, `\thanks` and acknowledgements sections.
Warnings: acronyms used before they are spelt out as "Full Name (ABC)" (or
with `\newacronym`/`\DeclareAcronym`; common ones such as PDF or ISO are
known), and figures or tables that the text never cites with `\ref`.
`--pages`, `--words` and `--anonymous` imply `--final`.

Statistics (`statistics` in the JSON): body words (without commands, maths
or numbers), words per section, sentences, mean per sentence, paragraphs,
reading time, readability (Fernández Huerta for Spanish, Flesch for English
and its adaptation for Portuguese; 0 = very hard, 100 = very easy),
figures, tables, numbered equations, footnotes, works cited and `.bib`
entries.

## `scripts/snippet.py`

```
snippet.py check FRAGMENT.tex [--preamble MAIN.tex] [--render PNG] [--json]
snippet.py extract DOC.tex [-o FRAGMENT.tex] [--preamble MAIN.tex] [--json]
```

- `check` refuses a whole document (exit 2): use `extract` for that.
  - Without `--preamble` it wraps the fragment in `article` with T1,
    Latin Modern and the packages it detects.
  - With `--preamble` it uses that file's preamble and compiles next to
    it. A temporary `meowtex-snippet-check.tex` is written there and
    removed afterwards.
- JSON fields: `needs`, `missing` (with `--preamble`), `meowtex` (`name`,
  `package`), `ok`, `pages`, `errors` (`file`, `line`, `message`),
  `warnings`, and `image` with `--render`.
- `extract` drops `\maketitle`, `\mtxtitlepage`, the contents and lists
  of figures and tables, the bibliography commands, and any leading page
  breaks.
- Exit codes: 0 fine, 1 does not compile or the preamble lacks a package,
  2 bad input.

## `scripts/venue.py`

```
venue.py MAIN.tex --to ieee|acm|lncs|elsevier|neurips|article [-o DIR] [--force] [--json]
venue.py --list
```

The source kind is detected from the class: `IEEEtran`, `acmart`, `llncs`
or `elsarticle`. A NeurIPS, ICML or ICLR style, or `meowtex-mlconf`, counts
as NeurIPS. Anything else is a plain article.

Plain-article authors can be written with `\and`, with the word "and", or
with commas. Affiliations and e-mails are taken from `\\` lines or
`\thanks`. A hand-made title block in `\twocolumn[...]` is dropped and
reported.

The output folder (`<folder>-<venue>` by default) is a copy of the source
folder without build files, with only `main.tex` rewritten.

The JSON fields are `from`, `to`, `main`, `title`, `authors`, `keywords`
(a count), `changes` and `todo`.

## `scripts/qa.py`

```
qa.py DOC.tex|DOC.pdf [--log FILE] [--dpi N] [--threshold PT] [--underfull]
      [--render DIR] [--json]
```

A `.tex` file is compiled first (cached), and its log is used. For a PDF,
the log is looked for next to it, in `.meowtex-aux/`, or given with `--log`.
Without a log, lines past the margin are not checked.

| Code | Level | What |
|---|---|---|
| `off_page` | error | words within 14 pt of the paper edge, or past it |
| `overlap` | error | words of different lines covering each other; maths symbols are ignored |
| `font_not_embedded` | error | from `pdffonts` |
| `overfull` | warning | overfull boxes over `--threshold` pt (default 2), with page and source lines |
| `type3_font` | warning | bitmap fonts |
| `low_resolution` | warning | images below `--dpi` ppi (default 150) |
| `heading_at_bottom` | warning | the last line of a portrait page is a heading |
| `half_empty` | note | under 55 % full, and the next page with ink does not open with a heading |
| `blank` | note | a page with no ink that is not followed by a chapter |
| `underfull` | note | badness 10000, only with `--underfull` |

The JSON fields are:

- `pages` and `score` (100 minus 10 per error, 4 per warning, 1 per note);
- `counts` and `flagged_pages`;
- `issues`, each with `page`, `type`, `code`, `message`, and `lines` for
  overfull boxes;
- `images`, when `--render` is given.

Exit codes: 0 no errors or warnings, 1 something to fix, 2 bad input.

## `scripts/grammar.py`

```
grammar.py DOCUMENT [--server URL | --public] [--language CODE] [--words FILE]
           [--disable IDS] [--picky] [--json]
```

Spelling, grammar and style with LanguageTool (about 30 languages). The
body of the document and its `\input` files are sent as LanguageTool
"annotated text": prose as text, everything else as markup (maths reads as
"X", `\ref`/`\cite`/`\num` as "1", `\%` as "%"), so offsets map back to
file and line exactly. Server: `--server`, `$LANGUAGETOOL_URL` or
`http://localhost:8081`; `--public` uses api.languagetool.org. Language:
from `language=` (`en` → `en-US`, `pt` → `pt-PT`, `de` → `de-DE`…) or
`--language`. Words in `meowtex-words.txt` next to the document (or
`--words`) are never reported. Exit codes: 0 nothing found, 1 findings,
2 bad input, 3 no server. JSON: `language`, `server`, `count`, `findings`
(`file`, `line`, `bad`, `message`, `fix`, `rule`; at most 6 per rule) and
`more`.

## `scripts/doi.py`

```
doi.py [DOI ...] [--file LIST] [--bib FILE.bib] [--format biblatex|bibtex]
       [--csl JSON] [--email ADDRESS] [--json]
```

Accepts `10.xxxx/…`, `doi:10.xxxx/…` or `https://doi.org/…`. It queries
doi.org (CSL-JSON, valid for Crossref, DataCite and other agencies) and,
if that fails, the Crossref API. Types: article, conference paper, chapter,
book, report, thesis, dataset and preprint. With `--bib` it appends to the
end of the file and skips DOIs already there. `--csl` uses metadata that
was already downloaded (no network).

## `scripts/bib.py`

```
bib.py import FILE... [--bib FILE.bib] [--format biblatex|bibtex] [--json]
bib.py zotero [--list | --collection NAME] [--url URL] [--bib FILE.bib] [--format …] [--json]
bib.py coverage DOC.tex [--min-words N] [--json]
```

- `import` accepts CSL-JSON (`.json`), `.bib` and `.ris`.
  - Keys from the source are kept: `citation-key` in CSL-JSON, or
    `Citation Key:` in its note. Otherwise a key such as `lecun2015deep` is
    made.
  - Duplicates are found by DOI (any case) or by normalised title and
    year, both inside the sources and against `--bib`.
  - JSON fields: `added`, `skipped` (`key`, `same_as`) and `renamed`
    (`from`, `to`).
- `zotero` uses the Zotero 7 local API, `http://localhost:23119/api` by
  default. Only localhost URLs are accepted.
  - `--list` gives the collections.
  - `--collection` imports the top-level items of one collection, matched
    by name with any case.
  - With neither option, it imports the whole library.
- `coverage` follows `\input`/`\include` and the `\addbibresource` or
  `\bibliography` files. JSON fields: `citations`, `cited`, `entries`,
  `missing`, `uncited`, `duplicates`, `incomplete`, `no_link`, `undated`,
  `years`, `most_cited`, `concentrated`, `sections_without_citations` and
  `ok`. Empty fields are left out.
- Exit codes: 0 fine, 1 coverage problems (missing entry or duplicate) or
  nothing imported, 2 bad input, 3 Zotero not reachable.

## `meowtex-dynamic`

```latex
\usepackage{meowtex-dynamic}             % grey marks for empty fields
\usepackage[strict]{meowtex-dynamic}   % an empty field is an error
\usepackage[marks=false]{meowtex-dynamic}   % an empty field prints nothing
```

| Command | Use |
|---|---|
| `\setfield{field}{value}`, `\fields{a=1, b=2}` | Give fields a value (also in the preamble). |
| `\field{field}` | Prints the value. |
| `\fieldtext{field}` | Expandable value, for metadata (`pdftitle`) or names. |
| `\iffield{field}{has value}{empty}` | Depending on whether the cell has something. |
| `\iffieldis{field}{value}{yes}{no}` | Compares the value (trimmed). |
| `\recordnumber`, `\recordcount` | Row number and total during `merge.py`. |
| `\switchon{a, b}`, `\switchoff{a}` | Switches. |
| `\ifswitch{a}{yes}{no}`, `\when{a}{text}`, `\whennot{a}{text}` | Text depending on the switch; `!a` negates it. |
| `\begin{variant}{a} … \end{variant}` | Block shown only when `a` is on (`{!a}`: when it is off). Does not accept `\verb`. |

`compile.py --define a` turns switch `a` on without editing the file.

## `scripts/merge.py`

```
merge.py TEMPLATE DATA [-o FOLDER] [--name PATTERN] [--merge] [--rows 1-3,7]
         [--sheet S] [--latex] [--keep] [--json]
```

`DATA` as in `table.py` (CSV, Excel, JSON). Each column is a field named
after its header. By default, one PDF per row in `<template folder>/merge/`,
called `<template>-{n}`; `--name` accepts `{column}` and `{n}` (values are
turned into safe file names, and two rows with the same name get `-2`,
`-3`…). `--merge` makes a single PDF with page numbering restarted for each
record. Values are escaped except with `--latex`. Fully empty rows are
skipped.

## `meowtex-forms`

```latex
\usepackage{meowtex-forms}              % interactive fields (AcroForm)
\usepackage[printable]{meowtex-forms}    % boxes only, to fill in by hand
```

| Command | Field |
|---|---|
| `\textfield[keys]{name}{Label}` | Single-line text. |
| `\areafield[keys]{name}{Label}` | Multi-line text (`lines=4`). |
| `\checkfield[keys]{name}{Text}` | Check box (`value=x` ticks it). |
| `\radiofield[keys]{name}{Label}{A, B, C}` | Radio buttons; `value=A` preselects one. |
| `\menufield[keys]{name}{Label}{A, B, C}` | Drop-down list. |
| `\formsection{Title}` | Section title with a rule. |
| `\formbuttons` | "Clear" and "Print" buttons (translated). |

Keys: `width=` (default `\linewidth`), `lines=`, `value=`, `required`
(asterisk and mandatory field), `max=` (characters), `help=` (grey text
below the field). Everything goes inside `\begin{form}`.
`compile.py --define printable` gives the paper version.

## `scripts/diff.py`

```
diff.py OLD.tex NEW.tex [-o OUTPUT.pdf] [--keep] [--json]
diff.py DOCUMENT.tex --git REVISION [-o OUTPUT.pdf]
```

Uses `latexdiff` with `\input`/`\include` expanded. Additions are
underlined in the primary colour and deletions struck through in red, word
by word (without `ulem`). With `--git`, it compares with the file at that
revision (commit, tag or branch). The JSON includes `added` and `deleted`
(number of changes).

## `scripts/convert.py`

```
convert.py INPUT [-o OUTPUT] [--language auto|en|es|...] [--doc-class article|report]
             [--title-page] [--citations STYLE] [--engine auto|pandoc|builtin]
             [--compile] [--json]
```

| Source | Result |
|---|---|
| `#`, `##`… (or Word "Heading 1"… styles) | `\section`, `\subsection`… A single `#` at the start becomes the title. |
| YAML metadata (`title`, `author`, `date`, `lang`) or .docx properties | `\title`, `\author`, `\date`, language. |
| Lists, `- [x]` check boxes | `itemize` / `enumerate`, ☒ / ☐. |
| Tables | `booktabs`; `X` columns for long text. |
| `` ```python `` | `\begin{code}{Python}`; `console` → `terminal`; `output` → `codeoutput`. |
| `> [!NOTE]`, `> [!TIP]`, `> [!WARNING]` | `note`, `tip`, `warning`. |
| `::: note`, `::: {.theorem title="…"}` | Boxes or `meowtex-math` environments. |
| `$…$`, `$$…$$`, Word equations | `\(…\)`, `\[…\]`. |
| Images | Natural size, scaled down to the text width if they do not fit. Word images are extracted to `img/`. |

`--engine auto` uses pandoc when it is installed and the built-in converter
otherwise. The built-in one does not accept embedded HTML (it removes it and
warns) or `.odt`/`.html`.

## Beamer theme

```latex
\documentclass[aspectratio=169]{beamer}
\usepackage[language=en, font=heros]{meowtex-language}
\usetheme[color=blue]{meowtex}     % option: nodividers
```

## `scripts/preferences.py`

```
preferences.py ask                      questions in the terminal
preferences.py set KEY=VALUE... [--project DIR]
preferences.py unset KEY... | reset [--project DIR]
preferences.py show [--json] [--dir DIR]
preferences.py apply FILE.tex [--dry-run]
preferences.py path
```

| Key | Values | Default | Used by |
|---|---|---|---|
| `language` | `en`, `es`, `pt`, `fr`, `de`… | `en` | `new.sh`, `chart.py`, `table.py`, `matrices.py`, `transcribe.py` |
| `font` | `lmodern`, `termes`, `pagella`, `heros` or a system font | `lmodern` | `new.sh` (except `format=apa`) |
| `color` | any [palette](#palettes) | `blue` | `new.sh`: documents, exams, letters, posters, slides |
| `cv_color` | any palette | `ocean` | `new.sh`: CVs and `letterhead=cv` |
| `paper` | `a4`, `letter`, `a5`, `legal` | `a4` | `new.sh` (packages with `paper=`) |
| `citations` | `apa`, `ieee`, `vancouver`, `chicago`, `iso690`, `harvard`, `numeric` | `apa` | `new.sh` in templates with a bibliography |
| `engine` | `auto`, `pdflatex`, `xelatex`, `lualatex` | `auto` | `compile.py` without `--engine` |

Lookup order: `meowtex.json` in the document folder or a parent folder
(project), `$MEOWTEX_PREFERENCES` and
`$XDG_CONFIG_HOME/meowtex/preferences.json` (`~/.config/…`). `new.sh`
writes the preferences into the template copy (with `--defaults` it leaves
it as is). A template keeps options with a comment `% meowtex: keep language, paper`.

## `scripts/compile.py`

```
compile.py DOCUMENT [--engine auto|pdflatex|xelatex|lualatex] [--output DIR]
            [--name NAME] [--define MACRO]... [--pdfa [1b|2b|2u|3b|3u]] [--tagged]
            [--preview] [--preview-dpi N] [--preview-pages A-B]
            [--max-passes N] [--threshold-overfull PT] [--clean]
            [--json] [--quiet]
```

- `DOCUMENT` can be a `.tex` file or a folder with `main.tex`.
- Auxiliary files stay in `.meowtex-aux/` next to the document; the PDF,
  next to the `.tex` (or in `--output`).
- `--pdfa` (2b by default) and `--tagged` add `\DocumentMetadata` before the
  document (unless it already has it), with the language from `language=`.
  After compiling it checks that the PDF declares PDF/A and that every font
  is embedded. `--tagged` is experimental: see `guides/pdf.md`.
- Exit code: 0 if the PDF was produced, 1 if compilation failed, 2 if the
  file or the engine is missing.

Engine decision order: `% !TEX program = …` comment → packages (`luacode`,
`luatexja` → LuaLaTeX; `fontspec`, `polyglossia`, `xeCJK`… → XeLaTeX) →
meowTeX options (`language=ar|he` → LuaLaTeX; other non-Latin languages or
a system `font=` → XeLaTeX) → script of the text → pdfLaTeX.

## `meowtex-transcription`

```latex
\usepackage{meowtex-transcription}           % working version
\usepackage[clean]{meowtex-transcription}   % final version (or --define clean)
```

| Command | Working version | With `clean` |
|---|---|---|
| `\doubtful{text}` | Text highlighted in yellow | Plain text |
| `\unreadable`, `\unreadable[guess]` | `[?]`, `[guess?]` in red | `[…]` |
| `\originalpage{n}` | "p. n" in the margin | Nothing |
| `\transcribernote{text}` | Italic margin note | Nothing |
| `\struckout{text}` | `[struck out: text]` in grey | Nothing |

The working version ends with a box that counts the doubtful readings and
unreadable passages. `review.py` lists them as `transcription_mark`.

## `scripts/transcribe.py`

```
transcribe.py prepare ORIGINAL... [-o FOLDER] [--profile general|notes|math|business|legal]
              [--language es] [--batch N] [--dpi 150] [--halves] [--gray] [--title T] [--json]
transcribe.py status FOLDER [--json]
```

`ORIGINAL` can be one or more PDFs, images or a folder of images. `prepare`
creates `pages/pNNN.png` (and `pNNNa/b.png` with `--halves`; `pNNN.txt` if
the PDF has digital text), one `parts/batch-NN.tex` per batch with the
profile rules, `main.tex` and `manifest.json`. A batch is done when its file
no longer has the line `% meowtex: pending`. `status` gives the batches
done and pending, the next one with its images and the number of marks.

## `scripts/source.py`

```
source.py outline PDF [--depth 2]
source.py length --kind KIND (--pages N [--chapters C] | --pdf PDF)
source.py text PDF --pages P [--layout] [-o FILE]
source.py find PDF TERM... [--all] [--top] [--max 20]
source.py visual PDF [--pages P] [--max 40]
source.py render PDF --pages P [--dpi 100] [--gray] [-o FOLDER]
source.py chunks PDF [--max-tokens 25000] [--kind KIND]
source.py cache [--clear]
```

Reads long source PDFs cheaply. `outline` gives pages, title, the outline
(PDF bookmarks or, without them, "Chapter N" headings) with page ranges and
estimated tokens. `length` gives the default output length for `KIND`:
`cheatsheet`, `exam-sheet`, `refcard`, `abstract`, `executive`,
`one-pager`, `study`, `notes`, `slides`, and `ask_if_unspecified` when the
range is wide enough to ask the person. `text` prints the plain text of the
pages, separated by `=== page N ===`. `find` searches without case or
accents. `visual` lists pages with maths, figures, images or no text layer;
`render` makes PNGs only of the pages asked for. `chunks` splits the PDF
along chapters (and subsections, when a chapter is too big) into chunks of
at most `--max-tokens`, with a notes budget per chunk when `--kind` is
given. Everything accepts `--json`. Text, outline and renders are cached
by the file's content in `$MEOWTEX_CACHE` (default
`~/.cache/meowtex/sources`); `cache --clear` empties it.

## `scripts/pdf.py`

```
pdf.py info PDF
pdf.py merge PDF PDF... [-o OUTPUT]
pdf.py extract PDF PAGES [-o OUTPUT]          # 1-3,7,10-z · r1 = last
pdf.py split PDF [--every N] [-o FOLDER]
pdf.py rotate PDF 90|180|270|-90 [--pages P]
pdf.py compress PDF [--quality screen|ebook|printer|high] [--web]
pdf.py protect PDF --password X [--owner-password Y] [--no-print] [--no-copy] [--no-modify]
pdf.py unprotect PDF --password X
pdf.py stamp PDF --text T [--color gray|red|blue|<xcolor>] [--opacity 0.15] [--angle G] [--below]
pdf.py pdfa PDF [--level 1b|2b|3b]
pdf.py fields PDF                                   # fields of a fillable form
pdf.py fill PDF VALUES.json [--flatten]             # {"fields": {...}, "text": [...]}
pdf.py words PDF [--page N]                         # lines with boxes, in pt from the top left
pdf.py grid PDF [--page N] [--dpi 100]              # PNG with a 50 pt grid (scans)
```

All of them accept `-o` and `--json`. The default
output is `<name>-<operation>.pdf` and never the input itself. PDFs that
need a password to open are rejected except in `info` and `unprotect`. The
password can go in `MEOW_PDF_PASSWORD` and is passed to qpdf through a
private temporary file. `compress` uses Ghostscript and then a lossless
qpdf pass; it never returns a file larger than the original. `pdfa`
converts with Ghostscript and the sRGB profile.

`fields` lists text, choice, radio and checkbox fields (push buttons are
left out) with `options`, `required`, `multiline`, `page` and `value`.
`fill` writes `fields` through qpdf (`/V`, `/AS`, appearances generated;
the form's base-14 fonts get WinAnsi so accented text is drawn) and puts a
tick over checked boxes that have no "on" appearance; unknown fields and
impossible options stop it with the list of valid ones. `text` entries are
typeset in Latin Modern on an overlay: `after`/`below` a label found with
`pdftotext -bbox`, or at `x`/`y` (points from the top-left corner), with
`dx`, `dy`, `size` and `anchor`. A file without `fields` or `text` keys is
read as fields. Default output `<name>-filled.pdf`.

## `scripts/export.py`

```
export.py DOCUMENT [-o FILE.zip | --dir FOLDER] [--define MACRO] [--json]
```

Compiles the document (or finds it up to date) and packages exactly what
the build read: the document's own files with their folders, plus the
meowTeX packages it used next to the main file. No build files, nothing
from TeX Live. Default output: `<name>-overleaf.zip` next to the `.tex`
(`<name>-<macro>-overleaf.zip` with `--define`, which also defines the
macro on the first line of the exported main file). `--dir` refuses a folder
that is not empty. JSON fields: `main`, `engine`, `overleaf_compiler`,
`files`, `bytes`, and when needed `binary` (non-text files, which the
Overleaf connector cannot upload) and `outside` (files read from outside
the document's folder, not copied).

## `scripts/doctor.py`

```
doctor.py [--for core,citations,ieee,venues,languages,fonts,pdf,diff,convert,diagrams,grammar | --all]
          [--install] [--json]
```

Checks programs (`pdflatex`, `biber`, `qpdf`, `dot`…), TeX files (one
`kpsewhich` call: `tcolorbox.sty`, `apa.bbx`, `spanish.ldf`…) and, for
`grammar`, the LanguageTool server. Default: `core,citations`. Reports only
what is missing, with the Debian/Ubuntu package (or the `tlmgr`/`brew`/`npm`
command elsewhere) and, on Debian/Ubuntu, one `install` command line;
`--install` runs it (`sudo -n` when not root) and checks again. Without
`pdflatex` it adds `without_tex`: deliver with `export.py` for Overleaf.
Exit codes: 0 nothing missing, 1 something missing, 2 unknown workflow.

## Known limitations

- In Arabic and Hebrew, the `note`/`warning`/`tip` boxes and `siunitx` `S`
  columns do not align well yet; use plain text and normal columns.
- `--tagged` fails with `tcolorbox` and with some classes in TeX Live 2023
  (see `guides/pdf.md`); fillable forms do not support `--pdfa`.
- With pdfLaTeX, Russian needs scalable fonts (`cm-super`); it is simpler to
  use XeLaTeX with an OpenType font.
