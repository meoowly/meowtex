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
    readers (--etiquetado), through LaTeX's \\DocumentMetadata.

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

RAIZ = Path(__file__).resolve().parent.parent
TEX_COMPARTIDO = RAIZ / "tex"
AUX = ".meowtex-aux"

# ---------------------------------------------------------------------------
# User interface messages (es, en, pt). To add a language, add one entry
# to each dictionary.
# ---------------------------------------------------------------------------
UI = {
    "es": {
        "compilando": "Compilando {doc}",
        "motor": "Motor: {motor} ({motivo})",
        "pasada": "Pasada {n} de {motor}",
        "herramienta": "Ejecutando {h}",
        "ok": "PDF generado: {pdf} ({paginas} págs., {pasadas} pasadas, {t:.1f} s)",
        "fallo": "La compilación falló.",
        "error_en": "Error en {archivo}, línea {linea}:",
        "error_sin_linea": "Error:",
        "sugerencia": "Cómo arreglarlo",
        "avisos": "Avisos",
        "reintento": "Reintentando: {motivo}",
        "vistas": "Vistas previas: {n} imágenes en {dir}",
        "sin_pdftoppm": "No encuentro pdftoppm (poppler-utils); no genero vistas previas.",
        "falta_motor": "No encuentro '{motor}'. Instala TeX Live (por ejemplo: sudo apt install texlive-latex-extra texlive-xetex).",
        "no_existe": "No existe el archivo {doc}",
        "log": "Log completo: {log}",
        "m_magico": "indicado en el documento",
        "m_forzado": "elegido por ti",
        "m_paquete": "usa el paquete {p}",
        "m_idioma": "el idioma {i} necesita un motor Unicode",
        "diagrama": "Diagrama {x} → PDF",
        "pdfa_xmp": "El PDF no declara PDF/A en sus metadatos (¿el documento ya tenía su propio \\DocumentMetadata?).",
        "pdfa_fuentes": "Fuentes sin incrustar, no válido para PDF/A: {f}.",
        "m_fuente": "la fuente '{f}' es una fuente del sistema",
        "m_escritura": "el texto contiene escritura {e}",
        "m_defecto": "opción por defecto",
        "r_unicode": "pdfLaTeX no admite algunos caracteres; pruebo con XeLaTeX",
        "r_aux": "los archivos auxiliares estaban dañados; los borro y empiezo de nuevo",
        "r_biber": "la caché de Biber estaba desactualizada; la limpio",
    },
    "en": {
        "compilando": "Compiling {doc}",
        "motor": "Engine: {motor} ({motivo})",
        "pasada": "{motor} pass {n}",
        "herramienta": "Running {h}",
        "ok": "PDF written: {pdf} ({paginas} pages, {pasadas} passes, {t:.1f} s)",
        "fallo": "Compilation failed.",
        "error_en": "Error in {archivo}, line {linea}:",
        "error_sin_linea": "Error:",
        "sugerencia": "How to fix it",
        "avisos": "Warnings",
        "reintento": "Retrying: {motivo}",
        "vistas": "Previews: {n} images in {dir}",
        "sin_pdftoppm": "pdftoppm (poppler-utils) not found; skipping previews.",
        "falta_motor": "'{motor}' not found. Install TeX Live (e.g. sudo apt install texlive-latex-extra texlive-xetex).",
        "no_existe": "File {doc} does not exist",
        "log": "Full log: {log}",
        "m_magico": "requested in the document",
        "m_forzado": "chosen by you",
        "m_paquete": "the document uses {p}",
        "m_idioma": "language {i} needs a Unicode engine",
        "diagrama": "Diagram {x} → PDF",
        "pdfa_xmp": "The PDF does not declare PDF/A in its metadata (did the document already have its own \\DocumentMetadata?).",
        "pdfa_fuentes": "Fonts not embedded, not valid for PDF/A: {f}.",
        "m_fuente": "font '{f}' is a system font",
        "m_escritura": "the text contains {e} script",
        "m_defecto": "default",
        "r_unicode": "pdfLaTeX cannot handle some characters; trying XeLaTeX",
        "r_aux": "auxiliary files were corrupted; deleting them and starting over",
        "r_biber": "Biber's cache was stale; clearing it",
    },
    "pt": {
        "compilando": "Compilando {doc}",
        "motor": "Motor: {motor} ({motivo})",
        "pasada": "Passagem {n} de {motor}",
        "herramienta": "Executando {h}",
        "ok": "PDF gerado: {pdf} ({paginas} págs., {pasadas} passagens, {t:.1f} s)",
        "fallo": "A compilação falhou.",
        "error_en": "Erro em {archivo}, linha {linea}:",
        "error_sin_linea": "Erro:",
        "sugerencia": "Como corrigir",
        "avisos": "Avisos",
        "reintento": "Tentando de novo: {motivo}",
        "vistas": "Pré-visualizações: {n} imagens em {dir}",
        "sin_pdftoppm": "pdftoppm (poppler-utils) não encontrado; sem pré-visualizações.",
        "falta_motor": "'{motor}' não encontrado. Instale o TeX Live (ex.: sudo apt install texlive-latex-extra texlive-xetex).",
        "no_existe": "O arquivo {doc} não existe",
        "log": "Log completo: {log}",
        "m_magico": "indicado no documento",
        "m_forzado": "escolhido por você",
        "m_paquete": "o documento usa {p}",
        "m_idioma": "o idioma {i} precisa de um motor Unicode",
        "diagrama": "Diagrama {x} → PDF",
        "pdfa_xmp": "O PDF não declara PDF/A nos metadados (o documento já tinha o seu próprio \\DocumentMetadata?).",
        "pdfa_fuentes": "Fontes não incorporadas, inválido para PDF/A: {f}.",
        "m_fuente": "a fonte '{f}' é uma fonte do sistema",
        "m_escritura": "o texto contém escrita {e}",
        "m_defecto": "padrão",
        "r_unicode": "o pdfLaTeX não aceita alguns caracteres; tentando XeLaTeX",
        "r_aux": "os arquivos auxiliares estavam corrompidos; apagando e recomeçando",
        "r_biber": "o cache do Biber estava desatualizado; limpando",
    },
}

