# Guide: maths

`\usepackage{meowtex-math}` adds translated theorem environments and matrix
notation. Model in `examples/math/main.en.tex` (Spanish: `main.tex`).

## Environments

| Environment | Use |
|---|---|
| `definition`, `theorem`, `lemma`, `proposition`, `corollary` | Results (they share numbering) |
| `example`, `exercise`, `remark` | Support |
| `proof`, `solution` | End with □ |

Optional title: `\begin{theorem}[Pythagoras]`. Package options: `boxed`
(soft boxes), `bychapter`, `continuous` (1, 2, 3… for homework).

## Arithmetic: do not do it by hand

For Gaussian elimination, Gauss-Jordan, inverses and determinants:

```bash
python3 <skill>/scripts/matrices.py gauss-jordan "2 1 -1 8; -3 -1 2 -11; -2 1 2 -3" --augmented 1 --language en
```

Paste the output (an `align*`) into the document. It uses exact fractions,
so the steps are correct. For other calculations (derivatives, integrals,
probabilities), check them before writing them; if you can run Python,
verify the result numerically.

## Writing formulas

- Inline `\( … \)`; display `\[ … \]`; numbered `equation`; several aligned
  `align`. Avoid `$$ … $$`.
- Functions with `\sin`, `\log`, `\max`; your own operators with
  `\operatorname{rank}`.
- Brackets that grow: `\left( … \right)`; in set notation,
  `\{ x : x > 0 \}`.
- Numbers with units: `\SI{9.8}{\metre\per\second\squared}`.
- Bold vectors `\mathbf{v}`; matrices with `\mat{1 & 2 \\ 3 & 4}`.
- After a display equation that continues the sentence, do not leave a
  blank line.

## Maths homework and exams

`homework` uses `exercise` + `solution` with continuous numbering; `exam`
uses the `exam` class (see `guides/exams.md`). Write the full solution, with
the intermediate steps you would expect from a student.
