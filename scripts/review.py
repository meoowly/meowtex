#!/usr/bin/env python3
"""meowTeX · reviews a LaTeX document before (or after) compiling it.

  scripts/review.py main.tex                  # problems + statistics
  scripts/review.py main.tex --json           # machine-readable report
  scripts/review.py main.tex --statistics   # statistics only
  scripts/review.py main.tex --strict       # warnings also fail (exit 1)

Follows \\input and \\include. Three severities:

  error   the document will not compile or will print something wrong
          (unescaped % _ & # ^, undefined \\ref, \\cite without a .bib entry,
          duplicate labels or keys, packages that are not installed)
  warning it compiles, but it is a typographic or structural mistake
          (no ~ before \\ref/\\cite, straight quotes, \\\\ between paragraphs,
          $$...$$, eqnarray, \\bf and friends, \\label before \\caption,
          floats without caption, .bib entries missing fields, obsolete packages)
  note    worth a look (unused labels, uncited entries, repeated words,
          TODO/FIXME left in the text, very long sentences)

Statistics: words (body text, without commands or maths), words per section,
sentences, paragraphs, reading time, readability (Spanish: Fernández Huerta;
English: Flesch), floats, equations, footnotes and citations.

A line ending in "% review: ignore" (or "% revisar: ignorar") is not checked.

Exit status: 0 = no errors, 1 = errors (or warnings with --strict),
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preferences import saved_messages  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Messages (es, en, pt)
# ---------------------------------------------------------------------------
M = {
    "percent": {
        "es": "«{x}%» empieza un comentario: el resto de la línea desaparece. Escribe {x}\\%.",
        "en": "“{x}%” starts a comment: the rest of the line is lost. Write {x}\\%.",
        "pt": "«{x}%» inicia um comentário: o resto da linha desaparece. Escreva {x}\\%."},
    "ampersand": {
        "es": "«&» fuera de una tabla o alineación. Escribe \\& para el símbolo.",
        "en": "“&” outside a table or alignment. Write \\& for the symbol.",
        "pt": "«&» fora de uma tabela ou alinhamento. Escreva \\& para o símbolo."},
    "underscore": {
        "es": "«_» en texto normal (solo vale en matemáticas). Escribe \\_ o pon la expresión entre \\( \\).",
        "en": "“_” in running text (only valid in maths). Write \\_ or wrap the expression in \\( \\).",
        "pt": "«_» em texto normal (só vale em matemática). Escreva \\_ ou use \\( \\)."},
    "caret": {
        "es": "«^» en texto normal (solo vale en matemáticas). Usa \\textsuperscript{} o \\( \\).",
        "en": "“^” in running text (only valid in maths). Use \\textsuperscript{} or \\( \\).",
        "pt": "«^» em texto normal (só vale em matemática). Use \\textsuperscript{} ou \\( \\)."},
    "hash": {
        "es": "«#» en texto normal. Escribe \\#.",
        "en": "“#” in running text. Write \\#.",
        "pt": "«#» em texto normal. Escreva \\#."},
    "undefined_ref": {
        "es": "\\ref{{{x}}} apunta a una etiqueta que no existe.",
        "en": "\\ref{{{x}}} points to a label that does not exist.",
        "pt": "\\ref{{{x}}} aponta para um rótulo que não existe."},
    "duplicate_label": {
        "es": "La etiqueta «{x}» está definida más de una vez (también en {other}).",
        "en": "Label “{x}” is defined more than once (also in {other}).",
        "pt": "O rótulo «{x}» está definido mais de uma vez (também em {other})."},
    "citation_without_entry": {
        "es": "\\cite{{{x}}}: no hay ninguna entrada «{x}» en {bib}.",
        "en": "\\cite{{{x}}}: there is no entry “{x}” in {bib}.",
        "pt": "\\cite{{{x}}}: não há nenhuma entrada «{x}» em {bib}."},
    "citation_without_bib": {
        "es": "Hay citas pero ningún archivo .bib (\\addbibresource o \\bibliography).",
        "en": "There are citations but no .bib file (\\addbibresource or \\bibliography).",
        "pt": "Há citações mas nenhum arquivo .bib (\\addbibresource ou \\bibliography)."},
    "bib_not_found": {
        "es": "No encuentro el archivo de bibliografía «{x}».",
        "en": "Bibliography file “{x}” not found.",
        "pt": "Não encontro o arquivo de bibliografia «{x}»."},
    "duplicate_key": {
        "es": "La clave «{x}» aparece dos veces en {bib}.",
        "en": "Key “{x}” appears twice in {bib}.",
        "pt": "A chave «{x}» aparece duas vezes em {bib}."},
    "missing_package": {
        "es": "El paquete «{x}» no está instalado. {tip}",
        "en": "Package “{x}” is not installed. {tip}",
        "pt": "O pacote «{x}» não está instalado. {tip}"},
    "missing_class": {
        "es": "La clase «{x}» no está instalada. {tip}",
        "en": "Class “{x}” is not installed. {tip}",
        "pt": "A classe «{x}» não está instalada. {tip}"},
    "tilde": {
        "es": "Falta «~» antes de \\{cmd}: «{x}~\\{cmd}» evita que el número quede solo a principio de línea.",
        "en": "Missing “~” before \\{cmd}: “{x}~\\{cmd}” keeps the number from starting a line alone.",
        "pt": "Falta «~» antes de \\{cmd}: «{x}~\\{cmd}» evita que o número fique sozinho no início da linha."},
    "quotes": {
        "es": "Comillas rectas \"…\". Usa «…» (español), ``…'' o \\enquote{{…}} (paquete csquotes).",
        "en": "Straight quotes \"…\". Use ``…'' or \\enquote{{…}} (csquotes package).",
        "pt": "Aspas retas \"…\". Use «…», ``…'' ou \\enquote{{…}} (pacote csquotes)."},
    "backslash_paragraph": {
        "es": "«\\\\» para separar párrafos. Deja una línea en blanco (y ajusta \\parskip si quieres espacio).",
        "en": "“\\\\” used to separate paragraphs. Leave a blank line instead (set \\parskip for spacing).",
        "pt": "«\\\\» para separar parágrafos. Deixe uma linha em branco."},
    "double_dollars": {
        "es": "$$…$$ es sintaxis de TeX antiguo (espaciado incorrecto). Usa \\[…\\] o equation.",
        "en": "$$…$$ is plain-TeX syntax (wrong spacing). Use \\[…\\] or equation.",
        "pt": "$$…$$ é sintaxe antiga do TeX (espaçamento incorreto). Use \\[…\\] ou equation."},
    "eqnarray": {
        "es": "eqnarray deja espacios incorrectos alrededor de «=». Usa align (amsmath).",
        "en": "eqnarray spaces “=” badly. Use align (amsmath).",
        "pt": "eqnarray espaça mal o «=». Use align (amsmath)."},
    "old_font": {
        "es": "\\{x} es un comando obsoleto. Usa \\{new}{{…}}.",
        "en": "\\{x} is obsolete. Use \\{new}{{…}}.",
        "pt": "\\{x} é obsoleto. Use \\{new}{{…}}."},
    "label_before_caption": {
        "es": "En este flotante \\label va antes de \\caption: \\ref mostrará el número de sección. Pon \\label después.",
        "en": "In this float \\label comes before \\caption: \\ref will print the section number. Move \\label after it.",
        "pt": "Neste flutuante \\label vem antes de \\caption: \\ref mostrará o número da seção. Coloque \\label depois."},
    "float_without_caption": {
        "es": "{x} sin \\caption: no tendrá número ni se podrá citar.",
        "en": "{x} without \\caption: it will have no number and cannot be referenced.",
        "pt": "{x} sem \\caption: não terá número nem poderá ser citado."},
    "float_without_label": {
        "es": "{x} sin \\label: no se puede citar con \\ref.",
        "en": "{x} without \\label: it cannot be cited with \\ref.",
        "pt": "{x} sem \\label: não pode ser citado com \\ref."},
    "bib_field": {
        "es": "La entrada «{x}» (@{type}) no tiene {fields}.",
        "en": "Entry “{x}” (@{type}) has no {fields}.",
        "pt": "A entrada «{x}» (@{type}) não tem {fields}."},
    "obsolete_package": {
        "es": "El paquete «{x}» está obsoleto: usa {new}.",
        "en": "Package “{x}” is obsolete: use {new}.",
        "pt": "O pacote «{x}» está obsoleto: use {new}."},
    "space_before_footnote": {
        "es": "Espacio antes de \\footnote: la llamada quedará separada de la palabra. Pégala o usa «%» al final de la línea.",
        "en": "Space before \\footnote: the marker will be detached from the word. Remove the space.",
        "pt": "Espaço antes de \\footnote: a chamada ficará separada da palavra. Remova o espaço."},
    "unused_label": {
        "es": "La etiqueta «{x}» no se cita en ningún sitio.",
        "en": "Label “{x}” is never referenced.",
        "pt": "O rótulo «{x}» não é citado em nenhum lugar."},
    "uncited_entry": {
        "es": "La entrada «{x}» de {bib} no se cita (no saldrá en la bibliografía).",
        "en": "Entry “{x}” in {bib} is never cited (it will not be listed).",
        "pt": "A entrada «{x}» de {bib} não é citada (não aparecerá na bibliografia)."},
    "repeated_word": {
        "es": "Palabra repetida: «{x} {x}».",
        "en": "Repeated word: “{x} {x}”.",
        "pt": "Palavra repetida: «{x} {x}»."},
    "pending": {
        "es": "Queda un «{x}» pendiente.",
        "en": "A “{x}” is left in the document.",
        "pt": "Resta um «{x}» pendente."},
    "transcription_mark": {
        "es": "\\{x} sin resolver: compruébalo con el original antes de la versión final.",
        "en": "Unresolved \\{x}: check it against the original before the final version.",
        "pt": "\\{x} por resolver: confirme com o original antes da versão final."},
    "long_sentence": {
        "es": "Frase de {n} palabras: considera dividirla.",
        "en": "Sentence of {n} words: consider splitting it.",
        "pt": "Frase de {n} palavras: considere dividi-la."},
    "missing_file": {
        "es": "\\input{{{x}}}: el archivo no existe.",
        "en": "\\input{{{x}}}: file not found.",
        "pt": "\\input{{{x}}}: o arquivo não existe."},
}

UI = {
    "es": {"title": "Revisión de {doc}", "errors": "errors", "warnings": "warnings", "notes": "notes",
           "no_problems": "Sin problemas.", "error": "error", "warning": "warning", "note": "note",
           "statistics": "Estadísticas", "words": "Palabras", "sentences": "Frases",
           "media": "Media de palabras por frase", "paragraphs": "Párrafos", "reading": "Tiempo de lectura",
           "min": "min", "readability": "Legibilidad", "figures": "Figuras", "tables": "Tablas",
           "equations": "Ecuaciones numeradas", "footnotes": "Notas al pie", "citations": "Obras citadas",
           "entries": "Entradas en el .bib", "sections": "Palabras por sección",
           "easy": ["muy difícil", "difícil", "algo difícil", "normal", "bastante fácil", "fácil", "muy fácil"],
           "more": "y {n} más del mismo tipo", "install": "Instálalo con: tlmgr install {p} (o el paquete texlive-* de tu sistema).",
           "summary": "{e} errores, {a} avisos, {n} notas"},
    "en": {"title": "Review of {doc}", "errors": "errors", "warnings": "warnings", "notes": "notes",
           "no_problems": "No problems found.", "error": "error", "warning": "warning", "note": "note",
           "statistics": "Statistics", "words": "Words", "sentences": "Sentences",
           "media": "Average words per sentence", "paragraphs": "Paragraphs", "reading": "Reading time",
           "min": "min", "readability": "Readability", "figures": "Figures", "tables": "Tables",
           "equations": "Numbered equations", "footnotes": "Footnotes", "citations": "Works cited",
           "entries": "Entries in the .bib", "sections": "Words per section",
           "easy": ["very difficult", "difficult", "fairly difficult", "standard", "fairly easy", "easy", "very easy"],
           "more": "and {n} more of the same kind", "install": "Install it with: tlmgr install {p} (or your system's texlive-* package).",
           "summary": "{e} errors, {a} warnings, {n} notes"},
    "pt": {"title": "Revisão de {doc}", "errors": "erros", "warnings": "warnings", "notes": "notes",
           "no_problems": "Sem problemas.", "error": "erro", "warning": "warning", "note": "note",
           "statistics": "Estatísticas", "words": "Palavras", "sentences": "Frases",
           "media": "Média de palavras por frase", "paragraphs": "Parágrafos", "reading": "Tempo de leitura",
           "min": "min", "readability": "Legibilidade", "figures": "Figuras", "tables": "Tabelas",
           "equations": "Equações numeradas", "footnotes": "Notas de rodapé", "citations": "Obras citadas",
           "entries": "Entradas no .bib", "sections": "Palavras por seção",
           "easy": ["muito difícil", "difícil", "um pouco difícil", "normal", "bastante fácil", "fácil", "muito fácil"],
           "more": "e mais {n} do mesmo tipo", "install": "Instale com: tlmgr install {p} (ou o pacote texlive-* do sistema).",
           "summary": "{e} erros, {a} avisos, {n} notas"},
}

# ---------------------------------------------------------------------------
# Tokenizer: marks which characters are running text
# ---------------------------------------------------------------------------
VERBATIM = {"verbatim", "verbatim*", "Verbatim", "lstlisting", "minted", "code", "codetext",
            "terminal", "output", "comment", "filecontents", "filecontents*", "alltt"}
# Environments whose content is not prose (drawing code, key=value lists)
CODE = {"tikzpicture", "axis", "pgfpicture", "forest", "circuitikz", "scope"}
MATH = {"equation", "equation*", "align", "align*", "gather", "gather*", "multline", "multline*",
         "flalign", "flalign*", "alignat", "alignat*", "eqnarray", "eqnarray*", "math", "displaymath",
         "dmath", "dmath*", "subequations"}
ALIGN = re.compile(r"tab|array|align|matrix|cases|split|gather|eqnarray|tblr|cuadro")
# Commands whose arguments are not prose (paths, keys, URLs, definitions)
NO_TEXT = {"label", "ref", "eqref", "pageref", "autoref", "cref", "Cref", "nameref", "url", "href",
             "path", "nolinkurl", "includegraphics", "input", "include", "includeonly", "bibliography",
             "addbibresource", "bibliographystyle", "usepackage", "RequirePackage", "documentclass",
             "begin", "end", "newcommand", "renewcommand", "providecommand", "newenvironment",
             "renewenvironment", "NewDocumentCommand", "RenewDocumentCommand", "DeclareMathOperator",
             "def", "edef", "gdef", "let", "definecolor", "colorlet", "hypersetup", "setlength",
             "addtolength", "setcounter", "addtocounter", "usetikzlibrary", "tikzset", "pgfplotsset",
             "sisetup", "lstset", "lstinputlisting", "codefile", "inlinecode", "verb", "lstinline",
             "graphicspath", "pagestyle", "thispagestyle", "pagenumbering", "num", "si", "SI", "qty",
             "unit", "ang", "color", "textcolor", "pagecolor", "geometry", "newgeometry", "bibitem",
             "fontspec", "setmainfont", "setsansfont", "setmonofont", "newfontfamily", "selectlanguage",
             "foreignlanguage", "hyphenation", "nocite", "mtxdefinepseudocode", "contact"}


@dataclass
class Problem:
    type: str      # error | warning | note
    code: str
    file: str
    line: int | None
    message: str


@dataclass
class SourceFile:
    fpath: Path
    text: str
    mask: list[str] = field(default_factory=list)  # per char: t (text) m (math) c (comment) v (verbatim) a (argument/code)
    body_start: int = 0
    nl: list[int] = field(default_factory=list)

    def line(self, pos: int) -> int:
        return bisect.bisect_right(self.nl, pos) + 1


def _brace(text: str, i: int) -> int:
    """Index after the balanced group starting at texto[i] ('{' or '[')."""
    opens = text[i]
    closes = "}" if opens == "{" else "]"
    prof = 0
    j = i
    while j < len(text):
        c = text[j]
        if c == "\\":
            j += 2
            continue
        if c == opens:
            prof += 1
        elif c == closes:
            prof -= 1
            if prof == 0:
                return j + 1
        j += 1
    return len(text)


def parse(f: SourceFile, problems: list[Problem], lang: str) -> None:
    t = f.text
    n = len(t)
    m = ["t"] * n
    stack: list[str] = []
    math = None  # None, "$", "$$", "\\(", "\\["
    i = 0
    rel = str(f.fpath)

    def put(a: int, b: int, k: str):
        for x in range(a, min(b, n)):
            if t[x] != "\n":
                m[x] = k

    def prob(type, cod, pos, **kw):
        problems.append(Problem(type, cod, rel, f.line(pos), M[cod][lang].format(**kw)))

    while i < n:
        c = t[i]
        if c == "%":
            fin = t.find("\n", i)
            fin = n if fin < 0 else fin
            put(i, fin, "c")
            if i > 0 and t[i - 1].isdigit() and math is None and i >= f.body_start \
                    and not any(e in CODE for e in stack):
                k = i - 1
                while k > 0 and (t[k - 1].isdigit() or t[k - 1] in ".,"):
                    k -= 1
                prob("error", "percent", i, x=t[k:i])
            i = fin
            continue
        if c == "\\":
            if t.startswith("\\begin{", i):
                fin = t.find("}", i)
                name = t[i + 7:fin]
                if name in VERBATIM:
                    closing = t.find("\\end{" + name + "}", fin)
                    closing = n if closing < 0 else closing
                    put(i, closing, "v")
                    i = closing + len(name) + 6
                    continue
                if name in ("eqnarray", "eqnarray*"):
                    prob("warning", "eqnarray", i)
                stack.append(name)
                put(i, fin + 1, "a")
                i = fin + 1
                # optional/mandatory arguments of the environment are not prose
                while i < n and t[i] in "[{":
                    j = _brace(t, i)
                    put(i, j, "a")
                    i = j
                continue
            if t.startswith("\\end{", i):
                fin = t.find("}", i)
                name = t[i + 5:fin]
                if name in stack:
                    while stack and stack.pop() != name:
                        pass
                put(i, fin + 1, "a")
                i = fin + 1
                continue
            sig = t[i + 1] if i + 1 < n else ""
            if sig in "([" and math is None:
                math = "\\" + sig
                put(i, i + 2, "m")
                i += 2
                continue
            if sig in ")]" and math == "\\" + {")": "(", "]": "["}[sig]:
                math = None
                put(i, i + 2, "m")
                i += 2
                continue
            mt = re.match(r"\\([A-Za-z@]+)\*?", t[i:])
            if mt:
                name = mt.group(1)
                j = i + mt.end()
                if name in ("verb", "lstinline", "inlinecode") and j < n:
                    delim = t[j]
                    if delim == "{":
                        fin = _brace(t, j)
                    else:
                        fin = t.find(delim, j + 1) + 1 or n
                    put(i, fin, "v")
                    i = fin
                    continue
                put(i, j, "a")
                if name in NO_TEXT or "cite" in name.lower() or name.endswith("ref"):
                    while j < n and t[j] in " \t" and j + 1 < n and t[j + 1] in "[{":
                        j += 1
                    while j < n and t[j] in "[{":
                        k = _brace(t, j)
                        put(j, k, "a")
                        j = k
                i = j
                continue
            # escaped character: \% \& \_ \\ ...
            put(i, i + 2, "a")
            i += 2
            continue
        if c == "$":
            double = t.startswith("$$", i)
            if math is None:
                math = "$$" if double else "$"
                if double and i >= f.body_start:
                    prob("warning", "double_dollars", i)
            elif math == ("$$" if double else "$"):
                math = None
            put(i, i + (2 if double else 1), "m")
            i += 2 if double else 1
            continue
        in_math = math is not None or any(e in MATH for e in stack)
        in_code = any(e in CODE for e in stack)
        if in_math:
            m[i] = "m"
        elif in_code:
            m[i] = "a"
        elif i >= f.body_start:
            if c == "&" and not any(ALIGN.search(e) for e in stack):
                prob("error", "ampersand", i)
            elif c == "_":
                prob("error", "underscore", i)
            elif c == "^":
                prob("error", "caret", i)
            elif c == "#":
                prob("error", "hash", i)
        i += 1
    f.mask = m


def visible_text(f: SourceFile, cuts: bool = False) -> str:
    """Body text with maths, comments, verbatim and command arguments blanked.
    With cortes=True, headings, list items, line breaks and environment
    boundaries become blank lines, so they also end sentences."""
    v = [ch if (k == "t" or ch == "\n") else " " for ch, k in zip(f.text, f.mask)]
    if cuts:
        for mt in CUT.finditer(f.text):
            if f.mask[mt.start()] == "a":
                v[mt.start()] = "\n"
                if mt.start() + 1 < len(v):
                    v[mt.start() + 1] = "\n"
    return "".join(v)


CUT = re.compile(r"\\(?:part|chapter|section|subsection|subsubsection|paragraph|item|caption|"
                   r"begin|end|title|maketitle|cv[A-Za-z]*|block|question|part|choice)\b|\\\\")


# ---------------------------------------------------------------------------
# Reading the document tree
# ---------------------------------------------------------------------------
def load(fpath: Path, problems: list[Problem], lang: str, seen: set) -> list[SourceFile]:
    fpath = fpath.resolve()
    if fpath in seen:
        return []
    seen.add(fpath)
    text = fpath.read_text(encoding="utf-8", errors="replace")
    f = SourceFile(fpath, text)
    f.nl = [k for k, ch in enumerate(text) if ch == "\n"]
    start = text.find("\\begin{document}")
    f.body_start = start if start >= 0 else 0
    sources = [f]
    uncommented = re.sub(r"(?<!\\)%.*", "", text)
    for mt in re.finditer(r"\\(?:input|include|subfile)\{([^}]+)\}", uncommented):
        name = mt.group(1).strip()
        cand = (fpath.parent / name)
        if cand.suffix != ".tex":
            cand = cand.with_name(cand.name + ".tex") if not cand.exists() else cand
        if cand.exists() and cand.is_file():
            sources += load(cand, problems, lang, seen)
        else:
            line = uncommented.count("\n", 0, mt.start()) + 1
            problems.append(Problem("error", "missing_file", str(fpath), line,
                                      M["missing_file"][lang].format(x=name)))
    return sources


def read_bib(fpath: Path) -> tuple[dict, list[str]]:
    """{key: (type, {field: value}, line)} and duplicate keys."""
    text = fpath.read_text(encoding="utf-8", errors="replace")
    entries: dict = {}
    duplicates = []
    for mt in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", text):
        type = mt.group(1).lower()
        if type in ("comment", "preamble", "string"):
            continue
        key = mt.group(2)
        opens = text.find("{", mt.start())
        fin = _brace(text, opens)
        body = text[opens + 1:fin - 1]
        fields = {c.lower() for c in re.findall(r"(?:^|,)\s*([A-Za-z-]+)\s*=", body)}
        line = text.count("\n", 0, mt.start()) + 1
        if key in entries:
            duplicates.append(key)
        entries[key] = (type, fields, line)
    return entries, duplicates


# Required fields (alternatives separated by |), biblatex and BibTeX names
REQUIRED = {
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
OBSOLETE = {"subfigure": "subcaption", "subfig": "subcaption", "epsfig": "graphicx",
             "times": "newtxtext/newtxmath", "mathptm": "newtxmath", "palatino": "newpxtext",
             "a4wide": "geometry", "fullpage": "geometry", "doublespace": "setspace",
             "scrpage2": "scrlayer-scrpage", "caption2": "caption", "isolatin1": "inputenc",
             "t1enc": "fontenc", "psfig": "graphicx", "glossary": "glossaries", "algorithmic": "algpseudocode"}
OLD_FONTS = {"bf": "textbf", "it": "textit", "rm": "textrm", "sc": "textsc", "tt": "texttt",
                  "sl": "textsl", "sf": "textsf"}
CITATION = re.compile(r"\\(?:[A-Za-z]*cite[A-Za-z]*|nocite)\*?(?:\s*\[[^\]]*\]){0,2}\s*\{([^}]*)\}")
REF = re.compile(r"\\(ref|eqref|pageref|autoref|cref|Cref|nameref|vref)\*?\{([^}]*)\}")


def installed(name: str, ext: str, dirs: list[Path]) -> bool | None:
    for d in dirs:
        if (d / f"{name}.{ext}").exists():
            return True
    if (ROOT / "tex" / f"{name}.{ext}").exists():
        return True
    if not shutil.which("kpsewhich"):
        return None
    r = subprocess.run(["kpsewhich", f"{name}.{ext}"], capture_output=True, text=True)
    return bool(r.stdout.strip())


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------
WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")  # words with letters (numbers not counted)


def syllables(word: str) -> int:
    return max(1, len(re.findall(r"[aeiouyáéíóúüàèìòùâêîôûãõ]+", word.lower())))


def readability(lang: str, words: list[str], sentences: int) -> float | None:
    if not words or not sentences:
        return None
    s = sum(syllables(p) for p in words if not p[0].isdigit())
    if lang.startswith("es"):   # Fernández Huerta
        return 206.84 - 0.60 * (100 * s / len(words)) - 1.02 * (100 * sentences / len(words))
    if lang.startswith("en"):   # Flesch reading ease
        return 206.835 - 1.015 * (len(words) / sentences) - 84.6 * (s / len(words))
    if lang.startswith("pt"):   # Flesch adapted by Martins et al.
        return 248.835 - 1.015 * (len(words) / sentences) - 84.6 * (s / len(words))
    return None


def level(value: float) -> int:
    for k, lim in enumerate((30, 50, 60, 70, 80, 90)):
        if value < lim:
            return k
    return 6


def document_language(text: str) -> str:
    mt = re.search(r"language\s*=\s*([a-z-]+)", text) or \
        re.search(r"\\usepackage\[([^\]]*)\]\{babel\}", text)
    if not mt:
        return "es"
    v = mt.group(1).split(",")[-1].strip()
    return {"spanish": "es", "english": "en", "american": "en", "british": "en",
            "portuguese": "pt", "brazilian": "pt"}.get(v, v[:2])


# ---------------------------------------------------------------------------
# Review
# ---------------------------------------------------------------------------
def review(primary: Path, lang: str, packages: bool = True) -> dict:
    problems: list[Problem] = []
    sources = load(primary, problems, lang, set())
    for f in sources:
        parse(f, problems, lang)

    def prob(type, cod, f: SourceFile | None, pos, **kw):
        problems.append(Problem(type, cod, str(f.fpath) if f else str(primary),
                                  f.line(pos) if f and pos is not None else None,
                                  M[cod][lang].format(**kw)))

    labels: dict[str, tuple] = {}
    refs: list[tuple] = []
    citations: list[tuple] = []
    bibs: list[Path] = []
    stats = {"figures": 0, "tables": 0, "equations": 0, "footnotes": 0}
    all_visible = []
    sections: list[list] = []
    preamble_txt = ""

    for f in sources:
        t = f.text
        uncommented = "".join(" " if k == "c" else ch for ch, k in zip(t, f.mask))
        if f is sources[0]:
            preamble_txt = uncommented[:f.body_start]
        # labels, refs and citations (anywhere except comments/verbatim)
        # \label anywhere but in comments (code listings use (*@\label{..}@*)),
        # plus the label argument of meowTeX's algo environment
        new = [(m_.group(1), m_.start()) for m_ in re.finditer(r"\\label\{([^}]*)\}", uncommented)
                  if f.mask[m_.start()] != "c"]
        new += [(m_.group(1), m_.start()) for m_ in
                   re.finditer(r"\\begin\{algo\}\[[^\]]*\]\[([^\]]+)\]", uncommented)]
        for k, start in new:
            pos_label = start
            if k in labels:
                other = f"{Path(labels[k][0].fpath).name}:{labels[k][0].line(labels[k][1])}"
                prob("error", "duplicate_label", f, pos_label, x=k, other=other)
            else:
                labels[k] = (f, pos_label)
        for mt in REF.finditer(uncommented):
            if f.mask[mt.start()] == "v":
                continue
            for k in mt.group(2).split(","):
                refs.append((k.strip(), f, mt.start()))
        for mt in CITATION.finditer(uncommented):
            if f.mask[mt.start()] == "v":
                continue
            for k in mt.group(1).split(","):
                if k.strip():
                    citations.append((k.strip(), f, mt.start()))
        for mt in re.finditer(r"\\(?:addbibresource(?:\[[^\]]*\])?|bibliography)\{([^}]+)\}", uncommented):
            for b in mt.group(1).split(","):
                b = b.strip()
                p = f.fpath.parent / (b if b.endswith(".bib") else b + ".bib")
                bibs.append(p)
        # packages and class
        if packages:
            for mt in re.finditer(r"\\(usepackage|RequirePackage)(?:\[[^\]]*\])?\{([^}]+)\}", uncommented):
                for p in mt.group(2).split(","):
                    p = p.strip()
                    if not p:
                        continue
                    if p in OBSOLETE:
                        prob("warning", "obsolete_package", f, mt.start(), x=p, new=OBSOLETE[p])
                    if installed(p, "sty", [f.fpath.parent]) is False:
                        prob("error", "missing_package", f, mt.start(), x=p,
                             tip=UI[lang]["install"].format(p=p))
            mt = re.search(r"\\documentclass(?:\[[^\]]*\])?\{([^}]+)\}", uncommented)
            if mt and installed(mt.group(1).strip(), "cls", [f.fpath.parent]) is False:
                p = mt.group(1).strip()
                prob("error", "missing_class", f, mt.start(), x=p, tip=UI[lang]["install"].format(p=p))

        visible = visible_text(f)
        body = visible[f.body_start:]
        from_pos = f.body_start

        # Missing ~ before references and citations
        for mt in re.finditer(r"([^\W\d_]+\.?)[ \t]+(\\(ref|eqref|pageref|cite|autoref|cref)\b)",
                              uncommented[from_pos:]):
            pos = from_pos + mt.start(2)
            if f.mask[pos] in "cv" or f.mask[from_pos + mt.start(1)] != "t":
                continue
            prob("warning", "tilde", f, pos, x=mt.group(1), cmd=mt.group(3))
        # Straight double quotes around words
        for mt in re.finditer(r'(?<![\w"])"[^"\n]{1,80}?"(?![\w"])', body):
            prob("warning", "quotes", f, from_pos + mt.start())
        # \\ used to separate paragraphs
        for mt in re.finditer(r"\\\\[ \t]*(?:%[^\n]*)?\n[ \t]*\n", t[from_pos:]):
            pos = from_pos + mt.start()
            if f.mask[pos] in "cv":
                continue
            environment = t[:pos]
            # inside tabular-like environments \\ ends a row: skip
            opened = re.findall(r"\\(begin|end)\{([^}]*)\}", environment)
            stack = []
            for be, nom in opened:
                if be == "begin":
                    stack.append(nom)
                elif nom in stack:
                    while stack and stack.pop() != nom:
                        pass
            if any(ALIGN.search(e) or e in MATH for e in stack):
                continue
            prob("warning", "backslash_paragraph", f, pos)
        # Old font switches
        for mt in re.finditer(r"\\(bf|it|rm|sc|tt|sl|sf)(?![A-Za-z@])", t[from_pos:]):
            pos = from_pos + mt.start()
            if f.mask[pos] in "cv":
                continue
            prob("warning", "old_font", f, pos, x=mt.group(1), new=OLD_FONTS[mt.group(1)])
        # Space before \footnote
        for mt in re.finditer(r"\w[ \t]+\\footnote\b", t[from_pos:]):
            pos = from_pos + mt.start() + 1
            if f.mask[pos] in "cv":
                continue
            prob("warning", "space_before_footnote", f, pos)
        # Floats: caption and label
        for mt in re.finditer(r"\\begin\{(figure|table|figure\*|table\*)\}(.*?)\\end\{\1\}", t, re.S):
            if f.mask[mt.start()] in "cv":
                continue
            inner = re.sub(r"(?<!\\)%.*", "", mt.group(2))
            type = "figure" if mt.group(1).startswith("figure") else "table"
            stats["figures" if type == "figure" else "tables"] += 1
            cap = inner.find("\\caption")
            lab = inner.find("\\label")
            name = {"es": {"figure": "Figura", "table": "Tabla"},
                      "en": {"figure": "Figure", "table": "Table"},
                      "pt": {"figure": "Figura", "table": "Tabela"}}[lang][type]
            if cap < 0:
                prob("warning", "float_without_caption", f, mt.start(), x=name)
            elif lab < 0:
                prob("note", "float_without_label", f, mt.start(), x=name)
            elif lab < cap:
                # a \label inside the \caption argument is fine
                prob("warning", "label_before_caption", f, mt.start() + len(mt.group(1)) + 8 + lab)
        stats["equations"] += len(re.findall(r"\\begin\{(equation|align|gather|multline|flalign|alignat)\}", t[from_pos:]))
        stats["footnotes"] += len(re.findall(r"\\footnote\b", uncommented[from_pos:]))
        # Repeated words
        for mt in re.finditer(r"\b([^\W\d_]{2,})\s+\1\b", body, re.I):
            if mt.group(1).lower() in ("nous", "vous", "had", "that", "is", "do"):
                continue
            prob("note", "repeated_word", f, from_pos + mt.start(), x=mt.group(1))
        # TODO / FIXME
        for mt in re.finditer(r"\b(TODO|FIXME|XXX|PENDIENTE)\b", t[from_pos:]):
            prob("note", "pending", f, from_pos + mt.start(), x=mt.group(1))

        # Transcription marks (meowtex-transcription) still in the text
        for mt in re.finditer(r"\\(doubtful|unreadable)\b", uncommented[from_pos:]):
            prob("note", "transcription_mark", f, from_pos + mt.start(), x=mt.group(1))

        # Sections for statistics: blank everything but text, keep titles
        for mt in re.finditer(r"\\(part|chapter|section)\*?(?:\[[^\]]*\])?\{([^}]*)\}", t[from_pos:]):
            sections.append([f, from_pos + mt.start(), mt.group(2)])
        all_visible.append((f, visible_text(f, cuts=True), from_pos))

    # References and labels
    used = set()
    for k, f, pos in refs:
        used.add(k)
        if k not in labels and "#" not in k:
            prob("error", "undefined_ref", f, pos, x=k)
    for k, (f, pos) in labels.items():
        if k not in used:
            prob("note", "unused_label", f, pos, x=k)

    # Citations against the .bib files
    entries: dict = {}
    for b in bibs:
        if not b.exists():
            prob("error", "bib_not_found", None, None, x=str(b))
            continue
        e, dup = read_bib(b)
        for k in dup:
            problems.append(Problem("error", "duplicate_key", str(b), e[k][2],
                                      M["duplicate_key"][lang].format(x=k, bib=b.name)))
        for k, (type, fields, line) in e.items():
            missing = [r.split("|")[0] for r in REQUIRED.get(type, [])
                      if not any(a in fields for a in r.split("|"))]
            if missing:
                problems.append(Problem("warning", "bib_field", str(b), line,
                                          M["bib_field"][lang].format(x=k, type=type, fields=", ".join(missing))))
            entries[k] = (b, line)
    keys_cited = {k for k, _, _ in citations}
    if citations and not bibs and "thebibliography" not in "".join(f.text for f in sources):
        prob("error", "citation_without_bib", sources[0], citations[0][2])
    elif bibs:
        names_bib = ", ".join(b.name for b in bibs)
        previews = set()
        for k, f, pos in citations:
            if k == "*" or k in previews:
                continue
            previews.add(k)
            if k not in entries:
                prob("error", "citation_without_entry", f, pos, x=k, bib=names_bib)
        if "*" not in keys_cited:
            for k, (b, line) in entries.items():
                if k not in keys_cited:
                    problems.append(Problem("note", "uncited_entry", str(b), line,
                                              M["uncited_entry"][lang].format(x=k, bib=b.name)))

    # Statistics over the body text
    language = document_language(sources[0].text)
    words: list[str] = []
    sentences = 0
    paragraphs = 0
    by_section: list[dict] = []
    long = 0
    for f, visible, from_pos in all_visible:
        body = visible[from_pos:]
        body = re.sub(r"\\[A-Za-z@]+\*?|[{}\[\]~]", " ", body)
        ws = WORD.findall(body)
        words += ws
        for p in re.split(r"\n[ \t]*\n", body):
            if WORD.search(p):
                paragraphs += 1
        for fr in re.split(r"(?<=[.!?…:;])\s+(?=[\"«“¿¡(]?[A-ZÁÉÍÓÚÑÇ])|\n[ \t]*\n", body):
            n_ws = len(WORD.findall(fr))
            if n_ws >= 3:
                sentences += 1
                if n_ws > 45:
                    long += 1
                    pos = from_pos + visible[from_pos:].find(fr.strip()[:20]) if fr.strip() else from_pos
                    prob("note", "long_sentence", f, max(pos, from_pos), n=n_ws)
    for idx, (f, pos, title) in enumerate(sections):
        fin = len(f.text)
        if idx + 1 < len(sections) and sections[idx + 1][0] is f:
            fin = sections[idx + 1][1]
        vis = next(v for g, v, _ in all_visible if g is f)[pos:fin]
        vis = re.sub(r"\\[A-Za-z@]+\*?|[{}\[\]~]", " ", vis)
        by_section.append({"section": title, "words": len(WORD.findall(vis))})
    leg = readability(language, words, sentences)
    estad = {
        "words": len(words), "sentences": sentences,
        "mean_sentence": round(len(words) / sentences, 1) if sentences else 0,
        "paragraphs": paragraphs, "reading_min": max(1, round(len(words) / 230)) if words else 0,
        "readability": round(min(100.0, max(0.0, leg)), 1) if leg is not None else None, "language": language,
        "sentences_long": long, **stats,
        "citations": len(keys_cited - {"*"}), "entries_bib": len(entries),
        "sections": by_section,
    }
    # Lines marked "% review: ignore" (or "% revisar: ignorar") are skipped
    ignore = set()
    for f in sources:
        for k, line in enumerate(f.text.split("\n"), 1):
            if re.search(r"%.*\b(review:\s*ignore|revisar:\s*ignorar)", line):
                ignore.add((str(f.fpath), k))
    problems = [p for p in problems if (p.file, p.line) not in ignore]
    order = {"error": 0, "warning": 1, "note": 2}
    problems.sort(key=lambda p: (order[p.type], p.file, p.line or 0))
    return {"document": str(primary), "problems": [asdict(p) for p in problems],
            "statistics": estad,
            "summary": {t: sum(1 for p in problems if p.type == t) for t in order}}


def report(r: dict, lang: str, only_statistics: bool, level_min: str, base: Path) -> None:
    ui = UI[lang]
    if not only_statistics:
        print("== " + ui["title"].format(doc=Path(r["document"]).name))
        include = {"error": ["error"], "warning": ["error", "warning"],
                   "note": ["error", "warning", "note"]}[level_min]
        shown = [p for p in r["problems"] if p["type"] in include]
        if not shown:
            print("  " + ui["no_problems"])
        by_code: dict[str, int] = {}
        for p in shown:
            by_code[p["code"]] = by_code.get(p["code"], 0) + 1
            if by_code[p["code"]] > 8:
                continue
            try:
                arch = os.path.relpath(p["file"], base)
            except ValueError:
                arch = p["file"]
            where = f"{arch}:{p['line']}" if p["line"] else arch
            mark = {"error": "✗", "warning": "!", "note": "·"}[p["type"]]
            print(f"  {mark} {where}: {p['message']}")
        for cod, how_many in by_code.items():
            if how_many > 8:
                print("    … " + ui["more"].format(n=how_many - 8) + f" ({cod})")
        s = r["summary"]
        print("  " + ui["summary"].format(e=s["error"], a=s["warning"], n=s["note"]))
        print()
    e = r["statistics"]
    print("== " + ui["statistics"])
    rows = [(ui["words"], e["words"]), (ui["sentences"], e["sentences"]),
             (ui["media"], e["mean_sentence"]), (ui["paragraphs"], e["paragraphs"]),
             (ui["reading"], f"{e['reading_min']} {ui['min']}")]
    if e["readability"] is not None:
        rows.append((ui["readability"], f"{e['readability']} ({ui['easy'][level(e['readability'])]})"))
    rows += [(ui["figures"], e["figures"]), (ui["tables"], e["tables"]),
              (ui["equations"], e["equations"]), (ui["footnotes"], e["footnotes"]),
              (ui["citations"], e["citations"]), (ui["entries"], e["entries_bib"])]
    width = max(len(a) for a, _ in rows)
    for a, b in rows:
        print(f"  {a.ljust(width)}  {b}")
    if e["sections"]:
        print("  " + ui["sections"] + ":")
        for s in e["sections"]:
            print(f"    {s['words']:>6}  {s['section']}")


def message_language(arg: str | None) -> str:
    cand = arg or os.environ.get("MEOW_LANG") or saved_messages() or os.environ.get("LANG", "es")[:2]
    return cand if cand in UI else ("en" if cand not in ("es", "pt", "gl", "ca") else "es")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="review.py",
                                 description="Revisa un documento LaTeX: errores frecuentes, "
                                             "referencias, citas, paquetes y estadísticas.")
    ap.add_argument("document", help="archivo .tex principal (o la carpeta que contiene main.tex)")
    ap.add_argument("--json", action="store_true", help="informe en JSON")
    ap.add_argument("--statistics", action="store_true", help="solo las estadísticas")
    ap.add_argument("--level", choices=["error", "warning", "note"], default="note",
                    help="muestra desde este nivel (por defecto, todo)")
    ap.add_argument("--strict", action="store_true", help="los avisos también hacen fallar")
    ap.add_argument("--no-packages", action="store_true", help="no comprueba si los paquetes están instalados")
    ap.add_argument("--messages", choices=sorted(UI), help="idioma de los mensajes (es, en, pt)")
    args = ap.parse_args(argv)
    lang = message_language(args.messages)

    fpath = Path(args.document)
    if fpath.is_dir():
        fpath = fpath / "main.tex"
    if not fpath.exists():
        print({"es": f"No existe {fpath}", "en": f"{fpath} does not exist",
               "pt": f"{fpath} não existe"}[lang], file=sys.stderr)
        return 2
    r = review(fpath, lang, packages=not args.no_packages)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        report(r, lang, args.statistics, args.level, Path.cwd())
    s = r["summary"]
    return 1 if s["error"] or (args.strict and s["warning"]) else 0


if __name__ == "__main__":
    sys.exit(main())
