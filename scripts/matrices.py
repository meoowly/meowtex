#!/usr/bin/env python3
"""meowTeX · step-by-step matrix workings in LaTeX, with exact fractions.

Writing elimination steps by hand (or by a language model) is where
arithmetic mistakes creep in. This script does the arithmetic exactly and
prints the LaTeX, ready to paste into a document that loads meowtex-math.

Operations:
  gauss         row echelon form (pivots are not scaled)
  gauss-jordan  reduced row echelon form
  inverse       inverse through Gauss-Jordan on [A | I]
  determinant   determinant by elimination, tracking row swaps

Usage:
  scripts/matrices.py gauss "2 1 -1 8; -3 -1 2 -11; -2 1 2 -3" --augmented 1
  scripts/matrices.py inverse "[[1,2],[3,4]]" --language en
  scripts/matrices.py determinant "1 2 3; 4 5 6; 7 8 10"

Matrices are given as rows separated by ";" (numbers may be fractions such
as 1/2) or as a JSON list of lists. Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preferences import get as preference  # noqa: E402

# Row label and messages per language
TEXTS = {
    "es": {"row": "F", "singular": "La matriz no es invertible (su determinante es 0).",
           "not_square": "La operación necesita una matriz cuadrada."},
    "en": {"row": "R", "singular": "The matrix is not invertible (its determinant is 0).",
           "not_square": "This operation needs a square matrix."},
    "pt": {"row": "L", "singular": "A matriz não é invertível (seu determinante é 0).",
           "not_square": "A operação precisa de uma matriz quadrada."},
}

Matrix = list[list[Fraction]]


# ---------------------------------------------------------------------------
# Parsing and formatting
# ---------------------------------------------------------------------------
def read(text: str) -> Matrix:
    text = text.strip()
    if text.startswith("["):
        rows = json.loads(text)
        return [[Fraction(str(x)) for x in f] for f in rows]
    return [[Fraction(x) for x in f.split()] for f in text.split(";") if f.strip()]


def num(x: Fraction) -> str:
    if x.denominator == 1:
        return str(x.numerator)
    sign = "-" if x < 0 else ""
    return f"{sign}\\frac{{{abs(x.numerator)}}}{{{x.denominator}}}"


def latex_matrix(m: Matrix, augmented: int, type: str = "matrix") -> str:
    rows = r" \\ ".join(" & ".join(num(x) for x in f) for f in m)
    if type == "det":
        return f"\\determinant{{{rows}}}"
    if augmented:
        return f"\\augmented{{{augmented}}}{{{rows}}}"
    return f"\\mat{{{rows}}}"


def coef(c: Fraction, F: str, i: int, first: bool = False) -> str:
    """Format '+ c F_i' with sensible signs and omitted ones."""
    sign = "-" if c < 0 else ("" if first else "+")
    a = abs(c)
    body = f"{F}_{{{i}}}" if a == 1 else f"{num(a)}{F}_{{{i}}}"
    return f"{sign} {body}".strip() if not first else f"{sign}{body}"


# ---------------------------------------------------------------------------
# Elimination
# ---------------------------------------------------------------------------
def remove(m: Matrix, F: str, columns: int, jordan: bool):
    """Yield (operations, matrix, sign_change, scale) after each step."""
    m = [f[:] for f in m]
    n = len(m)
    r = 0
    for c in range(columns):
        if r >= n:
            break
        candidates = [i for i in range(r, n) if m[i][c] != 0]
        if not candidates:
            continue
        # Prefer a pivot equal to +-1 for friendlier numbers
        p = next((i for i in candidates if abs(m[i][c]) == 1), candidates[0])
        if p != r:
            m[r], m[p] = m[p], m[r]
            yield [f"{F}_{{{r + 1}}} \\leftrightarrow {F}_{{{p + 1}}}"], [f[:] for f in m], True, Fraction(1)
        scale = Fraction(1)
        if jordan and m[r][c] != 1:
            k = 1 / m[r][c]
            scale = m[r][c]
            m[r] = [k * x for x in m[r]]
            yield [f"{F}_{{{r + 1}}} \\to {coef(k, F, r + 1, True)}"], [f[:] for f in m], False, scale
        ops = []
        rows = range(n) if jordan else range(r + 1, n)
        for i in rows:
            if i == r or m[i][c] == 0:
                continue
            k = m[i][c] / m[r][c]
            m[i] = [a - k * b for a, b in zip(m[i], m[r])]
            ops.append(f"{F}_{{{i + 1}}} \\to {F}_{{{i + 1}}} {coef(-k, F, r + 1)}")
        if ops:
            yield ops, [f[:] for f in m], False, Fraction(1)
        r += 1


def latex_steps(initial: str, steps: list[tuple[list[str], str]], by_line: int) -> str:
    """align* environment: M0 -> M1 -> M2, wrapping every `por_linea` arrows."""
    lines, current = [], f"{initial} &"
    for n, (ops, mat) in enumerate(steps, 1):
        current += f"\\rowops{{{', '.join(ops)}}} {mat} "
        if n % by_line == 0 and n < len(steps):
            lines.append(current.rstrip())
            current = "&"
    lines.append(current.rstrip())
    return "\\begin{align*}\n  " + " \\\\\n  ".join(lines) + "\n\\end{align*}"


def gauss(m: Matrix, aum: int, F: str, jordan: bool, by_line: int) -> str:
    columns = len(m[0]) - aum
    steps = [(ops, latex_matrix(mm, aum)) for ops, mm, _, _ in remove(m, F, columns, jordan)]
    if not steps:
        return f"\\[\n  {latex_matrix(m, aum)}\n\\]"
    return latex_steps(latex_matrix(m, aum), steps, by_line)


def inverse(m: Matrix, F: str, t: dict, by_line: int) -> str:
    n = len(m)
    if any(len(f) != n for f in m):
        raise ValueError(t["not_square"])
    extended = [f + [Fraction(int(i == j)) for j in range(n)] for i, f in enumerate(m)]
    steps = list(remove(extended, F, n, jordan=True))
    final = steps[-1][1] if steps else extended
    if any(final[i][i] != 1 for i in range(n)):
        return f"\\noindent {t['singular']}"
    body = latex_steps(latex_matrix(extended, n),
                         [(ops, latex_matrix(mm, n)) for ops, mm, _, _ in steps], by_line)
    inv = [f[n:] for f in final]
    return body + f"\n\\[\n  A^{{-1}} = {latex_matrix(inv, 0)}\n\\]"


def determinant(m: Matrix, F: str, t: dict) -> str:
    n = len(m)
    if any(len(f) != n for f in m):
        raise ValueError(t["not_square"])
    sign = 1
    lines = [f"\\det A &= {latex_matrix(m, 0, 'det')}"]
    current = m
    for ops, mm, change, _ in remove(m, F, n, jordan=False):
        if change:
            sign = -sign
        current = mm
        prefix = "-" if sign < 0 else ""
        lines.append(f"&= {prefix}{latex_matrix(mm, 0, 'det')} "
                      f"&& \\textcolor{{mtxGray}}{{{', '.join(ops)}}}")
    diag = [current[i][i] for i in range(n)]
    value = sign
    for d in diag:
        value *= d
    product = r" \cdot ".join(f"\\left({num(d)}\\right)" if d < 0 else num(d) for d in diag)
    prefix = "-" if sign < 0 else ""
    lines.append(f"&= {prefix}{product} = {num(Fraction(value))}")
    return "\\begin{align*}\n  " + " \\\\\n  ".join(lines) + "\n\\end{align*}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="matrices.py",
                                 description="Genera en LaTeX los pasos de operaciones con matrices.")
    ap.add_argument("operation", choices=["gauss", "gauss-jordan", "inverse", "determinant"])
    ap.add_argument("matrix", help='filas separadas por ";" (p. ej. "1 2; 3 4") o JSON')
    ap.add_argument("--augmented", type=int, default=0,
                    help="número de columnas tras la barra (sistemas de ecuaciones)")
    ap.add_argument("--language", choices=sorted(TEXTS), default=None,
                    help="letra de las filas: F (es), R (en), L (pt)")
    ap.add_argument("--by-line", type=int, default=2, help="pasos por línea (por defecto 2)")
    args = ap.parse_args(argv)
    if args.language is None:  # saved preference (scripts/preferences.py)
        args.language = preference("language") if preference("language") in TEXTS else "es"
    t = TEXTS[args.language]
    try:
        m = read(args.matrix)
        if not m or any(len(f) != len(m[0]) for f in m):
            raise ValueError("matriz mal formada / malformed matrix")
        if args.operation in ("gauss", "gauss-jordan"):
            print(gauss(m, args.augmented, t["row"], args.operation == "gauss-jordan", args.by_line))
        elif args.operation == "inverse":
            print(inverse(m, t["row"], t, args.by_line))
        else:
            print(determinant(m, t["row"], t))
    except (ValueError, ZeroDivisionError, json.JSONDecodeError) as e:
        print(f"matrices.py: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
