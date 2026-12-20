#!/usr/bin/env python3
"""meowTeX · fragments for someone else's document ("only the body").

  scripts/snippet.py check table.tex                      # compiles it alone
  scripts/snippet.py check table.tex --preamble ~/thesis/main.tex
  scripts/snippet.py extract report/main.tex -o body.tex

When the person already has a document and wants only a table, a figure, a
section or an equation to paste in, write just that fragment, with no
\\documentclass or preamble, and check it here before handing it over.

check    compiles the fragment inside a minimal article, or inside the
         person's own preamble (--preamble: their main .tex; the check runs
         next to it, so their \\input files and images are found). Reports
         the packages the fragment needs, which of them the person's preamble
         lacks, meowTeX-only commands that will not exist in their document,
         and errors with the fragment's own line numbers. --render writes a
         PNG of the first page.
extract  the body of a full document (between \\begin{document} and
         \\end{document}, without \\maketitle and the bibliography commands),
         with the same report, ready to \\input or paste elsewhere.

Options:
  --preamble FILE   the person's main .tex (only its preamble is used)
  -o FILE           where extract writes the fragment (default: print it)
  --render PNG      image of the compiled fragment's first page (check)
  --json            machine-readable result

Exit codes: 0 fine, 1 the fragment does not compile or needs what the
person's preamble lacks, 2 bad input.
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# What a fragment uses -> the package that provides it
NEEDS = [
    (r"\\(toprule|midrule|bottomrule|cmidrule)\b", "booktabs"),
    (r"\\(num|SI|si|qty|unit|ang|SIrange|numlist)\b|\\begin\{tabular\}\{[^}]*S", "siunitx"),
    (r"\\includegraphics\b", "graphicx"),
    (r"\\begin\{(align|gather|multline|flalign|alignat)\*?\}|\\(text|eqref|DeclareMathOperator|operatorname)\b|"
     r"\\begin\{[pbvBV]?matrix\}|\\begin\{cases\}", "amsmath"),
    (r"\\(mathbb|mathfrak|varnothing|leqslant|geqslant|square|blacksquare|therefore)\b", "amssymb"),
    (r"\\begin\{tikzpicture\}|\\tikz\b", "tikz"),
    (r"\\begin\{axis\}|\\addplot\b", "pgfplots"),
    (r"\\(textcolor|color|colorbox|rowcolor|cellcolor)\b", "xcolor"),
    (r"\\(rowcolor|cellcolor)\b", "colortbl"),
    (r"\\multirow\b", "multirow"),
    (r"\\begin\{tabularx\}", "tabularx"),
    (r"\\begin\{longtable\}", "longtable"),
    (r"\\begin\{subfigure\}|\\subcaption\b", "subcaption"),
    (r"\\begin\{(itemize|enumerate|description)\}\[", "enumitem"),
    (r"\\(url)\b", "url"),
    (r"\\(href|autoref|hyperref)\b", "hyperref"),
    (r"\\(cref|Cref)\b", "cleveref"),
    (r"\\begin\{lstlisting\}|\\lstinline\b", "listings"),
    (r"\\begin\{minted\}|\\mintinline\b", "minted"),
    (r"\\begin\{algorithm\}", "algorithm"),
    (r"\\begin\{algorithmic\}|\\State\b", "algpseudocode"),
    (r"\\ce\{", "mhchem"),
    (r"\\begin\{landscape\}", "pdflscape"),
    (r"\\(citet|citep|citeauthor)\b", "natbib (or biblatex)"),
    (r"\\(textcite|parencite|autocite|printbibliography)\b", "biblatex"),
    (r"\\(sout|uline|uuline)\b", "ulem"),
    (r"\\(hl|st)\{", "soul"),
    (r"\\begin\{wrapfigure\}", "wrapfig"),
    (r"\\(FloatBarrier)\b", "placeins"),
    (r"\\begin\{(table|figure)\}\[H\]", "float"),
    (r"\\(theorem|lemma)\b|\\begin\{(theorem|lemma|proof|definition)\}", "amsthm (and \\newtheorem)"),
]
# Package names a preamble may load under another name
PROVIDES = {"amssymb": {"amssymb", "amsfonts"}, "tikz": {"tikz", "pgfplots", "meowtex-diagrams", "meowtex-charts", "meowtex"},
            "pgfplots": {"pgfplots", "meowtex-charts"}, "xcolor": {"xcolor", "tikz", "pgfplots", "meowtex"},
            "amsmath": {"amsmath", "mathtools", "meowtex"}, "graphicx": {"graphicx", "meowtex"},
            "booktabs": {"booktabs", "meowtex"}, "tabularx": {"tabularx", "meowtex"},
            "enumitem": {"enumitem", "meowtex"}, "hyperref": {"hyperref", "meowtex"},
            "url": {"url", "hyperref", "meowtex"}, "siunitx": {"siunitx", "meowtex"},
            "amsthm (and \\newtheorem)": {"amsthm", "ntheorem", "meowtex-math"},
            "natbib (or biblatex)": {"natbib", "biblatex", "meowtex"}, "biblatex": {"biblatex", "meowtex"},
            "algpseudocode": {"algpseudocode", "algorithmicx", "meowtex-code"},
            "listings": {"listings", "meowtex-code", "meowtex"}, "float": {"float", "meowtex"},
            "pdflscape": {"pdflscape", "lscape", "meowtex"}}
CLASS_PROVIDES = {"acmart": {"amsmath", "amssymb", "graphicx", "booktabs", "xcolor", "hyperref", "url",
                             "natbib (or biblatex)", "amsthm (and \\newtheorem)"},
                  "elsarticle": {"natbib (or biblatex)", "graphicx"},
                  "beamer": {"graphicx", "xcolor", "hyperref", "url", "tikz", "amsthm (and \\newtheorem)"},
                  "llncs": {"amsthm (and \\newtheorem)"}}


def meowtex_names() -> dict[str, str]:
    """Commands and environments that only meowTeX's packages define."""
    names: dict[str, str] = {}
    files = sorted(glob.glob(str(ROOT / "tex" / "*.sty")), key=lambda f: (Path(f).stem != "meowtex", f))
    for f in files:   # meowtex.sty first: it is the name to load for most commands
        t = Path(f).read_text(encoding="utf-8", errors="replace")
        pkg = Path(f).stem
        for mt in re.finditer(r"\\(?:newcommand|NewDocumentCommand|DeclareRobustCommand|providecommand)\*?\s*"
                              r"\{?\\([A-Za-z]+)\}?", t):
            names.setdefault("\\" + mt.group(1), pkg)
        for mt in re.finditer(r"\\(?:newenvironment|NewDocumentEnvironment|newtcolorbox|DeclareTColorBox|"
                              r"NewTColorBox)\*?\s*(?:\[[^\]]*\])?\s*\{([A-Za-z]+)\}", t):
            names.setdefault("env:" + mt.group(1), pkg)
    return names


