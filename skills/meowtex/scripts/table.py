#!/usr/bin/env python3
"""meowTeX · CSV, Excel or JSON data -> booktabs table in LaTeX.

  scripts/table.py sales.csv --caption "Sales by region" --label tab:sales
  scripts/table.py data.xlsx --sheet Summary --columns Region,Total --total
  scripts/table.py results.json --decimals 2 --long > table.tex

Numeric columns become siunitx S columns aligned on the decimal marker (which
then follows the document language); text columns are left-aligned, or X
columns of tabularx when they hold long text. Numbers may be written as
1,234.5 or 1.234,5, with %, currency symbols or spaces.

Options:
  --sheet NAME|N        sheet of an .xlsx file (default: first)
  --columns A,B       keep only these columns, in this order
  --decimals N        round numeric columns to N decimals
  --total              add a total row (sums of numeric columns)
  --caption TEXT       caption (escaped unless --caption-latex)
  --label KEY       \\label
  --position SPEC      float placement (default htbp; H = exactly here)
  --long              longtable (spans pages) instead of a floating table
  --width              force tabularx at full width
  --language LANG        language of the "Total" row and, with --document,
                       of the document (default es)
  --document          write a complete document that compiles on its own
  -o FILE              write to FILE instead of stdout
  --info               describe the data instead (rows, column kinds and
                       ranges, first rows) as one line of JSON; cheap to
                       read even for files with thousands of rows

The output needs \\usepackage{meowtex} (booktabs, siunitx and tabularx are
loaded there) and, for --long, \\usepackage{longtable}.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import summary, column_comma, is_numeric, escape, format, read, number  # noqa: E402
from preferences import get as preference  # noqa: E402

TOTAL = {"es": "Total", "en": "Total", "pt": "Total", "fr": "Total", "de": "Summe",
         "it": "Totale", "ca": "Total", "gl": "Total"}


def format_s(values: list[float], decimals: int | None) -> str:
    """siunitx table-format for a column: [-]I.D"""
    integers = max((len(str(int(abs(v)))) for v in values), default=1)
    if decimals is not None:
        dec = decimals
    else:
        dec = 0
        for v in values:
            s = format(v)
            if "." in s and "e" not in s:
                dec = max(dec, len(s.split(".")[1]))
    signo = "-" if any(v < 0 for v in values) else ""
    return f"{signo}{integers}.{dec}" if dec else f"{signo}{integers}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Turns CSV, Excel or JSON into a booktabs table.")
    ap.add_argument("data", help=".csv, .tsv, .xlsx or .json file ('-' for stdin)")
    ap.add_argument("--sheet")
    ap.add_argument("--columns")
    ap.add_argument("--decimals", type=int)
    ap.add_argument("--total", action="store_true")
    ap.add_argument("--caption")
    ap.add_argument("--caption-latex", action="store_true", help="the caption is already LaTeX: do not escape it")
    ap.add_argument("--label")
    ap.add_argument("--position", default="htbp", help="float placement (htbp, H...)")
    ap.add_argument("--long", action="store_true")
    ap.add_argument("--width", action="store_true")
    ap.add_argument("--language", default=None)
    ap.add_argument("--document", action="store_true")
    ap.add_argument("-o", "--output")
    ap.add_argument("--info", action="store_true", help="describe the data (JSON) instead of writing a table")
    args = ap.parse_args(argv)
    if args.language is None:  # saved preference (scripts/preferences.py)
        args.language = preference("language") or "en"

    try:
        names, rows = read(args.data, args.sheet)
    except (OSError, ValueError, KeyError) as e:
        print(f"cannot read {args.data}: {e}", file=sys.stderr)
        return 2
    if not names:
        print("the file has no data.", file=sys.stderr)
        return 2
    if args.info:
        print(json.dumps(summary(names, rows), ensure_ascii=False))
        return 0
    if args.columns:
        requested = [c.strip() for c in args.columns.split(",")]
        missing = [c for c in requested if c not in names]
        if missing:
            print(f"columns that do not exist: {', '.join(missing)}. Columns: {', '.join(names)}", file=sys.stderr)
            return 2
        idx = [names.index(c) for c in requested]
        names = requested
        rows = [[f[i] for i in idx] for f in rows]

    n = len(names)
    columns = [[f[i] for f in rows] for i in range(n)]
    numeric = [is_numeric(c) for c in columns]
    commas = [column_comma(c) for c in columns]
    values = [[number(v, commas[i]) for v in columns[i]] if numeric[i] else [] for i in range(n)]
    long = any(not numeric[i] and max((len(v) for v in columns[i]), default=0) > 35 for i in range(n))
    tabularx = (args.width or long) and not args.long

    # Same number of decimals in the whole column, so siunitx aligns them
    # (integer columns such as counts or years stay integers)
    decs = [args.decimals for _ in range(n)]
    for i in range(n):
        if numeric[i] and all(float(v).is_integer() for v in values[i] if v is not None):
            decs[i] = 0
    for i in range(n):
        if numeric[i] and decs[i] is None:
            fmt = format_s([v for v in values[i] if v is not None], None)
            decs[i] = int(fmt.split(".")[1]) if "." in fmt else 0

    col_specs = []
    for i in range(n):
        if numeric[i]:
            filled = [v for v in values[i] if v is not None]
            if args.total:
                filled.append(math.fsum(filled))
            col_specs.append(f"S[table-format={format_s(filled, decs[i])}]")
        elif tabularx and max((len(v) for v in columns[i]), default=0) > 35:
            col_specs.append("X")
        else:
            col_specs.append("l")

    def cell(i: int, text: str, v: float | None) -> str:
        if numeric[i]:
            return format(v, decs[i]) if v is not None else "{--}"
        return escape(text)

    lines_body = []
    for r, f in enumerate(rows):
        lines_body.append(" & ".join(cell(i, f[i], values[i][r] if numeric[i] else None)
                                        for i in range(n)) + r" \\")
    header = " & ".join("{" + escape(c) + "}" if numeric[i] else escape(c)
                          for i, c in enumerate(names)) + r" \\"
    total = None
    if args.total:
        parts = []
        for i in range(n):
            if numeric[i]:
                parts.append(format(math.fsum(v for v in values[i] if v is not None), decs[i]))
            else:
                parts.append(r"\textbf{" + TOTAL.get(args.language.split("-")[0], "Total") + "}" if i == 0 else "")
        total = " & ".join(parts) + r" \\"

    caption = None
    if args.caption:
        caption = args.caption if args.caption_latex else escape(args.caption)
    label = rf"\label{{{args.label}}}" if args.label else ""
    spec = " ".join(col_specs)

    out: list[str] = [f"% Generated by scripts/table.py from {Path(args.data).name}"]
    if args.long:
        out.append(rf"\begin{{longtable}}{{{spec}}}")
        if caption:
            out.append(rf"  \caption{{{caption}}}{label} \\")
        out += [r"  \toprule", "  " + header, r"  \midrule", r"  \endfirsthead",
                r"  \toprule", "  " + header, r"  \midrule", r"  \endhead",
                r"  \bottomrule", r"  \endlastfoot"]
        out += ["  " + l for l in lines_body]
        if total:
            out += [r"  \midrule", "  " + total]
        out.append(r"\end{longtable}")
    else:
        environment = "tabularx" if tabularx else "tabular"
        width = r"{\linewidth}" if tabularx else ""
        out += [rf"\begin{{table}}[{args.position}]", r"  \centering"]
        if caption:
            out.append(rf"  \caption{{{caption}}}{label}")
        out += [rf"  \begin{{{environment}}}{width}{{{spec}}}", r"    \toprule",
                "    " + header, r"    \midrule"]
        out += ["    " + l for l in lines_body]
        if total:
            out += [r"    \midrule", "    " + total]
        out += [r"    \bottomrule", rf"  \end{{{environment}}}", r"\end{table}"]

    if args.document:
        packages = [r"\usepackage{longtable}"] if args.long else []
        out = ([r"\documentclass[11pt]{article}", rf"\usepackage[language={args.language}]{{meowtex}}"]
               + packages + [r"\pagestyle{empty}", r"\begin{document}"] + out + [r"\end{document}"])

    text = "\n".join(out) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
