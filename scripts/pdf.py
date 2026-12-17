#!/usr/bin/env python3
"""meowTeX · everyday PDF operations, with clear messages.

  scripts/pdf.py info document.pdf
  scripts/pdf.py merge a.pdf b.pdf c.pdf -o all.pdf
  scripts/pdf.py extract thesis.pdf 1-3,7,10-z -o excerpt.pdf
  scripts/pdf.py split book.pdf [--every 10] [-o folder/]
  scripts/pdf.py rotate scan.pdf 90 [--pages 2,4]
  scripts/pdf.py compress report.pdf [--quality screen|ebook|printer|high] [--web]
  scripts/pdf.py protect contract.pdf --password SECRET [--no-print] [--no-copy] [--no-modify]
  scripts/pdf.py unprotect contract.pdf --password SECRET
  scripts/pdf.py stamp report.pdf --text BORRADOR [--color gray|red|blue] [--opacity 0.15]
  scripts/pdf.py pdfa thesis.pdf [--level 2b]

Every command accepts -o (output; by default <name>-<command>.pdf next to
the input, never overwriting it), --json and --messages es|en|pt.

Pages use qpdf's syntax: 1-3,7,10-z (z is the last page, r1 also the last,
r2 the one before...). Passwords can also be given in MEOW_PDF_PASSWORD; they
are passed to qpdf through a private temporary file, not on the command line.

Tools: qpdf (all but compression and PDF/A), Ghostscript (compress, pdfa),
poppler-utils (info; merge/extract/split also work with it when qpdf is
missing), pdfLaTeX (stamp).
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
from data import escape  # noqa: E402
from preferences import saved_messages  # noqa: E402

UI = {
    "es": {"not_found": "No existe {x}.",
           "missing": "Falta {h}. Instálalo: {how}.",
           "same_file": "La salida no puede ser el mismo archivo que la entrada.",
           "pages": "Páginas no válidas: {x}. Ejemplos: 1-3,7  ·  5-z  ·  r1 (la última).",
           "encrypted": "{x} está protegido con contraseña: usa desproteger --password primero.",
           "wrong_password": "La contraseña no es correcta.",
           "no_password": "Falta la contraseña: --password o la variable MEOW_PDF_PASSWORD.",
           "failure": "{h} falló:\n{e}",
           "merge": "PDF unido: {pdf} ({n} páginas de {k} archivos).",
           "extract": "Páginas extraídas: {pdf} ({n} páginas).",
           "split": "{k} archivos en {dir}.",
           "rotate": "PDF girado: {pdf}.",
           "compress": "PDF comprimido: {pdf} ({before} → {after}, {pct} menos).",
           "no_reduce": "No se pudo reducir más: {pdf} es una copia optimizada sin pérdida ({before} → {after}).",
           "protect": "PDF protegido (AES-256): {pdf}.",
           "owner": "Contraseña de propietario (para quitar las restricciones): {password}",
           "unprotect": "PDF sin contraseña: {pdf}.",
           "stamp": "PDF sellado con «{text}»: {pdf}.",
           "pdfa": "PDF/A-{level}: {pdf}. Compruébalo con veraPDF si es para un depósito oficial.",
           "icc": "No encuentro el perfil de color srgb.icc de Ghostscript.",
           "info_header": "{pdf}: {pages} páginas, {tam}, PDF {version}"},
    "en": {"not_found": "{x} does not exist.",
           "missing": "{h} is missing. Install it: {how}.",
           "same_file": "The output cannot be the same file as the input.",
           "pages": "Invalid pages: {x}. Examples: 1-3,7  ·  5-z  ·  r1 (the last one).",
           "encrypted": "{x} is password protected: run desproteger --password first.",
           "wrong_password": "Wrong password.",
           "no_password": "Password missing: --password or the MEOW_PDF_PASSWORD variable.",
           "failure": "{h} failed:\n{e}",
           "merge": "Merged PDF: {pdf} ({n} pages from {k} files).",
           "extract": "Extracted pages: {pdf} ({n} pages).",
           "split": "{k} files in {dir}.",
           "rotate": "Rotated PDF: {pdf}.",
           "compress": "Compressed PDF: {pdf} ({before} → {after}, {pct} smaller).",
           "no_reduce": "Could not reduce it further: {pdf} is a lossless optimised copy ({before} → {after}).",
           "protect": "Protected PDF (AES-256): {pdf}.",
           "owner": "Owner password (to lift the restrictions): {password}",
           "unprotect": "PDF without password: {pdf}.",
           "stamp": "PDF stamped with “{text}”: {pdf}.",
           "pdfa": "PDF/A-{level}: {pdf}. Check it with veraPDF if it goes to an official repository.",
           "icc": "Ghostscript's srgb.icc colour profile was not found.",
           "info_header": "{pdf}: {pages} pages, {tam}, PDF {version}"},
    "pt": {"not_found": "{x} não existe.",
           "missing": "Falta o {h}. Instale-o: {how}.",
           "same_file": "A saída não pode ser o mesmo ficheiro que a entrada.",
           "pages": "Páginas inválidas: {x}. Exemplos: 1-3,7  ·  5-z  ·  r1 (a última).",
           "encrypted": "{x} está protegido por senha: use desproteger --password primeiro.",
           "wrong_password": "A senha não está correta.",
           "no_password": "Falta a senha: --password ou a variável MEOW_PDF_PASSWORD.",
           "failure": "O {h} falhou:\n{e}",
           "merge": "PDF unido: {pdf} ({n} páginas de {k} ficheiros).",
           "extract": "Páginas extraídas: {pdf} ({n} páginas).",
           "split": "{k} ficheiros em {dir}.",
           "rotate": "PDF rodado: {pdf}.",
           "compress": "PDF comprimido: {pdf} ({before} → {after}, {pct} menos).",
           "no_reduce": "Não foi possível reduzir mais: {pdf} é uma cópia otimizada sem perdas ({before} → {after}).",
           "protect": "PDF protegido (AES-256): {pdf}.",
           "owner": "Senha de proprietário (para retirar as restrições): {password}",
           "unprotect": "PDF sem senha: {pdf}.",
           "stamp": "PDF carimbado com «{text}»: {pdf}.",
           "pdfa": "PDF/A-{level}: {pdf}. Verifique-o com o veraPDF se for para um repositório oficial.",
           "icc": "Não encontro o perfil de cor srgb.icc do Ghostscript.",
           "info_header": "{pdf}: {pages} páginas, {tam}, PDF {version}"},
}

INSTALL = {"qpdf": "apt install qpdf · brew install qpdf · choco install qpdf",
            "gs": "apt install ghostscript · brew install ghostscript",
            "pdfinfo": "apt install poppler-utils · brew install poppler",
            "pdflatex": "TeX Live"}

# Ghostscript presets: screen ~72 dpi images, ebook ~150, printer and prepress ~300.
QUALITY = {"screen": "/screen", "ebook": "/ebook", "printer": "/printer", "high": "/prepress"}
COLORS = {"gray": "black!60", "red": "red!75!black", "blue": "blue!60!black"}


class Failure(Exception):
    def __init__(self, msg: str, code: int = 1):
        super().__init__(msg)
        self.code = code


def language(forced: str | None) -> str:
    if forced:
        return forced
    lang = (os.environ.get("MEOW_LANG") or saved_messages() or os.environ.get("LANG") or "es")[:2].lower()
    return lang if lang in UI else "es"


class Tools:
    def __init__(self, ui: dict):
        self.ui = ui

    def require(self, h: str) -> str:
        fpath = shutil.which(h)
        if not fpath:
            raise Failure(self.ui["missing"].format(h=h, how=INSTALL.get(h, h)), 2)
        return fpath

    def run(self, cmd: list[str], name: str, ok=(0,)) -> subprocess.CompletedProcess:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                           errors="replace")
        if p.returncode not in ok:
            err = (p.stderr or p.stdout).strip()
            if "invalid password" in err.lower():
                raise Failure(self.ui["wrong_password"])
            raise Failure(self.ui["failure"].format(h=name, e=err[-1500:]))
        return p


def tam(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return str(n)


def info_pdf(pdf: Path) -> dict:
    """pdfinfo as a dict (pages, size, version, encrypted, form, tagged...)."""
    data = {"file": str(pdf), "bytes": pdf.stat().st_size}
    if shutil.which("pdfinfo"):
        p = subprocess.run(["pdfinfo", str(pdf)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, errors="replace")
        if "password" in p.stderr.lower():
            # Opening needs a password: pdfinfo cannot read anything else.
            data.update(encrypted=True, pages=0)
            return data
        fields = {}
        for line in p.stdout.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                fields[k.strip()] = v.strip()
        data.update(
            pages=int(fields.get("Pages", "0") or 0),
            version=fields.get("PDF version", "?"),
            page_size=fields.get("Page size", ""),
            encrypted=fields.get("Encrypted", "no").startswith("yes"),
            form=fields.get("Form", "none") not in ("none", ""),
            tagged=fields.get("Tagged", "no") == "yes",
            title=fields.get("Title", ""),
            author=fields.get("Author", ""),
            producer=fields.get("Producer", ""))
    elif shutil.which("qpdf"):
        p = subprocess.run(["qpdf", "--show-npages", str(pdf)], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, text=True)
        data["pages"] = int(p.stdout.strip() or 0)
    return data


def encrypted(pdf: Path) -> bool:
    if shutil.which("qpdf"):
        # 0: a password is needed to open it; 2: not encrypted; 3: only
        # permission restrictions, which qpdf can work with.
        return subprocess.run(["qpdf", "--requires-password", str(pdf)]).returncode == 0
    return bool(info_pdf(pdf).get("encrypted"))


def page_points(pdf: Path) -> tuple[float, float]:
    """Width and height of page 1 in PostScript points (rotation applied)."""
    p = subprocess.run(["pdfinfo", "-f", "1", "-l", "1", str(pdf)], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, text=True, errors="replace")
    m = re.search(r"Page\s+1 size:\s*([\d.]+) x ([\d.]+)", p.stdout)
    r = re.search(r"Page\s+1 rot:\s*(\d+)", p.stdout)
    w, h = (float(m.group(1)), float(m.group(2))) if m else (595.28, 841.89)
    if r and int(r.group(1)) % 180 == 90:
        w, h = h, w
    return w, h


def check_pages(text: str, ui: dict) -> str:
    text = text.replace(" ", "")
    if not re.fullmatch(r"(r?\d+|z)(-(r?\d+|z))?(,(r?\d+|z)(-(r?\d+|z))?)*", text):
        raise Failure(ui["pages"].format(x=text), 2)
    return text


class ArgsFile:
    """qpdf @file with arguments that must not appear in the process list."""

    def __init__(self, args: list[str]):
        fd, self.fpath = tempfile.mkstemp(prefix="meow-", suffix=".args")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("\n".join(args) + "\n")
        os.chmod(self.fpath, 0o600)

    def __enter__(self):
        return "@" + self.fpath

    def __exit__(self, *exc):
        try:
            os.unlink(self.fpath)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def cmd_info(a, ui, h, res):
    d = info_pdf(a.input[0])
    res.update(d)
    lines = [ui["info_header"].format(pdf=a.input[0].name, pages=d.get("pages", "?"),
                                    tam=tam(d["bytes"]), version=d.get("version", "?"))]
    for k in ("page_size", "title", "author", "producer"):
        if d.get(k):
            lines.append(f"  {k}: {d[k]}")
    for k in ("encrypted", "form", "tagged"):
        if k in d:
            lines.append(f"  {k}: {'sí' if d[k] else 'no'}")
    return "\n".join(lines)


def cmd_merge(a, ui, h, res):
    output = a.output
    if shutil.which("qpdf"):
        h.run(["qpdf", "--empty", "--pages", *map(str, a.input), "--", str(output)], "qpdf")
    else:
        h.require("pdfunite")
        h.run(["pdfunite", *map(str, a.input), str(output)], "pdfunite")
    n = info_pdf(output).get("pages", 0)
    res.update(pdf=str(output), pages=n)
    return ui["merge"].format(pdf=output, n=n, k=len(a.input))


def cmd_extract(a, ui, h, res):
    span = check_pages(a.pages, ui)
    input, output = a.input[0], a.output
    if shutil.which("qpdf"):
        h.run(["qpdf", str(input), "--pages", ".", span, "--", str(output)], "qpdf")
    else:
        # poppler fallback: one file per page, then join them
        total = info_pdf(input).get("pages", 0)
        pages = expand(span, total, ui)
        with tempfile.TemporaryDirectory() as tmp:
            parts = []
            for i in pages:
                part = Path(tmp) / f"p{i}.pdf"
                h.run(["pdfseparate", "-f", str(i), "-l", str(i), str(input), str(part)], "pdfseparate")
                parts.append(str(part))
            h.run(["pdfunite", *parts, str(output)], "pdfunite")
    n = info_pdf(output).get("pages", 0)
    res.update(pdf=str(output), pages=n)
    return ui["extract"].format(pdf=output, n=n)


def expand(span: str, total: int, ui: dict) -> list[int]:
    def num(x: str) -> int:
        if x == "z":
            return total
        if x.startswith("r"):
            return total - int(x[1:]) + 1
        return int(x)
    pages = []
    for part in span.split(","):
        ab = part.split("-")
        i, j = num(ab[0]), num(ab[-1])
        if not (1 <= i <= total and 1 <= j <= total):
            raise Failure(ui["pages"].format(x=span), 2)
        pages.extend(range(i, j + 1) if i <= j else range(i, j - 1, -1))
    return pages


def cmd_split(a, ui, h, res):
    input = a.input[0]
    folder = Path(a.output_dir) if a.output_dir else input.with_name(input.stem + "-partes")
    folder.mkdir(parents=True, exist_ok=True)
    pattern = folder / f"{input.stem}-%d.pdf"
    if shutil.which("qpdf"):
        h.run(["qpdf", f"--split-pages={a.every}", str(input), str(folder / f"{input.stem}.pdf")], "qpdf")
    else:
        if a.every != 1:
            h.require("qpdf")
        h.run(["pdfseparate", str(input), str(pattern)], "pdfseparate")
    files = sorted(str(p) for p in folder.glob(f"{input.stem}-*.pdf"))
    res.update(files=files, folder=str(folder))
    return ui["split"].format(k=len(files), dir=folder)


def cmd_rotate(a, ui, h, res):
    h.require("qpdf")
    angle = a.degrees % 360
    if angle not in (0, 90, 180, 270):
        raise Failure("90, 180, 270, -90", 2)
    span = check_pages(a.pages, ui) if a.pages else "1-z"
    h.run(["qpdf", str(a.input[0]), f"--rotate=+{angle}:{span}", "--", str(a.output)], "qpdf")
    res.update(pdf=str(a.output))
    return ui["rotate"].format(pdf=a.output)


def cmd_compress(a, ui, h, res):
    input, output = a.input[0], a.output
    before = input.stat().st_size
    gs = shutil.which("gs") or shutil.which("gswin64c")
    if not gs and not shutil.which("qpdf"):
        h.require("gs")
    candidate = None
    with tempfile.TemporaryDirectory() as tmp:
        if gs:
            candidate = Path(tmp) / "gs.pdf"
            h.run([gs, "-q", "-dBATCH", "-dNOPAUSE", "-dSAFER", "-sDEVICE=pdfwrite",
                      "-dCompatibilityLevel=1.6", f"-dPDFSETTINGS={QUALITY[a.quality]}",
                      "-dDetectDuplicateImages=true", "-dCompressFonts=true",
                      f"-sOutputFile={candidate}", str(input)], "Ghostscript")
        # Lossless pass (object streams, recompressed streams), also on the
        # Ghostscript result; --linearize makes the first page show sooner
        # when the PDF is opened from the web.
        if shutil.which("qpdf"):
            base = candidate if candidate and candidate.stat().st_size < before else input
            lossless = Path(tmp) / "qpdf.pdf"
            cmd = ["qpdf", str(base), "--object-streams=generate", "--compress-streams=y",
                   "--recompress-flate", "--compression-level=9"]
            if a.web:
                cmd.append("--linearize")
            h.run(cmd + ["--", str(lossless)], "qpdf", ok=(0, 3))
            if not candidate or lossless.stat().st_size < candidate.stat().st_size or a.web:
                candidate = lossless
        after = candidate.stat().st_size
        if after >= before:
            # Never hand back something bigger than what came in.
            shutil.copy2(input, output)
            res.update(pdf=str(output), before=before, after=before, reduced=False)
            return ui["no_reduce"].format(pdf=output, before=tam(before), after=tam(before))
        shutil.copy2(candidate, output)
    pct = f"{100 * (before - after) / before:.0f} %"
    res.update(pdf=str(output), before=before, after=after, reduced=True)
    return ui["compress"].format(pdf=output, before=tam(before), after=tam(after), pct=pct)


def password(a, ui) -> str:
    c = a.password or os.environ.get("MEOW_PDF_PASSWORD", "")
    if not c:
        raise Failure(ui["no_password"], 2)
    return c


def cmd_protect(a, ui, h, res):
    h.require("qpdf")
    user = password(a, ui)
    restricts = a.no_print or a.no_copy or a.no_modify
    # With restrictions, the owner password must differ from the user one,
    # otherwise opening the file with it lifts every restriction.
    owner = a.owner_password or (secrets.token_urlsafe(12) if restricts else user)
    options = ["--encrypt", user, owner, "256"]
    if a.no_print:
        options.append("--print=none")
    if a.no_copy:
        options.append("--extract=n")
    if a.no_modify:
        options += ["--modify=none", "--annotate=n", "--form=n", "--assemble=n"]
    options.append("--")
    with ArgsFile(options) as arguments:
        h.run(["qpdf", str(a.input[0]), arguments, str(a.output)], "qpdf")
    res.update(pdf=str(a.output), restrictions=bool(restricts))
    msg = ui["protect"].format(pdf=a.output)
    if restricts and not a.owner_password:
        res["owner_password"] = owner
        msg += "\n" + ui["owner"].format(password=owner)
    return msg


def cmd_unprotect(a, ui, h, res):
    h.require("qpdf")
    with ArgsFile([f"--password={password(a, ui)}", "--decrypt"]) as arguments:
        h.run(["qpdf", arguments, str(a.input[0]), str(a.output)], "qpdf")
    res.update(pdf=str(a.output))
    return ui["unprotect"].format(pdf=a.output)


def cmd_stamp(a, ui, h, res):
    h.require("qpdf")
    pdflatex = h.require("pdflatex")
    input = a.input[0]
    w, height = page_points(input)
    text = a.text.strip()
    # Fit the text along the diagonal: Latin Modern Sans bold is ~0.62 em
    # per character on average.
    diagonal = (w ** 2 + height ** 2) ** 0.5
    pt = max(18.0, min(130.0, 0.6 * diagonal / (0.62 * max(len(text), 1))))
    angle = a.angle if a.angle is not None else round(math.degrees(math.atan2(height, w)))
    color = COLORS.get(a.color, a.color)
    stamp = rf"""\documentclass{{article}}
