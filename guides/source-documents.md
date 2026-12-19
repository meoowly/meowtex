# Guide: summaries, notes and cheat sheets from long sources

How to turn a long PDF (a 500-page book, a manual, a thesis, a pile of
papers) into a summary, study notes, a cheat sheet or slides, **without
reading the whole source into context**. The same rules of economy apply to
every other workflow: see [Resource economy](#resource-economy) at the end.

## 1. Decide what the person wants

"Summary" means different things. Tell them apart by the words and by the
use:

| The person says… | Kind (`--kind`) | Output | Template |
|---|---|---|---|
| "cheat sheet", "formula sheet", "chuleta", "for the exam", "reference card" | `cheatsheet` | dense: formulas, definitions, tables, no prose | `cheatsheet` |
| "everything must fit in one sheet", "allowed sheet for the exam" | `exam-sheet` | as dense as possible, on the allowed sheets | `cheatsheet-exam` |
| commands, shortcuts, syntax, API | `refcard` | dense reference | `refcard` |
| "abstract", "in a paragraph" | `abstract` | one paragraph of prose | none (inline or in a report) |
| "executive summary", "for my boss", "key points" | `executive` | prose for decisions: conclusions first | `one-pager` |
| "one page", "fact sheet" | `one-pager` | prose and a few figures | `one-pager` |
| "summary to study", "resumen", "summarise the book" | `study` | prose that explains, key formulas and examples | `notes` |
| "full notes", "apuntes", "everything important" | `notes` | explanations, derivations, worked examples | `notes` |
| "slides", "presentation of the book" | `slides` | one idea per slide | `presentation` |

A cheat sheet is not a short summary: it **leaves out explanations** and
keeps what you look up (formulas, definitions, conditions of use, tables,
typical mistakes). A summary keeps the reasoning in prose.

## 2. Decide the length

If the person gave a length (pages, words, slides, "one sheet"), use it.
Otherwise take the default:

```bash
python3 <skill>/scripts/source.py length --kind study --pdf book.pdf
```

| Kind | Default length |
|---|---|
| `cheatsheet` | 1 page per chapter or topic, 2 for a whole book |
| `exam-sheet` | exactly the sheets allowed (1 if not said) |
| `refcard` | 1-2 pages |
| `abstract` | 150-300 words |
| `executive` | 1 page up to 50 source pages, 2 above |
| `one-pager` | 1 page |
| `study` | about 1 page per chapter, at most 15 % of the source and 30 pages |
| `notes` | 5-10 % of the source pages (at least 3) |
| `slides` | 2-3 slides per chapter (8-30) |

- If `ask_if_unspecified` is `true` (a long source and a wide range, for
  example a 500-page book can give 15 or 50 pages of notes), **ask once**,
  with 2-3 concrete options and the default marked, before reading the
  source. Do not ask for cheat sheets, abstracts or executive summaries:
  their format fixes the length.
- Otherwise apply the default and say it at the end, in one line: "I made
  it in 2 pages; tell me if you want it longer".

## 3. Look at the structure before reading

```bash
python3 <skill>/scripts/source.py outline book.pdf
```

It gives the page count, the title, the chapters with their page ranges
(from the PDF bookmarks or, when there are none, from "Chapter N" headings)
and an estimate of the tokens of text in each one. It costs a few hundred
tokens, whatever the size of the book.

- If the person only wants part of the book ("chapters 3 to 5", "the
  thermodynamics part"), read only those pages. To find a topic:
  `source.py find book.pdf "entropy" --top`.
- If the outline says there is **no text layer**, the PDF is scanned: go to
  `guides/scanned-documents.md`, and transcribe only the pages you need.

## 4. Read text, not images

```bash
python3 <skill>/scripts/source.py text book.pdf --pages 45-60 [-o part.txt]
```

- Plain text costs a fraction of what the same page costs as an image.
  Never open the whole PDF as images.
- `--layout` keeps columns: use it for tables.
- Look at a page as an image only when the text is not enough:
  `source.py visual book.pdf --pages 45-60` lists pages with many maths
  symbols, figures or scanned images; render only those that matter for
  the output (a formula that came out garbled, a diagram worth redrawing):

  ```bash
  python3 <skill>/scripts/source.py render book.pdf --pages 52,57 --dpi 100
  ```

  100 dpi is enough to read a page; use 150 only for small print.
- The text is extracted once and cached (by the content of the file), so
  later questions and edits ("add chapter 7", "make it longer") never read
  the PDF again: ask `text` for the pages you need.

## 5. Big sources: chunk, take notes, merge

If the part to read is more than ~25 000 tokens (roughly 60 dense pages),
do not load it at once:

```bash
python3 <skill>/scripts/source.py chunks book.pdf --kind study [--max-tokens 25000]
```

It splits the source along its chapters (and subsections, when a chapter
is too big) into chunks of at most `--max-tokens`, and gives each one a
notes budget (`notes_words`) proportional to its share of the text.

1. **With subagents** (if the environment has them): one subagent per chunk,
   several at a time. Give each one only: the PDF path, its page range, the
   kind of output, the language and its `notes_words`. It runs
   `source.py text` for its range and writes `notes/chunk-NN.md` with:
   - the key ideas, in the order of the source, within the budget;
   - definitions and formulas exactly as they appear (LaTeX);
   - the page of each item (`p. 47`), so it can be checked;
   - pages worth seeing as an image, and why.
   It returns only "done" and the file name, not the notes.
2. **Without subagents**: process the chunks one by one yourself, write each
   chunk's notes to the file, and do not keep the raw text in context once
   its notes are written.
3. **Merge**: read only the `notes/` files, remove repetition, keep the
   proportion between chapters and write the document with the chosen
   template and length.
4. For a cheat sheet, the notes are lists of formulas and definitions
   already; the merge chooses what fits on the page.

## 6. Write, compile, check

- Follow the template of the kind. Keep the order of the source unless the
  person asks otherwise.
- Real data only: every formula and figure comes from the source, with its
  page in the notes. Never complete from memory.
- Compile, look at the preview (see [Resource economy](#resource-economy))
  and check the length you promised.
- Deliver and say the length and what was left out, in one line.

## Resource economy

Every token read, every image looked at and every compile costs. Before
doing something expensive, check whether a cheaper step gives the same
answer. This applies to every workflow, and new workflows must be designed
with it.

**General rules**

1. Structure first, content after: page counts, outlines, `\section` lists,
   column names, the head of a file.
2. Read the smallest part that answers: page ranges, the section being
   edited (`grep -n '\\section'` then the lines between two of them), the
   rows that matter.
3. Text before images. When an image is needed, the fewest pages at the
   lowest resolution that can be read.
4. Let the scripts count, compute and check (statistics, totals, errors,
   ATS checks); read their JSON summary, not the raw files.
5. Cache what was extracted, and reuse it on the next request.
6. Large jobs in pieces with a fixed output budget (chunks, batches); keep
   only the pieces' results in context.
7. Ask once, early, when a wrong guess would waste a whole pass (length,
   scope); do not ask what a default resolves.
8. Scripts answer agents briefly: one-line JSON, no empty fields, problems
   rather than passed checks, details on request (`--all`, `--statistics`).
9. Do not redo work whose inputs did not change (builds, extractions,
   bibliography runs), and batch repeated work into one run.

**Applied to each workflow**

| Workflow | Cheap path |
|---|---|
| Summary, notes, cheat sheet from a PDF | `source.py outline` → `length` → `text` by ranges → `visual`/`render` only where needed → `chunks` + notes when large |
| Turn a digital PDF into LaTeX | `source.py text` per range and rewrite; not `transcribe.py`, which is for scans |
| Scans and handwriting | `transcribe.py` batches; when a page has digital text (`pNNN.txt`) read it and look at the image only to check formulas and tables; `--halves` instead of a bigger dpi; `--gray` for black and white |
| Compile and review | `compile.py --json` (read `errors[]`, not the log); an unchanged document is not rebuilt (`cached`), an edit usually takes one pass; long documents preview as one overview `sheet` plus page 1, then only the pages that need it (`--preview-pages`, `--preview-dpi 70` for layout); `review.py --json --level warning` |
| Editing a long `.tex` | find the section with `grep -n`, read and edit only it; `review.py --json` for statistics instead of reading the whole file |
| Long document from scratch | write and compile chapter by chapter (`\include` / `\includeonly`) |
| Data, tables, charts | `table.py data.csv --info` describes rows and columns in one line; never paste the whole file into context; `table.py`/`chart.py` generate the code |
| Mail merge | `merge.py --rows 1-2` (longest and emptiest rows) before the full run; fields only in the body, so all rows compile in one run |
| CV | `check_ats.py --json` instead of reading the PDF text (it lists only the problems) |
| Converting `.md`/`.docx` | `convert.py` does the conversion; review its warnings, not the whole output |
| Comparing versions | `diff.py` produces the marked PDF; read its summary |
| PDF operations | `pdf.py info` instead of opening the PDF |
