# Guide: fragments for someone else's document

Sometimes the person already has a document (a thesis in Overleaf, a
paper with co-authors, a journal template) and wants only a piece of it:
a table, a figure, a TikZ diagram, an equation, a section. Phrases like
"just the body", "solo el cuerpo", "to paste into my .tex" or "I have my
own preamble" mean this mode.

## What to deliver

- Only the fragment: no `\documentclass`, no preamble, no
  `\begin{document}`.
- The packages it needs, in one line, for their preamble, e.g.
  `\usepackage{booktabs,siunitx}`.
- Nothing from meowTeX's own packages (`\keyresult`, `flowchart`, `mtx`
  colours, boxes) unless the person uses meowTeX. Write plain LaTeX
  instead: `booktabs` tables, TikZ, `xcolor` names.
- Labels with a prefix that will not clash with theirs (`tab:`, `fig:`,
  `eq:` plus a specific name).

## Check it before handing it over

```bash
python3 <skill>/scripts/snippet.py check table.tex                                # alone
python3 <skill>/scripts/snippet.py check table.tex --preamble their/main.tex --json
python3 <skill>/scripts/snippet.py check fig.tex --render fig.png                 # a look
```

`check` compiles the fragment inside a minimal article, or inside the
person's own preamble when you have their main file. Errors point to the
fragment's own lines.

Then it reports:

- `needs`: the packages the fragment uses;
- `missing`: which of those the person's preamble lacks;
- `meowtex`: meowTeX-only commands that will not exist in their document.

Exit code 1 means the fragment does not compile, or their preamble lacks
something. Either add a package to the line you give them, or change the
fragment.

## Taking the body out of a meowTeX document

```bash
python3 <skill>/scripts/snippet.py extract report/main.tex -o body.tex
```

This keeps what is between `\begin{document}` and `\end{document}`. It
drops the title page, the contents and the bibliography commands, and
prints the same report. Use it when the person wants to move a document
written with meowTeX into their own template.
