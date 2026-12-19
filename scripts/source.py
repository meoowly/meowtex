#!/usr/bin/env python3
"""meowTeX · read long source PDFs cheaply (books, papers, manuals).

Before summarising a 500-page book or making a cheat sheet from it, look at
its structure, then read only the pages you need, as plain text:

  scripts/source.py outline book.pdf            pages, metadata, chapters, cost estimate
  scripts/source.py length --kind cheatsheet --pdf book.pdf   default output length
  scripts/source.py chunks book.pdf --kind study            page ranges for subagents
  scripts/source.py text book.pdf --pages 12-30 [--layout] [-o part.txt]
  scripts/source.py find book.pdf "entropy" "Carnot"        pages that mention a term
  scripts/source.py visual book.pdf [--pages 40-60]         pages worth seeing as images
  scripts/source.py render book.pdf --pages 41,57 [--dpi 100]
  scripts/source.py cache [--clear]

The text of a PDF is extracted once (pdftotext) and kept in a cache keyed by
the file's content, so later edits and questions never extract it again.
The cache lives in $MEOWTEX_CACHE or ~/.cache/meowtex/sources.

Every command accepts --json. Pages use the same syntax as pdf.py:
1-3,7,10-z (z is the last page, r2 the one before it).

Tools: poppler-utils (pdfinfo, pdftotext, pdftohtml, pdfimages, pdftoppm).
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pdf as pdfops  # noqa: E402

UI = {"not_found": "{x} does not exist.",
      "missing": "{h} is missing. Install poppler-utils: apt install poppler-utils · brew install poppler.",
      "encrypted": "{x} is password protected: run pdf.py unprotect first.",
      "no_text": "{x} has no text layer (scanned?): use transcribe.py, or render only the pages you need.",
      "kind": "Unknown kind {x}. Use one of: {kinds}."}

# Rough cost model. Plain text costs about one token per 4 characters of
# Latin script; CJK characters cost about one each. A page seen as an image
# costs roughly (width x height) / 750 tokens at the rendered size.
CHARS_PER_TOKEN = 4

# Default output length for each kind of derived document. `pages` is a
# function of the source's pages and chapters; `words_per_page` is what a
# page of that kind holds (dense formats hold more).
KINDS = {
    "cheatsheet": {
        "template": "cheatsheet", "style": "dense: formulas, definitions, tables, no prose",
        "words_per_page": 900, "ask": False,
        "rule": "1 page per chapter or topic, 2 for a whole book; the format fixes it"},
    "exam-sheet": {
        "template": "cheatsheet-exam", "style": "dense: everything must fit the allowed sheets",
        "words_per_page": 1100, "ask": False,
        "rule": "exactly the sheets the exam allows (1 if not said)"},
    "refcard": {
        "template": "refcard", "style": "dense: commands, shortcuts, syntax",
        "words_per_page": 800, "ask": False, "rule": "1-2 pages"},
    "abstract": {
        "template": None, "style": "one paragraph of prose",
        "words_per_page": 450, "ask": False, "rule": "150-300 words"},
    "executive": {
        "template": "one-pager", "style": "prose for decisions: conclusions first, key figures, recommendations",
        "words_per_page": 450, "ask": False, "rule": "1 page up to 50 source pages, 2 above"},
    "one-pager": {
        "template": "one-pager", "style": "prose and a few key figures",
        "words_per_page": 450, "ask": False, "rule": "1 page"},
    "study": {
        "template": "notes", "style": "prose that explains, with the key formulas and examples",
        "words_per_page": 500, "ask": True,
        "rule": "about 1 page per chapter, at most 15 % of the source and 30 pages"},
    "notes": {
        "template": "notes", "style": "complete notes: explanations, derivations, worked examples",
        "words_per_page": 500, "ask": True,
        "rule": "5-10 % of the source pages (at least 3)"},
    "slides": {
        "template": "presentation", "style": "one idea per slide, few words",
        "words_per_page": 40, "ask": True,
        "rule": "2-3 slides per chapter (8-30 slides)"},
}


class Failure(Exception):
    def __init__(self, msg: str, code: int = 1):
        super().__init__(msg)
        self.code = code


def need(tool: str) -> None:
    if not shutil.which(tool):
        raise Failure(UI["missing"].format(h=tool), 2)


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                       errors="replace")
    if p.returncode != 0:
        if "password" in p.stderr.lower():
            raise Failure(UI["encrypted"].format(x=cmd[-2] if cmd[-1] == "-" else cmd[-1]), 2)
        raise Failure(f"{cmd[0]} failed:\n{p.stderr.strip()[-1500:]}")
    return p.stdout


def tokens(text: str) -> int:
    """Approximate tokens of a text once whitespace runs are collapsed."""
    text = re.sub(r"\s+", " ", text).strip()
    cjk = sum(1 for c in text if "\u3000" <= c <= "\u9fff" or "\uac00" <= c <= "\ud7af")
    return math.ceil((len(text) - cjk) / CHARS_PER_TOKEN) + cjk


def fold(text: str) -> str:
    """Lower case without accents, for searching."""
    return "".join(c for c in unicodedata.normalize("NFD", text.lower())
                   if not unicodedata.combining(c))


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
def cache_root() -> Path:
    env = os.environ.get("MEOWTEX_CACHE")
    base = Path(env) if env else Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "meowtex"
    return base / "sources"


class Source:
    """A PDF and its cache folder (text per page, outline, renders)."""

    def __init__(self, path: str):
        self.pdf = Path(path).resolve()
        if not self.pdf.is_file():
            raise Failure(UI["not_found"].format(x=path), 2)
        need("pdfinfo")
        h = hashlib.sha256()
        with open(self.pdf, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        self.key = h.hexdigest()[:16]
        self.dir = cache_root() / self.key
        self.dir.mkdir(parents=True, exist_ok=True)
        self._info = None

    def load(self, name: str):
        f = self.dir / name
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None

    def save(self, name: str, data) -> None:
        tmp = self.dir / (name + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.dir / name)

    def info(self) -> dict:
        if self._info is None:
            self._info = self.load("info.json")
        if self._info is None:
            d = pdfops.info_pdf(self.pdf)
            if d.get("encrypted") and not d.get("pages"):
                raise Failure(UI["encrypted"].format(x=self.pdf.name), 2)
            self._info = {k: d.get(k) for k in ("pages", "title", "author", "page_size", "bytes")}
            self._info["file"] = self.pdf.name
            self.save("info.json", self._info)
        return self._info

    @property
    def pages(self) -> int:
        return int(self.info().get("pages") or 0)

    def text(self, layout: bool = False) -> list[str]:
        """Text of every page (index 0 = page 1), extracted once."""
        name = "text-layout.json" if layout else "text.json"
        cached = self.load(name)
        if cached is not None:
            return cached
        need("pdftotext")
        cmd = ["pdftotext", "-enc", "UTF-8"] + (["-layout"] if layout else []) + [str(self.pdf), "-"]
        pages = run(cmd).split("\f")
        pages = (pages + [""] * self.pages)[:self.pages]
        if not layout:
            # Plain mode: drop trailing spaces and runs of blank lines.
            pages = [re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+\n", "\n", p)).strip() for p in pages]
        self.save(name, pages)
        return pages

    def outline(self) -> list[dict]:
        cached = self.load("outline.json")
        if cached is not None:
            return cached
        items = bookmarks(self.pdf, self.pages)
        source = "bookmarks"
        if not items:
            items, source = headings(self.text()), "headings"
        ranges(items, self.pages)
        data = {"source": source if items else "none", "items": items}
        self.save("outline.json", data)
        return data

    def select(self, spec: str | None) -> list[int]:
        if not spec:
            return list(range(1, self.pages + 1))
        spec = pdfops.check_pages(spec, pdfops.UI)
        return pdfops.expand(spec, self.pages, pdfops.UI)


# ---------------------------------------------------------------------------
# Structure
# ---------------------------------------------------------------------------
def bookmarks(pdf: Path, total: int) -> list[dict]:
    """PDF bookmarks with level and start page, via pdftohtml -xml (poppler)."""
    if not shutil.which("pdftohtml") or total == 0:
        return []
    p = subprocess.run(["pdftohtml", "-xml", "-stdout", "-i", "-q", "-f", "1", "-l", "1", str(pdf)],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace")
    items, level = [], 0
    for m in re.finditer(r'<outline>|</outline>|<item(?:\s+page="(\d+)")?>(.*?)</item>', p.stdout, re.S):
        tag = m.group(0)
        if tag == "<outline>":
            level += 1
        elif tag == "</outline>":
            level -= 1
        elif m.group(1):
            title = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
            items.append({"level": level - 1, "title": re.sub(r"\s+", " ", title), "start": int(m.group(1))})
    return items


HEADING = re.compile(
    r"^(chapter|chap\.|cap[ií]tulo|chapitre|kapitel|capitolo|hoofdstuk|глава|part|parte|partie|teil|"
    r"unit|unidad|lesson|lecci[oó]n|lecture|tema|module|m[oó]dulo)\s+([0-9]+|[ivxlcdm]+|[a-z])\b[.:]?\s*(.*)$",
    re.I)


def headings(pages: list[str]) -> list[dict]:
    """Fallback for PDFs without bookmarks: "Chapter 3"-style lines at the top of a page."""
    items, seen = [], set()
    for i, text in enumerate(pages, 1):
        lines = [l.strip() for l in text.splitlines() if l.strip()][:6]
        for j, line in enumerate(lines):
            m = HEADING.match(line)
            if not m or len(line) > 90:
                continue
            title = m.group(3).strip()
            if not title and j + 1 < len(lines) and len(lines[j + 1]) <= 90:
                title = lines[j + 1]
            word = m.group(1).lower()
            ident = (fold(word), m.group(2).lower())
            if ident in seen:
                break  # a running head repeating the chapter, not a new one
            seen.add(ident)
            level = 0 if word in ("part", "parte", "partie", "teil") else 1
            items.append({"level": level - 1, "title": f"{m.group(1)} {m.group(2)}" + (f": {title}" if title else ""),
                          "start": i})
            break
    if items and min(it["level"] for it in items) == 1:
        for it in items:
            it["level"] -= 1
    return items


def ranges(items: list[dict], total: int) -> None:
    """End page of each item: the page before the next item at its level or above."""
    for k, it in enumerate(items):
        end = total
        for nxt in items[k + 1:]:
            if nxt["level"] <= it["level"]:
                end = max(it["start"], nxt["start"] - 1)
                break
        it["end"] = end


PART = re.compile(r"^(part|parte|partie|teil|[IVXLC]+\b)", re.I)


def chapters(items: list[dict]) -> int:
    """Number of chapters: top-level items, or their children when the top
    level is made of parts ("Part I", "II Inference")."""
    top = [it for it in items if it["level"] == 0]
    if len(top) <= 1 or sum(bool(PART.match(it["title"])) for it in top) >= len(top) / 2:
        kids = [it for it in items if it["level"] == 1]
        return len(kids) or len(top)
    return len(top)


def span(pages: list[int]) -> str:
    """[1,2,3,7] -> '1-3,7'."""
    out, k = [], 0
    while k < len(pages):
        j = k
        while j + 1 < len(pages) and pages[j + 1] == pages[j] + 1:
            j += 1
        out.append(str(pages[k]) if j == k else f"{pages[k]}-{pages[j]}")
        k = j + 1
    return ",".join(out)


# ---------------------------------------------------------------------------
# Length
# ---------------------------------------------------------------------------
def length(kind: str, pages: int, chapters: int = 0) -> dict:
    if kind not in KINDS:
        raise Failure(UI["kind"].format(x=kind, kinds=", ".join(KINDS)), 2)
    k = KINDS[kind]
    chapters = chapters or max(1, round(pages / 25))
    if kind == "cheatsheet":
        lo, hi = (1, 1) if pages <= 60 or chapters <= 1 else (2, 2)
    elif kind in ("exam-sheet", "one-pager"):
        lo = hi = 1
    elif kind == "refcard":
        lo, hi = (1, 1) if pages <= 60 else (2, 2)
    elif kind == "abstract":
        lo = hi = 1
    elif kind == "executive":
        lo = hi = 1 if pages <= 50 else 2
    elif kind == "study":
        # About a page per chapter, but never more than ~15 % of the source.
        hi = max(1, min(30, chapters, round(pages * 0.15)))
        lo = max(1, min(hi, round(hi * 0.75)))
    elif kind == "notes":
        lo, hi = max(3, round(pages * 0.05)), max(3, round(pages * 0.10))
    else:  # slides
        lo, hi = min(30, max(8, chapters * 2)), min(30, max(8, chapters * 3))
    words = 300 if kind == "abstract" else hi * k["words_per_page"]
    unit = "slides" if kind == "slides" else "pages"
    return {"kind": kind, "template": k["template"], "style": k["style"], "rule": k["rule"],
            "source_pages": pages, "chapters": chapters, "min": lo, "max": hi, "unit": unit,
            "target_words": words,
            # Ask once only when the range is wide and the source is long.
            "ask_if_unspecified": bool(k["ask"] and pages > 40 and hi >= 4)}


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def cmd_outline(a, res) -> str:
    s = Source(a.input)
    info = s.info()
    text = s.text()
    per_page = [tokens(t) for t in text]
    blank = [i for i, t in enumerate(text, 1) if len(re.sub(r"\s", "", t)) < 80]
    ol = s.outline()
    items = [it for it in ol["items"] if it["level"] < a.depth]
    for it in items:
        it["tokens"] = sum(per_page[it["start"] - 1:it["end"]])
    total = sum(per_page)
    res.update(file=info["file"], pages=s.pages, title=info.get("title") or "",
               author=info.get("author") or "", text_tokens=total,
               pages_without_text=len(blank), outline_source=ol["source"], outline=items,
               cache=str(s.dir))
    # Scanned PDFs have (almost) no text on most pages; a few blank pages are normal.
    if s.pages and total / s.pages < 20 and len(blank) > s.pages * 0.5:
        res["warning"] = UI["no_text"].format(x=info["file"])
    lines = [f"{info['file']}: {s.pages} pages, ~{total:,} tokens of text"
             + (f", {len(blank)} pages without text" if blank else "")]
    if info.get("title"):
        lines.append(f"  title: {info['title']}")
    lines.append(f"  outline ({ol['source']}):")
    for it in items:
        lines.append(f"  {'  ' * it['level']}{it['start']}-{it['end']}  {it['title']}  (~{it['tokens']:,} tk)")
    if not items:
        lines.append("    none: use find, or chunks by page windows")
    if res.get("warning"):
        lines.append(res["warning"])
    return "\n".join(lines)


def cmd_text(a, res) -> str:
    s = Source(a.input)
    text = s.text(a.layout)
    pages = s.select(a.pages)
    parts = [f"=== page {i} ===\n{text[i - 1]}" for i in pages]
    out = "\n\n".join(parts) + "\n"
    res.update(pages=span(pages), tokens=tokens(out))
    if a.output:
        Path(a.output).parent.mkdir(parents=True, exist_ok=True)
        Path(a.output).write_text(out, encoding="utf-8")
        res["output"] = str(Path(a.output).resolve())
        return f"{len(pages)} pages (~{res['tokens']:,} tokens) written to {a.output}"
    if a.json:
        res["text"] = out
    return out.rstrip("\n")


def cmd_find(a, res) -> str:
    s = Source(a.input)
    text = s.text()
    terms = [fold(t) for t in a.terms]
    hits = []
    for i, page in enumerate(text, 1):
        flat = re.sub(r"\s+", " ", page)
        low = fold(flat)
        counts = [low.count(t) for t in terms]
        if (all if a.all else any)(counts):
            pos = min(low.find(t) for t, c in zip(terms, counts) if c)
            snippet = flat[max(0, pos - 60):pos + 80].strip()
            hits.append({"page": i, "count": sum(counts), "snippet": snippet})
    shown = sorted(hits, key=lambda h: -h["count"])[:a.max] if a.top else hits[:a.max]
    res.update(pages=span([h["page"] for h in hits]), matches=len(hits), hits=shown)
    lines = [f"{len(hits)} pages: {res['pages'] or '-'}"]
    lines += [f"  p.{h['page']} ({h['count']}): …{h['snippet']}…" for h in shown]
    return "\n".join(lines)


MATH = re.compile(r"[∑∏∫∮√∞≤≥≠≈≡∝∂∇±×÷→←↔⇒⇔∈∉⊂⊆∪∩∀∃∅αβγδεζηθλμνξπρστφχψωΓΔΘΛΞΠΣΦΨΩ"
                  r"\U0001D400-\U0001D7FF]")
CAPTION = re.compile(r"^\s*(figure|fig\.|figura|abbildung|рис\.?|图|図)\s*\d", re.I | re.M)
TABLE = re.compile(r"^\s*(table|tabla|tableau|tabelle|tabella|tabela)\s*\d", re.I | re.M)


def images_per_page(pdf: Path) -> dict[int, int]:
    """Count of raster images bigger than an icon on each page (pdfimages -list)."""
    if not shutil.which("pdfimages"):
        return {}
    p = subprocess.run(["pdfimages", "-list", str(pdf)], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, text=True, errors="replace")
    count: dict[int, int] = {}
    for line in p.stdout.splitlines()[2:]:
        f = line.split()
        if len(f) > 4 and f[0].isdigit() and f[3].isdigit() and f[4].isdigit():
            if f[2] in ("image", "stencil") and int(f[3]) * int(f[4]) >= 120 * 120:
                count[int(f[0])] = count.get(int(f[0]), 0) + 1
    return count


def cmd_visual(a, res) -> str:
    s = Source(a.input)
    text = s.text()
    cached = s.load("images.json")
    if cached is None:
        cached = {str(k): v for k, v in images_per_page(s.pdf).items()}
        s.save("images.json", cached)
    pages = []
    for i in s.select(a.pages):
        t = text[i - 1]
        chars = len(re.sub(r"\s", "", t))
        why = []
        scanned = chars < 80 and bool(cached.get(str(i)))
        if scanned:
            # No text but images: a scanned page or a full-page picture.
            # Blank and nearly blank pages (versos, part pages) are skipped.
            why.append("image without text (scanned?)")
        n_math = len(MATH.findall(t))
        if n_math >= 12 and n_math / max(chars, 1) > 0.01:
            why.append(f"maths ({n_math} symbols)")
        if cached.get(str(i)) and not scanned:
            why.append(f"{cached[str(i)]} images")
        if CAPTION.search(t):
            why.append("figure")
        if TABLE.search(t):
            why.append("table (try text --layout first)")
        if why:
            pages.append({"page": i, "reasons": why})
    res.update(pages=pages, render=span([p["page"] for p in pages if p["reasons"] != ["table (try text --layout first)"]]))
    if not pages:
        return "No page needs to be seen as an image: the text is enough."
    lines = [f"{len(pages)} pages may need an image (render only those that matter):"]
    lines += [f"  p.{p['page']}: {', '.join(p['reasons'])}" for p in pages[:a.max]]
    if len(pages) > a.max:
        lines.append(f"  … and {len(pages) - a.max} more (--json for all)")
    return "\n".join(lines)


def cmd_render(a, res) -> str:
    need("pdftoppm")
    s = Source(a.input)
    target = Path(a.output).resolve() if a.output else s.dir / f"render-{a.dpi}{'-gray' if a.gray else ''}"
    target.mkdir(parents=True, exist_ok=True)
    files = []
    for i in s.select(a.pages):
        base = target / f"p{i:04d}"
        png = base.with_suffix(".png")
        if not png.exists():
            cmd = ["pdftoppm", "-png", "-r", str(a.dpi), "-f", str(i), "-l", str(i), "-singlefile"]
            if a.gray:
                cmd.append("-gray")
            subprocess.run(cmd + [str(s.pdf), str(base)], check=True)
        files.append(str(png))
    res.update(images=files, dpi=a.dpi)
    return "\n".join(files)


def cmd_length(a, res) -> str:
    pages, chapters = a.pages, a.chapters
    if a.pdf:
        s = Source(a.pdf)
        pages = s.pages
        if not chapters:
            chapters = globals()["chapters"](s.outline()["items"])
    if not pages:
        raise Failure("Give --pages N or --pdf FILE.", 2)
    d = length(a.kind, pages, chapters)
    res.update(d)
    size = f"{d['min']}" if d["min"] == d["max"] else f"{d['min']}-{d['max']}"
    msg = (f"{a.kind}: {size} {d['unit']} (~{d['target_words']:,} words) from {pages} pages; "
           f"rule: {d['rule']}.\n  style: {d['style']}"
           + (f"\n  template: {d['template']}" if d["template"] else ""))
    if d["ask_if_unspecified"]:
        msg += "\n  The person did not give a length and the range is wide: ask once, with 2-3 options."
    return msg


def cmd_chunks(a, res) -> str:
    s = Source(a.input)
    text = s.text()
    per_page = [tokens(t) for t in text]
    ol = s.outline()["items"]
    cost = lambda i, j: sum(per_page[i - 1:j])  # noqa: E731

    def windows(title: str, i: int, j: int) -> list:
        out, start, part = [], i, 1
        while start <= j:
            end = start
            while end < j and cost(start, end + 1) <= a.max_tokens:
                end += 1
            out.append([f"{title} ({part})" if (i, j) != (start, end) else title, start, end])
            start, part = end + 1, part + 1
        return out

    def split(title: str, i: int, j: int, level: int) -> list:
        """A section that fits is one piece; a larger one splits into its
        subsections (recursively), and only then into page windows."""
        if cost(i, j) <= a.max_tokens:
            return [[title, i, j]]
        kids = []
        for it in ol:
            if it["level"] == level + 1 and i <= it["start"] <= j:
                if kids and kids[-1]["start"] == it["start"]:
                    # Subsections that start on the same page go together.
                    kids[-1] = dict(kids[-1], title=kids[-1]["title"] + " + " + it["title"])
                else:
                    kids.append(it)
        if not kids:
            return windows(title, i, j)
        out = []
        if kids[0]["start"] > i:
            out += windows(title, i, kids[0]["start"] - 1)
        for k, it in enumerate(kids):
            end = kids[k + 1]["start"] - 1 if k + 1 < len(kids) else j
            out += split(it["title"], it["start"], max(it["start"], end), level + 1)
        return out

    top = [it for it in ol if it["level"] == 0]
    pieces = []
    if top and top[0]["start"] > 1:
        pieces += windows("Front matter", 1, top[0]["start"] - 1)
    for k, it in enumerate(top):
        end = top[k + 1]["start"] - 1 if k + 1 < len(top) else s.pages
        pieces += split(it["title"], it["start"], max(it["start"], end), 0)
    if not top:
        pieces = windows("Pages", 1, s.pages)
    chunks = []
    for p in pieces:
        if chunks and cost(chunks[-1][1], p[2]) <= a.max_tokens and chunks[-1][2] + 1 == p[1]:
            chunks[-1][0] += " + " + p[0]
            chunks[-1][2] = p[2]
        else:
            chunks.append(p)
    total = sum(per_page) or 1
    target = length(a.kind, s.pages, chapters(ol))["target_words"] if a.kind else None
    out = []
    for n, (title, i, j) in enumerate(chunks, 1):
        c = {"n": n, "title": title, "pages": f"{i}-{j}", "tokens": cost(i, j)}
        if target:
            # Notes are ~3x the final text so the merge has room to choose.
            # Never more than the chunk itself (~0.75 words per token).
            c["notes_words"] = int(min(max(120, round(target * 3 * c["tokens"] / total, -1)),
                                       max(60, round(c["tokens"] * 0.75, -1))))
        out.append(c)
    res.update(chunks=out, total_tokens=sum(per_page), target_words=target)
    lines = [f"{len(out)} chunks (≤ {a.max_tokens:,} tokens each), ~{sum(per_page):,} tokens in all:"]
    for c in out:
        lines.append(f"  {c['n']:>2}. pages {c['pages']:<9} ~{c['tokens']:>6,} tk  {c['title'][:70]}"
                     + (f"  → notes ≤ {c['notes_words']} words" if target else ""))
    if len(out) == 1:
        lines.append("  It fits in one reading: no subagents needed.")
    return "\n".join(lines)


def cmd_cache(a, res) -> str:
    root = cache_root()
    entries = [d for d in root.iterdir() if d.is_dir()] if root.exists() else []
    size = sum(f.stat().st_size for d in entries for f in d.rglob("*") if f.is_file())
    if a.clear:
        for d in entries:
            shutil.rmtree(d, ignore_errors=True)
        res.update(cleared=len(entries), bytes=size)
        return f"Cache cleared: {len(entries)} documents, {pdfops.tam(size)}."
    res.update(folder=str(root), documents=len(entries), bytes=size)
    return f"{root}: {len(entries)} documents, {pdfops.tam(size)}."


COMMANDS = {"outline": cmd_outline, "text": cmd_text, "find": cmd_find, "visual": cmd_visual,
            "render": cmd_render, "length": cmd_length, "chunks": cmd_chunks, "cache": cmd_cache}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="meowTeX · read long source PDFs cheaply")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="command", required=True)
    s = sub.add_parser("outline", parents=[common]); s.add_argument("input")
    s.add_argument("--depth", type=int, default=2, help="outline levels to show (default 2)")
    s = sub.add_parser("text", parents=[common]); s.add_argument("input")
    s.add_argument("--pages", required=True); s.add_argument("--layout", action="store_true")
    s.add_argument("-o", "--output")
    s = sub.add_parser("find", parents=[common]); s.add_argument("input"); s.add_argument("terms", nargs="+")
    s.add_argument("--all", action="store_true", help="pages with every term (default: any)")
    s.add_argument("--top", action="store_true", help="sort by number of matches")
    s.add_argument("--max", type=int, default=20)
    s = sub.add_parser("visual", parents=[common]); s.add_argument("input"); s.add_argument("--pages")
    s.add_argument("--max", type=int, default=40)
    s = sub.add_parser("render", parents=[common]); s.add_argument("input")
    s.add_argument("--pages", required=True); s.add_argument("--dpi", type=int, default=100)
    s.add_argument("--gray", action="store_true"); s.add_argument("-o", "--output")
    s = sub.add_parser("length", parents=[common]); s.add_argument("--kind", required=True)
    s.add_argument("--pages", type=int); s.add_argument("--chapters", type=int, default=0)
    s.add_argument("--pdf")
    s = sub.add_parser("chunks", parents=[common]); s.add_argument("input")
    s.add_argument("--max-tokens", type=int, default=25000)
    s.add_argument("--kind", help="also give each chunk a notes budget for this kind of output")
    s = sub.add_parser("cache", parents=[common]); s.add_argument("--clear", action="store_true")
    a = ap.parse_args(argv)

    res: dict = {"ok": False, "command": a.command}
    try:
        msg = COMMANDS[a.command](a, res)
        res["ok"] = True
        code = 0
    except (Failure, pdfops.Failure) as f:
        msg, code = str(f), getattr(f, "code", 1)
        res["message"] = msg
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(msg, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())
