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

1. Fix **only the first error**. The rest are usually a consequence of it.
2. Look at the reported line **and the one before**: many errors (an
   unclosed brace, an environment without `\end`) are detected later than
   where they are.
3. If you cannot find it, bisect: comment out half of the body with
   `\iffalse ... \fi`, compile, and repeat on the half that fails.
4. Delete the auxiliary files if the error persists after fixing it:
   compile with `--clean` and compile again (a damaged `.aux` repeats old errors).

## Common errors

| Message | Usual cause | Fix |
|---|---|---|
| `Undefined control sequence` | Misspelt command or package not loaded | Fix the name or add the `\usepackage` |
| `Missing $ inserted` | `_`, `^` or a maths symbol in text | Escape it (`\_`) or put the piece inside `\( \)` |
| `Missing } inserted` / `Extra }` | Unbalanced braces | Count the braces on the line and the one before |
| `Environment X undefined` | Missing package or wrong name | Check `docs/reference.md` |
| `\begin{X} ended by \end{Y}` | Crossed environments | Close them in the reverse order you opened them |
| `File X.sty not found` | Package not installed | Install it or use an alternative |
| `Misplaced alignment tab character &` | `&` in normal text | Write `\&` |
| `There's no line here to end` | `\\` after an empty paragraph or at the start | Remove the `\\` or use `\par` |
| `Too many unprocessed floats` | Too many figures in a row | Put text between them or `\clearpage` |
| `Dimension too large` | Huge scale or coordinate in TikZ/pgfplots | Check the data and units |
| `Unicode character X not set up` | pdfLaTeX with a character it does not know | `compile.py` retries with XeLaTeX; if it persists, change the character |
| `Option clash for package X` | Package loaded twice with different options | Load it once with all the options |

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
