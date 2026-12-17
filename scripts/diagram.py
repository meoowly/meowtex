#!/usr/bin/env python3
"""meowTeX · Mermaid, Graphviz and PlantUML diagrams to PDF for LaTeX.

  scripts/diagram.py flow.mmd                  # flow.pdf next to it
  scripts/diagram.py deps.dot classes.puml     # several at once
  scripts/diagram.py flow.mmd -o figures/flow.pdf --color ocean
  scripts/diagram.py flow.mmd --format png    # also svg

Sources by extension:
  .mmd .mermaid      Mermaid (mermaid-cli 'mmdc', or npx @mermaid-js/mermaid-cli)
  .dot .gv           Graphviz ('dot'; a layout= attribute in the file picks
                     neato, fdp, circo...)
  .puml .plantuml .pu  PlantUML ('plantuml', SVG converted with rsvg-convert)

The diagrams get the meowTeX look: Latin Modern text, the palette colour
for borders, grey lines, no shadows. Attributes written in the source always
win; --no-style keeps each tool's default look.

In a document, \\externaldiagram{flow.mmd} (meowtex-diagrams) includes the
PDF, and scripts/compile.py regenerates it when the source has changed.

Options: -o OUT (only with one source), --format pdf|png|svg, --color
PALETTE (blue, wine, blues...) or #RRGGBB, --no-style, --json, --messages es|en|pt.
Mermaid needs a Chrome/Chromium: it is found automatically or taken from
PUPPETEER_EXECUTABLE_PATH.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preferences import saved_messages  # noqa: E402

# Primary colour of each palette in tex/meowtex-base.sty
PALETTES = {"blue": "#1F3A5F", "ocean": "#14628F", "gray": "#2B2B2B",
            "green": "#1E4D3B", "burgundy": "#5C1A1B", "slate": "#2F3E4E",
            "teal": "#0F4C5C", "earth": "#4E3426", "navy-gold": "#1B2A4A",
            "blues": "#0B2545", "greens": "#1B4332", "wine": "#5E1224",
            "plum": "#3C1E4F"}
BACKGROUND, LINE, TEXT = "#F4F6F8", "#5F6368", "#1A1A1A"
FONT = "Latin Modern Roman"
# Pango reads a trailing "Roman" as a style; the comma marks it as a family.
FONT_PANGO = FONT + ","

TYPES = {".mmd": "mermaid", ".mermaid": "mermaid", ".dot": "graphviz", ".gv": "graphviz",
         ".puml": "plantuml", ".plantuml": "plantuml", ".pu": "plantuml"}

UI = {
    "es": {"not_found": "No existe {x}.",
           "type": "{x}: extensión desconocida (usa .mmd, .dot/.gv o .puml).",
           "one": "-o solo vale con un único diagrama.",
           "missing_mermaid": "Para Mermaid hace falta mermaid-cli: npm install -g @mermaid-js/mermaid-cli (y Chrome o Chromium).",
           "missing_dot": "Para Graphviz hace falta 'dot': apt install graphviz · brew install graphviz.",
           "missing_plantuml": "Para PlantUML hace falta 'plantuml' (y Java): apt install plantuml · brew install plantuml.",
           "missing_rsvg": "Para pasar PlantUML a PDF hace falta rsvg-convert: apt install librsvg2-bin · brew install librsvg.",
           "failure": "{x} no se pudo generar:\n{e}",
           "ok": "{x} → {y}"},
    "en": {"not_found": "{x} does not exist.",
           "type": "{x}: unknown extension (use .mmd, .dot/.gv or .puml).",
           "one": "-o only works with a single diagram.",
           "missing_mermaid": "Mermaid needs mermaid-cli: npm install -g @mermaid-js/mermaid-cli (and Chrome or Chromium).",
           "missing_dot": "Graphviz needs 'dot': apt install graphviz · brew install graphviz.",
           "missing_plantuml": "PlantUML needs 'plantuml' (and Java): apt install plantuml · brew install plantuml.",
           "missing_rsvg": "Converting PlantUML to PDF needs rsvg-convert: apt install librsvg2-bin · brew install librsvg.",
           "failure": "{x} could not be generated:\n{e}",
           "ok": "{x} → {y}"},
    "pt": {"not_found": "{x} não existe.",
           "type": "{x}: extensão desconhecida (use .mmd, .dot/.gv ou .puml).",
           "one": "-o só funciona com um único diagrama.",
           "missing_mermaid": "Para Mermaid é preciso o mermaid-cli: npm install -g @mermaid-js/mermaid-cli (e Chrome ou Chromium).",
           "missing_dot": "Para Graphviz é preciso o 'dot': apt install graphviz · brew install graphviz.",
           "missing_plantuml": "Para PlantUML é preciso o 'plantuml' (e Java): apt install plantuml · brew install plantuml.",
           "missing_rsvg": "Para converter PlantUML em PDF é preciso o rsvg-convert: apt install librsvg2-bin · brew install librsvg.",
           "failure": "Não foi possível gerar {x}:\n{e}",
           "ok": "{x} → {y}"},
}


class Failure(Exception):
    pass


def language(forced: str | None) -> str:
    if forced:
        return forced
    lang = (os.environ.get("MEOW_LANG") or saved_messages() or os.environ.get("LANG") or "es")[:2].lower()
    return lang if lang in UI else "es"


def run(cmd: list[str], name: str, ui: dict, **kw) -> None:
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                       errors="replace", **kw)
    if p.returncode != 0:
        raise Failure(ui["failure"].format(x=name, e=(p.stderr or p.stdout).strip()[-1200:]))


def chrome() -> str | None:
    """A Chrome/Chromium for mermaid-cli's puppeteer."""
    for var in ("PUPPETEER_EXECUTABLE_PATH", "MEOW_CHROME"):
        if os.environ.get(var) and Path(os.environ[var]).exists():
            return os.environ[var]
    candidates = sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"), reverse=True)
    candidates += [shutil.which(x) or "" for x in ("chromium", "chromium-browser", "google-chrome",
                                                    "google-chrome-stable")]
    candidates += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                   "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    return next((c for c in candidates if c and Path(c).exists()), None)


