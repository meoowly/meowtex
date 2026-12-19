#!/usr/bin/env python3
"""meowTeX · mail merge: one document per row of a CSV, Excel or JSON file.

  scripts/merge.py certificate.tex people.csv              # one PDF per row
  scripts/merge.py letter.tex clients.xlsx --sheet 2025 --merge
  scripts/merge.py letter.tex clients.csv --name "letter-{surname}" -o out/
  scripts/merge.py letter.tex clients.json --rows 1-3,7 --json

The template uses meowtex-dynamic: \\field{column} prints the value of that
column for the current row, and \\iffield, \\iffieldis, \\recordnumber... work as
usual. Column names are taken from the header row as they are written
("Full name" -> \\field{Full name}).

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

Speed: one PDF per row normally costs one compilation per row. When the
template allows it (no field in the preamble, no \\label, citations or
tables of contents in the body) and qpdf is installed, every row is
compiled in a single run and the PDF is split by row afterwards, which is
many times faster for long lists. Otherwise each row is compiled on its own.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import escape, read  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
COMPILE = ROOT / "scripts" / "compile.py"

UI = {"not_found": "{x} does not exist.",
     "no_document": "The template has no \\begin{{document}}.",
     "no_package": "Warning: the template does not load meowtex-dynamic; \\field will be undefined.",
     "no_rows": "There are no rows to merge.",
     "rows": "Invalid --rows: {x}",
     "column": "The --name pattern uses column '{x}', which does not exist. Columns: {cols}.",
     "row": "  · {n}/{total}: {pdf}",
     "failure": "Row {n} did not compile; check {tex}.",
     "ok": "{n} PDFs written to {dir}.",
     "ok_merged": "PDF with {n} records: {pdf}."}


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


# Things a shared single run would get wrong: per-row fields in the preamble
# (title, PDF metadata) and labels, citations or lists repeated in each row.
PER_ROW_PREAMBLE = r"\\(?:field|fieldtext|iffield|iffieldis|recordnumber|recordcount)(?![A-Za-z])"
PER_ROW_BODY = (r"\\(?:label|cite\w*|nocite|tableofcontents|listof\w+|printbibliography|bibliography"
                r"|printindex|printglossar\w*)(?![A-Za-z])")


def uncomment(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*", "", line) for line in text.splitlines())


def single_run_possible(preamble: str, body: str) -> bool:
    return bool(shutil.which("qpdf")) and not re.search(PER_ROW_PREAMBLE, uncomment(preamble)) \
        and not re.search(PER_ROW_BODY, uncomment(body))


def merged_document(preamble: str, body: str, blocks: list[str], marks: bool) -> str:
    """Every row in one document. With marks, the page count before each row
    is written to <job>.rows so the PDF can be split by row."""
    # hypertexnames=false keeps link targets unique when counters restart.
    head = ("\\makeatletter\\newcommand\\mtxmergereset{\\setcounter{page}{1}%\n"
            "  \\@for\\mtx@c:=chapter,section,subsection,subsubsection,paragraph,figure,table,"
            "equation,footnote,enumi,enumii,enumiii,enumiv\\do{\\@ifundefined{c@\\mtx@c}{}"
            "{\\setcounter{\\mtx@c}{0}}}}\\makeatother\n"
            "\\makeatletter\\@ifundefined{hypersetup}{}{\\hypersetup{hypertexnames=false}}\\makeatother\n")
    if marks:
        head += "\\newwrite\\mtxmergerows\\immediate\\openout\\mtxmergerows=\\jobname.rows\n"
    parts = []
    for block in blocks:
        mark = "\\immediate\\write\\mtxmergerows{\\the\\ReadonlyShipoutCounter}\n" if marks else ""
        parts.append(mark + block)
    end = "\\immediate\\closeout\\mtxmergerows\n" if marks else ""
    return preamble + "\\begin{document}\n" + head + "".join(parts) + end + "\\end{document}\n"


def row_block(k: int, total: int, field_lines: str, body: str) -> str:
    # The usual counters start again for each row, as if each row were its
    # own document (page, footnotes, sections, figures, tables, equations).
    return ("\\begingroup\n"
            f"\\mtxstartrecord{{{k}}}{{{total}}}\n"
            f"{field_lines}\n"
            "\\mtxmergereset\n"
            f"{body.strip()}\n"
            "\\clearpage\n\\endgroup\n")


def main() -> int:
    ap = argparse.ArgumentParser(description="meowTeX · mail merge")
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
    args = ap.parse_args()
    ui = UI
    result: dict = {"ok": False, "pdfs": []}

    def finish(msg: str, code: int) -> int:
        result["message"] = msg
        if args.json:
            print(json.dumps(result, ensure_ascii=False))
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
                "--quiet"]

    try:
        if args.merge:
            blocks = [row_block(k, total, fields(header, rows[i], args.latex), body)
                      for k, i in enumerate(indices, 1)]
            generated.write_text(merged_document(preamble, body, blocks, False), encoding="utf-8")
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

        if total > 1 and single_run_possible(preamble, body):
            done = split_run(generated, compile, preamble, body, header, rows, indices, names,
                             target, args, result)
            if done:
                result.update(ok=True, records=total, mode="single-run")
                return finish(ui["ok"].format(n=total, dir=target), 0)
            result["pdfs"] = []  # fall back: one compilation per row finds the failing row
        result["mode"] = "per-row"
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


def split_run(generated: Path, compile: list, preamble: str, body: str, header, rows,
              indices: list[int], names: list[str], target: Path, args, result: dict) -> bool:
    """Compile every row at once and split the PDF by row. False if it fails."""
    total = len(indices)
    blocks = [row_block(k, total, fields(header, rows[i], args.latex), body)
              for k, i in enumerate(indices, 1)]
    generated.write_text(merged_document(preamble, body, blocks, True), encoding="utf-8")
    aux = generated.parent / ".meowtex-aux"
    out = aux / "merged"
    cmd = compile[:compile.index("--output") + 1] + [str(out)] + compile[compile.index("--output") + 2:]
    p = subprocess.run(cmd + ["--name", generated.stem], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True)
    marks = aux / f"{generated.stem}.rows"
    merged = out / f"{generated.stem}.pdf"
    if p.returncode != 0 or not marks.exists():
        return False
    starts = [int(x) for x in marks.read_text().split()]
    q = subprocess.run(["qpdf", "--show-npages", str(merged)], stdout=subprocess.PIPE, text=True)
    if len(starts) != total or q.returncode != 0:
        return False
    ends = starts[1:] + [int(q.stdout.strip())]
    for k, (name, a, b) in enumerate(zip(names, starts, ends), 1):
        pdf = target / f"{name}.pdf"
        r = subprocess.run(["qpdf", str(merged), "--pages", str(merged), f"{a + 1}-{b}", "--", str(pdf)],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if r.returncode not in (0, 3) or b <= a:  # 3 = written with warnings
            return False
        result["pdfs"].append(str(pdf))
        if not args.json:
            print(UI["row"].format(n=k, total=total, pdf=pdf.name))
    return True


if __name__ == "__main__":
    sys.exit(main())
