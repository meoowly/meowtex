#!/usr/bin/env python3
"""meowTeX · bring references in from a reference manager and check how a
document uses them.

  scripts/bib.py import zotero.json library.bib refs.ris --bib references.bib
  scripts/bib.py zotero --list
  scripts/bib.py zotero --collection "Thesis" --bib references.bib
  scripts/bib.py coverage main.tex

import    CSL-JSON (Zotero, Mendeley, Paperpile: "Export > CSL JSON"), .bib
          (Better BibTeX, JabRef, any manager) or .ris (EndNote, Mendeley,
          Zotero, databases). Entries already in --bib (same DOI, or same
          title and year) are skipped; a key already used by another entry
          gets a letter. Keys from the source are kept, so \\cite commands
          written against the manager keep working; CSL-JSON items without a
          citation key get one such as lecun2015deep.
zotero    reads the running Zotero desktop app through its local API
          (Zotero 7 or later: Settings > Advanced > "Allow other applications
          on this computer to communicate with Zotero"). Only localhost is
          contacted. --list shows the collections; --collection NAME imports
          one (with its subcollections' items left out); no --collection
          imports the whole library.
coverage  how the document cites: citations per key, entries cited without
          an entry or never cited, the same work under two keys, entries
          missing required fields or without DOI/URL, sections with prose
          but no citation, one source carrying too much, and the age of the
          sources.

Options:
  --bib FILE          write (append) the entries to FILE; without it they are printed
  --format biblatex   (default) or bibtex, for entries made from CSL-JSON and RIS
  --url URL           Zotero local API (default http://localhost:23119/api)
  --json              machine-readable result

Exit codes: 0 fine, 1 coverage found problems or nothing could be imported,
2 bad input, 3 Zotero not reachable.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doi  # noqa: E402  (CSL -> entry conversion)
import review  # noqa: E402  (document tree, masks, required fields)

doi.TYPES.update({"webpage": ("online", "misc"), "post-weblog": ("online", "misc"),
                  "post": ("online", "misc"), "software": ("software", "misc"),
                  "manuscript": ("unpublished", "unpublished"), "patent": ("patent", "misc")})

# RIS type -> CSL type
RIS_TYPES = {"JOUR": "article-journal", "JFULL": "article-journal", "MGZN": "article-magazine",
             "NEWS": "article-newspaper", "BOOK": "book", "EBOOK": "book", "EDBOOK": "book",
             "CHAP": "chapter", "ECHAP": "chapter", "CONF": "paper-conference",
             "CPAPER": "paper-conference", "THES": "thesis", "RPRT": "report", "ELEC": "webpage",
             "WEB": "webpage", "DATA": "dataset", "COMP": "software", "STAND": "standard",
             "PAT": "patent", "UNPB": "manuscript", "GEN": ""}


# ---------------------------------------------------------------------------
# Reading .bib files with their values
# ---------------------------------------------------------------------------
def parse_bib(text: str) -> list[dict]:
    """[{type, key, fields: {name: value}, text, line}] in file order."""
    out = []
    for mt in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", text):
        type = mt.group(1).lower()
        if type in ("comment", "preamble", "string"):
            continue
        opens = text.find("{", mt.start())
        end = review._brace(text, opens)
        body = text[mt.end():end - 1]
        fields, i = {}, 0
        while True:
            fm = re.compile(r"\s*,?\s*([A-Za-z][\w:-]*)\s*=\s*").match(body, i)
            if not fm:
                break
            j = fm.end()
            if j < len(body) and body[j] == "{":
                k = review._brace(body, j)
                value = body[j + 1:k - 1]
            elif j < len(body) and body[j] == '"':
                k = j + 1
                while k < len(body) and (body[k] != '"' or body[k - 1] == "\\"):
                    k += 1
                value, k = body[j + 1:k], k + 1
            else:
                vm = re.compile(r"[^,}\s]+").match(body, j)
                value, k = (vm.group(0), vm.end()) if vm else ("", j)
            fields[fm.group(1).lower()] = re.sub(r"\s+", " ", value).strip()
            i = k
        out.append({"type": type, "key": mt.group(2), "fields": fields,
                    "text": text[mt.start():end], "line": text.count("\n", 0, mt.start()) + 1})
    return out


def plain(text: str) -> str:
    """Comparable form of a title: no LaTeX, accents, case or punctuation."""
    t = re.sub(r"\\[A-Za-z]+\s*", "", text or "")
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def year_of(fields: dict) -> str:
    mt = re.search(r"\d{4}", fields.get("date") or fields.get("year") or "")
    return mt.group(0) if mt else ""


def identity(fields: dict) -> list[str]:
    ids = []
    d = (fields.get("doi") or "").lower().strip()
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d)
    if d:
        ids.append("doi:" + d)
    t = plain(fields.get("title", ""))
    if len(t) > 12:
        ids.append(f"title:{t}|{year_of(fields)}")
    return ids


# ---------------------------------------------------------------------------
# Sources -> CSL-like dicts or ready .bib entries
# ---------------------------------------------------------------------------
def csl_items(data) -> list[dict]:
    if isinstance(data, dict):
        data = data.get("items", [data])
    items = []
    for d in data:
        d = doi.csl(d)
        issued = d.get("issued") or {}
        if isinstance(issued, dict) and not issued.get("date-parts"):
            mt = re.search(r"(\d{4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?", str(issued.get("raw") or issued.get("literal") or ""))
            if mt:
                d["issued"] = {"date-parts": [[int(g) for g in mt.groups() if g]]}
        if not d.get("citation-key"):
            mt = re.search(r"Citation Key:\s*(\S+)", d.get("note") or "")
            if mt:
                d["citation-key"] = mt.group(1)
        items.append(d)
    return items


def ris_items(text: str) -> list[dict]:
    items, cur = [], None
    for line in text.splitlines():
        mt = re.match(r"^([A-Z][A-Z0-9])  -\s?(.*)$", line.rstrip())
        if not mt:
            continue
        tag, value = mt.group(1), mt.group(2).strip()
        if tag == "TY":
            cur = {"type": RIS_TYPES.get(value, ""), "author": [], "editor": []}
        elif cur is None:
            continue
        elif tag == "ER":
            items.append(cur)
            cur = None
        elif tag in ("AU", "A1"):
            cur["author"].append(person(value))
        elif tag in ("A2", "ED", "A3"):
            cur["editor"].append(person(value))
        elif tag in ("TI", "T1"):
            cur["title"] = value
        elif tag in ("T2", "JO", "JF", "BT", "J2") and "container-title" not in cur:
            cur["container-title"] = value
        elif tag in ("PY", "Y1", "DA") and "issued" not in cur:
            parts = [int(p) for p in re.findall(r"\d+", value)[:3]] if re.match(r"\d{4}", value) else []
            if parts:
                cur["issued"] = {"date-parts": [parts]}
        elif tag == "VL":
            cur["volume"] = value
        elif tag == "IS":
            cur["issue"] = value
        elif tag == "SP":
            cur["page"] = value
        elif tag == "EP" and cur.get("page"):
            cur["page"] += "-" + value
        elif tag == "DO":
            cur["DOI"] = re.sub(r"^https?://(dx\.)?doi\.org/", "", value)
        elif tag == "UR" and "URL" not in cur:
            cur["URL"] = value
        elif tag == "PB":
            cur["publisher"] = value
        elif tag == "CY":
            cur["publisher-place"] = value
        elif tag == "SN":
            cur["ISBN"] = value
        elif tag == "ET":
            cur["edition"] = value
        elif tag == "ID" and value:
            cur["citation-key"] = value if re.fullmatch(r"[\w:.-]+", value) else ""
    return items


def person(text: str) -> dict:
    if "," in text:
        family, given = text.split(",", 1)
        return {"family": family.strip(), "given": given.strip()}
    return {"literal": text.strip()}


def make_entry(d: dict, format: str, used: set) -> tuple[str, str, dict]:
    """CSL dict -> (key, entry text, fields); keeps a citation key from the source."""
    wanted = d.get("citation-key")
    k, text = doi.entry(d, format, used)
    if wanted and re.fullmatch(r"[\w:.+-]+", wanted) and wanted != k:
        used.discard(k)
        final, n = wanted, 0
        while final in used:
            final = wanted + "abcdefghijklmnopqrstuvwxyz"[n % 26]
            n += 1
        used.add(final)
        text = text.replace("{" + k + ",", "{" + final + ",", 1)
        k = final
    return k, text, parse_bib(text)[0]["fields"]


def read_source(path: Path, format: str, used: set) -> list[tuple[str, str, dict, str]]:
    """[(key, text, fields, key in the source)] from one file."""
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    ext = path.suffix.lower()
    if ext in (".json", ".csljson") or raw.lstrip().startswith(("[", "{")):
        items = csl_items(json.loads(raw))
    elif ext == ".ris" or re.search(r"^TY  -", raw, re.M):
        items = ris_items(raw)
    elif ext in (".bib", ".bibtex") or "@" in raw:
        out = []
        for e in parse_bib(raw):
            k, n = e["key"], 0
            while k in used:
                k = e["key"] + "abcdefghijklmnopqrstuvwxyz"[n % 26]
                n += 1
            used.add(k)
            text = e["text"] if k == e["key"] else e["text"].replace("{" + e["key"] + ",", "{" + k + ",", 1)
            out.append((k, text, e["fields"], e["key"]))
        return out
    else:
        raise ValueError(f"{path.name}: not CSL-JSON, .bib or .ris")
    out = []
    for d in items:
        k, text, fields = make_entry(d, format, used)
        out.append((k, text, fields, d.get("citation-key") or k))
    return out


# ---------------------------------------------------------------------------
# Zotero local API
# ---------------------------------------------------------------------------
def zotero_get(url: str):
    req = urllib.request.Request(url, headers={"Zotero-API-Version": "3", "User-Agent": "meowTeX-bib/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def zotero_all(base: str, path: str, params: dict) -> list:
    out, start = [], 0
    while True:
        q = dict(params, limit=100, start=start)
        page = zotero_get(f"{base}/users/0/{path}?" + urllib.parse.urlencode(q))
        if isinstance(page, dict):
            page = page.get("items", [])
        out += page
        if len(page) < 100:
            return out
        start += 100


def zotero_local(url: str) -> bool:
    host = urllib.parse.urlparse(url).hostname or ""
    return host in ("localhost", "127.0.0.1", "::1")


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def write_entries(found: list, args, skipped_from: list) -> dict:
    """Skip what --bib already holds, append the rest; return the summary."""
    existing = Path(args.bib).read_text(encoding="utf-8") if args.bib and Path(args.bib).exists() else ""
    old = parse_bib(existing)
    seen = {i: e["key"] for e in old for i in identity(e["fields"])}
    added, skipped, renamed = [], [], []
    for k, text, fields, source_key in found:
        same = next((seen[i] for i in identity(fields) if i in seen), None)
        if same:
            skipped.append({"key": source_key, "same_as": same})
            continue
        for i in identity(fields):
            seen[i] = k
        if k != source_key:
            renamed.append({"from": source_key, "to": k})
        added.append((k, text))
    if args.bib and added:
        with open(args.bib, "a", encoding="utf-8") as fh:
            if existing and not existing.endswith("\n\n"):
                fh.write("\n" if existing.endswith("\n") else "\n\n")
            fh.write("\n\n".join(t for _, t in added) + "\n")
    result = {"ok": True, "added": [k for k, _ in added], "skipped": skipped + skipped_from}
    if renamed:
        result["renamed"] = renamed
    if args.bib:
        result["bib"] = args.bib
    if not args.bib and not args.json:
        print("\n\n".join(t for _, t in added))
        for r in skipped + skipped_from:
            print(f"% {r['key']}: same work as {r['same_as']}, left out", file=sys.stderr)
    return result


def report_import(result: dict, args) -> int:
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    elif args.bib:
        print(f"Added {len(result['added'])} entries to {args.bib}"
              + (f"; {len(result['skipped'])} left out as the same work" if result["skipped"] else "") + ".")
        for r in result["skipped"]:
            if r["key"] != r["same_as"]:
                print(f"  {r['key']}: same work as {r['same_as']} (cite that key)")
        for r in result.get("renamed", []):
            print(f"  key {r['from']} was taken: written as {r['to']} (update the \\cite commands)")
    return 0 if result["added"] or result["skipped"] else 1


def used_keys(args) -> set:
    if args.bib and Path(args.bib).exists():
        return {e["key"] for e in parse_bib(Path(args.bib).read_text(encoding="utf-8"))}
    return set()


def cmd_import(args) -> int:
    used = used_keys(args)
    found = []
    for f in args.files:
        p = Path(f)
        if not p.exists():
            print(f"{f}: file not found", file=sys.stderr)
            return 2
        try:
            found += read_source(p, args.format, used)
        except (ValueError, json.JSONDecodeError) as e:
            print(f"{f}: {e}", file=sys.stderr)
            return 2
    # the same work twice in the sources themselves
    seen, unique, dup = {}, [], []
    for item in found:
        same = next((seen[i] for i in identity(item[2]) if i in seen), None)
        if same:
            dup.append({"key": item[3], "same_as": same})
            continue
        for i in identity(item[2]):
            seen[i] = item[0]
        unique.append(item)
    return report_import(write_entries(unique, args, dup), args)


def cmd_zotero(args) -> int:
    base = args.url.rstrip("/")
    if not zotero_local(base):
        print("Only a Zotero running on this computer (localhost) is read.", file=sys.stderr)
        return 2
    try:
        collections = zotero_all(base, "collections", {})
        if args.list:
            rows = [{"name": c["data"]["name"], "key": c["key"],
                     "items": c.get("meta", {}).get("numItems")} for c in collections]
            if args.json:
                print(json.dumps({"collections": rows}, ensure_ascii=False))
            else:
                for r in rows:
                    print(f"{r['name']}  ({r['items']} items)" if r["items"] is not None else r["name"])
            return 0
        if args.collection:
            match = [c for c in collections if c["data"]["name"].lower() == args.collection.lower()]
            if not match:
                names = ", ".join(c["data"]["name"] for c in collections) or "none"
                print(f"No collection “{args.collection}”. Collections: {names}.", file=sys.stderr)
                return 2
            items = zotero_all(base, f"collections/{match[0]['key']}/items/top", {"format": "csljson"})
        else:
            items = zotero_all(base, "items/top", {"format": "csljson"})
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        print(f"Zotero is not answering at {base} ({getattr(e, 'reason', e)}). Open Zotero 7 or later "
              "and enable Settings > Advanced > \"Allow other applications on this computer to "
              "communicate with Zotero\"; or export the collection as CSL JSON and use bib.py import.",
              file=sys.stderr)
        return 3
    used = used_keys(args)
    found = []
    for d in csl_items(items):
        if d.get("type") in ("attachment", "note"):
            continue
        k, text, fields = make_entry(d, args.format, used)
        found.append((k, text, fields, d.get("citation-key") or k))
    return report_import(write_entries(found, args, []), args)


# Sections where prose without citations is expected
NO_CITE_SECTIONS = re.compile(r"conclu|acknowledg|abstract|summary|appendix|future|limitation|"
                              r"agradec|resumen|conclus|remerciement|danksagung|ringraziament", re.I)


def cmd_coverage(args) -> int:
    primary = Path(args.document)
    if not primary.exists():
        print(f"{primary}: file not found", file=sys.stderr)
        return 2
    sources = review.load(primary, [], set())
    for f in sources:
        review.parse(f, [])
    citations, bibs, segments = [], [], []   # segments: (section title, words, citations)
    title, words, cites = None, 0, 0
    for f in sources:
        uncommented = "".join(" " if k == "c" else ch for ch, k in zip(f.text, f.mask))
        for mt in re.finditer(r"\\(?:addbibresource(?:\[[^\]]*\])?|bibliography)\{([^}]+)\}", uncommented):
            for b in mt.group(1).split(","):
                b = b.strip()
                bibs.append(f.fpath.parent / (b if b.endswith(".bib") else b + ".bib"))
        visible = review.visible_text(f)
        start = f.body_start if f is sources[0] else 0
        marks = [(m.start(), "section", m.group(1)) for m in
                 re.finditer(r"\\(?:chapter|section)\*?(?:\[[^\]]*\])?\{([^}]*)\}", uncommented)
                 if m.start() >= start]
        marks += [(m.start(), "cite", m.group(1)) for m in review.CITATION.finditer(uncommented)
                  if f.mask[m.start()] != "v" and m.start() >= start]
        pos = start
        for at, kind, value in sorted(marks):
            words += len(review.WORD.findall(visible[pos:at]))
            pos = at
            if kind == "section":
                segments.append((title, words, cites))
                title, words, cites = value.strip(), 0, 0
            else:
                keys = [k.strip() for k in value.split(",") if k.strip()]
                citations += [k for k in keys if k != "*"]
                cites += 1
        words += len(review.WORD.findall(visible[pos:]))
    segments.append((title, words, cites))

    entries = {}
    for b in bibs:
        if b.exists():
            for e in parse_bib(b.read_text(encoding="utf-8", errors="replace")):
                entries.setdefault(e["key"], dict(e, bib=b.name))
    counts: dict[str, int] = {}
    for k in citations:
        counts[k] = counts.get(k, 0) + 1
    result: dict = {"document": str(primary), "bib": [str(b) for b in bibs],
                    "citations": len(citations), "cited": len(counts), "entries": len(entries)}
    result["missing"] = sorted(k for k in counts if k not in entries)
    nocite_all = any(re.search(r"\\nocite\{\s*\*\s*\}", f.text) for f in sources)
    result["uncited"] = [] if nocite_all else [k for k in entries if k not in counts]
    by_id: dict[str, list] = {}
    for k, e in entries.items():
        for i in identity(e["fields"]):
            by_id.setdefault(i, []).append(k)
    groups = []
    for keys in by_id.values():
        if len(keys) > 1 and sorted(keys) not in groups:
            groups.append(sorted(keys))
    result["duplicates"] = groups
    incomplete = {}
    for k, e in entries.items():
        missing = [r.split("|")[0] for r in review.REQUIRED.get(e["type"], [])
                   if not any(e["fields"].get(a) for a in r.split("|"))]
        if missing:
            incomplete[k] = missing
    result["incomplete"] = incomplete
    result["no_link"] = [k for k, e in entries.items() if e["type"] in ("article", "inproceedings")
                         and not any(e["fields"].get(f) for f in ("doi", "url", "eprint"))]
    years = sorted(int(y) for y in (year_of(e["fields"]) for e in entries.values()) if y)
    if years:
        now = datetime.date.today().year
        result["years"] = {"oldest": years[0], "newest": years[-1], "median": years[len(years) // 2],
                           "last_5_years": round(sum(1 for y in years if y > now - 5) / len(years), 2)}
    result["undated"] = [k for k, e in entries.items() if not year_of(e["fields"])]
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:5]
    result["most_cited"] = [{"key": k, "times": n} for k, n in top]
    if citations and len(counts) >= 3 and top[0][1] / len(citations) > 0.25:
        result["concentrated"] = {"key": top[0][0], "share": round(top[0][1] / len(citations), 2)}
    result["sections_without_citations"] = [
        {"section": t, "words": w} for t, w, c in segments
        if t and c == 0 and w >= args.min_words and not NO_CITE_SECTIONS.search(t)]
    result["ok"] = not (result["missing"] or result["duplicates"])

    if args.json:
        print(json.dumps({k: v for k, v in result.items() if v not in ([], {}, None)}, ensure_ascii=False))
    else:
        print(f"{result['citations']} citations of {result['cited']} works; "
              f"{result['entries']} entries in {', '.join(b.name for b in bibs) or 'no .bib'}.")
        lines = [("Cited without an entry", result["missing"]),
                 ("Never cited", result["uncited"]),
                 ("Same work under several keys", [" = ".join(g) for g in result["duplicates"]]),
                 ("Missing required fields", [f"{k}: {', '.join(v)}" for k, v in incomplete.items()]),
                 ("Articles without DOI or URL", result["no_link"]),
                 ("Without a year", result["undated"]),
                 ("Sections with prose but no citation",
                  [f"{s['section']} ({s['words']} words)" for s in result["sections_without_citations"]])]
        for label, items in lines:
            if items:
                print(f"{label}: {', '.join(items)}")
        if "concentrated" in result:
            c = result["concentrated"]
            print(f"One source carries {round(c['share'] * 100)} % of the citations: {c['key']}.")
        if "years" in result:
            y = result["years"]
            print(f"Sources from {y['oldest']} to {y['newest']} (median {y['median']}); "
                  f"{round(y['last_5_years'] * 100)} % from the last five years.")
    return 0 if result["ok"] else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="bib.py", description="Reference manager import and citation coverage.")
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("import", help="CSL-JSON, .bib or .ris files into a .bib")
    p.add_argument("files", nargs="+")
    p = sub.add_parser("zotero", help="read the Zotero desktop app (local API)")
    p.add_argument("--collection")
    p.add_argument("--list", action="store_true")
    p.add_argument("--url", default="http://localhost:23119/api")
    for name in ("import", "zotero"):
        s = sub.choices[name]
        s.add_argument("--bib")
        s.add_argument("--format", choices=["biblatex", "bibtex"], default="biblatex")
        s.add_argument("--json", action="store_true")
    p = sub.add_parser("coverage", help="how the document cites its sources")
    p.add_argument("document")
    p.add_argument("--min-words", type=int, default=150,
                   help="prose length that should carry a citation (default 150)")
    p.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    return {"import": cmd_import, "zotero": cmd_zotero, "coverage": cmd_coverage}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
