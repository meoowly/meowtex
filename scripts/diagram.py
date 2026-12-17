#!/usr/bin/env python3
"""meowTeX · Mermaid, Graphviz and PlantUML diagrams to PDF for LaTeX.

  scripts/diagram.py flow.mmd                  # flow.pdf next to it
  scripts/diagram.py deps.dot classes.puml     # several at once
  scripts/diagram.py flow.mmd -o figures/flow.pdf --color oceano
  scripts/diagram.py flow.mmd --formato png    # also svg

Sources by extension:
  .mmd .mermaid      Mermaid (mermaid-cli 'mmdc', or npx @mermaid-js/mermaid-cli)
  .dot .gv           Graphviz ('dot'; a layout= attribute in the file picks
                     neato, fdp, circo...)
  .puml .plantuml .pu  PlantUML ('plantuml', SVG converted with rsvg-convert)

The diagrams get the meowTeX look: Latin Modern text, the palette colour
for borders, grey lines, no shadows. Attributes written in the source always
win; --sin-estilo keeps each tool's default look.

In a document, \\diagramaexterno{flow.mmd} (meowtex-diagrams) includes the
PDF, and scripts/compile.py regenerates it when the source has changed.

Options: -o OUT (only with one source), --formato pdf|png|svg, --color
azul|oceano|gris|verde|burdeos, --sin-estilo, --json, --mensajes es|en|pt.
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

PALETAS = {"azul": "#1F3A5F", "oceano": "#14628F", "gris": "#2B2B2B",
           "verde": "#1E4D3B", "burdeos": "#5C1A1B"}
FONDO, LINEA, TEXTO = "#F4F6F8", "#5F6368", "#1A1A1A"
FUENTE = "Latin Modern Roman"
# Pango reads a trailing "Roman" as a style; the comma marks it as a family.
FUENTE_PANGO = FUENTE + ","

TIPOS = {".mmd": "mermaid", ".mermaid": "mermaid", ".dot": "graphviz", ".gv": "graphviz",
         ".puml": "plantuml", ".plantuml": "plantuml", ".pu": "plantuml"}

UI = {
    "es": {"no_existe": "No existe {x}.",
           "tipo": "{x}: extensión desconocida (usa .mmd, .dot/.gv o .puml).",
           "uno": "-o solo vale con un único diagrama.",
           "falta_mermaid": "Para Mermaid hace falta mermaid-cli: npm install -g @mermaid-js/mermaid-cli (y Chrome o Chromium).",
           "falta_dot": "Para Graphviz hace falta 'dot': apt install graphviz · brew install graphviz.",
           "falta_plantuml": "Para PlantUML hace falta 'plantuml' (y Java): apt install plantuml · brew install plantuml.",
           "falta_rsvg": "Para pasar PlantUML a PDF hace falta rsvg-convert: apt install librsvg2-bin · brew install librsvg.",
           "fallo": "{x} no se pudo generar:\n{e}",
           "ok": "{x} → {y}"},
    "en": {"no_existe": "{x} does not exist.",
           "tipo": "{x}: unknown extension (use .mmd, .dot/.gv or .puml).",
           "uno": "-o only works with a single diagram.",
           "falta_mermaid": "Mermaid needs mermaid-cli: npm install -g @mermaid-js/mermaid-cli (and Chrome or Chromium).",
           "falta_dot": "Graphviz needs 'dot': apt install graphviz · brew install graphviz.",
           "falta_plantuml": "PlantUML needs 'plantuml' (and Java): apt install plantuml · brew install plantuml.",
           "falta_rsvg": "Converting PlantUML to PDF needs rsvg-convert: apt install librsvg2-bin · brew install librsvg.",
           "fallo": "{x} could not be generated:\n{e}",
           "ok": "{x} → {y}"},
    "pt": {"no_existe": "{x} não existe.",
           "tipo": "{x}: extensão desconhecida (use .mmd, .dot/.gv ou .puml).",
           "uno": "-o só funciona com um único diagrama.",
           "falta_mermaid": "Para Mermaid é preciso o mermaid-cli: npm install -g @mermaid-js/mermaid-cli (e Chrome ou Chromium).",
           "falta_dot": "Para Graphviz é preciso o 'dot': apt install graphviz · brew install graphviz.",
           "falta_plantuml": "Para PlantUML é preciso o 'plantuml' (e Java): apt install plantuml · brew install plantuml.",
           "falta_rsvg": "Para converter PlantUML em PDF é preciso o rsvg-convert: apt install librsvg2-bin · brew install librsvg.",
           "fallo": "Não foi possível gerar {x}:\n{e}",
           "ok": "{x} → {y}"},
}


class Fallo(Exception):
    pass


def idioma(forzado: str | None) -> str:
    if forzado:
        return forzado
    lang = (os.environ.get("MEOW_LANG") or os.environ.get("LANG") or "es")[:2].lower()
    return lang if lang in UI else "es"


def correr(cmd: list[str], nombre: str, ui: dict, **kw) -> None:
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                       errors="replace", **kw)
    if p.returncode != 0:
        raise Fallo(ui["fallo"].format(x=nombre, e=(p.stderr or p.stdout).strip()[-1200:]))


def chrome() -> str | None:
    """A Chrome/Chromium for mermaid-cli's puppeteer."""
    for var in ("PUPPETEER_EXECUTABLE_PATH", "MEOW_CHROME"):
        if os.environ.get(var) and Path(os.environ[var]).exists():
            return os.environ[var]
    candidatos = sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"), reverse=True)
    candidatos += [shutil.which(x) or "" for x in ("chromium", "chromium-browser", "google-chrome",
                                                    "google-chrome-stable")]
    candidatos += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                   "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    return next((c for c in candidatos if c and Path(c).exists()), None)