\usepackage[paperwidth={w}bp, paperheight={height}bp, margin=0pt]{{geometry}}
\usepackage[T1]{{fontenc}}
\usepackage{{lmodern}}
\usepackage{{tikz}}
\pagestyle{{empty}}
\begin{{document}}\noindent
\begin{{tikzpicture}}[remember picture, overlay]
  \node[rotate={angle}, opacity={a.opacity}, text={color},
        font=\sffamily\bfseries\fontsize{{{pt:.1f}}}{{{pt * 1.1:.1f}}}\selectfont]
    at (current page.center) {{{escape(text)}}};
\end{{tikzpicture}}
\end{{document}}
"""
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "sello.tex").write_text(stamp, encoding="utf-8")
        for _ in range(2):  # remember picture needs two runs
            h.run([pdflatex, "-interaction=nonstopmode", "-halt-on-error",
                      f"-output-directory={tmp}", str(Path(tmp) / "sello.tex")], "pdflatex")
        layer = "--underlay" if a.below else "--overlay"
        h.run(["qpdf", str(input), layer, str(Path(tmp) / "sello.pdf"), "--repeat=1", "--",
                  str(a.output)], "qpdf")
    res.update(pdf=str(a.output))
    return ui["stamp"].format(pdf=a.output, text=text)


def profile_srgb() -> str | None:
    candidates = ["/usr/share/color/icc/ghostscript/srgb.icc"]
    for root in ("/usr/share/ghostscript", "/usr/local/share/ghostscript",
                 "/opt/homebrew/share/ghostscript", "C:/Program Files/gs"):
        candidates += sorted(glob.glob(f"{root}/*/iccprofiles/srgb.icc"), reverse=True)
        candidates += sorted(glob.glob(f"{root}/*/Resource/ColorSpace/srgb.icc"), reverse=True)
    for c in candidates:
        if Path(c).is_file():
            return c
    return None


def cmd_pdfa(a, ui, h, res):
    gs = shutil.which("gs") or shutil.which("gswin64c") or h.require("gs")
    icc = profile_srgb()
    if not icc:
        raise Failure(ui["icc"], 2)
    part = a.level[0]
    # Output intent with the sRGB profile, as PDF/A requires; written here
    # rather than taken from Ghostscript's sample file so no editing is needed.
    definition = f"""%!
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
        ps.write_text(definition, encoding="latin-1")
        h.run([gs, "-q", "-dBATCH", "-dNOPAUSE", "-dNOOUTERSAVE", f"-dPDFA={part}",
                  "-dPDFACompatibilityPolicy=1", "-sColorConversionStrategy=RGB",
                  "-sDEVICE=pdfwrite", f"--permit-file-read={icc}",
                  f"-sOutputFile={a.output}", str(ps), str(a.input[0])], "Ghostscript")
    res.update(pdf=str(a.output), level=a.level)
    return ui["pdfa"].format(pdf=a.output, level=a.level.upper())


