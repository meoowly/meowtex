#!/usr/bin/env python3
"""meowTeX · everyday PDF operations, with clear messages.

  scripts/pdf.py info document.pdf
  scripts/pdf.py unir a.pdf b.pdf c.pdf -o all.pdf
  scripts/pdf.py extraer thesis.pdf 1-3,7,10-z -o excerpt.pdf
  scripts/pdf.py dividir book.pdf [--cada 10] [-o folder/]
  scripts/pdf.py rotar scan.pdf 90 [--paginas 2,4]
  scripts/pdf.py comprimir report.pdf [--calidad pantalla|ebook|imprenta|alta] [--web]
  scripts/pdf.py proteger contract.pdf --clave SECRET [--sin-imprimir] [--sin-copiar] [--sin-modificar]
  scripts/pdf.py desproteger contract.pdf --clave SECRET
  scripts/pdf.py sellar report.pdf --texto BORRADOR [--color gris|rojo|azul] [--opacidad 0.15]
  scripts/pdf.py pdfa thesis.pdf [--nivel 2b]

Every command accepts -o (output; by default <name>-<command>.pdf next to
the input, never overwriting it), --json and --mensajes es|en|pt.

Pages use qpdf's syntax: 1-3,7,10-z (z is the last page, r1 also the last,
r2 the one before...). Passwords can also be given in MEOW_PDF_CLAVE; they
are passed to qpdf through a private temporary file, not on the command line.

Tools: qpdf (all but compression and PDF/A), Ghostscript (comprimir, pdfa),
poppler-utils (info; unir/extraer/dividir also work with it when qpdf is
missing), pdfLaTeX (sellar).
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import escapar  # noqa: E402

UI = {
    "es": {"no_existe": "No existe {x}.",
           "falta": "Falta {h}. Instálalo: {como}.",
           "misma": "La salida no puede ser el mismo archivo que la entrada.",
           "paginas": "Páginas no válidas: {x}. Ejemplos: 1-3,7  ·  5-z  ·  r1 (la última).",
           "cifrado": "{x} está protegido con contraseña: usa desproteger --clave primero.",
           "clave_mal": "La contraseña no es correcta.",
           "sin_clave": "Falta la contraseña: --clave o la variable MEOW_PDF_CLAVE.",
           "fallo": "{h} falló:\n{e}",
           "unir": "PDF unido: {pdf} ({n} páginas de {k} archivos).",
           "extraer": "Páginas extraídas: {pdf} ({n} páginas).",
           "dividir": "{k} archivos en {dir}.",
           "rotar": "PDF girado: {pdf}.",
           "comprimir": "PDF comprimido: {pdf} ({antes} → {despues}, {pct} menos).",
           "no_reduce": "No se pudo reducir más: {pdf} es una copia optimizada sin pérdida ({antes} → {despues}).",
           "proteger": "PDF protegido (AES-256): {pdf}.",
           "propietario": "Contraseña de propietario (para quitar las restricciones): {clave}",
           "desproteger": "PDF sin contraseña: {pdf}.",
           "sellar": "PDF sellado con «{texto}»: {pdf}.",
           "pdfa": "PDF/A-{nivel}: {pdf}. Compruébalo con veraPDF si es para un depósito oficial.",
           "icc": "No encuentro el perfil de color srgb.icc de Ghostscript.",
           "info_cab": "{pdf}: {paginas} páginas, {tam}, PDF {version}"},
    "en": {"no_existe": "{x} does not exist.",
           "falta": "{h} is missing. Install it: {como}.",
           "misma": "The output cannot be the same file as the input.",
           "paginas": "Invalid pages: {x}. Examples: 1-3,7  ·  5-z  ·  r1 (the last one).",
           "cifrado": "{x} is password protected: run desproteger --clave first.",
           "clave_mal": "Wrong password.",
           "sin_clave": "Password missing: --clave or the MEOW_PDF_CLAVE variable.",
           "fallo": "{h} failed:\n{e}",
           "unir": "Merged PDF: {pdf} ({n} pages from {k} files).",
           "extraer": "Extracted pages: {pdf} ({n} pages).",
           "dividir": "{k} files in {dir}.",
           "rotar": "Rotated PDF: {pdf}.",
           "comprimir": "Compressed PDF: {pdf} ({antes} → {despues}, {pct} smaller).",
           "no_reduce": "Could not reduce it further: {pdf} is a lossless optimised copy ({antes} → {despues}).",
           "proteger": "Protected PDF (AES-256): {pdf}.",
           "propietario": "Owner password (to lift the restrictions): {clave}",
           "desproteger": "PDF without password: {pdf}.",
           "sellar": "PDF stamped with “{texto}”: {pdf}.",
           "pdfa": "PDF/A-{nivel}: {pdf}. Check it with veraPDF if it goes to an official repository.",
           "icc": "Ghostscript's srgb.icc colour profile was not found.",
           "info_cab": "{pdf}: {paginas} pages, {tam}, PDF {version}"},
    "pt": {"no_existe": "{x} não existe.",
           "falta": "Falta o {h}. Instale-o: {como}.",
           "misma": "A saída não pode ser o mesmo ficheiro que a entrada.",
           "paginas": "Páginas inválidas: {x}. Exemplos: 1-3,7  ·  5-z  ·  r1 (a última).",
           "cifrado": "{x} está protegido por senha: use desproteger --clave primeiro.",
           "clave_mal": "A senha não está correta.",
           "sin_clave": "Falta a senha: --clave ou a variável MEOW_PDF_CLAVE.",
           "fallo": "O {h} falhou:\n{e}",
           "unir": "PDF unido: {pdf} ({n} páginas de {k} ficheiros).",
           "extraer": "Páginas extraídas: {pdf} ({n} páginas).",
           "dividir": "{k} ficheiros em {dir}.",
           "rotar": "PDF rodado: {pdf}.",
           "comprimir": "PDF comprimido: {pdf} ({antes} → {despues}, {pct} menos).",
           "no_reduce": "Não foi possível reduzir mais: {pdf} é uma cópia otimizada sem perdas ({antes} → {despues}).",
           "proteger": "PDF protegido (AES-256): {pdf}.",
           "propietario": "Senha de proprietário (para retirar as restrições): {clave}",
           "desproteger": "PDF sem senha: {pdf}.",
           "sellar": "PDF carimbado com «{texto}»: {pdf}.",
           "pdfa": "PDF/A-{nivel}: {pdf}. Verifique-o com o veraPDF se for para um repositório oficial.",
           "icc": "Não encontro o perfil de cor srgb.icc do Ghostscript.",
           "info_cab": "{pdf}: {paginas} páginas, {tam}, PDF {version}"},
}

INSTALAR = {"qpdf": "apt install qpdf · brew install qpdf · choco install qpdf",
            "gs": "apt install ghostscript · brew install ghostscript",
            "pdfinfo": "apt install poppler-utils · brew install poppler",
            "pdflatex": "TeX Live"}

# Ghostscript presets: screen ~72 dpi images, ebook ~150, printer and prepress ~300.
CALIDAD = {"pantalla": "/screen", "ebook": "/ebook", "imprenta": "/printer", "alta": "/prepress"}
COLORES = {"gris": "black!60", "rojo": "red!75!black", "azul": "blue!60!black"}


class Fallo(Exception):
    def __init__(self, msg: str, codigo: int = 1):
        super().__init__(msg)
        self.codigo = codigo


def idioma(forzado: str | None) -> str:
    if forzado:
        return forzado
    lang = (os.environ.get("MEOW_LANG") or os.environ.get("LANG") or "es")[:2].lower()
    return lang if lang in UI else "es"


class Herramientas:
    def __init__(self, ui: dict):
        self.ui = ui

    def exigir(self, h: str) -> str:
        ruta = shutil.which(h)
        if not ruta:
            raise Fallo(self.ui["falta"].format(h=h, como=INSTALAR.get(h, h)), 2)
        return ruta

    def correr(self, cmd: list[str], nombre: str, ok=(0,)) -> subprocess.CompletedProcess:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                           errors="replace")
        if p.returncode not in ok:
            err = (p.stderr or p.stdout).strip()
            if "invalid password" in err.lower():
                raise Fallo(self.ui["clave_mal"])
            raise Fallo(self.ui["fallo"].format(h=nombre, e=err[-1500:]))
        return p


def tam(n: int) -> str:
    for unidad in ("B", "KB", "MB", "GB"):
        if n < 1024 or unidad == "GB":
            return f"{n:.0f} {unidad}" if unidad == "B" else f"{n:.1f} {unidad}"
        n /= 1024
    return str(n)


def info_pdf(pdf: Path) -> dict:
    """pdfinfo as a dict (pages, size, version, encrypted, form, tagged...)."""
    datos = {"archivo": str(pdf), "bytes": pdf.stat().st_size}
    if shutil.which("pdfinfo"):
        p = subprocess.run(["pdfinfo", str(pdf)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, errors="replace")
        if "password" in p.stderr.lower():
            # Opening needs a password: pdfinfo cannot read anything else.
            datos.update(cifrado=True, paginas=0)
            return datos
        campos = {}
        for linea in p.stdout.splitlines():
            if ":" in linea:
                k, v = linea.split(":", 1)
                campos[k.strip()] = v.strip()
        datos.update(
            paginas=int(campos.get("Pages", "0") or 0),
            version=campos.get("PDF version", "?"),
            tamano_pagina=campos.get("Page size", ""),
            cifrado=campos.get("Encrypted", "no").startswith("yes"),
            formulario=campos.get("Form", "none") not in ("none", ""),
            etiquetado=campos.get("Tagged", "no") == "yes",
            titulo=campos.get("Title", ""),
            autor=campos.get("Author", ""),
            productor=campos.get("Producer", ""))
    elif shutil.which("qpdf"):
        p = subprocess.run(["qpdf", "--show-npages", str(pdf)], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, text=True)
        datos["paginas"] = int(p.stdout.strip() or 0)
    return datos


def cifrado(pdf: Path) -> bool:
    if shutil.which("qpdf"):
        # 0: a password is needed to open it; 2: not encrypted; 3: only
        # permission restrictions, which qpdf can work with.
        return subprocess.run(["qpdf", "--requires-password", str(pdf)]).returncode == 0
    return bool(info_pdf(pdf).get("cifrado"))


def puntos_pagina(pdf: Path) -> tuple[float, float]:
    """Width and height of page 1 in PostScript points (rotation applied)."""
    p = subprocess.run(["pdfinfo", "-f", "1", "-l", "1", str(pdf)], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, text=True, errors="replace")
    m = re.search(r"Page\s+1 size:\s*([\d.]+) x ([\d.]+)", p.stdout)
    r = re.search(r"Page\s+1 rot:\s*(\d+)", p.stdout)
    w, h = (float(m.group(1)), float(m.group(2))) if m else (595.28, 841.89)
    if r and int(r.group(1)) % 180 == 90:
        w, h = h, w
    return w, h


def comprobar_paginas(texto: str, ui: dict) -> str:
    texto = texto.replace(" ", "")
    if not re.fullmatch(r"(r?\d+|z)(-(r?\d+|z))?(,(r?\d+|z)(-(r?\d+|z))?)*", texto):
        raise Fallo(ui["paginas"].format(x=texto), 2)
    return texto


class ArchivoArgs:
    """qpdf @file with arguments that must not appear in the process list."""

    def __init__(self, args: list[str]):
        fd, self.ruta = tempfile.mkstemp(prefix="meow-", suffix=".args")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("\n".join(args) + "\n")
        os.chmod(self.ruta, 0o600)

    def __enter__(self):
        return "@" + self.ruta

    def __exit__(self, *exc):
        try:
            os.unlink(self.ruta)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def cmd_info(a, ui, h, res):
    d = info_pdf(a.entrada[0])
    res.update(d)
    lineas = [ui["info_cab"].format(pdf=a.entrada[0].name, paginas=d.get("paginas", "?"),
                                    tam=tam(d["bytes"]), version=d.get("version", "?"))]
    for k in ("tamano_pagina", "titulo", "autor", "productor"):
        if d.get(k):
            lineas.append(f"  {k}: {d[k]}")
    for k in ("cifrado", "formulario", "etiquetado"):
        if k in d:
            lineas.append(f"  {k}: {'sí' if d[k] else 'no'}")
    return "\n".join(lineas)


def cmd_unir(a, ui, h, res):
    salida = a.salida
    if shutil.which("qpdf"):
        h.correr(["qpdf", "--empty", "--pages", *map(str, a.entrada), "--", str(salida)], "qpdf")
    else:
        h.exigir("pdfunite")
        h.correr(["pdfunite", *map(str, a.entrada), str(salida)], "pdfunite")
    n = info_pdf(salida).get("paginas", 0)
    res.update(pdf=str(salida), paginas=n)
    return ui["unir"].format(pdf=salida, n=n, k=len(a.entrada))


def cmd_extraer(a, ui, h, res):
    rango = comprobar_paginas(a.paginas, ui)
    entrada, salida = a.entrada[0], a.salida
    if shutil.which("qpdf"):
        h.correr(["qpdf", str(entrada), "--pages", ".", rango, "--", str(salida)], "qpdf")
    else:
        # poppler fallback: one file per page, then join them
        total = info_pdf(entrada).get("paginas", 0)
        paginas = expandir(rango, total, ui)
        with tempfile.TemporaryDirectory() as tmp:
            partes = []
            for i in paginas:
                parte = Path(tmp) / f"p{i}.pdf"
                h.correr(["pdfseparate", "-f", str(i), "-l", str(i), str(entrada), str(parte)], "pdfseparate")
                partes.append(str(parte))
            h.correr(["pdfunite", *partes, str(salida)], "pdfunite")
    n = info_pdf(salida).get("paginas", 0)
    res.update(pdf=str(salida), paginas=n)
    return ui["extraer"].format(pdf=salida, n=n)


def expandir(rango: str, total: int, ui: dict) -> list[int]:
    def num(x: str) -> int:
        if x == "z":
            return total
        if x.startswith("r"):
            return total - int(x[1:]) + 1
        return int(x)
    paginas = []
    for parte in rango.split(","):
        ab = parte.split("-")
        i, j = num(ab[0]), num(ab[-1])
        if not (1 <= i <= total and 1 <= j <= total):
            raise Fallo(ui["paginas"].format(x=rango), 2)
        paginas.extend(range(i, j + 1) if i <= j else range(i, j - 1, -1))
    return paginas


def cmd_dividir(a, ui, h, res):
    entrada = a.entrada[0]
    carpeta = Path(a.salida_dir) if a.salida_dir else entrada.with_name(entrada.stem + "-partes")
    carpeta.mkdir(parents=True, exist_ok=True)
    patron = carpeta / f"{entrada.stem}-%d.pdf"
    if shutil.which("qpdf"):
        h.correr(["qpdf", f"--split-pages={a.cada}", str(entrada), str(carpeta / f"{entrada.stem}.pdf")], "qpdf")
    else:
        if a.cada != 1:
            h.exigir("qpdf")
        h.correr(["pdfseparate", str(entrada), str(patron)], "pdfseparate")
    archivos = sorted(str(p) for p in carpeta.glob(f"{entrada.stem}-*.pdf"))
    res.update(archivos=archivos, carpeta=str(carpeta))
    return ui["dividir"].format(k=len(archivos), dir=carpeta)


def cmd_rotar(a, ui, h, res):
    h.exigir("qpdf")
    angulo = a.grados % 360
    if angulo not in (0, 90, 180, 270):
        raise Fallo("90, 180, 270, -90", 2)
    rango = comprobar_paginas(a.paginas, ui) if a.paginas else "1-z"
    h.correr(["qpdf", str(a.entrada[0]), f"--rotate=+{angulo}:{rango}", "--", str(a.salida)], "qpdf")
    res.update(pdf=str(a.salida))
    return ui["rotar"].format(pdf=a.salida)


def cmd_comprimir(a, ui, h, res):
    entrada, salida = a.entrada[0], a.salida
    antes = entrada.stat().st_size
    gs = shutil.which("gs") or shutil.which("gswin64c")
    if not gs and not shutil.which("qpdf"):
        h.exigir("gs")
    candidato = None
    with tempfile.TemporaryDirectory() as tmp:
        if gs:
            candidato = Path(tmp) / "gs.pdf"
            h.correr([gs, "-q", "-dBATCH", "-dNOPAUSE", "-dSAFER", "-sDEVICE=pdfwrite",
                      "-dCompatibilityLevel=1.6", f"-dPDFSETTINGS={CALIDAD[a.calidad]}",
                      "-dDetectDuplicateImages=true", "-dCompressFonts=true",
                      f"-sOutputFile={candidato}", str(entrada)], "Ghostscript")
        # Lossless pass (object streams, recompressed streams), also on the
        # Ghostscript result; --linearize makes the first page show sooner
        # when the PDF is opened from the web.
        if shutil.which("qpdf"):
            base = candidato if candidato and candidato.stat().st_size < antes else entrada
            sin_perdida = Path(tmp) / "qpdf.pdf"
            cmd = ["qpdf", str(base), "--object-streams=generate", "--compress-streams=y",
                   "--recompress-flate", "--compression-level=9"]
            if a.web:
                cmd.append("--linearize")
            h.correr(cmd + ["--", str(sin_perdida)], "qpdf", ok=(0, 3))
            if not candidato or sin_perdida.stat().st_size < candidato.stat().st_size or a.web:
                candidato = sin_perdida
        despues = candidato.stat().st_size
        if despues >= antes:
            # Never hand back something bigger than what came in.
            shutil.copy2(entrada, salida)
            res.update(pdf=str(salida), antes=antes, despues=antes, reducido=False)
            return ui["no_reduce"].format(pdf=salida, antes=tam(antes), despues=tam(antes))
        shutil.copy2(candidato, salida)
    pct = f"{100 * (antes - despues) / antes:.0f} %"
    res.update(pdf=str(salida), antes=antes, despues=despues, reducido=True)
    return ui["comprimir"].format(pdf=salida, antes=tam(antes), despues=tam(despues), pct=pct)


def clave(a, ui) -> str:
    c = a.clave or os.environ.get("MEOW_PDF_CLAVE", "")
    if not c:
        raise Fallo(ui["sin_clave"], 2)
    return c


def cmd_proteger(a, ui, h, res):
    h.exigir("qpdf")
    usuario = clave(a, ui)
    restringe = a.sin_imprimir or a.sin_copiar or a.sin_modificar
    # With restrictions, the owner password must differ from the user one,
    # otherwise opening the file with it lifts every restriction.
    propietario = a.clave_propietario or (secrets.token_urlsafe(12) if restringe else usuario)
    opciones = ["--encrypt", usuario, propietario, "256"]
    if a.sin_imprimir:
        opciones.append("--print=none")
    if a.sin_copiar:
        opciones.append("--extract=n")
    if a.sin_modificar:
        opciones += ["--modify=none", "--annotate=n", "--form=n", "--assemble=n"]
    opciones.append("--")
    with ArchivoArgs(opciones) as argumentos:
        h.correr(["qpdf", str(a.entrada[0]), argumentos, str(a.salida)], "qpdf")
    res.update(pdf=str(a.salida), restricciones=bool(restringe))
    msg = ui["proteger"].format(pdf=a.salida)
    if restringe and not a.clave_propietario:
        res["clave_propietario"] = propietario
        msg += "\n" + ui["propietario"].format(clave=propietario)
    return msg


def cmd_desproteger(a, ui, h, res):
    h.exigir("qpdf")
    with ArchivoArgs([f"--password={clave(a, ui)}", "--decrypt"]) as argumentos:
        h.correr(["qpdf", argumentos, str(a.entrada[0]), str(a.salida)], "qpdf")
    res.update(pdf=str(a.salida))
    return ui["desproteger"].format(pdf=a.salida)


def cmd_sellar(a, ui, h, res):
    h.exigir("qpdf")
    pdflatex = h.exigir("pdflatex")
    entrada = a.entrada[0]
    w, alto = puntos_pagina(entrada)
    texto = a.texto.strip()
    # Fit the text along the diagonal: Latin Modern Sans bold is ~0.62 em
    # per character on average.
    diagonal = (w ** 2 + alto ** 2) ** 0.5
    pt = max(18.0, min(130.0, 0.6 * diagonal / (0.62 * max(len(texto), 1))))
    angulo = a.angulo if a.angulo is not None else round(math.degrees(math.atan2(alto, w)))
    color = COLORES.get(a.color, a.color)
    sello = rf"""\documentclass{{article}}