# ---------------------------------------------------------------------------
# Error catalogue: log pattern -> explanation and fix, per language.
# Named groups in the pattern can be used as {placeholders} in the texts.
# ---------------------------------------------------------------------------
ERRORES = [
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
     {"es": ("El etiquetado para accesibilidad (--etiquetado) es experimental en LaTeX y algún paquete del documento (p. ej., las cajas de tcolorbox) aún no es compatible con él en esta versión de TeX Live.",
             "Compila sin --etiquetado (--pdfa sí funciona) o prueba con una versión más reciente de TeX Live."),
      "en": ("Accessibility tagging (--etiquetado) is experimental in LaTeX and a package in the document (e.g. tcolorbox boxes) does not support it yet in this TeX Live version.",
             "Compile without --etiquetado (--pdfa does work) or try a newer TeX Live."),
      "pt": ("A marcação de acessibilidade (--etiquetado) é experimental no LaTeX e algum pacote do documento (p. ex., as caixas tcolorbox) ainda não a suporta nesta versão do TeX Live.",
             "Compile sem --etiquetado (--pdfa funciona) ou experimente uma versão mais recente do TeX Live.")}),
    (r"pdf_link_user:nnn|PDF/A: Push button with JavaScript",
     {"es": ("Los formularios rellenables no son compatibles con --pdfa ni --etiquetado en esta versión de TeX Live.",
             "Genera el formulario sin --pdfa, o la versión en papel (--definir imprimir) con --pdfa."),
      "en": ("Fillable forms are not compatible with --pdfa or --etiquetado in this TeX Live version.",
             "Build the form without --pdfa, or the paper version (--definir imprimir) with --pdfa."),
      "pt": ("Os formulários preenchíveis não são compatíveis com --pdfa nem --etiquetado nesta versão do TeX Live.",
             "Gere o formulário sem --pdfa, ou a versão em papel (--definir imprimir) com --pdfa.")}),
    (r"necesita XeLaTeX o LuaLaTeX",
     {"es": ("El idioma elegido solo funciona con un motor Unicode.",
             "Añade '% !TEX program = xelatex' en la primera línea."),
      "en": ("The chosen language only works with a Unicode engine.",
             "Add '% !TEX program = xelatex' as the first line."),
      "pt": ("O idioma escolhido só funciona com um motor Unicode.",
             "Adicione '% !TEX program = xelatex' na primeira linha.")}),
]

AVISOS = {
    "ref": {"es": "{n} referencias cruzadas sin definir ({ej}). Revisa los \\label y \\ref.",
            "en": "{n} undefined cross-references ({ej}). Check \\label and \\ref.",
            "pt": "{n} referências cruzadas indefinidas ({ej}). Verifique \\label e \\ref."},
    "cita": {"es": "{n} citas sin definir ({ej}). Revisa las claves en el .bib.",
             "en": "{n} undefined citations ({ej}). Check the keys in the .bib file.",
             "pt": "{n} citações indefinidas ({ej}). Verifique as chaves no .bib."},
    "overfull": {"es": "{n} líneas se salen del margen (la peor, {pt} pt en la línea {linea}).",
                 "en": "{n} lines overflow the margin (worst: {pt} pt at line {linea}).",
                 "pt": "{n} linhas ultrapassam a margem (a pior: {pt} pt na linha {linea})."},
    "glifo": {"es": "La fuente no tiene {n} caracteres ({ej}). Elige una fuente que cubra esa escritura (p. ej. fuente={{Noto Serif}}).",
              "en": "The font lacks {n} characters ({ej}). Choose a font that covers that script (e.g. fuente={{Noto Serif}}).",
              "pt": "A fonte não tem {n} caracteres ({ej}). Escolha uma fonte que cubra essa escrita (ex.: fuente={{Noto Serif}})."},
    "guiones": {"es": "No hay patrones de separación silábica para: {ej}. Instala el paquete de idioma (p. ej. texlive-lang-{ej0}).",
                "en": "No hyphenation patterns for: {ej}. Install the language package (e.g. texlive-lang-{ej0}).",
                "pt": "Sem padrões de hifenização para: {ej}. Instale o pacote de idioma (ex.: texlive-lang-{ej0})."},
}

