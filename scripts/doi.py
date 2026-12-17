#!/usr/bin/env python3
"""meowTeX · bibliography entries from DOIs.

  scripts/doi.py 10.1038/nature14539
  scripts/doi.py https://doi.org/10.1109/CVPR.2016.90 --bib references.bib
  scripts/doi.py --file dois.txt --bib references.bib --format bibtex

Looks each DOI up (doi.org content negotiation, which covers Crossref,
DataCite and other agencies; Crossref's API as a fallback) and writes a
clean entry: braces around acronyms in titles, -- in page ranges, LaTeX
escapes, HTML/JATS markup in titles converted to \\textit and friends, and
a readable key such as lecun2015deep.

Options:
  --bib FILE           append the entries to FILE (skips DOIs already there)
  --file FILE       read DOIs from FILE (one per line, # for comments)
  --format biblatex   (default; for meowtex citations=...) or bibtex (IEEEtran,
                       natbib): journal/year/month instead of journaltitle/date
  --csl FILE           use CSL-JSON or Crossref JSON already downloaded
                       (works offline; also used by the tests)
  --email ADDRESS     sent to Crossref as mailto (its "polite pool"); also
                       read from the MEOW_MAILTO environment variable
  --json               machine-readable result
  --messages es|en|pt  language of the messages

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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preferences import saved_messages  # noqa: E402

AGENT = "meowTeX-doi/1.0 (LaTeX bibliography helper)"

UI = {
    "es": {"no_doi": "«{x}» no parece un DOI (debe empezar por 10.).",
           "red": "No pude consultar {doi}: {e}",
           "not_found": "El DOI {doi} no existe o no tiene metadatos.",
           "already": "{doi} ya está en {bib} (clave {key}); no lo añado.",
           "added": "Añadidas {n} entradas a {bib}.",
           "none": "No hay ningún DOI que buscar."},
    "en": {"no_doi": "“{x}” does not look like a DOI (it must start with 10.).",
           "red": "Could not look up {doi}: {e}",
           "not_found": "DOI {doi} does not exist or has no metadata.",
           "already": "{doi} is already in {bib} (key {key}); skipped.",
           "added": "Added {n} entries to {bib}.",
           "none": "No DOI to look up."},
    "pt": {"no_doi": "«{x}» não parece um DOI (deve começar por 10.).",
           "red": "Não consegui consultar {doi}: {e}",
           "not_found": "O DOI {doi} não existe ou não tem metadados.",
           "already": "{doi} já está em {bib} (chave {key}); não foi adicionado.",
           "added": "{n} entradas adicionadas a {bib}.",
           "none": "Não há nenhum DOI para buscar."},
}

# CSL and Crossref types -> (biblatex, bibtex)
TYPES = {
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
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
STOPWORDS = {"a", "an", "the", "on", "of", "in", "for", "and", "to", "with", "from", "by", "at",
          "el", "la", "los", "las", "un", "una", "de", "del", "en", "y", "para", "por", "con",
          "o", "os", "as", "um", "uma", "do", "da", "dos", "das", "e", "le", "les", "des", "du",
          "der", "die", "das", "und", "ein", "eine", "il", "lo", "gli"}


def normalize_doi(text: str) -> str | None:
    t = text.strip()
    t = re.sub(r"^(?:https?://)?(?:dx\.)?doi\.org/", "", t, flags=re.I)
    t = re.sub(r"^doi:\s*", "", t, flags=re.I)
    t = urllib.parse.unquote(t).strip().rstrip(".")
    return t if re.match(r"^10\.\d{4,9}/\S+$", t) else None


def _get(url: str, accept: str) -> dict:
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def query(doi: str, email: str | None) -> dict:
    """CSL-JSON for the DOI (doi.org first, Crossref API second)."""
    safe = urllib.parse.quote(doi, safe="/")
    errors = []
    try:
        return _get(f"https://doi.org/{safe}", "application/vnd.citationstyles.csl+json")
    except (urllib.error.URLError, ValueError, TimeoutError) as e:
        errors.append(e)
    url = f"https://api.crossref.org/works/{safe}"
    if email:
        url += "?" + urllib.parse.urlencode({"mailto": email})
    try:
        return _get(url, "application/json")
    except (urllib.error.URLError, ValueError, TimeoutError) as e:
        errors.append(e)
    raise errors[-1]


def csl(data: dict) -> dict:
    """Accept CSL-JSON or a Crossref API answer; return CSL-like fields."""
    if "message" in data and isinstance(data["message"], dict):
        data = data["message"]
    d = dict(data)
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
SPECIAL_CHARS = {"&": r"\&", "%": r"\%", "#": r"\#", "$": r"\$", "_": r"\_"}


def escape(text: str) -> str:
    return "".join(SPECIAL_CHARS.get(c, c) for c in text)


def markup(text: str) -> str:
    """HTML/JATS/MathML-ish markup in titles -> LaTeX."""
    t = re.sub(r"\s+", " ", text or "").strip()
    t = re.sub(r"</?(?:jats:)?(?:p|title|sc)[^>]*>", "", t)
    parts = re.split(r"(<[^>]+>)", t)
    output, stack = [], []
    map = {"i": r"\textit{", "italic": r"\textit{", "em": r"\emph{", "b": r"\textbf{", "bold": r"\textbf{",
            "sub": r"\textsubscript{", "inf": r"\textsubscript{", "sup": r"\textsuperscript{"}
    for p in parts:
        mt = re.fullmatch(r"<(/?)(?:jats:|mml:)?([a-z]+)[^>]*>", p, re.I)
        if mt:
            close, name = mt.group(1), mt.group(2).lower()
            if name in map:
                if close:
                    if stack:
                        stack.pop()
                        output.append("}")
                else:
                    stack.append(name)
                    output.append(map[name])
            continue
        output.append(escape(p.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")))
    output += ["}"] * len(stack)
    return "".join(output)


def protect(title: str) -> str:
    """Brace words whose capitals must survive sentence-case styles (DNA, LaTeX, iPhone)."""
    def f(mt):
        w = mt.group(0)
        if sum(1 for c in w if c.isupper()) >= 2 or (w[0].islower() and any(c.isupper() for c in w[1:])):
            return "{" + w + "}"
        return w
    # only outside commands such as \textit
    chunks = re.split(r"(\\[a-z]+\{)", title)
    return "".join(t if t.startswith("\\") else re.sub(r"[A-Za-z][\w-]*", f, t) for t in chunks)


def ascii(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


def names(people: list) -> str:
    output = []
    for p in people or []:
        if p.get("family"):
            name = escape(p["family"])
            if p.get("non-dropping-particle"):
                name = escape(p["non-dropping-particle"]) + " " + name
            if p.get("suffix"):
                name += ", " + escape(p["suffix"])
            output.append(name + (", " + escape(p["given"]) if p.get("given") else ""))
        elif p.get("literal") or p.get("name"):
            output.append("{" + escape(p.get("literal") or p.get("name")) + "}")
    return " and ".join(output)


def date(d: dict) -> tuple[int | None, int | None, int | None]:
    parts = ((d.get("issued") or {}).get("date-parts") or [[None]])[0] + [None, None]
    try:
        return tuple(int(x) if x is not None else None for x in parts[:3])  # type: ignore
    except (TypeError, ValueError):
        return (None, None, None)


def key(d: dict, used: set) -> str:
    authors = d.get("author") or d.get("editor") or []
    base = "anon"
    if authors:
        base = authors[0].get("family") or authors[0].get("literal") or authors[0].get("name") or "anon"
    base = re.sub(r"[^a-z]", "", ascii(base).lower()) or "anon"
    year = date(d)[0] or ""
    word = ""
    for w in re.findall(r"[^\W\d_]+", re.sub(r"<[^>]+>", "", d.get("title") or "")):
        if w.lower() not in STOPWORDS:
            word = re.sub(r"[^a-z]", "", ascii(w).lower())
            if word:
                break
    k = f"{base}{year}{word}"
    final, n = k, 0
    while final in used:
        final = k + "abcdefghijklmnopqrstuvwxyz"[n % 26]
        n += 1
    used.add(final)
    return final


def entry(d: dict, format: str, used: set) -> tuple[str, str]:
    csl_type = d.get("type", "")
    bl, bt = TYPES.get(csl_type, ("misc", "misc"))
    type = bl if format == "biblatex" else bt
    k = key(d, used)
    year, month, day = date(d)
    fields: list[tuple[str, str]] = []

    def put(name, value):
        if value not in (None, "", []):
            fields.append((name, str(value)))

    put("author", names(d.get("author")))
    if type in ("incollection", "book") or not d.get("author"):
        put("editor", names(d.get("editor")))
    title = markup(d.get("title") or "")
    if d.get("subtitle"):
        title += ": " + markup(d["subtitle"])
    put("title", protect(title))
    container = markup(d.get("container-title") or "")
    if type == "article":
        put("journaltitle" if format == "biblatex" else "journal", container)
    elif type in ("inproceedings", "incollection"):
        put("booktitle", container)
    put("volume", d.get("volume"))
    put("number", d.get("issue") or (d.get("number") if type in ("report", "techreport") else None))
    page = d.get("page") or d.get("article-number")
    if page:
        put("pages", re.sub(r"\s*[-–—]+\s*", "--", str(page)))
    editorial = escape(d.get("publisher") or "")
    if type in ("report", "techreport", "thesis", "phdthesis"):
        put("institution" if type != "phdthesis" else "school", editorial)
    elif type in ("online", "misc", "dataset") and format == "bibtex":
        put("howpublished", editorial)
    elif type != "article":
        put("publisher", editorial)
    if type in ("book", "incollection", "inproceedings"):
        put("location" if format == "biblatex" else "address", escape(d.get("publisher-place") or ""))
        put("isbn", d.get("ISBN"))
        put("edition", d.get("edition"))
    if format == "biblatex":
        if year:
            put("date", f"{year}" + (f"-{month:02d}" if month else "") + (f"-{day:02d}" if month and day else ""))
    else:
        put("year", year)
        if month:
            fields.append(("month", MONTHS[month - 1]))
    put("doi", d.get("DOI"))
    if type in ("online", "misc", "dataset"):
        put("url", d.get("URL") or (f"https://doi.org/{d['DOI']}" if d.get("DOI") else ""))
    width = max(len(c) for c, _ in fields) if fields else 0
    lines = [f"@{type}{{{k},"]
    for c, v in fields:
        value = v if c == "month" else "{" + v + "}"
        lines.append(f"  {c.ljust(width)} = {value},")
    lines[-1] = lines[-1].rstrip(",")
    lines.append("}")
    return k, "\n".join(lines)


def language(arg: str | None) -> str:
    cand = arg or os.environ.get("MEOW_LANG") or saved_messages() or os.environ.get("LANG", "es")[:2]
    return cand if cand in UI else ("en" if cand not in ("es", "pt", "gl", "ca") else "es")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="doi.py", description="Crea entradas BibTeX/biblatex a partir de DOIs.")
    ap.add_argument("dois", nargs="*", help="DOIs o enlaces https://doi.org/...")
    ap.add_argument("--file")
    ap.add_argument("--bib")
    ap.add_argument("--format", choices=["biblatex", "bibtex"], default="biblatex")
    ap.add_argument("--csl", action="append", help="CSL-JSON o JSON de Crossref ya descargado (repetible)")
    ap.add_argument("--email", default=os.environ.get("MEOW_MAILTO"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--messages", choices=sorted(UI))
    args = ap.parse_args(argv)
    ui = UI[language(args.messages)]

    requested = list(args.dois)
    if args.file:
        for line in Path(args.file).read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line:
                requested.append(line)

    records: list[dict] = []
    for fpath in args.csl or []:
        data = json.loads(Path(fpath).read_text(encoding="utf-8"))
        for d in (data if isinstance(data, list) else [data]):
            records.append(csl(d))
    failures = 0
    for p in requested:
        doi = normalize_doi(p)
        if not doi:
            print(ui["no_doi"].format(x=p), file=sys.stderr)
            failures += 1
            continue
        try:
            records.append(csl(query(doi, args.email)))
        except urllib.error.HTTPError as e:
            msg = ui["not_found"].format(doi=doi) if e.code == 404 else ui["red"].format(doi=doi, e=e)
            print(msg, file=sys.stderr)
            failures += 1
        except (urllib.error.URLError, ValueError, TimeoutError, OSError) as e:
            print(ui["red"].format(doi=doi, e=getattr(e, "reason", e)), file=sys.stderr)
            failures += 1
    if not records:
        if not failures:
            print(ui["none"], file=sys.stderr)
        return 1

    existing = ""
    if args.bib and Path(args.bib).exists():
        existing = Path(args.bib).read_text(encoding="utf-8")
    used = set(re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", existing))
    # map DOI -> key of the entry that holds it
    previous_dois = {}
    for m in re.finditer(r"@\w+\s*\{\s*([^,\s]+)\s*,([\s\S]*?)\n\}", existing):
        md = re.search(r"\bdoi\s*=\s*[{\"]([^}\"]+)", m.group(2), re.I)
        if md:
            previous_dois[md.group(1).strip().lower()] = m.group(1)

    new, result = [], []
    for d in records:
        doi = (d.get("DOI") or "").lower()
        if args.bib and doi and doi in previous_dois:
            print(ui["already"].format(doi=d.get("DOI"), bib=args.bib, key=previous_dois[doi]), file=sys.stderr)
            result.append({"doi": d.get("DOI"), "key": previous_dois[doi], "nueva": False})
            continue
        k, text = entry(d, args.format, used)
        new.append(text)
        result.append({"doi": d.get("DOI"), "key": k, "nueva": True, "entry": text})

    if args.bib:
        if new:
            with open(args.bib, "a", encoding="utf-8") as fh:
                if existing and not existing.endswith("\n\n"):
                    fh.write("\n" if existing.endswith("\n") else "\n\n")
                fh.write("\n\n".join(new) + "\n")
        if not args.json:
            print(ui["added"].format(n=len(new), bib=args.bib))
    if args.json:
        print(json.dumps({"entries": result, "failures": failures}, ensure_ascii=False, indent=2))
    elif not args.bib:
        print("\n\n".join(new))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