def mermaid(fuente: Path, salida: Path, formato: str, color: str | None, ui: dict) -> None:
    mmdc = shutil.which("mmdc")
    local = Path(__file__).resolve().parent.parent / "node_modules" / ".bin" / "mmdc"
    if mmdc:
        base = [mmdc]
    elif local.exists():
        base = [str(local)]
    elif shutil.which("npx"):
        base = ["npx", "--yes", "@mermaid-js/mermaid-cli"]
    else:
        raise Fallo(ui["falta_mermaid"])
    with tempfile.TemporaryDirectory() as tmp:
        cmd = base + ["-i", str(fuente), "-o", str(salida), "-q", "-b", "transparent"]
        if color:
            config = {"theme": "base", "themeVariables": {
                "fontFamily": f"{FUENTE}, serif", "fontSize": "15px",
                "primaryColor": FONDO, "primaryBorderColor": color, "primaryTextColor": TEXTO,
                "secondaryColor": "#E9EDF2", "tertiaryColor": "#FFFFFF",
                "lineColor": LINEA, "textColor": TEXTO, "noteBkgColor": "#FFF8E1",
                "noteBorderColor": "#C8B575", "clusterBkg": "#FAFBFC", "clusterBorder": "#C8CDD3",
                "actorBorder": color, "actorBkg": FONDO, "signalColor": LINEA,
                "edgeLabelBackground": "#FFFFFF"},
                "flowchart": {"curve": "basis", "htmlLabels": True}}
            (Path(tmp) / "config.json").write_text(json.dumps(config), encoding="utf-8")
            cmd += ["-c", str(Path(tmp) / "config.json")]
        navegador = chrome()
        # Chrome refuses to start as root without --no-sandbox (containers, CI).
        pp = {"args": ["--no-sandbox", "--disable-gpu"]}
        if navegador:
            pp["executablePath"] = navegador
        (Path(tmp) / "puppeteer.json").write_text(json.dumps(pp), encoding="utf-8")
        cmd += ["-p", str(Path(tmp) / "puppeteer.json")]
        if formato == "pdf":
            cmd.append("--pdfFit")
        elif formato == "png":
            cmd += ["-s", "3"]
        correr(cmd, fuente.name, ui)


def graphviz(fuente: Path, salida: Path, formato: str, color: str | None, ui: dict) -> None:
    dot = shutil.which("dot")
    if not dot:
        raise Fallo(ui["falta_dot"])
    cmd = [dot, f"-T{formato}" + (":cairo" if formato == "pdf" else ""), "-o", str(salida)]
    if formato == "png":
        cmd.append("-Gdpi=200")
    if color:
        # Defaults only: attributes written in the .dot file take precedence.
        cmd += [f"-Gfontname={FUENTE_PANGO}", f"-Nfontname={FUENTE_PANGO}", f"-Efontname={FUENTE_PANGO}",
                "-Gfontsize=13", "-Nfontsize=12", "-Efontsize=10", "-Gbgcolor=transparent",
                "-Nshape=box", "-Nstyle=rounded,filled", f"-Nfillcolor={FONDO}", f"-Ncolor={color}",
                "-Npenwidth=1.1", f"-Nfontcolor={TEXTO}", f"-Ecolor={LINEA}", "-Earrowsize=0.7",
                "-Gnodesep=0.4", "-Granksep=0.45"]
    correr(cmd + [str(fuente)], fuente.name, ui)


