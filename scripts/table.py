#!/usr/bin/env python3
"""meowTeX · CSV, Excel or JSON data -> booktabs table in LaTeX.

  scripts/table.py ventas.csv --leyenda "Ventas por región" --etiqueta tab:ventas
  scripts/table.py datos.xlsx --hoja Resumen --columnas Región,Total --total
  scripts/table.py resultados.json --decimales 2 --larga > tabla.tex

Numeric columns become siunitx S columns aligned on the decimal marker (which
then follows the document language); text columns are left-aligned, or X
columns of tabularx when they hold long text. Numbers may be written as
1,234.5 or 1.234,5, with %, currency symbols or spaces.

Options:
  --hoja NAME|N        sheet of an .xlsx file (default: first)
  --columnas A,B       keep only these columns, in this order
  --decimales N        round numeric columns to N decimals
  --total              add a total row (sums of numeric columns)
  --leyenda TEXT       caption (escaped unless --leyenda-latex)
  --etiqueta KEY       \\label
  --posicion SPEC      float placement (default htbp; H = exactly here)
  --larga              longtable (spans pages) instead of a floating table
  --ancho              force tabularx at full width
  --idioma LANG        language of the "Total" row and, with --documento,
                       of the document (default es)
  --documento          write a complete document that compiles on its own
  -o FILE              write to FILE instead of stdout

The output needs \\usepackage{meowtex} (booktabs, siunitx and tabularx are
loaded there) and, for --larga, \\usepackage{longtable}.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import columna_coma, es_numerica, escapar, formato, leer, numero  # noqa: E402

TOTAL = {"es": "Total", "en": "Total", "pt": "Total", "fr": "Total", "de": "Summe",
         "it": "Totale", "ca": "Total", "gl": "Total"}


def formato_s(valores: list[float], decimales: int | None) -> str:
    """siunitx table-format for a column: [-]I.D"""
    enteros = max((len(str(int(abs(v)))) for v in valores), default=1)
    if decimales is not None:
        dec = decimales
    else:
        dec = 0
        for v in valores:
            s = formato(v)
            if "." in s and "e" not in s:
                dec = max(dec, len(s.split(".")[1]))
    signo = "-" if any(v < 0 for v in valores) else ""
    return f"{signo}{enteros}.{dec}" if dec else f"{signo}{enteros}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Convierte CSV, Excel o JSON en una tabla booktabs.")
    ap.add_argument("datos", help="archivo .csv, .tsv, .xlsx o .json ('-' para stdin)")
    ap.add_argument("--hoja")
    ap.add_argument("--columnas")
    ap.add_argument("--decimales", type=int)
    ap.add_argument("--total", action="store_true")
    ap.add_argument("--leyenda")
    ap.add_argument("--leyenda-latex", action="store_true", help="la leyenda ya es LaTeX: no la escapes")
    ap.add_argument("--etiqueta")
    ap.add_argument("--posicion", default="htbp", help="colocación del flotante (htbp, H...)")
    ap.add_argument("--larga", action="store_true")
    ap.add_argument("--ancho", action="store_true")
    ap.add_argument("--idioma", default="es")
    ap.add_argument("--documento", action="store_true")
    ap.add_argument("-o", "--salida")
    args = ap.parse_args(argv)

    try:
        cab, filas = leer(args.datos, args.hoja)
    except (OSError, ValueError, KeyError) as e:
        print(f"No puedo leer {args.datos}: {e}", file=sys.stderr)
        return 2
    if not cab:
        print("El archivo no tiene datos.", file=sys.stderr)
        return 2
    if args.columnas:
        pedidas = [c.strip() for c in args.columnas.split(",")]
        faltan = [c for c in pedidas if c not in cab]
        if faltan:
            print(f"Columnas que no existen: {', '.join(faltan)}. Hay: {', '.join(cab)}", file=sys.stderr)
            return 2
        idx = [cab.index(c) for c in pedidas]
        cab = pedidas
        filas = [[f[i] for i in idx] for f in filas]

    n = len(cab)
    columnas = [[f[i] for f in filas] for i in range(n)]
    numerica = [es_numerica(c) for c in columnas]
    comas = [columna_coma(c) for c in columnas]
    valores = [[numero(v, comas[i]) for v in columnas[i]] if numerica[i] else [] for i in range(n)]
    largo = any(not numerica[i] and max((len(v) for v in columnas[i]), default=0) > 35 for i in range(n))
    tabularx = (args.ancho or largo) and not args.larga

    # Same number of decimals in the whole column, so siunitx aligns them
    # (integer columns such as counts or years stay integers)
    decs = [args.decimales for _ in range(n)]
    for i in range(n):
        if numerica[i] and all(float(v).is_integer() for v in valores[i] if v is not None):
            decs[i] = 0
    for i in range(n):
        if numerica[i] and decs[i] is None:
            fmt = formato_s([v for v in valores[i] if v is not None], None)
            decs[i] = int(fmt.split(".")[1]) if "." in fmt else 0

    espec = []
    for i in range(n):
        if numerica[i]:
            llenos = [v for v in valores[i] if v is not None]
            if args.total:
                llenos.append(math.fsum(llenos))
            espec.append(f"S[table-format={formato_s(llenos, decs[i])}]")
        elif tabularx and max((len(v) for v in columnas[i]), default=0) > 35:
            espec.append("X")
        else:
            espec.append("l")

    def celda(i: int, texto: str, v: float | None) -> str:
        if numerica[i]:
            return formato(v, decs[i]) if v is not None else "{--}"
        return escapar(texto)

    lineas_cuerpo = []
    for r, f in enumerate(filas):
        lineas_cuerpo.append(" & ".join(celda(i, f[i], valores[i][r] if numerica[i] else None)
                                        for i in range(n)) + r" \\")
    cabecera = " & ".join("{" + escapar(c) + "}" if numerica[i] else escapar(c)
                          for i, c in enumerate(cab)) + r" \\"
    total = None
    if args.total:
        partes = []
        for i in range(n):
            if numerica[i]:
                partes.append(formato(math.fsum(v for v in valores[i] if v is not None), decs[i]))
            else:
                partes.append(r"\textbf{" + TOTAL.get(args.idioma, "Total") + "}" if i == 0 else "")
        total = " & ".join(partes) + r" \\"

    leyenda = None
    if args.leyenda:
        leyenda = args.leyenda if args.leyenda_latex else escapar(args.leyenda)
    etiqueta = rf"\label{{{args.etiqueta}}}" if args.etiqueta else ""
    especificacion = " ".join(espec)

    out: list[str] = [f"% Generated by scripts/table.py from {Path(args.datos).name}"]
    if args.larga:
        out.append(rf"\begin{{longtable}}{{{especificacion}}}")
        if leyenda:
            out.append(rf"  \caption{{{leyenda}}}{etiqueta} \\")
        out += [r"  \toprule", "  " + cabecera, r"  \midrule", r"  \endfirsthead",
                r"  \toprule", "  " + cabecera, r"  \midrule", r"  \endhead",
                r"  \bottomrule", r"  \endlastfoot"]
        out += ["  " + l for l in lineas_cuerpo]
        if total:
            out += [r"  \midrule", "  " + total]
        out.append(r"\end{longtable}")
    else:
        entorno = "tabularx" if tabularx else "tabular"
        ancho = r"{\linewidth}" if tabularx else ""
        out += [rf"\begin{{table}}[{args.posicion}]", r"  \centering"]
        if leyenda:
            out.append(rf"  \caption{{{leyenda}}}{etiqueta}")
        out += [rf"  \begin{{{entorno}}}{ancho}{{{especificacion}}}", r"    \toprule",
                "    " + cabecera, r"    \midrule"]
        out += ["    " + l for l in lineas_cuerpo]
        if total:
            out += [r"    \midrule", "    " + total]
        out += [r"    \bottomrule", rf"  \end{{{entorno}}}", r"\end{table}"]

    if args.documento:
        paquetes = [r"\usepackage{longtable}"] if args.larga else []
        out = ([r"\documentclass[11pt]{article}", rf"\usepackage[idioma={args.idioma}]{{meowtex}}"]
               + paquetes + [r"\pagestyle{empty}", r"\begin{document}"] + out + [r"\end{document}"])

    texto = "\n".join(out) + "\n"
    if args.salida:
        Path(args.salida).write_text(texto, encoding="utf-8")
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