def mermaid(source: Path, output: Path, format: str, color: str | None, ui: dict) -> None:
    mmdc = shutil.which("mmdc")
    local = Path(__file__).resolve().parent.parent / "node_modules" / ".bin" / "mmdc"
    if mmdc:
        base = [mmdc]
    elif local.exists():
        base = [str(local)]
    elif shutil.which("npx"):
        base = ["npx", "--yes", "@mermaid-js/mermaid-cli"]
    else:
        raise Failure(ui["missing_mermaid"])
    with tempfile.TemporaryDirectory() as tmp:
        cmd = base + ["-i", str(source), "-o", str(output), "-q", "-b", "transparent"]
        if color:
            config = {"theme": "base", "themeVariables": {
                "fontFamily": f"{FONT}, serif", "fontSize": "15px",
                "primaryColor": BACKGROUND, "primaryBorderColor": color, "primaryTextColor": TEXT,
                "secondaryColor": "#E9EDF2", "tertiaryColor": "#FFFFFF",
                "lineColor": LINE, "textColor": TEXT, "noteBkgColor": "#FFF8E1",
                "noteBorderColor": "#C8B575", "clusterBkg": "#FAFBFC", "clusterBorder": "#C8CDD3",
                "actorBorder": color, "actorBkg": BACKGROUND, "signalColor": LINE,
                "edgeLabelBackground": "#FFFFFF"},
                "flowchart": {"curve": "basis", "htmlLabels": True}}
            (Path(tmp) / "config.json").write_text(json.dumps(config), encoding="utf-8")
            cmd += ["-c", str(Path(tmp) / "config.json")]
        browser = chrome()
        # Chrome refuses to start as root without --no-sandbox (containers, CI).
        pp = {"args": ["--no-sandbox", "--disable-gpu"]}
        if browser:
            pp["executablePath"] = browser
        (Path(tmp) / "puppeteer.json").write_text(json.dumps(pp), encoding="utf-8")
        cmd += ["-p", str(Path(tmp) / "puppeteer.json")]
        if format == "pdf":
            cmd.append("--pdfFit")
        elif format == "png":
            cmd += ["-s", "3"]
        run(cmd, source.name, ui)


def graphviz(source: Path, output: Path, format: str, color: str | None, ui: dict) -> None:
    dot = shutil.which("dot")
    if not dot:
        raise Failure(ui["missing_dot"])
    cmd = [dot, f"-T{format}" + (":cairo" if format == "pdf" else ""), "-o", str(output)]
    if format == "png":
        cmd.append("-Gdpi=200")
    if color:
        # Defaults only: attributes written in the .dot file take precedence.
        cmd += [f"-Gfontname={FONT_PANGO}", f"-Nfontname={FONT_PANGO}", f"-Efontname={FONT_PANGO}",
                "-Gfontsize=13", "-Nfontsize=12", "-Efontsize=10", "-Gbgcolor=transparent",
                "-Nshape=box", "-Nstyle=rounded,filled", f"-Nfillcolor={BACKGROUND}", f"-Ncolor={color}",
                "-Npenwidth=1.1", f"-Nfontcolor={TEXT}", f"-Ecolor={LINE}", "-Earrowsize=0.7",
                "-Gnodesep=0.4", "-Granksep=0.45"]
    run(cmd + [str(source)], source.name, ui)


