#!/usr/bin/env python3
"""meowTeX · reviews a LaTeX document before (or after) compiling it.

  scripts/review.py main.tex                  # problems + statistics
  scripts/review.py main.tex --json           # machine-readable report
  scripts/review.py main.tex --estadisticas   # statistics only
  scripts/review.py main.tex --estricto       # warnings also fail (exit 1)

Follows \\input and \\include. Three severities:

  error   the document will not compile or will print something wrong
          (unescaped % _ & # ^, undefined \\ref, \\cite without a .bib entry,
          duplicate labels or keys, packages that are not installed)
  aviso   it compiles, but it is a typographic or structural mistake
          (no ~ before \\ref/\\cite, straight quotes, \\\\ between paragraphs,
          $$...$$, eqnarray, \\bf and friends, \\label before \\caption,
          floats without caption, .bib entries missing fields, obsolete packages)
  nota    worth a look (unused labels, uncited entries, repeated words,
          TODO/FIXME left in the text, very long sentences)

Statistics: words (body text, without commands or maths), words per section,
sentences, paragraphs, reading time, readability (Spanish: Fernández Huerta;
English: Flesch), floats, equations, footnotes and citations.

A line ending in "% review: ignore" (or "% revisar: ignorar") is not checked.

Exit status: 0 = no errors, 1 = errors (or warnings with --estricto),
2 = the file could not be read.
"""
from __future__ import annotations

