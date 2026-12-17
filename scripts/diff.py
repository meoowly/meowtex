#!/usr/bin/env python3
"""meowTeX · PDF that marks the changes between two versions of a document.

  scripts/diff.py old.tex new.tex                  # new-diff.pdf next to new.tex
  scripts/diff.py old.tex new.tex -o changes.pdf
  scripts/diff.py thesis/main.tex --git HEAD~3     # against a git revision
  scripts/diff.py thesis/main.tex --git v1.0 --json

Runs latexdiff (with \\input/\\include expanded), puts the result next to
the new version so images and .bib files are found, and compiles it with
scripts/compile.py. Added text is underlined in the palette colour and
deleted text struck through in red, word by word, so lines still break.

Options:
  -o FILE            output PDF (default: <new>-diff.pdf)
  --git REV          compare the file with its version at REV (commit, tag,
                     branch); the whole tree of REV is used, so \\input files
                     are compared too
  --conservar        keep the generated <new>-diff.tex
  --json             machine-readable result
  --mensajes es|en|pt

Needs latexdiff (TeX Live: texlive-extra-utils or the latexdiff package).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

UI = {
    "es": {"falta": "No encuentro latexdiff. Instálalo (apt install latexdiff, o tlmgr install latexdiff).",
           "no_existe": "No existe {x}.",
           "git": "No pude obtener {x} de la revisión {rev}: {e}",
           "fallo_diff": "latexdiff falló:\n{e}",
           "fallo_pdf": "El documento de diferencias no compiló; revisa {tex}.",
           "ok": "PDF con cambios: {pdf} ({a} añadidos, {b} borrados).",
           "sin_cambios": "No hay diferencias entre las dos versiones."},
    "en": {"falta": "latexdiff not found. Install it (apt install latexdiff, or tlmgr install latexdiff).",
           "no_existe": "{x} does not exist.",
           "git": "Could not get {x} at revision {rev}: {e}",
           "fallo_diff": "latexdiff failed:\n{e}",
           "fallo_pdf": "The diff document did not compile; check {tex}.",
           "ok": "PDF with changes: {pdf} ({a} added, {b} deleted).",
           "sin_cambios": "The two versions are identical."},
    "pt": {"falta": "Não encontro o latexdiff. Instale-o (apt install latexdiff, ou tlmgr install latexdiff).",
           "no_existe": "{x} não existe.",
           "git": "Não consegui obter {x} da revisão {rev}: {e}",
           "fallo_diff": "O latexdiff falhou:\n{e}",
           "fallo_pdf": "O documento de diferenças não compilou; reveja {tex}.",
           "ok": "PDF com alterações: {pdf} ({a} adicionados, {b} removidos).",
           "sin_cambios": "As duas versões são idênticas."},
}

# Markup: one box per word so long changes still break across lines, and
# no dependency on ulem/soul. Colours fall back to plain blue/red when the
# document has no meowTeX palette.
PREAMBULO = r"""%DIF meowTeX PREAMBLE %DIF PREAMBLE
\RequirePackage{xcolor} %DIF PREAMBLE
\makeatletter %DIF PREAMBLE
\@ifundefined{color@mtxPrimario}{\definecolor{mtxdifadd}{rgb}{0.05,0.30,0.65}}{\colorlet{mtxdifadd}{mtxPrimario}} %DIF PREAMBLE
\definecolor{mtxdifdel}{rgb}{0.75,0.10,0.10} %DIF PREAMBLE
\def\mtxdif@palabras#1#2{\mtxdif@p{#1}#2 \@nil} %DIF PREAMBLE
\def\mtxdif@p#1#2 #3\@nil{#1{#2}\if\relax\detokenize{#3}\relax\else\ \mtxdif@p{#1}#3\@nil\fi} %DIF PREAMBLE
\def\mtxdif@sub#1{\setbox\z@\hbox{#1}\rlap{\rule[-0.35ex]{\wd\z@}{0.5pt}}\box\z@} %DIF PREAMBLE
\def\mtxdif@tac#1{\setbox\z@\hbox{#1}\rlap{\rule[0.55ex]{\wd\z@}{0.5pt}}\box\z@} %DIF PREAMBLE
\makeatother %DIF PREAMBLE
\providecommand{\DIFadd}[1]{{\protect\color{mtxdifadd}\csname mtxdif@palabras\endcsname{\csname mtxdif@sub\endcsname}{#1}}} %DIF PREAMBLE
\providecommand{\DIFdel}[1]{{\protect\color{mtxdifdel}\csname mtxdif@palabras\endcsname{\csname mtxdif@tac\endcsname}{#1}}} %DIF PREAMBLE
\providecommand{\DIFaddbegin}{} %DIF PREAMBLE
\providecommand{\DIFaddend}{} %DIF PREAMBLE
\providecommand{\DIFdelbegin}{} %DIF PREAMBLE
\providecommand{\DIFdelend}{} %DIF PREAMBLE
\providecommand{\DIFmodbegin}{} %DIF PREAMBLE
\providecommand{\DIFmodend}{} %DIF PREAMBLE
\providecommand{\DIFaddFL}[1]{\DIFadd{#1}} %DIF PREAMBLE
\providecommand{\DIFdelFL}[1]{\DIFdel{#1}} %DIF PREAMBLE
\providecommand{\DIFaddbeginFL}{} %DIF PREAMBLE
\providecommand{\DIFaddendFL}{} %DIF PREAMBLE
\providecommand{\DIFdelbeginFL}{} %DIF PREAMBLE
\providecommand{\DIFdelendFL}{} %DIF PREAMBLE
%DIF END meowTeX PREAMBLE %DIF PREAMBLE
"""


def idioma(arg: str | None) -> str:
    cand = arg or os.environ.get("MEOW_LANG") or os.environ.get("LANG", "es")[:2]
    return cand if cand in UI else ("en" if cand not in ("es", "pt", "gl", "ca") else "es")


def raiz_git(p: Path) -> Path | None:
    r = subprocess.run(["git", "-C", str(p.parent), "rev-parse", "--show-toplevel"],
                       capture_output=True, text=True)
    return Path(r.stdout.strip()) if r.returncode == 0 else None


def version_git(nuevo: Path, rev: str, tmp: Path) -> Path:
    """Extract the tree of REV into tmp and return the old file's path."""
    repo = raiz_git(nuevo)
    if repo is None:
        raise RuntimeError("not a git repository")
    rel = nuevo.resolve().relative_to(repo)
    tar = tmp / "rev.tar"
    with open(tar, "wb") as fh:
        r = subprocess.run(["git", "-C", str(repo), "archive", rev], stdout=fh, stderr=subprocess.PIPE)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="replace").strip())
    destino = tmp / "old"
    destino.mkdir()
    with tarfile.open(tar) as t:
        t.extractall(destino, filter="data")
    viejo = destino / rel
    if not viejo.exists():
        raise RuntimeError(f"{rel} not in {rev}")
    return viejo


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="diff.py", description="PDF con los cambios entre dos versiones de un documento LaTeX.")
    ap.add_argument("archivos", nargs="+", help="VIEJO.tex NUEVO.tex, o solo NUEVO.tex con --git")
    ap.add_argument("-o", "--salida")
    ap.add_argument("--git", metavar="REV")
    ap.add_argument("--conservar", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--mensajes", choices=sorted(UI))
    args = ap.parse_args(argv)
    ui = UI[idioma(args.mensajes)]

    def fin(ok: bool, mensaje: str, **extra) -> int:
        if args.json:
            print(json.dumps({"ok": ok, "mensaje": mensaje, **extra}, ensure_ascii=False, indent=2))
        else:
            print(mensaje, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1

    if not shutil.which("latexdiff"):
        return fin(False, ui["falta"])
    if args.git and len(args.archivos) != 1 or not args.git and len(args.archivos) != 2:
        ap.error("usa VIEJO.tex NUEVO.tex, o NUEVO.tex --git REV")
    nuevo = Path(args.archivos[-1]).resolve()
    if not nuevo.exists():
        return fin(False, ui["no_existe"].format(x=nuevo))

    with tempfile.TemporaryDirectory(prefix="meowtex-diff-") as tmpd:
        tmp = Path(tmpd)
        if args.git:
            try:
                viejo = version_git(nuevo, args.git, tmp)
            except (RuntimeError, ValueError, OSError) as e:
                return fin(False, ui["git"].format(x=nuevo.name, rev=args.git, e=e))
        else:
            viejo = Path(args.archivos[0]).resolve()
            if not viejo.exists():
                return fin(False, ui["no_existe"].format(x=viejo))
        pre = tmp / "preambulo.tex"
        pre.write_text(PREAMBULO, encoding="utf-8")
        cmd = ["latexdiff", "--flatten", "--encoding=utf8", f"--preamble={pre}",
               "--type=UNDERLINE", "--subtype=SAFE", "--floattype=FLOATSAFE",
               str(viejo), str(nuevo)]
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=nuevo.parent)
        if r.returncode != 0 or "\\begin{document}" not in r.stdout:
            return fin(False, ui["fallo_diff"].format(e=r.stderr.strip()[-1500:]))
        texto = r.stdout

    anadidos = len(re.findall(r"\\DIFadd(?:FL)?\{", texto))
    borrados = len(re.findall(r"\\DIFdel(?:FL)?\{", texto))
    diff_tex = nuevo.with_name(nuevo.stem + "-diff.tex")
    diff_tex.write_text(texto, encoding="utf-8")
    salida = Path(args.salida).resolve() if args.salida else nuevo.with_name(nuevo.stem + "-diff.pdf")
    comp = [sys.executable, str(RAIZ / "scripts" / "compile.py"), str(diff_tex),
            "--salida", str(salida.parent), "--nombre", salida.stem, "--silencioso"]
    if args.mensajes:
        comp += ["--mensajes", args.mensajes]
    rc = subprocess.run(comp).returncode
    if not args.conservar and rc == 0:
        diff_tex.unlink(missing_ok=True)
    if rc != 0:
        return fin(False, ui["fallo_pdf"].format(tex=diff_tex))
    if not anadidos and not borrados:
        return fin(True, ui["sin_cambios"], pdf=str(salida), anadidos=0, borrados=0)
    return fin(True, ui["ok"].format(pdf=salida, a=anadidos, b=borrados),
               pdf=str(salida), anadidos=anadidos, borrados=borrados)


if __name__ == "__main__":
    sys.exit(main())
