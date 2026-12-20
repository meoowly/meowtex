---
name: meowtex
description: Creates, converts, compiles and reviews professional LaTeX documents in any language - ATS-friendly CVs and résumés, reports, theses (TFG/TFM), papers for APA, IEEE, ACM, Springer, Elsevier or NeurIPS, slides, posters, exams with answer keys, homework, lecture notes and formal letters - with citation styles (APA, IEEE, Vancouver, Chicago, ISO 690, Harvard), diagrams, step-by-step maths, code and pseudocode. Turns long PDFs and books into summaries, study notes, cheat sheets or slides reading only what is needed. Converts Markdown and Word to LaTeX and explains compilation errors. Use it when someone asks for a PDF, CV, currículum, resume, report, informe, thesis, tesis, paper, slides, poster, exam, examen, letter, carta, "a LaTeX document" / "un documento en LaTeX", to compile a .tex file or to summarise a PDF or book ("resumen", "chuleta", "cheat sheet").
---

# meowTeX

Sober, professional LaTeX documents, compiled with meowTeX's own build
engine. `<skill>` is this skill's folder (${CLAUDE_SKILL_DIR}).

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

Before the first document, run `python3 <skill>/scripts/preferences.py show --json`.
If `configured` is `false`, follow `guides/preferences.md` (one round of
questions, then `preferences.py set`). `new.sh` writes the saved preferences
into the template; without a template, take the `\usepackage[...]{meowtex}`
options from them. What the person asks in a message applies to that
document only; if they say **always**, save it with `preferences.py set key=value`.
## What to do for each request