import argparse
import bisect
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Messages (es, en, pt)
# ---------------------------------------------------------------------------
M = {
    "porcentaje": {
        "es": "«{x}%» empieza un comentario: el resto de la línea desaparece. Escribe {x}\\%.",
        "en": "“{x}%” starts a comment: the rest of the line is lost. Write {x}\\%.",
        "pt": "«{x}%» inicia um comentário: o resto da linha desaparece. Escreva {x}\\%."},
    "ampersand": {
        "es": "«&» fuera de una tabla o alineación. Escribe \\& para el símbolo.",
        "en": "“&” outside a table or alignment. Write \\& for the symbol.",
        "pt": "«&» fora de uma tabela ou alinhamento. Escreva \\& para o símbolo."},
    "subrayado": {
        "es": "«_» en texto normal (solo vale en matemáticas). Escribe \\_ o pon la expresión entre \\( \\).",
        "en": "“_” in running text (only valid in maths). Write \\_ or wrap the expression in \\( \\).",
        "pt": "«_» em texto normal (só vale em matemática). Escreva \\_ ou use \\( \\)."},
    "circunflejo": {
        "es": "«^» en texto normal (solo vale en matemáticas). Usa \\textsuperscript{} o \\( \\).",
        "en": "“^” in running text (only valid in maths). Use \\textsuperscript{} or \\( \\).",
        "pt": "«^» em texto normal (só vale em matemática). Use \\textsuperscript{} ou \\( \\)."},
    "almohadilla": {
        "es": "«#» en texto normal. Escribe \\#.",
        "en": "“#” in running text. Write \\#.",
        "pt": "«#» em texto normal. Escreva \\#."},
    "ref_indefinida": {
        "es": "\\ref{{{x}}} apunta a una etiqueta que no existe.",
        "en": "\\ref{{{x}}} points to a label that does not exist.",
        "pt": "\\ref{{{x}}} aponta para um rótulo que não existe."},
    "etiqueta_duplicada": {
        "es": "La etiqueta «{x}» está definida más de una vez (también en {otra}).",
        "en": "Label “{x}” is defined more than once (also in {otra}).",
        "pt": "O rótulo «{x}» está definido mais de uma vez (também em {otra})."},
    "cita_sin_entrada": {
        "es": "\\cite{{{x}}}: no hay ninguna entrada «{x}» en {bib}.",
        "en": "\\cite{{{x}}}: there is no entry “{x}” in {bib}.",
        "pt": "\\cite{{{x}}}: não há nenhuma entrada «{x}» em {bib}."},
    "cita_sin_bib": {
        "es": "Hay citas pero ningún archivo .bib (\\addbibresource o \\bibliography).",
        "en": "There are citations but no .bib file (\\addbibresource or \\bibliography).",
        "pt": "Há citações mas nenhum arquivo .bib (\\addbibresource ou \\bibliography)."},
    "bib_no_existe": {
        "es": "No encuentro el archivo de bibliografía «{x}».",
        "en": "Bibliography file “{x}” not found.",
        "pt": "Não encontro o arquivo de bibliografia «{x}»."},
    "clave_duplicada": {
        "es": "La clave «{x}» aparece dos veces en {bib}.",
        "en": "Key “{x}” appears twice in {bib}.",
        "pt": "A chave «{x}» aparece duas vezes em {bib}."},
    "paquete_falta": {
        "es": "El paquete «{x}» no está instalado. {consejo}",
        "en": "Package “{x}” is not installed. {consejo}",
        "pt": "O pacote «{x}» não está instalado. {consejo}"},
    "clase_falta": {
        "es": "La clase «{x}» no está instalada. {consejo}",
        "en": "Class “{x}” is not installed. {consejo}",
        "pt": "A classe «{x}» não está instalada. {consejo}"},
    "tilde": {
        "es": "Falta «~» antes de \\{cmd}: «{x}~\\{cmd}» evita que el número quede solo a principio de línea.",
        "en": "Missing “~” before \\{cmd}: “{x}~\\{cmd}” keeps the number from starting a line alone.",
        "pt": "Falta «~» antes de \\{cmd}: «{x}~\\{cmd}» evita que o número fique sozinho no início da linha."},
    "comillas": {
        "es": "Comillas rectas \"…\". Usa «…» (español), ``…'' o \\enquote{{…}} (paquete csquotes).",
        "en": "Straight quotes \"…\". Use ``…'' or \\enquote{{…}} (csquotes package).",
        "pt": "Aspas retas \"…\". Use «…», ``…'' ou \\enquote{{…}} (pacote csquotes)."},
    "barras_parrafo": {
        "es": "«\\\\» para separar párrafos. Deja una línea en blanco (y ajusta \\parskip si quieres espacio).",
        "en": "“\\\\” used to separate paragraphs. Leave a blank line instead (set \\parskip for spacing).",
        "pt": "«\\\\» para separar parágrafos. Deixe uma linha em branco."},
    "dolares_dobles": {
        "es": "$$…$$ es sintaxis de TeX antiguo (espaciado incorrecto). Usa \\[…\\] o equation.",
        "en": "$$…$$ is plain-TeX syntax (wrong spacing). Use \\[…\\] or equation.",
        "pt": "$$…$$ é sintaxe antiga do TeX (espaçamento incorreto). Use \\[…\\] ou equation."},
    "eqnarray": {
        "es": "eqnarray deja espacios incorrectos alrededor de «=». Usa align (amsmath).",
        "en": "eqnarray spaces “=” badly. Use align (amsmath).",
        "pt": "eqnarray espaça mal o «=». Use align (amsmath)."},
    "fuente_antigua": {
        "es": "\\{x} es un comando obsoleto. Usa \\{nuevo}{{…}}.",
        "en": "\\{x} is obsolete. Use \\{nuevo}{{…}}.",
        "pt": "\\{x} é obsoleto. Use \\{nuevo}{{…}}."},
    "label_antes_caption": {
        "es": "En este flotante \\label va antes de \\caption: \\ref mostrará el número de sección. Pon \\label después.",
        "en": "In this float \\label comes before \\caption: \\ref will print the section number. Move \\label after it.",
        "pt": "Neste flutuante \\label vem antes de \\caption: \\ref mostrará o número da seção. Coloque \\label depois."},
    "flotante_sin_caption": {
        "es": "{x} sin \\caption: no tendrá número ni se podrá citar.",
        "en": "{x} without \\caption: it will have no number and cannot be referenced.",
        "pt": "{x} sem \\caption: não terá número nem poderá ser citado."},
    "flotante_sin_label": {
        "es": "{x} sin \\label: no se puede citar con \\ref.",
        "en": "{x} without \\label: it cannot be cited with \\ref.",
        "pt": "{x} sem \\label: não pode ser citado com \\ref."},
    "bib_campo": {
        "es": "La entrada «{x}» (@{tipo}) no tiene {campos}.",
        "en": "Entry “{x}” (@{tipo}) has no {campos}.",
        "pt": "A entrada «{x}» (@{tipo}) não tem {campos}."},
    "paquete_obsoleto": {
        "es": "El paquete «{x}» está obsoleto: usa {nuevo}.",
        "en": "Package “{x}” is obsolete: use {nuevo}.",
        "pt": "O pacote «{x}» está obsoleto: use {nuevo}."},
    "espacio_nota": {
        "es": "Espacio antes de \\footnote: la llamada quedará separada de la palabra. Pégala o usa «%» al final de la línea.",
        "en": "Space before \\footnote: the marker will be detached from the word. Remove the space.",
        "pt": "Espaço antes de \\footnote: a chamada ficará separada da palavra. Remova o espaço."},
    "etiqueta_sin_uso": {
        "es": "La etiqueta «{x}» no se cita en ningún sitio.",
        "en": "Label “{x}” is never referenced.",
        "pt": "O rótulo «{x}» não é citado em nenhum lugar."},
    "entrada_sin_citar": {
        "es": "La entrada «{x}» de {bib} no se cita (no saldrá en la bibliografía).",
        "en": "Entry “{x}” in {bib} is never cited (it will not be listed).",
        "pt": "A entrada «{x}» de {bib} não é citada (não aparecerá na bibliografia)."},
    "palabra_repetida": {
        "es": "Palabra repetida: «{x} {x}».",
        "en": "Repeated word: “{x} {x}”.",
        "pt": "Palavra repetida: «{x} {x}»."},
    "pendiente": {
        "es": "Queda un «{x}» pendiente.",
        "en": "A “{x}” is left in the document.",
        "pt": "Resta um «{x}» pendente."},
    "marca_transcripcion": {
        "es": "\\{x} sin resolver: compruébalo con el original antes de la versión final.",
        "en": "Unresolved \\{x}: check it against the original before the final version.",
        "pt": "\\{x} por resolver: confirme com o original antes da versão final."},
    "frase_larga": {
        "es": "Frase de {n} palabras: considera dividirla.",
        "en": "Sentence of {n} words: consider splitting it.",
        "pt": "Frase de {n} palavras: considere dividi-la."},
    "archivo_falta": {
        "es": "\\input{{{x}}}: el archivo no existe.",
        "en": "\\input{{{x}}}: file not found.",
        "pt": "\\input{{{x}}}: o arquivo não existe."},
}

