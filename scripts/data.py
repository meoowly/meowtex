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

ESPECIALES = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "#": r"\#", "$": r"\$",
              "%": r"\%", "&": r"\&", "_": r"\_", "~": r"\textasciitilde{}",
              "^": r"\textasciicircum{}", '"': r"\textquotedbl{}"}


def escapar(texto: str) -> str:
    return "".join(ESPECIALES.get(c, c) for c in str(texto))


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------
def leer(ruta: str, hoja: str | None = None) -> tuple[list[str], list[list[str]]]:
    """Return (header, rows) as strings. '-' reads CSV from stdin."""
    if ruta == "-":
        import sys
        return _csv(sys.stdin.read())
    p = Path(ruta)
    ext = p.suffix.lower()
    if ext == ".xlsx":
        return _xlsx(p, hoja)
    if ext == ".json":
        return _json(json.loads(p.read_text(encoding="utf-8")))
    texto = p.read_bytes().decode("utf-8-sig", errors="replace")
    return _csv(texto)


def _csv(texto: str):
    muestra = texto[:4096]
    try:
        dialecto = csv.Sniffer().sniff(muestra, delimiters=",;\t|")
    except csv.Error:
        dialecto = csv.excel
    filas = [f for f in csv.reader(io.StringIO(texto), dialecto) if any(c.strip() for c in f)]
    if not filas:
        return [], []
    n = max(len(f) for f in filas)
    filas = [[c.strip() for c in f] + [""] * (n - len(f)) for f in filas]
    return filas[0], filas[1:]


def _json(datos):
    """Accepts [{"col": v, ...}, ...], {"col": [v, ...], ...} or
    {"x": [...], "series": {"name": [...], ...}}."""
    if isinstance(datos, list) and datos and isinstance(datos[0], dict):
        cab = list(datos[0].keys())
        return cab, [[str(d.get(k, "")) for k in cab] for d in datos]
    if isinstance(datos, dict) and "series" in datos:
        x = datos.get("x") or list(range(1, len(next(iter(datos["series"].values()))) + 1))
        cab = [datos.get("x_nombre", "x")] + list(datos["series"].keys())
        filas = [[str(x[i])] + [str(v[i]) for v in datos["series"].values()] for i in range(len(x))]
        return cab, filas
    if isinstance(datos, dict):
        cab = list(datos.keys())
        n = max(len(v) for v in datos.values())
        return cab, [[str(datos[k][i]) if i < len(datos[k]) else "" for k in cab] for i in range(n)]
    if isinstance(datos, list) and datos and isinstance(datos[0], list):
        return [str(c) for c in datos[0]], [[str(c) for c in f] for f in datos[1:]]
    raise ValueError("JSON no reconocido")


NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def _xlsx(p: Path, hoja: str | None):
    z = zipfile.ZipFile(p)
    compartidas = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(NS + "si"):
            compartidas.append("".join(t.text or "" for t in si.iter(NS + "t")))
    libro = ET.fromstring(z.read("xl/workbook.xml"))
    rels = {r.get("Id"): r.get("Target") for r in
            ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    hojas = [(h.get("name"), rels.get(h.get(RNS + "id"), "")) for h in libro.iter(NS + "sheet")]
    elegida = hojas[0]
    if hoja:
        for i, (nombre, destino) in enumerate(hojas):
            if nombre == hoja or str(i + 1) == hoja:
                elegida = (nombre, destino)
    destino = elegida[1].lstrip("/")
    destino = destino if destino.startswith("xl/") else "xl/" + destino
    celdas: dict[tuple[int, int], str] = {}
    for c in ET.fromstring(z.read(destino)).iter(NS + "c"):
        ref = c.get("r", "")
        m = re.match(r"([A-Z]+)(\d+)", ref)
        if not m:
            continue
        col = 0
        for letra in m.group(1):
            col = col * 26 + ord(letra) - 64
        fila = int(m.group(2))
        tipo = c.get("t")
        v = c.find(NS + "v")
        if tipo == "s" and v is not None:
            valor = compartidas[int(v.text)]
        elif tipo == "inlineStr":
            valor = "".join(t.text or "" for t in c.iter(NS + "t"))
        elif tipo == "b" and v is not None:
            valor = "TRUE" if v.text == "1" else "FALSE"
        else:
            valor = v.text if v is not None and v.text is not None else ""
            # Excel stores 0.1 as 0.1000000000000000055...: tidy floats
            if re.fullmatch(r"-?\d+\.\d{10,}", valor):
                valor = repr(round(float(valor), 10))
        celdas[(fila, col)] = valor
    if not celdas:
        return [], []
    filas_n = sorted({f for f, _ in celdas})
    cols_n = range(1, max(c for _, c in celdas) + 1)
    tabla = [[celdas.get((f, c), "") for c in cols_n] for f in filas_n]
    return tabla[0], tabla[1:]


# ---------------------------------------------------------------------------
# Numbers
# ---------------------------------------------------------------------------
LIMPIAR = re.compile(r"[\s\u00a0\u202f€$£¥%]|(?<=\d)'(?=\d)")


def numero(texto: str, coma_decimal: bool | None = None) -> float | None:
    """Parse '1.234,5', '1,234.5', '12 %', '−3', '€ 1 200'. None if not a number."""
    t = (texto or "").strip().replace("\u2212", "-")
    if not t:
        return None
    t = LIMPIAR.sub("", t)
    if t.startswith("(") and t.endswith(")"):  # accounting negatives
        t = "-" + t[1:-1]
    if not re.fullmatch(r"[+-]?[\d.,]*\d[\d.,]*([eE][+-]?\d+)?", t):
        return None
    if "," in t and "." in t:
        coma = t.rfind(",") > t.rfind(".")
    elif "," in t:
        partes = t.split(",")
        if coma_decimal is not None:
            coma = coma_decimal
        else:
            # "1,234" or "1,234,567" look like thousands; "12,5" like a decimal
            coma = not (len(partes) > 1 and all(len(x) == 3 for x in partes[1:]) and len(partes[0]) <= 3)
    elif "." in t and coma_decimal and re.fullmatch(r"[+-]?\d{1,3}(\.\d{3})+", t):
        coma = True
    else:
        coma = False
    if coma:
        t = t.replace(".", "").replace(",", ".")
    else:
        t = t.replace(",", "")
    try:
        return float(t)
    except ValueError:
        return None


def columna_coma(valores: list[str]) -> bool | None:
    """Decide the decimal convention of a column from all its values."""
    for v in valores:
        t = LIMPIAR.sub("", v or "")
        if re.search(r",\d{1,2}$|,\d{4,}$", t) or re.search(r"\.\d{3},", t):
            return True
        if re.search(r"\.\d{1,2}$|\.\d{4,}$", t) or re.search(r",\d{3}\.", t):
            return False
    return None


def es_numerica(valores: list[str]) -> bool:
    llenos = [v for v in valores if v.strip() and v.strip() not in ("-", "—", "n/a", "N/A", "NA")]
    if not llenos:
        return False
    coma = columna_coma(llenos)
    return all(numero(v, coma) is not None for v in llenos)


def formato(valor: float, decimales: int | None = None) -> str:
    """Plain number for LaTeX source (siunitx/pgfplots format it later)."""
    if decimales is not None:
        return f"{valor:.{decimales}f}"
    if valor == int(valor) and abs(valor) < 1e15:
        return str(int(valor))
    return repr(round(valor, 10)).rstrip("0").rstrip(".") if "e" not in repr(valor) else repr(valor)
