#!/usr/bin/env python3
"""meowTeX · converts Markdown and Word documents into meowTeX LaTeX.

  scripts/convertir.py notes.md                 -> notes.tex next to it
  scripts/convertir.py report.docx -o out/      -> out/report.tex + out/img/
  scripts/convertir.py notes.md --compilar      -> also builds the PDF

The result is a complete document that uses the meowtex package: headings,
lists, tables (booktabs), images, links, footnotes, maths, code blocks
(codigo / terminal / salida) and callouts (GitHub "> [!NOTE]" alerts and
"::: nota" divs become nota / aviso / idea boxes).

Two back ends:
  * pandoc (preferred; also reads .odt, .html, .rtf, .epub, .tex and Word
    equations) with the Lua filter scripts/meowtex-pandoc.lua;
  * a built-in converter, standard library only, used when pandoc is not
    installed. It covers the common subset of Markdown and .docx.

Options:
  -o, --salida PATH       output .tex file or folder
  --idioma auto|es|en...  document language (auto: detected from the text)
  --clase article|report  report uses chapters for the top-level headings
  --portada               title page + table of contents instead of a header
  --citas NORMA           pass citas=NORMA to meowtex (apa, ieee, ...)
  --motor auto|pandoc|interno
  --compilar              run scripts/compilar.py on the result
  --mensajes es|en|pt     language of this script's messages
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

RAIZ = Path(__file__).resolve().parent.parent
FILTRO = RAIZ / "scripts" / "meowtex-pandoc.lua"

# ---------------------------------------------------------------------------
# User-facing messages
# ---------------------------------------------------------------------------
UI = {
    "es": {
        "no_existe": "No existe el archivo {f}",
        "formato": "Formato no admitido: {ext}. Usa .md o .docx (o instala pandoc para .odt, .html, .rtf, .epub).",
        "sin_pandoc": "pandoc no está instalado: para {ext} hace falta pandoc.",
        "motor": "Conversión con {m}",
        "ok": "✓ LaTeX generado: {f}",
        "idioma": "Idioma: {i}{auto}",
        "detectado": " (detectado)",
        "imagenes": "Imágenes extraídas en {d}",
        "aviso": "! {t}",
        "imagen_falta": "La imagen {f} no existe; revisa la ruta.",
        "mermaid": "Hay diagramas mermaid: se dejaron como texto. Rehazlos con meowtex-diagramas.",
        "html": "Se ignoró HTML incrustado ({n} fragmentos).",
        "fallo_pandoc": "pandoc falló: {e}",
        "compilando": "Compilando el resultado…",
        "revisar": "Revisa el documento antes de entregarlo: el título, los tamaños de imagen y las tablas anchas son lo que más suele necesitar ajustes.",
    },
    "en": {
        "no_existe": "File {f} does not exist",
        "formato": "Unsupported format: {ext}. Use .md or .docx (or install pandoc for .odt, .html, .rtf, .epub).",
        "sin_pandoc": "pandoc is not installed: {ext} needs pandoc.",
        "motor": "Converted with {m}",
        "ok": "✓ LaTeX written: {f}",
        "idioma": "Language: {i}{auto}",
        "detectado": " (detected)",
        "imagenes": "Images extracted to {d}",
        "aviso": "! {t}",
        "imagen_falta": "Image {f} does not exist; check the path.",
        "mermaid": "Mermaid diagrams were kept as text. Redraw them with meowtex-diagramas.",
        "html": "Embedded HTML was ignored ({n} fragments).",
        "fallo_pandoc": "pandoc failed: {e}",
        "compilando": "Compiling the result…",
        "revisar": "Review the document before delivering it: the title, image sizes and wide tables are what most often need adjusting.",
    },
    "pt": {
        "no_existe": "O arquivo {f} não existe",
        "formato": "Formato não suportado: {ext}. Use .md ou .docx (ou instale o pandoc para .odt, .html, .rtf, .epub).",
        "sin_pandoc": "O pandoc não está instalado: {ext} precisa do pandoc.",
        "motor": "Conversão com {m}",
        "ok": "✓ LaTeX gerado: {f}",
        "idioma": "Idioma: {i}{auto}",
        "detectado": " (detectado)",
        "imagenes": "Imagens extraídas em {d}",
        "aviso": "! {t}",
        "imagen_falta": "A imagem {f} não existe; verifique o caminho.",
        "mermaid": "Diagramas mermaid ficaram como texto. Refaça-os com meowtex-diagramas.",
        "html": "HTML incorporado foi ignorado ({n} trechos).",
        "fallo_pandoc": "O pandoc falhou: {e}",
        "compilando": "Compilando o resultado…",
        "revisar": "Revise o documento antes de entregá-lo: título, tamanhos de imagem e tabelas largas costumam precisar de ajustes.",
    },
}

# ---------------------------------------------------------------------------
# Language detection: frequent function words per language
# ---------------------------------------------------------------------------
PALABRAS = {
    "es": "el la los las de del que y en un una por para con no es se su al lo como más pero sus le ya o este sí porque esta entre cuando muy sin sobre también",
    "en": "the and of to in is that for it with as was on be at by this are or from which an have not but they his were has been their more",
    "pt": "o a os as de do da dos das que e em um uma para com não é se na no por mais mas como foi ao ele das também são pelo pela",
    "fr": "le la les de des du et en un une est que qui dans pour pas sur au ce il ne plus par avec sont aux se ses cette mais",
    "de": "der die das und ist nicht ein eine zu den von mit sich des auf für im dem auch es an werden aus er hat dass sie nach bei",
    "it": "il lo la i gli le di del della che e è in un una per non con sono si dei delle anche come più ma nel alla",
    "ca": "el la els les de del que i en un una per amb no és es al com més però els seus també quan aquesta entre perquè",
}
IDIOMAS = {"es", "en", "en-us", "en-gb", "pt", "pt-br", "fr", "de", "it", "ca", "gl", "eu",
           "nl", "pl", "ru", "uk", "el", "ar", "he"}


def normalizar_idioma(codigo: str) -> str:
    """BCP 47 tag from metadata (es-ES, en_GB, pt-BR...) -> meowTeX code, or ''."""
    c = (codigo or "").strip().lower().replace("_", "-")
    if c in IDIOMAS:
        return c
    return c[:2] if c[:2] in IDIOMAS else ""


def detectar_idioma(texto: str) -> str:
    palabras = re.findall(r"[a-záéíóúàèìòùâêôãõçñüöäß]+", texto.lower())
    if not palabras:
        return "es"
    puntos = {}
    for lang, lista in PALABRAS.items():
        s = set(lista.split())
        puntos[lang] = sum(1 for p in palabras if p in s)
    # Distinctive letters break ties between close Romance languages.
    t = texto.lower()
    puntos["es"] += 3 * t.count("ñ") + 2 * len(re.findall(r"\bdel\b|\bpara\b|ción\b", t))
    puntos["pt"] += 3 * (t.count("ã") + t.count("õ")) + 2 * len(re.findall(r"ção\b|\bnão\b", t))
    puntos["ca"] += 3 * t.count("l·l") + 2 * len(re.findall(r"\bamb\b|\bels\b|ció\b", t))
    puntos["fr"] += 2 * len(re.findall(r"\bdes\b|\bune\b|\best\b", t))
    return max(puntos, key=puntos.get)


# ---------------------------------------------------------------------------
# LaTeX helpers
# ---------------------------------------------------------------------------
ESPECIALES = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "#": r"\#", "$": r"\$",
              "%": r"\%", "&": r"\&", "_": r"\_", "~": r"\textasciitilde{}",
              "^": r"\textasciicircum{}"}


def escapar(texto: str) -> str:
    return "".join(ESPECIALES.get(c, c) for c in texto)


def documento(cuerpo: str, meta: dict, idioma: str, args, extras: set[str]) -> str:
    """Wrap a LaTeX body in a meowTeX document."""
    clase = args.clase
    opciones = [f"idioma={idioma}"]
    if args.citas:
        opciones.append(f"citas={args.citas}")
    paquetes = []
    if "longtable" in extras or r"\begin{longtable}" in cuerpo:
        paquetes.append(r"\usepackage{longtable,array,calc}")
    if "mate" in extras or re.search(r"\\begin\{(teorema|definicion|lema|ejemplo|ejercicio|demostracion|solucion)", cuerpo):
        paquetes.append(r"\usepackage{meowtex-mate}")
    lineas = [
        f"% Converted from {meta.get('origen', '')} with scripts/convertir.py (meowTeX).",
        "% Review the title, image sizes and wide tables before delivering.",
        rf"\documentclass[11pt]{{{clase}}}",
        rf"\usepackage[{', '.join(opciones)}]{{meowtex}}",
        *paquetes,
        "% Compatibility with pandoc's LaTeX output",
        r"\providecommand{\tightlist}{\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}",
        r"\providecommand{\pandocbounded}[1]{\mtxajustar{#1}}",
        r"% Strikethrough and underline without extra packages (short spans only)",
        r"\providecommand{\sout}[1]{\begingroup\setbox0\hbox{#1}%",
        r"  \rlap{\rule[0.55ex]{\wd0}{0.4pt}}\box0\endgroup}",
        r"\providecommand{\st}{\sout}",
        r"\providecommand{\ul}{\underline}",
        r"\makeatletter",
        r"\newsavebox{\mtx@img}",
        r"% Images: natural size, shrunk to the text width when wider",
        r"\newcommand{\mtxajustar}[1]{\sbox{\mtx@img}{#1}%",
        r"  \ifdim\wd\mtx@img>\linewidth\resizebox{\linewidth}{!}{\usebox{\mtx@img}}%",
        r"  \else\usebox{\mtx@img}\fi}",
        r"\makeatother",
        r"\setkeys{Gin}{keepaspectratio}",
        "",
    ]
    if meta.get("titulo"):
        lineas.append(rf"\title{{{meta['titulo']}}}")
    if meta.get("subtitulo"):
        lineas.append(rf"\subtitulo{{{meta['subtitulo']}}}")
    lineas.append(rf"\author{{{meta.get('autor', '')}}}")
    lineas.append(rf"\date{{{meta.get('fecha', '')}}}")
    lineas += ["", r"\begin{document}"]
    if args.portada and meta.get("titulo"):
        lineas += [r"\mtxportada", r"\tableofcontents", r"\clearpage"]
    elif meta.get("titulo"):
        lineas.append(r"\cabecera")
    lineas += ["", cuerpo.strip(), "", r"\end{document}", ""]
    return "\n".join(lineas)


# ---------------------------------------------------------------------------
# pandoc back end
# ---------------------------------------------------------------------------
PLANTILLA_PANDOC = """@@TITULO@@$title$
@@SUBTITULO@@$subtitle$
@@AUTOR@@$for(author)$$author$$sep$ \\and $endfor$
@@FECHA@@$date$
@@CUERPO@@
$body$
"""


def texto_ast(nodo) -> str:
    """Plain text of a pandoc JSON AST fragment (for language detection)."""
    if isinstance(nodo, dict):
        if nodo.get("t") == "Str":
            return nodo["c"] + " "
        if nodo.get("t") in ("CodeBlock", "Code", "Math", "RawBlock", "RawInline"):
            return " "
        return texto_ast(nodo.get("c", ""))
    if isinstance(nodo, list):
        return "".join(texto_ast(n) for n in nodo)
    return ""


def con_pandoc(entrada: Path, salida_dir: Path, args, avisos: list[str], ui) -> tuple[str, dict, str, str]:
    """Returns (body, metadata, language from metadata or '', plain text)."""
    ext = entrada.suffix.lower()
    formato = {".md": "markdown", ".markdown": "markdown", ".txt": "markdown"}.get(ext)
    base = ["pandoc", str(entrada)]
    if formato:
        # GitHub-flavoured extras on top of pandoc's Markdown
        base += ["-f", formato + "+pipe_tables+task_lists+strikeout+autolink_bare_uris+tex_math_dollars"]
    # 1) Analyse the AST: headings, metadata and text.
    r = subprocess.run(base + ["-t", "json"], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    ast = json.loads(r.stdout)
    niveles = [b["c"][0] for b in ast["blocks"] if b.get("t") == "Header"]
    tiene_titulo = "title" in ast.get("meta", {})
    lang_meta = ast.get("meta", {}).get("lang", {}).get("c")
    if isinstance(lang_meta, list):
        lang_meta = texto_ast(lang_meta).strip()
    texto = texto_ast(ast["blocks"])
    # A single level-1 heading at the top is the document title.
    desplazar = (not tiene_titulo and niveles[:1] == [1] and niveles.count(1) == 1)
    nivel_min = min([n - (1 if desplazar else 0) for n in niveles if not (desplazar and n == 1)] or [1])

    img_dir = salida_dir / "img"
    cmd = base + ["-t", "latex", "--wrap=preserve", "--lua-filter", str(FILTRO),
                  f"--extract-media={img_dir}"]
    if args.clase == "report":
        cmd.append("--top-level-division=chapter")
    else:
        cmd.append("--top-level-division=section")
    desplazamiento = (-1 if desplazar else 0) - (nivel_min - 1)
    if desplazamiento:
        cmd.append(f"--shift-heading-level-by={desplazamiento}")
    plantilla = salida_dir / ".meowtex-plantilla.latex"
    plantilla.write_text(PLANTILLA_PANDOC, encoding="utf-8")
    try:
        r = subprocess.run(cmd + ["-s", f"--template={plantilla}"], capture_output=True, text=True,
                           cwd=entrada.parent)
    finally:
        plantilla.unlink(missing_ok=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    for linea in r.stderr.splitlines():
        if "Could not fetch resource" in linea or "not found" in linea:
            avisos.append(linea.strip())
    partes = {}
    actual = None
    for linea in r.stdout.split("\n"):
        m = re.match(r"@@(TITULO|SUBTITULO|AUTOR|FECHA|CUERPO)@@(.*)$", linea)
        if m:
            actual = m.group(1)
            partes[actual] = [m.group(2)] if m.group(2) else []
        elif actual:
            partes[actual].append(linea)
    meta = {k.lower(): "\n".join(v).strip() for k, v in partes.items()}
    meta = {"titulo": meta.get("titulo", ""), "subtitulo": meta.get("subtitulo", ""),
            "autor": meta.get("autor", ""), "fecha": meta.get("fecha", "")}
    cuerpo = "\n".join(partes.get("CUERPO", []))
    # Box titles run into the first paragraph ("Nota. Text"), so drop the
    # blank line pandoc leaves after the opening raw block.
    cuerpo = re.sub(r"(\\begin\{(?:nota|aviso|idea)\}(?:\[[^\]]*\])?)\n\s*\n", r"\1\n", cuerpo)
    # Images are referenced relative to the output folder.
    cuerpo = cuerpo.replace(str(img_dir) + "/", "img/")
    if "mermaid diagram kept as text" in cuerpo:
        avisos.append(ui["mermaid"])
    return cuerpo, meta, normalizar_idioma(lang_meta or ""), texto


# ---------------------------------------------------------------------------
# Built-in Markdown converter (subset, standard library only)
# ---------------------------------------------------------------------------
LENG_MD = {
    "python": "Python", "py": "Python", "javascript": "JavaScript", "js": "JavaScript",
    "typescript": "TypeScript", "ts": "TypeScript", "java": "Java", "kotlin": "Kotlin",
    "swift": "Swift", "c": "C", "cpp": "C++", "c++": "C++", "cs": "[Sharp]C",
    "csharp": "[Sharp]C", "go": "Go", "rust": "Rust", "rs": "Rust", "ruby": "Ruby",
    "php": "PHP", "r": "R", "matlab": "Matlab", "sql": "SQL", "bash": "bash", "sh": "bash",
    "shell": "bash", "zsh": "bash", "html": "HTML", "xml": "XML", "json": "JSON",
    "yaml": "YAML", "yml": "YAML", "haskell": "Haskell", "lua": "Lua", "tex": "[LaTeX]TeX",
    "latex": "[LaTeX]TeX",
}
ALERTAS = {"NOTE": "nota", "TIP": "idea", "IMPORTANT": "aviso", "WARNING": "aviso", "CAUTION": "aviso"}


class Markdown:
    """Small block/inline Markdown parser that writes meowTeX LaTeX."""

    def __init__(self, base: Path, avisos: list[str], ui, clase: str):
        self.base = base
        self.avisos = avisos
        self.ui = ui
        self.secciones = (["chapter", "section", "subsection", "subsubsection", "paragraph"]
                          if clase == "report" else
                          ["section", "subsection", "subsubsection", "paragraph", "subparagraph"])
        self.notas: dict[str, str] = {}
        self.desplazar = 0
        self.html = 0

    # -- inline ------------------------------------------------------------
    def inline(self, t: str) -> str:
        guardado: list[str] = []

        def guardar(s: str) -> str:
            guardado.append(s)
            return f"\x00{len(guardado) - 1}\x00"

        # Code spans and maths first: their content is not Markdown.
        t = re.sub(r"(`+)(.+?)\1", lambda m: guardar(r"\texttt{" + escapar(m.group(2).strip()) + "}"), t)
        t = re.sub(r"\$\$(.+?)\$\$", lambda m: guardar(r"\[" + m.group(1) + r"\]"), t)
        t = re.sub(r"(?<![\\$])\$(?!\s)([^$]+?)(?<!\s)\$(?!\d)", lambda m: guardar(r"\(" + m.group(1) + r"\)"), t)
        # Images, links, autolinks, footnote references
        t = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)",
                   lambda m: guardar(self.imagen(m.group(2), m.group(1), en_linea=True)), t)
        t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)",
                   lambda m: guardar(r"\href{" + m.group(2).replace("%", r"\%").replace("#", r"\#")
                                     + "}{" + self.inline(m.group(1)) + "}"), t)
        t = re.sub(r"<(https?://[^>]+)>", lambda m: guardar(r"\url{" + m.group(1) + "}"), t)
        t = re.sub(r"\[\^([^\]]+)\]", lambda m: guardar(
            r"\footnote{" + self.inline(self.notas.get(m.group(1), "")) + "}"), t)
        n_html = len(re.findall(r"</?[a-zA-Z][^>]*>", t))
        if n_html:
            self.html += n_html
            t = re.sub(r"</?[a-zA-Z][^>]*>", "", t)
        t = html.unescape(t)
        t = escapar(t)
        # Emphasis (after escaping: * and _ were escaped only as \_)
        t = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", t)
        t = re.sub(r"\\_\\_(.+?)\\_\\_", r"\\textbf{\1}", t)
        t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"\\emph{\1}", t)
        t = re.sub(r"(?<![\w\\])\\_(?!\s)(.+?)(?<!\s)\\_(?!\w)", r"\\emph{\1}", t)
        t = re.sub(r"~~(.+?)~~", r"\\sout{\1}", t)
        # Two trailing spaces = hard line break (not at the end of the paragraph)
        t = re.sub(r" {2,}\n", r"\\\\\n", t.rstrip())
        return re.sub(r"\x00(\d+)\x00", lambda m: guardado[int(m.group(1))], t)

    def imagen(self, ruta: str, alt: str, en_linea=False) -> str:
        if not re.match(r"https?://", ruta) and not (self.base / ruta).exists():
            self.avisos.append(self.ui["imagen_falta"].format(f=ruta))
        cmd = r"\mtxajustar{\includegraphics{" + ruta + "}}"
        if en_linea:
            return cmd
        texto = [r"\begin{figure}[htbp]", r"  \centering", "  " + cmd]
        if alt:
            texto.append(r"  \caption{" + self.inline(alt) + "}")
        texto.append(r"\end{figure}")
        return "\n".join(texto)

    # -- blocks ------------------------------------------------------------
    def convertir(self, texto: str) -> tuple[str, dict]:
        meta = {}
        texto = texto.replace("\r\n", "\n").replace("\t", "    ")
        m = re.match(r"^---\n(.*?)\n---\n", texto, re.S)
        if m:
            for linea in m.group(1).splitlines():
                k, _, v = linea.partition(":")
                v = v.strip().strip("\"'")
                k = k.strip().lower()
                if k in ("title", "titulo", "título"):
                    meta["titulo"] = self.inline(v)
                elif k in ("subtitle", "subtitulo", "subtítulo"):
                    meta["subtitulo"] = self.inline(v)
                elif k in ("author", "autor"):
                    meta["autor"] = self.inline(v)
                elif k in ("date", "fecha"):
                    meta["fecha"] = self.inline(v)
                elif k in ("lang", "idioma"):
                    meta["lang"] = v
            texto = texto[m.end():]
        texto = re.sub(r"<!--.*?-->", "", texto, flags=re.S)
        # Footnote definitions
        def nota(m):
            self.notas[m.group(1)] = m.group(2).strip()
            return ""
        texto = re.sub(r"^\[\^([^\]]+)\]:\s*(.+(?:\n {4}.+)*)", nota, texto, flags=re.M)
        lineas = texto.split("\n")
        niveles = [len(m.group(1)) for l in lineas if (m := re.match(r"^(#{1,6})\s", l))]
        if "titulo" not in meta and niveles[:1] == [1] and niveles.count(1) == 1:
            for i, l in enumerate(lineas):
                if l.startswith("# "):
                    meta["titulo"] = self.inline(l[2:].strip())
                    del lineas[i]
                    break
            self.desplazar = 1
        restantes = [n for n in niveles if not (self.desplazar and n == 1)]
        if restantes:
            self.desplazar = min(restantes) - 1
        return self.bloques(lineas), meta

    def bloques(self, lineas: list[str]) -> str:
        out: list[str] = []
        i = 0
        while i < len(lineas):
            l = lineas[i]
            if not l.strip():
                i += 1
                continue
            # Fenced code
            m = re.match(r"^\s*(```|~~~)\s*([\w+#-]*)", l)
            if m:
                cerca, lang = m.group(1), m.group(2).lower()
                j = i + 1
                while j < len(lineas) and not lineas[j].strip().startswith(cerca):
                    j += 1
                out.append(self.codigo("\n".join(lineas[i + 1:j]), lang))
                i = j + 1
                continue
            # Display maths
            if l.strip().startswith("$$"):
                j = i
                bloque = l.strip()[2:]
                if not (bloque.endswith("$$") and len(bloque) >= 2):
                    j = i + 1
                    while j < len(lineas) and "$$" not in lineas[j]:
                        bloque += "\n" + lineas[j]
                        j += 1
                    if j < len(lineas):
                        bloque += "\n" + lineas[j].split("$$")[0]
                else:
                    bloque = bloque[:-2]
                out.append(r"\[" + "\n" + bloque.strip() + "\n" + r"\]")
                i = j + 1
                continue
            # Headings
            m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", l)
            if m:
                n = max(1, len(m.group(1)) - self.desplazar)
                cmd = self.secciones[min(n, len(self.secciones)) - 1]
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
                interior = []
                while j < len(lineas) and lineas[j].lstrip().startswith(">"):
                    interior.append(re.sub(r"^\s*>\s?", "", lineas[j]))
                    j += 1
                out.append(self.cita(interior))
                i = j
                continue
            # Table
            if "|" in l and i + 1 < len(lineas) and re.match(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$", lineas[i + 1]):
                j = i + 2
                while j < len(lineas) and "|" in lineas[j] and lineas[j].strip():
                    j += 1
                out.append(self.tabla(lineas[i], lineas[i + 1], lineas[i + 2:j]))
                i = j
                continue
            # Lists
            if re.match(r"^\s*([-*+]|\d+[.)])\s+", l):
                j = i
                while j < len(lineas) and (re.match(r"^\s*([-*+]|\d+[.)])\s+", lineas[j])
                                           or (lineas[j].startswith("  ") and lineas[j].strip())
                                           or (not lineas[j].strip() and j + 1 < len(lineas)
                                               and re.match(r"^\s+([-*+]|\d+[.)])\s+|^\s{2,}\S", lineas[j + 1]))):
                    j += 1
                out.append(self.lista(lineas[i:j]))
                i = j
                continue
            # Standalone image -> figure
            m = re.match(r"^\s*!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)\s*$", l)
            if m:
                out.append(self.imagen(m.group(2), m.group(1)))
                i += 1
                continue
            # Paragraph
            j = i
            parrafo = []
            while j < len(lineas) and lineas[j].strip() and not re.match(
                    r"^(#{1,6}\s|```|~~~|>|\s*([-*+]|\d+[.)])\s+|\$\$)", lineas[j]):
                parrafo.append(lineas[j])
                j += 1
            if not parrafo:
                parrafo, j = [l], i + 1
            out.append(self.inline("\n".join(parrafo)))
            i = j
        return "\n\n".join(out)

    def codigo(self, texto: str, lang: str) -> str:
        if lang in LENG_MD:
            return "\\begin{codigo}{" + LENG_MD[lang] + "}\n" + texto + "\n\\end{codigo}"
        if lang in ("console", "terminal", "shell-session"):
            return "\\begin{terminal}\n" + texto + "\n\\end{terminal}"
        if lang in ("output", "salida"):
            return "\\begin{salida}\n" + texto + "\n\\end{salida}"
        if lang == "mermaid":
            self.avisos.append(self.ui["mermaid"])
        return "\\begin{codigotexto}\n" + texto + "\n\\end{codigotexto}"

    def cita(self, interior: list[str]) -> str:
        m = re.match(r"^\s*\[!(\w+)\]\s*(.*)$", interior[0]) if interior else None
        if m and m.group(1).upper() in ALERTAS:
            caja = ALERTAS[m.group(1).upper()]
            resto = ([m.group(2)] if m.group(2) else []) + interior[1:]
            return "\\begin{" + caja + "}\n" + self.bloques(resto) + "\n\\end{" + caja + "}"
        return "\\begin{quote}\n" + self.bloques(interior) + "\n\\end{quote}"

    def tabla(self, cabecera: str, sep: str, filas: list[str]) -> str:
        def celdas(l):
            l = l.strip()
            if l.startswith("|"):
                l = l[1:]
            if l.endswith("|") and not l.endswith("\\|"):
                l = l[:-1]
            return [c.strip() for c in re.split(r"(?<!\\)\|", l)]
        cab = celdas(cabecera)
        alin = []
        for c in celdas(sep):
            alin.append("r" if c.endswith(":") and not c.startswith(":")
                        else "c" if c.startswith(":") and c.endswith(":") else "l")
        n = len(cab)
        alin = (alin + ["l"] * n)[:n]
        largo = max((len(c) for f in filas for c in celdas(f)), default=0) > 40
        # Long text -> tabularx with X columns; short -> plain tabular.
        espec = "".join("X" if a == "l" and largo else a for a in alin)
        entorno = "tabularx" if "X" in espec else "tabular"
        ancho = "{\\linewidth}" if entorno == "tabularx" else ""
        lineas = [r"\begin{table}[htbp]", r"  \centering", f"  \\begin{{{entorno}}}{ancho}{{{espec}}}",
                  r"    \toprule",
                  "    " + " & ".join(r"\textbf{" + self.inline(c) + "}" for c in cab) + r" \\",
                  r"    \midrule"]
        for f in filas:
            cs = (celdas(f) + [""] * n)[:n]
            lineas.append("    " + " & ".join(self.inline(c) for c in cs) + r" \\")
        lineas += [r"    \bottomrule", f"  \\end{{{entorno}}}", r"\end{table}"]
        return "\n".join(lineas)

    def lista(self, lineas: list[str]) -> str:
        # Indentation of the first item sets level 0; deeper items nest.
        items: list[tuple[int, bool, str]] = []
        for l in lineas:
            m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", l)
            if m:
                items.append((len(m.group(1)), m.group(2)[0].isdigit(), m.group(3)))
            elif items and l.strip():
                ind, num, txt = items[-1]
                items[-1] = (ind, num, txt + "\n" + l.strip())
        out: list[str] = []
        pila: list[tuple[int, str]] = []
        for ind, num, txt in items:
            entorno = "enumerate" if num else "itemize"
            while pila and ind < pila[-1][0]:
                out.append("  " * (len(pila) - 1) + "\\end{" + pila.pop()[1] + "}")
            if not pila or ind > pila[-1][0]:
                pila.append((ind, entorno))
                out.append("  " * (len(pila) - 1) + "\\begin{" + entorno + "}")
            m = re.match(r"^\[([ xX])\]\s+(.*)$", txt, re.S)
            if m:
                marca = r"$\boxtimes$" if m.group(1).lower() == "x" else r"$\square$"
                out.append("  " * len(pila) + "\\item[" + marca + "] " + self.inline(m.group(2)))
            else:
                out.append("  " * len(pila) + "\\item " + self.inline(txt))
        while pila:
            out.append("  " * (len(pila) - 1) + "\\end{" + pila.pop()[1] + "}")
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
SIMBOLOS = dict(zip(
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
    def hijo(e, nombre):
        h = e.find(M + nombre)
        return omml(h) if h is not None else ""

    def texto(t: str) -> str:
        out = []
        for c in t:
            if c == "\u2212":  # minus sign
                out.append("-")
            elif c in SIMBOLOS:
                cmd = SIMBOLOS[c]
                out.append(cmd + (" " if cmd[-1].isalpha() else ""))
            else:
                out.append(ESPECIALES.get(c, c) if c in "#%&" else c)
        return "".join(out)

    tag = el.tag.split("}")[-1]
    if tag == "t":
        return texto(el.text or "")
    if tag == "f":
        return r"\frac{" + hijo(el, "num") + "}{" + hijo(el, "den") + "}"
    if tag == "sSup":
        return "{" + hijo(el, "e") + "}^{" + hijo(el, "sup") + "}"
    if tag == "sSub":
        return "{" + hijo(el, "e") + "}_{" + hijo(el, "sub") + "}"
    if tag == "sSubSup":
        return "{" + hijo(el, "e") + "}_{" + hijo(el, "sub") + "}^{" + hijo(el, "sup") + "}"
    if tag == "rad":
        grado = hijo(el, "deg")
        return r"\sqrt" + (f"[{grado}]" if grado.strip() else "") + "{" + hijo(el, "e") + "}"
    if tag == "d":
        pr = el.find(M + "dPr")
        abre, cierra = "(", ")"
        if pr is not None:
            b, e = pr.find(M + "begChr"), pr.find(M + "endChr")
            abre = b.get(M + "val") if b is not None else abre
            cierra = e.get(M + "val") if e is not None else cierra
        conv = {"(": "(", ")": ")", "[": "[", "]": "]", "{": r"\{", "}": r"\}", "|": "|",
                "‖": r"\|", "⌊": r"\lfloor", "⌋": r"\rfloor", "⌈": r"\lceil", "⌉": r"\rceil",
                "⟨": r"\langle", "⟩": r"\rangle", "": "."}
        partes = ",".join(omml(e) for e in el.findall(M + "e"))
        return r"\left" + conv.get(abre, abre) + " " + partes + r" \right" + conv.get(cierra, cierra)
    if tag == "nary":
        pr = el.find(M + "naryPr")
        op = r"\int"
        if pr is not None and pr.find(M + "chr") is not None:
            op = SIMBOLOS.get(pr.find(M + "chr").get(M + "val"), op)
        sub, sup = hijo(el, "sub"), hijo(el, "sup")
        return (op + (f"_{{{sub}}}" if sub.strip() else "") + (f"^{{{sup}}}" if sup.strip() else "")
                + " " + hijo(el, "e"))
    if tag == "func":
        nombre = hijo(el, "fName").strip()
        conocidas = {"sin", "cos", "tan", "log", "ln", "exp", "lim", "max", "min", "sup", "inf", "det"}
        return ("\\" + nombre if nombre in conocidas else r"\operatorname{" + nombre + "}") + " " + hijo(el, "e")
    if tag == "bar":
        return r"\overline{" + hijo(el, "e") + "}"
    if tag == "acc":
        pr = el.find(M + "accPr")
        c = pr.find(M + "chr").get(M + "val") if pr is not None and pr.find(M + "chr") is not None else "̂"
        cmd = {"̇": r"\dot", "̈": r"\ddot", "̃": r"\tilde", "⃗": r"\vec", "̅": r"\bar"}.get(c, r"\hat")
        return cmd + "{" + hijo(el, "e") + "}"
    if tag == "m":
        filas = [" & ".join(omml(e) for e in mr.findall(M + "e")) for mr in el.findall(M + "mr")]
        return r"\begin{matrix}" + r" \\ ".join(filas) + r"\end{matrix}"
    if tag in ("rPr", "fPr", "radPr", "dPr", "naryPr", "sSupPr", "sSubPr", "ctrlPr", "funcPr",
               "accPr", "barPr", "mPr", "degHide", "sSubSupPr"):
        return ""
    return "".join(omml(h) for h in el)


class Docx:
    def __init__(self, ruta: Path, salida_dir: Path, avisos: list[str], ui, clase: str):
        self.z = zipfile.ZipFile(ruta)
        self.salida_dir = salida_dir
        self.avisos = avisos
        self.ui = ui
        self.secciones = (["chapter", "section", "subsection", "subsubsection", "paragraph"]
                          if clase == "report" else
                          ["section", "subsection", "subsubsection", "paragraph", "subparagraph"])
        self.imagenes = 0
        self.estilos = self._estilos()
        self.rels = self._rels("word/_rels/document.xml.rels")
        self.numeracion = self._numeracion()
        self.notas = self._notas()

    def _xml(self, nombre):
        try:
            return ET.fromstring(self.z.read(nombre))
        except KeyError:
            return None

    def _estilos(self) -> dict[str, str]:
        raiz = self._xml("word/styles.xml")
        out = {}
        if raiz is not None:
            for s in raiz.iter(W + "style"):
                n = s.find(W + "name")
                out[s.get(W + "styleId")] = (n.get(W + "val") if n is not None else "").lower()
        return out

    def _rels(self, nombre) -> dict[str, str]:
        raiz = self._xml(nombre)
        return {r.get("Id"): r.get("Target") for r in raiz.iter(REL + "Relationship")} if raiz is not None else {}

    def _numeracion(self) -> dict[tuple[str, str], bool]:
        """(numId, ilvl) -> True when the level is numbered (not a bullet)."""
        raiz = self._xml("word/numbering.xml")
        if raiz is None:
            return {}
        abstractos = {}
        for a in raiz.iter(W + "abstractNum"):
            niveles = {}
            for lvl in a.iter(W + "lvl"):
                fmt = lvl.find(W + "numFmt")
                niveles[lvl.get(W + "ilvl")] = fmt is not None and fmt.get(W + "val") not in ("bullet", "none")
            abstractos[a.get(W + "abstractNumId")] = niveles
        out = {}
        for num in raiz.iter(W + "num"):
            ref = num.find(W + "abstractNumId")
            if ref is not None:
                for ilvl, numerado in abstractos.get(ref.get(W + "val"), {}).items():
                    out[(num.get(W + "numId"), ilvl)] = numerado
        return out

    def _notas(self) -> dict[str, str]:
        raiz = self._xml("word/footnotes.xml")
        out = {}
        if raiz is not None:
            for fn in raiz.iter(W + "footnote"):
                if fn.get(W + "type") in (None, "normal"):
                    out[fn.get(W + "id")] = " ".join(self.runs(p) for p in fn.iter(W + "p")).strip()
        return out

    def meta(self) -> dict:
        raiz = self._xml("docProps/core.xml")
        meta = {}
        if raiz is not None:
            for el in raiz:
                tag = el.tag.split("}")[-1]
                if tag == "title" and el.text:
                    meta["titulo"] = escapar(el.text.strip())
                elif tag == "creator" and el.text:
                    meta["autor"] = escapar(el.text.strip())
        return meta

    # -- runs --------------------------------------------------------------
    def runs(self, p) -> str:
        out = []
        for hijo in p:
            tag = hijo.tag
            if tag == W + "r":
                out.append(self.run(hijo))
            elif tag == W + "hyperlink":
                texto = "".join(self.run(r) for r in hijo.iter(W + "r"))
                destino = self.rels.get(hijo.get(R + "id"), "")
                out.append(r"\href{" + destino.replace("%", r"\%").replace("#", r"\#") + "}{" + texto + "}"
                           if destino else texto)
            elif tag == M + "oMath":
                out.append(r"\(" + omml(hijo).strip() + r"\)")
            elif tag == M + "oMathPara":
                out.append("\n" + r"\[" + " ".join(omml(e).strip() for e in hijo.findall(M + "oMath"))
                           + r"\]" + "\n")
            elif tag in (W + "ins", W + "smartTag", W + "sdt"):
                out.append(self.runs(hijo) if tag != W + "sdt" else
                           "".join(self.runs(c) for c in hijo.iter(W + "sdtContent")))
        return "".join(out)

    def run(self, r) -> str:
        rpr = r.find(W + "rPr")

        def activo(nombre):
            if rpr is None:
                return False
            el = rpr.find(W + nombre)
            return el is not None and el.get(W + "val") not in ("0", "false", "none")
        partes = []
        for el in r:
            if el.tag == W + "t":
                partes.append(escapar(el.text or ""))
            elif el.tag == W + "tab":
                partes.append(r"\quad ")
            elif el.tag == W + "br":
                partes.append(r"\newpage " if el.get(W + "type") == "page" else r"\\ ")
            elif el.tag == W + "footnoteReference":
                partes.append(r"\footnote{" + self.notas.get(el.get(W + "id"), "") + "}")
            elif el.tag == W + "drawing":
                partes.append(self.dibujo(el))
        texto = "".join(partes)
        if not texto.strip():
            return texto
        if activo("b"):
            texto = r"\textbf{" + texto + "}"
        if activo("i"):
            texto = r"\emph{" + texto + "}"
        if activo("u"):
            texto = r"\underline{" + texto + "}"
        if activo("strike"):
            texto = r"\sout{" + texto + "}"
        va = rpr.find(W + "vertAlign") if rpr is not None else None
        if va is not None and va.get(W + "val") == "superscript":
            texto = r"\textsuperscript{" + texto + "}"
        elif va is not None and va.get(W + "val") == "subscript":
            texto = r"\textsubscript{" + texto + "}"
        return texto

    def dibujo(self, el) -> str:
        blip = next(el.iter(A + "blip"), None)
        if blip is None:
            return ""
        destino = self.rels.get(blip.get(R + "embed"), "")
        if not destino:
            return ""
        origen = "word/" + destino if not destino.startswith("/") else destino[1:]
        carpeta = self.salida_dir / "img"
        carpeta.mkdir(parents=True, exist_ok=True)
        nombre = Path(destino).name
        try:
            (carpeta / nombre).write_bytes(self.z.read(origen))
        except KeyError:
            return ""
        self.imagenes += 1
        if Path(nombre).suffix.lower() not in (".png", ".jpg", ".jpeg", ".pdf"):
            self.avisos.append(f"img/{nombre}: formato no admitido por pdfLaTeX (conviértelo a PNG).")
        return r"\mtxajustar{\includegraphics{img/" + nombre + "}}"

    # -- blocks ------------------------------------------------------------
    def convertir(self) -> tuple[str, dict]:
        meta = self.meta()
        cuerpo = self._xml("word/document.xml").find(W + "body")
        out: list[str] = []
        lista: list[tuple[int, bool, str]] = []

        def cerrar_lista():
            if lista:
                out.append(self.lista(lista))
                lista.clear()
        for el in cuerpo:
            if el.tag == W + "tbl":
                cerrar_lista()
                out.append(self.tabla(el))
                continue
            if el.tag != W + "p":
                continue
            ppr = el.find(W + "pPr")
            estilo_id = ""
            num = None
            if ppr is not None:
                ps = ppr.find(W + "pStyle")
                estilo_id = ps.get(W + "val") if ps is not None else ""
                num = ppr.find(W + "numPr")
            estilo = self.estilos.get(estilo_id, estilo_id.lower())
            texto = self.runs(el).strip()
            if num is not None and not estilo.startswith("heading"):
                ilvl = num.find(W + "ilvl")
                nid = num.find(W + "numId")
                nivel = ilvl.get(W + "val") if ilvl is not None else "0"
                numerado = self.numeracion.get((nid.get(W + "val") if nid is not None else "", nivel), False)
                if texto:
                    lista.append((int(nivel), numerado, texto))
                continue
            cerrar_lista()
            if not texto:
                continue
            if estilo == "title":
                meta.setdefault("titulo", texto)
            elif estilo == "subtitle":
                meta["subtitulo"] = texto
            elif estilo in ("author", "date"):
                # Title-block paragraphs (pandoc and some templates use them)
                meta.setdefault("autor" if estilo == "author" else "fecha", texto)
            elif m := re.match(r"heading (\d)", estilo):
                n = int(m.group(1))
                cmd = self.secciones[min(n, len(self.secciones)) - 1]
                out.append("\\" + cmd + "{" + re.sub(r"\\\\ ?", " ", texto) + "}")
            elif estilo in ("quote", "intense quote"):
                out.append("\\begin{quote}\n" + texto + "\n\\end{quote}")
            elif texto.startswith(r"\mtxajustar") and texto.endswith("}"):
                out.append("\\begin{center}\n" + texto + "\n\\end{center}")
            elif "caption" in estilo:
                out.append(r"\begin{center}\small " + texto + r"\end{center}")
            else:
                out.append(texto)
        cerrar_lista()
        return "\n\n".join(out), meta

    def lista(self, items) -> str:
        out, pila = [], []
        for nivel, numerado, texto in items:
            entorno = "enumerate" if numerado else "itemize"
            while pila and nivel < len(pila) - 1:
                out.append("  " * (len(pila) - 1) + "\\end{" + pila.pop() + "}")
            if len(pila) == nivel + 1 and pila[-1] != entorno:
                # Same level, different kind (bullets -> numbers): new list
                out.append("  " * (len(pila) - 1) + "\\end{" + pila.pop() + "}")
            while len(pila) < nivel + 1:
                pila.append(entorno)
                out.append("  " * (len(pila) - 1) + "\\begin{" + entorno + "}")
            out.append("  " * len(pila) + "\\item " + texto)
        while pila:
            out.append("  " * (len(pila) - 1) + "\\end{" + pila.pop() + "}")
        return "\n".join(out)

    def tabla(self, tbl) -> str:
        filas = []
        for tr in tbl.iter(W + "tr"):
            filas.append([" ".join(self.runs(p).strip() for p in tc.iter(W + "p")).strip()
                          for tc in tr.findall(W + "tc")])
        if not filas:
            return ""
        n = max(len(f) for f in filas)
        largo = max((len(c) for f in filas for c in f), default=0) > 40
        espec = ("X" if largo else "l") * n
        entorno = "tabularx" if largo else "tabular"
        ancho = "{\\linewidth}" if largo else ""
        lineas = [r"\begin{table}[htbp]", r"  \centering", f"  \\begin{{{entorno}}}{ancho}{{{espec}}}",
                  r"    \toprule"]
        for i, f in enumerate(filas):
            f = (f + [""] * n)[:n]
            if i == 0:
                f = [r"\textbf{" + c + "}" if c else c for c in f]
            lineas.append("    " + " & ".join(f) + r" \\")
            if i == 0:
                lineas.append(r"    \midrule")
        lineas += [r"    \bottomrule", f"  \\end{{{entorno}}}", r"\end{table}"]
        return "\n".join(lineas)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Convierte Markdown o Word a LaTeX con meowTeX.")
    ap.add_argument("entrada", help="archivo .md o .docx (con pandoc: también .odt, .html, .rtf, .epub)")
    ap.add_argument("-o", "--salida", help="archivo .tex o carpeta de salida")
    ap.add_argument("--idioma", default="auto", help="es, en, pt, fr, de, it, ca... o auto")
    ap.add_argument("--clase", choices=["article", "report"], default="article")
    ap.add_argument("--portada", action="store_true", help="portada e índice en lugar de cabecera")
    ap.add_argument("--citas", help="norma de citas para meowtex (apa, ieee...)")
    ap.add_argument("--motor", choices=["auto", "pandoc", "interno"], default="auto")
    ap.add_argument("--compilar", action="store_true", help="compila el resultado con scripts/compilar.py")
    ap.add_argument("--mensajes", choices=sorted(UI), default="es")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    ui = UI[args.mensajes]

    entrada = Path(args.entrada).resolve()
    res = {"ok": False, "entrada": str(entrada), "avisos": []}

    def fin(codigo: int, error: str | None = None) -> int:
        if error:
            res["error"] = error
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif error:
            print(error, file=sys.stderr)
        return codigo

    if not entrada.exists():
        return fin(2, ui["no_existe"].format(f=entrada))
    ext = entrada.suffix.lower()
    hay_pandoc = shutil.which("pandoc") is not None
    motor = args.motor
    if motor == "auto":
        motor = "pandoc" if hay_pandoc else "interno"
    if motor == "pandoc" and not hay_pandoc:
        return fin(2, ui["sin_pandoc"].format(ext=ext))
    if motor == "interno" and ext not in (".md", ".markdown", ".txt", ".docx"):
        return fin(2, ui["sin_pandoc"].format(ext=ext) if ext in (".odt", ".html", ".htm", ".rtf", ".epub")
                   else ui["formato"].format(ext=ext))

    if args.salida:
        destino = Path(args.salida).resolve()
        if destino.suffix != ".tex":
            destino = destino / (entrada.stem + ".tex")
    else:
        destino = entrada.with_suffix(".tex")
    destino.parent.mkdir(parents=True, exist_ok=True)
    salida_dir = destino.parent

    avisos: list[str] = []
    try:
        if motor == "pandoc":
            cuerpo, meta, idioma_doc, texto = con_pandoc(entrada, salida_dir, args, avisos, ui)
        elif ext == ".docx":
            conv = Docx(entrada, salida_dir, avisos, ui, args.clase)
            cuerpo, meta = conv.convertir()
            idioma_doc, texto = "", re.sub(r"\\[a-zA-Z]+|[{}]", " ", cuerpo)
        else:
            md = Markdown(entrada.parent, avisos, ui, args.clase)
            cuerpo, meta = md.convertir(entrada.read_text(encoding="utf-8"))
            if md.html:
                avisos.append(ui["html"].format(n=md.html))
            idioma_doc = normalizar_idioma(meta.pop("lang", ""))
            texto = re.sub(r"\\[a-zA-Z]+|[{}]", " ", cuerpo)
    except (RuntimeError, zipfile.BadZipFile, ET.ParseError) as e:
        return fin(1, ui["fallo_pandoc"].format(e=e) if motor == "pandoc" else str(e))

    detectado = False
    if args.idioma != "auto":
        idioma = args.idioma
    elif idioma_doc:
        idioma = idioma_doc
    else:
        idioma, detectado = detectar_idioma(texto), True
    meta["origen"] = entrada.name
    destino.write_text(documento(cuerpo, meta, idioma, args, set()), encoding="utf-8")

    res.update({"ok": True, "tex": str(destino), "motor": motor, "idioma": idioma,
                "idioma_detectado": detectado, "avisos": avisos})
    img = salida_dir / "img"
    if img.is_dir() and any(img.iterdir()):
        res["imagenes"] = str(img)
    if not args.json:
        print(ui["motor"].format(m=motor))
        print(ui["idioma"].format(i=idioma, auto=ui["detectado"] if detectado else ""))
        if "imagenes" in res:
            print(ui["imagenes"].format(d=img))
        for a in avisos:
            print(ui["aviso"].format(t=a))
        print(ui["ok"].format(f=destino))
        print(ui["revisar"])

    if args.compilar:
        if not args.json:
            print(ui["compilando"])
        cmd = [sys.executable, str(RAIZ / "scripts" / "compilar.py"), str(destino),
               "--mensajes", args.mensajes]
        if args.json:
            cmd.append("--json")
        r = subprocess.run(cmd, capture_output=args.json, text=True)
        if args.json:
            try:
                res["compilacion"] = json.loads(r.stdout)
            except json.JSONDecodeError:
                res["compilacion"] = {"ok": False, "salida": r.stdout[-2000:]}
        if r.returncode != 0:
            res["ok"] = False
            return fin(1)
    return fin(0)


if __name__ == "__main__":
    sys.exit(main())
