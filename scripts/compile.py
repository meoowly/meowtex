#!/usr/bin/env python3
"""meowTeX · LaTeX build engine.

Compiles a .tex document to PDF and makes the usual decisions for you:

  * picks the engine (pdfLaTeX, XeLaTeX or LuaLaTeX) by reading the document;
  * runs BibTeX or Biber, makeindex and makeglossaries when they are needed;
  * repeats passes until cross-references are stable;
  * when something fails, explains the error in the user's language and
    suggests a fix;
  * optionally renders PNG previews of the pages;
  * on request, PDF/A for archiving (--pdfa) and tagged PDF for screen
    readers (--tagged), through LaTeX's \\DocumentMetadata.

Usage:
  scripts/compile.py document.tex [options]

User-facing messages are available in Spanish, English and Portuguese.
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
from preferences import get as preference, saved_messages  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SHARED_TEX = ROOT / "tex"
AUX = ".meowtex-aux"

# ---------------------------------------------------------------------------
# User interface messages (es, en, pt). To add a language, add one entry
# to each dictionary.
# ---------------------------------------------------------------------------
UI = {
    "es": {
        "compiling": "Compilando {doc}",
        "engine": "Motor: {engine} ({reason})",
        "run_pass": "Pasada {n} de {engine}",
        "tool": "Ejecutando {h}",
        "ok": "PDF generado: {pdf} ({pages} págs., {passes} pasadas, {t:.1f} s)",
        "failure": "La compilación falló.",
        "error_in": "Error en {file}, línea {line}:",
        "error_no_line": "Error:",
        "suggestion": "Cómo arreglarlo",
        "warnings": "Avisos",
        "retry": "Reintentando: {reason}",
        "previews": "Vistas previas: {n} imágenes en {dir}",
        "no_pdftoppm": "No encuentro pdftoppm (poppler-utils); no genero vistas previas.",
        "missing_engine": "No encuentro '{engine}'. Instala TeX Live (por ejemplo: sudo apt install texlive-latex-extra texlive-xetex).",
        "not_found": "No existe el archivo {doc}",
        "log": "Log completo: {log}",
        "m_magic": "indicado en el documento",
        "m_forced": "elegido por ti",
        "m_package": "usa el paquete {p}",
        "m_language": "el idioma {i} necesita un motor Unicode",
        "diagram": "Diagrama {x} → PDF",
        "pdfa_xmp": "El PDF no declara PDF/A en sus metadatos (¿el documento ya tenía su propio \\DocumentMetadata?).",
        "pdfa_sources": "Fuentes sin incrustar, no válido para PDF/A: {f}.",
        "m_font": "la fuente '{f}' es una fuente del sistema",
        "m_script": "el texto contiene escritura {e}",
        "m_default": "opción por defecto",
        "r_unicode": "pdfLaTeX no admite algunos caracteres; pruebo con XeLaTeX",
        "r_aux": "los archivos auxiliares estaban dañados; los borro y empiezo de nuevo",
        "r_biber": "la caché de Biber estaba desactualizada; la limpio",
    },
    "en": {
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
    },
    "pt": {
        "compiling": "Compilando {doc}",
        "engine": "Motor: {engine} ({reason})",
        "run_pass": "Passagem {n} de {engine}",
        "tool": "Executando {h}",
        "ok": "PDF gerado: {pdf} ({pages} págs., {passes} passagens, {t:.1f} s)",
        "failure": "A compilação falhou.",
        "error_in": "Erro em {file}, linha {line}:",
        "error_no_line": "Erro:",
        "suggestion": "Como corrigir",
        "warnings": "Avisos",
        "retry": "Tentando de novo: {reason}",
        "previews": "Pré-visualizações: {n} imagens em {dir}",
        "no_pdftoppm": "pdftoppm (poppler-utils) não encontrado; sem pré-visualizações.",
        "missing_engine": "'{engine}' não encontrado. Instale o TeX Live (ex.: sudo apt install texlive-latex-extra texlive-xetex).",
        "not_found": "O arquivo {doc} não existe",
        "log": "Log completo: {log}",
        "m_magic": "indicado no documento",
        "m_forced": "escolhido por você",
        "m_package": "o documento usa {p}",
        "m_language": "o idioma {i} precisa de um motor Unicode",
        "diagram": "Diagrama {x} → PDF",
        "pdfa_xmp": "O PDF não declara PDF/A nos metadados (o documento já tinha o seu próprio \\DocumentMetadata?).",
        "pdfa_sources": "Fontes não incorporadas, inválido para PDF/A: {f}.",
        "m_font": "a fonte '{f}' é uma fonte do sistema",
        "m_script": "o texto contém escrita {e}",
        "m_default": "padrão",
        "r_unicode": "o pdfLaTeX não aceita alguns caracteres; tentando XeLaTeX",
        "r_aux": "os arquivos auxiliares estavam corrompidos; apagando e recomeçando",
        "r_biber": "o cache do Biber estava desatualizado; limpando",
    },
}

# ---------------------------------------------------------------------------
# Error catalogue: log pattern -> explanation and fix, per language.
# Named groups in the pattern can be used as {placeholders} in the texts.
# ---------------------------------------------------------------------------
ERRORS = [
    (r"Undefined control sequence",
     {"es": ("Comando desconocido{cmd}.",
             "Revisa la ortografía del comando o carga el paquete que lo define con \\usepackage."),
      "en": ("Unknown command{cmd}.",
             "Check the spelling or load the package that defines it with \\usepackage."),
      "pt": ("Comando desconhecido{cmd}.",
             "Verifique a grafia do comando ou carregue o pacote que o define com \\usepackage.")}),
    (r"Missing \$ inserted",
     {"es": ("Hay un símbolo matemático fuera de modo matemático.",
             "Rodea la expresión con $...$, o escapa el carácter si es texto: \\_ \\^{} \\&."),
      "en": ("A math symbol was used outside math mode.",
             "Wrap the expression in $...$, or escape it if it is text: \\_ \\^{} \\&."),
      "pt": ("Há um símbolo matemático fora do modo matemático.",
             "Coloque a expressão entre $...$ ou escape o caractere se for texto: \\_ \\^{} \\&.")}),
    (r"File `(?P<file>[^']+)' not found",
     {"es": ("No se encuentra el archivo «{file}».",
             "Si es un paquete, instálalo (tlmgr install {base} o el paquete texlive-* de tu sistema). Si es tuyo, revisa la ruta y el nombre."),
      "en": ("File '{file}' not found.",
             "If it is a package, install it (tlmgr install {base} or your system's texlive-* package). If it is yours, check the path and name."),
      "pt": ("Arquivo «{file}» não encontrado.",
             "Se for um pacote, instale-o (tlmgr install {base} ou o pacote texlive-* do sistema). Se for seu, verifique o caminho e o nome.")}),
    (r"Too many \}'s",
     {"es": ("Sobra una llave de cierre }.",
             "Cuenta las { y } alrededor de la línea indicada."),
      "en": ("There is an extra closing brace }.",
             "Count the { and } around the reported line."),
      "pt": ("Há uma chave de fechamento } a mais.",
             "Conte as { e } perto da linha indicada.")}),
    (r"Runaway argument|File ended while scanning|Paragraph ended before",
     {"es": ("Falta una llave de cierre } (un argumento no termina).",
             "Busca una { sin cerrar justo antes de la línea indicada."),
      "en": ("A closing brace } is missing (an argument never ends).",
             "Look for an unclosed { just before the reported line."),
      "pt": ("Falta uma chave de fechamento } (um argumento não termina).",
             "Procure uma { sem fechar logo antes da linha indicada.")}),
    (r"\\begin\{(?P<env>[^}]+)\} on input line \d+ ended by \\end\{(?P<env2>[^}]+)\}",
     {"es": ("El entorno «{env}» se cierra con \\end{{{env2}}}.",
             "Cada \\begin{{...}} necesita su \\end{{...}} con el mismo nombre y en orden."),
      "en": ("Environment '{env}' is closed by \\end{{{env2}}}.",
             "Each \\begin{{...}} needs a matching \\end{{...}}, properly nested."),
      "pt": ("O ambiente «{env}» é fechado com \\end{{{env2}}}.",
             "Cada \\begin{{...}} precisa do \\end{{...}} correspondente, na ordem certa.")}),
    (r"Environment (?P<env>\S+) undefined",
     {"es": ("El entorno «{env}» no existe.",
             "Revisa el nombre o carga el paquete que lo define."),
      "en": ("Environment '{env}' is undefined.",
             "Check the name or load the package that defines it."),
      "pt": ("O ambiente «{env}» não existe.",
             "Verifique o nome ou carregue o pacote que o define.")}),
    (r"Misplaced alignment tab character &",
     {"es": ("Hay un & fuera de una tabla o alineación.",
             "Si es texto, escríbelo como \\&."),
      "en": ("An & appears outside a table or alignment.",
             "If it is text, write it as \\&."),
      "pt": ("Há um & fora de uma tabela ou alinhamento.",
             "Se for texto, escreva \\&.")}),
    (r"Extra alignment tab has been changed to \\cr",
     {"es": ("Una fila de la tabla tiene más columnas que las declaradas.",
             "Revisa el número de & de la fila o la especificación de columnas."),
      "en": ("A table row has more cells than declared columns.",
             "Check the number of & in the row or the column specification."),
      "pt": ("Uma linha da tabela tem mais colunas do que as declaradas.",
             "Verifique o número de & na linha ou a especificação de colunas.")}),
    (r"Unicode character (?P<char>\S+) \((?P<code>U\+[0-9A-F]+)\)\s+not set up",
     {"es": ("pdfLaTeX no sabe imprimir el carácter {char} ({code}).",
             "Compila con XeLaTeX o LuaLaTeX (añade '% !TEX program = xelatex' en la primera línea) o sustituye el carácter."),
      "en": ("pdfLaTeX cannot typeset character {char} ({code}).",
             "Use XeLaTeX or LuaLaTeX (add '% !TEX program = xelatex' as the first line) or replace the character."),
      "pt": ("O pdfLaTeX não sabe imprimir o caractere {char} ({code}).",
             "Use XeLaTeX ou LuaLaTeX (adicione '% !TEX program = xelatex' na primeira linha) ou substitua o caractere.")}),
    (r"Missing (?:number|\\begin\{document\})",
     {"es": ("Hay texto o un valor incorrecto donde LaTeX esperaba otra cosa.",
             "Si es 'Missing \\begin{document}', hay texto en el preámbulo. Si es 'Missing number', revisa longitudes y contadores."),
      "en": ("LaTeX found text or a wrong value where it expected something else.",
             "For 'Missing \\begin{document}', there is text in the preamble. For 'Missing number', check lengths and counters."),
      "pt": ("Há texto ou um valor incorreto onde o LaTeX esperava outra coisa.",
             "Se for 'Missing \\begin{document}', há texto no preâmbulo. Se for 'Missing number', verifique comprimentos e contadores.")}),
    (r"Option clash for package (?P<pkg>\S+)",
     {"es": ("El paquete «{pkg}» se carga dos veces con opciones distintas.",
             "Cárgalo una sola vez o pasa las opciones antes con \\PassOptionsToPackage."),
      "en": ("Package '{pkg}' is loaded twice with different options.",
             "Load it once, or pass options earlier with \\PassOptionsToPackage."),
      "pt": ("O pacote «{pkg}» é carregado duas vezes com opções diferentes.",
             "Carregue-o uma vez ou passe as opções antes com \\PassOptionsToPackage.")}),
    (r"Unknown option '(?P<opt>[^']+)'",
     {"es": ("La opción «{opt}» no existe para este paquete.",
             "Revisa la documentación del paquete o la ortografía de la opción."),
      "en": ("Option '{opt}' does not exist for this package.",
             "Check the package documentation or the option's spelling."),
      "pt": ("A opção «{opt}» não existe para este pacote.",
             "Verifique a documentação do pacote ou a grafia da opção.")}),
    (r"Can be used only in preamble",
     {"es": ("Un comando que solo vale en el preámbulo aparece dentro del documento.",
             "Muévelo antes de \\begin{document}."),
      "en": ("A preamble-only command appears inside the document.",
             "Move it before \\begin{document}."),
      "pt": ("Um comando que só vale no preâmbulo aparece dentro do documento.",
             "Mova-o para antes de \\begin{document}.")}),
    (r"Fontspec error: \"font-not-found\"|The font \"(?P<font>[^\"]+)\" cannot be found",
     {"es": ("No se encuentra la fuente{font_txt}.",
             "Instálala en el sistema o elige otra (fc-list muestra las disponibles)."),
      "en": ("Font{font_txt} not found.",
             "Install it on the system or pick another (fc-list lists the available ones)."),
      "pt": ("Fonte{font_txt} não encontrada.",
             "Instale-a no sistema ou escolha outra (fc-list mostra as disponíveis).")}),
    (r"auto expansion is only possible with scalable fonts",
     {"es": ("Una fuente del documento es de mapa de bits y microtype no puede ajustarla.",
             "Instala fuentes escalables (paquete cm-super) o compila con XeLaTeX y una fuente OpenType."),
      "en": ("A document font is a bitmap font, so microtype cannot expand it.",
             "Install scalable fonts (cm-super package) or compile with XeLaTeX and an OpenType font."),
      "pt": ("Uma fonte do documento é bitmap e o microtype não consegue ajustá-la.",
             "Instale fontes escaláveis (pacote cm-super) ou compile com XeLaTeX e uma fonte OpenType.")}),
    (r"g__tag_struct_\d+_prop already defined|Package tagpdf Error",
     {"es": ("El etiquetado para accesibilidad (--tagged) es experimental en LaTeX y algún paquete del documento (p. ej., las cajas de tcolorbox) aún no es compatible con él en esta versión de TeX Live.",
             "Compila sin --tagged (--pdfa sí funciona) o prueba con una versión más reciente de TeX Live."),
      "en": ("Accessibility tagging (--tagged) is experimental in LaTeX and a package in the document (e.g. tcolorbox boxes) does not support it yet in this TeX Live version.",
             "Compile without --tagged (--pdfa does work) or try a newer TeX Live."),
      "pt": ("A marcação de acessibilidade (--tagged) é experimental no LaTeX e algum pacote do documento (p. ex., as caixas tcolorbox) ainda não a suporta nesta versão do TeX Live.",
             "Compile sem --tagged (--pdfa funciona) ou experimente uma versão mais recente do TeX Live.")}),
    (r"pdf_link_user:nnn|PDF/A: Push button with JavaScript",
     {"es": ("Los formularios rellenables no son compatibles con --pdfa ni --tagged en esta versión de TeX Live.",
             "Genera el formulario sin --pdfa, o la versión en papel (--define printable) con --pdfa."),
      "en": ("Fillable forms are not compatible with --pdfa or --tagged in this TeX Live version.",
             "Build the form without --pdfa, or the paper version (--define printable) with --pdfa."),
      "pt": ("Os formulários preenchíveis não são compatíveis com --pdfa nem --tagged nesta versão do TeX Live.",
             "Gere o formulário sem --pdfa, ou a versão em papel (--define printable) com --pdfa.")}),
    (r"necesita XeLaTeX o LuaLaTeX",
     {"es": ("El idioma elegido solo funciona con un motor Unicode.",
             "Añade '% !TEX program = xelatex' en la primera línea."),
      "en": ("The chosen language only works with a Unicode engine.",
             "Add '% !TEX program = xelatex' as the first line."),
      "pt": ("O idioma escolhido só funciona com um motor Unicode.",
             "Adicione '% !TEX program = xelatex' na primeira linha.")}),
]

WARNINGS = {
    "ref": {"es": "{n} referencias cruzadas sin definir ({eg}). Revisa los \\label y \\ref.",
            "en": "{n} undefined cross-references ({eg}). Check \\label and \\ref.",
            "pt": "{n} referências cruzadas indefinidas ({eg}). Verifique \\label e \\ref."},
    "citation": {"es": "{n} citas sin definir ({eg}). Revisa las claves en el .bib.",
             "en": "{n} undefined citations ({eg}). Check the keys in the .bib file.",
             "pt": "{n} citações indefinidas ({eg}). Verifique as chaves no .bib."},
    "overfull": {"es": "{n} líneas se salen del margen (la peor, {pt} pt en la línea {line}).",
                 "en": "{n} lines overflow the margin (worst: {pt} pt at line {line}).",
                 "pt": "{n} linhas ultrapassam a margem (a pior: {pt} pt na linha {line})."},
    "glyph": {"es": "La fuente no tiene {n} caracteres ({eg}). Elige una fuente que cubra esa escritura (p. ej. font={{Noto Serif}}).",
              "en": "The font lacks {n} characters ({eg}). Choose a font that covers that script (e.g. font={{Noto Serif}}).",
              "pt": "A fonte não tem {n} caracteres ({eg}). Escolha uma fonte que cubra essa escrita (ex.: font={{Noto Serif}})."},
    "hyphenation": {"es": "No hay patrones de separación silábica para: {eg}. Instala el paquete de idioma (p. ej. texlive-lang-{ex0}).",
                "en": "No hyphenation patterns for: {eg}. Install the language package (e.g. texlive-lang-{ex0}).",
                "pt": "Sem padrões de hifenização para: {eg}. Instale o pacote de idioma (ex.: texlive-lang-{ex0})."},
}

# Scripts that pdfLaTeX cannot handle without special setup.
SCRIPTS = [
    ("CJK", r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]"),
    ("árabe/arabic", r"[\u0600-\u06ff\u0750-\u077f]"),
    ("hebrea/hebrew", r"[\u0590-\u05ff]"),
    ("devanagari", r"[\u0900-\u097f]"),
    ("tailandesa/thai", r"[\u0e00-\u0e7f]"),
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


def t(lang: str, key: str, **kw) -> str:
    return UI.get(lang, UI["es"])[key].format(**kw)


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


def detect_engine(tex: Path, lang: str) -> tuple[str, str]:
    raw = tex.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^%\s*!TEX\s+(?:TS-)?program\s*=\s*(\w+)", "\n".join(raw.splitlines()[:10]),
                  re.I | re.M)
    if m:
        return m.group(1).lower(), t(lang, "m_magic")
    src = read_source(tex)
    packages = re.findall(r"\\(?:usepackage|RequirePackage)(?:\[[^\]]*\])?\{([^}]+)\}", src)
    packages = {p.strip() for group in packages for p in group.split(",")}
    for p in LUA_PACKAGES:
        if p in packages or (p == "directlua" and "\\directlua" in src):
            return "lualatex", t(lang, "m_package", p=p)
    for p in XE_PACKAGES:
        if p in packages:
            return "xelatex", t(lang, "m_package", p=p)
    # meowTeX package options: language=... and font=...
    for opts in re.findall(r"\\usepackage\[([^\]]*)\]\{meowtex[\w-]*\}", src):
        mi = re.search(r"language\s*=\s*([\w-]+)", opts)
        if mi and mi.group(1).lower() in RTL_LANGUAGES:
            return "lualatex", t(lang, "m_language", i=mi.group(1))
        if mi and mi.group(1).lower() in UNICODE_LANGUAGES:
            return "xelatex", t(lang, "m_language", i=mi.group(1))
        mf = re.search(r"font\s*=\s*\{?([^,}]+)\}?", opts)
        if mf and mf.group(1).strip() not in PDF_FONTS:
            return "xelatex", t(lang, "m_font", f=mf.group(1).strip())
    for name, pattern in SCRIPTS:
        if re.search(pattern, src):
            rtl = name.startswith(("árabe", "hebrew"))
            return ("lualatex" if rtl else "xelatex"), t(lang, "m_script", e=name)
    return "pdflatex", t(lang, "m_default")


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
    log: str = ""


# meowTeX language= codes -> BCP 47 tags for the PDF /Lang entry.
LANG_PDF = {"es": "es-ES", "en": "en-US", "en-gb": "en-GB", "en-us": "en-US", "pt": "pt-PT",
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


def check_pdfa(pdf: Path, lang: str) -> list[str]:
    """Quick PDF/A checks we can do without veraPDF: XMP claim and fonts."""
    problems = []
    data = pdf.read_bytes()
    if b"pdfaid:part" not in data and b"pdfaid:part" not in _decompressed(data):
        problems.append(t(lang, "pdfa_xmp"))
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
            problems.append(t(lang, "pdfa_sources", f=", ".join(sorted(set(unembedded))[:4])))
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


def prepare_diagrams(tex: Path, lang: str, say) -> tuple[list, list]:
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
                diagram.generate(source, pdf, "pdf", color if color in diagram.PALETTES else "blue", lang)
                done.append(str(pdf))
                say("  · " + t(lang, "diagram", x=source.name))
            except Exception as e:  # missing tool, syntax error in the source...
                warnings.append({"type": "diagram", "text": str(e)})
    return done, warnings


class Compiler:
    def __init__(self, tex: Path, args, lang: str):
        self.tex = tex
        self.dir = tex.parent
        self.name = tex.stem
        self.aux = self.dir / AUX
        # Each set of --define flags gets its own aux folder, so the student
        # and answer-key versions of an exam do not overwrite each other.
        self.define = [d.lstrip("\\") for d in (args.define or [])]
        for d in self.define:
            if not re.fullmatch(r"[A-Za-z]+", d):
                print(f"--define: '{d}' no es un nombre de macro válido (solo letras)", file=sys.stderr)
                raise SystemExit(2)
        self.metadata = document_metadata(tex, args)
        variant = sorted(self.define)
        if self.metadata:
            variant += [f"pdfa{args.pdfa}" if args.pdfa else "", "tag" if args.tagged else ""]
        variant = [v for v in variant if v]
        if variant:
            self.aux = self.aux / "-".join(variant)
        self.args = args
        self.lang = lang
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
        cmd = [engine, "-interaction=nonstopmode", "-halt-on-error", "-file-line-error",
               f"-output-directory={self.aux}"]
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
        for ext in (".aux", ".toc", ".lof", ".lot", ".bbl", ".nav"):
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

    def auxiliary_tools(self, r: Result) -> bool:
        """Run Biber/BibTeX, makeindex and makeglossaries when the document needs them."""
        base = self.name
        done = False
        if (self.aux / f"{base}.bcf").exists():
            self.say("  · " + t(self.lang, "tool", h="biber"))
            p = self.run(["biber", base], self.aux)
            if p.returncode != 0 and "cache" in p.stdout.lower():
                r.retries.append(t(self.lang, "r_biber"))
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
            done = True
        else:
            aux_txt = (self.aux / f"{base}.aux")
            if aux_txt.exists() and "\\bibdata" in aux_txt.read_text(errors="replace"):
                self.say("  · " + t(self.lang, "tool", h="bibtex"))
                p = self.run(["bibtex", base], self.aux)
                r.tools.append("bibtex")
                if p.returncode >= 2:
                    r.errors.append({"file": f"{base}.aux", "line": None,
                                      "message": "BibTeX: " + last_lines(p.stdout, "error"),
                                      "explanation": "", "solution": ""})
                    return False
                done = True
        if (self.aux / f"{base}.idx").exists() and shutil.which("makeindex"):
            self.say("  · " + t(self.lang, "tool", h="makeindex"))
            self.run(["makeindex", f"{base}.idx"], self.aux)
            r.tools.append("makeindex")
            done = True
        if (self.aux / f"{base}.glo").exists() and shutil.which("makeglossaries"):
            self.say("  · " + t(self.lang, "tool", h="makeglossaries"))
            self.run(["makeglossaries", "-d", str(self.aux), base], self.dir)
            r.tools.append("makeglossaries")
            done = True
        return done

    def compile(self, engine: str, reason: str, r: Result) -> bool:
        r.engine, r.reason = engine, reason
        self.say(t(self.lang, "engine", engine=engine, reason=reason))
        self.aux.mkdir(parents=True, exist_ok=True)
        previous = None
        aux_done = False
        for n in range(1, self.args.max_passes + 1):
            self.say("  · " + t(self.lang, "run_pass", n=n, engine=engine))
            r.passes = n
            if not self.run_pass(engine):
                return False
            if not aux_done:
                aux_done = True
                if self.auxiliary_tools(r):
                    previous = None
                    continue
                if r.errors:
                    return False
            log = self.log_text()
            current = self.fingerprint()
            asks = re.search(r"Rerun to get|Label\(s\) may have changed|Please rerun LaTeX|"
                             r"Please \(re\)run Biber|run BibTeX|Rerun LaTeX", log)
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
def parse_errors(log: str, lang: str, doc: str = "") -> list[dict]:
    errors = []
    lines = log.splitlines()
    for i, l in enumerate(lines):
        m = re.match(r"^(?P<file>[^:\s][^:]*\.(?:tex|sty|cls|bbl|aux|ldf|def)):(?P<line>\d+): (?P<msg>.*)", l)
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
                d["base"] = Path(d.get("file", "")).stem
                d["font_txt"] = f" «{d['font']}»" if d.get("font") else ""
                exp, sol = texts.get(lang, texts["es"])
                err["explanation"] = fill(exp, d)
                err["solution"] = fill(sol, d)
                break
        if not any(e["message"] == err["message"] and e["line"] == err["line"] for e in errors):
            errors.append(err)
        if len(errors) >= 3:
            break
    return errors


def parse_warnings(log: str, lang: str, threshold_pt: float) -> list[dict]:
    warnings = []
    def fmt(key, **kw):
        return fill(WARNINGS[key].get(lang, WARNINGS[key]["es"]), kw)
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
    glyphs = sorted(set(re.findall(r"Missing character: There is no (\S+) in font (?!nullfont)", log)))
    if glyphs:
        warnings.append({"type": "glyph", "text": fmt("glyph", n=len(glyphs), eg=" ".join(glyphs[:6]))})
    no_hyphenation = sorted(set(re.findall(r"No hyphenation patterns were (?:preloaded|loaded) for\s+\(babel\)\s+the language `(\w+)'", log)))
    if no_hyphenation:
        warnings.append({"type": "hyphenation", "text": fmt("hyphenation", eg=", ".join(no_hyphenation), ex0=no_hyphenation[0])})
    return warnings


def count_pages(log: str) -> int:
    m = re.search(r"Output written on .*?\((\d+) pages?", log, re.S)
    return int(m.group(1)) if m else 0


def generate_previews(pdf: Path, target: Path, dpi: int, pages: str | None, lang: str) -> list[str]:
    if not shutil.which("pdftoppm"):
        print(t(lang, "no_pdftoppm"), file=sys.stderr)
        return []
    target.mkdir(parents=True, exist_ok=True)
    for old in target.glob(f"{pdf.stem}-vista-*.png"):
        old.unlink()
    cmd = ["pdftoppm", "-png", "-r", str(dpi)]
    if pages:
        a, _, b = pages.partition("-")
        cmd += ["-f", a, "-l", b or a]
    cmd += [str(pdf), str(target / f"{pdf.stem}-vista")]
    subprocess.run(cmd, check=False)
    return sorted(str(p) for p in target.glob(f"{pdf.stem}-vista-*.png"))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def message_language(arg: str | None) -> str:
    cand = arg or os.environ.get("MEOW_LANG") or saved_messages() or os.environ.get("LANG", "es")[:2]
    return cand if cand in UI else ("en" if cand not in ("es", "pt", "gl", "ca") else "es")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="compile.py",
        description="Compila un documento LaTeX a PDF con detección automática de motor, "
                    "bibliografía y pasadas, y explica los errores.")
    ap.add_argument("document", help="archivo .tex principal")
    ap.add_argument("--engine", choices=["auto", "pdflatex", "xelatex", "lualatex"], default=None)
    ap.add_argument("--output", help="carpeta para el PDF (por defecto, la del .tex)")
    ap.add_argument("--name", help="nombre del PDF sin extensión (por defecto, el del .tex)")
    ap.add_argument("--preview", action="store_true", help="genera imágenes PNG de las páginas")
    ap.add_argument("--preview-dpi", type=int, default=110)
    ap.add_argument("--preview-pages", help="rango de páginas para las vistas, p. ej. 1-3")
    ap.add_argument("--define", action="append", metavar="MACRO",
                    help="define una macro vacía antes de compilar (p. ej. solutions); repetible")
    ap.add_argument("--pdfa", nargs="?", const="2b", choices=["1b", "2b", "2u", "3b", "3u"],
                    help="PDF/A para archivo (por defecto 2b)")
    ap.add_argument("--tagged", action="store_true",
                    help="PDF etiquetado (accesible, lectores de pantalla); experimental")
    ap.add_argument("--max-passes", type=int, default=5)
    ap.add_argument("--threshold-overfull", type=float, default=2.0,
                    help="ignora desbordes menores que estos puntos (por defecto 2)")
    ap.add_argument("--clean", action="store_true", help="borra la carpeta auxiliar al terminar")
    ap.add_argument("--messages", choices=sorted(UI), help="idioma de los mensajes (es, en, pt)")
    ap.add_argument("--json", action="store_true", help="imprime el resultado en JSON (para agentes)")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    lang = message_language(args.messages)

    tex = Path(args.document).resolve()
    if tex.is_dir():
        tex = tex / "main.tex"
    if args.engine is None:  # saved preference (scripts/preferences.py), else automatic
        args.engine = preference("engine", start=tex.parent, only_saved=True) or "auto"
    if not tex.exists():
        print(t(lang, "not_found", doc=args.document), file=sys.stderr)
        return 2

    start = time.time()
    r = Result()
    comp = Compiler(tex, args, lang)
    try:
        shown = tex.relative_to(Path.cwd())
    except ValueError:
        shown = tex
    comp.say("=" * 3 + " " + t(lang, "compiling", doc=shown) + " " + "=" * 3)

    if args.engine == "auto":
        engine, reason = detect_engine(tex, lang)
    else:
        engine, reason = args.engine, t(lang, "m_forced")
    if not shutil.which(engine):
        print(t(lang, "missing_engine", engine=engine), file=sys.stderr)
        return 2

    r.diagrams, diagram_warnings = prepare_diagrams(tex, lang, comp.say)
    ok = comp.compile(engine, reason, r)
    log = comp.log_text()

    # Automatic recovery (never modifies the user's files)
    if not ok and not r.errors:
        if re.search(r"File ended while scanning use of .*\.aux|"
                     r"\.aux:\d+:|Extra \}, or forgotten \\endgroup.*\.aux", log):
            r.retries.append(t(lang, "r_aux"))
            comp.say(t(lang, "retry", reason=t(lang, "r_aux")))
            shutil.rmtree(comp.aux, ignore_errors=True)
            r.tools.clear()
            ok = comp.compile(engine, reason, r)
            log = comp.log_text()
        elif engine == "pdflatex" and args.engine == "auto" and \
                re.search(r"Unicode character .* not set up for use with LaTeX", log) and shutil.which("xelatex"):
            r.retries.append(t(lang, "r_unicode"))
            comp.say(t(lang, "retry", reason=t(lang, "r_unicode")))
            shutil.rmtree(comp.aux, ignore_errors=True)
            r.tools.clear()
            ok = comp.compile("xelatex", t(lang, "r_unicode"), r)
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
        r.warnings = diagram_warnings + parse_warnings(log, lang, args.threshold_overfull)
        if args.pdfa:
            r.pdfa = args.pdfa
            r.warnings += [{"type": "pdfa", "text": x} for x in check_pdfa(pdf, lang)]
        if args.tagged:
            r.tagged = True
        if args.preview:
            r.previews = generate_previews(pdf, target / "previews", args.preview_dpi, args.preview_pages, lang)
    else:
        r.errors = r.errors or parse_errors(log, lang, tex.name)
        r.warnings = diagram_warnings

    # Report
    if args.json:
        print(json.dumps(r.__dict__, ensure_ascii=False, indent=2))
    elif r.ok:
        comp.say("✓ " + t(lang, "ok", pdf=r.pdf, pages=r.pages, passes=r.passes, t=r.seconds))
        if r.warnings:
            comp.say(t(lang, "warnings") + ":")
            for a in r.warnings:
                comp.say("  ! " + a["text"])
        if r.previews:
            comp.say(t(lang, "previews", n=len(r.previews), dir=Path(r.previews[0]).parent))
    else:
        print("✗ " + t(lang, "failure"), file=sys.stderr)
        for e in r.errors:
            cab = t(lang, "error_in", file=e["file"], line=e["line"]) if e.get("line") \
                else t(lang, "error_no_line")
            print("\n" + cab, file=sys.stderr)
            print("  " + e["message"], file=sys.stderr)
            if e.get("context"):
                print("  → " + e["context"], file=sys.stderr)
            if e.get("explanation"):
                print("  " + e["explanation"], file=sys.stderr)
                print(f"  {t(lang, 'suggestion')}: {e['solution']}", file=sys.stderr)
        print("\n" + t(lang, "log", log=r.log), file=sys.stderr)

    if args.clean and r.ok:
        shutil.rmtree(comp.aux, ignore_errors=True)
    return 0 if r.ok else 1


if __name__ == "__main__":
    sys.exit(main())
