"""meowTeX · shared helpers for table.py and chart.py.

Reads tabular data from CSV/TSV, Excel .xlsx (standard library only) or
JSON, and parses numbers written in either convention (1,234.5 or 1.234,5,
with optional %, currency symbols or thousands spaces).
"""
from __future__ import annotations

import csv
import io
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

SPECIAL_CHARS = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "#": r"\#", "$": r"\$",
              "%": r"\%", "&": r"\&", "_": r"\_", "~": r"\textasciitilde{}",
              "^": r"\textasciicircum{}", '"': r"\textquotedbl{}"}


def escape(text: str) -> str:
    return "".join(SPECIAL_CHARS.get(c, c) for c in str(text))


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------
def read(fpath: str, sheet: str | None = None) -> tuple[list[str], list[list[str]]]:
    """Return (header, rows) as strings. '-' reads CSV from stdin."""
    if fpath == "-":
        import sys
        return _csv(sys.stdin.read())
    p = Path(fpath)
    ext = p.suffix.lower()
    if ext == ".xlsx":
        return _xlsx(p, sheet)
    if ext == ".json":
        return _json(json.loads(p.read_text(encoding="utf-8")))
    text = p.read_bytes().decode("utf-8-sig", errors="replace")
    return _csv(text)


def _csv(text: str):
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows = [f for f in csv.reader(io.StringIO(text), dialect) if any(c.strip() for c in f)]
    if not rows:
        return [], []
    n = max(len(f) for f in rows)
    rows = [[c.strip() for c in f] + [""] * (n - len(f)) for f in rows]
    return rows[0], rows[1:]


def _json(data):
    """Accepts [{"col": v, ...}, ...], {"col": [v, ...], ...} or
    {"x": [...], "series": {"name": [...], ...}}."""
    if isinstance(data, list) and data and isinstance(data[0], dict):
        cab = list(data[0].keys())
        return cab, [[str(d.get(k, "")) for k in cab] for d in data]
    if isinstance(data, dict) and "series" in data:
        x = data.get("x") or list(range(1, len(next(iter(data["series"].values()))) + 1))
        cab = [data.get("x_name", "x")] + list(data["series"].keys())
        rows = [[str(x[i])] + [str(v[i]) for v in data["series"].values()] for i in range(len(x))]
        return cab, rows
    if isinstance(data, dict):
        cab = list(data.keys())
        n = max(len(v) for v in data.values())
        return cab, [[str(data[k][i]) if i < len(data[k]) else "" for k in cab] for i in range(n)]
    if isinstance(data, list) and data and isinstance(data[0], list):
        return [str(c) for c in data[0]], [[str(c) for c in f] for f in data[1:]]
    raise ValueError("unrecognised JSON")


NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def _xlsx(p: Path, sheet: str | None):
    z = zipfile.ZipFile(p)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(NS + "si"):
            shared.append("".join(t.text or "" for t in si.iter(NS + "t")))
    book = ET.fromstring(z.read("xl/workbook.xml"))
    rels = {r.get("Id"): r.get("Target") for r in
            ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    sheets = [(h.get("name"), rels.get(h.get(RNS + "id"), "")) for h in book.iter(NS + "sheet")]
    chosen = sheets[0]
    if sheet:
        for i, (name, target) in enumerate(sheets):
            if name == sheet or str(i + 1) == sheet:
                chosen = (name, target)
    target = chosen[1].lstrip("/")
    target = target if target.startswith("xl/") else "xl/" + target
    cells: dict[tuple[int, int], str] = {}
    for c in ET.fromstring(z.read(target)).iter(NS + "c"):
        ref = c.get("r", "")
        m = re.match(r"([A-Z]+)(\d+)", ref)
        if not m:
            continue
        col = 0
        for letter in m.group(1):
            col = col * 26 + ord(letter) - 64
        row = int(m.group(2))
        type = c.get("t")
        v = c.find(NS + "v")
        if type == "s" and v is not None:
            value = shared[int(v.text)]
        elif type == "inlineStr":
            value = "".join(t.text or "" for t in c.iter(NS + "t"))
        elif type == "b" and v is not None:
            value = "TRUE" if v.text == "1" else "FALSE"
        else:
            value = v.text if v is not None and v.text is not None else ""
            # Excel stores 0.1 as 0.1000000000000000055...: tidy floats
            if re.fullmatch(r"-?\d+\.\d{10,}", value):
                value = repr(round(float(value), 10))
        cells[(row, col)] = value
    if not cells:
        return [], []
    rows_n = sorted({f for f, _ in cells})
    cols_n = range(1, max(c for _, c in cells) + 1)
    table = [[cells.get((f, c), "") for c in cols_n] for f in rows_n]
    return table[0], table[1:]


# ---------------------------------------------------------------------------
# Numbers
# ---------------------------------------------------------------------------
CLEAN = re.compile(r"[\s\u00a0\u202f€$£¥%]|(?<=\d)'(?=\d)")


def number(text: str, comma_decimal: bool | None = None) -> float | None:
    """Parse '1.234,5', '1,234.5', '12 %', '−3', '€ 1 200'. None if not a number."""
    t = (text or "").strip().replace("\u2212", "-")
    if not t:
        return None
    t = CLEAN.sub("", t)
    if t.startswith("(") and t.endswith(")"):  # accounting negatives
        t = "-" + t[1:-1]
    if not re.fullmatch(r"[+-]?[\d.,]*\d[\d.,]*([eE][+-]?\d+)?", t):
        return None
    if "," in t and "." in t:
        comma = t.rfind(",") > t.rfind(".")
    elif "," in t:
        parts = t.split(",")
        if comma_decimal is not None:
            comma = comma_decimal
        else:
            # "1,234" or "1,234,567" look like thousands; "12,5" like a decimal
            comma = not (len(parts) > 1 and all(len(x) == 3 for x in parts[1:]) and len(parts[0]) <= 3)
    elif "." in t and comma_decimal and re.fullmatch(r"[+-]?\d{1,3}(\.\d{3})+", t):
        comma = True
    else:
        comma = False
    if comma:
        t = t.replace(".", "").replace(",", ".")
    else:
        t = t.replace(",", "")
    try:
        return float(t)
    except ValueError:
        return None


def column_comma(values: list[str]) -> bool | None:
    """Decide the decimal convention of a column from all its values."""
    for v in values:
        t = CLEAN.sub("", v or "")
        if re.search(r",\d{1,2}$|,\d{4,}$", t) or re.search(r"\.\d{3},", t):
            return True
        if re.search(r"\.\d{1,2}$|\.\d{4,}$", t) or re.search(r",\d{3}\.", t):
            return False
    return None


def is_numeric(values: list[str]) -> bool:
    filled = [v for v in values if v.strip() and v.strip() not in ("-", "—", "n/a", "N/A", "NA")]
    if not filled:
        return False
    comma = column_comma(filled)
    return all(number(v, comma) is not None for v in filled)


def format(value: float, decimals: int | None = None) -> str:
    """Plain number for LaTeX source (siunitx/pgfplots format it later)."""
    if decimals is not None:
        return f"{value:.{decimals}f}"
    if value == int(value) and abs(value) < 1e15:
        return str(int(value))
    return repr(round(value, 10)).rstrip("0").rstrip(".") if "e" not in repr(value) else repr(value)


def summary(names: list[str], rows: list[list[str]], first: int = 3) -> dict:
    """What an agent needs to choose columns and a chart without reading the
    file: row count, each column's kind and range, and the first rows."""
    cols = []
    for i, name in enumerate(names):
        values = [r[i].strip() for r in rows if i < len(r) and r[i].strip()]
        col = {"name": name, "empty": len(rows) - len(values)}
        if values and is_numeric(values):
            comma = column_comma(values)
            nums = [number(v, comma) for v in values]
            col.update(kind="number", min=format(min(nums)), max=format(max(nums)))
            if comma:
                col["decimal_comma"] = True
        else:
            distinct = sorted(set(values))
            col.update(kind="text", distinct=len(distinct), examples=distinct[:4],
                       longest=max((len(v) for v in values), default=0))
        cols.append(col)
    return {"rows": len(rows), "columns": cols, "first_rows": rows[:first]}