UI = {
    "es": {"titulo": "Revisión de {doc}", "errores": "errores", "avisos": "avisos", "notas": "notas",
           "sin_problemas": "Sin problemas.", "error": "error", "aviso": "aviso", "nota": "nota",
           "estadisticas": "Estadísticas", "palabras": "Palabras", "frases": "Frases",
           "media": "Media de palabras por frase", "parrafos": "Párrafos", "lectura": "Tiempo de lectura",
           "min": "min", "legibilidad": "Legibilidad", "figuras": "Figuras", "tablas": "Tablas",
           "ecuaciones": "Ecuaciones numeradas", "notas_pie": "Notas al pie", "citas": "Obras citadas",
           "entradas": "Entradas en el .bib", "secciones": "Palabras por sección",
           "faciles": ["muy difícil", "difícil", "algo difícil", "normal", "bastante fácil", "fácil", "muy fácil"],
           "mas": "y {n} más del mismo tipo", "instalar": "Instálalo con: tlmgr install {p} (o el paquete texlive-* de tu sistema).",
           "resumen": "{e} errores, {a} avisos, {n} notas"},
    "en": {"titulo": "Review of {doc}", "errores": "errors", "avisos": "warnings", "notas": "notes",
           "sin_problemas": "No problems found.", "error": "error", "aviso": "warning", "nota": "note",
           "estadisticas": "Statistics", "palabras": "Words", "frases": "Sentences",
           "media": "Average words per sentence", "parrafos": "Paragraphs", "lectura": "Reading time",
           "min": "min", "legibilidad": "Readability", "figuras": "Figures", "tablas": "Tables",
           "ecuaciones": "Numbered equations", "notas_pie": "Footnotes", "citas": "Works cited",
           "entradas": "Entries in the .bib", "secciones": "Words per section",
           "faciles": ["very difficult", "difficult", "fairly difficult", "standard", "fairly easy", "easy", "very easy"],
           "mas": "and {n} more of the same kind", "instalar": "Install it with: tlmgr install {p} (or your system's texlive-* package).",
           "resumen": "{e} errors, {a} warnings, {n} notes"},
    "pt": {"titulo": "Revisão de {doc}", "errores": "erros", "avisos": "avisos", "notas": "notas",
           "sin_problemas": "Sem problemas.", "error": "erro", "aviso": "aviso", "nota": "nota",
           "estadisticas": "Estatísticas", "palabras": "Palavras", "frases": "Frases",
           "media": "Média de palavras por frase", "parrafos": "Parágrafos", "lectura": "Tempo de leitura",
           "min": "min", "legibilidad": "Legibilidade", "figuras": "Figuras", "tablas": "Tabelas",
           "ecuaciones": "Equações numeradas", "notas_pie": "Notas de rodapé", "citas": "Obras citadas",
           "entradas": "Entradas no .bib", "secciones": "Palavras por seção",
           "faciles": ["muito difícil", "difícil", "um pouco difícil", "normal", "bastante fácil", "fácil", "muito fácil"],
           "mas": "e mais {n} do mesmo tipo", "instalar": "Instale com: tlmgr install {p} (ou o pacote texlive-* do sistema).",
           "resumen": "{e} erros, {a} avisos, {n} notas"},
}

# ---------------------------------------------------------------------------
# Tokenizer: marks which characters are running text
# ---------------------------------------------------------------------------
VERBATIM = {"verbatim", "verbatim*", "Verbatim", "lstlisting", "minted", "codigo", "codigotexto",
            "terminal", "salida", "comment", "filecontents", "filecontents*", "alltt"}
# Environments whose content is not prose (drawing code, key=value lists)
CODIGO = {"tikzpicture", "axis", "pgfpicture", "forest", "circuitikz", "scope"}
MATES = {"equation", "equation*", "align", "align*", "gather", "gather*", "multline", "multline*",
         "flalign", "flalign*", "alignat", "alignat*", "eqnarray", "eqnarray*", "math", "displaymath",
         "dmath", "dmath*", "subequations"}
ALINEA = re.compile(r"tab|array|align|matrix|cases|split|gather|eqnarray|tblr|cuadro")
# Commands whose arguments are not prose (paths, keys, URLs, definitions)
SIN_TEXTO = {"label", "ref", "eqref", "pageref", "autoref", "cref", "Cref", "nameref", "url", "href",
             "path", "nolinkurl", "includegraphics", "input", "include", "includeonly", "bibliography",
             "addbibresource", "bibliographystyle", "usepackage", "RequirePackage", "documentclass",
             "begin", "end", "newcommand", "renewcommand", "providecommand", "newenvironment",
             "renewenvironment", "NewDocumentCommand", "RenewDocumentCommand", "DeclareMathOperator",
             "def", "edef", "gdef", "let", "definecolor", "colorlet", "hypersetup", "setlength",
             "addtolength", "setcounter", "addtocounter", "usetikzlibrary", "tikzset", "pgfplotsset",
             "sisetup", "lstset", "lstinputlisting", "codigoarchivo", "cod", "verb", "lstinline",
             "graphicspath", "pagestyle", "thispagestyle", "pagenumbering", "num", "si", "SI", "qty",
             "unit", "ang", "color", "textcolor", "pagecolor", "geometry", "newgeometry", "bibitem",
             "fontspec", "setmainfont", "setsansfont", "setmonofont", "newfontfamily", "selectlanguage",
             "foreignlanguage", "hyphenation", "nocite", "mtxdefinirpseudocodigo", "contacto"}


@dataclass
class Problema:
    tipo: str      # error | aviso | nota
    codigo: str
    archivo: str
    linea: int | None
    mensaje: str


@dataclass
class Fuente:
    ruta: Path
    texto: str
    mascara: list[str] = field(default_factory=list)  # per char: t (text) m (math) c (comment) v (verbatim) a (argument/code)
    cuerpo_desde: int = 0
    nl: list[int] = field(default_factory=list)

    def linea(self, pos: int) -> int:
        return bisect.bisect_right(self.nl, pos) + 1


def _llave(texto: str, i: int) -> int:
    """Index after the balanced group starting at texto[i] ('{' or '[')."""
    abre = texto[i]
    cierra = "}" if abre == "{" else "]"
    prof = 0
    j = i
    while j < len(texto):
        c = texto[j]
        if c == "\\":
            j += 2
            continue
        if c == abre:
            prof += 1
        elif c == cierra:
            prof -= 1
            if prof == 0:
                return j + 1
        j += 1
    return len(texto)


