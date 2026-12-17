# Guide: code and pseudocode

`meowtex` already loads `meowtex-code` (in Beamer, IEEE or `exam`:
`\usepackage{meowtex-code}`). It is all plain LaTeX: no Pygments or
`--shell-escape` needed. Model in `examples/code/main.en.tex` (Spanish:
`main.tex`).

## Code

```latex
\begin{code}[file=search.py, caption={Binary search.}]{python}
def search(items, x):
    ...
\end{code}
```

| Need | Use |
|---|---|
| Highlighted snippet | `code` with the language |
| No language (configuration, pseudo-text) | `codetext` |
| Console commands | `terminal` |
| What a program prints | `codeoutput` |
| Code in a sentence | `\inlinecode{x = 1}` (not in headings or footnotes: use `\texttt{}` there) |
| Code from a file | `\codefile[lines=10-30]{python}{src/main.py}` |

Keys: `file=` (box title), `caption=` (numbered), `from=` (first line
number), `lines=`, `nonumbers`.

## Explaining code

Mark lines with numbered callouts and explain them below:

```latex
\begin{code}{python}
total = sum(xs)      (*@\callout{1}@*)
mean = total / n     (*@\callout{2}@*)
\end{code}
\begin{enumerate}[label=\protect\callout{\arabic*}]
  \item Adds up all the elements.
  \item Divides by the number of elements.
\end{enumerate}
```

To refer to a line: `(*@\label{lin:mean}@*)` and "line~\ref{lin:mean}".
For the overall flow, a flowchart (see `guides/diagrams.md`).

## Pseudocode

```latex
\begin{algo}[Binary search][alg:bs]
  \Require sorted array $A$, value $x$
  \Ensure position of $x$ or $-1$
  \Function{Search}{$A, x$}
    \State $i \gets 1$; $j \gets n$
    \While{$i \le j$}
      \State $m \gets \lfloor (i+j)/2 \rfloor$
      \If{$A[m] = x$} \State \Return $m$
      \ElsIf{$A[m] < x$} \State $i \gets m + 1$
      \Else \State $j \gets m - 1$
      \EndIf
    \EndWhile
    \State \Return $-1$
  \EndFunction
\end{algo}
```

- Keywords ("while", "if", "return"…) are translated automatically: do not
  write them by hand. For another word in the same style: `\kw{until}`.
- Assignment with `\gets`, comments with `\Comment{…}`.
- Without a float (on a slide or in a box): `pseudocode`.
- Style without "end if / end while": the package's `noend` option.

## Good practice

- Short snippets (under 30 lines); the rest in an appendix.
- Check that the code works if you can run it; in an exam or homework, that
  the output shown is the real one.