# Scripts that pdfLaTeX cannot handle without special setup.
ESCRITURAS = [
    ("CJK", r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]"),
    ("árabe/arabic", r"[\u0600-\u06ff\u0750-\u077f]"),
    ("hebrea/hebrew", r"[\u0590-\u05ff]"),
    ("devanagari", r"[\u0900-\u097f]"),
    ("tailandesa/thai", r"[\u0e00-\u0e7f]"),
]
PAQ_XE = ["fontspec", "unicode-math", "polyglossia", "xeCJK", "ctex", "xltxtra", "bidi", "fontawesome5"]
PAQ_LUA = ["luacode", "luatexja", "lua-ul", "luaotfload", "lua-visual-debug", "directlua"]
IDIOMAS_UNICODE = {"ar", "he", "fa", "hi", "th", "zh", "ja", "ko", "arabic", "hebrew",
                   "persian", "hindi", "thai", "chinese", "japanese", "korean"}
IDIOMAS_RTL = {"ar", "he", "fa", "arabic", "hebrew", "persian", "urdu"}
FUENTES_PDF = {"pagella", "termes", "lmodern", "heros"}


def rellenar(texto: str, datos: dict) -> str:
    """Replace {key} placeholders without touching other braces (common in LaTeX)."""
    texto = re.sub(r"\{(\w+)\}", lambda m: str(datos.get(m.group(1), m.group(0))), texto)
    return texto.replace("{{", "{").replace("}}", "}")


def t(lang: str, clave: str, **kw) -> str:
    return UI.get(lang, UI["es"])[clave].format(**kw)


# ---------------------------------------------------------------------------
# Reading the document
# ---------------------------------------------------------------------------
def leer_fuente(tex: Path, vistos: set | None = None) -> str:
    """Return the document source without comments, with \\input/\\include inlined."""
    vistos = vistos or set()
    if tex in vistos or not tex.exists():
        return ""
    vistos.add(tex)
    texto = tex.read_text(encoding="utf-8", errors="replace")
    limpio = "\n".join(re.sub(r"(?<!\\)%.*", "", l) for l in texto.splitlines())
    def incluir(m):
        nombre = m.group(1).strip()
        p = (tex.parent / nombre)
        if p.suffix != ".tex":
            p = p.with_suffix(".tex")
        return leer_fuente(p, vistos)
    return re.sub(r"\\(?:input|include|subfile)\{([^}]+)\}", incluir, limpio)


def detectar_motor(tex: Path, lang: str) -> tuple[str, str]:
    crudo = tex.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^%\s*!TEX\s+(?:TS-)?program\s*=\s*(\w+)", "\n".join(crudo.splitlines()[:10]),
                  re.I | re.M)
    if m:
        return m.group(1).lower(), t(lang, "m_magico")
    src = leer_fuente(tex)
    paquetes = re.findall(r"\\(?:usepackage|RequirePackage)(?:\[[^\]]*\])?\{([^}]+)\}", src)
    paquetes = {p.strip() for grupo in paquetes for p in grupo.split(",")}
    for p in PAQ_LUA:
        if p in paquetes or (p == "directlua" and "\\directlua" in src):
            return "lualatex", t(lang, "m_paquete", p=p)
    for p in PAQ_XE:
        if p in paquetes:
            return "xelatex", t(lang, "m_paquete", p=p)
    # meowTeX package options: idioma=... and fuente=...
    for opts in re.findall(r"\\usepackage\[([^\]]*)\]\{meowtex[\w-]*\}", src):
        mi = re.search(r"idioma\s*=\s*([\w-]+)", opts)
        if mi and mi.group(1).lower() in IDIOMAS_RTL:
            return "lualatex", t(lang, "m_idioma", i=mi.group(1))
        if mi and mi.group(1).lower() in IDIOMAS_UNICODE:
            return "xelatex", t(lang, "m_idioma", i=mi.group(1))
        mf = re.search(r"fuente\s*=\s*\{?([^,}]+)\}?", opts)
        if mf and mf.group(1).strip() not in FUENTES_PDF:
            return "xelatex", t(lang, "m_fuente", f=mf.group(1).strip())
    for nombre, patron in ESCRITURAS:
        if re.search(patron, src):
            rtl = nombre.startswith(("árabe", "hebrea"))
            return ("lualatex" if rtl else "xelatex"), t(lang, "m_escritura", e=nombre)
    return "pdflatex", t(lang, "m_defecto")


# ---------------------------------------------------------------------------
# Running the tools
# ---------------------------------------------------------------------------
@dataclass
class Resultado:
    ok: bool = False
    pdf: str = ""
    motor: str = ""
    motivo: str = ""
    pasadas: int = 0
    herramientas: list = field(default_factory=list)
    paginas: int = 0
    segundos: float = 0.0
    errores: list = field(default_factory=list)
    avisos: list = field(default_factory=list)
    reintentos: list = field(default_factory=list)
    vistas: list = field(default_factory=list)
    pdfa: str = ""
    diagramas: list = field(default_factory=list)
    etiquetado: bool = False
    log: str = ""


