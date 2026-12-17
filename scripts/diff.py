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
  --keep        keep the generated <new>-diff.tex
  --json             machine-readable result
  --messages es|en|pt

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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preferences import saved_messages  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

UI = {
    "es": {"missing": "No encuentro latexdiff. Instálalo (apt install latexdiff, o tlmgr install latexdiff).",
           "not_found": "No existe {x}.",
           "git": "No pude obtener {x} de la revisión {rev}: {e}",
           "diff_failure": "latexdiff falló:\n{e}",
           "pdf_failure": "El documento de diferencias no compiló; revisa {tex}.",
           "ok": "PDF con cambios: {pdf} ({a} añadidos, {b} borrados).",
           "no_changes": "No hay diferencias entre las dos versiones."},
    "en": {"missing": "latexdiff not found. Install it (apt install latexdiff, or tlmgr install latexdiff).",
           "not_found": "{x} does not exist.",
           "git": "Could not get {x} at revision {rev}: {e}",
           "diff_failure": "latexdiff failed:\n{e}",
           "pdf_failure": "The diff document did not compile; check {tex}.",
           "ok": "PDF with changes: {pdf} ({a} added, {b} deleted).",
           "no_changes": "The two versions are identical."},
    "pt": {"missing": "Não encontro o latexdiff. Instale-o (apt install latexdiff, ou tlmgr install latexdiff).",
           "not_found": "{x} não existe.",
           "git": "Não consegui obter {x} da revisão {rev}: {e}",
           "diff_failure": "O latexdiff falhou:\n{e}",
           "pdf_failure": "O documento de diferenças não compilou; reveja {tex}.",
           "ok": "PDF com alterações: {pdf} ({a} adicionados, {b} removidos).",
           "no_changes": "As duas versões são idênticas."},
}

# Markup: one box per word so long changes still break across lines, and
# no dependency on ulem/soul. Colours fall back to plain blue/red when the
# document has no meowTeX palette.
PREAMBLE = r"""%DIF meowTeX PREAMBLE %DIF PREAMBLE
\RequirePackage{xcolor} %DIF PREAMBLE
\makeatletter %DIF PREAMBLE
\@ifundefined{color@mtxPrimary}{\definecolor{mtxdifadd}{rgb}{0.05,0.30,0.65}}{\colorlet{mtxdifadd}{mtxPrimary}} %DIF PREAMBLE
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


def language(arg: str | None) -> str:
    cand = arg or os.environ.get("MEOW_LANG") or saved_messages() or os.environ.get("LANG", "es")[:2]
    return cand if cand in UI else ("en" if cand not in ("es", "pt", "gl", "ca") else "es")


def git_root(p: Path) -> Path | None:
    r = subprocess.run(["git", "-C", str(p.parent), "rev-parse", "--show-toplevel"],
                       capture_output=True, text=True)
    return Path(r.stdout.strip()) if r.returncode == 0 else None


def version_git(new: Path, rev: str, tmp: Path) -> Path:
    """Extract the tree of REV into tmp and return the old file's path."""
    repo = git_root(new)
    if repo is None:
        raise RuntimeError("not a git repository")
    rel = new.resolve().relative_to(repo)
    tar = tmp / "rev.tar"
    with open(tar, "wb") as fh:
        r = subprocess.run(["git", "-C", str(repo), "archive", rev], stdout=fh, stderr=subprocess.PIPE)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="replace").strip())
    target = tmp / "old"
    target.mkdir()
    with tarfile.open(tar) as t:
        t.extractall(target, filter="data")
    old = target / rel
    if not old.exists():
        raise RuntimeError(f"{rel} not in {rev}")
    return old


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="diff.py", description="PDF con los cambios entre dos versiones de un documento LaTeX.")
    ap.add_argument("files", nargs="+", help="VIEJO.tex NUEVO.tex, o solo NUEVO.tex con --git")
    ap.add_argument("-o", "--output")
    ap.add_argument("--git", metavar="REV")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--messages", choices=sorted(UI))
    args = ap.parse_args(argv)
    ui = UI[language(args.messages)]

    def finish(ok: bool, message: str, **extra) -> int:
        if args.json:
            print(json.dumps({"ok": ok, "message": message, **extra}, ensure_ascii=False, indent=2))
        else:
            print(message, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1

    if not shutil.which("latexdiff"):
        return finish(False, ui["missing"])
    if args.git and len(args.files) != 1 or not args.git and len(args.files) != 2:
        ap.error("usa VIEJO.tex NUEVO.tex, o NUEVO.tex --git REV")
    new = Path(args.files[-1]).resolve()
    if not new.exists():
        return finish(False, ui["not_found"].format(x=new))

    with tempfile.TemporaryDirectory(prefix="meowtex-diff-") as tmpd:
        tmp = Path(tmpd)
        if args.git:
            try:
                old = version_git(new, args.git, tmp)
            except (RuntimeError, ValueError, OSError) as e:
                return finish(False, ui["git"].format(x=new.name, rev=args.git, e=e))
        else:
            old = Path(args.files[0]).resolve()
            if not old.exists():
                return finish(False, ui["not_found"].format(x=old))
        pre = tmp / "preambulo.tex"
        pre.write_text(PREAMBLE, encoding="utf-8")
        cmd = ["latexdiff", "--flatten", "--encoding=utf8", f"--preamble={pre}",
               "--type=UNDERLINE", "--subtype=SAFE", "--floattype=FLOATSAFE",
               str(old), str(new)]
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=new.parent)
        if r.returncode != 0 or "\\begin{document}" not in r.stdout:
            return finish(False, ui["diff_failure"].format(e=r.stderr.strip()[-1500:]))
        text = r.stdout

    added = len(re.findall(r"\\DIFadd(?:FL)?\{", text))
    deleted = len(re.findall(r"\\DIFdel(?:FL)?\{", text))
    diff_tex = new.with_name(new.stem + "-diff.tex")
    diff_tex.write_text(text, encoding="utf-8")
    output = Path(args.output).resolve() if args.output else new.with_name(new.stem + "-diff.pdf")
    comp = [sys.executable, str(ROOT / "scripts" / "compile.py"), str(diff_tex),
            "--output", str(output.parent), "--name", output.stem, "--quiet"]
    if args.messages:
        comp += ["--messages", args.messages]
    rc = subprocess.run(comp).returncode
    if not args.keep and rc == 0:
        diff_tex.unlink(missing_ok=True)
    if rc != 0:
        return finish(False, ui["pdf_failure"].format(tex=diff_tex))
    if not added and not deleted:
        return finish(True, ui["no_changes"], pdf=str(output), added=0, deleted=0)
    return finish(True, ui["ok"].format(pdf=output, a=added, b=deleted),
               pdf=str(output), added=added, deleted=deleted)


if __name__ == "__main__":
    sys.exit(main())
