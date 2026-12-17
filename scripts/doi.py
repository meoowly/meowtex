#!/usr/bin/env python3
"""meowTeX · bibliography entries from DOIs.

  scripts/doi.py 10.1038/nature14539
  scripts/doi.py https://doi.org/10.1109/CVPR.2016.90 --bib references.bib
  scripts/doi.py --archivo dois.txt --bib references.bib --formato bibtex

Looks each DOI up (doi.org content negotiation, which covers Crossref,
DataCite and other agencies; Crossref's API as a fallback) and writes a
clean entry: braces around acronyms in titles, -- in page ranges, LaTeX
escapes, HTML/JATS markup in titles converted to \\textit and friends, and
a readable key such as lecun2015deep.

Options:
  --bib FILE           append the entries to FILE (skips DOIs already there)
  --archivo FILE       read DOIs from FILE (one per line, # for comments)
  --formato biblatex   (default; for meowtex citas=...) or bibtex (IEEEtran,
                       natbib): journal/year/month instead of journaltitle/date
  --csl FILE           use CSL-JSON or Crossref JSON already downloaded
                       (works offline; also used by the tests)
  --correo ADDRESS     sent to Crossref as mailto (its "polite pool"); also
                       read from the MEOW_MAILTO environment variable
  --json               machine-readable result
  --mensajes es|en|pt  language of the messages

Needs network access to doi.org (and api.crossref.org for the fallback).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

AGENTE = "meowTeX-doi/1.0 (LaTeX bibliography helper)"

UI = {
    "es": {"no_doi": "«{x}» no parece un DOI (debe empezar por 10.).",
           "red": "No pude consultar {doi}: {e}",
           "no_existe": "El DOI {doi} no existe o no tiene metadatos.",
           "ya": "{doi} ya está en {bib} (clave {clave}); no lo añado.",
           "anadido": "Añadidas {n} entradas a {bib}.",
           "ninguno": "No hay ningún DOI que buscar."},
    "en": {"no_doi": "“{x}” does not look like a DOI (it must start with 10.).",
           "red": "Could not look up {doi}: {e}",
           "no_existe": "DOI {doi} does not exist or has no metadata.",
           "ya": "{doi} is already in {bib} (key {clave}); skipped.",
           "anadido": "Added {n} entries to {bib}.",
           "ninguno": "No DOI to look up."},
    "pt": {"no_doi": "«{x}» não parece um DOI (deve começar por 10.).",
           "red": "Não consegui consultar {doi}: {e}",
           "no_existe": "O DOI {doi} não existe ou não tem metadados.",
           "ya": "{doi} já está em {bib} (chave {clave}); não foi adicionado.",
           "anadido": "{n} entradas adicionadas a {bib}.",
           "ninguno": "Não há nenhum DOI para buscar."},
}

# CSL and Crossref types -> (biblatex, bibtex)
TIPOS = {
    "article-journal": ("article", "article"), "journal-article": ("article", "article"),
    "article-magazine": ("article", "article"), "article-newspaper": ("article", "article"),
    "paper-conference": ("inproceedings", "inproceedings"),
    "proceedings-article": ("inproceedings", "inproceedings"),
    "chapter": ("incollection", "incollection"), "book-chapter": ("incollection", "incollection"),
    "book-section": ("incollection", "incollection"), "book-part": ("incollection", "incollection"),
    "book": ("book", "book"), "monograph": ("book", "book"), "edited-book": ("book", "book"),
    "reference-book": ("book", "book"),
    "report": ("report", "techreport"), "report-component": ("report", "techreport"),
    "thesis": ("thesis", "phdthesis"), "dissertation": ("thesis", "phdthesis"),
    "dataset": ("dataset", "misc"),
    "posted-content": ("online", "misc"), "article": ("online", "misc"),  # preprints
    "standard": ("standard", "misc"),
}
MESES = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
VACIAS = {"a", "an", "the", "on", "of", "in", "for", "and", "to", "with", "from", "by", "at",
          "el", "la", "los", "las", "un", "una", "de", "del", "en", "y", "para", "por", "con",
          "o", "os", "as", "um", "uma", "do", "da", "dos", "das", "e", "le", "les", "des", "du",
          "der", "die", "das", "und", "ein", "eine", "il", "lo", "gli"}


def normalizar_doi(texto: str) -> str | None:
    t = texto.strip()
    t = re.sub(r"^(?:https?://)?(?:dx\.)?doi\.org/", "", t, flags=re.I)
    t = re.sub(r"^doi:\s*", "", t, flags=re.I)
    t = urllib.parse.unquote(t).strip().rstrip(".")
    return t if re.match(r"^10\.\d{4,9}/\S+$", t) else None


def _get(url: str, aceptar: str) -> dict:
    req = urllib.request.Request(url, headers={"Accept": aceptar, "User-Agent": AGENTE})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def consultar(doi: str, correo: str | None) -> dict:
    """CSL-JSON for the DOI (doi.org first, Crossref API second)."""
    seguro = urllib.parse.quote(doi, safe="/")
    errores = []
    try:
        return _get(f"https://doi.org/{seguro}", "application/vnd.citationstyles.csl+json")
    except (urllib.error.URLError, ValueError, TimeoutError) as e:
        errores.append(e)
    url = f"https://api.crossref.org/works/{seguro}"
    if correo:
        url += "?" + urllib.parse.urlencode({"mailto": correo})
    try:
        return _get(url, "application/json")
    except (urllib.error.URLError, ValueError, TimeoutError) as e:
        errores.append(e)
    raise errores[-1]


def csl(datos: dict) -> dict:
    """Accept CSL-JSON or a Crossref API answer; return CSL-like fields."""
    if "message" in datos and isinstance(datos["message"], dict):
        datos = datos["message"]
    d = dict(datos)
    for k in ("title", "container-title", "ISBN", "publisher-place", "subtitle"):
        if isinstance(d.get(k), list):
            d[k] = d[k][0] if d[k] else ""
    if "issued" not in d:
        for k in ("published-print", "published-online", "published", "created"):
            if k in d:
                d["issued"] = d[k]
                break
    return d


# ---------------------------------------------------------------------------
# Text cleaning
# ---------------------------------------------------------------------------
ESPECIALES = {"&": r"\&", "%": r"\%", "#": r"\#", "$": r"\$", "_": r"\_"}


def escapar(texto: str) -> str:
    return "".join(ESPECIALES.get(c, c) for c in texto)


def marcado(texto: str) -> str:
    """HTML/JATS/MathML-ish markup in titles -> LaTeX."""
    t = re.sub(r"\s+", " ", texto or "").strip()
    t = re.sub(r"</?(?:jats:)?(?:p|title|sc)[^>]*>", "", t)
    partes = re.split(r"(<[^>]+>)", t)
    salida, pila = [], []
    mapa = {"i": r"\textit{", "italic": r"\textit{", "em": r"\emph{", "b": r"\textbf{", "bold": r"\textbf{",
            "sub": r"\textsubscript{", "inf": r"\textsubscript{", "sup": r"\textsuperscript{"}
    for p in partes:
        mt = re.fullmatch(r"<(/?)(?:jats:|mml:)?([a-z]+)[^>]*>", p, re.I)
        if mt:
            cerrar, nombre = mt.group(1), mt.group(2).lower()
            if nombre in mapa:
                if cerrar:
                    if pila:
                        pila.pop()
                        salida.append("}")
                else:
                    pila.append(nombre)
                    salida.append(mapa[nombre])
            continue
        salida.append(escapar(p.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")))
    salida += ["}"] * len(pila)
    return "".join(salida)


def proteger(titulo: str) -> str:
    """Brace words whose capitals must survive sentence-case styles (DNA, LaTeX, iPhone)."""
    def f(mt):
        w = mt.group(0)
        if sum(1 for c in w if c.isupper()) >= 2 or (w[0].islower() and any(c.isupper() for c in w[1:])):
            return "{" + w + "}"
        return w
    # only outside commands such as \textit
    trozos = re.split(r"(\\[a-z]+\{)", titulo)
    return "".join(t if t.startswith("\\") else re.sub(r"[A-Za-z][\w-]*", f, t) for t in trozos)


def ascii(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()


def nombres(personas: list) -> str:
    salida = []
    for p in personas or []:
        if p.get("family"):
            nombre = escapar(p["family"])
            if p.get("non-dropping-particle"):
                nombre = escapar(p["non-dropping-particle"]) + " " + nombre
            if p.get("suffix"):
                nombre += ", " + escapar(p["suffix"])
            salida.append(nombre + (", " + escapar(p["given"]) if p.get("given") else ""))
        elif p.get("literal") or p.get("name"):
            salida.append("{" + escapar(p.get("literal") or p.get("name")) + "}")
    return " and ".join(salida)


def fecha(d: dict) -> tuple[int | None, int | None, int | None]:
    partes = ((d.get("issued") or {}).get("date-parts") or [[None]])[0] + [None, None]
    try:
        return tuple(int(x) if x is not None else None for x in partes[:3])  # type: ignore
    except (TypeError, ValueError):
        return (None, None, None)


def clave(d: dict, usadas: set) -> str:
    autores = d.get("author") or d.get("editor") or []
    base = "anon"
    if autores:
        base = autores[0].get("family") or autores[0].get("literal") or autores[0].get("name") or "anon"
    base = re.sub(r"[^a-z]", "", ascii(base).lower()) or "anon"
    anio = fecha(d)[0] or ""
    palabra = ""
    for w in re.findall(r"[^\W\d_]+", re.sub(r"<[^>]+>", "", d.get("title") or "")):
        if w.lower() not in VACIAS:
            palabra = re.sub(r"[^a-z]", "", ascii(w).lower())
            if palabra:
                break
    k = f"{base}{anio}{palabra}"
    final, n = k, 0
    while final in usadas:
        final = k + "abcdefghijklmnopqrstuvwxyz"[n % 26]
        n += 1
    usadas.add(final)
    return final


def entrada(d: dict, formato: str, usadas: set) -> tuple[str, str]:
    tipo_csl = d.get("type", "")
    bl, bt = TIPOS.get(tipo_csl, ("misc", "misc"))
    tipo = bl if formato == "biblatex" else bt
    k = clave(d, usadas)
    anio, mes, dia = fecha(d)
    campos: list[tuple[str, str]] = []

    def poner(nombre, valor):
        if valor not in (None, "", []):
            campos.append((nombre, str(valor)))

    poner("author", nombres(d.get("author")))
    if tipo in ("incollection", "book") or not d.get("author"):
        poner("editor", nombres(d.get("editor")))
    titulo = marcado(d.get("title") or "")
    if d.get("subtitle"):
        titulo += ": " + marcado(d["subtitle"])
    poner("title", proteger(titulo))
    contenedor = marcado(d.get("container-title") or "")
    if tipo == "article":
        poner("journaltitle" if formato == "biblatex" else "journal", contenedor)
    elif tipo in ("inproceedings", "incollection"):
        poner("booktitle", contenedor)
    poner("volume", d.get("volume"))
    poner("number", d.get("issue") or (d.get("number") if tipo in ("report", "techreport") else None))
    pagina = d.get("page") or d.get("article-number")
    if pagina:
        poner("pages", re.sub(r"\s*[-–—]+\s*", "--", str(pagina)))
    editorial = escapar(d.get("publisher") or "")
    if tipo in ("report", "techreport", "thesis", "phdthesis"):
        poner("institution" if tipo != "phdthesis" else "school", editorial)
    elif tipo in ("online", "misc", "dataset") and formato == "bibtex":
        poner("howpublished", editorial)
    elif tipo != "article":
        poner("publisher", editorial)
    if tipo in ("book", "incollection", "inproceedings"):
        poner("location" if formato == "biblatex" else "address", escapar(d.get("publisher-place") or ""))
        poner("isbn", d.get("ISBN"))
        poner("edition", d.get("edition"))
    if formato == "biblatex":
        if anio:
            poner("date", f"{anio}" + (f"-{mes:02d}" if mes else "") + (f"-{dia:02d}" if mes and dia else ""))
    else:
        poner("year", anio)
        if mes:
            campos.append(("month", MESES[mes - 1]))
    poner("doi", d.get("DOI"))
    if tipo in ("online", "misc", "dataset"):
        poner("url", d.get("URL") or (f"https://doi.org/{d['DOI']}" if d.get("DOI") else ""))
    ancho = max(len(c) for c, _ in campos) if campos else 0
    lineas = [f"@{tipo}{{{k},"]
    for c, v in campos:
        valor = v if c == "month" else "{" + v + "}"
        lineas.append(f"  {c.ljust(ancho)} = {valor},")
    lineas[-1] = lineas[-1].rstrip(",")
    lineas.append("}")
    return k, "\n".join(lineas)


def idioma(arg: str | None) -> str:
    cand = arg or os.environ.get("MEOW_LANG") or os.environ.get("LANG", "es")[:2]
    return cand if cand in UI else ("en" if cand not in ("es", "pt", "gl", "ca") else "es")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="doi.py", description="Crea entradas BibTeX/biblatex a partir de DOIs.")
    ap.add_argument("dois", nargs="*", help="DOIs o enlaces https://doi.org/...")
    ap.add_argument("--archivo")
    ap.add_argument("--bib")
    ap.add_argument("--formato", choices=["biblatex", "bibtex"], default="biblatex")
    ap.add_argument("--csl", action="append", help="CSL-JSON o JSON de Crossref ya descargado (repetible)")
    ap.add_argument("--correo", default=os.environ.get("MEOW_MAILTO"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--mensajes", choices=sorted(UI))
    args = ap.parse_args(argv)
    ui = UI[idioma(args.mensajes)]

    pedidos = list(args.dois)
    if args.archivo:
        for linea in Path(args.archivo).read_text(encoding="utf-8").splitlines():
            linea = linea.split("#", 1)[0].strip()
            if linea:
                pedidos.append(linea)

    registros: list[dict] = []
    for ruta in args.csl or []:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
        for d in (datos if isinstance(datos, list) else [datos]):
            registros.append(csl(d))
    fallos = 0
    for p in pedidos:
        doi = normalizar_doi(p)
        if not doi:
            print(ui["no_doi"].format(x=p), file=sys.stderr)
            fallos += 1
            continue
        try:
            registros.append(csl(consultar(doi, args.correo)))
        except urllib.error.HTTPError as e:
            msg = ui["no_existe"].format(doi=doi) if e.code == 404 else ui["red"].format(doi=doi, e=e)
            print(msg, file=sys.stderr)
            fallos += 1
        except (urllib.error.URLError, ValueError, TimeoutError, OSError) as e:
            print(ui["red"].format(doi=doi, e=getattr(e, "reason", e)), file=sys.stderr)
            fallos += 1
    if not registros:
        if not fallos:
            print(ui["ninguno"], file=sys.stderr)
        return 1

    existente = ""
    if args.bib and Path(args.bib).exists():
        existente = Path(args.bib).read_text(encoding="utf-8")
    usadas = set(re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", existente))
    # map DOI -> key of the entry that holds it
    dois_previos = {}
    for m in re.finditer(r"@\w+\s*\{\s*([^,\s]+)\s*,([\s\S]*?)\n\}", existente):
        md = re.search(r"\bdoi\s*=\s*[{\"]([^}\"]+)", m.group(2), re.I)
        if md:
            dois_previos[md.group(1).strip().lower()] = m.group(1)

    nuevas, resultado = [], []
    for d in registros:
        doi = (d.get("DOI") or "").lower()
        if args.bib and doi and doi in dois_previos:
            print(ui["ya"].format(doi=d.get("DOI"), bib=args.bib, clave=dois_previos[doi]), file=sys.stderr)
            resultado.append({"doi": d.get("DOI"), "clave": dois_previos[doi], "nueva": False})
            continue
        k, texto = entrada(d, args.formato, usadas)
        nuevas.append(texto)
        resultado.append({"doi": d.get("DOI"), "clave": k, "nueva": True, "entrada": texto})

    if args.bib:
        if nuevas:
            with open(args.bib, "a", encoding="utf-8") as fh:
                if existente and not existente.endswith("\n\n"):
                    fh.write("\n" if existente.endswith("\n") else "\n\n")
                fh.write("\n\n".join(nuevas) + "\n")
        if not args.json:
            print(ui["anadido"].format(n=len(nuevas), bib=args.bib))
    if args.json:
        print(json.dumps({"entradas": resultado, "fallos": fallos}, ensure_ascii=False, indent=2))
    elif not args.bib:
        print("\n\n".join(nuevas))
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