COMMANDS = {"info": cmd_info, "merge": cmd_merge, "extract": cmd_extract, "split": cmd_split,
            "rotate": cmd_rotate, "compress": cmd_compress, "protect": cmd_protect,
            "unprotect": cmd_unprotect, "stamp": cmd_stamp, "pdfa": cmd_pdfa}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="meowTeX · operaciones con PDF")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-o", "--output")
    common.add_argument("--json", action="store_true")
    common.add_argument("--messages", choices=sorted(UI))
    sub = ap.add_subparsers(dest="command", required=True)

    s = sub.add_parser("info", parents=[common]); s.add_argument("input", nargs=1)
    s = sub.add_parser("merge", parents=[common]); s.add_argument("input", nargs="+")
    s = sub.add_parser("extract", parents=[common])
    s.add_argument("input", nargs=1); s.add_argument("pages")
    s = sub.add_parser("split", parents=[common])
    s.add_argument("input", nargs=1); s.add_argument("--every", type=int, default=1)
    s = sub.add_parser("rotate", parents=[common])
    s.add_argument("input", nargs=1); s.add_argument("degrees", type=int)
    s.add_argument("--pages")
    s = sub.add_parser("compress", parents=[common])
    s.add_argument("input", nargs=1)
    s.add_argument("--quality", choices=sorted(QUALITY), default="ebook")
    s.add_argument("--web", action="store_true")
    s = sub.add_parser("protect", parents=[common])
    s.add_argument("input", nargs=1); s.add_argument("--password")
    s.add_argument("--owner-password")
    s.add_argument("--no-print", action="store_true")
    s.add_argument("--no-copy", action="store_true")
    s.add_argument("--no-modify", action="store_true")
    s = sub.add_parser("unprotect", parents=[common])
    s.add_argument("input", nargs=1); s.add_argument("--password")
    s = sub.add_parser("stamp", parents=[common])
    s.add_argument("input", nargs=1); s.add_argument("--text", required=True)
    s.add_argument("--color", default="gray")
    s.add_argument("--opacity", type=float, default=0.15)
    s.add_argument("--angle", type=float)
    s.add_argument("--below", action="store_true")
    s = sub.add_parser("pdfa", parents=[common])
    s.add_argument("input", nargs=1)
    s.add_argument("--level", choices=["1b", "2b", "3b"], default="2b")

    a = ap.parse_args(argv)
    ui = UI[language(a.messages)]
    h = Tools(ui)
    res: dict = {"ok": False, "command": a.command}
    try:
        a.input = [Path(e).resolve() for e in a.input]
        for e in a.input:
            if not e.is_file():
                raise Failure(ui["not_found"].format(x=e), 2)
            if a.command not in ("info", "unprotect") and encrypted(e):
                raise Failure(ui["encrypted"].format(x=e.name), 2)
        a.output_dir = None
        if a.command == "split":
            a.output_dir = Path(a.output).resolve() if a.output else None
        elif a.command != "info":
            first = a.input[0]
            suffix = {"merge": "merged", "extract": "excerpt", "rotate": "rotated",
                      "compress": "compressed", "protect": "protected",
                      "unprotect": "no-password", "stamp": "stamped", "pdfa": "pdfa"}[a.command]
            a.output = Path(a.output).resolve() if a.output else first.with_name(f"{first.stem}-{suffix}.pdf")
            if a.output in a.input:
                raise Failure(ui["same_file"], 2)
            a.output.parent.mkdir(parents=True, exist_ok=True)
        msg = COMMANDS[a.command](a, ui, h, res)
        res["ok"] = True
        res["message"] = msg
        code = 0
    except Failure as f:
        res["message"] = str(f)
        msg, code = str(f), f.code
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(msg, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())
