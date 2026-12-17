#!/usr/bin/env python3
"""meowTeX · mail merge: one document per row of a CSV, Excel or JSON file.

  scripts/merge.py certificate.tex people.csv              # one PDF per row
  scripts/merge.py letter.tex clients.xlsx --hoja 2025 --unir
  scripts/merge.py letter.tex clients.csv --nombre "letter-{apellido}" -o out/
  scripts/merge.py letter.tex clients.json --filas 1-3,7 --json

The template uses meowtex-dynamic: \\dato{column} prints the value of that
column for the current row, and \\sidato, \\siigual, \\registro... work as
usual. Column names are taken from the header row as they are written
("Nombre completo" -> \\dato{Nombre completo}).

Options:
  -o, --salida DIR   output folder (default: <template folder>/merge)
  --nombre PATTERN   PDF names, with {column} and {n} (row number, zero
                     padded); default "<template>-{n}"
  --unir             a single PDF with every row, page numbers restarting
                     for each one
  --filas LIST       rows to use, counted from 1 without the header
                     (e.g. 1-3,7)
  --hoja NAME|N      sheet of an Excel workbook
  --latex            values are LaTeX already (do not escape \\ { } % & ...)
  --conservar        keep the generated .tex files
  --json             machine-readable result
  --mensajes es|en|pt
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import escapar, leer  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
COMPILAR = RAIZ / "scripts" / "compile.py"

UI = {
    "es": {"no_existe": "No existe {x}.",
           "sin_document": "La plantilla no tiene \\begin{{document}}.",
           "sin_paquete": "Aviso: la plantilla no carga meowtex-dynamic; \\dato no estará definido.",
           "sin_filas": "No hay filas que combinar.",
           "filas": "--filas no válido: {x}",
           "columna": "El patrón --nombre usa la columna '{x}', que no existe. Columnas: {cols}.",
           "fila": "  · {n}/{total}: {pdf}",
           "fallo": "La fila {n} no compiló; revisa {tex}.",
           "ok": "{n} PDF generados en {dir}.",
           "ok_unir": "PDF con {n} registros: {pdf}."},
    "en": {"no_existe": "{x} does not exist.",
           "sin_document": "The template has no \\begin{{document}}.",
           "sin_paquete": "Warning: the template does not load meowtex-dynamic; \\dato will be undefined.",
           "sin_filas": "There are no rows to merge.",
           "filas": "Invalid --filas: {x}",
           "columna": "The --nombre pattern uses column '{x}', which does not exist. Columns: {cols}.",
           "fila": "  · {n}/{total}: {pdf}",
           "fallo": "Row {n} did not compile; check {tex}.",
           "ok": "{n} PDFs written to {dir}.",
           "ok_unir": "PDF with {n} records: {pdf}."},
    "pt": {"no_existe": "{x} não existe.",
           "sin_document": "O modelo não tem \\begin{{document}}.",
           "sin_paquete": "Aviso: o modelo não carrega o meowtex-dynamic; \\dato não estará definido.",
           "sin_filas": "Não há linhas para combinar.",
           "filas": "--filas inválido: {x}",
           "columna": "O padrão --nombre usa a coluna '{x}', que não existe. Colunas: {cols}.",
           "fila": "  · {n}/{total}: {pdf}",
           "fallo": "A linha {n} não compilou; reveja {tex}.",
           "ok": "{n} PDF gerados em {dir}.",
           "ok_unir": "PDF com {n} registos: {pdf}."},
}


def idioma(forzado: str | None) -> str:
    if forzado:
        return forzado
    lang = (os.environ.get("MEOW_LANG") or os.environ.get("LANG") or "es")[:2].lower()
    return lang if lang in UI else "es"


def rango(texto: str, total: int) -> list[int]:
    """'1-3,7' -> [0, 1, 2, 6] (indices into the data rows)."""
    elegidas: list[int] = []
    for parte in texto.split(","):
        parte = parte.strip()
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", parte)
        if not m:
            raise ValueError(parte)
        a = int(m.group(1))
        b = int(m.group(2) or a)
        if a < 1 or b < a or b > total:
            raise ValueError(parte)
        elegidas.extend(range(a - 1, b))
    return elegidas


def seguro(texto: str) -> str:
    """File-name friendly: ASCII letters, digits, '-' and '_'."""
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    t = re.sub(r"[^A-Za-z0-9_-]+", "-", t).strip("-")
    return t or "x"


def campos(cabecera: list[str], fila: list[str], latex: bool) -> str:
    """\\mtxponerdato lines for one row (missing cells count as empty)."""
    lineas = []
    for i, col in enumerate(cabecera):
        if not col.strip():
            continue
        valor = fila[i] if i < len(fila) else ""
        valor = valor.strip()
        if not latex:
            valor = escapar(valor)
        # Braces in a column name would break the argument; nobody needs them.
        nombre = col.strip().replace("{", "").replace("}", "")
        lineas.append(f"\\mtxponerdato{{{nombre}}}{{{valor}}}")
    return "\n".join(lineas)


def main() -> int:
    ap = argparse.ArgumentParser(description="meowTeX · combinación de correspondencia (mail merge)")
    ap.add_argument("plantilla")
    ap.add_argument("datos")
    ap.add_argument("-o", "--salida")
    ap.add_argument("--nombre")
    ap.add_argument("--unir", action="store_true")
    ap.add_argument("--filas")
    ap.add_argument("--hoja")
    ap.add_argument("--latex", action="store_true")
    ap.add_argument("--conservar", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--mensajes", choices=sorted(UI))
    args = ap.parse_args()
    ui = UI[idioma(args.mensajes)]
    resultado: dict = {"ok": False, "pdfs": []}

    def salir(msg: str, codigo: int) -> int:
        resultado["mensaje"] = msg
        if args.json:
            print(json.dumps(resultado, ensure_ascii=False, indent=2))
        else:
            print(msg, file=sys.stderr if codigo else sys.stdout)
        return codigo

    plantilla = Path(args.plantilla).resolve()
    if not plantilla.is_file():
        return salir(ui["no_existe"].format(x=args.plantilla), 2)
    if args.datos != "-" and not Path(args.datos).is_file():
        return salir(ui["no_existe"].format(x=args.datos), 2)

    fuente = plantilla.read_text(encoding="utf-8")
    m = re.search(r"\\begin\s*\{document\}", fuente)
    if not m:
        return salir(ui["sin_document"], 2)
    preambulo = fuente[:m.start()]
    cuerpo = fuente[m.end():]
    fin = re.search(r"\\end\s*\{document\}", cuerpo)
    if fin:
        cuerpo = cuerpo[:fin.start()]
    if "meowtex-dynamic" not in preambulo and not args.json:
        print(ui["sin_paquete"], file=sys.stderr)

    cabecera, filas = leer(args.datos, args.hoja)
    if args.filas:
        try:
            indices = rango(args.filas, len(filas))
        except ValueError as e:
            return salir(ui["filas"].format(x=e), 2)
    else:
        indices = list(range(len(filas)))
    indices = [i for i in indices if any(c.strip() for c in filas[i])]
    if not indices:
        return salir(ui["sin_filas"], 2)

    destino = Path(args.salida).resolve() if args.salida else plantilla.parent / "merge"
    destino.mkdir(parents=True, exist_ok=True)
    total = len(indices)
    ancho = max(2, len(str(len(filas))))
    patron = args.nombre or f"{plantilla.stem}-{{n}}"
    columnas = {c.strip(): j for j, c in enumerate(cabecera)}

    def nombre_pdf(i: int) -> str:
        fila = filas[i]

        def poner(mm: re.Match) -> str:
            clave = mm.group(1)
            if clave == "n":
                return str(i + 1).zfill(ancho)
            if clave not in columnas:
                raise KeyError(clave)
            j = columnas[clave]
            return seguro(fila[j] if j < len(fila) else "")

        return re.sub(r"\{([^{}]+)\}", poner, patron)

    # The generated file sits next to the template so images, .bib files and
    # \input paths resolve exactly as in the original.
    generado = plantilla.with_name(f"{plantilla.stem}-merge.tex")
    compilar = [sys.executable, str(COMPILAR), str(generado), "--salida", str(destino),
                "--silencioso", "--mensajes", idioma(args.mensajes)]

    try:
        if args.unir:
            bloques = []
            for k, i in enumerate(indices, 1):
                bloques.append(
                    "\\begingroup\n"
                    f"\\mtxiniciarregistro{{{k}}}{{{total}}}\n"
                    f"{campos(cabecera, filas[i], args.latex)}\n"
                    "\\setcounter{page}{1}\\setcounter{footnote}{0}\n"
                    f"{cuerpo.strip()}\n"
                    "\\clearpage\n\\endgroup\n")
            generado.write_text(preambulo + "\\begin{document}\n" + "".join(bloques)
                                + "\\end{document}\n", encoding="utf-8")
            nombre = args.nombre if args.nombre and "{" not in args.nombre else f"{plantilla.stem}-merge"
            p = subprocess.run(compilar + ["--nombre", nombre], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
            if p.returncode != 0:
                if not args.json:
                    print(p.stdout, file=sys.stderr)
                return salir(ui["fallo"].format(n="1-" + str(total), tex=generado), 1)
            pdf = destino / f"{nombre}.pdf"
            resultado.update(ok=True, pdfs=[str(pdf)], registros=total)
            return salir(ui["ok_unir"].format(n=total, pdf=pdf), 0)

        try:
            nombres = [nombre_pdf(i) for i in indices]
        except KeyError as e:
            return salir(ui["columna"].format(x=e.args[0], cols=", ".join(columnas)), 2)
        # Two rows with the same name would overwrite each other.
        vistos: dict[str, int] = {}
        for j, n in enumerate(nombres):
            if n in vistos:
                vistos[n] += 1
                nombres[j] = f"{n}-{vistos[n]}"
            else:
                vistos[n] = 1

        for k, (i, nombre) in enumerate(zip(indices, nombres), 1):
            # Fields go at the end of the preamble, so \title{\dato{...}} or
            # \hypersetup{pdftitle=\datotexto{...}} work too.
            generado.write_text(
                preambulo.rstrip() + "\n"
                f"\\mtxiniciarregistro{{{k}}}{{{total}}}\n"
                f"{campos(cabecera, filas[i], args.latex)}\n"
                "\\begin{document}\n"
                f"{cuerpo.strip()}\n\\end{{document}}\n", encoding="utf-8")
            p = subprocess.run(compilar + ["--nombre", nombre], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
            if p.returncode != 0:
                if not args.json:
                    print(p.stdout, file=sys.stderr)
                return salir(ui["fallo"].format(n=i + 1, tex=generado), 1)
            pdf = destino / f"{nombre}.pdf"
            resultado["pdfs"].append(str(pdf))
            if not args.json:
                print(ui["fila"].format(n=k, total=total, pdf=pdf.name))
        resultado.update(ok=True, registros=total)
        return salir(ui["ok"].format(n=total, dir=destino), 0)
    finally:
        # On failure the generated file is kept so the error can be found.
        if generado.exists() and not args.conservar and resultado.get("ok"):
            generado.unlink()


if __name__ == "__main__":
    sys.exit(main())
