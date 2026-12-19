---
name: meowtex
description: Creates, converts, compiles and reviews professional LaTeX documents in any language - ATS-friendly CVs and résumés, reports, theses (TFG/TFM), APA papers, IEEE articles, slides, posters, exams with answer keys, homework, lecture notes and formal letters - with citation styles (APA, IEEE, Vancouver, Chicago, ISO 690, Harvard), diagrams, step-by-step maths, code and pseudocode. Turns long PDFs and books into summaries, study notes, cheat sheets or slides reading only what is needed. Converts Markdown and Word to LaTeX and explains compilation errors. Use it when someone asks for a PDF, CV, currículum, resume, report, informe, thesis, tesis, paper, slides, poster, exam, examen, letter, carta, "a LaTeX document" / "un documento en LaTeX", to compile a .tex file, to turn a .md/.docx into LaTeX, or to summarise a PDF or book ("resumen", "chuleta", "cheat sheet").
---

# meowTeX

Sober, professional LaTeX documents, compiled with meowTeX's own build
engine. `<skill>` is the folder of this skill.

## Principles

1. **Language:** write in the language the person asks for or, if they do
   not say, in the one they write to you in. Pass it with `language=` so that
   dates, "Figure", "Theorem", "Question", pseudocode and numbers adapt on
   their own.
2. **Real data:** use only what you are given. Never invent experience,
   figures or bibliographic references. If something essential is missing,
   ask; if it is secondary, leave it out.
3. **Tools before handwork:** compile with `compile.py`, convert with
   `convert.py`, do matrix arithmetic with `matrices.py`, check CVs with
   `check_ats.py`.
4. **Look at the result:** generate the preview and check it before
   delivering.
5. **Style:** Latin Modern by default, sober palettes, no ornaments. Do not
   change the font unless a style guide or the person asks for it.
