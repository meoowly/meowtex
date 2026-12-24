#!/usr/bin/env python3
"""meowTeX · CSV, Excel or JSON data -> pgfplots chart in the meowTeX style.

  scripts/chart.py sales.csv --type bars --caption "Sales by quarter"
  scripts/chart.py series.xlsx --type lines --x Year --y Revenue,Costs
  scripts/chart.py share.csv --type donut -o share.tex
  scripts/chart.py grades.csv --type boxplot --ylabel Grade
  scripts/chart.py data.json --type scatter --document -o chart.tex

The first column (or --x) gives the categories or x values; every other
numeric column (or the ones listed in --y) is a series.

Types:
  bars        grouped vertical bars        bars-h     horizontal bars
  stacked     stacked bars                 combo      bars + lines (1st series = bars)
  lines       lines with markers           steps      step lines (rates, levels)
  area        stacked areas                scatter    scatter plot (numeric x)
  bubble      x, y and a size column       heatmap    table as a colour grid
  histogram   distribution of the values of each numeric column
  boxplot     median, quartiles and outliers of each numeric column
  pie         pie chart (one series)       donut      pie with a hole and the total
  radar       one axis per row, one polygon per series

Options:
  --x COL / --y A,B     columns for the x axis and for the series
  --error A,B           columns with the error of each series (error bars)
  --size COL            bubble size column (bubble; default: 3rd numeric)
  --bins N              histogram bins (default: Sturges' rule)
  --max N               outer value of the radar scale
  --center TEXT         text under the total in a donut
  --title TEXT          title above the plot
  --xlabel / --ylabel   axis labels
  --width / --height    size, e.g. 0.9\\linewidth or 8cm (default 0.85\\linewidth by
                        0.5\\linewidth; less with long bar or heat map names)
  --labels              print the value on every bar, point or cell
  --no-legend           no legend even with several series
  --caption TEXT        figure caption (wraps the chart in a figure)
  --label KEY           \\label of the figure
  --position SPEC       float placement (default htbp; H = exactly here)
  --document            write a complete document that compiles on its own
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
from preferences import get as preference  # noqa: E402

TYPES = ("bars", "bars-h", "stacked", "combo", "lines", "steps", "area", "scatter",
         "bubble", "heatmap", "histogram", "boxplot", "pie", "donut", "radar")
CATEGORICAL = ("bars", "bars-h", "stacked", "combo")
# Fills for slices and series drawn in TikZ; the palette sets every colour
COLORS = ["mtxPrimary", "mtxAccent!70", "mtxSeries3", "mtxSeries4", "mtxSeries5", "mtxSeries6"]
LINES = ["mtxPrimary", "mtxAccent", "mtxSeries3", "mtxSeries4", "mtxSeries5", "mtxSeries6"]
# Text colour that reads well on each fill (white or dark, set by the palette)
ON = ["mtxOnPrimary", "mtxOnAccent", "mtxOnSeries3", "mtxOnSeries4", "mtxOnSeries5", "mtxOnSeries6"]
FREQUENCY = {"es": "Frecuencia", "en": "Frequency", "pt": "Frequência", "fr": "Fréquence",
             "de": "Häufigkeit", "it": "Frequenza", "ca": "Freqüència"}


def list_tex(names: list[str]) -> str:
    """Comma list for pgfplots keys; braces protect commas inside a name."""
    return ",".join("{" + escape(n) + "}" for n in names)


def is_round(x: float) -> bool:
    """True for 1, 2, 2.5 or 5 times a power of ten (good steps for a scale)."""
    if x <= 0:
        return False
    m = x / 10 ** math.floor(math.log10(x) + 1e-12)
    return any(abs(m - k) < 1e-9 for k in (1, 2, 2.5, 5, 10))


def nice(x: float, up: bool = True) -> float:
    """Round x to 1, 2, 2.5 or 5 times a power of ten (upwards by default)."""
    if x <= 0:
        return 1.0
    p = 10 ** math.floor(math.log10(x))
    for m in (1, 2, 2.5, 5, 10):
        if (m * p >= x - 1e-12) if up else (m * p >= x * 0.75):
            return m * p
    return 10 * p


def fill_color(i: int) -> str:
    color = COLORS[i % len(COLORS)]
    return color if i < len(COLORS) else color.split("!")[0] + "!55"


def pie(categories: list[str], values: list[float], args, hole: float = 0.0) -> list[str]:
    """Pie chart, or a donut when hole > 0 (inner radius as a fraction)."""
    total = math.fsum(values)
    r = 2.2
    ri = r * hole
    out = [r"\begin{tikzpicture}[font=\small]"]
    angle = 90.0  # start at twelve o'clock, go clockwise
    for i, v in enumerate(values):
        color = fill_color(i)
        end = angle - 360.0 * v / total
        if hole:
            out.append(rf"  \fill[{color}, draw=white, line width=1pt] ({angle:.3f}:{r}) "
                       rf"arc[start angle={angle:.3f}, end angle={end:.3f}, radius={r}] -- ({end:.3f}:{ri:.2f}) "
                       rf"arc[start angle={end:.3f}, end angle={angle:.3f}, radius={ri:.2f}] -- cycle;")
        else:
            out.append(rf"  \fill[{color}, draw=white, line width=1pt] (0,0) -- ({angle:.3f}:{r}) "
                       rf"arc[start angle={angle:.3f}, end angle={end:.3f}, radius={r}] -- cycle;")
        pct = 100.0 * v / total
        if pct >= 7:
            mean = (angle + end) / 2
            dist = (r + ri) / 2 if hole else r * (0.62 if pct >= 12 else 0.76)
            text = ON[i % len(ON)] if i < len(COLORS) else "mtxText"
            out.append(rf"  \node[text={text}, font=\footnotesize\bfseries] at ({mean:.3f}:{dist:.2f}) "
                       rf"{{\pgfmathprintnumber[fixed, precision=1]{{{pct:.4f}}}\,\%}};")
        angle = end
    if hole:
        center = escape(args.center) if args.center else "Total"
        out.append(rf"  \node[align=center, text=mtxText] at (0,0) {{{{\Large\bfseries "
                   rf"\pgfmathprintnumber{{{format(total)}}}}}\\[1pt]{{\footnotesize\color{{mtxGray}}{center}}}}};")
    # Legend on the right: colour square, name and value
    y0 = 0.32 * (len(categories) - 1)
    for i, (cat, v) in enumerate(zip(categories, values)):
        y = y0 - 0.64 * i
        out.append(rf"  \fill[{fill_color(i)}] ({r + 0.8},{y - 0.13:.2f}) rectangle ++(0.26,0.26);")
        value = rf"\pgfmathprintnumber{{{format(v)}}}"
        out.append(rf"  \node[anchor=west, text=mtxText] at ({r + 1.15},{y:.2f}) "
                   rf"{{{escape(cat)} \textcolor{{mtxGray}}{{({value})}}}};")
    if args.title:
        out.append(rf"  \node[font=\small\bfseries, text=mtxText] at (0,{r + 0.5}) {{{escape(args.title)}}};")
    out.append(r"\end{tikzpicture}")
    return out


def radar(categories: list[str], names: list[str], series: list[list[float]], args) -> list[str]:
    """Radar (spider) chart: one spoke per category, one polygon per series."""
    n = len(categories)
    if n < 3:
        raise ValueError("a radar chart needs at least 3 rows (axes)")
    top = max(max(s) for s in series)
    vmax = args.max or nice(top)
    if vmax <= 0:
        raise ValueError("a radar chart needs positive values")
    R = 2.3
    # Rings at round steps: 5 rings for a 0-5 scale (not 1.25, 2.5...), else 4 or 5
    levels = next((n for n in (4, 5, 3, 6, 2) if is_round(vmax / n)), 4)
    angles = [90 - 360.0 * k / n for k in range(n)]
    out = [r"\begin{tikzpicture}[font=\small]"]
    for lv in range(1, levels + 1):
        rr = R * lv / levels
        ring = " -- ".join(f"({a:.2f}:{rr:.3f})" for a in angles)
        out.append(rf"  \draw[mtxRule, line width=0.4pt] {ring} -- cycle;")
    for a, cat in zip(angles, categories):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        anchor = "west" if c > 0.3 else "east" if c < -0.3 else "south" if s > 0 else "north"
        out.append(rf"  \draw[mtxRule, line width=0.4pt] (0,0) -- ({a:.2f}:{R});")
        out.append(rf"  \node[anchor={anchor}, text=mtxText, inner sep=3pt] at ({a:.2f}:{R}) {{{escape(cat)}}};")
    for k, values in enumerate(series):
        color = LINES[k % len(LINES)]
        pts = [f"({a:.2f}:{R * min(max(v, 0), vmax) / vmax:.3f})" for a, v in zip(angles, values)]
        out.append(rf"  \draw[{color}, line width=1.3pt, line join=round, fill={color}, fill opacity=0.14] "
                   + " -- ".join(pts) + " -- cycle;")
        for p in pts:
            out.append(rf"  \fill[{color}] {p} circle (1.7pt);")
    # Scale numbers between the first two spokes, over the polygons on a light patch,
    # just inside each ring so the outer one stays clear of the top label
    mid = 90 - 180.0 / n
    edge = math.cos(math.pi / n)   # the ring's edge, halfway between two spokes
    for lv in range(1, levels + 1):
        out.append(rf"  \node[font=\tiny, text=mtxGray, fill=white, fill opacity=0.75, text opacity=1, "
                   rf"inner sep=0.6pt, anchor=north] at ({mid:.2f}:{edge * R * lv / levels:.3f}) "
                   rf"{{\pgfmathprintnumber{{{format(vmax * lv / levels)}}}}};")
    if len(series) > 1 and not args.no_legend:
        items = r"\quad ".join(rf"\textcolor{{{LINES[k % len(LINES)]}}}{{\rule{{7pt}}{{7pt}}}}~{escape(nm)}"
                               for k, nm in enumerate(names))
        out.append(rf"  \node[anchor=north, text=mtxText] at (0,{-R - 0.55}) {{{items}}};")
    if args.title:
        out.append(rf"  \node[font=\small\bfseries, text=mtxText] at (0,{R + 0.75}) {{{escape(args.title)}}};")
    out.append(r"\end{tikzpicture}")
    return out


def label_em(names: list[str]) -> float:
    """Rough width in em of the widest tick label (Latin Modern, about 0.5 em a character)."""
    return 0.5 * max((len(n) for n in names), default=0) + 0.8


def common_options(args, side: float = 0.0) -> list[str]:
    """Axis options. side = em taken on the left and right by tick labels or a colour bar
    that pgfplots does not count in width= (it assumes short numbers): with it, the axis
    itself is sized ('scale only axis') so that the whole chart stays inside the margin."""
    width = args.width or r"0.85\linewidth"
    height = args.height or r"0.5\linewidth"
    if side and not args.width:
        extra = 2.2 if args.ylabel else 0.0
        width = rf"0.9\linewidth-{side + extra:.1f}em"
        height = rf"{height}-3em"
        options = [f"mtx/{args.type}", "scale only axis", f"width={width}", f"height={height}"]
    else:
        options = [f"mtx/{args.type}", f"width={width}", f"height={height}"]
    if args.title:
        options.append("title={" + escape(args.title) + "}")
    if args.xlabel:
        options.append("xlabel={" + escape(args.xlabel) + "}")
    if args.ylabel:
        options.append("ylabel={" + escape(args.ylabel) + "}")
    return options


def wrap(options: list[str], body: list[str]) -> list[str]:
    return ([r"\begin{tikzpicture}", r"  \begin{axis}[", "    " + ",\n    ".join(options), "  ]"]
            + body + [r"  \end{axis}", r"\end{tikzpicture}"])


def histogram(header_row, columns, iys, commas, args) -> list[str]:
    data = [[v for t in columns[i] if (v := number(t, commas[i])) is not None] for i in iys]
    values = [v for s in data for v in s]
    if len(values) < 2:
        raise ValueError("a histogram needs at least two values")
    lo, hi = min(values), max(values)
    bins = args.bins or max(5, min(20, math.ceil(math.log2(len(max(data, key=len))) + 1)))
    width = nice((hi - lo) / bins if hi > lo else 1.0)
    start = math.floor(lo / width + 1e-9) * width
    nb = max(1, math.ceil((hi - start) / width - 1e-9))  # the last bin is closed
    edges = [start + k * width for k in range(nb + 1)]
    options = common_options(args)
    if not args.ylabel:
        options.append("ylabel={" + FREQUENCY.get(args.language.split("-")[0], FREQUENCY["en"]) + "}")
    if nb <= 12:
        options.append("xtick=data")
    options.append("x tick label style={/pgf/number format/1000 sep={}}")
    if args.labels:
        options.append("nodes near coords")
    several = len(data) > 1
    body = []
    for s in data:
        counts = [0] * nb
        for v in s:
            counts[min(int((v - start) / width + 1e-9), nb - 1)] += 1
        pts = [f"({format(round(e, 10))},{c})" for e, c in zip(edges, counts + [counts[-1]])]
        body.append("    \\addplot coordinates {" + " ".join(pts) + "};")
    if several and not args.no_legend:
        body.append(r"    \legend{" + list_tex([header_row[i] for i in iys]) + "}")
    else:
        options.append("legend style={draw=none}")
    return wrap(options, body)


def quantile(sorted_values: list[float], p: float) -> float:
    pos = (len(sorted_values) - 1) * p
    lo = math.floor(pos)
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def boxplot(header_row, columns, iys, commas, args) -> list[str]:
    options = common_options(args)
    names = [header_row[i] for i in iys]
    options.append(f"xtick={{1,...,{len(iys)}}}")
    options.append(f"xticklabels={{{list_tex(names)}}}")
    body = []
    for k, i in enumerate(iys):
        s = sorted(v for t in columns[i] if (v := number(t, commas[i])) is not None)
        if not s:
            raise ValueError(f"column '{header_row[i]}' has no values")
        q1, med, q3 = quantile(s, 0.25), quantile(s, 0.5), quantile(s, 0.75)
        iqr = q3 - q1
        inside = [v for v in s if q1 - 1.5 * iqr <= v <= q3 + 1.5 * iqr]
        outliers = [v for v in s if v not in inside]
        prepared = (f"draw position={k + 1}, lower whisker={format(min(inside))}, "
                    f"lower quartile={format(round(q1, 10))}, median={format(round(med, 10))}, "
                    f"upper quartile={format(round(q3, 10))}, upper whisker={format(max(inside))}")
        color = LINES[k % len(LINES)]
        data = r" ".join(format(v) + r"\\" for v in outliers)
        body.append(f"    \\addplot[mtx/box={color}, boxplot prepared={{{prepared}}}]")
        body.append(f"      table[row sep=\\\\, y index=0] {{{data}}};" if outliers else "      coordinates {};")
    return wrap(options, body)


def heatmap(header_row, rows, ix, iys, commas, args) -> list[str]:
    ylabels = [f[ix] for f in rows]
    xlabels = [header_row[i] for i in iys]
    cells = [[number(f[i], commas[i]) for i in iys] for f in rows]
    values = [v for row in cells for v in row if v is not None]
    if not values:
        raise ValueError("there are no values for the heat map")
    lo, hi = min(values), max(values)
    options = common_options(args, label_em(ylabels) + 3.5)  # 3.5 em: colour bar and its numbers
    options += [f"xtick={{0,...,{len(xlabels) - 1}}}", f"xticklabels={{{list_tex(xlabels)}}}",
                f"ytick={{0,...,{len(ylabels) - 1}}}", f"yticklabels={{{list_tex(ylabels)}}}",
                f"point meta min={format(lo)}", f"point meta max={format(hi)}", "legend style={draw=none}"]
    # Column names wider than their cell (axis about 38 em minus the row names) are rotated
    cell = (38 - label_em(ylabels) - 3.5) / len(xlabels) if not args.width else 60 / len(xlabels)
    if 0.55 * max(len(t) for t in xlabels) + 0.6 > 0.85 * cell:
        options.append("x tick label style={rotate=40, anchor=north east, inner sep=1pt}")
    table = ["x y v"]
    for r, row in enumerate(cells):
        for c, v in enumerate(row):
            table.append(f"{c} {r} {format(v) if v is not None else 'nan'}")
    body = [f"    \\addplot[matrix plot*, mesh/cols={len(xlabels)}, point meta=explicit] table[meta=v] {{",
            *("      " + t for t in table), "    };"]
    if args.labels or len(values) <= 150:
        span = (hi - lo) or 1.0
        for r, row in enumerate(cells):
            for c, v in enumerate(row):
                if v is None:
                    continue
                text = "white" if (v - lo) / span > 0.55 else "mtxText"
                body.append(rf"    \node[font=\scriptsize, text={text}] at (axis cs:{c},{r}) {{\pgfmathprintnumber{{{format(v)}}}}};")
    return wrap(options, body)


def place_labels(points, sizes) -> list[str]:
    """Node options that put each bubble's name where it overlaps no other bubble or name.

    Works in em on the default axis (about 34 x 19 em, the 0.12 margins included): the
    real size is only known to TeX, but the estimate is enough to keep names apart.
    Tries inside the bubble (when the name fits), then right, left, above and below,
    and keeps the place with the least overlap."""
    W, H, PT = 34.0, 19.0, 0.1  # axis width and height in em; 1 pt = 0.1 em at 10 pt
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    xr = (max(xs) - min(xs)) or 1.0
    yr = (max(ys) - min(ys)) or 1.0
    ex, ey = W / (xr * 1.24), H / (yr * 1.24)
    centres = [((x - min(xs) + 0.12 * xr) * ex, (y - min(ys) + 0.12 * yr) * ey) for x, y in zip(xs, ys)]
    radii = [s * PT for s in sizes]

    def overlap(a, b):
        w = min(a[2], b[2]) - max(a[0], b[0])
        h = min(a[3], b[3]) - max(a[1], b[1])
        return w * h if w > 0 and h > 0 else 0.0

    taken = [(cx - r, cy - r, cx + r, cy + r) for (cx, cy), r in zip(centres, radii)]
    placed, result = [], []
    for k, ((cx, cy), r, p) in enumerate(zip(centres, radii, points)):
        w, h = 0.45 * len(p[3]) + 0.8, 1.1  # with a little padding around the text
        gap = r + 0.15
        options = [("", 0.0, 0.0)] if w <= 1.9 * r else []
        options += [(f", anchor=west, xshift={gap / PT:.1f}pt", gap + w / 2 - 0.4, 0.0),
                    (f", anchor=east, xshift=-{gap / PT:.1f}pt", -gap - w / 2 + 0.4, 0.0),
                    (f", anchor=south, yshift={gap / PT:.1f}pt", 0.0, gap + h / 2),
                    (f", anchor=north, yshift=-{gap / PT:.1f}pt", 0.0, -gap - h / 2)]
        best = None
        for opt, dx, dy in options:
            box = (cx + dx - w / 2, cy + dy - h / 2, cx + dx + w / 2, cy + dy + h / 2)
            cost = sum(overlap(box, t) for j, t in enumerate(taken) if j != k or opt)
            cost += sum(overlap(box, q) for q in placed)
            # outside the axis box counts as overlap too (names spill over the margin)
            cost += 4 * (max(0.0, -box[0]) * h + max(0.0, box[2] - W) * h + max(0.0, box[3] - H) * w
                         + max(0.0, -box[1]) * w)
            cost -= 0.0 if opt else 1e-9  # inside wins ties
            if best is None or cost < best[0] - 1e-9:
                best = (cost, opt, box)
        placed.append(best[2])
        result.append(best[1])
    return result


def bubble(header_row, rows, columns, ix, commas, args) -> list[str]:
    def index(name):
        return header_row.index(name)
    numeric = [i for i in range(len(header_row)) if is_numeric(columns[i])]
    names = next((i for i in range(len(header_row)) if i not in numeric), None)
    xcol = index(args.x) if args.x and index(args.x) in numeric else next(iter(numeric), None)
    rest = [i for i in numeric if i not in (xcol, names)]
    ycol = index(args.y.split(",")[0].strip()) if args.y else (rest[0] if rest else None)
    scol = index(args.size) if args.size else next((i for i in rest if i != ycol), None)
    if None in (xcol, ycol, scol):
        raise ValueError("a bubble chart needs three numeric columns: x, y and size (--size)")
    options = common_options(args)
    if not args.xlabel:
        options.append("xlabel={" + escape(header_row[xcol]) + "}")
    if not args.ylabel:
        options.append("ylabel={" + escape(header_row[ycol]) + "}")
    options.append("legend style={draw=none}")
    points = []
    for f in rows:
        x, y, s = (number(f[i], commas[i]) for i in (xcol, ycol, scol))
        if None not in (x, y, s):
            points.append((x, y, s, f[names] if names is not None else ""))
    smax = max(abs(p[2]) for p in points) or 1.0
    sizes = [3 + 12 * math.sqrt(abs(s) / smax) for _, _, s, _ in points]
    body = []
    for (x, y, _, _), size in zip(points, sizes):
        body.append(rf"    \addplot[only marks, mark=*, mark size={size:.1f}pt, draw=mtxPrimary, "
                    rf"fill=mtxPrimary, fill opacity=0.4, forget plot] coordinates {{({format(x)},{format(y)})}};")
    for (x, y, _, name), place in zip(points, place_labels(points, sizes)):
        if name:
            body.append(rf"    \node[font=\scriptsize, text=mtxText{place}] at (axis cs:{format(x)},{format(y)}) {{{escape(name)}}};")
    return wrap(options, body)


def axes(header_row, rows, ix, iys, errors, commas, args) -> list[str]:
    type = args.type
    xs_text = [f[ix] for f in rows]
    x_numeric = is_numeric(xs_text) and type not in CATEGORICAL
    if type == "scatter" and not x_numeric:
        raise ValueError("a scatter chart needs a numeric x column")
    comma_x = column_comma(xs_text)
    xs = [number(t, comma_x) for t in xs_text] if x_numeric else list(range(1, len(rows) + 1))
    n_series = len(iys)

    horizontal = type == "bars-h"
    options = common_options(args, label_em(xs_text) if horizontal and not x_numeric else 0.0)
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
        width = min(0.7 / n_series, 0.45)
        options.append(f"bar width={width:.3f}")
    elif type == "stacked":
        options.append("bar width=0.55")
    if type in ("bars", "bars-h", "stacked", "combo") and not x_numeric:
        # Half a category at each end: a relative margin cuts the outer bars
        # when there are few categories.
        options.append(f"enlarge {'y' if horizontal else 'x'} limits={{abs=0.5}}")
    if args.labels:
        options.append("nodes near coords")
        if type in ("bars", "bars-h"):  # room for the number after the longest bar
            options.append(f"enlarge {'x' if horizontal else 'y'} limits={{upper, value=0.12}}")
        if type == "stacked":
            options.append("every node near coord/.append style={font=\\tiny, anchor=center}")
    if n_series < 2 or args.no_legend:
        options.append("legend style={draw=none}")
    if n_series == 1 and not args.ylabel and not horizontal:
        options.append("ylabel={" + escape(header_row[iys[0]]) + "}")

    body = []
    for k, iy in enumerate(iys):
        ie = errors[k] if k < len(errors) else None
        points = []
        for r, f in enumerate(rows):
            v = number(f[iy], commas[iy])
            if v is None or xs[r] is None:
                continue
            x = format(xs[r])
            point = f"({format(v)},{x})" if horizontal else f"({x},{format(v)})"
            if ie is not None:
                e = number(f[ie], commas[ie]) or 0.0
                point += f" +- ({format(abs(e))},0)" if horizontal else f" +- (0,{format(abs(e))})"
            points.append(point)
        plot = "\\addplot+"
        extra = []
        if type == "combo":
            if k == 0:
                plot, extra = "\\addplot", ["mtx/bar", "bar width=0.5"]
            else:
                extra = ["solid"]
        if ie is not None:
            extra.append("error bars/.cd, x dir=both, x explicit" if horizontal else "mtx/errors")
        if type == "stacked" and args.labels:
            extra.append(f"every node near coord/.append style={{text={ON[k % len(ON)]}}}")
        if not extra:
            plot = "\\addplot"
        opts = "[" + ", ".join(extra) + "]" if extra else ""
        closing = r" \closedcycle" if type == "area" else ""
        body.append(f"    {plot}{opts} coordinates {{" + " ".join(points) + "}" + closing + ";")
    if n_series >= 2 and not args.no_legend:
        body.append(r"    \legend{" + list_tex([header_row[i] for i in iys]) + "}")
    return wrap(options, body)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Creates a pgfplots chart from CSV, Excel or JSON.")
    ap.add_argument("data", help=".csv, .tsv, .xlsx or .json file ('-' for stdin)")
    ap.add_argument("--type", choices=TYPES, default="bars")
    ap.add_argument("--sheet")
    ap.add_argument("--x")
    ap.add_argument("--y")
    ap.add_argument("--error", help="columns with the error of each series (error bars)")
    ap.add_argument("--size", help="column with the bubble size")
    ap.add_argument("--bins", type=int, help="number of histogram bins")
    ap.add_argument("--max", type=float, help="outer value of the radar scale")
    ap.add_argument("--center", help="text below the total of the donut chart")
    ap.add_argument("--title")
    ap.add_argument("--xlabel")
    ap.add_argument("--ylabel")
    ap.add_argument("--width", help=r"chart width (default 0.85\linewidth, less for long labels)")
    ap.add_argument("--height", help=r"chart height (default 0.5\linewidth)")
    ap.add_argument("--labels", action="store_true")
    ap.add_argument("--no-legend", action="store_true")
    ap.add_argument("--caption")
    ap.add_argument("--label")
    ap.add_argument("--position", default="htbp", help="float placement (htbp, H...)")
    ap.add_argument("--document", action="store_true")
    ap.add_argument("--language", default=None, help="document language with --document")
    ap.add_argument("-o", "--output")
    args = ap.parse_args(argv)
    if args.language is None:  # saved preference (scripts/preferences.py)
        args.language = preference("language") or "en"

    try:
        header_row, rows = read(args.data, args.sheet)
    except (OSError, ValueError, KeyError) as e:
        print(f"cannot read {args.data}: {e}", file=sys.stderr)
        return 2
    if not header_row or not rows:
        print("the file has no data.", file=sys.stderr)
        return 2

    def index(name: str) -> int:
        if name not in header_row:
            raise KeyError(f"column '{name}' does not exist. Columns: {', '.join(header_row)}")
        return header_row.index(name)

    try:
        ix = index(args.x) if args.x else 0
        columns = [[f[i] for f in rows] for i in range(len(header_row))]
        commas = [column_comma(c) for c in columns]
        errors = [index(c.strip()) for c in args.error.split(",")] if args.error else []
        if args.size:
            index(args.size)
        # Histograms and box plots use every numeric column, the first one too
        whole = args.type in ("histogram", "boxplot") and not args.x
        if args.y:
            iys = [index(c.strip()) for c in args.y.split(",")]
            bad = [header_row[i] for i in iys if not is_numeric(columns[i])]
            if bad:
                raise ValueError(f"these columns are not numeric: {', '.join(bad)}")
        else:
            iys = [i for i in range(len(header_row))
                   if (whole or i != ix) and i not in errors and is_numeric(columns[i])]
        if not iys:
            raise ValueError("there is no numeric column to plot")
        if args.type in ("pie", "donut"):
            values = [number(f[iys[0]], commas[iys[0]]) or 0.0 for f in rows]
            if any(v < 0 for v in values) or math.fsum(values) <= 0:
                raise ValueError("a pie chart needs positive values")
            body = pie([f[ix] for f in rows], values, args, hole=0.55 if args.type == "donut" else 0.0)
        elif args.type == "radar":
            series = [[number(f[i], commas[i]) or 0.0 for f in rows] for i in iys]
            body = radar([f[ix] for f in rows], [header_row[i] for i in iys], series, args)
        elif args.type == "histogram":
            body = histogram(header_row, columns, iys, commas, args)
        elif args.type == "boxplot":
            body = boxplot(header_row, columns, iys, commas, args)
        elif args.type == "heatmap":
            body = heatmap(header_row, rows, ix, iys, commas, args)
        elif args.type == "bubble":
            body = bubble(header_row, rows, columns, ix, commas, args)
        else:
            body = axes(header_row, rows, ix, iys, errors, commas, args)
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
