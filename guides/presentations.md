# Guide: presentations (Beamer)

`presentation` template (16:9, `meowtex` theme, Latin Modern Sans).

## Content

- One idea per slide; the slide title sums it up ("Sales grow in the
  south" is better than "Sales").
- At most 5–6 lines or bullets, with short sentences. The detail goes in
  what is said, not on the slide.
- Allow 1–2 minutes per slide.
- Structure: title → agenda (if longer than 10 min) → content by sections →
  conclusions → questions.

## Elements

```latex
\begin{frame}{Title}
  \begin{columns}[T]
    \column{0.5\textwidth} Text
    \column{0.5\textwidth} \includegraphics[width=\linewidth]{fig.pdf}
  \end{columns}
\end{frame}
```

- Blocks: `block`, `alertblock`, `exampleblock`.
- Reveal in steps: `\pause` or `\item<2->`; sparingly.
- Code: `\begin{frame}[fragile]` and `\usepackage{meowtex-code}`. Without
  `[fragile]` the frame does not compile (`review.py` reports it).
- Diagrams: `meowtex-diagrams` works the same as in a document.
- Palette: `\usetheme[color=NAME]{meowtex}` with any of the 13 palettes
  (`blue`, `slate`, `teal`, `wine`, `blues`…; list in `docs/reference.md`).

## Printable version

`\documentclass[handout]{beamer}` collapses the pauses into a single
slide; handy for handouts.

## Speaker notes

Write notes inside the frame with `\note{...}`. A normal build hides them.

- `compile.py talk.tex --define notes` puts each slide and its notes side by
  side on a double-width page, for presenter software that splits the screen
  (pdfpc, Okular, dual-screen PDF viewers).
- `compile.py talk.tex --define notesonly` prints only the notes pages, to read
  from or print.

Keep notes to two or three sentences per slide: they are prompts, not a script.
