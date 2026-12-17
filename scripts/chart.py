#!/usr/bin/env python3
"""meowTeX · CSV, Excel or JSON data -> pgfplots chart in the meowTeX style.

  scripts/chart.py ventas.csv --tipo barras --leyenda "Ventas por trimestre"
  scripts/chart.py series.xlsx --tipo lineas --x Año --y Ingresos,Gastos
  scripts/chart.py cuota.csv --tipo tarta -o cuota.tex
  scripts/chart.py datos.json --tipo dispersion --documento -o grafico.tex

The first column (or --x) gives the categories or x values; every other
numeric column (or the ones listed in --y) is a series.

Types:
  barras      grouped vertical bars        barras-h   horizontal bars
  apiladas    stacked bars                 lineas     lines with markers
  dispersion  scatter plot (numeric x)     area       stacked areas
  tarta       pie chart (one series; drawn in TikZ with percentages)

Options:
  --x COL / --y A,B     columns for the x axis and for the series
  --titulo TEXT         title above the plot
  --xlabel / --ylabel   axis labels
  --ancho / --alto      size, e.g. 0.9\\linewidth or 8cm
  --etiquetas           print the value on every bar or point
  --sin-leyenda         no legend even with several series
  --leyenda TEXT        figure caption (wraps the chart in a figure)
  --etiqueta KEY        \\label of the figure
  --posicion SPEC       float placement (default htbp; H = exactly here)
  --documento           write a complete document that compiles on its own
  -o FILE               write to FILE instead of stdout

The chart needs \\usepackage{meowtex-charts}. Numbers follow the document
language (decimal comma in Spanish, French, German...).
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import columna_coma, es_numerica, escapar, formato, leer, numero  # noqa: E402

TIPOS = ("barras", "barras-h", "apiladas", "lineas", "dispersion", "area", "tarta")
COLORES = ["mtxPrimario", "mtxAcento!70", "mtxSerie3", "mtxSerie4", "mtxSerie5", "mtxSerie6"]


def lista_tex(nombres: list[str]) -> str:
    """Comma list for pgfplots keys; braces protect commas inside a name."""
    return ",".join("{" + escapar(n) + "}" for n in nombres)


def tarta(categorias: list[str], valores: list[float], args) -> list[str]:
    total = math.fsum(valores)
    r = 2.2
    out = [r"\begin{tikzpicture}[font=\small]"]
    angulo = 90.0  # start at twelve o'clock, go clockwise
    for i, (cat, v) in enumerate(zip(categorias, valores)):
        color = COLORES[i % len(COLORES)]
        if i >= len(COLORES):
            color = COLORES[i % len(COLORES)].split("!")[0] + "!55"
        paso = 360.0 * v / total
        fin = angulo - paso
        out.append(rf"  \fill[{color}, draw=white, line width=1pt] (0,0) -- ({angulo:.3f}:{r}) "
                   rf"arc[start angle={angulo:.3f}, end angle={fin:.3f}, radius={r}] -- cycle;")
        pct = 100.0 * v / total
        if pct >= 7:
            medio = (angulo + fin) / 2
            texto = "white" if i % len(COLORES) in (0, 4, 5) else "mtxTexto"
            out.append(rf"  \node[text={texto}, font=\footnotesize\bfseries] at ({medio:.3f}:{r * (0.62 if pct >= 12 else 0.76):.2f}) "
                       rf"{{\pgfmathprintnumber[fixed, precision=1]{{{pct:.4f}}}\,\%}};")
        angulo = fin
    # Legend on the right: colour square, name and value
    y0 = 0.32 * (len(categorias) - 1)
    for i, (cat, v) in enumerate(zip(categorias, valores)):
        color = COLORES[i % len(COLORES)] if i < len(COLORES) else COLORES[i % len(COLORES)].split("!")[0] + "!55"
        y = y0 - 0.64 * i
        out.append(rf"  \fill[{color}] ({r + 0.8},{y - 0.13:.2f}) rectangle ++(0.26,0.26);")
        valor = rf"\pgfmathprintnumber{{{formato(v)}}}"
        out.append(rf"  \node[anchor=west, text=mtxTexto] at ({r + 1.15},{y:.2f}) "
                   rf"{{{escapar(cat)} \textcolor{{mtxGris}}{{({valor})}}}};")
    if args.titulo:
        out.append(rf"  \node[font=\small\bfseries, text=mtxTexto] at (0,{r + 0.5}) {{{escapar(args.titulo)}}};")
    out.append(r"\end{tikzpicture}")
    return out


def ejes(cab, filas, ix, iys, comas, args) -> list[str]:
    tipo = args.tipo
    xs_texto = [f[ix] for f in filas]
    x_numerica = es_numerica(xs_texto) and tipo not in ("barras", "barras-h", "apiladas")
    if tipo == "dispersion" and not x_numerica:
        raise ValueError("un gráfico de dispersión necesita una columna x numérica")
    coma_x = columna_coma(xs_texto)
    xs = [numero(t, coma_x) for t in xs_texto] if x_numerica else list(range(1, len(filas) + 1))
    n_series = len(iys)

    opciones = [f"mtx/{tipo}", f"width={args.ancho}", f"height={args.alto}"]
    if args.titulo:
        opciones.append("title={" + escapar(args.titulo) + "}")
    if args.xlabel:
        opciones.append("xlabel={" + escapar(args.xlabel) + "}")
    if args.ylabel:
        opciones.append("ylabel={" + escapar(args.ylabel) + "}")
    horizontal = tipo == "barras-h"
    if not x_numerica:
        eje = "y" if horizontal else "x"
        opciones.append(f"{eje}tick={{1,...,{len(filas)}}}")
        opciones.append(f"{eje}ticklabels={{{lista_tex(xs_texto)}}}")
        largas = max((len(t) for t in xs_texto), default=0)
        if not horizontal and (len(filas) > 8 or largas * len(filas) > 70):
            opciones.append("x tick label style={rotate=40, anchor=north east, inner sep=1pt}")
    elif all(float(x).is_integer() for x in xs if x is not None):
        # Years and other integer x values: no thousands separator
        opciones.append("x tick label style={/pgf/number format/1000 sep={}}")
        if len(filas) <= 12:
            opciones.append("xtick=data")
    if tipo in ("barras", "barras-h"):
        grupo = n_series
        ancho = min(0.7 / grupo, 0.45)
        opciones.append(f"bar width={ancho:.3f}")
    elif tipo == "apiladas":
        opciones.append("bar width=0.55")
    if args.etiquetas:
        opciones.append("nodes near coords")
        if tipo == "apiladas":
            opciones.append("every node near coord/.append style={font=\\tiny, text=white, anchor=center}")
    if n_series < 2 or args.sin_leyenda:
        opciones.append("legend style={draw=none}")

    out = [r"\begin{tikzpicture}", r"  \begin{axis}[", "    " + ",\n    ".join(opciones), "  ]"]
    for k, iy in enumerate(iys):
        puntos = []
        for r, f in enumerate(filas):
            v = numero(f[iy], comas[iy])
            if v is None or xs[r] is None:
                continue
            x = formato(xs[r])
            puntos.append(f"({formato(v)},{x})" if horizontal else f"({x},{formato(v)})")
        cierre = r" \closedcycle" if tipo == "area" else ""
        out.append("    \\addplot coordinates {" + " ".join(puntos) + "}" + cierre + ";")
    if n_series >= 2 and not args.sin_leyenda:
        out.append(r"    \legend{" + lista_tex([cab[i] for i in iys]) + "}")
    out += [r"  \end{axis}", r"\end{tikzpicture}"]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Crea un gráfico pgfplots a partir de CSV, Excel o JSON.")
    ap.add_argument("datos", help="archivo .csv, .tsv, .xlsx o .json ('-' para stdin)")
    ap.add_argument("--tipo", choices=TIPOS, default="barras")
    ap.add_argument("--hoja")
    ap.add_argument("--x")
    ap.add_argument("--y")
    ap.add_argument("--titulo")
    ap.add_argument("--xlabel")
    ap.add_argument("--ylabel")
    ap.add_argument("--ancho", default=r"0.85\linewidth")
    ap.add_argument("--alto", default=r"0.5\linewidth")
    ap.add_argument("--etiquetas", action="store_true")
    ap.add_argument("--sin-leyenda", action="store_true")
    ap.add_argument("--leyenda")
    ap.add_argument("--etiqueta")
    ap.add_argument("--posicion", default="htbp", help="colocación del flotante (htbp, H...)")
    ap.add_argument("--documento", action="store_true")
    ap.add_argument("--idioma", default="es", help="idioma del documento con --documento")
    ap.add_argument("-o", "--salida")
    args = ap.parse_args(argv)

    try:
        cab, filas = leer(args.datos, args.hoja)
    except (OSError, ValueError, KeyError) as e:
        print(f"No puedo leer {args.datos}: {e}", file=sys.stderr)
        return 2
    if not cab or not filas:
        print("El archivo no tiene datos.", file=sys.stderr)
        return 2

    def indice(nombre: str) -> int:
        if nombre not in cab:
            raise KeyError(f"la columna «{nombre}» no existe. Hay: {', '.join(cab)}")
        return cab.index(nombre)

    try:
        ix = indice(args.x) if args.x else 0
        columnas = [[f[i] for f in filas] for i in range(len(cab))]
        comas = [columna_coma(c) for c in columnas]
        if args.y:
            iys = [indice(c.strip()) for c in args.y.split(",")]
            malas = [cab[i] for i in iys if not es_numerica(columnas[i])]
            if malas:
                raise ValueError(f"estas columnas no son numéricas: {', '.join(malas)}")
        else:
            iys = [i for i in range(len(cab)) if i != ix and es_numerica(columnas[i])]
        if not iys:
            raise ValueError("no hay ninguna columna numérica para dibujar")
        if args.tipo == "tarta":
            valores = [numero(f[iys[0]], comas[iys[0]]) or 0.0 for f in filas]
            if any(v < 0 for v in valores) or math.fsum(valores) <= 0:
                raise ValueError("un gráfico de tarta necesita valores positivos")
            cuerpo = tarta([f[ix] for f in filas], valores, args)
        else:
            cuerpo = ejes(cab, filas, ix, iys, comas, args)
    except (KeyError, ValueError) as e:
        print(f"meowTeX: {e.args[0]}", file=sys.stderr)
        return 2

    out = [f"% Generated by scripts/chart.py from {Path(args.datos).name}"]
    if args.leyenda or args.etiqueta:
        out += [rf"\begin{{figure}}[{args.posicion}]", r"  \centering"]
        out += ["  " + l for l in cuerpo]
        if args.leyenda:
            out.append(r"  \caption{" + escapar(args.leyenda) + "}")
        if args.etiqueta:
            out.append(r"  \label{" + args.etiqueta + "}")
        out.append(r"\end{figure}")
    else:
        out += [r"\begin{center}"] + cuerpo + [r"\end{center}"]
    if args.documento:
        out = ([rf"\documentclass[11pt]{{article}}", rf"\usepackage[idioma={args.idioma}]{{meowtex}}",
                r"\usepackage{meowtex-charts}", r"\pagestyle{empty}", r"\begin{document}"]
               + out + [r"\end{document}"])

    texto = "\n".join(out) + "\n"
    if args.salida:
        Path(args.salida).write_text(texto, encoding="utf-8")
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