def analizar(f: Fuente, problemas: list[Problema], lang: str) -> None:
    t = f.texto
    n = len(t)
    m = ["t"] * n
    pila: list[str] = []
    mate = None  # None, "$", "$$", "\\(", "\\["
    i = 0
    rel = str(f.ruta)

    def poner(a: int, b: int, k: str):
        for x in range(a, min(b, n)):
            if t[x] != "\n":
                m[x] = k

    def prob(tipo, cod, pos, **kw):
        problemas.append(Problema(tipo, cod, rel, f.linea(pos), M[cod][lang].format(**kw)))

    while i < n:
        c = t[i]
        if c == "%":
            fin = t.find("\n", i)
            fin = n if fin < 0 else fin
            poner(i, fin, "c")
            if i > 0 and t[i - 1].isdigit() and mate is None and i >= f.cuerpo_desde \
                    and not any(e in CODIGO for e in pila):
                k = i - 1
                while k > 0 and (t[k - 1].isdigit() or t[k - 1] in ".,"):
                    k -= 1
                prob("error", "porcentaje", i, x=t[k:i])
            i = fin
            continue
        if c == "\\":
            if t.startswith("\\begin{", i):
                fin = t.find("}", i)
                nombre = t[i + 7:fin]
                if nombre in VERBATIM:
                    cierre = t.find("\\end{" + nombre + "}", fin)
                    cierre = n if cierre < 0 else cierre
                    poner(i, cierre, "v")
                    i = cierre + len(nombre) + 6
                    continue
                if nombre in ("eqnarray", "eqnarray*"):
                    prob("aviso", "eqnarray", i)
                pila.append(nombre)
                poner(i, fin + 1, "a")
                i = fin + 1
                # optional/mandatory arguments of the environment are not prose
                while i < n and t[i] in "[{":
                    j = _llave(t, i)
                    poner(i, j, "a")
                    i = j
                continue
            if t.startswith("\\end{", i):
                fin = t.find("}", i)
                nombre = t[i + 5:fin]
                if nombre in pila:
                    while pila and pila.pop() != nombre:
                        pass
                poner(i, fin + 1, "a")
                i = fin + 1
                continue
            sig = t[i + 1] if i + 1 < n else ""
            if sig in "([" and mate is None:
                mate = "\\" + sig
                poner(i, i + 2, "m")
                i += 2
                continue
            if sig in ")]" and mate == "\\" + {")": "(", "]": "["}[sig]:
                mate = None
                poner(i, i + 2, "m")
                i += 2
                continue
            mt = re.match(r"\\([A-Za-z@]+)\*?", t[i:])
            if mt:
                nombre = mt.group(1)
                j = i + mt.end()
                if nombre in ("verb", "lstinline", "cod") and j < n:
                    delim = t[j]
                    if delim == "{":
                        fin = _llave(t, j)
                    else:
                        fin = t.find(delim, j + 1) + 1 or n
                    poner(i, fin, "v")
                    i = fin
                    continue
                poner(i, j, "a")
                if nombre in SIN_TEXTO or "cite" in nombre.lower() or nombre.endswith("ref"):
                    while j < n and t[j] in " \t" and j + 1 < n and t[j + 1] in "[{":
                        j += 1
                    while j < n and t[j] in "[{":
                        k = _llave(t, j)
                        poner(j, k, "a")
                        j = k
                i = j
                continue
            # escaped character: \% \& \_ \\ ...
            poner(i, i + 2, "a")
            i += 2
            continue
        if c == "$":
            doble = t.startswith("$$", i)
            if mate is None:
                mate = "$$" if doble else "$"
                if doble and i >= f.cuerpo_desde:
                    prob("aviso", "dolares_dobles", i)
            elif mate == ("$$" if doble else "$"):
                mate = None
            poner(i, i + (2 if doble else 1), "m")
            i += 2 if doble else 1
            continue
        en_mate = mate is not None or any(e in MATES for e in pila)
        en_codigo = any(e in CODIGO for e in pila)
        if en_mate:
            m[i] = "m"
        elif en_codigo:
            m[i] = "a"
        elif i >= f.cuerpo_desde:
            if c == "&" and not any(ALINEA.search(e) for e in pila):
                prob("error", "ampersand", i)
            elif c == "_":
                prob("error", "subrayado", i)
            elif c == "^":
                prob("error", "circunflejo", i)
            elif c == "#":
                prob("error", "almohadilla", i)
        i += 1
    f.mascara = m


def texto_visible(f: Fuente, cortes: bool = False) -> str:
    """Body text with maths, comments, verbatim and command arguments blanked.
    With cortes=True, headings, list items, line breaks and environment
    boundaries become blank lines, so they also end sentences."""
    v = [ch if (k == "t" or ch == "\n") else " " for ch, k in zip(f.texto, f.mascara)]
    if cortes:
        for mt in CORTE.finditer(f.texto):
            if f.mascara[mt.start()] == "a":
                v[mt.start()] = "\n"
                if mt.start() + 1 < len(v):
                    v[mt.start() + 1] = "\n"
    return "".join(v)


CORTE = re.compile(r"\\(?:part|chapter|section|subsection|subsubsection|paragraph|item|caption|"
                   r"begin|end|title|maketitle|cv[A-Za-z]*|block|question|part|choice)\b|\\\\")


# ---------------------------------------------------------------------------
# Reading the document tree
# ---------------------------------------------------------------------------
def cargar(ruta: Path, problemas: list[Problema], lang: str, vistos: set) -> list[Fuente]:
    ruta = ruta.resolve()
    if ruta in vistos:
        return []
    vistos.add(ruta)
    texto = ruta.read_text(encoding="utf-8", errors="replace")
    f = Fuente(ruta, texto)
    f.nl = [k for k, ch in enumerate(texto) if ch == "\n"]
    inicio = texto.find("\\begin{document}")
    f.cuerpo_desde = inicio if inicio >= 0 else 0
    fuentes = [f]
    sin_coment = re.sub(r"(?<!\\)%.*", "", texto)
    for mt in re.finditer(r"\\(?:input|include|subfile)\{([^}]+)\}", sin_coment):
        nombre = mt.group(1).strip()
        cand = (ruta.parent / nombre)
        if cand.suffix != ".tex":
            cand = cand.with_name(cand.name + ".tex") if not cand.exists() else cand
        if cand.exists() and cand.is_file():
            fuentes += cargar(cand, problemas, lang, vistos)
        else:
            linea = sin_coment.count("\n", 0, mt.start()) + 1
            problemas.append(Problema("error", "archivo_falta", str(ruta), linea,
                                      M["archivo_falta"][lang].format(x=nombre)))
    return fuentes


