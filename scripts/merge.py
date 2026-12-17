#!/usr/bin/env python3
"""meowTeX · mail merge: one document per row of a CSV, Excel or JSON file.

  scripts/merge.py certificate.tex people.csv              # one PDF per row
  scripts/merge.py letter.tex clients.xlsx --sheet 2025 --merge
  scripts/merge.py letter.tex clients.csv --name "letter-{apellido}" -o out/
  scripts/merge.py letter.tex clients.json --rows 1-3,7 --json

The template uses meowtex-dynamic: \\field{column} prints the value of that
column for the current row, and \\iffield, \\iffieldis, \\recordnumber... work as
usual. Column names are taken from the header row as they are written
("Nombre completo" -> \\field{Nombre completo}).

Options:
  -o, --output DIR   output folder (default: <template folder>/merge)
  --name PATTERN   PDF names, with {column} and {n} (row number, zero
                     padded); default "<template>-{n}"
  --merge             a single PDF with every row, page numbers restarting
                     for each one
  --rows LIST       rows to use, counted from 1 without the header
                     (e.g. 1-3,7)
  --sheet NAME|N      sheet of an Excel workbook
  --latex            values are LaTeX already (do not escape \\ { } % & ...)
  --keep        keep the generated .tex files
  --json             machine-readable result
  --messages es|en|pt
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
from data import escape, read  # noqa: E402
from preferences import saved_messages  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
COMPILE = ROOT / "scripts" / "compile.py"

UI = {
    "es": {"not_found": "No existe {x}.",
           "no_document": "La plantilla no tiene \\begin{{document}}.",
           "no_package": "Aviso: la plantilla no carga meowtex-dynamic; \\field no estará definido.",
           "no_rows": "No hay filas que combinar.",
           "rows": "--rows no válido: {x}",
           "column": "El patrón --name usa la columna '{x}', que no existe. Columnas: {cols}.",
           "row": "  · {n}/{total}: {pdf}",
           "failure": "La fila {n} no compiló; revisa {tex}.",
           "ok": "{n} PDF generados en {dir}.",
           "ok_merged": "PDF con {n} registros: {pdf}."},
    "en": {"not_found": "{x} does not exist.",
           "no_document": "The template has no \\begin{{document}}.",
           "no_package": "Warning: the template does not load meowtex-dynamic; \\field will be undefined.",
           "no_rows": "There are no rows to merge.",
           "rows": "Invalid --rows: {x}",
           "column": "The --name pattern uses column '{x}', which does not exist. Columns: {cols}.",
           "row": "  · {n}/{total}: {pdf}",
           "failure": "Row {n} did not compile; check {tex}.",
           "ok": "{n} PDFs written to {dir}.",
           "ok_merged": "PDF with {n} records: {pdf}."},
    "pt": {"not_found": "{x} não existe.",
           "no_document": "O modelo não tem \\begin{{document}}.",
           "no_package": "Aviso: o modelo não carrega o meowtex-dynamic; \\field não estará definido.",
           "no_rows": "Não há linhas para combinar.",
           "rows": "--rows inválido: {x}",
           "column": "O padrão --name usa a coluna '{x}', que não existe. Colunas: {cols}.",
           "row": "  · {n}/{total}: {pdf}",
           "failure": "A linha {n} não compilou; reveja {tex}.",
           "ok": "{n} PDF gerados em {dir}.",
           "ok_merged": "PDF com {n} registos: {pdf}."},
}


def language(forced: str | None) -> str:
    if forced:
        return forced
    lang = (os.environ.get("MEOW_LANG") or saved_messages() or os.environ.get("LANG") or "es")[:2].lower()
    return lang if lang in UI else "es"


def span(text: str, total: int) -> list[int]:
    """'1-3,7' -> [0, 1, 2, 6] (indices into the data rows)."""
    chosen: list[int] = []
    for part in text.split(","):
        part = part.strip()
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        if not m:
            raise ValueError(part)
        a = int(m.group(1))
        b = int(m.group(2) or a)
        if a < 1 or b < a or b > total:
            raise ValueError(part)
        chosen.extend(range(a - 1, b))
    return chosen


def safe(text: str) -> str:
    """File-name friendly: ASCII letters, digits, '-' and '_'."""
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    t = re.sub(r"[^A-Za-z0-9_-]+", "-", t).strip("-")
    return t or "x"


def fields(header: list[str], row: list[str], latex: bool) -> str:
    """\\mtxsetfield lines for one row (missing cells count as empty)."""
    lines = []
    for i, col in enumerate(header):
        if not col.strip():
            continue
        value = row[i] if i < len(row) else ""
        value = value.strip()
        if not latex:
            value = escape(value)
        # Braces in a column name would break the argument; nobody needs them.
        name = col.strip().replace("{", "").replace("}", "")
        lines.append(f"\\mtxsetfield{{{name}}}{{{value}}}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="meowTeX · combinación de correspondencia (mail merge)")
    ap.add_argument("template")
    ap.add_argument("data")
    ap.add_argument("-o", "--output")
    ap.add_argument("--name")
    ap.add_argument("--merge", action="store_true")
    ap.add_argument("--rows")
    ap.add_argument("--sheet")
    ap.add_argument("--latex", action="store_true")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--messages", choices=sorted(UI))
    args = ap.parse_args()
    ui = UI[language(args.messages)]
    result: dict = {"ok": False, "pdfs": []}

    def finish(msg: str, code: int) -> int:
        result["message"] = msg
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(msg, file=sys.stderr if code else sys.stdout)
        return code

    template = Path(args.template).resolve()
    if not template.is_file():
        return finish(ui["not_found"].format(x=args.template), 2)
    if args.data != "-" and not Path(args.data).is_file():
        return finish(ui["not_found"].format(x=args.data), 2)

    source = template.read_text(encoding="utf-8")
    m = re.search(r"\\begin\s*\{document\}", source)
    if not m:
        return finish(ui["no_document"], 2)
    preamble = source[:m.start()]
    body = source[m.end():]
    fin = re.search(r"\\end\s*\{document\}", body)
    if fin:
        body = body[:fin.start()]
    if "meowtex-dynamic" not in preamble and not args.json:
        print(ui["no_package"], file=sys.stderr)

    header, rows = read(args.data, args.sheet)
    if args.rows:
        try:
            indices = span(args.rows, len(rows))
        except ValueError as e:
            return finish(ui["rows"].format(x=e), 2)
    else:
        indices = list(range(len(rows)))
    indices = [i for i in indices if any(c.strip() for c in rows[i])]
    if not indices:
        return finish(ui["no_rows"], 2)

    target = Path(args.output).resolve() if args.output else template.parent / "merge"
    target.mkdir(parents=True, exist_ok=True)
    total = len(indices)
    width = max(2, len(str(len(rows))))
    pattern = args.name or f"{template.stem}-{{n}}"
    columns = {c.strip(): j for j, c in enumerate(header)}

    def pdf_name(i: int) -> str:
        row = rows[i]

        def put(mm: re.Match) -> str:
            key = mm.group(1)
            if key == "n":
                return str(i + 1).zfill(width)
            if key not in columns:
                raise KeyError(key)
            j = columns[key]
            return safe(row[j] if j < len(row) else "")

        return re.sub(r"\{([^{}]+)\}", put, pattern)

    # The generated file sits next to the template so images, .bib files and
    # \input paths resolve exactly as in the original.
    generated = template.with_name(f"{template.stem}-merge.tex")
    compile = [sys.executable, str(COMPILE), str(generated), "--output", str(target),
                "--quiet", "--messages", language(args.messages)]

    try:
        if args.merge:
            blocks = []
            for k, i in enumerate(indices, 1):
                blocks.append(
                    "\\begingroup\n"
                    f"\\mtxstartrecord{{{k}}}{{{total}}}\n"
                    f"{fields(header, rows[i], args.latex)}\n"
                    "\\setcounter{page}{1}\\setcounter{footnote}{0}\n"
                    f"{body.strip()}\n"
                    "\\clearpage\n\\endgroup\n")
            generated.write_text(preamble + "\\begin{document}\n" + "".join(blocks)
                                + "\\end{document}\n", encoding="utf-8")
            name = args.name if args.name and "{" not in args.name else f"{template.stem}-merge"
            p = subprocess.run(compile + ["--name", name], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
            if p.returncode != 0:
                if not args.json:
                    print(p.stdout, file=sys.stderr)
                return finish(ui["failure"].format(n="1-" + str(total), tex=generated), 1)
            pdf = target / f"{name}.pdf"
            result.update(ok=True, pdfs=[str(pdf)], records=total)
            return finish(ui["ok_merged"].format(n=total, pdf=pdf), 0)

        try:
            names = [pdf_name(i) for i in indices]
        except KeyError as e:
            return finish(ui["column"].format(x=e.args[0], cols=", ".join(columns)), 2)
        # Two rows with the same name would overwrite each other.
        seen: dict[str, int] = {}
        for j, n in enumerate(names):
            if n in seen:
                seen[n] += 1
                names[j] = f"{n}-{seen[n]}"
            else:
                seen[n] = 1

        for k, (i, name) in enumerate(zip(indices, names), 1):
            # Fields go at the end of the preamble, so \title{\field{...}} or
            # \hypersetup{pdftitle=\fieldtext{...}} work too.
            generated.write_text(
                preamble.rstrip() + "\n"
                f"\\mtxstartrecord{{{k}}}{{{total}}}\n"
                f"{fields(header, rows[i], args.latex)}\n"
                "\\begin{document}\n"
                f"{body.strip()}\n\\end{{document}}\n", encoding="utf-8")
            p = subprocess.run(compile + ["--name", name], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
            if p.returncode != 0:
                if not args.json:
                    print(p.stdout, file=sys.stderr)
                return finish(ui["failure"].format(n=i + 1, tex=generated), 1)
            pdf = target / f"{name}.pdf"
            result["pdfs"].append(str(pdf))
            if not args.json:
                print(ui["row"].format(n=k, total=total, pdf=pdf.name))
        result.update(ok=True, records=total)
        return finish(ui["ok"].format(n=total, dir=target), 0)
    finally:
        # On failure the generated file is kept so the error can be found.
        if generated.exists() and not args.keep and result.get("ok"):
            generated.unlink()


if __name__ == "__main__":
    sys.exit(main())