| Request | Workflow | Guide (read it before starting) |
|---|---|---|
| CV, résumé | [CV](#workflow-cv) | `guides/cv-ats.md` |
| Report, documentation | [Document](#workflow-document) | `guides/long-documents.md` if longer than 5 pages |
| Thesis, dissertation, TFG, TFM | [Document](#workflow-document) | `guides/citation-styles.md`, `guides/long-documents.md` |
| Paper "following APA", for IEEE, ACM, LNCS, Elsevier, NeurIPS; move a paper to another venue (`venue.py`) | [Document](#workflow-document) | `guides/venues.md`, `guides/citation-styles.md` |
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
| Spelling and grammar, proofreading, final check before submitting | `grammar.py`, `review.py --final` | `guides/proofreading.md` |
| Add references from DOIs, Zotero, CSL-JSON, .bib or .ris; check citation coverage | inside any workflow | `guides/citation-styles.md` |
| Certificates, letters or diplomas for a list of people | [Mail merge](#workflow-mail-merge) | `guides/dynamic-documents.md` |
| Fillable PDF form (registration, survey, application) | [Document](#workflow-document) with `form` | `guides/dynamic-documents.md` |
| Versions of the same file (student/teacher, short/long) | inside any workflow | `guides/dynamic-documents.md` |
| "What changed between these versions", PDF with tracked changes | `scripts/diff.py` | `guides/dynamic-documents.md` |
| PDF/A for archiving or deposit, accessible PDF | [Compile](#compile-and-review) with `--pdfa` / `--tagged` | `guides/pdf.md` |
| Merge, extract, compress, protect or stamp a PDF | `scripts/pdf.py` | `guides/pdf.md` |
| Fill in a PDF form the person received | `pdf.py fields` / `fill` | `guides/pdf.md` |
| Only the body or a fragment for the person's own .tex | `snippet.py` | `guides/snippets.md` |
| Overleaf, sources for a co-author or a journal | `scripts/export.py` (zip or folder) | `guides/overleaf.md` |

`docs/reference.md` has every option and command of the packages: `grep -n`
it for what is not in the template instead of reading it whole.

## Workflow: data

CSV, Excel or JSON (or a pasted table): never copy numbers by hand. Read
`guides/tables-images.md` (it says which chart type fits each question).

1. `scripts/table.py data.csv --info`: rows, kind and range of each column
   and the first rows, in a few hundred bytes. Never print the whole file.
2. Table: `table.py data.csv --caption "…" --label tab:x -o table.tex`
   (`--total`, `--decimals N`, `--columns A,B`, `--long`, `--sheet`).
3. Chart: `chart.py data.csv --type TYPE --caption "…" -o chart.tex`
   (`--x`, `--y A,B`, `--labels`, `--error A,B`); `\usepackage{meowtex-charts}`
   and `\input{chart}`.
4. Compile and check the preview: overlapping labels, legends over data,
   axes without units.
## Workflow: mail merge

One document per row of a CSV, Excel or JSON file (certificates, letters,
diplomas); details in `guides/dynamic-documents.md`. Template with
`\usepackage{meowtex-dynamic}` and `\field{column}` (start from
`certificate`). Try `scripts/merge.py main.tex data.csv --rows 1-2` (longest
and emptiest rows), then the full run with `--name "certificate-{surname}"`
or `--merge`. Keep fields out of the preamble when possible: then every row
is compiled in one run and split, many times faster.
## Workflow: document

1. **Template.** Pick it with the table and copy it:

   | Request | Template |
   |---|---|
   | report, documentation | `report` |
   | thesis, dissertation, TFG, TFM | `thesis` |
   | paper or essay following APA | `apa` |
   | IEEE, ACM, Springer LNCS, Elsevier, NeurIPS paper | `ieee-article`, `acm-article`, `lncs-paper`, `elsevier-article`, `neurips-paper` |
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
5. **Deliver** the PDF and, if the person will keep editing, the sources
   (`export.py` zip: compiles anywhere, Overleaf included). Say which
   language and which style guide you applied.

## Workflow: source

Summaries, notes, cheat sheets or slides from a long PDF. Read
`guides/source-documents.md` first. Never read the whole PDF, and never as
images.

1. **Kind** (the guide's table gives the default length and template):
   `cheatsheet`, `exam-sheet`, `refcard`, `abstract`, `executive`, `study`,
   `notes` or `slides`. Cheat sheet = dense, no prose; summary = prose.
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
   (US, in English), `cv-executive` (directors: scope and results),
   `cv-technical` (engineers: skills and projects first), `cv` (to hand over
   in person) or `cv-academic` (teaching and research, no page limit). For a cover letter, use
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

Scans, photos or handwriting; read `guides/scanned-documents.md` first. For
a PDF, run `scripts/source.py outline` before: if it has a text layer it is
digital, and [Source](#workflow-source) reads it for a fraction of the cost.
Otherwise: `transcribe.py prepare ORIGINAL --profile …`, then one batch per
step as `transcribe.py status FOLDER` says; `\doubtful{}` and
`\unreadable[]` instead of guessing; deliver with `--define clean`.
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

- The compiler picks the engine, runs Biber/BibTeX and only the passes
  needed, and does nothing when no input changed (`"cached": true`). Do not
  call `pdflatex` by hand.
- `ok: false` → [Debug](#workflow-debug). The JSON leaves out empty fields.
- `warnings`: fix undefined citations or references, lines running into the
  margin and characters the font does not have.
- `previews`: up to 4 pages, one image each; longer documents give page 1
  and one `sheet` with every page as a thumbnail. Check the sheet (breaks,
  empty pages, figures, page count), then ask only for the pages that need a
  closer look (`--preview-pages 3-4`, `--preview-dpi 70` for layout).
- Layout of every page without reading it: `python3 <skill>/scripts/qa.py
  <folder>/main.tex --json --render <folder>/qa` (text off the page or
  overlapping, lines past the margin, low-resolution images, gaps, stranded
  headings); look only at the images of the flagged pages.
- Before delivering: `python3 <skill>/scripts/review.py <folder>/main.tex --json --level warning`.
  A version that leaves for good (submission, client, deposit): add
  `--final`, and deliver only with `"ready": true` (`guides/proofreading.md`).
  Fix every `error` and the `warning`s that make sense. `statistics` has
  words and counts; add `--statistics` for words per section (word limits).
## Files

`templates/<name>/main.tex` (in English), `tex/` packages (found
automatically), `guides/` (read when the table says so), `docs/reference.md`
(every option; search it with `grep -n`, do not read it whole), `examples/`,
and `scripts/`: compile, convert, table, chart, review, qa, grammar, bib,
venue, snippet, doi, merge, diff, pdf, transcribe, source, diagram, export, doctor,
check_ats, matrices, preferences (`.py`), new.sh.
## Dependencies

Before the first compile on a new machine, or when a tool is missing:
`python3 <skill>/scripts/doctor.py --json` (add `--for pdf,diagrams,…` for
the workflow at hand). It lists only what is missing and the package that
provides it; `--install` installs it on Debian/Ubuntu. No TeX and no way to
install it: write the document and deliver it with `export.py` for Overleaf.