\usepackage[paperwidth={w}bp, paperheight={alto}bp, margin=0pt]{{geometry}}
\usepackage[T1]{{fontenc}}
\usepackage{{lmodern}}
\usepackage{{tikz}}
\pagestyle{{empty}}
\begin{{document}}\noindent
\begin{{tikzpicture}}[remember picture, overlay]
  \node[rotate={angulo}, opacity={a.opacidad}, text={color},
        font=\sffamily\bfseries\fontsize{{{pt:.1f}}}{{{pt * 1.1:.1f}}}\selectfont]
    at (current page.center) {{{escapar(texto)}}};
\end{{tikzpicture}}
\end{{document}}
"""
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "sello.tex").write_text(sello, encoding="utf-8")
        for _ in range(2):  # remember picture needs two runs
            h.correr([pdflatex, "-interaction=nonstopmode", "-halt-on-error",
                      f"-output-directory={tmp}", str(Path(tmp) / "sello.tex")], "pdflatex")
        capa = "--underlay" if a.debajo else "--overlay"
        h.correr(["qpdf", str(entrada), capa, str(Path(tmp) / "sello.pdf"), "--repeat=1", "--",
                  str(a.salida)], "qpdf")
    res.update(pdf=str(a.salida))
    return ui["sellar"].format(pdf=a.salida, texto=texto)


def perfil_srgb() -> str | None:
    candidatos = ["/usr/share/color/icc/ghostscript/srgb.icc"]
    for raiz in ("/usr/share/ghostscript", "/usr/local/share/ghostscript",
                 "/opt/homebrew/share/ghostscript", "C:/Program Files/gs"):
        candidatos += sorted(glob.glob(f"{raiz}/*/iccprofiles/srgb.icc"), reverse=True)
        candidatos += sorted(glob.glob(f"{raiz}/*/Resource/ColorSpace/srgb.icc"), reverse=True)
    for c in candidatos:
        if Path(c).is_file():
            return c
    return None


def cmd_pdfa(a, ui, h, res):
    gs = shutil.which("gs") or shutil.which("gswin64c") or h.exigir("gs")
    icc = perfil_srgb()
    if not icc:
        raise Fallo(ui["icc"], 2)
    parte = a.nivel[0]
    # Output intent with the sRGB profile, as PDF/A requires; written here
    # rather than taken from Ghostscript's sample file so no editing is needed.
    definicion = f"""%!