def leer_bib(ruta: Path) -> tuple[dict, list[str]]:
    """{key: (type, {field: value}, line)} and duplicate keys."""
    texto = ruta.read_text(encoding="utf-8", errors="replace")
    entradas: dict = {}
    duplicadas = []
    for mt in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", texto):
        tipo = mt.group(1).lower()
        if tipo in ("comment", "preamble", "string"):
            continue
        clave = mt.group(2)
        abre = texto.find("{", mt.start())
        fin = _llave(texto, abre)
        cuerpo = texto[abre + 1:fin - 1]
        campos = {c.lower() for c in re.findall(r"(?:^|,)\s*([A-Za-z-]+)\s*=", cuerpo)}
        linea = texto.count("\n", 0, mt.start()) + 1
        if clave in entradas:
            duplicadas.append(clave)
        entradas[clave] = (tipo, campos, linea)
    return entradas, duplicadas


# Required fields (alternatives separated by |), biblatex and BibTeX names
REQUERIDOS = {
    "article": ["author", "title", "journaltitle|journal", "date|year"],
    "book": ["author|editor", "title", "date|year"],
    "inbook": ["author", "title", "booktitle", "date|year"],
    "incollection": ["author", "title", "booktitle", "date|year"],
    "inproceedings": ["author", "title", "booktitle", "date|year"],
    "conference": ["author", "title", "booktitle", "date|year"],
    "thesis": ["author", "title", "institution|school", "date|year"],
    "phdthesis": ["author", "title", "school|institution", "date|year"],
    "mastersthesis": ["author", "title", "school|institution", "date|year"],
    "report": ["author", "title", "institution", "date|year"],
    "techreport": ["author", "title", "institution", "date|year"],
    "online": ["title", "url|doi"],
    "misc": ["title"],
}
OBSOLETOS = {"subfigure": "subcaption", "subfig": "subcaption", "epsfig": "graphicx",
             "times": "newtxtext/newtxmath", "mathptm": "newtxmath", "palatino": "newpxtext",
             "a4wide": "geometry", "fullpage": "geometry", "doublespace": "setspace",
             "scrpage2": "scrlayer-scrpage", "caption2": "caption", "isolatin1": "inputenc",
             "t1enc": "fontenc", "psfig": "graphicx", "glossary": "glossaries", "algorithmic": "algpseudocode"}
FUENTES_VIEJAS = {"bf": "textbf", "it": "textit", "rm": "textrm", "sc": "textsc", "tt": "texttt",
                  "sl": "textsl", "sf": "textsf"}
CITA = re.compile(r"\\(?:[A-Za-z]*cite[A-Za-z]*|nocite)\*?(?:\s*\[[^\]]*\]){0,2}\s*\{([^}]*)\}")
REF = re.compile(r"\\(ref|eqref|pageref|autoref|cref|Cref|nameref|vref)\*?\{([^}]*)\}")


def instalado(nombre: str, ext: str, dirs: list[Path]) -> bool | None:
    for d in dirs:
        if (d / f"{nombre}.{ext}").exists():
            return True
    if (RAIZ / "tex" / f"{nombre}.{ext}").exists():
        return True
    if not shutil.which("kpsewhich"):
        return None
    r = subprocess.run(["kpsewhich", f"{nombre}.{ext}"], capture_output=True, text=True)
    return bool(r.stdout.strip())


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------
PALABRA = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")  # words with letters (numbers not counted)


def silabas(palabra: str) -> int:
    return max(1, len(re.findall(r"[aeiouyáéíóúüàèìòùâêîôûãõ]+", palabra.lower())))


def legibilidad(lang: str, palabras: list[str], frases: int) -> float | None:
    if not palabras or not frases:
        return None
    s = sum(silabas(p) for p in palabras if not p[0].isdigit())
    if lang.startswith("es"):   # Fernández Huerta
        return 206.84 - 0.60 * (100 * s / len(palabras)) - 1.02 * (100 * frases / len(palabras))
    if lang.startswith("en"):   # Flesch reading ease
        return 206.835 - 1.015 * (len(palabras) / frases) - 84.6 * (s / len(palabras))
    if lang.startswith("pt"):   # Flesch adapted by Martins et al.
        return 248.835 - 1.015 * (len(palabras) / frases) - 84.6 * (s / len(palabras))
    return None


def nivel(valor: float) -> int:
    for k, lim in enumerate((30, 50, 60, 70, 80, 90)):
        if valor < lim:
            return k
    return 6


def idioma_documento(texto: str) -> str:
    mt = re.search(r"idioma\s*=\s*([a-z-]+)", texto) or \
        re.search(r"\\usepackage\[([^\]]*)\]\{babel\}", texto)
    if not mt:
        return "es"
    v = mt.group(1).split(",")[-1].strip()
    return {"spanish": "es", "english": "en", "american": "en", "british": "en",
            "portuguese": "pt", "brazilian": "pt"}.get(v, v[:2])


