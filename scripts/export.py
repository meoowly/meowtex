#!/usr/bin/env python3
"""meowTeX · package a document so that it compiles anywhere: Overleaf, Prism,
a colleague's TeX Live or a journal's submission system.

  scripts/export.py thesis/main.tex                 # thesis/main-overleaf.zip
  scripts/export.py thesis/main.tex --dir upload/   # a folder instead of a zip
  scripts/export.py thesis/main.tex --json          # one line for agents

The document is compiled first (or found up to date), and the list of files
TeX, Biber and BibTeX actually read is taken from that build: the .tex files,
pictures, data and .bib of the document keep their folders, and the meowTeX
packages it uses (meowtex.sty, meowtex-cv.sty...) go next to the main file.
Nothing else from meowTeX is copied, and nothing from TeX Live.

The result has no build files. Overleaf compiles it as it is; only the
compiler has to match the one printed here (pdfLaTeX, XeLaTeX or LuaLaTeX:
Menu > Compiler, or the Overleaf connector's project settings).

Options:
  -o FILE.zip         zip to write (default: <name>-overleaf.zip next to the .tex)
  --dir FOLDER        write the files to FOLDER instead of a zip
  --define MACRO      export that variant (answer key, clean transcription...):
                      the macro is defined on the first line of the main file
  --json              print the result as one line of JSON
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED_TEX = ROOT / "tex"
AUX = ".meowtex-aux"
COMPILER = {"pdflatex": "pdfLaTeX", "xelatex": "XeLaTeX", "lualatex": "LuaLaTeX"}
TEXT = {".tex", ".sty", ".cls", ".bib", ".bst", ".cfg", ".def", ".csv", ".tsv", ".txt", ".dat",
        ".md", ".json", ".lua", ".py", ".r", ".m", ".js", ".java", ".c", ".cpp", ".h", ".sh",
        ".svg", ".dot", ".mmd", ".puml", ".bbx", ".cbx", ".lbx", ".ist", ".clo", ".tikz"}


def build(tex: Path, define: list[str]) -> dict:
    """Compile (or find the build up to date) and return compile.py's JSON."""
    extra = [a for d in define for a in ("--define", d)]
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "compile.py"), str(tex), "--json", *extra],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        return json.loads(out.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"ok": False}


def inputs(tex: Path, define: list[str]) -> tuple[str, list[Path]]:
    """Engine and files read by the last build, from compile.py's stamp."""
    aux = tex.parent / AUX
    if define:  # compile.py keeps each --define variant in its own folder
        aux = aux / "-".join(sorted(define))
    stamp = aux / f"{tex.stem}.meowtex-stamp.json"
    data = json.loads(stamp.read_text(encoding="utf-8"))
    return data.get("engine", "pdflatex"), [Path(f) for f in data.get("files", {})]


def under(path: Path, folder: Path) -> bool:
    try:
        path.relative_to(folder)
        return True
    except ValueError:
        return False


def system_file(path: Path) -> bool:
    """TeX Live, MiKTeX or system fonts: the other installation has its own."""
    text = str(path).replace("\\", "/").lower()
    return text.startswith(("/usr/", "/opt/", "/etc/", "/library/", "/system/", "/nix/", "/var/lib/")) \
        or any(k in text for k in ("texmf", "texlive", "miktex", "/fonts/", "mactex"))


def plan(tex: Path, files: list[Path]) -> tuple[dict[str, Path], list[str]]:
    """Archive path -> file on disk, and the files left out (outside the folder)."""
    base, shared = tex.parent.resolve(), SHARED_TEX.resolve()
    chosen: dict[str, Path] = {tex.name: tex.resolve()}
    outside = []
    for f in files:
        f = f.resolve()
        if under(f, shared):
            chosen.setdefault(f.name, f)          # packages go next to the main file
        elif under(f, base):
            rel = f.relative_to(base).as_posix()
            if not rel.startswith(AUX + "/"):
                chosen.setdefault(rel, f)
        elif not system_file(f):
            outside.append(str(f))                # e.g. ../figures/logo.png
    return dict(sorted(chosen.items())), outside


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Packages a document for Overleaf or any TeX installation.")
    ap.add_argument("document", help="main .tex file")
    ap.add_argument("-o", "--output", help="zip to write")
    ap.add_argument("--dir", help="write the files to this folder instead of a zip")
    ap.add_argument("--define", action="append", default=[], metavar="MACRO")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    define = [d.lstrip("\\") for d in args.define]

    tex = Path(args.document)
    if not tex.is_file():
        print(f"meowTeX: {tex} does not exist.", file=sys.stderr)
        return 2
    result = build(tex, define)
    if not result.get("ok"):
        print(f"meowTeX: {tex} does not compile; fix it first (scripts/compile.py {tex}).",
              file=sys.stderr)
        return 1
    engine, files = inputs(tex, define)
    chosen, outside = plan(tex, files)

    main_text = None
    if define:  # the same macros compile.py passes on the command line
        defs = "".join(f"\\def\\{d}{{}}" for d in define) + "\\def\\mtxdefined{" + ",".join(define) + "}"
        main_text = f"{defs}% variant exported by meowTeX\n" + tex.read_text(encoding="utf-8")

    if args.dir:
        target = Path(args.dir)
        if target.exists() and any(target.iterdir()):
            print(f"meowTeX: {target} is not empty; choose an empty folder.", file=sys.stderr)
            return 2
        for rel, src in chosen.items():
            dest = target / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
        if main_text is not None:
            (target / tex.name).write_text(main_text, encoding="utf-8")
        where = str(target)
    else:
        suffix = "-" + "-".join(sorted(define)) if define else ""
        target = Path(args.output) if args.output else tex.with_name(f"{tex.stem}{suffix}-overleaf.zip")
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
            for rel, src in chosen.items():
                if rel == tex.name and main_text is not None:
                    z.writestr(rel, main_text)
                else:
                    z.write(src, rel)
        where = str(target)

    binary = [rel for rel in chosen if Path(rel).suffix.lower() not in TEXT]
    res = {"ok": True, ("dir" if args.dir else "zip"): where, "main": tex.name, "engine": engine,
           "overleaf_compiler": COMPILER.get(engine, engine), "files": len(chosen),
           "bytes": sum(p.stat().st_size for p in chosen.values())}
    if binary:
        res["binary"] = binary          # the Overleaf connector cannot upload these
    if outside:
        res["outside"] = outside        # read from outside the document's folder: not copied
    if args.json:
        print(json.dumps(res, ensure_ascii=False))
    else:
        print(f"meowTeX: {res['files']} files in {where} (main file {tex.name}, "
              f"compiler {res['overleaf_compiler']}).")
        if binary:
            print("  Binary files (upload them by hand if you use the Overleaf connector): "
                  + ", ".join(binary))
        for f in outside:
            print(f"  Not copied, outside the document's folder: {f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
