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
  --language auto|es|en...  document language (auto: detected from the text)
  --doc-class article|report  report uses chapters for the top-level headings
  --title-page               title page + table of contents instead of a header
  --citations NORMA           pass citations=NORMA to meowtex (apa, ieee, ...)
  --engine auto|pandoc|interno
  --compile              run scripts/compile.py on the result
  --messages es|en|pt     language of this script's messages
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
    "es": {
        "not_found": "No existe el archivo {f}",
        "format": "Formato no admitido: {ext}. Usa .md o .docx (o instala pandoc para .odt, .html, .rtf, .epub).",
        "no_pandoc": "pandoc no está instalado: para {ext} hace falta pandoc.",
        "engine": "Conversión con {m}",
        "ok": "✓ LaTeX generado: {f}",
        "language": "Idioma: {i}{auto}",
        "detected": " (detectado)",
        "images": "Imágenes extraídas en {d}",
        "warning": "! {t}",
        "missing_image": "La imagen {f} no existe; revisa la ruta.",
        "mermaid": "Hay diagramas mermaid: se dejaron como texto. Rehazlos con meowtex-diagrams.",
        "html": "Se ignoró HTML incrustado ({n} fragmentos).",
        "pandoc_failure": "pandoc falló: {e}",
        "compiling": "Compilando el resultado…",
        "review": "Revisa el documento antes de entregarlo: el título, los tamaños de imagen y las tablas anchas son lo que más suele necesitar ajustes.",
    },
    "en": {
        "not_found": "File {f} does not exist",
        "format": "Unsupported format: {ext}. Use .md or .docx (or install pandoc for .odt, .html, .rtf, .epub).",
        "no_pandoc": "pandoc is not installed: {ext} needs pandoc.",
        "engine": "Converted with {m}",
        "ok": "✓ LaTeX written: {f}",
        "language": "Language: {i}{auto}",
        "detected": " (detected)",
        "images": "Images extracted to {d}",
        "warning": "! {t}",
        "missing_image": "Image {f} does not exist; check the path.",
        "mermaid": "Mermaid diagrams were kept as text. Redraw them with meowtex-diagrams.",
        "html": "Embedded HTML was ignored ({n} fragments).",
        "pandoc_failure": "pandoc failed: {e}",
        "compiling": "Compiling the result…",
        "review": "Review the document before delivering it: the title, image sizes and wide tables are what most often need adjusting.",
    },
    "pt": {
        "not_found": "O arquivo {f} não existe",
        "format": "Formato não suportado: {ext}. Use .md ou .docx (ou instale o pandoc para .odt, .html, .rtf, .epub).",
        "no_pandoc": "O pandoc não está instalado: {ext} precisa do pandoc.",
        "engine": "Conversão com {m}",
        "ok": "✓ LaTeX gerado: {f}",
        "language": "Idioma: {i}{auto}",
        "detected": " (detectado)",
        "images": "Imagens extraídas em {d}",
        "warning": "! {t}",
        "missing_image": "A imagem {f} não existe; verifique o caminho.",
        "mermaid": "Diagramas mermaid ficaram como texto. Refaça-os com meowtex-diagrams.",
        "html": "HTML incorporado foi ignorado ({n} trechos).",
        "pandoc_failure": "O pandoc falhou: {e}",
        "compiling": "Compilando o resultado…",
        "review": "Revise o documento antes de entregá-lo: título, tamanhos de imagem e tabelas largas costumam precisar de ajustes.",
    },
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
LANGUAGES = {"es", "en", "en-us", "en-gb", "pt", "pt-br", "fr", "de", "it", "ca", "gl", "eu",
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
        return "es"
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
        "",
    ]
    if meta.get("title"):
        lines.append(rf"\title{{{meta['title']}}}")
    if meta.get("subtitle"):
        lines.append(rf"\subtitle{{{meta['subtitle']}}}")
    lines.append(rf"\author{{{meta.get('author', '')}}}")
    lines.append(rf"\date{{{meta.get('date', '')}}}")
    lines += ["", r"\begin{document}"]
    if args.title_page and meta.get("title"):
        lines += [r"\mtxtitlepage", r"\tableofcontents", r"\clearpage"]
    elif meta.get("title"):
        lines.append(r"\compactheader")
    lines += ["", body.strip(), "", r"\end{document}", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# pandoc back end
# ---------------------------------------------------------------------------
PANDOC_TEMPLATE = """@@TITULO@@$title$
@@SUBTITULO@@$subtitle$
@@AUTOR@@$for(author)$$author$$sep$ \\and $endfor$
@@FECHA@@$date$
@@CUERPO@@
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
    base = ["pandoc", str(input)]
    if format:
        # GitHub-flavoured extras on top of pandoc's Markdown
        base += ["-f", format + "+pipe_tables+task_lists+strikeout+autolink_bare_uris+tex_math_dollars"]
    # 1) Analyse the AST: headings, metadata and text.
    r = subprocess.run(base + ["-t", "json"], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    ast = json.loads(r.stdout)
    levels = [b["c"][0] for b in ast["blocks"] if b.get("t") == "Header"]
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
    offset = (-1 if shift else 0) - (level_min - 1)
    if offset:
        cmd.append(f"--shift-heading-level-by={offset}")
    template = output_dir / ".meowtex-plantilla.latex"
    template.write_text(PANDOC_TEMPLATE, encoding="utf-8")
    try:
        r = subprocess.run(cmd + ["-s", f"--template={template}"], capture_output=True, text=True,
                           cwd=input.parent)
    finally:
        template.unlink(missing_ok=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    for line in r.stderr.splitlines():
        if "Could not fetch resource" in line or "not found" in line:
            warnings.append(line.strip())
    parts = {}
    current = None
    for line in r.stdout.split("\n"):
        m = re.match(r"@@(TITULO|SUBTITULO|AUTOR|FECHA|CUERPO)@@(.*)$", line)
        if m:
            current = m.group(1)
            parts[current] = [m.group(2)] if m.group(2) else []
        elif current:
            parts[current].append(line)
    meta = {k.lower(): "\n".join(v).strip() for k, v in parts.items()}
    meta = {"title": meta.get("title", ""), "subtitle": meta.get("subtitle", ""),
            "author": meta.get("author", ""), "date": meta.get("date", "")}
    body = "\n".join(parts.get("CUERPO", []))
    # Box titles run into the first paragraph ("Nota. Text"), so drop the
    # blank line pandoc leaves after the opening raw block.
    body = re.sub(r"(\\begin\{(?:note|warning|tip)\}(?:\[[^\]]*\])?)\n\s*\n", r"\1\n", body)
    # Images are referenced relative to the output folder.
    body = body.replace(str(img_dir) + "/", "img/")
    if "mermaid diagram kept as text" in body:
        warnings.append(ui["mermaid"])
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
                   lambda m: save(r"\href{" + m.group(2).replace("%", r"\%").replace("#", r"\#")
                                     + "}{" + self.inline(m.group(1)) + "}"), t)
        t = re.sub(r"<(https?://[^>]+)>", lambda m: save(r"\url{" + m.group(1) + "}"), t)
        t = re.sub(r"\[\^([^\]]+)\]", lambda m: save(
            r"\footnote{" + self.inline(self.notes.get(m.group(1), "")) + "}"), t)
        n_html = len(re.findall(r"</?[a-zA-Z][^>]*>", t))
        if n_html:
            self.html += n_html
            t = re.sub(r"</?[a-zA-Z][^>]*>", "", t)
        t = html.unescape(t)
        t = escape(t)
        # Emphasis (after escaping: * and _ were escaped only as \_)
        t = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", t)
        t = re.sub(r"\\_\\_(.+?)\\_\\_", r"\\textbf{\1}", t)
        t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"\\emph{\1}", t)
        t = re.sub(r"(?<![\w\\])\\_(?!\s)(.+?)(?<!\s)\\_(?!\w)", r"\\emph{\1}", t)
        t = re.sub(r"~~(.+?)~~", r"\\sout{\1}", t)
        # Two trailing spaces = hard line break (not at the end of the paragraph)
        t = re.sub(r" {2,}\n", r"\\\\\n", t.rstrip())
        return re.sub(r"\x00(\d+)\x00", lambda m: saved[int(m.group(1))], t)

    def image(self, fpath: str, alt: str, in_line=False) -> str:
        if not re.match(r"https?://", fpath) and not (self.base / fpath).exists():
            self.warnings.append(self.ui["missing_image"].format(f=fpath))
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
            for line in m.group(1).splitlines():
                k, _, v = line.partition(":")
                v = v.strip().strip("\"'")
                k = k.strip().lower()
                if k in ("title", "title", "título"):
                    meta["title"] = self.inline(v)
                elif k in ("subtitle", "subtitle", "subtítulo"):
                    meta["subtitle"] = self.inline(v)
                elif k in ("author", "author"):
                    meta["author"] = self.inline(v)
                elif k in ("date", "date"):
                    meta["date"] = self.inline(v)
                elif k in ("lang", "language"):
                    meta["lang"] = v
            text = text[m.end():]
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        # Footnote definitions
        def note(m):
            self.notes[m.group(1)] = m.group(2).strip()
            return ""
        text = re.sub(r"^\[\^([^\]]+)\]:\s*(.+(?:\n {4}.+)*)", note, text, flags=re.M)
        lines = text.split("\n")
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
            if "|" in l and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$", lines[i + 1]):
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
        if lang in ("output", "salida", "out"):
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
            return [c.strip() for c in re.split(r"(?<!\\)\|", l)]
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
        items: list[tuple[int, bool, str]] = []
        for l in lines:
            m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", l)
            if m:
                items.append((len(m.group(1)), m.group(2)[0].isdigit(), m.group(3)))
            elif items and l.strip():
                ind, num, txt = items[-1]
                items[-1] = (ind, num, txt + "\n" + l.strip())
        out: list[str] = []
        stack: list[tuple[int, str]] = []
        for ind, num, txt in items:
            environment = "enumerate" if num else "itemize"
            while stack and ind < stack[-1][0]:
                out.append("  " * (len(stack) - 1) + "\\end{" + stack.pop()[1] + "}")
            if not stack or ind > stack[-1][0]:
                stack.append((ind, environment))
                out.append("  " * (len(stack) - 1) + "\\begin{" + environment + "}")
            m = re.match(r"^\[([ xX])\]\s+(.*)$", txt, re.S)
            if m:
                mark = r"$\boxtimes$" if m.group(1).lower() == "x" else r"$\square$"
                out.append("  " * len(stack) + "\\item[" + mark + "] " + self.inline(m.group(2)))
            else:
                out.append("  " * len(stack) + "\\item " + self.inline(txt))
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
        if root is not None:
            for s in root.iter(W + "style"):
                n = s.find(W + "name")
                out[s.get(W + "styleId")] = (n.get(W + "val") if n is not None else "").lower()
        return out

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
                out.append(r"\href{" + target.replace("%", r"\%").replace("#", r"\#") + "}{" + text + "}"
                           if target else text)
            elif tag == M + "oMath":
                out.append(r"\(" + omml(child).strip() + r"\)")
            elif tag == M + "oMathPara":
                out.append("\n" + r"\[" + " ".join(omml(e).strip() for e in child.findall(M + "oMath"))
                           + r"\]" + "\n")
            elif tag in (W + "ins", W + "smartTag", W + "sdt"):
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
        if Path(name).suffix.lower() not in (".png", ".jpg", ".jpeg", ".pdf"):
            self.warnings.append(f"img/{name}: formato no admitido por pdfLaTeX (conviértelo a PNG).")
        return r"\mtxfit{\includegraphics{img/" + name + "}}"

    # -- blocks ------------------------------------------------------------
    def convert(self) -> tuple[str, dict]:
        meta = self.meta()
        body = self._xml("word/document.xml").find(W + "body")
        out: list[str] = []
        lst: list[tuple[int, bool, str]] = []

        def close_list():
            if lst:
                out.append(self.lst(lst))
                lst.clear()
        for el in body:
            if el.tag == W + "tbl":
                close_list()
                out.append(self.table(el))
                continue
            if el.tag != W + "p":
                continue
            ppr = el.find(W + "pPr")
            style_id = ""
            num = None
            if ppr is not None:
                ps = ppr.find(W + "pStyle")
                style_id = ps.get(W + "val") if ps is not None else ""
                num = ppr.find(W + "numPr")
            style = self.styles.get(style_id, style_id.lower())
            text = self.runs(el).strip()
            if num is not None and not style.startswith("heading"):
                ilvl = num.find(W + "ilvl")
                nid = num.find(W + "numId")
                level = ilvl.get(W + "val") if ilvl is not None else "0"
                numbered = self.numbering.get((nid.get(W + "val") if nid is not None else "", level), False)
                if text:
                    lst.append((int(level), numbered, text))
                continue
            close_list()
            if not text:
                continue
            if style == "title":
                meta.setdefault("title", text)
            elif style == "subtitle":
                meta["subtitle"] = text
            elif style in ("author", "date"):
                # Title-block paragraphs (pandoc and some templates use them)
                meta.setdefault("author" if style == "author" else "date", text)
            elif m := re.match(r"heading (\d)", style):
                n = int(m.group(1))
                cmd = self.sections[min(n, len(self.sections)) - 1]
                out.append("\\" + cmd + "{" + re.sub(r"\\\\ ?", " ", text) + "}")
            elif style in ("quote", "intense quote"):
                out.append("\\begin{quote}\n" + text + "\n\\end{quote}")
            elif text.startswith(r"\mtxfit") and text.endswith("}"):
                out.append("\\begin{center}\n" + text + "\n\\end{center}")
            elif "caption" in style:
                out.append(r"\begin{center}\small " + text + r"\end{center}")
            else:
                out.append(text)
        close_list()
        return "\n\n".join(out), meta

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
        rows = []
        for tr in tbl.iter(W + "tr"):
            rows.append([" ".join(self.runs(p).strip() for p in tc.iter(W + "p")).strip()
                          for tc in tr.findall(W + "tc")])
        if not rows:
            return ""
        n = max(len(f) for f in rows)
        long = max((len(c) for f in rows for c in f), default=0) > 40
        spec = ("X" if long else "l") * n
        environment = "tabularx" if long else "tabular"
        width = "{\\linewidth}" if long else ""
        lines = [r"\begin{table}[htbp]", r"  \centering", f"  \\begin{{{environment}}}{width}{{{spec}}}",
                  r"    \toprule"]
        for i, f in enumerate(rows):
            f = (f + [""] * n)[:n]
            if i == 0:
                f = [r"\textbf{" + c + "}" if c else c for c in f]
            lines.append("    " + " & ".join(f) + r" \\")
            if i == 0:
                lines.append(r"    \midrule")
        lines += [r"    \bottomrule", f"  \\end{{{environment}}}", r"\end{table}"]
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Convierte Markdown o Word a LaTeX con meowTeX.")
    ap.add_argument("input", help="archivo .md o .docx (con pandoc: también .odt, .html, .rtf, .epub)")
    ap.add_argument("-o", "--output", help="archivo .tex o carpeta de salida")
    ap.add_argument("--language", default="auto", help="es, en, pt, fr, de, it, ca... o auto")
    ap.add_argument("--doc-class", choices=["article", "report"], default="article")
    ap.add_argument("--title-page", action="store_true", help="portada e índice en lugar de cabecera")
    ap.add_argument("--citations", help="norma de citas para meowtex (apa, ieee...)")
    ap.add_argument("--engine", choices=["auto", "pandoc", "builtin"], default="auto")
    ap.add_argument("--compile", action="store_true", help="compila el resultado con scripts/compile.py")
    ap.add_argument("--messages", choices=sorted(UI), default="es")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    ui = UI[args.messages]

    input = Path(args.input).resolve()
    res = {"ok": False, "input": str(input), "warnings": []}

    def finish(code: int, error: str | None = None) -> int:
        if error:
            res["error"] = error
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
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

    detected = False
    if args.language != "auto":
        language = args.language
    elif doc_language:
        language = doc_language
    else:
        language, detected = detect_language(text), True
    meta["origin"] = input.name
    target.write_text(document(body, meta, language, args, set()), encoding="utf-8")

    res.update({"ok": True, "tex": str(target), "engine": engine, "language": language,
                "detected_language": detected, "warnings": warnings})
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
        cmd = [sys.executable, str(ROOT / "scripts" / "compile.py"), str(target),
               "--messages", args.messages]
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
