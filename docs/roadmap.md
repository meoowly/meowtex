# meowTeX roadmap

Review of the guides in [ndpvt-web/latex-document-skill](https://github.com/ndpvt-web/latex-document-skill)
(the `references/` folder, 27 guides and 4 conversion profiles) against
what meowTeX already has. The goal is not to copy them, but to cover the
same needs with our own design: multilingual and with meowTeX's sober
style.

## What meowTeX already does better

- Compilation engine with **explained errors** and engine
  detection by language and script (the original only detects CJK).
- Citation and formatting styles (`format=apa`, seven citation styles) chosen
  when the document is created.
- ATS checker with a score and keyword coverage against a job posting.
- Matrix steps with exact arithmetic, translated pseudocode, exams with an
  answer key from the same file, a Word converter that does not need pandoc.

## What we were missing

| # | Block | What it includes | Dependencies |
|---|---|---|---|
| A ✓ | **Skill structure** | `SKILL.md` as a router of workflows by task (create, convert, review, debug…) and guides in `guides/` that Claude reads only when it needs them. Bilingual EN/ES README. | — |
| B ✓ | **Data and charts** | `table.py`: CSV → `booktabs` table with numbers aligned for the language. `chart.py`: CSV, Excel or JSON → native `pgfplots` chart (15 types, from bars and lines to box plots, heat maps and radar) in Latin Modern and with the palette. | — |
| C ✓ | **Quality** | `review.py`: common mistakes (unescaped characters, straight quotes, `~` before `\ref`/`\cite`, `\\` to separate paragraphs…), word count and statistics, citations without a `.bib` entry and uncited entries, packages not installed. `doi.py`: biblatex or BibTeX entries from a DOI. | network (DOI) |
| D ✓ | **Dynamic documents** | `merge.py`: mail merge from CSV (letters, diplomas, certificates). Conditional content with switches. Fillable PDF forms. `diff.py`: PDF with tracked changes (latexdiff). | latexdiff |
| E ✓ | **PDF** | Merge, extract pages, compress and password-protect; PDF/A and tagged (accessible) PDF output from `compile.py`. | qpdf |
| F ✓ | **More templates** | Cheat sheet or reference card (3 variants), book, lab report, invoice, cover letter, academic CV, generic two-column article, one-pager; watermarks and landscape pages. | — |
| G ✓ | **External diagrams** | Mermaid, Graphviz and PlantUML to PDF for inclusion. | mmdc, graphviz, plantuml |
| H ✓ | **PDF or handwriting to LaTeX** | Workflow to turn scanned or handwritten notes into LaTeX with Claude's vision, in batches of pages, with profiles (maths, business, legal, general). | poppler |
| I ✓ | **Palettes and preferences** | 13 palettes (two-tone and single-hue), saved preferences (language, font, colour, paper, citations) applied to every new document. | — |
| J ✓ | **English only** | Templates, examples, tests and script messages in English; documents can still be written in any language. | — |
| K ✓ | **Long sources, low cost** | Summaries, notes and cheat sheets from long PDFs: default lengths per kind, outline first, text by page ranges, images only where needed, chapter chunks for subagents, cached extraction. "Resource economy" rules for every workflow. | poppler |

Order followed: A → B → C → F → D → E → H → G (from most useful and
dependency-free to more specialised). Each block ships with tests in
`test.sh`, documentation and a progress report.

## Skill structure

```
SKILL.md            router: which workflow to follow for each request
guides/             one guide per topic, loaded on demand
  cv-ats.md  citation-styles.md  long-documents.md  errors.md
  tables-images.md  diagrams.md  math.md  code.md
  exams.md  poster.md  presentations.md  languages-fonts.md  conversion.md
  dynamic-documents.md  pdf.md  scanned-documents.md  source-documents.md
scripts/            tools (compile, review, convert, table, chart, doi…)
templates/          templates
examples/           feature galleries
```

`SKILL.md` stays short: a decision table, the common workflow (pick a
template → write → compile → check the preview → deliver) and, for each
kind of task, which guide to read and which script to use.