# ---------------------------------------------------------------------------
# Review
# ---------------------------------------------------------------------------
def revisar(principal: Path, lang: str, paquetes: bool = True) -> dict:
    problemas: list[Problema] = []
    fuentes = cargar(principal, problemas, lang, set())
    for f in fuentes:
        analizar(f, problemas, lang)

    def prob(tipo, cod, f: Fuente | None, pos, **kw):
        problemas.append(Problema(tipo, cod, str(f.ruta) if f else str(principal),
                                  f.linea(pos) if f and pos is not None else None,
                                  M[cod][lang].format(**kw)))

    etiquetas: dict[str, tuple] = {}
    refs: list[tuple] = []
    citas: list[tuple] = []
    bibs: list[Path] = []
    stats = {"figuras": 0, "tablas": 0, "ecuaciones": 0, "notas_pie": 0}
    todo_visible = []
    secciones: list[list] = []
    preambulo_txt = ""

    for f in fuentes:
        t = f.texto
        sin_com = "".join(" " if k == "c" else ch for ch, k in zip(t, f.mascara))
        if f is fuentes[0]:
            preambulo_txt = sin_com[:f.cuerpo_desde]
        # labels, refs and citations (anywhere except comments/verbatim)
        # \label anywhere but in comments (code listings use (*@\label{..}@*)),
        # plus the label argument of meowTeX's algoritmo environment
        nuevas = [(m_.group(1), m_.start()) for m_ in re.finditer(r"\\label\{([^}]*)\}", sin_com)
                  if f.mascara[m_.start()] != "c"]
        nuevas += [(m_.group(1), m_.start()) for m_ in
                   re.finditer(r"\\begin\{algoritmo\}\[[^\]]*\]\[([^\]]+)\]", sin_com)]
        for k, inicio in nuevas:
            pos_label = inicio
            if k in etiquetas:
                otra = f"{Path(etiquetas[k][0].ruta).name}:{etiquetas[k][0].linea(etiquetas[k][1])}"
                prob("error", "etiqueta_duplicada", f, pos_label, x=k, otra=otra)
            else:
                etiquetas[k] = (f, pos_label)
        for mt in REF.finditer(sin_com):
            if f.mascara[mt.start()] == "v":
                continue
            for k in mt.group(2).split(","):
                refs.append((k.strip(), f, mt.start()))
        for mt in CITA.finditer(sin_com):
            if f.mascara[mt.start()] == "v":
                continue
            for k in mt.group(1).split(","):
                if k.strip():
                    citas.append((k.strip(), f, mt.start()))
        for mt in re.finditer(r"\\(?:addbibresource(?:\[[^\]]*\])?|bibliography)\{([^}]+)\}", sin_com):
            for b in mt.group(1).split(","):
                b = b.strip()
                p = f.ruta.parent / (b if b.endswith(".bib") else b + ".bib")
                bibs.append(p)
        # packages and class
        if paquetes:
            for mt in re.finditer(r"\\(usepackage|RequirePackage)(?:\[[^\]]*\])?\{([^}]+)\}", sin_com):
                for p in mt.group(2).split(","):
                    p = p.strip()
                    if not p:
                        continue
                    if p in OBSOLETOS:
                        prob("aviso", "paquete_obsoleto", f, mt.start(), x=p, nuevo=OBSOLETOS[p])
                    if instalado(p, "sty", [f.ruta.parent]) is False:
                        prob("error", "paquete_falta", f, mt.start(), x=p,
                             consejo=UI[lang]["instalar"].format(p=p))
            mt = re.search(r"\\documentclass(?:\[[^\]]*\])?\{([^}]+)\}", sin_com)
            if mt and instalado(mt.group(1).strip(), "cls", [f.ruta.parent]) is False:
                p = mt.group(1).strip()
                prob("error", "clase_falta", f, mt.start(), x=p, consejo=UI[lang]["instalar"].format(p=p))

        visible = texto_visible(f)
        cuerpo = visible[f.cuerpo_desde:]
        desde = f.cuerpo_desde

        # Missing ~ before references and citations
        for mt in re.finditer(r"([^\W\d_]+\.?)[ \t]+(\\(ref|eqref|pageref|cite|autoref|cref)\b)",
                              sin_com[desde:]):
            pos = desde + mt.start(2)
            if f.mascara[pos] in "cv" or f.mascara[desde + mt.start(1)] != "t":
                continue
            prob("aviso", "tilde", f, pos, x=mt.group(1), cmd=mt.group(3))
        # Straight double quotes around words
        for mt in re.finditer(r'(?<![\w"])"[^"\n]{1,80}?"(?![\w"])', cuerpo):
            prob("aviso", "comillas", f, desde + mt.start())
        # \\ used to separate paragraphs
        for mt in re.finditer(r"\\\\[ \t]*(?:%[^\n]*)?\n[ \t]*\n", t[desde:]):
            pos = desde + mt.start()
            if f.mascara[pos] in "cv":
                continue
            entorno = t[:pos]
            # inside tabular-like environments \\ ends a row: skip
            abiertos = re.findall(r"\\(begin|end)\{([^}]*)\}", entorno)
            pila = []
            for be, nom in abiertos:
                if be == "begin":
                    pila.append(nom)
                elif nom in pila:
                    while pila and pila.pop() != nom:
                        pass
            if any(ALINEA.search(e) or e in MATES for e in pila):
                continue
            prob("aviso", "barras_parrafo", f, pos)
        # Old font switches
        for mt in re.finditer(r"\\(bf|it|rm|sc|tt|sl|sf)(?![A-Za-z@])", t[desde:]):
            pos = desde + mt.start()
            if f.mascara[pos] in "cv":
                continue
            prob("aviso", "fuente_antigua", f, pos, x=mt.group(1), nuevo=FUENTES_VIEJAS[mt.group(1)])
        # Space before \footnote
        for mt in re.finditer(r"\w[ \t]+\\footnote\b", t[desde:]):
            pos = desde + mt.start() + 1
            if f.mascara[pos] in "cv":
                continue
            prob("aviso", "espacio_nota", f, pos)
        # Floats: caption and label
        for mt in re.finditer(r"\\begin\{(figure|table|figure\*|table\*)\}(.*?)\\end\{\1\}", t, re.S):
            if f.mascara[mt.start()] in "cv":
                continue
            interior = re.sub(r"(?<!\\)%.*", "", mt.group(2))
            tipo = "figure" if mt.group(1).startswith("figure") else "table"
            stats["figuras" if tipo == "figure" else "tablas"] += 1
            cap = interior.find("\\caption")
            lab = interior.find("\\label")
            nombre = {"es": {"figure": "Figura", "table": "Tabla"},
                      "en": {"figure": "Figure", "table": "Table"},
                      "pt": {"figure": "Figura", "table": "Tabela"}}[lang][tipo]
            if cap < 0:
                prob("aviso", "flotante_sin_caption", f, mt.start(), x=nombre)
            elif lab < 0:
                prob("nota", "flotante_sin_label", f, mt.start(), x=nombre)
            elif lab < cap:
                # a \label inside the \caption argument is fine
                prob("aviso", "label_antes_caption", f, mt.start() + len(mt.group(1)) + 8 + lab)
        stats["ecuaciones"] += len(re.findall(r"\\begin\{(equation|align|gather|multline|flalign|alignat)\}", t[desde:]))
        stats["notas_pie"] += len(re.findall(r"\\footnote\b", sin_com[desde:]))
        # Repeated words
        for mt in re.finditer(r"\b([^\W\d_]{2,})\s+\1\b", cuerpo, re.I):
            if mt.group(1).lower() in ("nous", "vous", "had", "that", "is", "do"):
                continue
            prob("nota", "palabra_repetida", f, desde + mt.start(), x=mt.group(1))
        # TODO / FIXME
        for mt in re.finditer(r"\b(TODO|FIXME|XXX|PENDIENTE)\b", t[desde:]):
            prob("nota", "pendiente", f, desde + mt.start(), x=mt.group(1))

        # Transcription marks (meowtex-transcription) still in the text
        for mt in re.finditer(r"\\(dudoso|ilegible)\b", sin_com[desde:]):
            prob("nota", "marca_transcripcion", f, desde + mt.start(), x=mt.group(1))

        # Sections for statistics: blank everything but text, keep titles
        for mt in re.finditer(r"\\(part|chapter|section)\*?(?:\[[^\]]*\])?\{([^}]*)\}", t[desde:]):
            secciones.append([f, desde + mt.start(), mt.group(2)])
        todo_visible.append((f, texto_visible(f, cortes=True), desde))

    # References and labels
    usadas = set()
    for k, f, pos in refs:
        usadas.add(k)
        if k not in etiquetas and "#" not in k:
            prob("error", "ref_indefinida", f, pos, x=k)
    for k, (f, pos) in etiquetas.items():
        if k not in usadas:
            prob("nota", "etiqueta_sin_uso", f, pos, x=k)

    # Citations against the .bib files
    entradas: dict = {}
    for b in bibs:
        if not b.exists():
            prob("error", "bib_no_existe", None, None, x=str(b))
            continue
        e, dup = leer_bib(b)
        for k in dup:
            problemas.append(Problema("error", "clave_duplicada", str(b), e[k][2],
                                      M["clave_duplicada"][lang].format(x=k, bib=b.name)))
        for k, (tipo, campos, linea) in e.items():
            faltan = [r.split("|")[0] for r in REQUERIDOS.get(tipo, [])
                      if not any(a in campos for a in r.split("|"))]
            if faltan:
                problemas.append(Problema("aviso", "bib_campo", str(b), linea,
                                          M["bib_campo"][lang].format(x=k, tipo=tipo, campos=", ".join(faltan))))
            entradas[k] = (b, linea)
    claves_citadas = {k for k, _, _ in citas}
    if citas and not bibs and "thebibliography" not in "".join(f.texto for f in fuentes):
        prob("error", "cita_sin_bib", fuentes[0], citas[0][2])
    elif bibs:
        nombres_bib = ", ".join(b.name for b in bibs)
        vistas = set()
        for k, f, pos in citas:
            if k == "*" or k in vistas:
                continue
            vistas.add(k)
            if k not in entradas:
                prob("error", "cita_sin_entrada", f, pos, x=k, bib=nombres_bib)
        if "*" not in claves_citadas:
            for k, (b, linea) in entradas.items():
                if k not in claves_citadas:
                    problemas.append(Problema("nota", "entrada_sin_citar", str(b), linea,
                                              M["entrada_sin_citar"][lang].format(x=k, bib=b.name)))

    # Statistics over the body text
    idioma = idioma_documento(fuentes[0].texto)
    palabras: list[str] = []
    frases = 0
    parrafos = 0
    por_seccion: list[dict] = []
    largas = 0
    for f, visible, desde in todo_visible:
        cuerpo = visible[desde:]
        cuerpo = re.sub(r"\\[A-Za-z@]+\*?|[{}\[\]~]", " ", cuerpo)
        ws = PALABRA.findall(cuerpo)
        palabras += ws
        for p in re.split(r"\n[ \t]*\n", cuerpo):
            if PALABRA.search(p):
                parrafos += 1
        for fr in re.split(r"(?<=[.!?…:;])\s+(?=[\"«“¿¡(]?[A-ZÁÉÍÓÚÑÇ])|\n[ \t]*\n", cuerpo):
            n_ws = len(PALABRA.findall(fr))
            if n_ws >= 3:
                frases += 1
                if n_ws > 45:
                    largas += 1
                    pos = desde + visible[desde:].find(fr.strip()[:20]) if fr.strip() else desde
                    prob("nota", "frase_larga", f, max(pos, desde), n=n_ws)
    for idx, (f, pos, titulo) in enumerate(secciones):
        fin = len(f.texto)
        if idx + 1 < len(secciones) and secciones[idx + 1][0] is f:
            fin = secciones[idx + 1][1]
        vis = next(v for g, v, _ in todo_visible if g is f)[pos:fin]
        vis = re.sub(r"\\[A-Za-z@]+\*?|[{}\[\]~]", " ", vis)
        por_seccion.append({"seccion": titulo, "palabras": len(PALABRA.findall(vis))})
    leg = legibilidad(idioma, palabras, frases)
    estad = {
        "palabras": len(palabras), "frases": frases,
        "media_frase": round(len(palabras) / frases, 1) if frases else 0,
        "parrafos": parrafos, "lectura_min": max(1, round(len(palabras) / 230)) if palabras else 0,
        "legibilidad": round(min(100.0, max(0.0, leg)), 1) if leg is not None else None, "idioma": idioma,
        "frases_largas": largas, **stats,
        "citas": len(claves_citadas - {"*"}), "entradas_bib": len(entradas),
        "secciones": por_seccion,
    }
    # Lines marked "% review: ignore" (or "% revisar: ignorar") are skipped
    ignorar = set()
    for f in fuentes:
        for k, linea in enumerate(f.texto.split("\n"), 1):
            if re.search(r"%.*\b(review:\s*ignore|revisar:\s*ignorar)", linea):
                ignorar.add((str(f.ruta), k))
    problemas = [p for p in problemas if (p.archivo, p.linea) not in ignorar]
    orden = {"error": 0, "aviso": 1, "nota": 2}
    problemas.sort(key=lambda p: (orden[p.tipo], p.archivo, p.linea or 0))
    return {"documento": str(principal), "problemas": [asdict(p) for p in problemas],
            "estadisticas": estad,
            "resumen": {t: sum(1 for p in problemas if p.tipo == t) for t in orden}}


