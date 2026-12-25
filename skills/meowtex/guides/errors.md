# Guide: debugging compilation errors

`compile.py --json` already explains the most common errors. This guide is
for when the explanation is not enough.

## Before compiling

`scripts/review.py main.tex` finds many of these errors in the source, with
their line: `%` after a number, `&`, `_` or `^` in normal text, `\ref` to
labels that do not exist, citations without a `.bib` entry and packages not
installed. It also warns about mistakes that compile but look wrong (missing
`~` before `\ref` or `\cite`, straight quotes, `\\` between paragraphs,
`$$…$$`, `\label` before `\caption`). If a line is correct on purpose, end
it with `% review: ignore`.

## Method

1. The build stops at its first error, so `errors[]` rarely shows the others.
   Fix that one, and in the same pass what `review.py --json --level error`
   finds in the rest of the source, instead of one compile per mistake.
2. Look at the reported line **and the one before**: many errors (an
   unclosed brace, an environment without `\end`) are detected later than
   where they are.
3. If you cannot find it, bisect: comment out half of the body with
   `\iffalse ... \fi`, compile, and repeat on the half that fails.
4. If an error persists after fixing it, delete the `.meowtex-aux/` folder next
   to the document and compile again: a damaged `.aux` repeats old errors.
   (`--clean` does not help here: it deletes the folder only after a build that
   works.)

## Errors the JSON does not explain

| Message | Usual cause | Fix |
|---|---|---|
| `Missing } inserted` / `Extra }` | Unbalanced braces | Count the braces on the line and the one before |
| `There's no line here to end` | `\\` after an empty paragraph or at the start | Remove the `\\` or use `\par` |
| `Too many unprocessed floats` | Too many figures in a row | Put text between them or `\clearpage` |
| `Dimension too large` | Huge scale or coordinate in TikZ/pgfplots | Check the data and units |

## Silent failures (it compiles but looks wrong)

- **Text missing after a `%`:** the rest of the line is a comment.
- **`??` references:** passes are missing (the compiler runs them) or the
  label is misspelt. Look at `warnings`.
- **Figure on another page:** it is a float; that is fine unless it ends up
  far away.
- **Odd accents in the bibliography:** the `.bib` is not UTF-8.
- **Empty boxes instead of letters:** the font does not have those
  characters. The `glyph` warning says so; use `font=` with a font that
  covers them.
- **Wrong dashes:** `-` hyphen, `--` range (2020--2024), `---` em dash.