def uncomment(text: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", text)


def analyse(fragment: str, preamble: str | None) -> dict:
    body = uncomment(fragment)
    needs = []
    for rx, pkg in NEEDS:
        if pkg and re.search(rx, body) and pkg not in needs:
            needs.append(pkg)
    own = meowtex_names()
    used = []
    for mt in re.finditer(r"\\begin\{([A-Za-z]+)\}|\\([A-Za-z]+)", body):
        key = "env:" + mt.group(1) if mt.group(1) else "\\" + mt.group(2)
        if key in own and own[key] not in [u["package"] for u in used if u["name"] == key]:
            used.append({"name": key.replace("env:", "environment "), "package": own[key]})
    result = {"needs": needs, "meowtex": used}
    if preamble is not None:
        pre = uncomment(preamble)
        loaded = {p.strip() for m in re.finditer(r"\\(?:usepackage|RequirePackage)(?:\[[^\]]*\])?\{([^}]+)\}", pre)
                  for p in m.group(1).split(",")}
        cls = re.search(r"\\documentclass(?:\[[^\]]*\])?\{([^}]+)\}", pre)
        have = set(loaded) | CLASS_PROVIDES.get(cls.group(1) if cls else "", set())
        missing = [n for n in needs if not (PROVIDES.get(n, {n}) & have or n in have)]
        result["missing"] = missing
        result["meowtex"] = [u for u in used if u["package"] not in loaded and
                             not ("meowtex" in loaded and u["package"] in ("meowtex", "meowtex-base", "meowtex-language",
                                                                           "meowtex-code", "meowtex-citations"))]
    return result


def body_of(text: str) -> str:
    begin = text.find("\\begin{document}")
    end = text.rfind("\\end{document}")
    if begin < 0:
        return text
    body = text[begin + len("\\begin{document}"):end if end > 0 else None]
    body = re.sub(r"^[ \t]*\\(maketitle|mtxtitlepage|titlepage|listoffigures|listoftables|tableofcontents|printbibliography(\[[^\]]*\])?|"
                  r"bibliographystyle\{[^}]*\}|bibliography\{[^}]*\})[ \t]*\n?", "", body, flags=re.M)
    body = re.sub(r"^(\s*\\(newpage|clearpage|cleardoublepage)\b)+", "", body)
    return body.strip("\n") + "\n"


def compile_fragment(fragment_path: Path, preamble_file: Path | None, needs: list[str], render: str | None) -> dict:
    """Wrap the fragment with \\input and compile it with compile.py."""
    if preamble_file:
        text = preamble_file.read_text(encoding="utf-8", errors="replace")
        pre = text[:text.find("\\begin{document}")] if "\\begin{document}" in text else text
        where = preamble_file.resolve().parent
    else:
        pkgs = [n for n in needs if " " not in n and n not in ("minted", "biblatex")]
        pre = "\\documentclass{article}\n\\usepackage[T1]{fontenc}\n\\usepackage{lmodern}\n" + "".join(
            f"\\usepackage{{{p}}}\n" for p in pkgs)
        if "amsthm (and \\newtheorem)" in needs:
            pre += "\\usepackage{amsthm}\\newtheorem{theorem}{Theorem}\\newtheorem{lemma}{Lemma}\\newtheorem{definition}{Definition}\n"
        where = fragment_path.resolve().parent
    wrapper = where / "meowtex-snippet-check.tex"
    out = Path(tempfile.mkdtemp(prefix="meowtex-snippet-"))
    try:
        wrapper.write_text(pre + "\\begin{document}\n\\input{" + fragment_path.resolve().as_posix() + "}\n\\end{document}\n",
                           encoding="utf-8")
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "compile.py"), str(wrapper), "--output", str(out),
                            "--json", "--force"], capture_output=True, text=True)
        try:
            res = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            res = {"ok": False, "errors": [{"message": r.stderr.strip()[-300:]}]}
        info = {"ok": bool(res.get("ok")), "pages": res.get("pages")}
        errors = [{k: e[k] for k in ("file", "line", "message") if e.get(k) is not None}
                  for e in res.get("errors", [])]
        if errors:
            info["errors"] = errors
        warnings = [w["text"] for w in res.get("warnings", [])]
        if warnings:
            info["warnings"] = warnings
        if render and res.get("ok"):
            base = str(Path(render).with_suffix(""))
            subprocess.run(["pdftoppm", "-png", "-r", "80", "-f", "1", "-l", "1", "-singlefile",
                            res["pdf"], base], capture_output=True)
            info["image"] = base + ".png"
        return info
    finally:
        wrapper.unlink(missing_ok=True)
        aux = where / ".meowtex-aux"
        for f in aux.glob("meowtex-snippet-check*") if aux.exists() else []:
            if f.is_file():
                f.unlink()
        if aux.exists() and not any(aux.iterdir()):
            aux.rmdir()
        shutil.rmtree(out, ignore_errors=True)