# meowTeX idioma= codes -> BCP 47 tags for the PDF /Lang entry.
LANG_PDF = {"es": "es-ES", "en": "en-US", "en-gb": "en-GB", "en-us": "en-US", "pt": "pt-PT",
            "pt-br": "pt-BR", "fr": "fr-FR", "de": "de-DE", "it": "it-IT", "ca": "ca-ES",
            "gl": "gl-ES", "eu": "eu-ES", "nl": "nl-NL", "ru": "ru-RU", "ar": "ar", "he": "he",
            "zh": "zh-CN", "ja": "ja-JP", "ko": "ko-KR", "pl": "pl-PL", "el": "el-GR"}


def documento_metadatos(tex: Path, args) -> str:
    """\\DocumentMetadata{...} for --pdfa / --etiquetado ("" when not asked).

    Uses LaTeX's PDF management (TeX Live 2022+). A document that already
    starts with \\DocumentMetadata keeps its own settings.
    """
    if not (getattr(args, "pdfa", None) or getattr(args, "etiquetado", False)):
        return ""
    try:
        fuente = tex.read_text(encoding="utf-8", errors="replace")
    except OSError:
        fuente = ""
    if re.search(r"^[^%\n]*\\DocumentMetadata", fuente, re.M):
        return ""
    claves = []
    if args.etiquetado:
        # phase-III: tagging of paragraphs, sections, lists, tables, figures
        # and maths in TeX Live 2023-2025.
        claves.append("testphase=phase-III")
    if args.pdfa:
        claves.append(f"pdfstandard=a-{args.pdfa}")
    m = re.search(r"\\usepackage\s*\[([^\]]*)\]\s*\{meowtex[\w-]*\}", fuente)
    mi = re.search(r"idioma\s*=\s*([\w-]+)", m.group(1)) if m else None
    if mi and mi.group(1).lower() in LANG_PDF:
        claves.append(f"lang={LANG_PDF[mi.group(1).lower()]}")
    return "\\DocumentMetadata{" + ", ".join(claves) + "}"


