#!/usr/bin/env python3
"""meowTeX · LaTeX build engine.

Compiles a .tex document to PDF and makes the usual decisions for you:

  * picks the engine (pdfLaTeX, XeLaTeX or LuaLaTeX) by reading the document;
  * runs BibTeX or Biber, makeindex and makeglossaries when they are needed;
  * repeats passes until cross-references are stable;
  * when something fails, explains the error and suggests a fix;
  * skips the build when nothing it reads has changed, and skips Biber,
    BibTeX, makeindex and passes whose inputs are unchanged;
  * optionally renders PNG previews of the pages (one overview sheet for
    long documents);
  * on request, PDF/A for archiving (--pdfa) and tagged PDF for screen
    readers (--tagged), through LaTeX's \\DocumentMetadata.

Usage:
  scripts/compile.py document.tex [options]

Only the Python 3.8+ standard library is required.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preferences import get as preference  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SHARED_TEX = ROOT / "tex"
AUX = ".meowtex-aux"

# ---------------------------------------------------------------------------
# User interface messages
# ---------------------------------------------------------------------------
UI = {
    "compiling": "Compiling {doc}",
    "engine": "Engine: {engine} ({reason})",
    "run_pass": "{engine} pass {n}",
    "tool": "Running {h}",
    "ok": "PDF written: {pdf} ({pages} pages, {passes} passes, {t:.1f} s)",
    "failure": "Compilation failed.",
    "error_in": "Error in {file}, line {line}:",
    "error_no_line": "Error:",
    "suggestion": "How to fix it",
    "warnings": "Warnings",
    "retry": "Retrying: {reason}",
    "previews": "Previews: {n} images in {dir}",
    "sheet": "Overview sheet: {f}",
    "cached": "Up to date: nothing changed since the last build (--force to rebuild)",
    "no_pdftoppm": "pdftoppm (poppler-utils) not found; skipping previews.",
    "missing_engine": "'{engine}' not found. Install TeX Live (e.g. sudo apt install texlive-latex-extra texlive-xetex).",
    "not_found": "File {doc} does not exist",
    "log": "Full log: {log}",
    "m_magic": "requested in the document",
    "m_forced": "chosen by you",
    "m_package": "the document uses {p}",
    "m_language": "language {i} needs a Unicode engine",
    "diagram": "Diagram {x} → PDF",
    "pdfa_xmp": "The PDF does not declare PDF/A in its metadata (did the document already have its own \\DocumentMetadata?).",
    "pdfa_sources": "Fonts not embedded, not valid for PDF/A: {f}.",
    "m_font": "font '{f}' is a system font",
    "m_script": "the text contains {e} script",
    "m_default": "default",
    "r_unicode": "pdfLaTeX cannot handle some characters; trying XeLaTeX",
    "r_aux": "auxiliary files were corrupted; deleting them and starting over",
    "r_biber": "Biber's cache was stale; clearing it",
}

# ---------------------------------------------------------------------------
# Error catalogue: log pattern -> explanation and fix.
# Named groups in the pattern can be used as {placeholders} in the texts.
# ---------------------------------------------------------------------------
# Commands people use without loading their package: command -> package.
PACKAGE_OF = {
    "toprule": "booktabs", "midrule": "booktabs", "bottomrule": "booktabs", "cmidrule": "booktabs",
    "includegraphics": "graphicx", "rotatebox": "graphicx", "scalebox": "graphicx", "resizebox": "graphicx",
    "multirow": "multirow", "rowcolor": "colortbl", "cellcolor": "colortbl", "textcolor": "xcolor",
    "color": "xcolor", "definecolor": "xcolor", "href": "hyperref", "url": "hyperref",
    "SI": "siunitx", "si": "siunitx", "qty": "siunitx", "num": "siunitx", "unit": "siunitx",
    "text": "amsmath", "dfrac": "amsmath", "tfrac": "amsmath", "eqref": "amsmath", "boldsymbol": "amsmath",
    "mathbb": "amssymb", "mathfrak": "amssymb", "therefore": "amssymb", "checkmark": "amssymb",
    "euro": "eurosym", "ding": "pifont", "lstinline": "listings", "lstinputlisting": "listings",
    "subcaption": "subcaption", "subcaptionbox": "subcaption", "FloatBarrier": "placeins",
    "setlist": "enumitem", "geometry": "geometry", "captionsetup": "caption", "pagecolor": "xcolor",
    "tikz": "tikz", "draw": "tikz", "node": "tikz", "tcbox": "tcolorbox", "newtcolorbox": "tcolorbox",
    "sout": "ulem", "uline": "ulem", "hl": "soul", "st": "soul", "cancel": "cancel",
    "bm": "bm", "mathscr": "mathrsfs", "nicefrac": "nicefrac", "xspace": "xspace", "lipsum": "lipsum",
    "makecell": "makecell", "thead": "makecell", "longtable": "longtable", "endhead": "longtable",
    "columncolor": "colortbl", "arraybackslash": "array", "newcolumntype": "array", "pdfpages": "pdfpages",
    "includepdf": "pdfpages", "blindtext": "blindtext", "ce": "mhchem", "mathds": "dsfont",
    "printbibliography": "biblatex", "addbibresource": "biblatex", "parencite": "biblatex", "textcite": "biblatex",
    "citep": "natbib", "citet": "natbib", "celsius": "siunitx", "degree": "gensymb", "textdegree": "textcomp",
    "onehalfspacing": "setspace", "doublespacing": "setspace", "setstretch": "setspace",
    "fancyhf": "fancyhdr", "fancyhead": "fancyhdr", "fancyfoot": "fancyhdr",
}

# Environments people use without loading their package: environment -> package.
PACKAGE_OF_ENV = {
    "lstlisting": "meowtex-code (or listings)", "algorithmic": "meowtex-code (or algpseudocode)",
    "algorithm": "meowtex-code (or algorithm)", "minted": "minted", "tikzpicture": "tikz", "axis": "pgfplots",
    "align": "amsmath", "align*": "amsmath", "gather": "amsmath", "gather*": "amsmath", "cases": "amsmath",
    "pmatrix": "amsmath", "bmatrix": "amsmath", "split": "amsmath", "multline": "amsmath", "equation*": "amsmath",
    "tabularx": "tabularx", "longtable": "longtable", "multicols": "multicol", "subfigure": "subcaption",
    "subtable": "subcaption", "wrapfigure": "wrapfig", "tcolorbox": "tcolorbox", "proof": "amsthm",
    "landscape": "pdflscape", "sidewaystable": "rotating", "sidewaysfigure": "rotating", "comment": "comment",
    "spacing": "setspace", "adjustwidth": "changepage", "forest": "forest", "circuitikz": "circuitikz",
}

ERRORS = [
    (r"Undefined control sequence",
     ("Unknown command{cmd}.",
      "Check the spelling or load the package that defines it with \\usepackage.")),
    (r"Missing \$ inserted",
     ("A math symbol was used outside math mode.",
      "Wrap the expression in $...$, or escape it if it is text: \\_ \\^{} \\&.")),
    (r"File `(?P<file>[^']+\.(?:png|jpe?g|pdf|eps|svg|gif|webp|bmp|tiff?))' not found",
     ("Image '{file}' not found.",
      "Check the name and the path, which is relative to the main .tex file. pdfLaTeX reads PNG, JPG and PDF only.")),
    (r"File `(?P<file>[^']+)' not found",
     ("File '{file}' not found.",
      "If it is a package, install it (tlmgr install {base} or your system's texlive-* package). If it is yours, check the path and name.")),
    (r"Too many \}'s",
     ("There is an extra closing brace }.",
      "Count the { and } around the reported line.")),
    (r"Runaway argument|File ended while scanning|Paragraph ended before",
     ("A closing brace } is missing (an argument never ends).",
      "Look for an unclosed { just before the reported line.")),
    (r"\\begin\{(?P<env>[^}]+)\} on input line \d+ ended by \\end\{(?P<env2>[^}]+)\}",
     ("Environment '{env}' is closed by \\end{{{env2}}}.",
      "Each \\begin{{...}} needs a matching \\end{{...}}, properly nested.")),
    (r"Environment (?P<env>\S+) undefined",
     ("Environment '{env}' is undefined.",
      "Check the name or load the package that defines it.")),
    (r"Misplaced alignment tab character &",
     ("An & appears outside a table or alignment.",
      "If it is text, write it as \\&.")),
    (r"Extra alignment tab has been changed to \\cr",
     ("A table row has more cells than declared columns.",
      "Check the number of & in the row or the column specification.")),
    (r"Unicode character (?P<char>\S+) \((?P<code>U\+[0-9A-F]+)\)\s+not set up",
     ("pdfLaTeX cannot typeset character {char} ({code}).",
      "Use XeLaTeX or LuaLaTeX (add '% !TEX program = xelatex' as the first line) or replace the character.")),
    (r"Missing (?:number|\\begin\{document\})",
     ("LaTeX found text or a wrong value where it expected something else.",
      "For 'Missing \\begin{document}', there is text in the preamble. For 'Missing number', check lengths and counters.")),
    (r"Option clash for package (?P<pkg>\S+)",
     ("Package '{pkg}' is loaded twice with different options.",
      "Load it once, or pass options earlier with \\PassOptionsToPackage.")),
    (r"Unknown option '(?P<opt>[^']+)'",
     ("Option '{opt}' does not exist for this package.",
      "Check the package documentation or the option's spelling.")),
    (r"Can be used only in preamble",
     ("A preamble-only command appears inside the document.",
      "Move it before \\begin{document}.")),
    (r"Fontspec error: \"font-not-found\"|The font \"(?P<font>[^\"]+)\" cannot be found",
     ("Font{font_txt} not found.",
      "Install it on the system or pick another (fc-list lists the available ones).")),
    (r"auto expansion is only possible with scalable fonts",
     ("A document font is a bitmap font, so microtype cannot expand it.",
      "Install scalable fonts (cm-super package) or compile with XeLaTeX and an OpenType font.")),
    (r"g__tag_struct_\d+_prop already defined|Package tagpdf Error",
     ("Accessibility tagging (--tagged) is experimental in LaTeX and a package in the document (e.g. tcolorbox boxes) does not support it yet in this TeX Live version.",
      "Compile without --tagged (--pdfa does work) or try a newer TeX Live.")),
    (r"pdf_link_user:nnn|PDF/A: Push button with JavaScript",
     ("Fillable forms are not compatible with --pdfa or --tagged in this TeX Live version.",
      "Build the form without --pdfa, or the paper version (--define printable) with --pdfa.")),
    (r"Invalid UTF-8 byte sequence[^\n]*lst@EC|\.listing:\d+:[^\n]*Invalid UTF-8",
     ("A code listing has a character that listings cannot read under pdfLaTeX (it is at the end of the context line).",
      "Replace that character in the code, or compile with LuaLaTeX (add '% !TEX program = lualatex' as the first line).")),
    (r"Points '(?P<pts>[^']*)' are not whole or half points",
     ("The exam class only adds up whole and half points, and {pts} is neither.",
      "Round it to a whole or half point, drop the points of the parts and say in the question what each one is worth, or multiply every score by the same factor.")),
    (r"needs XeLaTeX or LuaLaTeX",
     ("The chosen language only works with a Unicode engine.",
      "Add '% !TEX program = xelatex' as the first line.")),
]

WARNINGS = {
    "ref": "{n} undefined cross-references ({eg}). Check \\label and \\ref.",
    "citation": "{n} undefined citations ({eg}). Check the keys in the .bib file.",
    "overfull": "{n} lines overflow the margin (worst: {pt} pt at line {line}).",
    "glyph": "The font lacks {n} characters ({eg}): they are missing from the PDF. Replace them or choose a font that covers that script (e.g. font={{Noto Serif}}).",
    "hyphenation": "No hyphenation patterns for: {eg}. Install the language package (e.g. texlive-lang-{ex0}).",
}

# Scripts that pdfLaTeX cannot handle without special setup.
SCRIPTS = [
    ("CJK", r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]"),
    ("arabic", r"[\u0600-\u06ff\u0750-\u077f]"),
    ("hebrew", r"[\u0590-\u05ff]"),
    ("devanagari", r"[\u0900-\u097f]"),
    ("thai", r"[\u0e00-\u0e7f]"),
]
XE_PACKAGES = ["fontspec", "unicode-math", "polyglossia", "xeCJK", "ctex", "xltxtra", "bidi", "fontawesome5"]
LUA_PACKAGES = ["luacode", "luatexja", "lua-ul", "luaotfload", "lua-visual-debug", "directlua"]
UNICODE_LANGUAGES = {"ar", "he", "fa", "hi", "th", "zh", "ja", "ko", "arabic", "hebrew",
                   "persian", "hindi", "thai", "chinese", "japanese", "korean"}
RTL_LANGUAGES = {"ar", "he", "fa", "arabic", "hebrew", "persian", "urdu"}
PDF_FONTS = {"pagella", "termes", "lmodern", "heros"}


def fill(text: str, data: dict) -> str:
    """Replace {key} placeholders without touching other braces (common in LaTeX)."""
    text = re.sub(r"\{(\w+)\}", lambda m: str(data.get(m.group(1), m.group(0))), text)
    return text.replace("{{", "{").replace("}}", "}")


def t(key: str, **kw) -> str:
    return UI[key].format(**kw)


# ---------------------------------------------------------------------------
# Reading the document
# ---------------------------------------------------------------------------
def read_source(tex: Path, seen: set | None = None) -> str:
    """Return the document source without comments, with \\input/\\include inlined."""
    seen = seen or set()
    if tex in seen or not tex.exists():
        return ""
    seen.add(tex)
    text = tex.read_text(encoding="utf-8", errors="replace")
    clean = "\n".join(re.sub(r"(?<!\\)%.*", "", l) for l in text.splitlines())
    def include(m):
        name = m.group(1).strip()
        p = (tex.parent / name)
        if p.suffix != ".tex":
            p = p.with_suffix(".tex")
        return read_source(p, seen)
    return re.sub(r"\\(?:input|include|subfile)\{([^}]+)\}", include, clean)


def detect_engine(tex: Path) -> tuple[str, str]:
    raw = tex.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^%\s*!TEX\s+(?:TS-)?program\s*=\s*(\w+)", "\n".join(raw.splitlines()[:10]),
                  re.I | re.M)
    if m:
        return m.group(1).lower(), t("m_magic")
    src = read_source(tex)
    packages = re.findall(r"\\(?:usepackage|RequirePackage)(?:\[[^\]]*\])?\{([^}]+)\}", src)
    packages = {p.strip() for group in packages for p in group.split(",")}
    for p in LUA_PACKAGES:
        if p in packages or (p == "directlua" and "\\directlua" in src):
            return "lualatex", t("m_package", p=p)
    for p in XE_PACKAGES:
        if p in packages:
            return "xelatex", t("m_package", p=p)
    # meowTeX package options: language=... and font=...
    for opts in re.findall(r"\\usepackage\[([^\]]*)\]\{meowtex[\w-]*\}", src):
        mi = re.search(r"language\s*=\s*([\w-]+)", opts)
        if mi and mi.group(1).lower() in RTL_LANGUAGES:
            return "lualatex", t("m_language", i=mi.group(1))
        if mi and mi.group(1).lower() in UNICODE_LANGUAGES:
            return "xelatex", t("m_language", i=mi.group(1))
        mf = re.search(r"font\s*=\s*\{?([^,}]+)\}?", opts)
        if mf and mf.group(1).strip() not in PDF_FONTS:
            return "xelatex", t("m_font", f=mf.group(1).strip())
    for name, pattern in SCRIPTS:
        if re.search(pattern, src):
            rtl = name in ("arabic", "hebrew")
            return ("lualatex" if rtl else "xelatex"), t("m_script", e=name)
    return "pdflatex", t("m_default")


# ---------------------------------------------------------------------------
# Running the tools
# ---------------------------------------------------------------------------
@dataclass
class Result:
    ok: bool = False
    pdf: str = ""
    engine: str = ""
    reason: str = ""
    passes: int = 0
    tools: list = field(default_factory=list)
    pages: int = 0
    seconds: float = 0.0
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    retries: list = field(default_factory=list)
    previews: list = field(default_factory=list)
    pdfa: str = ""
    diagrams: list = field(default_factory=list)
    tagged: bool = False
    cached: bool = False
    sheet: str = ""
    log: str = ""


# meowTeX language= codes -> BCP 47 tags for the PDF /Lang entry.
LANG_PDF = {"es": "es-ES", "es-mx": "es-MX", "en": "en-US", "en-gb": "en-GB", "en-us": "en-US", "pt": "pt-PT",
            "pt-br": "pt-BR", "fr": "fr-FR", "de": "de-DE", "it": "it-IT", "ca": "ca-ES",
            "gl": "gl-ES", "eu": "eu-ES", "nl": "nl-NL", "ru": "ru-RU", "ar": "ar", "he": "he",
            "zh": "zh-CN", "ja": "ja-JP", "ko": "ko-KR", "pl": "pl-PL", "el": "el-GR"}


def document_metadata(tex: Path, args) -> str:
    """\\DocumentMetadata{...} for --pdfa / --tagged ("" when not asked).

    Uses LaTeX's PDF management (TeX Live 2022+). A document that already
    starts with \\DocumentMetadata keeps its own settings.
    """
    if not (getattr(args, "pdfa", None) or getattr(args, "tagged", False)):
        return ""
    try:
        source = tex.read_text(encoding="utf-8", errors="replace")
    except OSError:
        source = ""
    if re.search(r"^[^%\n]*\\DocumentMetadata", source, re.M):
        return ""
    keys = []
    if args.tagged:
        # phase-III: tagging of paragraphs, sections, lists, tables, figures
        # and maths in TeX Live 2023-2025.
        keys.append("testphase=phase-III")
    if args.pdfa:
        keys.append(f"pdfstandard=a-{args.pdfa}")
    m = re.search(r"\\usepackage\s*\[([^\]]*)\]\s*\{meowtex[\w-]*\}", source)
    mi = re.search(r"language\s*=\s*([\w-]+)", m.group(1)) if m else None
    if mi and mi.group(1).lower() in LANG_PDF:
        keys.append(f"lang={LANG_PDF[mi.group(1).lower()]}")
    return "\\DocumentMetadata{" + ", ".join(keys) + "}"


def check_pdfa(pdf: Path) -> list[str]:
    """Quick PDF/A checks we can do without veraPDF: XMP claim and fonts."""
    problems = []
    data = pdf.read_bytes()
    if b"pdfaid:part" not in data and b"pdfaid:part" not in _decompressed(data):
        problems.append(t("pdfa_xmp"))
    if shutil.which("pdffonts"):
        p = subprocess.run(["pdffonts", str(pdf)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           text=True, errors="replace")
        unembedded = []
        for line in p.stdout.splitlines()[2:]:
            parts = line.split()
            # columns: name type [encoding] emb sub uni object ID
            if len(parts) >= 7 and parts[-5] == "no":
                unembedded.append(parts[0])
        if unembedded:
            problems.append(t("pdfa_sources", f=", ".join(sorted(set(unembedded))[:4])))
    return problems


def _decompressed(data: bytes) -> bytes:
    import zlib
    parts = []
    for m in re.finditer(rb"stream\r?\n", data):
        try:
            parts.append(zlib.decompress(data[m.end():data.find(b"endstream", m.end())]))
        except zlib.error:
            pass
    return b"".join(parts)


def document_sources(tex: Path, limit: int = 50) -> list[Path]:
    """The document and the files it \\input's or \\include's (recursively)."""
    seen, pending = [], [tex]
    while pending and len(seen) < limit:
        f = pending.pop(0)
        if f in seen or not f.is_file():
            continue
        seen.append(f)
        text = strip_comments(f.read_text(encoding="utf-8", errors="replace"))
        for m in re.finditer(r"\\(?:input|include|subfile)\s*\{([^}]+)\}", text):
            name = m.group(1).strip()
            candidate = (tex.parent / name)
            if candidate.suffix != ".tex":
                candidate = candidate.with_name(candidate.name + ".tex")
            pending.append(candidate)
    return seen


def strip_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*", "", line) for line in text.splitlines())


def prepare_diagrams(tex: Path, say) -> tuple[list, list]:
    """Build the PDFs of \\externaldiagram{x.mmd|x.dot|x.puml} that are missing or older
    than their source, with scripts/diagram.py. Returns (built, warnings)."""
    done, warnings = [], []
    seen = set()
    color = "blue"
    for f in document_sources(tex):
        text = strip_comments(f.read_text(encoding="utf-8", errors="replace"))
        mc = re.search(r"\\usepackage\s*\[[^\]]*color\s*=\s*([\w-]+)[^\]]*\]\s*\{meowtex[\w-]*\}", text)
        if mc:
            color = mc.group(1)
        for m in re.finditer(r"\\externaldiagram\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}", text):
            source = (tex.parent / m.group(1).strip()).resolve()
            if source in seen:
                continue
            seen.add(source)
            pdf = source.with_suffix(".pdf")
            if pdf.exists() and source.exists() and pdf.stat().st_mtime >= source.stat().st_mtime:
                continue
            try:
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                import diagram  # scripts/diagram.py
                diagram.generate(source, pdf, "pdf", color if color in diagram.PALETTES else "blue")
                done.append(str(pdf))
                say("  · " + t("diagram", x=source.name))
            except Exception as e:  # missing tool, syntax error in the source...
                warnings.append({"type": "diagram", "text": str(e)})
    return done, warnings


class Compiler:
    def __init__(self, tex: Path, args):
        self.tex = tex
        self.dir = tex.parent
        self.name = tex.stem
        self.aux = self.dir / AUX
        # Each set of --define flags gets its own aux folder, so the student
        # and answer-key versions of an exam do not overwrite each other.
        self.define = [d.lstrip("\\") for d in (args.define or [])]
        for d in self.define:
            if not re.fullmatch(r"[A-Za-z]+", d):
                print(f"--define: '{d}' is not a valid macro name (letters only)", file=sys.stderr)
                raise SystemExit(2)
        self.metadata = document_metadata(tex, args)
        variant = sorted(self.define)
        if self.metadata:
            variant += [f"pdfa{args.pdfa}" if args.pdfa else "", "tag" if args.tagged else ""]
        variant = [v for v in variant if v]
        if variant:
            self.aux = self.aux / "-".join(variant)
        self.args = args
        self.env = os.environ.copy()
        sep = os.pathsep
        # The trailing empty entry keeps TeX's default search paths.
        self.env["TEXINPUTS"] = sep.join([str(self.dir), f"{SHARED_TEX}//",
                                           self.env.get("TEXINPUTS", "")]) + sep
        self.env["BIBINPUTS"] = sep.join([str(self.dir), self.env.get("BIBINPUTS", "")]) + sep
        # Biber and BibTeX find .bib files through kpathsea (BIBINPUTS);
        # max_print_line stops TeX from wrapping log lines.
        self.env["max_print_line"] = "10000"
        self.env["BSTINPUTS"] = sep.join([str(self.dir), self.env.get("BSTINPUTS", "")]) + sep

    def say(self, msg: str):
        if not self.args.quiet and not self.args.json:
            print(msg, flush=True)

    def run(self, cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
        return subprocess.run(cmd, cwd=cwd, env=self.env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, errors="replace")

    def run_pass(self, engine: str) -> bool:
        # -recorder writes <name>.fls, the list of every file the run read,
        # which the up-to-date check uses.
        cmd = [engine, "-interaction=nonstopmode", "-halt-on-error", "-file-line-error",
               "-recorder", f"-output-directory={self.aux}"]
        if self.define or self.metadata:
            # Code run before the document is read: \DocumentMetadata (PDF/A,
            # tagging) must come before \documentclass, and --define macros
            # (\def\solutions{}) before the preamble tests them.
            defs = self.metadata
            if self.define:
                defs += "".join(f"\\def\\{d}{{}}" for d in self.define)
                # meowtex-dynamic turns the listed names into switches.
                defs += "\\def\\mtxdefined{" + ",".join(self.define) + "}"
            cmd += [f"-jobname={self.name}", f"{defs}\\input{{{self.tex.name}}}"]
        else:
            cmd.append(self.tex.name)
        return self.run(cmd, self.dir).returncode == 0

    def fingerprint(self) -> str:
        h = hashlib.sha1()
        for ext in (".aux", ".toc", ".lof", ".lot", ".bbl", ".nav", ".out", ".ind", ".gls"):
            f = self.aux / f"{self.name}{ext}"
            if f.exists():
                h.update(f.read_bytes())
        return h.hexdigest()

    def has_references(self) -> bool:
        f = self.aux / f"{self.name}.aux"
        txt = f.read_text(errors="replace") if f.exists() else ""
        return bool(re.search(r"\\newlabel|\\@writefile|\\bibcite|\\abx@aux", txt))

    def log_text(self) -> str:
        f = self.aux / f"{self.name}.log"
        return f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""

    def tool_inputs(self, tool: str) -> list[Path]:
        """Files whose content decides the output of an auxiliary tool."""
        base, aux = self.name, self.aux
        if tool == "biber":
            bcf = aux / f"{base}.bcf"
            text = bcf.read_text(encoding="utf-8", errors="replace") if bcf.exists() else ""
            names = re.findall(r"<bcf:datasource[^>]*>([^<]+)</bcf:datasource>", text)
            return [bcf] + [self.find_bib(n) for n in names]
        if tool == "bibtex":
            files, names = [], []
            pending = [aux / f"{base}.aux"]
            while pending:  # \include'd chapters keep their citations in their own .aux
                f = pending.pop()
                if f in files or not f.exists():
                    continue
                files.append(f)
                text = f.read_text(errors="replace")
                pending += [aux / m for m in re.findall(r"\\@input\{([^}]+)\}", text)]
                for group in re.findall(r"\\bibdata\{([^}]+)\}", text):
                    names += [n.strip() for n in group.split(",")]
            return files + [self.find_bib(n) for n in names]
        if tool == "makeindex":
            return [aux / f"{base}.idx"]
        return [aux / f"{base}{ext}" for ext in (".glo", ".acn", ".ist")]

    def find_bib(self, name: str) -> Path:
        name = name if name.endswith(".bib") else name + ".bib"
        for folder in (self.dir, self.aux):
            if (folder / name).exists():
                return folder / name
        return Path(name)

    def needs(self, tool: str, output: str) -> tuple[bool, str]:
        """(run?, digest): a tool reruns only when its inputs changed or its
        output is missing. The digest is saved with remember() after a run."""
        h = hashlib.sha1()
        for f in self.tool_inputs(tool):
            h.update(str(f.name).encode())
            if tool == "bibtex" and f.suffix == ".aux":
                # Only the lines BibTeX reads; labels and page numbers do not matter.
                text = f.read_text(errors="replace")
                h.update("".join(re.findall(r"^\\(?:citation|bibdata|bibstyle)\{.*$", text, re.M)).encode())
            elif f.is_file():
                h.update(f.read_bytes())
        digest = h.hexdigest()
        stamp = self.aux / f"{self.name}.{tool}-stamp"
        fresh = (self.aux / f"{self.name}{output}").exists() and stamp.exists() \
            and stamp.read_text() == digest
        return not fresh, digest

    def remember(self, tool: str, digest: str):
        (self.aux / f"{self.name}.{tool}-stamp").write_text(digest)

    def auxiliary_tools(self, r: Result) -> bool:
        """Run Biber/BibTeX, makeindex and makeglossaries when the document needs
        them and their inputs changed since the last run."""
        base = self.name
        done = False
        if (self.aux / f"{base}.bcf").exists():
            run, digest = self.needs("biber", ".bbl")
            if run:
                self.say("  · " + t("tool", h="biber"))
                p = self.run(["biber", base], self.aux)
                if p.returncode != 0 and "cache" in p.stdout.lower():
                    r.retries.append(t("r_biber"))
                    cache = self.run(["biber", "--cache"], self.dir).stdout.strip()
                    if cache and Path(cache).exists():
                        shutil.rmtree(cache, ignore_errors=True)
                    p = self.run(["biber", base], self.aux)
                r.tools.append("biber")
                if p.returncode != 0:
                    r.errors.append({"file": f"{base}.bcf", "line": None,
                                      "message": "Biber: " + last_lines(p.stdout, "ERROR"),
                                      "explanation": "", "solution": ""})
                    return False
                self.remember("biber", digest)
                done = True
        else:
            aux_txt = (self.aux / f"{base}.aux")
            if aux_txt.exists() and "\\bibdata" in aux_txt.read_text(errors="replace"):
                run, digest = self.needs("bibtex", ".bbl")
                if run:
                    self.say("  · " + t("tool", h="bibtex"))
                    p = self.run(["bibtex", base], self.aux)
                    r.tools.append("bibtex")
                    if p.returncode >= 2:
                        r.errors.append({"file": f"{base}.aux", "line": None,
                                          "message": "BibTeX: " + last_lines(p.stdout, "error"),
                                          "explanation": "", "solution": ""})
                        return False
                    self.remember("bibtex", digest)
                    done = True
        if (self.aux / f"{base}.idx").exists() and shutil.which("makeindex"):
            run, digest = self.needs("makeindex", ".ind")
            if run:
                self.say("  · " + t("tool", h="makeindex"))
                self.run(["makeindex", f"{base}.idx"], self.aux)
                r.tools.append("makeindex")
                self.remember("makeindex", digest)
                done = True
        if (self.aux / f"{base}.glo").exists() and shutil.which("makeglossaries"):
            run, digest = self.needs("makeglossaries", ".gls")
            if run:
                self.say("  · " + t("tool", h="makeglossaries"))
                self.run(["makeglossaries", "-d", str(self.aux), base], self.dir)
                r.tools.append("makeglossaries")
                self.remember("makeglossaries", digest)
                done = True
        return done

    # -- Up-to-date check ---------------------------------------------------
    def stamp_key(self, engine: str) -> str:
        return f"{engine}|{','.join(sorted(self.define))}|{self.metadata}"

    def recorded_inputs(self) -> list[str]:
        """Every file the last run read (from the .fls), minus the ones it wrote."""
        fls = self.aux / f"{self.name}.fls"
        if not fls.exists():
            return []
        inputs, outputs = [], set()
        for line in fls.read_text(encoding="utf-8", errors="replace").splitlines():
            kind, _, path = line.partition(" ")
            if kind not in ("INPUT", "OUTPUT"):
                continue
            full = os.path.normpath(os.path.join(self.dir, path))
            if kind == "OUTPUT":
                outputs.add(full)
            elif full not in inputs:
                inputs.append(full)
        aux = str(self.aux.resolve())
        files = [f for f in inputs if f not in outputs and not f.startswith(aux + os.sep)
                 and os.path.isfile(f)]
        for tool in ("biber", "bibtex"):  # .bib files are read by the tool, not by TeX
            if (self.aux / f"{self.name}.{tool}-stamp").exists():
                files += [str(f) for f in self.tool_inputs(tool) if f.suffix == ".bib" and f.is_file()]
        return files

    @staticmethod
    def signature(path: str) -> list:
        st = os.stat(path)
        return [st.st_size, st.st_mtime_ns]

    def save_stamp(self, engine: str, reason: str):
        files = {}
        for f in self.recorded_inputs():
            try:
                files[f] = self.signature(f)
            except OSError:
                pass
        data = {"key": self.stamp_key(engine), "engine": engine, "reason": reason, "files": files}
        (self.aux / f"{self.name}.meowtex-stamp.json").write_text(json.dumps(data), encoding="utf-8")

    def up_to_date(self, engine: str) -> dict | None:
        """The saved stamp when the PDF is current: same engine and options, and
        every file the last build read has the same size and modification time."""
        stamp = self.aux / f"{self.name}.meowtex-stamp.json"
        if not stamp.exists() or not (self.aux / f"{self.name}.pdf").exists():
            return None
        try:
            data = json.loads(stamp.read_text(encoding="utf-8"))
            if data.get("key") != self.stamp_key(engine) or not data.get("files"):
                return None
            for f, sig in data["files"].items():
                if self.signature(f) != sig:
                    return None
        except (OSError, ValueError):
            return None
        return data

    def forget_stamp(self):
        (self.aux / f"{self.name}.meowtex-stamp.json").unlink(missing_ok=True)

    def compile(self, engine: str, reason: str, r: Result) -> bool:
        r.engine, r.reason = engine, reason
        self.say(t("engine", engine=engine, reason=reason))
        self.aux.mkdir(parents=True, exist_ok=True)
        self.forget_stamp()
        # The cross-reference files of the last build are the baseline: if the
        # first pass writes them unchanged, the document is already stable.
        previous = self.fingerprint() if (self.aux / f"{self.name}.aux").exists() else None
        for n in range(1, self.args.max_passes + 1):
            self.say("  · " + t("run_pass", n=n, engine=engine))
            r.passes = n
            if not self.run_pass(engine):
                return False
            # Bibliography and index tools run whenever their inputs changed
            # (a citation in a caption only reaches the .bcf on the second pass).
            if n < self.args.max_passes and self.auxiliary_tools(r):
                previous = None
                continue
            if r.errors:
                return False
            log = self.log_text()
            current = self.fingerprint()
            # Requests to run Biber/BibTeX are answered by the digests above.
            asks = re.search(r"Rerun to get|Label\(s\) may have changed|Please rerun LaTeX|"
                             r"Rerun LaTeX", log)
            if not asks and current == previous:
                break
            if n == 1 and not asks and not self.has_references():
                break  # nothing left for a second pass to resolve
            previous = current
        return True


def last_lines(text: str, key: str) -> str:
    lines = [l for l in text.splitlines() if key.lower() in l.lower()]
    return (lines[-1] if lines else (text.strip().splitlines() or [""])[-1]).strip()


# ---------------------------------------------------------------------------
# Log analysis
# ---------------------------------------------------------------------------
FRAME = re.compile(r"\\begin\{frame\}(?P<opt>(?:<[^>]*>)?(?:\[[^\]]*\])?)(?P<body>.*?)\\end\{frame\}", re.S)
VERBATIM = re.compile(r"\\begin\{(lstlisting|verbatim\*?|Verbatim|minted)\}|\\(?:verb|lstinline|mintinline)\b")


def fragile_frame(tex: Path) -> int | None:
    """Line of the first Beamer frame that holds code but is not [fragile]."""
    try:
        src = tex.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if not re.search(r"\\documentclass(?:\[[^\]]*\])?\{beamer\}", src):
        return None
    for m in FRAME.finditer(src):
        if "fragile" not in m.group("opt") and VERBATIM.search(m.group("body")):
            return src.count("\n", 0, m.start()) + 1
    return None


def parse_errors(log: str, doc: str = "") -> list[dict]:
    errors = []
    lines = log.splitlines()
    for i, l in enumerate(lines):
        m = re.match(r"^(?P<file>[^:\s][^:]*\.\w{2,8}):(?P<line>\d+): (?P<msg>.*)", l)
        m2 = None if m else re.match(r"^! (?P<msg>.*)", l)
        if not (m or m2):
            continue
        g = (m or m2).groupdict()
        msg = g["msg"]
        if re.match(r"(==> Fatal error|Emergency stop|Interruption|  ==>)", msg.strip()):
            continue
        # Messages that continue over several lines
        for extra in lines[i + 1:i + 4]:
            if extra.strip() and not extra.startswith(("l.", "!", "See ", "Type ")):
                msg += " " + extra.strip()
            else:
                break
        context = ""
        for extra in lines[i + 1:i + 12]:
            mm = re.match(r"^l\.(\d+) (.*)", extra)
            if mm:
                context = mm.group(2).strip()
                if not g.get("line"):
                    g["line"] = mm.group(1)
                break
        err = {"file": Path(g.get("file") or "").name or doc,
               "line": int(g["line"]) if g.get("line") else None,
               "message": msg.strip(), "context": context,
               "explanation": "", "solution": ""}
        search_text = msg + " " + " ".join(lines[i:i + 6])
        for pattern, texts in ERRORS:
            mp = re.search(pattern, search_text)
            if mp:
                d = {k: (v or "") for k, v in mp.groupdict().items()}
                cmd = re.search(r"(\\[A-Za-z@]+)\s*$", context)
                d["cmd"] = f" {cmd.group(1)}" if cmd else ""
                package = PACKAGE_OF.get(cmd.group(1)[1:]) if cmd else ""
                if d.get("env") and "undefined" in pattern:
                    package = PACKAGE_OF_ENV.get(d["env"], "")
                d["base"] = Path(d.get("file", "")).stem
                d["font_txt"] = f" «{d['font']}»" if d.get("font") else ""
                exp, sol = texts
                err["explanation"] = fill(exp, d)
                err["solution"] = fill(sol, d)
                if package and ("Undefined control" in pattern or "undefined" in pattern):
                    err["solution"] = (f"It comes from the {package} package: add \\usepackage{{{package.split(' ')[0]}}}"
                                       " to the preamble.")
                break
        if not any(e["message"] == err["message"] and e["line"] == err["line"] for e in errors):
            errors.append(err)
        if len(errors) >= 3:
            break
    return errors


def parse_warnings(log: str, threshold_pt: float) -> list[dict]:
    warnings = []
    def fmt(key, **kw):
        return fill(WARNINGS[key], kw)
    refs = sorted(set(re.findall(r"Reference `([^']+)' on page \d+ undefined", log)))
    if refs:
        warnings.append({"type": "ref", "text": fmt("ref", n=len(refs), eg=", ".join(refs[:4]))})
    citations = sorted(set(re.findall(r"Citation [`']([^']+)' (?:on page \d+ )?undefined", log)))
    if citations:
        warnings.append({"type": "citation", "text": fmt("citation", n=len(citations), eg=", ".join(citations[:4]))})
    over = [(float(a), int(b)) for a, b in
            re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\).*?lines? (\d+)", log)]
    over = [o for o in over if o[0] >= threshold_pt]
    if over:
        worst = max(over)
        warnings.append({"type": "overfull", "text": fmt("overfull", n=len(over), pt=f"{worst[0]:.1f}", line=worst[1])})
    # Characters "typeset" in \nullfont (e.g. stray text inside a TikZ
    # picture) are invisible, so they are not reported.
    glyphs = sorted(set(re.findall(r"Missing character: There is no (\S+)(?: \(U\+[0-9A-F]+\))? in font (?!nullfont)", log)))
    if glyphs:
        warnings.append({"type": "glyph", "text": fmt("glyph", n=len(glyphs), eg=" ".join(glyphs[:6]))})
    no_hyphenation = sorted(set(re.findall(r"No hyphenation patterns were (?:preloaded|loaded) for\s+\(babel\)\s+the language `(\w+)'", log)))
    if no_hyphenation:
        warnings.append({"type": "hyphenation", "text": fmt("hyphenation", eg=", ".join(no_hyphenation), ex0=no_hyphenation[0])})
    return warnings


def count_pages(log: str) -> int:
    m = re.search(r"Output written on .*?\((\d+) pages?", log, re.S)
    return int(m.group(1)) if m else 0


SHEET_FROM = 5          # documents with this many pages get an overview sheet
SHEET_WIDTH = 1568      # px: the largest side an image keeps when a model reads it
SHEET_MAX = 40          # pages per sheet


def generate_previews(pdf: Path, target: Path, dpi: int, pages: str | None,
                      count: int = 0, sheet_only: bool = False) -> tuple[list[str], str]:
    """PNG previews. Returns (page images, overview sheet or "").

    A model looking at a 30-page document does not need 30 images: one sheet
    with every page as a thumbnail shows the layout (breaks, empty pages,
    figure placement) for the cost of one image, and page 1 shows the type.
    """
    if not shutil.which("pdftoppm"):
        print(t("no_pdftoppm"), file=sys.stderr)
        return [], ""
    target.mkdir(parents=True, exist_ok=True)
    for old in list(target.glob(f"{pdf.stem}-page-*.png")) + list(target.glob(f"{pdf.stem}-sheet*.png")):
        old.unlink()
    sheet = ""
    if sheet_only or (not pages and count >= SHEET_FROM):
        sheet = contact_sheet(pdf, target / f"{pdf.stem}-sheet.png", count)
        if sheet_only:
            return [], sheet
        pages = "1"
    cmd = ["pdftoppm", "-png", "-r", str(dpi)]
    if pages and pages != "all":
        a, _, b = pages.partition("-")
        cmd += ["-f", a, "-l", b or a]
    cmd += [str(pdf), str(target / f"{pdf.stem}-page")]
    subprocess.run(cmd, check=False)
    return sorted(str(p) for p in target.glob(f"{pdf.stem}-page-*.png")), sheet


def contact_sheet(pdf: Path, out: Path, count: int) -> str:
    """Every page (up to SHEET_MAX) as a thumbnail on one PNG, in reading order."""
    import tempfile
    n = min(count or SHEET_MAX, SHEET_MAX)
    cols = 4 if n <= 12 else 6 if n <= 24 else 8
    gap = 4
    width = (SHEET_WIDTH - gap * (cols + 1)) // cols
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-l", str(n), "-scale-to-x", str(width), "-scale-to-y", "-1",
                        str(pdf), str(Path(tmp) / "p")], check=False)
        thumbs = [read_ppm(f) for f in sorted(Path(tmp).glob("p-*.ppm"))]
    if not thumbs:
        return ""
    cell_h = max(h for _, h, _ in thumbs)
    rows = -(-len(thumbs) // cols)
    W, H = gap + cols * (width + gap), gap + rows * (cell_h + gap)
    grey = bytes((150, 150, 150))
    canvas = [bytearray(grey * W) for _ in range(H)]
    for i, (w, h, data) in enumerate(thumbs):
        x0 = gap + (i % cols) * (width + gap)
        y0 = gap + (i // cols) * (cell_h + gap)
        for y in range(h):
            canvas[y0 + y][3 * x0:3 * (x0 + w)] = data[3 * w * y:3 * w * (y + 1)]
    write_png(out, W, H, canvas)
    return str(out)


def read_ppm(path: Path) -> tuple[int, int, bytes]:
    data = path.read_bytes()
    fields, pos = [], 0
    while len(fields) < 4:  # P6, width, height, maxval
        while data[pos:pos + 1].isspace():
            pos += 1
        start = pos
        while not data[pos:pos + 1].isspace():
            pos += 1
        fields.append(data[start:pos])
    w, h = int(fields[1]), int(fields[2])
    return w, h, data[pos + 1:pos + 1 + 3 * w * h]


def write_png(path: Path, w: int, h: int, rows: list) -> None:
    import struct
    import zlib
    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    raw = b"".join(b"\0" + bytes(r) for r in rows)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def compact_json(data: dict) -> str:
    """One line, without empty or false fields except "ok": agents read less."""
    return json.dumps({k: v for k, v in data.items() if k == "ok" or v not in ("", [], {}, None, False, 0.0)
                       or (k == "passes" and data.get("ok"))},
                      ensure_ascii=False)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="compile.py",
        description="Compiles a LaTeX document to PDF with automatic engine, "
                    "bibliography and pass detection, and explains the errors.")
    ap.add_argument("document", help="main .tex file")
    ap.add_argument("--engine", choices=["auto", "pdflatex", "xelatex", "lualatex"], default=None)
    ap.add_argument("--output", help="folder for the PDF (default: that of the .tex)")
    ap.add_argument("--name", help="PDF name without extension (default: that of the .tex)")
    ap.add_argument("--preview", action="store_true", help="generate PNG images of the pages")
    ap.add_argument("--preview-dpi", type=int, default=110)
    ap.add_argument("--preview-pages",
                    help="page range for the previews, e.g. 1-3, or 'all'. Default: every page up "
                         f"to {SHEET_FROM - 1} pages; longer documents get page 1 and one overview sheet")
    ap.add_argument("--preview-sheet", action="store_true",
                    help="only the overview sheet (every page as a thumbnail, one image)")
    ap.add_argument("--force", action="store_true",
                    help="compile even if nothing changed since the last build")
    ap.add_argument("--define", action="append", metavar="MACRO",
                    help="define an empty macro before compiling (e.g. solutions); repeatable")
    ap.add_argument("--pdfa", nargs="?", const="2b", choices=["1b", "2b", "2u", "3b", "3u"],
                    help="PDF/A for archiving (default 2b)")
    ap.add_argument("--tagged", action="store_true",
                    help="tagged PDF (accessible, screen readers); experimental")
    ap.add_argument("--max-passes", type=int, default=5)
    ap.add_argument("--threshold-overfull", type=float, default=2.0,
                    help="ignore overfull boxes smaller than these points (default 2)")
    ap.add_argument("--clean", action="store_true", help="delete the auxiliary folder when done")
    ap.add_argument("--json", action="store_true", help="print the result as JSON (for agents)")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    tex = Path(args.document).resolve()
    if tex.is_dir():
        tex = tex / "main.tex"
    if args.engine is None:  # saved preference (scripts/preferences.py), else automatic
        args.engine = preference("engine", start=tex.parent, only_saved=True) or "auto"
    if not tex.exists():
        print(t("not_found", doc=args.document), file=sys.stderr)
        return 2

    start = time.time()
    r = Result()
    comp = Compiler(tex, args)
    try:
        shown = tex.relative_to(Path.cwd())
    except ValueError:
        shown = tex
    comp.say("=" * 3 + " " + t("compiling", doc=shown) + " " + "=" * 3)

    if args.engine == "auto":
        engine, reason = detect_engine(tex)
    else:
        engine, reason = args.engine, t("m_forced")
    if not shutil.which(engine):
        print(t("missing_engine", engine=engine), file=sys.stderr)
        return 2

    r.diagrams, diagram_warnings = prepare_diagrams(tex, comp.say)
    stamp = None if args.force else comp.up_to_date(engine)
    if stamp:
        # Nothing the last build read has changed: reuse its PDF and log.
        ok, r.cached = True, True
        r.engine, r.reason = stamp["engine"], stamp["reason"]
        comp.say(t("cached"))
    else:
        ok = comp.compile(engine, reason, r)
    log = comp.log_text()

    # Automatic recovery (never modifies the user's files)
    if not ok and not r.errors:
        if re.search(r"File ended while scanning use of .*\.aux|"
                     r"\.aux:\d+:|Extra \}, or forgotten \\endgroup.*\.aux", log):
            r.retries.append(t("r_aux"))
            comp.say(t("retry", reason=t("r_aux")))
            shutil.rmtree(comp.aux, ignore_errors=True)
            r.tools.clear()
            ok = comp.compile(engine, reason, r)
            log = comp.log_text()
        elif engine == "pdflatex" and args.engine == "auto" and \
                re.search(r"Unicode character [^\n]*\n?[^\n]*not set up for use with LaTeX", log) and shutil.which("xelatex"):
            r.retries.append(t("r_unicode"))
            comp.say(t("retry", reason=t("r_unicode")))
            shutil.rmtree(comp.aux, ignore_errors=True)
            r.tools.clear()
            ok = comp.compile("xelatex", t("r_unicode"), r)
            log = comp.log_text()

    r.log = str(comp.aux / f"{tex.stem}.log")
    r.seconds = time.time() - start
    pdf_aux = comp.aux / f"{tex.stem}.pdf"
    if ok and pdf_aux.exists():
        r.ok = True
        target = Path(args.output).resolve() if args.output else tex.parent
        target.mkdir(parents=True, exist_ok=True)
        pdf = target / f"{args.name or tex.stem}.pdf"
        shutil.copy2(pdf_aux, pdf)
        r.pdf = str(pdf)
        r.pages = count_pages(log)
        r.warnings = diagram_warnings + parse_warnings(log, args.threshold_overfull)
        if args.pdfa:
            r.pdfa = args.pdfa
            r.warnings += [{"type": "pdfa", "text": x} for x in check_pdfa(pdf)]
        if args.tagged:
            r.tagged = True
        if args.preview or args.preview_sheet:
            r.previews, r.sheet = generate_previews(pdf, target / "previews", args.preview_dpi,
                                                    args.preview_pages, r.pages, args.preview_sheet)
        if not r.cached:
            comp.save_stamp(r.engine, r.reason)
    else:
        r.errors = r.errors or parse_errors(log, tex.name)
        line = fragile_frame(tex)
        if line and r.errors:
            # Code in a plain frame fails with a different cryptic message every time
            r.errors[0].update(explanation=f"The frame that starts on line {line} holds code but is not fragile.",
                               solution="Write \\begin{frame}[fragile] on frames with listings or \\verb.")
        if not r.errors:
            # Never fail silently: the end of the log says what stopped the run
            tail = [l.strip() for l in log.splitlines() if l.strip()
                    and not l.startswith(("Here is how much", " ")) and "stack positions" not in l]
            r.errors = [{"file": tex.name, "line": None, "message": " | ".join(tail[-4:])[-500:],
                         "context": "", "explanation": "The build stopped without a LaTeX error line.",
                         "solution": "Read the end of the log file for the cause."}]
        r.warnings = diagram_warnings

    # Report
    if args.json:
        print(compact_json(r.__dict__))
    elif r.ok:
        comp.say("✓ " + t("ok", pdf=r.pdf, pages=r.pages, passes=r.passes, t=r.seconds))
        if r.warnings:
            comp.say(t("warnings") + ":")
            for a in r.warnings:
                comp.say("  ! " + a["text"])
        if r.previews:
            comp.say(t("previews", n=len(r.previews), dir=Path(r.previews[0]).parent))
        if r.sheet:
            comp.say(t("sheet", f=r.sheet))
    else:
        print("✗ " + t("failure"), file=sys.stderr)
        for e in r.errors:
            cab = t("error_in", file=e["file"], line=e["line"]) if e.get("line") \
                else t("error_no_line")
            print("\n" + cab, file=sys.stderr)
            print("  " + e["message"], file=sys.stderr)
            if e.get("context"):
                print("  → " + e["context"], file=sys.stderr)
            if e.get("explanation"):
                print("  " + e["explanation"], file=sys.stderr)
                print(f"  {t('suggestion')}: {e['solution']}", file=sys.stderr)
        print("\n" + t("log", log=r.log), file=sys.stderr)

    if args.clean and r.ok:
        shutil.rmtree(comp.aux, ignore_errors=True)
    return 0 if r.ok else 1


if __name__ == "__main__":
    sys.exit(main())