/ICCProfile ({icc}) def
[/_objdef {{icc_PDFA}} /type /stream /OBJ pdfmark
[{{icc_PDFA}} << /N 3 >> /PUT pdfmark
[{{icc_PDFA}} ICCProfile (r) file /PUT pdfmark
[/_objdef {{OutputIntent_PDFA}} /type /dict /OBJ pdfmark
[{{OutputIntent_PDFA}} << /Type /OutputIntent /S /GTS_PDFA1
  /DestOutputProfile {{icc_PDFA}} /OutputConditionIdentifier (sRGB) >> /PUT pdfmark
[{{Catalog}} << /OutputIntents [ {{OutputIntent_PDFA}} ] >> /PUT pdfmark
"""
    with tempfile.TemporaryDirectory() as tmp:
        ps = Path(tmp) / "pdfa.ps"
        ps.write_text(definicion, encoding="latin-1")
        h.correr([gs, "-q", "-dBATCH", "-dNOPAUSE", "-dNOOUTERSAVE", f"-dPDFA={parte}",
                  "-dPDFACompatibilityPolicy=1", "-sColorConversionStrategy=RGB",
                  "-sDEVICE=pdfwrite", f"--permit-file-read={icc}",
                  f"-sOutputFile={a.salida}", str(ps), str(a.entrada[0])], "Ghostscript")
    res.update(pdf=str(a.salida), nivel=a.nivel)
    return ui["pdfa"].format(pdf=a.salida, nivel=a.nivel.upper())


COMANDOS = {"info": cmd_info, "unir": cmd_unir, "extraer": cmd_extraer, "dividir": cmd_dividir,
            "rotar": cmd_rotar, "comprimir": cmd_comprimir, "proteger": cmd_proteger,
            "desproteger": cmd_desproteger, "sellar": cmd_sellar, "pdfa": cmd_pdfa}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="meowTeX · operaciones con PDF")
    comun = argparse.ArgumentParser(add_help=False)
    comun.add_argument("-o", "--salida")
    comun.add_argument("--json", action="store_true")
    comun.add_argument("--mensajes", choices=sorted(UI))
    sub = ap.add_subparsers(dest="comando", required=True)

    s = sub.add_parser("info", parents=[comun]); s.add_argument("entrada", nargs=1)
    s = sub.add_parser("unir", parents=[comun]); s.add_argument("entrada", nargs="+")
    s = sub.add_parser("extraer", parents=[comun])
    s.add_argument("entrada", nargs=1); s.add_argument("paginas")
    s = sub.add_parser("dividir", parents=[comun])
    s.add_argument("entrada", nargs=1); s.add_argument("--cada", type=int, default=1)
    s = sub.add_parser("rotar", parents=[comun])
    s.add_argument("entrada", nargs=1); s.add_argument("grados", type=int)
    s.add_argument("--paginas")
    s = sub.add_parser("comprimir", parents=[comun])
    s.add_argument("entrada", nargs=1)
    s.add_argument("--calidad", choices=sorted(CALIDAD), default="ebook")
    s.add_argument("--web", action="store_true")
    s = sub.add_parser("proteger", parents=[comun])
    s.add_argument("entrada", nargs=1); s.add_argument("--clave")
    s.add_argument("--clave-propietario")
    s.add_argument("--sin-imprimir", action="store_true")
    s.add_argument("--sin-copiar", action="store_true")
    s.add_argument("--sin-modificar", action="store_true")
    s = sub.add_parser("desproteger", parents=[comun])
    s.add_argument("entrada", nargs=1); s.add_argument("--clave")
    s = sub.add_parser("sellar", parents=[comun])
    s.add_argument("entrada", nargs=1); s.add_argument("--texto", required=True)
    s.add_argument("--color", default="gris")
    s.add_argument("--opacidad", type=float, default=0.15)
    s.add_argument("--angulo", type=float)
    s.add_argument("--debajo", action="store_true")
    s = sub.add_parser("pdfa", parents=[comun])
    s.add_argument("entrada", nargs=1)
    s.add_argument("--nivel", choices=["1b", "2b", "3b"], default="2b")

    a = ap.parse_args(argv)
    ui = UI[idioma(a.mensajes)]
    h = Herramientas(ui)
    res: dict = {"ok": False, "comando": a.comando}
    try:
        a.entrada = [Path(e).resolve() for e in a.entrada]
        for e in a.entrada:
            if not e.is_file():
                raise Fallo(ui["no_existe"].format(x=e), 2)
            if a.comando not in ("info", "desproteger") and cifrado(e):
                raise Fallo(ui["cifrado"].format(x=e.name), 2)
        a.salida_dir = None
        if a.comando == "dividir":
            a.salida_dir = Path(a.salida).resolve() if a.salida else None
        elif a.comando != "info":
            primero = a.entrada[0]
            sufijo = {"unir": "unido", "extraer": "extracto", "rotar": "girado",
                      "comprimir": "comprimido", "proteger": "protegido",
                      "desproteger": "sin-clave", "sellar": "sellado", "pdfa": "pdfa"}[a.comando]
            a.salida = Path(a.salida).resolve() if a.salida else primero.with_name(f"{primero.stem}-{sufijo}.pdf")
            if a.salida in a.entrada:
                raise Fallo(ui["misma"], 2)
            a.salida.parent.mkdir(parents=True, exist_ok=True)
        msg = COMANDOS[a.comando](a, ui, h, res)
        res["ok"] = True
        res["mensaje"] = msg
        codigo = 0
    except Fallo as f:
        res["mensaje"] = str(f)
        msg, codigo = str(f), f.codigo
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(msg, file=sys.stderr if codigo else sys.stdout)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