def plantuml(source: Path, output: Path, format: str, color: str | None, ui: dict) -> None:
    pu = shutil.which("plantuml")
    if not pu:
        raise Failure(ui["missing_plantuml"])
    if format == "pdf" and not shutil.which("rsvg-convert"):
        raise Failure(ui["missing_rsvg"])
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [pu, "-charset", "UTF-8", "-tsvg" if format != "png" else "-tpng", "-o", tmp]
        if color:
            cmd += [f"-SdefaultFontName={FONT}", "-SdefaultFontSize=13", "-Sshadowing=false",
                    "-SroundCorner=8", "-SbackgroundColor=transparent", f"-SArrowColor={LINE}",
                    f"-SBorderColor={color}", f"-SClassBorderColor={color}",
                    f"-SClassBackgroundColor={BACKGROUND}", f"-SActivityBorderColor={color}",
                    f"-SActivityBackgroundColor={BACKGROUND}", f"-SParticipantBorderColor={color}",
                    f"-SParticipantBackgroundColor={BACKGROUND}", f"-SActorBorderColor={color}",
                    f"-SComponentBorderColor={color}", f"-SComponentBackgroundColor={BACKGROUND}",
                    f"-SStateBorderColor={color}", f"-SStateBackgroundColor={BACKGROUND}",
                    f"-SUsecaseBorderColor={color}", f"-SUsecaseBackgroundColor={BACKGROUND}",
                    f"-SSequenceLifeLineBorderColor={LINE}", f"-SNoteBorderColor=#C8B575",
                    "-SNoteBackgroundColor=#FFF8E1"]
        run(cmd + [str(source)], source.name, ui)
        generated = next(Path(tmp).glob("*." + ("png" if format == "png" else "svg")), None)
        if not generated:
            raise Failure(ui["failure"].format(x=source.name, e="plantuml no generó ningún archivo"))
        if format == "pdf":
            run(["rsvg-convert", "-f", "pdf", "-o", str(output), str(generated)], source.name, ui)
        else:
            shutil.copy2(generated, output)


GENERATORS = {"mermaid": mermaid, "graphviz": graphviz, "plantuml": plantuml}


def generate(source: Path, output: Path | None = None, format: str = "pdf",
            color: str | None = "blue", lang: str = "es") -> Path:
    """Build one diagram; raises Fallo with a translated message. Used by compile.py."""
    ui = UI.get(lang, UI["es"])
    type = TYPES.get(source.suffix.lower())
    if not type:
        raise Failure(ui["type"].format(x=source.name))
    if not source.is_file():
        raise Failure(ui["not_found"].format(x=source))
    output = output or source.with_suffix("." + format)
    output.parent.mkdir(parents=True, exist_ok=True)
    hex_color = PALETTES.get(color, color) if color else None
    GENERATORS[type](source, output, format, hex_color, ui)
    return output


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="meowTeX · diagramas Mermaid, Graphviz y PlantUML")
    ap.add_argument("sources", nargs="+")
    ap.add_argument("-o", "--output")
    ap.add_argument("--format", choices=["pdf", "png", "svg"], default="pdf")
    ap.add_argument("--color", default="blue")
    ap.add_argument("--no-style", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--messages", choices=sorted(UI))
    a = ap.parse_args(argv)
    lang = language(a.messages)
    ui = UI[lang]
    results, code = [], 0
    if a.output and len(a.sources) > 1:
        print(ui["one"], file=sys.stderr)
        return 2
    for f in a.sources:
        source = Path(f).resolve()
        try:
            output = generate(source, Path(a.output).resolve() if a.output else None, a.format,
                             None if a.no_style else a.color, lang)
            results.append({"source": str(source), "output": str(output), "ok": True})
            if not a.json:
                print(ui["ok"].format(x=source.name, y=output))
        except Failure as e:
            code = 1
            results.append({"source": str(source), "ok": False, "message": str(e)})
            if not a.json:
                print(str(e), file=sys.stderr)
    if a.json:
        print(json.dumps({"ok": code == 0, "diagrams": results}, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
