#!/usr/bin/env python3
"""meowTeX · what this machine has, and what each kind of work still needs.

  scripts/doctor.py                   # the basics: compiling, citations, previews
  scripts/doctor.py --for pdf,diagrams
  scripts/doctor.py --all --json      # one line for agents
  scripts/doctor.py --for languages --install   # install what is missing (apt)

Only what is missing is reported, with the package that provides it, so the
answer stays a few lines long. --install runs the system's package manager
(apt-get, through sudo when needed) for the missing Debian/Ubuntu packages
of the chosen workflows; elsewhere it prints the commands instead.

Workflows: core (compile, previews), citations, languages, fonts, ieee,
pdf (pdf.py, forms), diff, convert, diagrams, grammar. Without TeX and
without a way to install it, scripts/export.py and Overleaf still work.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request

# (what, how to find it, Debian/Ubuntu package, other systems)
CHECKS = {
    "core": [
        ("pdflatex", "bin:pdflatex", "texlive-latex-base", "TeX Live or MiKTeX"),
        ("microtype", "tex:microtype.sty", "texlive-latex-recommended", "tlmgr install microtype"),
        ("tcolorbox", "tex:tcolorbox.sty", "texlive-latex-extra", "tlmgr install tcolorbox"),
        ("siunitx", "tex:siunitx.sty", "texlive-science", "tlmgr install siunitx"),
        ("Latin Modern", "tex:lmodern.sty", "lmodern", "tlmgr install lm"),
        ("previews (pdftoppm)", "bin:pdftoppm", "poppler-utils", "brew install poppler"),
    ],
    "citations": [
        ("biber", "bin:biber", "biber", "tlmgr install biber"),
        ("biblatex-apa", "tex:apa.bbx", "texlive-bibtex-extra", "tlmgr install biblatex-apa"),
    ],
    "ieee": [("IEEEtran", "tex:IEEEtran.cls", "texlive-publishers", "tlmgr install ieeetran")],
    "venues": [
        ("IEEEtran", "tex:IEEEtran.cls", "texlive-publishers", "tlmgr install ieeetran"),
        ("acmart", "tex:acmart.cls", "texlive-publishers", "tlmgr install acmart"),
        ("llncs", "tex:llncs.cls", "texlive-publishers", "tlmgr install llncs"),
        ("elsarticle", "tex:elsarticle.cls", "texlive-publishers", "tlmgr install elsarticle"),
        ("ACM fonts: Libertine", "tex:libertine.sty", "texlive-fonts-extra", "tlmgr install libertine"),
        ("ACM fonts: Inconsolata", "tex:zi4.sty", "texlive-fonts-extra", "tlmgr install inconsolata"),
        ("ACM fonts: newtx", "tex:newtxmath.sty", "texlive-fonts-extra", "tlmgr install newtx"),
        ("ACM: binhex (page totals)", "tex:binhex.tex", "texlive-plain-generic", "tlmgr install kastrup"),
    ],
    "languages": [
        ("xelatex", "bin:xelatex", "texlive-xetex", "tlmgr install xetex"),
        ("lualatex", "bin:lualatex", "texlive-luatex", "tlmgr install luatex"),
        ("Spanish", "tex:spanish.ldf", "texlive-lang-spanish", "tlmgr install babel-spanish"),
        ("French", "tex:french.ldf", "texlive-lang-french", "tlmgr install babel-french"),
        ("German", "tex:ngerman.ldf", "texlive-lang-german", "tlmgr install babel-german"),
        ("Italian", "tex:italian.ldf", "texlive-lang-italian", "tlmgr install babel-italian"),
        ("Portuguese", "tex:portuges.ldf", "texlive-lang-portuguese", "tlmgr install babel-portuges"),
        ("Catalan", "tex:catalan.ldf", "texlive-lang-european", "tlmgr install babel-catalan"),
        ("Russian", "tex:russianb.ldf", "texlive-lang-cyrillic", "tlmgr install babel-russian"),
    ],
    "fonts": [("TeX Gyre", "tex:tgtermes.sty", "tex-gyre", "tlmgr install tex-gyre")],
    "pdf": [
        ("qpdf", "bin:qpdf", "qpdf", "brew install qpdf"),
        ("Ghostscript", "bin:gs", "ghostscript", "brew install ghostscript"),
        ("pdftotext", "bin:pdftotext", "poppler-utils", "brew install poppler"),
    ],
    "diff": [("latexdiff", "bin:latexdiff", "latexdiff", "tlmgr install latexdiff")],
    "convert": [("pandoc (optional: convert.py works without it)", "bin:pandoc", "pandoc", "brew install pandoc")],
    "diagrams": [
        ("Graphviz", "bin:dot", "graphviz", "brew install graphviz"),
        ("PlantUML", "bin:plantuml", "plantuml", "brew install plantuml"),
        ("Mermaid (mmdc)", "bin:mmdc", "", "npm install -g @mermaid-js/mermaid-cli"),
    ],
    "grammar": [("LanguageTool server", "url:LANGUAGETOOL_URL", "",
                 "docker run -d -p 8081:8010 erikvl87/languagetool")],
}
DEFAULT = ["core", "citations"]


def kpsewhich(names: list[str]) -> set[str]:
    """The TeX files that exist, in one kpsewhich call."""
    if not names or not shutil.which("kpsewhich"):
        return set()
    p = subprocess.run(["kpsewhich", *names], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return {os.path.basename(line.strip()) for line in p.stdout.splitlines() if line.strip()}


def server_up() -> bool:
    url = os.environ.get("LANGUAGETOOL_URL", "http://localhost:8081")
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/v2/languages", timeout=2):
            return True
    except Exception:  # any failure means no usable server
        return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Checks what meowTeX needs on this machine.")
    ap.add_argument("--for", dest="workflows", help="comma-separated workflows (default: core,citations)")
    ap.add_argument("--all", action="store_true", help="every workflow")
    ap.add_argument("--install", action="store_true", help="install the missing Debian/Ubuntu packages")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    chosen = list(CHECKS) if args.all else (
        [w.strip() for w in args.workflows.split(",")] if args.workflows else DEFAULT)
    unknown = [w for w in chosen if w not in CHECKS]
    if unknown:
        print(f"meowTeX: unknown workflow {', '.join(unknown)}. Workflows: {', '.join(CHECKS)}.",
              file=sys.stderr)
        return 2
    tex_names = [c[1][4:] for w in chosen for c in CHECKS[w] if c[1].startswith("tex:")]
    found = kpsewhich(tex_names)
    missing: dict[str, dict] = {}
    for w in chosen:
        for what, how, deb, other in CHECKS[w]:
            kind, _, name = how.partition(":")
            ok = (shutil.which(name) is not None if kind == "bin" else
                  name in found if kind == "tex" else server_up())
            if not ok:
                e = missing.setdefault(what, {"for": [], "package": deb, "other": other})
                e["for"].append(w)
    debian = shutil.which("apt-get") is not None
    packages = sorted({m["package"] for m in missing.values() if m["package"]})
    res = {"ok": not missing, "checked": chosen, "system": platform.system()}
    if missing:
        res["missing"] = missing
        if debian and packages:
            res["install"] = "sudo apt-get install -y --no-install-recommends " + " ".join(packages)
    if "pdflatex" in missing:
        res["without_tex"] = "scripts/export.py + Overleaf (or install TeX Live)"

    if args.install and packages and debian:
        cmd = ["apt-get", "install", "-y", "-qq", "--no-install-recommends", *packages]
        if os.geteuid() != 0:
            cmd = ["sudo", "-n", *cmd]
        env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")

        def apt(command):
            return subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                  text=True, env=env)

        p = apt(cmd)
        if p.returncode and ("Unable to locate package" in p.stderr
                             or "has no installation candidate" in p.stderr):
            # Fresh containers ship without package lists: refresh them once and retry.
            apt([*cmd[:cmd.index("apt-get") + 1], "update", "-qq"])
            p = apt(cmd)
        res["installed"] = p.returncode == 0
        if p.returncode:
            res["install_error"] = p.stderr.strip()[-400:]
        else:
            return main([a for a in (argv if argv is not None else sys.argv[1:]) if a != "--install"])

    if args.json:
        print(json.dumps(res, ensure_ascii=False))
    elif not missing:
        print(f"meowTeX: everything needed for {', '.join(chosen)} is installed.")
    else:
        print(f"meowTeX: missing for {', '.join(chosen)}:")
        for what, m in missing.items():
            where = m["package"] if debian and m["package"] else m["other"]
            print(f"  ✗ {what} ({', '.join(m['for'])}): {where}")
        if res.get("install_error"):
            print(f"Install failed: {res['install_error']}")
        if res.get("install"):
            print(f"Install: {res['install']}")
        if res.get("without_tex"):
            print(f"Without TeX: {res['without_tex']}")
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