def revisar_pdfa(pdf: Path, lang: str) -> list[str]:
    """Quick PDF/A checks we can do without veraPDF: XMP claim and fonts."""
    problemas = []
    datos = pdf.read_bytes()
    if b"pdfaid:part" not in datos and b"pdfaid:part" not in _sin_comprimir(datos):
        problemas.append(t(lang, "pdfa_xmp"))
    if shutil.which("pdffonts"):
        p = subprocess.run(["pdffonts", str(pdf)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           text=True, errors="replace")
        sin = []
        for linea in p.stdout.splitlines()[2:]:
            partes = linea.split()
            # columns: name type [encoding] emb sub uni object ID
            if len(partes) >= 7 and partes[-5] == "no":
                sin.append(partes[0])
        if sin:
            problemas.append(t(lang, "pdfa_fuentes", f=", ".join(sorted(set(sin))[:4])))
    return problemas


def _sin_comprimir(datos: bytes) -> bytes:
    import zlib
    partes = []
    for m in re.finditer(rb"stream\r?\n", datos):
        try:
            partes.append(zlib.decompress(datos[m.end():datos.find(b"endstream", m.end())]))
        except zlib.error:
            pass
    return b"".join(partes)


def fuentes_documento(tex: Path, limite: int = 50) -> list[Path]:
    """The document and the files it \\input's or \\include's (recursively)."""
    vistos, pendientes = [], [tex]
    while pendientes and len(vistos) < limite:
        f = pendientes.pop(0)
        if f in vistos or not f.is_file():
            continue
        vistos.append(f)
        texto = sin_comentarios(f.read_text(encoding="utf-8", errors="replace"))
        for m in re.finditer(r"\\(?:input|include|subfile)\s*\{([^}]+)\}", texto):
            nombre = m.group(1).strip()
            candidato = (tex.parent / nombre)
            if candidato.suffix != ".tex":
                candidato = candidato.with_name(candidato.name + ".tex")
            pendientes.append(candidato)
    return vistos


def sin_comentarios(texto: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*", "", linea) for linea in texto.splitlines())


def preparar_diagramas(tex: Path, lang: str, decir) -> tuple[list, list]:
    """Build the PDFs of \\diagramaexterno{x.mmd|x.dot|x.puml} that are missing or older
    than their source, with scripts/diagram.py. Returns (built, warnings)."""
    hechos, avisos = [], []
    vistos = set()
    color = "azul"
    for f in fuentes_documento(tex):
        texto = sin_comentarios(f.read_text(encoding="utf-8", errors="replace"))
        mc = re.search(r"\\usepackage\s*\[[^\]]*color\s*=\s*(\w+)[^\]]*\]\s*\{meowtex[\w-]*\}", texto)
        if mc:
            color = mc.group(1)
        for m in re.finditer(r"\\diagramaexterno\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}", texto):
            fuente = (tex.parent / m.group(1).strip()).resolve()
            if fuente in vistos:
                continue
            vistos.add(fuente)
            pdf = fuente.with_suffix(".pdf")
            if pdf.exists() and fuente.exists() and pdf.stat().st_mtime >= fuente.stat().st_mtime:
                continue
            try:
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                import diagram  # scripts/diagram.py
                diagram.generar(fuente, pdf, "pdf", color if color in diagram.PALETAS else "azul", lang)
                hechos.append(str(pdf))
                decir("  · " + t(lang, "diagrama", x=fuente.name))
            except Exception as e:  # missing tool, syntax error in the source...
                avisos.append({"tipo": "diagrama", "texto": str(e)})
    return hechos, avisos


class Compilador:
    def __init__(self, tex: Path, args, lang: str):
        self.tex = tex
        self.dir = tex.parent
        self.nombre = tex.stem
        self.aux = self.dir / AUX
        # Each set of --definir flags gets its own aux folder, so the student
        # and answer-key versions of an exam do not overwrite each other.
        self.definir = [d.lstrip("\\") for d in (args.definir or [])]
        for d in self.definir:
            if not re.fullmatch(r"[A-Za-z]+", d):
                print(f"--definir: '{d}' no es un nombre de macro válido (solo letras)", file=sys.stderr)
                raise SystemExit(2)
        self.metadatos = documento_metadatos(tex, args)
        variante = sorted(self.definir)
        if self.metadatos:
            variante += [f"pdfa{args.pdfa}" if args.pdfa else "", "tag" if args.etiquetado else ""]
        variante = [v for v in variante if v]
        if variante:
            self.aux = self.aux / "-".join(variante)
        self.args = args
        self.lang = lang
        self.env = os.environ.copy()
        sep = os.pathsep
        # The trailing empty entry keeps TeX's default search paths.
        self.env["TEXINPUTS"] = sep.join([str(self.dir), f"{TEX_COMPARTIDO}//",
                                           self.env.get("TEXINPUTS", "")]) + sep
        self.env["BIBINPUTS"] = sep.join([str(self.dir), self.env.get("BIBINPUTS", "")]) + sep
        # Biber and BibTeX find .bib files through kpathsea (BIBINPUTS);
        # max_print_line stops TeX from wrapping log lines.
        self.env["max_print_line"] = "10000"
        self.env["BSTINPUTS"] = sep.join([str(self.dir), self.env.get("BSTINPUTS", "")]) + sep

    def decir(self, msg: str):
        if not self.args.silencioso and not self.args.json:
            print(msg, flush=True)

    def correr(self, cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
        return subprocess.run(cmd, cwd=cwd, env=self.env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, errors="replace")

    def pasada(self, motor: str) -> bool:
        cmd = [motor, "-interaction=nonstopmode", "-halt-on-error", "-file-line-error",
               f"-output-directory={self.aux}"]
        if self.definir or self.metadatos:
            # Code run before the document is read: \DocumentMetadata (PDF/A,
            # tagging) must come before \documentclass, and --definir macros
            # (\def\soluciones{}) before the preamble tests them.
            defs = self.metadatos
            if self.definir:
                defs += "".join(f"\\def\\{d}{{}}" for d in self.definir)
                # meowtex-dynamic turns the listed names into switches.
                defs += "\\def\\mtxdefinidos{" + ",".join(self.definir) + "}"
            cmd += [f"-jobname={self.nombre}", f"{defs}\\input{{{self.tex.name}}}"]
        else:
            cmd.append(self.tex.name)
        return self.correr(cmd, self.dir).returncode == 0

    def huella(self) -> str:
        h = hashlib.sha1()
        for ext in (".aux", ".toc", ".lof", ".lot", ".bbl", ".nav"):
            f = self.aux / f"{self.nombre}{ext}"
            if f.exists():
                h.update(f.read_bytes())
        return h.hexdigest()

    def tiene_referencias(self) -> bool:
        f = self.aux / f"{self.nombre}.aux"
        txt = f.read_text(errors="replace") if f.exists() else ""
        return bool(re.search(r"\\newlabel|\\@writefile|\\bibcite|\\abx@aux", txt))

    def log_texto(self) -> str:
        f = self.aux / f"{self.nombre}.log"
        return f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""

    def herramientas_auxiliares(self, r: Resultado) -> bool:
        """Run Biber/BibTeX, makeindex and makeglossaries when the document needs them."""
        base = self.nombre
        hecho = False
        if (self.aux / f"{base}.bcf").exists():
            self.decir("  · " + t(self.lang, "herramienta", h="biber"))
            p = self.correr(["biber", base], self.aux)
            if p.returncode != 0 and "cache" in p.stdout.lower():
                r.reintentos.append(t(self.lang, "r_biber"))
                cache = self.correr(["biber", "--cache"], self.dir).stdout.strip()
                if cache and Path(cache).exists():
                    shutil.rmtree(cache, ignore_errors=True)
                p = self.correr(["biber", base], self.aux)
            r.herramientas.append("biber")
            if p.returncode != 0:
                r.errores.append({"archivo": f"{base}.bcf", "linea": None,
                                  "mensaje": "Biber: " + ultimas_lineas(p.stdout, "ERROR"),
                                  "explicacion": "", "solucion": ""})
                return False
            hecho = True
        else:
            aux_txt = (self.aux / f"{base}.aux")
            if aux_txt.exists() and "\\bibdata" in aux_txt.read_text(errors="replace"):
                self.decir("  · " + t(self.lang, "herramienta", h="bibtex"))
                p = self.correr(["bibtex", base], self.aux)
                r.herramientas.append("bibtex")
                if p.returncode >= 2:
                    r.errores.append({"archivo": f"{base}.aux", "linea": None,
                                      "mensaje": "BibTeX: " + ultimas_lineas(p.stdout, "error"),
                                      "explicacion": "", "solucion": ""})
                    return False
                hecho = True
        if (self.aux / f"{base}.idx").exists() and shutil.which("makeindex"):
            self.decir("  · " + t(self.lang, "herramienta", h="makeindex"))
            self.correr(["makeindex", f"{base}.idx"], self.aux)
            r.herramientas.append("makeindex")
            hecho = True
        if (self.aux / f"{base}.glo").exists() and shutil.which("makeglossaries"):
            self.decir("  · " + t(self.lang, "herramienta", h="makeglossaries"))
            self.correr(["makeglossaries", "-d", str(self.aux), base], self.dir)
            r.herramientas.append("makeglossaries")
            hecho = True
        return hecho

    def compilar(self, motor: str, motivo: str, r: Resultado) -> bool:
        r.motor, r.motivo = motor, motivo
        self.decir(t(self.lang, "motor", motor=motor, motivo=motivo))
        self.aux.mkdir(parents=True, exist_ok=True)
        anterior = None
        aux_hecho = False
        for n in range(1, self.args.max_pasadas + 1):
            self.decir("  · " + t(self.lang, "pasada", n=n, motor=motor))
            r.pasadas = n
            if not self.pasada(motor):
                return False
            if not aux_hecho:
                aux_hecho = True
                if self.herramientas_auxiliares(r):
                    anterior = None
                    continue
                if r.errores:
                    return False
            log = self.log_texto()
            actual = self.huella()
            pide = re.search(r"Rerun to get|Label\(s\) may have changed|Please rerun LaTeX|"
                             r"Please \(re\)run Biber|run BibTeX|Rerun LaTeX", log)
            if not pide and actual == anterior:
                break
            if n == 1 and not pide and not self.tiene_referencias():
                break  # nothing left for a second pass to resolve
            anterior = actual
        return True


def ultimas_lineas(texto: str, clave: str) -> str:
    lineas = [l for l in texto.splitlines() if clave.lower() in l.lower()]
    return (lineas[-1] if lineas else (texto.strip().splitlines() or [""])[-1]).strip()


# ---------------------------------------------------------------------------
# Log analysis
# ---------------------------------------------------------------------------
def analizar_errores(log: str, lang: str, doc: str = "") -> list[dict]:
    errores = []
    lineas = log.splitlines()
    for i, l in enumerate(lineas):
        m = re.match(r"^(?P<archivo>[^:\s][^:]*\.(?:tex|sty|cls|bbl|aux|ldf|def)):(?P<linea>\d+): (?P<msg>.*)", l)
        m2 = None if m else re.match(r"^! (?P<msg>.*)", l)
        if not (m or m2):
            continue
        g = (m or m2).groupdict()
        msg = g["msg"]
        if re.match(r"(==> Fatal error|Emergency stop|Interruption|  ==>)", msg.strip()):
            continue
        # Messages that continue over several lines
        for extra in lineas[i + 1:i + 4]:
            if extra.strip() and not extra.startswith(("l.", "!", "See ", "Type ")):
                msg += " " + extra.strip()
            else:
                break
        contexto = ""
        for extra in lineas[i + 1:i + 12]:
            mm = re.match(r"^l\.(\d+) (.*)", extra)
            if mm:
                contexto = mm.group(2).strip()
                if not g.get("linea"):
                    g["linea"] = mm.group(1)
                break
        err = {"archivo": Path(g.get("archivo") or "").name or doc,
               "linea": int(g["linea"]) if g.get("linea") else None,
               "mensaje": msg.strip(), "contexto": contexto,
               "explicacion": "", "solucion": ""}
        texto_busqueda = msg + " " + " ".join(lineas[i:i + 6])
        for patron, textos in ERRORES:
            mp = re.search(patron, texto_busqueda)
            if mp:
                d = {k: (v or "") for k, v in mp.groupdict().items()}
                cmd = re.search(r"(\\[A-Za-z@]+)\s*$", contexto)
                d["cmd"] = f" {cmd.group(1)}" if cmd else ""
                d["base"] = Path(d.get("file", "")).stem
                d["font_txt"] = f" «{d['font']}»" if d.get("font") else ""
                exp, sol = textos.get(lang, textos["es"])
                err["explicacion"] = rellenar(exp, d)
                err["solucion"] = rellenar(sol, d)
                break
        if not any(e["mensaje"] == err["mensaje"] and e["linea"] == err["linea"] for e in errores):
            errores.append(err)
        if len(errores) >= 3:
            break
    return errores


def analizar_avisos(log: str, lang: str, umbral_pt: float) -> list[dict]:
    avisos = []
    def fmt(clave, **kw):
        return rellenar(AVISOS[clave].get(lang, AVISOS[clave]["es"]), kw)
    refs = sorted(set(re.findall(r"Reference `([^']+)' on page \d+ undefined", log)))
    if refs:
        avisos.append({"tipo": "ref", "texto": fmt("ref", n=len(refs), ej=", ".join(refs[:4]))})
    citas = sorted(set(re.findall(r"Citation [`']([^']+)' (?:on page \d+ )?undefined", log)))
    if citas:
        avisos.append({"tipo": "cita", "texto": fmt("cita", n=len(citas), ej=", ".join(citas[:4]))})
    over = [(float(a), int(b)) for a, b in
            re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\).*?lines? (\d+)", log)]
    over = [o for o in over if o[0] >= umbral_pt]
    if over:
        peor = max(over)
        avisos.append({"tipo": "overfull", "texto": fmt("overfull", n=len(over), pt=f"{peor[0]:.1f}", linea=peor[1])})
    # Characters "typeset" in \nullfont (e.g. stray text inside a TikZ
    # picture) are invisible, so they are not reported.
    glifos = sorted(set(re.findall(r"Missing character: There is no (\S+) in font (?!nullfont)", log)))
    if glifos:
        avisos.append({"tipo": "glifo", "texto": fmt("glifo", n=len(glifos), ej=" ".join(glifos[:6]))})
    sin_guiones = sorted(set(re.findall(r"No hyphenation patterns were (?:preloaded|loaded) for\s+\(babel\)\s+the language `(\w+)'", log)))
    if sin_guiones:
        avisos.append({"tipo": "guiones", "texto": fmt("guiones", ej=", ".join(sin_guiones), ej0=sin_guiones[0])})
    return avisos


def contar_paginas(log: str) -> int:
    m = re.search(r"Output written on .*?\((\d+) pages?", log, re.S)
    return int(m.group(1)) if m else 0


def generar_vistas(pdf: Path, destino: Path, dpi: int, paginas: str | None, lang: str) -> list[str]:
    if not shutil.which("pdftoppm"):
        print(t(lang, "sin_pdftoppm"), file=sys.stderr)
        return []
    destino.mkdir(parents=True, exist_ok=True)
    for viejo in destino.glob(f"{pdf.stem}-vista-*.png"):
        viejo.unlink()
    cmd = ["pdftoppm", "-png", "-r", str(dpi)]
    if paginas:
        a, _, b = paginas.partition("-")
        cmd += ["-f", a, "-l", b or a]
    cmd += [str(pdf), str(destino / f"{pdf.stem}-vista")]
    subprocess.run(cmd, check=False)
    return sorted(str(p) for p in destino.glob(f"{pdf.stem}-vista-*.png"))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def idioma_mensajes(arg: str | None) -> str:
    cand = arg or os.environ.get("MEOW_LANG") or os.environ.get("LANG", "es")[:2]
    return cand if cand in UI else ("en" if cand not in ("es", "pt", "gl", "ca") else "es")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="compile.py",
        description="Compila un documento LaTeX a PDF con detección automática de motor, "
                    "bibliografía y pasadas, y explica los errores.")
    ap.add_argument("documento", help="archivo .tex principal")
    ap.add_argument("--motor", choices=["auto", "pdflatex", "xelatex", "lualatex"], default="auto")
    ap.add_argument("--salida", help="carpeta para el PDF (por defecto, la del .tex)")
    ap.add_argument("--nombre", help="nombre del PDF sin extensión (por defecto, el del .tex)")
    ap.add_argument("--vista", action="store_true", help="genera imágenes PNG de las páginas")
    ap.add_argument("--vista-dpi", type=int, default=110)
    ap.add_argument("--vista-paginas", help="rango de páginas para las vistas, p. ej. 1-3")
    ap.add_argument("--definir", action="append", metavar="MACRO",
                    help="define una macro vacía antes de compilar (p. ej. soluciones); repetible")
    ap.add_argument("--pdfa", nargs="?", const="2b", choices=["1b", "2b", "2u", "3b", "3u"],
                    help="PDF/A para archivo (por defecto 2b)")
    ap.add_argument("--etiquetado", action="store_true",
                    help="PDF etiquetado (accesible, lectores de pantalla); experimental")
    ap.add_argument("--max-pasadas", type=int, default=5)
    ap.add_argument("--umbral-overfull", type=float, default=2.0,
                    help="ignora desbordes menores que estos puntos (por defecto 2)")
    ap.add_argument("--limpiar", action="store_true", help="borra la carpeta auxiliar al terminar")
    ap.add_argument("--mensajes", choices=sorted(UI), help="idioma de los mensajes (es, en, pt)")
    ap.add_argument("--json", action="store_true", help="imprime el resultado en JSON (para agentes)")
    ap.add_argument("--silencioso", action="store_true")
    args = ap.parse_args(argv)
    lang = idioma_mensajes(args.mensajes)

    tex = Path(args.documento).resolve()
    if tex.is_dir():
        tex = tex / "main.tex"
    if not tex.exists():
        print(t(lang, "no_existe", doc=args.documento), file=sys.stderr)
        return 2

    inicio = time.time()
    r = Resultado()
    comp = Compilador(tex, args, lang)
    try:
        mostrado = tex.relative_to(Path.cwd())
    except ValueError:
        mostrado = tex
    comp.decir("=" * 3 + " " + t(lang, "compilando", doc=mostrado) + " " + "=" * 3)

    if args.motor == "auto":
        motor, motivo = detectar_motor(tex, lang)
    else:
        motor, motivo = args.motor, t(lang, "m_forzado")
    if not shutil.which(motor):
        print(t(lang, "falta_motor", motor=motor), file=sys.stderr)
        return 2

    r.diagramas, avisos_diagramas = preparar_diagramas(tex, lang, comp.decir)
    ok = comp.compilar(motor, motivo, r)
    log = comp.log_texto()

    # Automatic recovery (never modifies the user's files)
    if not ok and not r.errores:
        if re.search(r"File ended while scanning use of .*\.aux|"
                     r"\.aux:\d+:|Extra \}, or forgotten \\endgroup.*\.aux", log):
            r.reintentos.append(t(lang, "r_aux"))
            comp.decir(t(lang, "reintento", motivo=t(lang, "r_aux")))
            shutil.rmtree(comp.aux, ignore_errors=True)
            r.herramientas.clear()
            ok = comp.compilar(motor, motivo, r)
            log = comp.log_texto()
        elif motor == "pdflatex" and args.motor == "auto" and \
                re.search(r"Unicode character .* not set up for use with LaTeX", log) and shutil.which("xelatex"):
            r.reintentos.append(t(lang, "r_unicode"))
            comp.decir(t(lang, "reintento", motivo=t(lang, "r_unicode")))
            shutil.rmtree(comp.aux, ignore_errors=True)
            r.herramientas.clear()
            ok = comp.compilar("xelatex", t(lang, "r_unicode"), r)
            log = comp.log_texto()

    r.log = str(comp.aux / f"{tex.stem}.log")
    r.segundos = time.time() - inicio
    pdf_aux = comp.aux / f"{tex.stem}.pdf"
    if ok and pdf_aux.exists():
        r.ok = True
        destino = Path(args.salida).resolve() if args.salida else tex.parent
        destino.mkdir(parents=True, exist_ok=True)
        pdf = destino / f"{args.nombre or tex.stem}.pdf"
        shutil.copy2(pdf_aux, pdf)
        r.pdf = str(pdf)
        r.paginas = contar_paginas(log)
        r.avisos = avisos_diagramas + analizar_avisos(log, lang, args.umbral_overfull)
        if args.pdfa:
            r.pdfa = args.pdfa
            r.avisos += [{"tipo": "pdfa", "texto": x} for x in revisar_pdfa(pdf, lang)]
        if args.etiquetado:
            r.etiquetado = True
        if args.vista:
            r.vistas = generar_vistas(pdf, destino / "vistas", args.vista_dpi, args.vista_paginas, lang)
    else:
        r.errores = r.errores or analizar_errores(log, lang, tex.name)
        r.avisos = avisos_diagramas

    # Report
    if args.json:
        print(json.dumps(r.__dict__, ensure_ascii=False, indent=2))
    elif r.ok:
        comp.decir("✓ " + t(lang, "ok", pdf=r.pdf, paginas=r.paginas, pasadas=r.pasadas, t=r.segundos))
        if r.avisos:
            comp.decir(t(lang, "avisos") + ":")
            for a in r.avisos:
                comp.decir("  ! " + a["texto"])
        if r.vistas:
            comp.decir(t(lang, "vistas", n=len(r.vistas), dir=Path(r.vistas[0]).parent))
    else:
        print("✗ " + t(lang, "fallo"), file=sys.stderr)
        for e in r.errores:
            cab = t(lang, "error_en", archivo=e["archivo"], linea=e["linea"]) if e.get("linea") \
                else t(lang, "error_sin_linea")
            print("\n" + cab, file=sys.stderr)
            print("  " + e["mensaje"], file=sys.stderr)
            if e.get("contexto"):
                print("  → " + e["contexto"], file=sys.stderr)
            if e.get("explicacion"):
                print("  " + e["explicacion"], file=sys.stderr)
                print(f"  {t(lang, 'sugerencia')}: {e['solucion']}", file=sys.stderr)
        print("\n" + t(lang, "log", log=r.log), file=sys.stderr)

    if args.limpiar and r.ok:
        shutil.rmtree(comp.aux, ignore_errors=True)
    return 0 if r.ok else 1


if __name__ == "__main__":
    sys.exit(main())