def imprimir(r: dict, lang: str, solo_estadisticas: bool, nivel_min: str, base: Path) -> None:
    ui = UI[lang]
    if not solo_estadisticas:
        print("== " + ui["titulo"].format(doc=Path(r["documento"]).name))
        incluir = {"error": ["error"], "aviso": ["error", "aviso"],
                   "nota": ["error", "aviso", "nota"]}[nivel_min]
        mostrados = [p for p in r["problemas"] if p["tipo"] in incluir]
        if not mostrados:
            print("  " + ui["sin_problemas"])
        por_codigo: dict[str, int] = {}
        for p in mostrados:
            por_codigo[p["codigo"]] = por_codigo.get(p["codigo"], 0) + 1
            if por_codigo[p["codigo"]] > 8:
                continue
            try:
                arch = os.path.relpath(p["archivo"], base)
            except ValueError:
                arch = p["archivo"]
            donde = f"{arch}:{p['linea']}" if p["linea"] else arch
            marca = {"error": "✗", "aviso": "!", "nota": "·"}[p["tipo"]]
            print(f"  {marca} {donde}: {p['mensaje']}")
        for cod, cuantos in por_codigo.items():
            if cuantos > 8:
                print("    … " + ui["mas"].format(n=cuantos - 8) + f" ({cod})")
        s = r["resumen"]
        print("  " + ui["resumen"].format(e=s["error"], a=s["aviso"], n=s["nota"]))
        print()
    e = r["estadisticas"]
    print("== " + ui["estadisticas"])
    filas = [(ui["palabras"], e["palabras"]), (ui["frases"], e["frases"]),
             (ui["media"], e["media_frase"]), (ui["parrafos"], e["parrafos"]),
             (ui["lectura"], f"{e['lectura_min']} {ui['min']}")]
    if e["legibilidad"] is not None:
        filas.append((ui["legibilidad"], f"{e['legibilidad']} ({ui['faciles'][nivel(e['legibilidad'])]})"))
    filas += [(ui["figuras"], e["figuras"]), (ui["tablas"], e["tablas"]),
              (ui["ecuaciones"], e["ecuaciones"]), (ui["notas_pie"], e["notas_pie"]),
              (ui["citas"], e["citas"]), (ui["entradas"], e["entradas_bib"])]
    ancho = max(len(a) for a, _ in filas)
    for a, b in filas:
        print(f"  {a.ljust(ancho)}  {b}")
    if e["secciones"]:
        print("  " + ui["secciones"] + ":")
        for s in e["secciones"]:
            print(f"    {s['palabras']:>6}  {s['seccion']}")


