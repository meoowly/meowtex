#!/usr/bin/env python3
"""meowTeX · step-by-step matrix workings in LaTeX, with exact fractions.

Writing elimination steps by hand (or by a language model) is where
arithmetic mistakes creep in. This script does the arithmetic exactly and
prints the LaTeX, ready to paste into a document that loads meowtex-math.

Operations:
  gauss         row echelon form (pivots are not scaled)
  gauss-jordan  reduced row echelon form
  inversa       inverse through Gauss-Jordan on [A | I]
  determinante  determinant by elimination, tracking row swaps

Usage:
  scripts/matrices.py gauss "2 1 -1 8; -3 -1 2 -11; -2 1 2 -3" --aumentada 1
  scripts/matrices.py inversa "[[1,2],[3,4]]" --idioma en
  scripts/matrices.py determinante "1 2 3; 4 5 6; 7 8 10"

Matrices are given as rows separated by ";" (numbers may be fractions such
as 1/2) or as a JSON list of lists. Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import json
import sys
from fractions import Fraction

# Row label and messages per language
TEXTOS = {
    "es": {"fila": "F", "singular": "La matriz no es invertible (su determinante es 0).",
           "noescuadrada": "La operación necesita una matriz cuadrada."},
    "en": {"fila": "R", "singular": "The matrix is not invertible (its determinant is 0).",
           "noescuadrada": "This operation needs a square matrix."},
    "pt": {"fila": "L", "singular": "A matriz não é invertível (seu determinante é 0).",
           "noescuadrada": "A operação precisa de uma matriz quadrada."},
}

Matriz = list[list[Fraction]]


# ---------------------------------------------------------------------------
# Parsing and formatting
# ---------------------------------------------------------------------------
def leer(texto: str) -> Matriz:
    texto = texto.strip()
    if texto.startswith("["):
        filas = json.loads(texto)
        return [[Fraction(str(x)) for x in f] for f in filas]
    return [[Fraction(x) for x in f.split()] for f in texto.split(";") if f.strip()]


def num(x: Fraction) -> str:
    if x.denominator == 1:
        return str(x.numerator)
    signo = "-" if x < 0 else ""
    return f"{signo}\\frac{{{abs(x.numerator)}}}{{{x.denominator}}}"


def latex_matriz(m: Matriz, aumentada: int, tipo: str = "matriz") -> str:
    filas = r" \\ ".join(" & ".join(num(x) for x in f) for f in m)
    if tipo == "det":
        return f"\\determinante{{{filas}}}"
    if aumentada:
        return f"\\aumentada{{{aumentada}}}{{{filas}}}"
    return f"\\matriz{{{filas}}}"


def coef(c: Fraction, F: str, i: int, primero: bool = False) -> str:
    """Format '+ c F_i' with sensible signs and omitted ones."""
    signo = "-" if c < 0 else ("" if primero else "+")
    a = abs(c)
    cuerpo = f"{F}_{{{i}}}" if a == 1 else f"{num(a)}{F}_{{{i}}}"
    return f"{signo} {cuerpo}".strip() if not primero else f"{signo}{cuerpo}"


# ---------------------------------------------------------------------------
# Elimination
# ---------------------------------------------------------------------------
def eliminar(m: Matriz, F: str, columnas: int, jordan: bool):
    """Yield (operations, matrix, sign_change, scale) after each step."""
    m = [f[:] for f in m]
    n = len(m)
    r = 0
    for c in range(columnas):
        if r >= n:
            break
        candidatos = [i for i in range(r, n) if m[i][c] != 0]
        if not candidatos:
            continue
        # Prefer a pivot equal to +-1 for friendlier numbers
        p = next((i for i in candidatos if abs(m[i][c]) == 1), candidatos[0])
        if p != r:
            m[r], m[p] = m[p], m[r]
            yield [f"{F}_{{{r + 1}}} \\leftrightarrow {F}_{{{p + 1}}}"], [f[:] for f in m], True, Fraction(1)
        escala = Fraction(1)
        if jordan and m[r][c] != 1:
            k = 1 / m[r][c]
            escala = m[r][c]
            m[r] = [k * x for x in m[r]]
            yield [f"{F}_{{{r + 1}}} \\to {coef(k, F, r + 1, True)}"], [f[:] for f in m], False, escala
        ops = []
        filas = range(n) if jordan else range(r + 1, n)
        for i in filas:
            if i == r or m[i][c] == 0:
                continue
            k = m[i][c] / m[r][c]
            m[i] = [a - k * b for a, b in zip(m[i], m[r])]
            ops.append(f"{F}_{{{i + 1}}} \\to {F}_{{{i + 1}}} {coef(-k, F, r + 1)}")
        if ops:
            yield ops, [f[:] for f in m], False, Fraction(1)
        r += 1


def pasos_latex(inicial: str, pasos: list[tuple[list[str], str]], por_linea: int) -> str:
    """align* environment: M0 -> M1 -> M2, wrapping every `por_linea` arrows."""
    lineas, actual = [], f"{inicial} &"
    for n, (ops, mat) in enumerate(pasos, 1):
        actual += f"\\opfilas{{{', '.join(ops)}}} {mat} "
        if n % por_linea == 0 and n < len(pasos):
            lineas.append(actual.rstrip())
            actual = "&"
    lineas.append(actual.rstrip())
    return "\\begin{align*}\n  " + " \\\\\n  ".join(lineas) + "\n\\end{align*}"


def gauss(m: Matriz, aum: int, F: str, jordan: bool, por_linea: int) -> str:
    columnas = len(m[0]) - aum
    pasos = [(ops, latex_matriz(mm, aum)) for ops, mm, _, _ in eliminar(m, F, columnas, jordan)]
    if not pasos:
        return f"\\[\n  {latex_matriz(m, aum)}\n\\]"
    return pasos_latex(latex_matriz(m, aum), pasos, por_linea)


def inversa(m: Matriz, F: str, t: dict, por_linea: int) -> str:
    n = len(m)
    if any(len(f) != n for f in m):
        raise ValueError(t["noescuadrada"])
    ampliada = [f + [Fraction(int(i == j)) for j in range(n)] for i, f in enumerate(m)]
    pasos = list(eliminar(ampliada, F, n, jordan=True))
    final = pasos[-1][1] if pasos else ampliada
    if any(final[i][i] != 1 for i in range(n)):
        return f"\\noindent {t['singular']}"
    cuerpo = pasos_latex(latex_matriz(ampliada, n),
                         [(ops, latex_matriz(mm, n)) for ops, mm, _, _ in pasos], por_linea)
    inv = [f[n:] for f in final]
    return cuerpo + f"\n\\[\n  A^{{-1}} = {latex_matriz(inv, 0)}\n\\]"


def determinante(m: Matriz, F: str, t: dict) -> str:
    n = len(m)
    if any(len(f) != n for f in m):
        raise ValueError(t["noescuadrada"])
    signo = 1
    lineas = [f"\\det A &= {latex_matriz(m, 0, 'det')}"]
    actual = m
    for ops, mm, cambio, _ in eliminar(m, F, n, jordan=False):
        if cambio:
            signo = -signo
        actual = mm
        prefijo = "-" if signo < 0 else ""
        lineas.append(f"&= {prefijo}{latex_matriz(mm, 0, 'det')} "
                      f"&& \\textcolor{{mtxGris}}{{{', '.join(ops)}}}")
    diag = [actual[i][i] for i in range(n)]
    valor = signo
    for d in diag:
        valor *= d
    producto = r" \cdot ".join(f"\\left({num(d)}\\right)" if d < 0 else num(d) for d in diag)
    prefijo = "-" if signo < 0 else ""
    lineas.append(f"&= {prefijo}{producto} = {num(Fraction(valor))}")
    return "\\begin{align*}\n  " + " \\\\\n  ".join(lineas) + "\n\\end{align*}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="matrices.py",
                                 description="Genera en LaTeX los pasos de operaciones con matrices.")
    ap.add_argument("operacion", choices=["gauss", "gauss-jordan", "inversa", "determinante"])
    ap.add_argument("matriz", help='filas separadas por ";" (p. ej. "1 2; 3 4") o JSON')
    ap.add_argument("--aumentada", type=int, default=0,
                    help="número de columnas tras la barra (sistemas de ecuaciones)")
    ap.add_argument("--idioma", choices=sorted(TEXTOS), default="es",
                    help="letra de las filas: F (es), R (en), L (pt)")
    ap.add_argument("--por-linea", type=int, default=2, help="pasos por línea (por defecto 2)")
    args = ap.parse_args(argv)
    t = TEXTOS[args.idioma]
    try:
        m = leer(args.matriz)
        if not m or any(len(f) != len(m[0]) for f in m):
            raise ValueError("matriz mal formada / malformed matrix")
        if args.operacion in ("gauss", "gauss-jordan"):
            print(gauss(m, args.aumentada, t["fila"], args.operacion == "gauss-jordan", args.por_linea))
        elif args.operacion == "inversa":
            print(inversa(m, t["fila"], t, args.por_linea))
        else:
            print(determinante(m, t["fila"], t))
    except (ValueError, ZeroDivisionError, json.JSONDecodeError) as e:
        print(f"matrices.py: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