6. **Preferences:** before the first document, check whether the person has
   saved preferences (see [Preferences](#preferences)). They are the base of
   everything you create; what they ask for in the message overrides them.
7. **Spend little:** structure before content, text before images, only the
   pages, sections and rows that answer, scripts that count and check
   instead of reading, cached extractions, big jobs in chunks. Each
   workflow below says its cheap path; the full list, and the rules for new
   workflows, are in `guides/source-documents.md` ("Resource economy").

## Preferences

The first time you use the skill (or when the person asks to change their
settings), check whether there are preferences:

```bash
python3 <skill>/scripts/preferences.py show --json
```

If `configured` is `false`, **before creating the first document** ask them
in a single round, with options to choose from (use a multiple-choice
question if the interface has one) and the recommendation marked. Ask in
the person's language:

| Key | Question | Options (recommended first) |
|---|---|---|
| `language` | Language of the documents | the language they write to you in; `en`, `es`, `pt`, `fr`, `de`… |
| `color` | Colour palette | `blue`; two-tone: `ocean`, `slate`, `teal`, `green`, `burgundy`, `earth`, `navy-gold`, `gray`; single hue: `blues`, `greens`, `wine` (crimson and wine), `plum` |
| `font` | Font | `lmodern` (Latin Modern), `termes` (Times-like), `pagella` (Palatino-like), `heros` (sans serif) |
| `paper` | Paper | `a4`; `letter` in the US, Canada, Mexico and the Philippines |
| `citations` | Default citation style | `apa`, `ieee`, `vancouver`, `chicago`, `iso690`, `harvard`, `numeric` |
| `cv_color` | CV palette | `ocean` or another one from the list |

They can answer "the usual" or skip questions: leave those keys unsaved.
Save what they answer and confirm it in one line:

```bash
python3 <skill>/scripts/preferences.py set language=es color=wine paper=a4 citations=apa
```

Then:

- `new.sh` writes the preferences into the template it copies (language,
  font, palette, paper and citation style). The templates are written in
  English: when the document is in another language, replace their sample
  text with the person's content in that language. Templates with a fixed
  format keep it: `apa` keeps Times and letter paper, `cv-ats-en` keeps US English and
  letter paper.
- If you write a document without a template, take from the preferences
  the `\usepackage[...]{meowtex}` options the request does not set.
- `chart.py` and `table.py` use their language; `compile.py` uses `engine`
  if it is saved.
- What the person asks for in a message ("in English this time", "in
  green") applies only to that document. If they say they **always** want
  it that way, update it with `preferences.py set key=value`.
- Project preferences (for example, a team that always uses IEEE):
  `preferences.py set citations=ieee --project <folder>` creates
  `<folder>/meowtex.json`, which overrides the personal ones in that folder.
- If the environment does not keep files between conversations, the
  preferences are not kept from one time to the next: tell the person and,
  if you have memory across conversations, remember them there and pass
  them with `set` at the start.

## What to do for each request

| Request | Workflow | Guide (read it before starting) |
|---|---|---|
| CV, résumé | [CV](#workflow-cv) | `guides/cv-ats.md` |
| Report, documentation | [Document](#workflow-document) | `guides/long-documents.md` if longer than 5 pages |
| Thesis, dissertation, TFG, TFM | [Document](#workflow-document) | `guides/citation-styles.md`, `guides/long-documents.md` |
| Paper "following APA", IEEE article or another style guide | [Document](#workflow-document) | `guides/citation-styles.md` |
| Presentation, slides | [Document](#workflow-document) | `guides/presentations.md` |
| Conference poster | [Document](#workflow-document) | `guides/poster.md` |
| Exam, quiz, test | [Exam](#workflow-exam) | `guides/exams.md` |
| Homework, worked exercises, lecture notes | [Document](#workflow-document) | `guides/math.md`, `guides/code.md` |
| Summary, notes, cheat sheet or slides **from** a PDF or book | [Source](#workflow-source) | `guides/source-documents.md` |
| Turn a digital (not scanned) PDF into LaTeX | [Source](#workflow-source): `source.py text` by ranges, then rewrite | `guides/source-documents.md` |
| Formal letter or cover letter | [Document](#workflow-document) | — |
| Book, invoice, cheat sheet, one-pager, lab report | [Document](#workflow-document) | — |
| Tables, figures, images | inside any workflow | `guides/tables-images.md` |
| Table or chart from a CSV, Excel or JSON file | [Data](#workflow-data) | `guides/tables-images.md` |
| Flowcharts, graphs, trees, automata | inside any workflow | `guides/diagrams.md` |
| Mermaid, Graphviz (`.dot`) or PlantUML diagram | inside any workflow (`\externaldiagram`) | `guides/diagrams.md` |
| Maths, theorems, step-by-step matrices | inside any workflow | `guides/math.md` |
| Code, pseudocode, algorithms | inside any workflow | `guides/code.md` |
| Document in Russian, Arabic, Chinese… or in several languages | inside any workflow | `guides/languages-fonts.md` |
| Turn a `.md`, `.docx`, `.odt` or `.html` file into LaTeX | [Convert](#workflow-convert) | `guides/conversion.md` |
| Turn a scanned PDF, photos or handwritten notes into LaTeX | [Transcribe](#workflow-transcribe) | `guides/scanned-documents.md` |
| "It doesn't compile", "fix this .tex" | [Debug](#workflow-debug) | `guides/errors.md` |
| "Check it", "how many words is it", before delivering | [Compile and review](#compile-and-review) | `guides/errors.md` |
| Add references from DOIs | inside any workflow | `guides/citation-styles.md` |
| Certificates, letters or diplomas for a list of people | [Mail merge](#workflow-mail-merge) | `guides/dynamic-documents.md` |
| Fillable PDF form (registration, survey, application) | [Document](#workflow-document) with `form` | `guides/dynamic-documents.md` |
| Versions of the same file (student/teacher, short/long) | inside any workflow | `guides/dynamic-documents.md` |
| "What changed between these versions", PDF with tracked changes | `scripts/diff.py` | `guides/dynamic-documents.md` |
| PDF/A for archiving or deposit, accessible PDF | [Compile](#compile-and-review) with `--pdfa` / `--tagged` | `guides/pdf.md` |
| Merge, extract, compress, protect or stamp a PDF | `scripts/pdf.py` | `guides/pdf.md` |

`docs/reference.md` has every option and command of the packages. Look it
up when you need something that is not in the template.

## Workflow: data

When the person gives you a CSV, an Excel or a JSON file (or pastes a
table), do not copy the numbers by hand: generate the code with the scripts.

1. Look at the columns: `python3 <skill>/scripts/table.py data.csv` shows the
   table as it reads it (it detects `;` or `,`, decimal comma or point).
2. Table: `scripts/table.py data.csv --caption "…" --label tab:x -o table.tex`
   (`--total`, `--decimals N`, `--columns A,B`, `--long` for several pages,
   `--sheet` for Excel).
3. Chart: `scripts/chart.py data.csv --type TYPE --caption "…" -o chart.tex`
   (`--x`, `--y A,B`, `--xlabel`, `--ylabel`, `--labels`, `--error A,B`).
   Pick the type by the message: compare categories → `bars` (`bars-h` with
   long names, `stacked` for composition, `combo` for actual against
   target); change over time → `lines` (`area` if they add up, `steps` if it
   changes in jumps); distribution → `histogram` or `boxplot`; relationship
   → `scatter` (`bubble` with a third measure); table of intensities →
   `heatmap`; parts of a whole (≤ 6) → `pie` or `donut`; profile across
   several dimensions → `radar`. Uncertainty → `--error` with the error
   columns.
4. Add `\usepackage{meowtex-charts}` to the document and include it with `\input{chart}`.
5. Compile and look at the preview: overlapping labels, a legend covering
   data, axes without units.

## Workflow: mail merge

One document per row of a CSV, Excel or JSON file (certificates, letters,
diplomas).

1. Template with `\usepackage{meowtex-dynamic}` (start from `certificate`
   for a certificate) and `\field{column}` where each value goes; `\fields{…}`
   in the preamble with sample values so that it compiles on its own.
2. Text that depends on the row: `\iffield{col}{yes}{no}`, `\iffieldis{col}{value}{yes}{no}`.
3. Try a few rows: `scripts/merge.py main.tex data.csv --rows 1-2`. Check
   the row with the longest text and one with empty cells.
4. Full run: `--name "certificate-{surname}"` (one PDF per row) or `--merge`
   (one PDF). The package's `strict` option makes an empty field an error.

## Workflow: document

1. **Template.** Pick it with the table and copy it:

   | Request | Template |
   |---|---|
   | report, documentation | `report` |
   | thesis, dissertation, TFG, TFM | `thesis` |
   | paper or essay following APA | `apa` |
   | IEEE article | `ieee-article` |
   | presentation | `presentation` |
   | poster | `poster` |
   | homework, problem set | `homework` |
   | lecture notes | `notes` |
   | formal letter | `letter` |
   | cover letter for a job | `cover-letter` (same header as the CV) |
   | book, long manual | `book` |
   | two-column article (not IEEE) | `article-2col` |
   | lab report | `lab-report` |
   | invoice, quote | `invoice` (`quote` option) |
   | fact sheet, one-page project summary | `one-pager` |
   | cheat sheet, formula sheet | `cheatsheet`; `cheatsheet-exam` if everything must fit; `refcard` for commands or shortcuts |
   | study summary, notes from a source | `notes` (and [Source](#workflow-source) to read it) |
   | certificate, diploma | `certificate` (with data: [Mail merge](#workflow-mail-merge)) |
   | form to fill in on screen or by hand | `form` |

   If nothing fits, start from `report`. Draft or confidential document:
   `watermark=DRAFT` option. Very wide table or figure: `\begin{landscapepage}`.

   ```bash
   <skill>/scripts/new.sh <template> <working-folder>
   ```
2. **Options.** `new.sh` has already applied the preferences; change only
   what the request asks for: `language=`, `color=`, `citations=` and
   `format=` in the `\usepackage` (see `guides/citation-styles.md`).
3. **Content.** Replace all the sample text. Escape `& % $ # _ { } ~ ^ \`
   in the text. Numbers with `\num{}`, units with `\SI{}{}`.
4. **Compile** and **review** (see [Compile and review](#compile-and-review)).
5. **Deliver** the PDF and, if the person will keep editing, the `.tex` and
   the `.bib`. Say which language and which style guide you applied.

## Workflow: source

Summaries, notes, cheat sheets or slides from a long PDF. Read
`guides/source-documents.md` first. Never read the whole PDF, and never as
images.

1. **Kind.** Cheat sheet = dense (formulas, definitions, tables, no
   prose); summary = prose that explains. Pick the kind:

   | Kind | Default length | Template |
   |---|---|---|
   | `cheatsheet` | 1 page per chapter or topic, 2 for a whole book | `cheatsheet` |
   | `exam-sheet` | the sheets allowed (1 if not said) | `cheatsheet-exam` |
   | `refcard` | 1-2 pages | `refcard` |
   | `abstract` | 150-300 words | — |
   | `executive` | 1 page up to 50 source pages, 2 above | `one-pager` |
   | `study` | ~1 page per chapter, ≤ 15 % of the source, ≤ 30 pages | `notes` |
   | `notes` | 5-10 % of the source pages | `notes` |
   | `slides` | 2-3 slides per chapter (8-30) | `presentation` |
2. **Structure and length** (a few hundred tokens, whatever the size):

   ```bash
   python3 <skill>/scripts/source.py outline book.pdf
   python3 <skill>/scripts/source.py length --kind study --pdf book.pdf
   ```

   A length the person gave wins. If not, and `ask_if_unspecified` is
   `true`, ask **once** with 2-3 options; otherwise use the default and say
   it at the end ("2 pages; want it longer?").
3. **Read only what is needed**, as text: `source.py text book.pdf --pages 45-60`;
   `find` to locate a topic; `visual` lists pages where an image matters
   and `render --pages N` shows only those (100 dpi).
4. **More than ~25 000 tokens** to read: `source.py chunks book.pdf --kind study`
   and one subagent per chunk (or one chunk at a time without them), each
   writing `notes/chunk-NN.md` within its `notes_words` budget, with page
   numbers. Then merge from the notes only.
5. Write with the template, compile, check, and say the length and what was
   left out. Later edits use the cached text: ask `text` for the pages
   again instead of rereading the PDF.

## Workflow: CV

1. Read `guides/cv-ats.md`.
2. Template: `cv-ats` (default), `cv-ats-junior` (students), `cv-ats-en`
   (US, in English), `cv` (to hand over in person) or `cv-academic`
   (teaching and research positions, no page limit). For a cover letter, use
   `cover-letter`.
3. Fill it in with real data only; ask for what is essential (name,
   contact, experience).
4. Compile and run the checker:

   ```bash
   python3 <skill>/scripts/check_ats.py <folder>/main.pdf --json [--job posting.txt]
   ```
5. Fix what it marks as `error` or `warning` and deliver.

## Workflow: exam

1. Read `guides/exams.md` and copy the `exam` template.
2. Write questions and solutions together.
3. Compile twice:

   ```bash
   python3 <skill>/scripts/compile.py exam/main.tex --name exam
   python3 <skill>/scripts/compile.py exam/main.tex --define solutions --name exam-solutions
   ```
4. Check the total points and deliver both PDFs.

## Workflow: convert

```bash
python3 <skill>/scripts/convert.py input.docx -o <working-folder>/ --json
```

Do not rewrite the document by hand. Then follow `guides/conversion.md` to
go over the result, and compile.

## Workflow: transcribe

Scans, photos or handwriting. Read `guides/scanned-documents.md` before
starting. For a PDF, run `scripts/source.py outline` first: if it has a text
layer it is digital, and the [Source](#workflow-source) workflow reads it
for a fraction of the cost.

1. `scripts/transcribe.py prepare ORIGINAL --profile general|notes|math|business|legal`
   (`--halves` for handwriting or small print).
2. `scripts/transcribe.py status FOLDER` → next batch: look at its images and
   write the transcription in `parts/batch-NN.tex`; delete the line
   `% meowtex: pending`. One batch per step.
3. Faithfulness first: `\doubtful{}` and `\unreadable[]` instead of guessing.
4. Compile, check with `review.py` (it lists the unresolved marks) and
   deliver the clean version: `compile.py main.tex --define clean --name final`.

## Workflow: debug

1. Compile with `--json` and read `errors[]` (fields `file`, `line`,
   `explanation` and `solution`).
2. Fix **only the first error** and compile again; the next ones are usually
   a consequence of the first.
3. If the error is not explained, follow `guides/errors.md`.

## Compile and review

```bash
python3 <skill>/scripts/compile.py <folder>/main.tex --preview --json
```

- The compiler picks pdfLaTeX, XeLaTeX or LuaLaTeX, and runs Biber or
  BibTeX and the passes needed. Do not call `pdflatex` by hand.
- `ok: false` → [Debug](#workflow-debug).
- `warnings`: fix undefined citations or references, lines running into the
  margin and characters the font does not have.
- Open the images in `previews` and check the title page, margins, tables,
  page breaks, page count and that no sample text is left. On long
  documents and after small edits, preview only the affected pages
  (`--preview-pages 3-4`); `--preview-dpi 70` is enough to check layout.
- Before delivering, run the source review:

  ```bash
  python3 <skill>/scripts/review.py <folder>/main.tex --json
  ```

  Fix every `error` (they break the build or print something wrong) and the
  `warning`s that make sense for the document. `note`s are suggestions.
  `statistics` gives words, words per section, readability and counts: use
  them when there is a word limit.

## Files

```
templates/<name>/main.tex     templates (in English)
tex/                          packages (the compiler finds them on its own)
guides/                       guides by topic (read them when the table says so)
docs/reference.md             full reference of options and commands
examples/                     galleries: languages, diagrams, maths, code, charts, palettes, conversion
scripts/compile.py            compiles, explains errors, previews
scripts/convert.py            Markdown/Word → LaTeX
scripts/table.py              CSV/Excel/JSON → booktabs table
scripts/review.py             review of the .tex and statistics
scripts/doi.py                .bib entries from DOIs
scripts/merge.py              one PDF per data row (mail merge)
scripts/diff.py               PDF with the changes between two versions (latexdiff)
scripts/pdf.py                merge, extract, compress, protect, stamp, PDF/A
scripts/transcribe.py         scans and handwriting: pages, batches and status
scripts/source.py             long source PDFs: outline, length, text by pages, chunks, cache
scripts/diagram.py            Mermaid, Graphviz and PlantUML → PDF
scripts/chart.py              CSV/Excel/JSON → pgfplots chart
scripts/check_ats.py          ATS check of a CV in PDF
scripts/matrices.py           matrix steps with exact fractions
scripts/new.sh                copies a template with your preferences
scripts/preferences.py        default preferences (language, palette, font, paper, citations)
```

## Dependencies

If TeX is missing and you can install packages (Debian/Ubuntu), install
what the "Requirements" section of `README.md` lists. If a specific package
is missing, the compiler will say so: install only that one.