def idioma_mensajes(arg: str | None) -> str:
    cand = arg or os.environ.get("MEOW_LANG") or os.environ.get("LANG", "es")[:2]
    return cand if cand in UI else ("en" if cand not in ("es", "pt", "gl", "ca") else "es")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="review.py",
                                 description="Revisa un documento LaTeX: errores frecuentes, "
                                             "referencias, citas, paquetes y estadísticas.")
    ap.add_argument("documento", help="archivo .tex principal (o la carpeta que contiene main.tex)")
    ap.add_argument("--json", action="store_true", help="informe en JSON")
    ap.add_argument("--estadisticas", action="store_true", help="solo las estadísticas")
    ap.add_argument("--nivel", choices=["error", "aviso", "nota"], default="nota",
                    help="muestra desde este nivel (por defecto, todo)")
    ap.add_argument("--estricto", action="store_true", help="los avisos también hacen fallar")
    ap.add_argument("--sin-paquetes", action="store_true", help="no comprueba si los paquetes están instalados")
    ap.add_argument("--mensajes", choices=sorted(UI), help="idioma de los mensajes (es, en, pt)")
    args = ap.parse_args(argv)
    lang = idioma_mensajes(args.mensajes)

    ruta = Path(args.documento)
    if ruta.is_dir():
        ruta = ruta / "main.tex"
    if not ruta.exists():
        print({"es": f"No existe {ruta}", "en": f"{ruta} does not exist",
               "pt": f"{ruta} não existe"}[lang], file=sys.stderr)
        return 2
    r = revisar(ruta, lang, paquetes=not args.sin_paquetes)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        imprimir(r, lang, args.estadisticas, args.nivel, Path.cwd())
    s = r["resumen"]
    return 1 if s["error"] or (args.estricto and s["aviso"]) else 0


if __name__ == "__main__":
    sys.exit(main())