def report(result: dict, args) -> None:
    if args.json:
        print(json.dumps({k: v for k, v in result.items() if v not in ([], None, {})}, ensure_ascii=False))
        return
    if "ok" in result:
        print("The fragment compiles." if result["ok"] else "The fragment does not compile:")
        for e in result.get("errors", []):
            print(f"  line {e.get('line', '?')}: {e['message']}")
        for w in result.get("warnings", []):
            print(f"  warning: {w}")
    if result["needs"]:
        print("Packages it needs: " + ", ".join(result["needs"]))
    if result.get("missing"):
        print("Not in the preamble: " + ", ".join(result["missing"]))
    for u in result["meowtex"]:
        print(f"  {u['name']} comes from {u['package']}: load it or replace the command")
    if result.get("image"):
        print(f"Image: {result['image']}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="snippet.py", description="Fragments for someone else's document.")
    sub = ap.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check")
    c.add_argument("fragment")
    c.add_argument("--preamble")
    c.add_argument("--render")
    c.add_argument("--json", action="store_true")
    e = sub.add_parser("extract")
    e.add_argument("document")
    e.add_argument("-o", "--output")
    e.add_argument("--preamble")
    e.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    src = Path(args.fragment if args.command == "check" else args.document)
    pre_file = Path(args.preamble) if args.preamble else None
    for f in (src, pre_file):
        if f and not f.is_file():
            print(f"{f}: file not found", file=sys.stderr)
            return 2
    text = src.read_text(encoding="utf-8", errors="replace")
    preamble = None
    if pre_file:
        full = pre_file.read_text(encoding="utf-8", errors="replace")
        preamble = full[:full.find("\\begin{document}")] if "\\begin{document}" in full else full

    if args.command == "extract":
        fragment = body_of(text)
        result = analyse(fragment, preamble)
        if args.output:
            Path(args.output).write_text(fragment, encoding="utf-8")
            result["fragment"] = args.output
        elif not args.json:
            print(fragment)
        if args.json and not args.output:
            result["text"] = fragment
        report(result, args)
        return 1 if result.get("missing") else 0

    if "\\documentclass" in uncomment(text):
        print(f"{src} is a whole document: use extract to take its body.", file=sys.stderr)
        return 2
    result = analyse(text, preamble)
    result.update(compile_fragment(src, pre_file, result["needs"], args.render))
    report(result, args)
    return 0 if result["ok"] and not result.get("missing") else 1


if __name__ == "__main__":
    sys.exit(main())