def plantuml(fuente: Path, salida: Path, formato: str, color: str | None, ui: dict) -> None:
    pu = shutil.which("plantuml")
    if not pu:
        raise Fallo(ui["falta_plantuml"])
    if formato == "pdf" and not shutil.which("rsvg-convert"):
        raise Fallo(ui["falta_rsvg"])
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [pu, "-charset", "UTF-8", "-tsvg" if formato != "png" else "-tpng", "-o", tmp]
        if color:
            cmd += [f"-SdefaultFontName={FUENTE}", "-SdefaultFontSize=13", "-Sshadowing=false",
                    "-SroundCorner=8", "-SbackgroundColor=transparent", f"-SArrowColor={LINEA}",
                    f"-SBorderColor={color}", f"-SClassBorderColor={color}",
                    f"-SClassBackgroundColor={FONDO}", f"-SActivityBorderColor={color}",
                    f"-SActivityBackgroundColor={FONDO}", f"-SParticipantBorderColor={color}",
                    f"-SParticipantBackgroundColor={FONDO}", f"-SActorBorderColor={color}",
                    f"-SComponentBorderColor={color}", f"-SComponentBackgroundColor={FONDO}",
                    f"-SStateBorderColor={color}", f"-SStateBackgroundColor={FONDO}",
                    f"-SUsecaseBorderColor={color}", f"-SUsecaseBackgroundColor={FONDO}",
                    f"-SSequenceLifeLineBorderColor={LINEA}", f"-SNoteBorderColor=#C8B575",
                    "-SNoteBackgroundColor=#FFF8E1"]
        correr(cmd + [str(fuente)], fuente.name, ui)
        generado = next(Path(tmp).glob("*." + ("png" if formato == "png" else "svg")), None)
        if not generado:
            raise Fallo(ui["fallo"].format(x=fuente.name, e="plantuml no generó ningún archivo"))
        if formato == "pdf":
            correr(["rsvg-convert", "-f", "pdf", "-o", str(salida), str(generado)], fuente.name, ui)
        else:
            shutil.copy2(generado, salida)


GENERADORES = {"mermaid": mermaid, "graphviz": graphviz, "plantuml": plantuml}


def generar(fuente: Path, salida: Path | None = None, formato: str = "pdf",
            color: str | None = "azul", lang: str = "es") -> Path:
    """Build one diagram; raises Fallo with a translated message. Used by compile.py."""
    ui = UI.get(lang, UI["es"])
    tipo = TIPOS.get(fuente.suffix.lower())
    if not tipo:
        raise Fallo(ui["tipo"].format(x=fuente.name))
    if not fuente.is_file():
        raise Fallo(ui["no_existe"].format(x=fuente))
    salida = salida or fuente.with_suffix("." + formato)
    salida.parent.mkdir(parents=True, exist_ok=True)
    hex_color = PALETAS.get(color, color) if color else None
    GENERADORES[tipo](fuente, salida, formato, hex_color, ui)
    return salida


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="meowTeX · diagramas Mermaid, Graphviz y PlantUML")
    ap.add_argument("fuentes", nargs="+")
    ap.add_argument("-o", "--salida")
    ap.add_argument("--formato", choices=["pdf", "png", "svg"], default="pdf")
    ap.add_argument("--color", default="azul")
    ap.add_argument("--sin-estilo", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--mensajes", choices=sorted(UI))
    a = ap.parse_args(argv)
    lang = idioma(a.mensajes)
    ui = UI[lang]
    resultados, codigo = [], 0
    if a.salida and len(a.fuentes) > 1:
        print(ui["uno"], file=sys.stderr)
        return 2
    for f in a.fuentes:
        fuente = Path(f).resolve()
        try:
            salida = generar(fuente, Path(a.salida).resolve() if a.salida else None, a.formato,
                             None if a.sin_estilo else a.color, lang)
            resultados.append({"fuente": str(fuente), "salida": str(salida), "ok": True})
            if not a.json:
                print(ui["ok"].format(x=fuente.name, y=salida))
        except Fallo as e:
            codigo = 1
            resultados.append({"fuente": str(fuente), "ok": False, "mensaje": str(e)})
            if not a.json:
                print(str(e), file=sys.stderr)
    if a.json:
        print(json.dumps({"ok": codigo == 0, "diagramas": resultados}, ensure_ascii=False, indent=2))
    return codigo


if __name__ == "__main__":
    sys.exit(main())
