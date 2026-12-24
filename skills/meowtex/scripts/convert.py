#!/usr/bin/env python3
"""meowTeX · converts Markdown and Word documents into meowTeX LaTeX.

  scripts/convert.py notes.md                 -> notes.tex next to it
  scripts/convert.py report.docx -o out/      -> out/report.tex + out/img/
  scripts/convert.py notes.md --compile      -> also builds the PDF

The result is a complete document that uses the meowtex package: headings,
lists, tables (booktabs), images, links, footnotes, maths, code blocks
(code / terminal / codeoutput) and callouts (GitHub "> [!NOTE]" alerts and
"::: note" divs become note / warning / tip boxes).

Two back ends:
  * pandoc (preferred; also reads .odt, .html, .rtf, .epub, .tex and Word
    equations) with the Lua filter scripts/meowtex-pandoc.lua;
  * a built-in converter, standard library only, used when pandoc is not
    installed. It covers the common subset of Markdown and .docx.

Options:
  -o, --output PATH       output .tex file or folder
  --language auto|en|es...  document language (auto: detected from the text)
  --doc-class article|report  report uses chapters for the top-level headings
  --title-page               title page + table of contents instead of a header
  --citations NORMA           pass citations=NORMA to meowtex (apa, ieee, ...)
  --engine auto|pandoc|builtin
  --compile              run scripts/compile.py on the result
  --json                  machine-readable summary (for agents)

Exit codes: 0 converted, 1 conversion or compilation failed, 2 usage error.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
FILTER = ROOT / "scripts" / "meowtex-pandoc.lua"

# ---------------------------------------------------------------------------
# User-facing messages
# ---------------------------------------------------------------------------
UI = {
    "not_found": "File {f} does not exist",
    "format": "Unsupported format: {ext}. Use .md or .docx (or install pandoc for .odt, .html, .rtf, .epub).",
    "no_pandoc": "pandoc is not installed: {ext} needs pandoc.",
    "engine": "Converted with {m}",
    "ok": "✓ LaTeX written: {f}",
    "language": "Language: {i}{auto}",
    "detected": " (detected)",
    "images": "Images extracted to {d}",
    "warning": "! {t}",
    "missing_image": "Image {f} does not exist; a placeholder box marks its place. Check the path.",
    "remote_image": "Image {f} could not be downloaded; a placeholder box marks its place.",
    "image_format": "Image {f}: pdfLaTeX reads PNG, JPG and PDF only and no converter is installed; a placeholder box marks its place.",
    "image_converted": "Image {f} was converted to {g}.",
    "mermaid": "Mermaid diagrams were kept as text. Save each one as a .mmd file and include it with \\externaldiagram.",
    "html": "Embedded HTML was ignored ({n} fragments).",
    "pandoc_failure": "pandoc failed: {e}",
    "compiling": "Compiling the result…",
    "review": "Review the document before delivering it: the title, image sizes and wide tables are what most often need adjusting.",
}

# ---------------------------------------------------------------------------
# Language detection: frequent function words per language
# ---------------------------------------------------------------------------
WORDS = {
    "es": "el la los las de del que y en un una por para con no es se su al lo como más pero sus le ya o este sí porque esta entre cuando muy sin sobre también",
    "en": "the and of to in is that for it with as was on be at by this are or from which an have not but they his were has been their more",
    "pt": "o a os as de do da dos das que e em um uma para com não é se na no por mais mas como foi ao ele das também são pelo pela",
    "fr": "le la les de des du et en un une est que qui dans pour pas sur au ce il ne plus par avec sont aux se ses cette mais",
    "de": "der die das und ist nicht ein eine zu den von mit sich des auf für im dem auch es an werden aus er hat dass sie nach bei",
    "it": "il lo la i gli le di del della che e è in un una per non con sono si dei delle anche come più ma nel alla",
    "ca": "el la els les de del que i en un una per amb no és es al com més però els seus també quan aquesta entre perquè",
}
LANGUAGES = {"es", "es-mx", "en", "en-us", "en-gb", "pt", "pt-br", "fr", "de", "it", "ca", "gl", "eu",
           "nl", "pl", "ru", "uk", "el", "ar", "he"}


def normalize_language(code: str) -> str:
    """BCP 47 tag from metadata (es-ES, en_GB, pt-BR...) -> meowTeX code, or ''."""
    c = (code or "").strip().lower().replace("_", "-")
    if c in LANGUAGES:
        return c
    return c[:2] if c[:2] in LANGUAGES else ""


def detect_language(text: str) -> str:
    words = re.findall(r"[a-záéíóúàèìòùâêôãõçñüöäß]+", text.lower())
    if not words:
        return "en"
    points = {}
    for lang, lst in WORDS.items():
        s = set(lst.split())
        points[lang] = sum(1 for p in words if p in s)
    # Distinctive letters break ties between close Romance languages.
    t = text.lower()
    points["es"] += 3 * t.count("ñ") + 2 * len(re.findall(r"\bdel\b|\bpara\b|ción\b", t))
    points["pt"] += 3 * (t.count("ã") + t.count("õ")) + 2 * len(re.findall(r"ção\b|\bnão\b", t))
    points["ca"] += 3 * t.count("l·l") + 2 * len(re.findall(r"\bamb\b|\bels\b|ció\b", t))
    points["fr"] += 2 * len(re.findall(r"\bdes\b|\bune\b|\best\b", t))
    return max(points, key=points.get)


# ---------------------------------------------------------------------------
# LaTeX helpers
# ---------------------------------------------------------------------------
SPECIAL_CHARS = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "#": r"\#", "$": r"\$",
              "%": r"\%", "&": r"\&", "_": r"\_", "~": r"\textasciitilde{}",
              "^": r"\textasciicircum{}"}


def escape(text: str) -> str:
    return "".join(SPECIAL_CHARS.get(c, c) for c in text)


def url(target: str) -> str:
    """A link target safe inside \\href, also in footnotes and table cells."""
    return re.sub(r"(?<!\\)([%#&])", r"\\\1", target)


# "Figure 3: ", "Tabla 2. ", "Abb. 4 - " at the start of a caption: LaTeX numbers it.
CAPTION = re.compile(
    r"^(?:(Figura|Figure|Fig\.|Imagen|Ilustraci[oó]n|Illustration|Gr[aá]fic[oa]|Abbildung|Abb\.)"
    r"|(Tabla|Table|Cuadro|Tabela|Quadro|Tableau|Tabelle|Taula|Tabella))"
    r"(?:\s|~)*\d+(?:[.:-]\d+)*\s*(?:[.:)]|---?|[–—-])?\s*", re.I)
HEADING_NUMBER = re.compile(r"^(?:\d+\.[\d.]*|\d+\))\s+(?=\S)")


def typed_numbers(titles: list[str]) -> bool:
    """True when most headings carry a number typed by hand ("1. Scope")."""
    numbered = sum(1 for t in titles if HEADING_NUMBER.match(t))
    return numbered >= 2 and numbered * 2 >= len(titles)


def captions(body: str) -> str:
    """pandoc leaves Word captions as loose paragraphs: make real floats.
    An image alone in its paragraph is centred, and becomes a figure when a
    "Figure N ..." paragraph follows; a "Table N ..." paragraph next to a
    table becomes its caption."""
    image = r"((?:\\mtxfit\{)?\\includegraphics(?:\[[^\]]*\])?\{[^{}]+\}\}?|\\mtxfit\{\\mtxmissingimage\{[^{}]*\}\})"
    parts = re.split(r"\n[ \t]*\n", body)
    out: list[str] = []
    i = 0
    while i < len(parts):
        p = parts[i]
        nxt = parts[i + 1].strip() if i + 1 < len(parts) else ""
        m = CAPTION.match(nxt) if "\n" not in nxt else None
        if re.fullmatch(image, p.strip()):
            if m and m.group(1):
                out.append("\\begin{figure}[htbp]\n\\centering\n" + p.strip() + "\n\\caption{"
                           + nxt[m.end():] + "}\n\\end{figure}")
                i += 2
                continue
            out.append("\\begin{center}\n" + p.strip() + "\n\\end{center}")
        elif p.lstrip().startswith("\\begin{longtable}") and "\\caption" not in p:
            prev = out[-1].strip() if out else ""
            mp = CAPTION.match(prev) if "\n" not in prev else None
            text = ""
            if mp and mp.group(2):
                text = prev[mp.end():]
                out.pop()
            elif m and m.group(2):
                text = nxt[m.end():]
                i += 1
            if text:
                p = p.replace("\\toprule", "\\caption{" + text + "}\\tabularnewline\n\\toprule", 1)
            out.append(p)
        else:
            out.append(p)
        i += 1
    return "\n\n".join(out)


def typed_captions(body: str) -> str:
    """A "Figure 2: ..." or "Table 1. ..." paragraph typed next to a float
    becomes the caption of that float (its number is left to LaTeX)."""
    parts = re.split(r"\n[ \t]*\n", body)
    out: list[str] = []
    i = 0
    while i < len(parts):
        p = parts[i]
        start = p.lstrip()
        kind = 1 if start.startswith("\\begin{figure}") else 2 if start.startswith("\\begin{table}") else 0
        if kind and p.rstrip().endswith(("\\end{figure}", "\\end{table}")):
            nxt = parts[i + 1].strip() if i + 1 < len(parts) else ""
            prev = out[-1].strip() if out else ""
            m = CAPTION.match(nxt) if "\n" not in nxt else None
            mp = CAPTION.match(prev) if "\n" not in prev and kind == 2 else None
            text = ""
            if m and m.group(kind):
                text = nxt[m.end():]
                i += 1
            elif mp and mp.group(kind) and "\\caption" not in p:
                text = prev[mp.end():]
                out.pop()
            if text:
                p = re.sub(r"\n[ \t]*\\caption\{(?:[^{}]|\{[^{}]*\})*\}", "", p, count=1)
                if kind == 1:
                    p = re.sub(r"(\n[ \t]*)\\end\{figure\}\s*$",
                               lambda e: e.group(1) + "  \\caption{" + text + "}" + e.group(1) + "\\end{figure}", p)
                else:
                    p = p.replace("\\centering", "\\centering\n  \\caption{" + text + "}", 1)
        out.append(p)
        i += 1
    return "\n\n".join(out)


def docx_properties(fpath: Path) -> dict:
    """Title and author from the properties of a .docx file."""
    meta = {}
    try:
        with zipfile.ZipFile(fpath) as z:
            root = ET.fromstring(z.read("docProps/core.xml"))
    except (KeyError, zipfile.BadZipFile, ET.ParseError):
        return meta
    for el in root:
        tag = el.tag.split("}")[-1]
        if tag in ("title", "creator") and el.text and el.text.strip():
            meta["title" if tag == "title" else "author"] = escape(el.text.strip())
    return meta


def document(body: str, meta: dict, language: str, args, extras: set[str]) -> str:
    """Wrap a LaTeX body in a meowTeX document."""
    doc_class = args.doc_class
    options = [f"language={language}"]
    if args.citations:
        options.append(f"citations={args.citations}")
    packages = []
    if "longtable" in extras or r"\begin{longtable}" in body:
        packages.append(r"\usepackage{longtable,array,calc}")
    if "math" in extras or re.search(r"\\begin\{(theorem|definition|lemma|example|exercise|proof|solution|proposition|corollary|remark)", body):
        packages.append(r"\usepackage{meowtex-math}")
    lines = [
        f"% Converted from {meta.get('origin', '')} with scripts/convert.py (meowTeX).",
        "% Review the title, image sizes and wide tables before delivering.",
        rf"\documentclass[11pt]{{{doc_class}}}",
        rf"\usepackage[{', '.join(options)}]{{meowtex}}",
        *packages,
        "% Compatibility with pandoc's LaTeX output",
        r"\providecommand{\tightlist}{\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}",
        r"\providecommand{\pandocbounded}[1]{\mtxfit{#1}}",
        r"% Strikethrough and underline without extra packages (short spans only)",
        r"\providecommand{\sout}[1]{\begingroup\setbox0\hbox{#1}%",
        r"  \rlap{\rule[0.55ex]{\wd0}{0.4pt}}\box0\endgroup}",
        r"\providecommand{\st}{\sout}",
        r"\providecommand{\ul}{\underline}",
        r"\makeatletter",
        r"\newsavebox{\mtx@img}",
        r"% Images: natural size, shrunk to the text width when wider",
        r"\newcommand{\mtxfit}[1]{\sbox{\mtx@img}{#1}%",
        r"  \ifdim\wd\mtx@img>\linewidth\resizebox{\linewidth}{!}{\usebox{\mtx@img}}%",
        r"  \else\usebox{\mtx@img}\fi}",
        r"\makeatother",
        r"\setkeys{Gin}{keepaspectratio}",
        *([r"% Marks the place of an image that could not be found or read",
           r"\newcommand{\mtxmissingimage}[1]{\fbox{\parbox{0.6\linewidth}{\centering\small",
           r"  [image]\par\ttfamily\footnotesize #1}}}"] if r"\mtxmissingimage" in body else []),
        "",
    ]
    if meta.get("title"):
        lines.append(rf"\title{{{meta['title']}}}")
    if meta.get("subtitle"):
        lines.append(rf"\subtitle{{{meta['subtitle']}}}")
    lines.append(rf"\author{{{meta.get('author', '')}}}")
    date = meta.get("date", "")
    iso = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", date.strip())
    if iso:
        # 2026-12-15 is written by babel in the document language
        y, mth, d = (int(x) for x in iso.groups())
        date = rf"{{\year={y} \month={mth} \day={d} \today}}"
    lines.append(rf"\date{{{date}}}")
    lines += ["", r"\begin{document}"]
    if args.title_page and meta.get("title"):
        lines += [r"\mtxtitlepage", r"\tableofcontents", r"\clearpage"]
    elif meta.get("title"):
        lines.append(r"\compactheader")
    lines += ["", body.strip(), "", r"\end{document}", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Images: every \includegraphics must point at a file LaTeX can read
# ---------------------------------------------------------------------------
INCLUDE = re.compile(r"\\includegraphics(\[[^\]]*\])?\{([^{}]+)\}")
READABLE = {".png", ".jpg", ".jpeg", ".pdf"}


def download(url: str, folder: Path) -> Path | None:
    """Fetch a remote image next to the document; None when it cannot be had."""
    import hashlib
    import urllib.request
    name = re.sub(r"[^\w.-]", "_", Path(url.split("?")[0].split("#")[0]).name)[-60:] or "image"
    if "." not in name:
        name += ".png"
    target = folder / f"{hashlib.sha1(url.encode()).hexdigest()[:8]}-{name}"
    if target.exists():
        return target
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (document converter)"})
        with urllib.request.urlopen(req, timeout=8) as r:
            data = r.read(20_000_001)
        if not data or len(data) > 20_000_000:
            return None
        folder.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return target
    except Exception:  # no network, 404, timeout: the caller leaves a placeholder
        return None


def readable_copy(src: Path) -> Path | None:
    """PNG or PDF version of an image pdfLaTeX cannot read (SVG, GIF, WebP, EMF...)."""
    ext = src.suffix.lower()
    png = src.with_suffix(".png")
    if ext not in (".svg", ".emf", ".wmf", ".eps"):
        try:
            from PIL import Image  # optional
            with Image.open(src) as im:
                im.seek(0)
                im.convert("RGBA" if "A" in im.getbands() or im.mode == "P" else "RGB").save(png)
            return png
        except Exception:
            pass
    pdf = src.with_suffix(".pdf")
    tools = []
    if ext == ".svg":
        tools.append((["rsvg-convert", "-f", "pdf", "-o", str(pdf), str(src)], pdf))
    if ext == ".eps":
        tools.append((["epstopdf", str(src), f"--outfile={pdf}"], pdf))
    if ext in (".svg", ".emf", ".wmf", ".eps"):
        tools.append((["inkscape", str(src), "--export-type=pdf", f"--export-filename={pdf}"], pdf))
        tools.append((["soffice", "--headless", "--convert-to", "png", "--outdir", str(src.parent),
                       str(src)], png))
    tools.append((["magick", str(src) + "[0]", str(png)], png))
    tools.append((["convert", str(src) + "[0]", str(png)], png))
    for cmd, out in tools:
        if shutil.which(cmd[0]) is None:
            continue
        try:
            subprocess.run(cmd, capture_output=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if out.exists() and out.stat().st_size:
            return out
    return None


def fix_images(body: str, input_dir: Path, output_dir: Path, warnings: list[str], ui) -> str:
    """Download remote images, copy local ones next to the .tex, convert the
    formats pdfLaTeX cannot read and leave a placeholder for the rest, so the
    document always compiles."""
    seen: dict[str, str] = {}

    def placeholder(what: str) -> str:
        return r"\mtxmissingimage{" + escape(what).replace("/", r"/\allowbreak ") + "}"

    def one(m) -> str:
        opts, src = m.group(1) or "", m.group(2).strip()
        if src in seen:
            return seen[src]
        if re.match(r"https?://", src):
            fpath = download(src, output_dir / "img")
            if fpath is None:
                warnings.append(ui["remote_image"].format(f=src))
                seen[src] = placeholder(src)
                return seen[src]
        else:
            fpath = next((d / src for d in (output_dir, input_dir) if (d / src).is_file()), None)
            if fpath is None:
                warnings.append(ui["missing_image"].format(f=src))
                seen[src] = placeholder(src)
                return seen[src]
            try:
                fpath.resolve().relative_to(output_dir.resolve())
            except ValueError:
                # The .tex goes to another folder: the image travels with it.
                (output_dir / "img").mkdir(parents=True, exist_ok=True)
                copy = output_dir / "img" / fpath.name
                if not copy.exists() or copy.read_bytes() != fpath.read_bytes():
                    shutil.copyfile(fpath, copy)
                fpath = copy
        if fpath.suffix.lower() not in READABLE:
            new = readable_copy(fpath)
            if new is None:
                warnings.append(ui["image_format"].format(f=src))
                seen[src] = placeholder(src)
                return seen[src]
            warnings.append(ui["image_converted"].format(f=src, g=new.name))
            fpath = new
        rel = fpath.resolve().relative_to(output_dir.resolve()).as_posix()
        seen[src] = rf"\includegraphics{opts}{{{rel}}}"
        return seen[src]
    return INCLUDE.sub(one, body)


# ---------------------------------------------------------------------------
# Web pages: keep the document, drop the site around it
# ---------------------------------------------------------------------------
PAGE_SKIP = {"script", "style", "nav", "aside", "footer", "form", "noscript", "iframe", "svg",
             "button", "template", "select", "dialog", "canvas", "video", "audio"}
PAGE_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
             "track", "wbr"}
PAGE_NOISE = {"share", "sharing", "social", "related", "comment", "comments", "sidebar", "breadcrumb",
              "breadcrumbs", "newsletter", "cookie", "cookies", "advert", "advertisement", "ads",
              "popup", "modal", "navbar", "pagination", "widget", "widgets"}


def page_article(source: str) -> tuple[str, str]:
    """(HTML of the part worth converting, what was kept: article, main or page).
    Menus, footers, forms, scripts, share buttons and comment blocks go; when
    the page has one <article> (or a <main>), only that is kept. Lazy-loaded
    images get their real address."""
    from html.parser import HTMLParser
    from urllib.parse import urljoin
    low = source.lower()
    kept = ("article" if len(re.findall(r"<article\b", low)) == 1 else
            "main" if re.search(r"<main\b", low) else "page")
    base = re.search(r"<link[^>]+rel=[\"']canonical[\"'][^>]*href=[\"']([^\"']+)", source, re.I) \
        or re.search(r"<base[^>]+href=[\"']([^\"']+)", source, re.I)
    base = base.group(1) if base else ""
    lang = re.search(r"<html[^>]*\blang=[\"']([\w-]+)", source, re.I)
    title = re.search(r"<title[^>]*>(.*?)</title>", source, re.I | re.S)

    class Filter(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=False)
            self.out: list[str] = []
            self.inside = 0 if kept != "page" else 1   # depth inside the kept container
            self.skip: list[str] = []                   # open elements being dropped
            self.h1 = 0

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if self.skip:
                if tag not in PAGE_VOID:
                    self.skip.append(tag)
                return
            if kept != "page" and tag == kept:
                self.inside += 1
                if self.inside == 1:
                    return
            if not self.inside:
                return
            words = set(re.split(r"[\s_-]+", ((a.get("class") or "") + " " + (a.get("id") or "")).lower()))
            if tag in PAGE_SKIP or "hidden" in a or a.get("aria-hidden") == "true" \
                    or (words & PAGE_NOISE and tag not in ("body", "html", "main", "article")):
                if tag not in PAGE_VOID:
                    self.skip.append(tag)
                return
            if tag == "h1":
                self.h1 += 1
            text = self.get_starttag_text()
            if tag == "img":
                src = next((a[k] for k in ("data-src", "data-lazy-src", "data-original") if a.get(k)),
                           a.get("src") or "")
                if src.startswith("data:") or not src:
                    return
                if base and not re.match(r"[a-z]+:", src, re.I):
                    src = urljoin(base, src)
                alt = html.escape(a.get("alt") or "", quote=True)
                text = f'<img src="{html.escape(src, quote=True)}" alt="{alt}">'
            self.out.append(text)

        def handle_startendtag(self, tag, attrs):
            self.handle_starttag(tag, attrs)

        def handle_endtag(self, tag):
            if self.skip:
                if tag in self.skip:
                    while self.skip.pop() != tag:
                        pass
                return
            if kept != "page" and tag == kept and self.inside:
                self.inside -= 1
                if not self.inside:
                    return
            if self.inside:
                self.out.append(f"</{tag}>")

        def handle_data(self, data):
            if self.inside and not self.skip:
                self.out.append(data)

        def handle_entityref(self, name):
            self.handle_data(f"&{name};")

        def handle_charref(self, name):
            self.handle_data(f"&#{name};")

    f = Filter()
    try:
        f.feed(source)
        f.close()
    except Exception:   # malformed beyond repair: let pandoc have the page as it is
        return source, "page"
    body = "".join(f.out)
    if not re.sub(r"<[^>]+>|\s", "", body):
        return source, "page"
    # With one <h1> in the kept part, that heading is the title of the document.
    head = "" if f.h1 == 1 or not title else f"<title>{title.group(1).strip()}</title>"
    return (f'<html lang="{lang.group(1) if lang else ""}"><head><meta charset="utf-8">{head}</head>'
            f"<body>{body}</body></html>"), kept


# ---------------------------------------------------------------------------
# pandoc back end
# ---------------------------------------------------------------------------
PANDOC_TEMPLATE = """@@TITLE@@$title$
@@SUBTITLE@@$subtitle$
@@AUTHOR@@$for(author)$$author$$sep$ \\and $endfor$
@@DATE@@$date$
@@BODY@@
$body$
"""


def text_ast(node) -> str:
    """Plain text of a pandoc JSON AST fragment (for language detection)."""
    if isinstance(node, dict):
        if node.get("t") == "Str":
            return node["c"] + " "
        if node.get("t") in ("CodeBlock", "Code", "Math", "RawBlock", "RawInline"):
            return " "
        return text_ast(node.get("c", ""))
    if isinstance(node, list):
        return "".join(text_ast(n) for n in node)
    return ""


def with_pandoc(input: Path, output_dir: Path, args, warnings: list[str], ui) -> tuple[str, dict, str, str]:
    """Returns (body, metadata, language from metadata or '', plain text)."""
    ext = input.suffix.lower()
    format = {".md": "markdown", ".markdown": "markdown", ".txt": "markdown"}.get(ext)
    source = input
    if ext in (".html", ".htm", ".xhtml") and not args.whole_page:
        page, kept = page_article(input.read_text(encoding="utf-8", errors="replace"))
        source = output_dir / ".meowtex-page.html"
        source.write_text(page, encoding="utf-8")
        args.kept = kept
    base = ["pandoc", str(source)]
    if ext in (".html", ".htm", ".xhtml"):
        base += ["-f", "html"]
    if format:
        # GitHub-flavoured extras on top of pandoc's Markdown
        base += ["-f", format + "+pipe_tables+task_lists+strikeout+autolink_bare_uris+tex_math_dollars"]
    # 1) Analyse the AST: headings, metadata and text.
    r = subprocess.run(base + ["-t", "json"], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    ast = json.loads(r.stdout)
    levels: list[int] = []

    def headers(node):   # headings can sit inside divs (web pages, Word sections)
        if isinstance(node, dict):
            if node.get("t") == "Header":
                levels.append(node["c"][0])
            else:
                headers(node.get("c"))
        elif isinstance(node, list):
            for n in node:
                headers(n)
    headers(ast["blocks"])
    has_title = "title" in ast.get("meta", {})
    lang_meta = ast.get("meta", {}).get("lang", {}).get("c")
    if isinstance(lang_meta, list):
        lang_meta = text_ast(lang_meta).strip()
    text = text_ast(ast["blocks"])
    # A single level-1 heading at the top is the document title.
    shift = (not has_title and levels[:1] == [1] and levels.count(1) == 1)
    level_min = min([n - (1 if shift else 0) for n in levels if not (shift and n == 1)] or [1])

    img_dir = output_dir / "img"
    cmd = base + ["-t", "latex", "--wrap=preserve", "--lua-filter", str(FILTER),
                  f"--extract-media={img_dir}"]
    if args.doc_class == "report":
        cmd.append("--top-level-division=chapter")
    else:
        cmd.append("--top-level-division=section")
    # The Lua filter lifts the title and moves the other headings up
    offset = (-1 if shift else 0) - (level_min - 1)
    if shift:
        cmd += ["-M", "meowtex-title=1"]
    if offset:
        cmd += ["-M", f"meowtex-shift={offset}"]
    template = output_dir / ".meowtex-template.latex"
    template.write_text(PANDOC_TEMPLATE, encoding="utf-8")
    try:
        r = subprocess.run(cmd + ["-s", f"--template={template}"], capture_output=True, text=True,
                           cwd=input.parent)
    finally:
        template.unlink(missing_ok=True)
        if source != input:
            source.unlink(missing_ok=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    for line in r.stderr.splitlines():
        # Images pandoc could not fetch are reported once each by fix_images
        if "not found" in line and "Could not fetch resource" not in line:
            warnings.append(line.strip())
    parts = {}
    current = None
    for line in r.stdout.split("\n"):
        m = re.match(r"@@(TITLE|SUBTITLE|AUTHOR|DATE|BODY)@@(.*)$", line) if current != "BODY" else None
        if m:
            current = m.group(1)
            parts[current] = [m.group(2)] if m.group(2) else []
        elif current:
            parts[current].append(line)
    meta = {k.lower(): "\n".join(v).strip() for k, v in parts.items()}
    meta = {"title": meta.get("title", ""), "subtitle": meta.get("subtitle", ""),
            "author": meta.get("author", ""), "date": meta.get("date", "")}
    body = "\n".join(parts.get("BODY", []))
    # Box titles run into the first paragraph ("Nota. Text"), so drop the
    # blank line pandoc leaves after the opening raw block.
    body = re.sub(r"(\\begin\{(?:note|warning|tip)\}(?:\[[^\]]*\])?)\n\s*\n", r"\1\n", body)
    # Images are referenced relative to the output folder.
    body = body.replace(str(img_dir) + "/", "img/")
    if "mermaid diagram kept as text" in body:
        warnings.append(ui["mermaid"])
    body = captions(body)
    if ext == ".docx":
        for k, v in docx_properties(input).items():
            if not meta.get(k):
                meta[k] = v
    return body, meta, normalize_language(lang_meta or ""), text


# ---------------------------------------------------------------------------
# Built-in Markdown converter (subset, standard library only)
# ---------------------------------------------------------------------------
MD_LANGS = {
    "python": "Python", "py": "Python", "javascript": "JavaScript", "js": "JavaScript",
    "typescript": "TypeScript", "ts": "TypeScript", "java": "Java", "kotlin": "Kotlin",
    "swift": "Swift", "c": "C", "cpp": "C++", "c++": "C++", "cs": "[Sharp]C",
    "csharp": "[Sharp]C", "go": "Go", "rust": "Rust", "rs": "Rust", "ruby": "Ruby",
    "php": "PHP", "r": "R", "matlab": "Matlab", "sql": "SQL", "bash": "bash", "sh": "bash",
    "shell": "bash", "zsh": "bash", "html": "HTML", "xml": "XML", "json": "JSON",
    "yaml": "YAML", "yml": "YAML", "haskell": "Haskell", "lua": "Lua", "tex": "[LaTeX]TeX",
    "latex": "[LaTeX]TeX",
}
ALERTS = {"NOTE": "note", "TIP": "tip", "IMPORTANT": "warning", "WARNING": "warning", "CAUTION": "warning"}


class Markdown:
    """Small block/inline Markdown parser that writes meowTeX LaTeX."""

    def __init__(self, base: Path, warnings: list[str], ui, doc_class: str):
        self.base = base
        self.warnings = warnings
        self.ui = ui
        self.sections = (["chapter", "section", "subsection", "subsubsection", "paragraph"]
                          if doc_class == "report" else
                          ["section", "subsection", "subsubsection", "paragraph", "subparagraph"])
        self.notes: dict[str, str] = {}
        self.shift = 0
        self.html = 0

    # -- inline ------------------------------------------------------------
    def inline(self, t: str) -> str:
        saved: list[str] = []

        def save(s: str) -> str:
            saved.append(s)
            return f"\x00{len(saved) - 1}\x00"

        # Code spans and maths first: their content is not Markdown.
        t = re.sub(r"(`+)(.+?)\1", lambda m: save(r"\texttt{" + escape(m.group(2).strip()) + "}"), t)
        t = re.sub(r"\$\$(.+?)\$\$", lambda m: save(r"\[" + m.group(1) + r"\]"), t)
        t = re.sub(r"(?<![\\$])\$(?!\s)([^$]+?)(?<!\s)\$(?!\d)", lambda m: save(r"\(" + m.group(1) + r"\)"), t)
        # Images, links, autolinks, footnote references
        t = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)",
                   lambda m: save(self.image(m.group(2), m.group(1), in_line=True)), t)
        t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)",
                   lambda m: save(r"\href{" + url(m.group(2)) + "}{" + self.inline(m.group(1)) + "}"), t)
        t = re.sub(r"<(https?://[^>]+)>", lambda m: save(r"\url{" + m.group(1) + "}"), t)
        t = re.sub(r"\[\^([^\]]+)\]", lambda m: save(
            r"\footnote{" + self.inline(self.notes.get(m.group(1), "")) + "}"), t)
        n_html = len(re.findall(r"</?[a-zA-Z][^>]*>", t))
        if n_html:
            self.html += n_html
            t = re.sub(r"</?[a-zA-Z][^>]*>", "", t)
        t = html.unescape(t)
        # ~~struck~~ is marked before escaping, which rewrites the tildes
        t = re.sub(r"~~(?=\S)(.+?)(?<=\S)~~", "\x01\\1\x02", t)
        t = escape(t)
        t = t.replace("\x01", r"\sout{").replace("\x02", "}")
        t = re.sub(r'(?<![\w\\])"(?=[^\s"])([^"\n]*?)(?<=[^\s"])"(?!\w)', r"``\1''", t)
        # Emphasis (after escaping: * and _ were escaped only as \_)
        t = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", t)
        t = re.sub(r"\\_\\_(.+?)\\_\\_", r"\\textbf{\1}", t)
        t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"\\emph{\1}", t)
        t = re.sub(r"(?<![\w\\])\\_(?!\s)(.+?)(?<!\s)\\_(?!\w)", r"\\emph{\1}", t)
        # Two trailing spaces = hard line break (not at the end of the paragraph)
        t = re.sub(r" {2,}\n", r"\\\\\n", t.rstrip())
        return re.sub(r"\x00(\d+)\x00", lambda m: saved[int(m.group(1))], t)

    def image(self, fpath: str, alt: str, in_line=False) -> str:
        cmd = r"\mtxfit{\includegraphics{" + fpath + "}}"
        if in_line:
            return cmd
        text = [r"\begin{figure}[htbp]", r"  \centering", "  " + cmd]
        if alt:
            text.append(r"  \caption{" + self.inline(alt) + "}")
        text.append(r"\end{figure}")
        return "\n".join(text)

    # -- blocks ------------------------------------------------------------
    def convert(self, text: str) -> tuple[str, dict]:
        meta = {}
        text = text.replace("\r\n", "\n").replace("\t", "    ")
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        if m:
            yaml: dict[str, list[str]] = {}
            key = ""
            for line in m.group(1).splitlines():
                item = re.match(r"^\s+(?:-\s+)?(.+)$|^-\s+(.+)$", line)
                if item and key:      # "- value" or a continuation line under a key
                    yaml[key].append((item.group(1) or item.group(2)).strip().strip("\"'"))
                    continue
                k, colon, v = line.partition(":")
                if not colon or not re.match(r"^[\w-]+$", k.strip()):
                    continue
                key, v = k.strip().lower(), v.strip()
                if v.startswith("[") and v.endswith("]"):
                    yaml[key] = [x.strip().strip("\"'") for x in v[1:-1].split(",") if x.strip()]
                else:
                    yaml[key] = [v.strip("\"'")] if v and v not in ("|", ">", "|-", ">-") else []
            for k in ("title", "subtitle", "date"):
                if yaml.get(k):
                    meta[k] = self.inline(" ".join(yaml[k]))
            if yaml.get("author"):
                meta["author"] = r" \and ".join(self.inline(a) for a in yaml["author"])
            for k in ("lang", "language"):
                if yaml.get(k):
                    meta["lang"] = yaml[k][0]
            text = text[m.end():]
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        # Footnote definitions
        def note(m):
            self.notes[m.group(1)] = m.group(2).strip()
            return ""
        text = re.sub(r"^\[\^([^\]]+)\]:\s*(.+(?:\n {4}.+)*)", note, text, flags=re.M)
        lines = self.headings(text.split("\n"))
        levels = [len(m.group(1)) for l in lines if (m := re.match(r"^(#{1,6})\s", l))]
        if "title" not in meta and levels[:1] == [1] and levels.count(1) == 1:
            for i, l in enumerate(lines):
                if l.startswith("# "):
                    meta["title"] = self.inline(l[2:].strip())
                    del lines[i]
                    break
            self.shift = 1
        remaining = [n for n in levels if not (self.shift and n == 1)]
        if remaining:
            self.shift = min(remaining) - 1
        return self.blocks(lines), meta

    def headings(self, lines: list[str]) -> list[str]:
        """Underlined (Setext) headings become # headings, and numbers typed
        by hand ("1. Scope") go when most headings carry one: LaTeX numbers them."""
        fence = ""
        found: list[int] = []
        for i, l in enumerate(lines):
            m = re.match(r"^\s*(```|~~~)", l)
            if m:
                fence = "" if fence == m.group(1) else fence or m.group(1)
                continue
            if fence:
                continue
            if re.match(r"^#{1,6}\s", l):
                found.append(i)
            elif (i + 1 < len(lines) and re.match(r"^(=+|-{3,})\s*$", lines[i + 1])
                  and re.match(r"^[^\s#>|*+`-]", l) and (i == 0 or not lines[i - 1].strip())):
                lines[i] = ("# " if lines[i + 1].startswith("=") else "## ") + l.strip()
                lines[i + 1] = ""
                found.append(i)
        if typed_numbers([re.sub(r"^#{1,6}\s+", "", lines[i]) for i in found]):
            for i in found:
                lines[i] = re.sub(r"^(#{1,6}\s+)" + HEADING_NUMBER.pattern[1:], r"\1", lines[i])
        return lines

    def blocks(self, lines: list[str]) -> str:
        out: list[str] = []
        i = 0
        while i < len(lines):
            l = lines[i]
            if not l.strip():
                i += 1
                continue
            # Fenced code
            m = re.match(r"^\s*(```|~~~)\s*([\w+#-]*)", l)
            if m:
                near, lang = m.group(1), m.group(2).lower()
                j = i + 1
                while j < len(lines) and not lines[j].strip().startswith(near):
                    j += 1
                out.append(self.code("\n".join(lines[i + 1:j]), lang))
                i = j + 1
                continue
            # Display maths
            if l.strip().startswith("$$"):
                j = i
                block = l.strip()[2:]
                if not (block.endswith("$$") and len(block) >= 2):
                    j = i + 1
                    while j < len(lines) and "$$" not in lines[j]:
                        block += "\n" + lines[j]
                        j += 1
                    if j < len(lines):
                        block += "\n" + lines[j].split("$$")[0]
                else:
                    block = block[:-2]
                out.append(r"\[" + "\n" + block.strip() + "\n" + r"\]")
                i = j + 1
                continue
            # Headings
            m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", l)
            if m:
                n = max(1, len(m.group(1)) - self.shift)
                cmd = self.sections[min(n, len(self.sections)) - 1]
                out.append("\\" + cmd + "{" + self.inline(m.group(2)) + "}")
                i += 1
                continue
            # Horizontal rule
            if re.match(r"^\s*([-*_])(\s*\1){2,}\s*$", l):
                out.append(r"\begin{center}\rule{0.5\linewidth}{0.4pt}\end{center}")
                i += 1
                continue
            # Block quote / alert
            if l.lstrip().startswith(">"):
                j = i
                inner = []
                while j < len(lines) and lines[j].lstrip().startswith(">"):
                    inner.append(re.sub(r"^\s*>\s?", "", lines[j]))
                    j += 1
                out.append(self.citation(inner))
                i = j
                continue
            # Table
            if "|" in l and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$", lines[i + 1]) and "-" in lines[i + 1] \
                    and ("|" in lines[i + 1] or l.count("|") == 0):
                j = i + 2
                while j < len(lines) and "|" in lines[j] and lines[j].strip():
                    j += 1
                out.append(self.table(lines[i], lines[i + 1], lines[i + 2:j]))
                i = j
                continue
            # Lists
            if re.match(r"^\s*([-*+]|\d+[.)])\s+", l):
                j = i
                while j < len(lines) and (re.match(r"^\s*([-*+]|\d+[.)])\s+", lines[j])
                                           or (lines[j].startswith("  ") and lines[j].strip())
                                           or (not lines[j].strip() and j + 1 < len(lines)
                                               and re.match(r"^\s+([-*+]|\d+[.)])\s+|^\s{2,}\S", lines[j + 1]))):
                    j += 1
                out.append(self.lst(lines[i:j]))
                i = j
                continue
            # Definition list: a term, then lines that start with ":"
            if i + 1 < len(lines) and re.match(r"^:\s+\S", lines[i + 1]) and l.strip():
                start = len(out)
                out.append(r"\begin{description}")
                while i + 1 < len(lines) and lines[i].strip() and re.match(r"^:\s+\S", lines[i + 1]):
                    term, j, parts = lines[i].strip(), i + 1, []
                    while j < len(lines) and (re.match(r"^:\s+\S", lines[j])
                                              or (parts and lines[j].startswith("  ") and lines[j].strip())):
                        parts.append(re.sub(r"^:\s+", "", lines[j]).strip())
                        j += 1
                    out.append(r"  \item[" + self.inline(term) + "] " + self.inline(" ".join(parts)))
                    i = j
                    while i < len(lines) and not lines[i].strip() and i + 2 < len(lines) \
                            and lines[i + 1].strip() and re.match(r"^:\s+\S", lines[i + 2]):
                        i += 1
                out[start:] = ["\n".join(out[start:] + [r"\end{description}"])]
                continue
            # Standalone image -> figure
            m = re.match(r"^\s*!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)\s*$", l)
            if m:
                out.append(self.image(m.group(2), m.group(1)))
                i += 1
                continue
            # Paragraph
            j = i
            paragraph = []
            while j < len(lines) and lines[j].strip() and not re.match(
                    r"^(#{1,6}\s|```|~~~|>|\s*([-*+]|\d+[.)])\s+|\$\$)", lines[j]):
                paragraph.append(lines[j])
                j += 1
            if not paragraph:
                paragraph, j = [l], i + 1
            out.append(self.inline("\n".join(paragraph)))
            i = j
        return "\n\n".join(out)

    def code(self, text: str, lang: str) -> str:
        if lang in MD_LANGS:
            return "\\begin{code}{" + MD_LANGS[lang] + "}\n" + text + "\n\\end{code}"
        if lang in ("console", "terminal", "shell-session"):
            return "\\begin{terminal}\n" + text + "\n\\end{terminal}"
        if lang in ("output", "out"):
            return "\\begin{codeoutput}\n" + text + "\n\\end{codeoutput}"
        if lang == "mermaid":
            self.warnings.append(self.ui["mermaid"])
        return "\\begin{codetext}\n" + text + "\n\\end{codetext}"

    def citation(self, inner: list[str]) -> str:
        m = re.match(r"^\s*\[!(\w+)\]\s*(.*)$", inner[0]) if inner else None
        if m and m.group(1).upper() in ALERTS:
            box = ALERTS[m.group(1).upper()]
            rest = ([m.group(2)] if m.group(2) else []) + inner[1:]
            return "\\begin{" + box + "}\n" + self.blocks(rest) + "\n\\end{" + box + "}"
        return "\\begin{quote}\n" + self.blocks(inner) + "\n\\end{quote}"

    def table(self, header: str, sep: str, rows: list[str]) -> str:
        def cells(l):
            l = l.strip()
            if l.startswith("|"):
                l = l[1:]
            if l.endswith("|") and not l.endswith("\\|"):
                l = l[:-1]
            return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", l)]
        cab = cells(header)
        align = []
        for c in cells(sep):
            align.append("r" if c.endswith(":") and not c.startswith(":")
                        else "c" if c.startswith(":") and c.endswith(":") else "l")
        n = len(cab)
        align = (align + ["l"] * n)[:n]
        long = max((len(c) for f in rows for c in cells(f)), default=0) > 40
        # Long text -> tabularx with X columns; short -> plain tabular.
        spec = "".join("X" if a == "l" and long else a for a in align)
        environment = "tabularx" if "X" in spec else "tabular"
        width = "{\\linewidth}" if environment == "tabularx" else ""
        lines = [r"\begin{table}[htbp]", r"  \centering", f"  \\begin{{{environment}}}{width}{{{spec}}}",
                  r"    \toprule",
                  "    " + " & ".join(r"\textbf{" + self.inline(c) + "}" for c in cab) + r" \\",
                  r"    \midrule"]
        for f in rows:
            cs = (cells(f) + [""] * n)[:n]
            lines.append("    " + " & ".join(self.inline(c) for c in cs) + r" \\")
        lines += [r"    \bottomrule", f"  \\end{{{environment}}}", r"\end{table}"]
        return "\n".join(lines)

    def lst(self, lines: list[str]) -> str:
        # Indentation of the first item sets level 0; deeper items nest.
        # Each item keeps its own lines, so a code block or a second paragraph
        # inside it survives.
        items: list[tuple[int, bool, list[str]]] = []
        fence = ""
        for l in lines:
            mf = re.match(r"^\s*(```|~~~)", l)
            m = None if fence else re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", l)
            if mf:
                fence = "" if fence == mf.group(1) else fence or mf.group(1)
            if m:
                items.append((len(m.group(1)), m.group(2)[0].isdigit(), [m.group(3)]))
            elif items:
                items[-1][2].append(l)
        out: list[str] = []
        stack: list[tuple[int, str]] = []
        for ind, num, body in items:
            environment = "enumerate" if num else "itemize"
            while stack and ind < stack[-1][0]:
                out.append("  " * (len(stack) - 1) + "\\end{" + stack.pop()[1] + "}")
            if not stack or ind > stack[-1][0]:
                stack.append((ind, environment))
                out.append("  " * (len(stack) - 1) + "\\begin{" + environment + "}")
            mark = ""
            m = re.match(r"^\[([ xX])\]\s+(.*)$", body[0], re.S)
            if m:
                mark = "[" + (r"$\boxtimes$" if m.group(1).lower() == "x" else r"$\square$") + "]"
                body[0] = m.group(2)
            while len(body) > 1 and not body[-1].strip():
                body.pop()
            rest = body[1:]
            if any(re.match(r"^\s*(```|~~~)", l) or not l.strip() for l in rest):
                margin = min((len(l) - len(l.lstrip()) for l in rest if l.strip()), default=0)
                txt = self.blocks([body[0]] + [l[margin:] for l in rest])
            else:
                txt = self.inline("\n".join([body[0]] + [l.strip() for l in rest]))
            out.append("  " * len(stack) + "\\item" + mark + " " + txt)
        while stack:
            out.append("  " * (len(stack) - 1) + "\\end{" + stack.pop()[1] + "}")
        return "\n".join(out)


# ---------------------------------------------------------------------------
# Built-in DOCX converter (subset, standard library only)
# ---------------------------------------------------------------------------
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
MONO = ("courier", "consolas", "monaco", "menlo", "mono", "lucida console")


# Unicode math characters -> LaTeX (pdfLaTeX cannot take them in maths).
SYMBOLS = dict(zip(
    "αβγδεζηθικλμνξπρστυφχψωΓΔΘΛΞΠΣΥΦΨΩ≤≥≠±∓×÷∞∑∏∫∮√→←↔⇒⇐⇔∈∉⊂⊃⊆⊇∪∩∀∃∄∂∇·…≈≡∼∝°′″ℝℕℤℚℂ∅",
    [r"\alpha", r"\beta", r"\gamma", r"\delta", r"\varepsilon", r"\zeta", r"\eta", r"\theta",
     r"\iota", r"\kappa", r"\lambda", r"\mu", r"\nu", r"\xi", r"\pi", r"\rho", r"\sigma",
     r"\tau", r"\upsilon", r"\varphi", r"\chi", r"\psi", r"\omega", r"\Gamma", r"\Delta",
     r"\Theta", r"\Lambda", r"\Xi", r"\Pi", r"\Sigma", r"\Upsilon", r"\Phi", r"\Psi", r"\Omega",
     r"\le", r"\ge", r"\neq", r"\pm", r"\mp", r"\times", r"\div", r"\infty", r"\sum", r"\prod",
     r"\int", r"\oint", r"\surd", r"\to", r"\leftarrow", r"\leftrightarrow", r"\Rightarrow",
     r"\Leftarrow", r"\Leftrightarrow", r"\in", r"\notin", r"\subset", r"\supset", r"\subseteq",
     r"\supseteq", r"\cup", r"\cap", r"\forall", r"\exists", r"\nexists", r"\partial",
     r"\nabla", r"\cdot", r"\ldots", r"\approx", r"\equiv", r"\sim", r"\propto", r"^{\circ}",
     r"'", r"''", r"\mathbb{R}", r"\mathbb{N}", r"\mathbb{Z}", r"\mathbb{Q}", r"\mathbb{C}",
     r"\emptyset"]))


def omml(el) -> str:
    """Office Math (OMML) -> LaTeX for the common constructs."""
    def child(e, name):
        h = e.find(M + name)
        return omml(h) if h is not None else ""

    def text(t: str) -> str:
        out = []
        for c in t:
            if c == "\u2212":  # minus sign
                out.append("-")
            elif c in SYMBOLS:
                cmd = SYMBOLS[c]
                out.append(cmd + (" " if cmd[-1].isalpha() else ""))
            else:
                out.append(SPECIAL_CHARS.get(c, c) if c in "#%&" else c)
        return "".join(out)

    tag = el.tag.split("}")[-1]
    if tag == "t":
        return text(el.text or "")
    if tag == "f":
        return r"\frac{" + child(el, "num") + "}{" + child(el, "den") + "}"
    if tag == "sSup":
        return "{" + child(el, "e") + "}^{" + child(el, "sup") + "}"
    if tag == "sSub":
        return "{" + child(el, "e") + "}_{" + child(el, "sub") + "}"
    if tag == "sSubSup":
        return "{" + child(el, "e") + "}_{" + child(el, "sub") + "}^{" + child(el, "sup") + "}"
    if tag == "rad":
        degree = child(el, "deg")
        return r"\sqrt" + (f"[{degree}]" if degree.strip() else "") + "{" + child(el, "e") + "}"
    if tag == "d":
        pr = el.find(M + "dPr")
        opens, closes = "(", ")"
        if pr is not None:
            b, e = pr.find(M + "begChr"), pr.find(M + "endChr")
            opens = b.get(M + "val") if b is not None else opens
            closes = e.get(M + "val") if e is not None else closes
        conv = {"(": "(", ")": ")", "[": "[", "]": "]", "{": r"\{", "}": r"\}", "|": "|",
                "‖": r"\|", "⌊": r"\lfloor", "⌋": r"\rfloor", "⌈": r"\lceil", "⌉": r"\rceil",
                "⟨": r"\langle", "⟩": r"\rangle", "": "."}
        parts = ",".join(omml(e) for e in el.findall(M + "e"))
        return r"\left" + conv.get(opens, opens) + " " + parts + r" \right" + conv.get(closes, closes)
    if tag == "nary":
        pr = el.find(M + "naryPr")
        op = r"\int"
        if pr is not None and pr.find(M + "chr") is not None:
            op = SYMBOLS.get(pr.find(M + "chr").get(M + "val"), op)
        sub, sup = child(el, "sub"), child(el, "sup")
        return (op + (f"_{{{sub}}}" if sub.strip() else "") + (f"^{{{sup}}}" if sup.strip() else "")
                + " " + child(el, "e"))
    if tag == "func":
        name = child(el, "fName").strip()
        known = {"sin", "cos", "tan", "log", "ln", "exp", "lim", "max", "min", "sup", "inf", "det"}
        return ("\\" + name if name in known else r"\operatorname{" + name + "}") + " " + child(el, "e")
    if tag == "bar":
        return r"\overline{" + child(el, "e") + "}"
    if tag == "acc":
        pr = el.find(M + "accPr")
        c = pr.find(M + "chr").get(M + "val") if pr is not None and pr.find(M + "chr") is not None else "̂"
        cmd = {"̇": r"\dot", "̈": r"\ddot", "̃": r"\tilde", "⃗": r"\vec", "̅": r"\bar"}.get(c, r"\hat")
        return cmd + "{" + child(el, "e") + "}"
    if tag == "m":
        rows = [" & ".join(omml(e) for e in mr.findall(M + "e")) for mr in el.findall(M + "mr")]
        return r"\begin{matrix}" + r" \\ ".join(rows) + r"\end{matrix}"
    if tag in ("rPr", "fPr", "radPr", "dPr", "naryPr", "sSupPr", "sSubPr", "ctrlPr", "funcPr",
               "accPr", "barPr", "mPr", "degHide", "sSubSupPr"):
        return ""
    return "".join(omml(h) for h in el)


class Docx:
    def __init__(self, fpath: Path, output_dir: Path, warnings: list[str], ui, doc_class: str):
        self.z = zipfile.ZipFile(fpath)
        self.output_dir = output_dir
        self.warnings = warnings
        self.ui = ui
        self.sections = (["chapter", "section", "subsection", "subsubsection", "paragraph"]
                          if doc_class == "report" else
                          ["section", "subsection", "subsubsection", "paragraph", "subparagraph"])
        self.images = 0
        self.styles = self._styles()
        self.rels = self._rels("word/_rels/document.xml.rels")
        self.numbering = self._numbering()
        self.notes = self._notes()

    def _xml(self, name):
        try:
            return ET.fromstring(self.z.read(name))
        except KeyError:
            return None

    def _styles(self) -> dict[str, str]:
        root = self._xml("word/styles.xml")
        out = {}
        self.style_num: dict[str, tuple[str, str]] = {}   # style -> (numId, ilvl)
        self.style_base: dict[str, str] = {}
        if root is not None:
            for s in root.iter(W + "style"):
                sid = s.get(W + "styleId")
                n = s.find(W + "name")
                out[sid] = (n.get(W + "val") if n is not None else "").lower()
                base = s.find(W + "basedOn")
                if base is not None:
                    self.style_base[sid] = base.get(W + "val")
                num = s.find(W + "pPr/" + W + "numPr")
                if num is not None:
                    nid, lvl = num.find(W + "numId"), num.find(W + "ilvl")
                    self.style_num[sid] = (nid.get(W + "val") if nid is not None else "",
                                           lvl.get(W + "val") if lvl is not None else "0")
        return out

    def list_level(self, ppr, style_id: str, style: str) -> tuple[int, bool] | None:
        """(level, numbered) when the paragraph is a list item, else None.
        The numbering can sit on the paragraph or on its style ("List Bullet 2")."""
        num = ppr.find(W + "numPr") if ppr is not None else None
        if num is not None:
            nid, lvl = num.find(W + "numId"), num.find(W + "ilvl")
            nid = nid.get(W + "val") if nid is not None else ""
            lvl = lvl.get(W + "val") if lvl is not None else "0"
            if nid == "0":       # numId 0 switches the list off
                return None
            return int(lvl), self.numbering.get((nid, lvl), False)
        m = re.match(r"list (bullet|number)(?: (\d))?$", style)
        if m:
            return int(m.group(2) or 1) - 1, m.group(1) == "number"
        if style in ("title", "subtitle", "author", "date") or "caption" in style:
            return None
        sid = style_id
        for _ in range(6):
            if sid in self.style_num:
                nid, lvl = self.style_num[sid]
                if (nid, lvl) not in self.numbering:
                    return None
                return int(lvl), self.numbering[(nid, lvl)]
            sid = self.style_base.get(sid, "")
            if not sid:
                break
        return None

    def _rels(self, name) -> dict[str, str]:
        root = self._xml(name)
        return {r.get("Id"): r.get("Target") for r in root.iter(REL + "Relationship")} if root is not None else {}

    def _numbering(self) -> dict[tuple[str, str], bool]:
        """(numId, ilvl) -> True when the level is numbered (not a bullet)."""
        root = self._xml("word/numbering.xml")
        if root is None:
            return {}
        abstracts = {}
        for a in root.iter(W + "abstractNum"):
            levels = {}
            for lvl in a.iter(W + "lvl"):
                fmt = lvl.find(W + "numFmt")
                levels[lvl.get(W + "ilvl")] = fmt is not None and fmt.get(W + "val") not in ("bullet", "none")
            abstracts[a.get(W + "abstractNumId")] = levels
        out = {}
        for num in root.iter(W + "num"):
            ref = num.find(W + "abstractNumId")
            if ref is not None:
                for ilvl, numbered in abstracts.get(ref.get(W + "val"), {}).items():
                    out[(num.get(W + "numId"), ilvl)] = numbered
        return out

    def _notes(self) -> dict[str, str]:
        root = self._xml("word/footnotes.xml")
        out = {}
        if root is not None:
            for fn in root.iter(W + "footnote"):
                if fn.get(W + "type") in (None, "normal"):
                    out[fn.get(W + "id")] = " ".join(self.runs(p) for p in fn.iter(W + "p")).strip()
        return out

    def meta(self) -> dict:
        root = self._xml("docProps/core.xml")
        meta = {}
        if root is not None:
            for el in root:
                tag = el.tag.split("}")[-1]
                if tag == "title" and el.text:
                    meta["title"] = escape(el.text.strip())
                elif tag == "creator" and el.text:
                    meta["author"] = escape(el.text.strip())
        return meta

    # -- runs --------------------------------------------------------------
    def runs(self, p) -> str:
        out = []
        for child in p:
            tag = child.tag
            if tag == W + "r":
                out.append(self.run(child))
            elif tag == W + "hyperlink":
                text = "".join(self.run(r) for r in child.iter(W + "r"))
                target = self.rels.get(child.get(R + "id"), "")
                out.append(r"\href{" + url(target) + "}{" + text + "}" if target else text)
            elif tag == M + "oMath":
                out.append(r"\(" + omml(child).strip() + r"\)")
            elif tag == M + "oMathPara":
                out.append("\n" + r"\[" + " ".join(omml(e).strip() for e in child.findall(M + "oMath"))
                           + r"\]" + "\n")
            elif tag in (W + "ins", W + "smartTag", W + "sdt", W + "fldSimple"):
                out.append(self.runs(child) if tag != W + "sdt" else
                           "".join(self.runs(c) for c in child.iter(W + "sdtContent")))
        return "".join(out)

    def run(self, r) -> str:
        rpr = r.find(W + "rPr")

        def active(name):
            if rpr is None:
                return False
            el = rpr.find(W + name)
            return el is not None and el.get(W + "val") not in ("0", "false", "none")
        parts = []
        for el in r:
            if el.tag == W + "t":
                parts.append(escape(el.text or ""))
            elif el.tag == W + "tab":
                parts.append(r"\quad ")
            elif el.tag == W + "br":
                parts.append(r"\newpage " if el.get(W + "type") == "page" else r"\\ ")
            elif el.tag == W + "footnoteReference":
                parts.append(r"\footnote{" + self.notes.get(el.get(W + "id"), "") + "}")
            elif el.tag == W + "drawing":
                parts.append(self.drawing(el))
        text = "".join(parts)
        if not text.strip():
            return text
        fonts = rpr.find(W + "rFonts") if rpr is not None else None
        if fonts is not None and any(k in (fonts.get(W + "ascii") or "").lower() for k in MONO):
            text = r"\texttt{" + text + "}"
        if active("b"):
            text = r"\textbf{" + text + "}"
        if active("i"):
            text = r"\emph{" + text + "}"
        if active("u"):
            text = r"\underline{" + text + "}"
        if active("strike"):
            text = r"\sout{" + text + "}"
        va = rpr.find(W + "vertAlign") if rpr is not None else None
        if va is not None and va.get(W + "val") == "superscript":
            text = r"\textsuperscript{" + text + "}"
        elif va is not None and va.get(W + "val") == "subscript":
            text = r"\textsubscript{" + text + "}"
        return text

    def drawing(self, el) -> str:
        blip = next(el.iter(A + "blip"), None)
        if blip is None:
            return ""
        target = self.rels.get(blip.get(R + "embed"), "")
        if not target:
            return ""
        origin = "word/" + target if not target.startswith("/") else target[1:]
        folder = self.output_dir / "img"
        folder.mkdir(parents=True, exist_ok=True)
        name = Path(target).name
        try:
            (folder / name).write_bytes(self.z.read(origin))
        except KeyError:
            return ""
        self.images += 1
        # Size given in Word (EMU, 360000 per cm); \mtxfit keeps it inside the line
        extent = next(el.iter(WP + "extent"), None)
        size = ""
        if extent is not None and (extent.get("cx") or "").isdigit() and int(extent.get("cx")) > 0:
            size = f"[width={int(extent.get('cx')) / 360000:.1f}cm]"
        return r"\mtxfit{\includegraphics" + size + "{img/" + name + "}}"

    # -- blocks ------------------------------------------------------------
    def convert(self) -> tuple[str, dict]:
        meta = self.meta()
        body = self._xml("word/document.xml").find(W + "body")
        out: list[str] = []
        lst: list[tuple[int, bool, str]] = []
        waiting = ""   # a "Table 2. ..." caption written above its table

        def style_of(el) -> tuple[str, str, object]:
            ppr = el.find(W + "pPr")
            ps = ppr.find(W + "pStyle") if ppr is not None else None
            style_id = ps.get(W + "val") if ps is not None else ""
            return style_id, self.styles.get(style_id, style_id.lower()), ppr

        def close_list():
            if lst:
                out.append(self.lst(lst))
                lst.clear()

        def flush_caption():
            nonlocal waiting
            if waiting:
                out.append(r"\begin{center}\small " + waiting + r"\end{center}")
                waiting = ""

        blocks = [el for el in body.iter() if el.tag in (W + "p", W + "tbl")
                  and not any(a.tag in (W + "tbl", W + "txbxContent") for a in self._ancestors(body, el))]
        titles = ["".join(t.text or "" for t in el.iter(W + "t")).strip() for el in blocks
                  if el.tag == W + "p" and re.match(r"heading \d", style_of(el)[1])]
        strip_numbers = typed_numbers(titles)
        for el in blocks:
            if el.tag == W + "tbl":
                close_list()
                table = self.table(el)
                if waiting and table:
                    table = table.replace(r"  \centering", "  \\centering\n  \\caption{" + waiting + "}", 1)
                    waiting = ""
                out.append(table)
                continue
            style_id, style, ppr = style_of(el)
            if style.startswith("toc"):       # table of contents: LaTeX builds its own
                continue
            text = self.runs(el).strip()
            item = None if style.startswith("heading") else self.list_level(ppr, style_id, style)
            if item is not None:
                flush_caption()
                if text:
                    lst.append((item[0], item[1], text))
                continue
            close_list()
            if not text:
                continue
            is_image = text.startswith(r"\mtxfit") and text.endswith("}") and text.count(r"\mtxfit") == 1
            if "caption" in style:
                m = CAPTION.match(text)
                short = text[m.end():] if m else text
                last = out[-1] if out else ""
                if last.startswith("\\begin{center}\n\\mtxfit") and not (m and m.group(2)):
                    out[-1] = ("\\begin{figure}[htbp]\n  \\centering\n  " + last.split("\n")[1]
                               + "\n  \\caption{" + short + "}\n\\end{figure}")
                elif last.startswith(r"\begin{table}") and r"\caption" not in last \
                        and not (m and m.group(1)):
                    out[-1] = last.replace(r"\end{table}", "  \\caption{" + short + "}\n\\end{table}")
                else:
                    flush_caption()
                    waiting = short
                continue
            if waiting and is_image:
                out.append("\\begin{figure}[htbp]\n  \\centering\n  \\caption{" + waiting + "}\n  "
                           + text + "\n\\end{figure}")
                waiting = ""
                continue
            flush_caption()
            jc = ppr.find(W + "jc") if ppr is not None else None
            align = {"center": "center", "right": "flushright", "end": "flushright"}.get(
                jc.get(W + "val") if jc is not None else "", "")
            if style == "title":
                meta.setdefault("title", text) if "title" not in meta else meta.update(title=text)
            elif style == "subtitle":
                meta["subtitle"] = text
            elif style in ("author", "date"):
                # Title-block paragraphs (pandoc and some templates use them)
                meta["author" if style == "author" else "date"] = text
            elif m := re.match(r"heading (\d)", style):
                n = int(m.group(1))
                cmd = self.sections[min(n, len(self.sections)) - 1]
                title = re.sub(r"\\\\ ?|\\newpage ?", " ", text).strip()
                if strip_numbers:
                    title = HEADING_NUMBER.sub("", title)
                out.append("\\" + cmd + "{" + title + "}")
            elif style in ("quote", "intense quote"):
                out.append("\\begin{quote}\n" + text + "\n\\end{quote}")
            elif is_image:
                out.append("\\begin{center}\n" + text + "\n\\end{center}")
            elif align:
                out.append("\\begin{" + align + "}\n" + text + "\n\\end{" + align + "}")
            else:
                out.append(text)
        close_list()
        flush_caption()
        return "\n\n".join(out), meta

    @staticmethod
    def _ancestors(root, el) -> list:
        """Elements between root and el (built once, cached on the function)."""
        cache = Docx._ancestors.__dict__.setdefault("cache", {})
        if cache.get("root") is not root:
            cache.clear()
            cache["root"] = root
            cache["parent"] = {c: p for p in root.iter() for c in p}
        chain, parent = [], cache["parent"]
        while el in parent and parent[el] is not root:
            el = parent[el]
            chain.append(el)
        return chain

    def lst(self, items) -> str:
        out, stack = [], []
        for level, numbered, text in items:
            environment = "enumerate" if numbered else "itemize"
            while stack and level < len(stack) - 1:
                out.append("  " * (len(stack) - 1) + "\\end{" + stack.pop() + "}")
            if len(stack) == level + 1 and stack[-1] != environment:
                # Same level, different kind (bullets -> numbers): new list
                out.append("  " * (len(stack) - 1) + "\\end{" + stack.pop() + "}")
            while len(stack) < level + 1:
                stack.append(environment)
                out.append("  " * (len(stack) - 1) + "\\begin{" + environment + "}")
            out.append("  " * len(stack) + "\\item " + text)
        while stack:
            out.append("  " * (len(stack) - 1) + "\\end{" + stack.pop() + "}")
        return "\n".join(out)

    def table(self, tbl) -> str:
        rows: list[list[tuple[str, int]]] = []   # cells as (text, columns spanned)
        for tr in tbl.findall(W + "tr"):
            row = []
            for tc in tr.findall(W + "tc"):
                pr = tc.find(W + "tcPr")
                span = pr.find(W + "gridSpan") if pr is not None else None
                merge = pr.find(W + "vMerge") if pr is not None else None
                text = " ".join(self.runs(p).strip() for p in tc.iter(W + "p")).strip()
                if merge is not None and merge.get(W + "val") != "restart":
                    text = ""    # continuation of a cell merged from the row above
                row.append((text, int(span.get(W + "val")) if span is not None else 1))
            if row:
                rows.append(row)
        if not rows:
            return ""
        n = max(sum(w for _, w in f) for f in rows)
        long = max((len(c) for f in rows for c, _ in f), default=0) > 40
        spec = ("X" if long else "l") * n
        environment = "tabularx" if long else "tabular"
        width = "{\\linewidth}" if long else ""
        lines = [r"\begin{table}[htbp]", r"  \centering", f"  \\begin{{{environment}}}{width}{{{spec}}}",
                  r"    \toprule"]
        for i, f in enumerate(rows):
            cells = []
            for c, w in f:
                if i == 0 and c:
                    c = r"\textbf{" + c + "}"
                cells.append(rf"\multicolumn{{{w}}}{{l}}{{{c}}}" if w > 1 else c)
            cells += [""] * (n - sum(w for _, w in f))
            lines.append("    " + " & ".join(cells) + r" \\")
            if i == 0:
                lines.append(r"    \midrule")
        lines += [r"    \bottomrule", f"  \\end{{{environment}}}", r"\end{table}"]
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Converts Markdown or Word to LaTeX with meowTeX.")
    ap.add_argument("input", help=".md or .docx file (with pandoc: also .odt, .html, .rtf, .epub)")
    ap.add_argument("-o", "--output", help="output .tex file or folder")
    ap.add_argument("--language", default="auto", help="en, es, pt, fr, de, it, ca... or auto")
    ap.add_argument("--doc-class", choices=["article", "report"], default="article")
    ap.add_argument("--title-page", action="store_true", help="title page and contents instead of a header")
    ap.add_argument("--citations", help="citation style for meowtex (apa, ieee...)")
    ap.add_argument("--engine", choices=["auto", "pandoc", "builtin"], default="auto")
    ap.add_argument("--whole-page", action="store_true",
                    help="web pages: convert menus, footers and sidebars too, not only the article")
    ap.add_argument("--compile", action="store_true", help="compile the result with scripts/compile.py")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    ui = UI

    input = Path(args.input).resolve()
    res = {"ok": False, "input": str(input), "warnings": []}

    def finish(code: int, error: str | None = None) -> int:
        if error:
            res["error"] = error
        if args.json:
            print(json.dumps(res, ensure_ascii=False))
        elif error:
            print(error, file=sys.stderr)
        return code

    if not input.exists():
        return finish(2, ui["not_found"].format(f=input))
    ext = input.suffix.lower()
    has_pandoc = shutil.which("pandoc") is not None
    engine = args.engine
    if engine == "auto":
        engine = "pandoc" if has_pandoc else "builtin"
    if engine == "pandoc" and not has_pandoc:
        return finish(2, ui["no_pandoc"].format(ext=ext))
    if engine == "builtin" and ext not in (".md", ".markdown", ".txt", ".docx"):
        return finish(2, ui["no_pandoc"].format(ext=ext) if ext in (".odt", ".html", ".htm", ".rtf", ".epub")
                   else ui["format"].format(ext=ext))

    if args.output:
        target = Path(args.output).resolve()
        if target.suffix != ".tex":
            target = target / (input.stem + ".tex")
    else:
        target = input.with_suffix(".tex")
    target.parent.mkdir(parents=True, exist_ok=True)
    output_dir = target.parent

    warnings: list[str] = []
    try:
        if engine == "pandoc":
            body, meta, doc_language, text = with_pandoc(input, output_dir, args, warnings, ui)
        elif ext == ".docx":
            conv = Docx(input, output_dir, warnings, ui, args.doc_class)
            body, meta = conv.convert()
            doc_language, text = "", re.sub(r"\\[a-zA-Z]+|[{}]", " ", body)
        else:
            md = Markdown(input.parent, warnings, ui, args.doc_class)
            body, meta = md.convert(input.read_text(encoding="utf-8"))
            if md.html:
                warnings.append(ui["html"].format(n=md.html))
            doc_language = normalize_language(meta.pop("lang", ""))
            text = re.sub(r"\\[a-zA-Z]+|[{}]", " ", body)
    except (RuntimeError, zipfile.BadZipFile, ET.ParseError) as e:
        return finish(1, ui["pandoc_failure"].format(e=e) if engine == "pandoc" else str(e))

    body = typed_captions(body)
    body = fix_images(body, input.parent, output_dir, warnings, ui)
    detected = False
    if args.language != "auto":
        language = args.language
    elif doc_language:
        language = doc_language
    else:
        language, detected = detect_language(text), True
    meta["origin"] = input.name
    target.write_text(document(body, meta, language, args, set()), encoding="utf-8")

    # Many warnings of one kind (a page full of images): the first few, then a count
    kinds: dict[str, list[str]] = {}
    for w in dict.fromkeys(warnings):
        kinds.setdefault(re.sub(r"\s.*", "", w) + w[-20:], []).append(w)
    warnings = []
    for ws in kinds.values():
        warnings += ws[:3] + ([f"… and {len(ws) - 3} more like the last one."] if len(ws) > 3 else [])
    res.update({"ok": True, "tex": str(target), "engine": engine, "language": language,
                "detected_language": detected, "warnings": warnings})
    if getattr(args, "kept", "page") != "page":
        res["kept"] = f"<{args.kept}> (the rest of the page was left out; --whole-page converts it all)"
    img = output_dir / "img"
    if img.is_dir() and any(img.iterdir()):
        res["images"] = str(img)
    if not args.json:
        print(ui["engine"].format(m=engine))
        print(ui["language"].format(i=language, auto=ui["detected"] if detected else ""))
        if "images" in res:
            print(ui["images"].format(d=img))
        for a in warnings:
            print(ui["warning"].format(t=a))
        print(ui["ok"].format(f=target))
        print(ui["review"])

    if args.compile:
        if not args.json:
            print(ui["compiling"])
        cmd = [sys.executable, str(ROOT / "scripts" / "compile.py"), str(target)]
        if args.json:
            cmd.append("--json")
        r = subprocess.run(cmd, capture_output=args.json, text=True)
        if args.json:
            try:
                res["compilation"] = json.loads(r.stdout)
            except json.JSONDecodeError:
                res["compilation"] = {"ok": False, "output": r.stdout[-2000:]}
        if r.returncode != 0:
            res["ok"] = False
            return finish(1)
    return finish(0)


if __name__ == "__main__":
    sys.exit(main())
