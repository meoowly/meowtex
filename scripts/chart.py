#!/usr/bin/env python3
"""meowTeX · CSV, Excel or JSON data -> pgfplots chart in the meowTeX style.

  scripts/chart.py ventas.csv --type bars --caption "Ventas por trimestre"
  scripts/chart.py series.xlsx --type lines --x Año --y Ingresos,Gastos
  scripts/chart.py cuota.csv --type pie -o cuota.tex
  scripts/chart.py datos.json --type scatter --document -o grafico.tex

The first column (or --x) gives the categories or x values; every other
numeric column (or the ones listed in --y) is a series.

Types:
  bars        grouped vertical bars        bars-h     horizontal bars
  stacked     stacked bars                 lines      lines with markers
  scatter     scatter plot (numeric x)     area       stacked areas
  pie         pie chart (one series; drawn in TikZ with percentages)

Options:
  --x COL / --y A,B     columns for the x axis and for the series
  --title TEXT         title above the plot
  --xlabel / --ylabel   axis labels
  --width / --height      size, e.g. 0.9\\linewidth or 8cm
  --labels           print the value on every bar or point
  --no-legend         no legend even with several series
  --caption TEXT        figure caption (wraps the chart in a figure)
  --label KEY        \\label of the figure
  --position SPEC       float placement (default htbp; H = exactly here)
  --document           write a complete document that compiles on its own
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
from data import column_comma, is_numeric, escape, format, read, number  # noqa: E402

TYPES = ("bars", "bars-h", "stacked", "lines", "scatter", "area", "pie")
COLORS = ["mtxPrimary", "mtxAccent!70", "mtxSeries3", "mtxSeries4", "mtxSeries5", "mtxSeries6"]


def list_tex(names: list[str]) -> str:
    """Comma list for pgfplots keys; braces protect commas inside a name."""
    return ",".join("{" + escape(n) + "}" for n in names)


def pie(categories: list[str], values: list[float], args) -> list[str]:
    total = math.fsum(values)
    r = 2.2
    out = [r"\begin{tikzpicture}[font=\small]"]
    angle = 90.0  # start at twelve o'clock, go clockwise
    for i, (cat, v) in enumerate(zip(categories, values)):
        color = COLORS[i % len(COLORS)]
        if i >= len(COLORS):
            color = COLORS[i % len(COLORS)].split("!")[0] + "!55"
        step = 360.0 * v / total
        end = angle - step
        out.append(rf"  \fill[{color}, draw=white, line width=1pt] (0,0) -- ({angle:.3f}:{r}) "
                   rf"arc[start angle={angle:.3f}, end angle={end:.3f}, radius={r}] -- cycle;")
        pct = 100.0 * v / total
        if pct >= 7:
            mean = (angle + end) / 2
            text = "white" if i % len(COLORS) in (0, 4, 5) else "mtxText"
            out.append(rf"  \node[text={text}, font=\footnotesize\bfseries] at ({mean:.3f}:{r * (0.62 if pct >= 12 else 0.76):.2f}) "
                       rf"{{\pgfmathprintnumber[fixed, precision=1]{{{pct:.4f}}}\,\%}};")
        angle = end
    # Legend on the right: colour square, name and value
    y0 = 0.32 * (len(categories) - 1)
    for i, (cat, v) in enumerate(zip(categories, values)):
        color = COLORS[i % len(COLORS)] if i < len(COLORS) else COLORS[i % len(COLORS)].split("!")[0] + "!55"
        y = y0 - 0.64 * i
        out.append(rf"  \fill[{color}] ({r + 0.8},{y - 0.13:.2f}) rectangle ++(0.26,0.26);")
        value = rf"\pgfmathprintnumber{{{format(v)}}}"
        out.append(rf"  \node[anchor=west, text=mtxText] at ({r + 1.15},{y:.2f}) "
                   rf"{{{escape(cat)} \textcolor{{mtxGray}}{{({value})}}}};")
    if args.title:
        out.append(rf"  \node[font=\small\bfseries, text=mtxText] at (0,{r + 0.5}) {{{escape(args.title)}}};")
    out.append(r"\end{tikzpicture}")
    return out


def axes(header_row, rows, ix, iys, commas, args) -> list[str]:
    type = args.type
    xs_text = [f[ix] for f in rows]
    x_numeric = is_numeric(xs_text) and type not in ("bars", "bars-h", "stacked")
    if type == "scatter" and not x_numeric:
        raise ValueError("un gráfico de dispersión necesita una columna x numérica")
    comma_x = column_comma(xs_text)
    xs = [number(t, comma_x) for t in xs_text] if x_numeric else list(range(1, len(rows) + 1))
    n_series = len(iys)

    options = [f"mtx/{type}", f"width={args.width}", f"height={args.height}"]
    if args.title:
        options.append("title={" + escape(args.title) + "}")
    if args.xlabel:
        options.append("xlabel={" + escape(args.xlabel) + "}")
    if args.ylabel:
        options.append("ylabel={" + escape(args.ylabel) + "}")
    horizontal = type == "bars-h"
    if not x_numeric:
        axis = "y" if horizontal else "x"
        options.append(f"{axis}tick={{1,...,{len(rows)}}}")
        options.append(f"{axis}ticklabels={{{list_tex(xs_text)}}}")
        long = max((len(t) for t in xs_text), default=0)
        if not horizontal and (len(rows) > 8 or long * len(rows) > 70):
            options.append("x tick label style={rotate=40, anchor=north east, inner sep=1pt}")
    elif all(float(x).is_integer() for x in xs if x is not None):
        # Years and other integer x values: no thousands separator
        options.append("x tick label style={/pgf/number format/1000 sep={}}")
        if len(rows) <= 12:
            options.append("xtick=data")
    if type in ("bars", "bars-h"):
        group = n_series
        width = min(0.7 / group, 0.45)
        options.append(f"bar width={width:.3f}")
    elif type == "stacked":
        options.append("bar width=0.55")
    if args.labels:
        options.append("nodes near coords")
        if type == "stacked":
            options.append("every node near coord/.append style={font=\\tiny, text=white, anchor=center}")
    if n_series < 2 or args.no_legend:
        options.append("legend style={draw=none}")

    out = [r"\begin{tikzpicture}", r"  \begin{axis}[", "    " + ",\n    ".join(options), "  ]"]
    for k, iy in enumerate(iys):
        points = []
        for r, f in enumerate(rows):
            v = number(f[iy], commas[iy])
            if v is None or xs[r] is None:
                continue
            x = format(xs[r])
            points.append(f"({format(v)},{x})" if horizontal else f"({x},{format(v)})")
        closing = r" \closedcycle" if type == "area" else ""
        out.append("    \\addplot coordinates {" + " ".join(points) + "}" + closing + ";")
    if n_series >= 2 and not args.no_legend:
        out.append(r"    \legend{" + list_tex([header_row[i] for i in iys]) + "}")
    out += [r"  \end{axis}", r"\end{tikzpicture}"]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Crea un gráfico pgfplots a partir de CSV, Excel o JSON.")
    ap.add_argument("data", help="archivo .csv, .tsv, .xlsx o .json ('-' para stdin)")
    ap.add_argument("--type", choices=TYPES, default="bars")
    ap.add_argument("--sheet")
    ap.add_argument("--x")
    ap.add_argument("--y")
    ap.add_argument("--title")
    ap.add_argument("--xlabel")
    ap.add_argument("--ylabel")
    ap.add_argument("--width", default=r"0.85\linewidth")
    ap.add_argument("--height", default=r"0.5\linewidth")
    ap.add_argument("--labels", action="store_true")
    ap.add_argument("--no-legend", action="store_true")
    ap.add_argument("--caption")
    ap.add_argument("--label")
    ap.add_argument("--position", default="htbp", help="colocación del flotante (htbp, H...)")
    ap.add_argument("--document", action="store_true")
    ap.add_argument("--language", default="es", help="idioma del documento con --document")
    ap.add_argument("-o", "--output")
    args = ap.parse_args(argv)

    try:
        header_row, rows = read(args.data, args.sheet)
    except (OSError, ValueError, KeyError) as e:
        print(f"No puedo leer {args.data}: {e}", file=sys.stderr)
        return 2
    if not header_row or not rows:
        print("El archivo no tiene datos.", file=sys.stderr)
        return 2

    def index(name: str) -> int:
        if name not in header_row:
            raise KeyError(f"la columna «{name}» no existe. Hay: {', '.join(header_row)}")
        return header_row.index(name)

    try:
        ix = index(args.x) if args.x else 0
        columns = [[f[i] for f in rows] for i in range(len(header_row))]
        commas = [column_comma(c) for c in columns]
        if args.y:
            iys = [index(c.strip()) for c in args.y.split(",")]
            bad = [header_row[i] for i in iys if not is_numeric(columns[i])]
            if bad:
                raise ValueError(f"estas columnas no son numéricas: {', '.join(bad)}")
        else:
            iys = [i for i in range(len(header_row)) if i != ix and is_numeric(columns[i])]
        if not iys:
            raise ValueError("no hay ninguna columna numérica para dibujar")
        if args.type == "pie":
            values = [number(f[iys[0]], commas[iys[0]]) or 0.0 for f in rows]
            if any(v < 0 for v in values) or math.fsum(values) <= 0:
                raise ValueError("un gráfico de tarta necesita valores positivos")
            body = pie([f[ix] for f in rows], values, args)
        else:
            body = axes(header_row, rows, ix, iys, commas, args)
    except (KeyError, ValueError) as e:
        print(f"meowTeX: {e.args[0]}", file=sys.stderr)
        return 2

    out = [f"% Generated by scripts/chart.py from {Path(args.data).name}"]
    if args.caption or args.label:
        out += [rf"\begin{{figure}}[{args.position}]", r"  \centering"]
        out += ["  " + l for l in body]
        if args.caption:
            out.append(r"  \caption{" + escape(args.caption) + "}")
        if args.label:
            out.append(r"  \label{" + args.label + "}")
        out.append(r"\end{figure}")
    else:
        out += [r"\begin{center}"] + body + [r"\end{center}"]
    if args.document:
        out = ([rf"\documentclass[11pt]{{article}}", rf"\usepackage[language={args.language}]{{meowtex}}",
                r"\usepackage{meowtex-charts}", r"\pagestyle{empty}", r"\begin{document}"]
               + out + [r"\end{document}"])

    text = "\n".join(out) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
