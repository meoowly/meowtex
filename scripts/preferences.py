#!/usr/bin/env python3
"""meowTeX · default preferences for new documents.

  scripts/preferences.py ask                      # questions in the terminal
  scripts/preferences.py set color=wine paper=letter
  scripts/preferences.py show [--json]
  scripts/preferences.py unset color | reset
  scripts/preferences.py apply main.tex           # write them into a document
  scripts/preferences.py path

Preferences are the base for every new document: scripts/new.sh writes them
into the template it copies, chart.py and table.py use the language, and
every script answers in the "messages" language. A request can always ask
for something else; the preferences only fill in what was not said.

Where they are read from (the first file found wins, key by key):
  1. meowtex.json in the document folder or any folder above it (project)
  2. $MEOWTEX_PREFERENCES, if set
  3. $XDG_CONFIG_HOME/meowtex/preferences.json (~/.config/... by default)
"set" writes file 3 (or file 2 when the variable is set); with
--project DIR it writes DIR/meowtex.json instead.

Keys:
  language    document language: es, en, pt, fr, de, it, ca...   (es)
  font        lmodern, termes, pagella, heros or a system font    (lmodern)
  color       palette of documents, slides and posters            (blue)
  cv_color    palette of CVs and cover letters                    (ocean)
  paper       a4, letter, a5 or legal                              (a4)
  citations   style when a document has a bibliography            (apa)
  messages    language of the scripts' messages: es, en, pt       (es)
  engine      auto, pdflatex, xelatex or lualatex                  (auto)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECT_FILE = "meowtex.json"

DEFAULTS = {"language": "es", "font": "lmodern", "color": "blue", "cv_color": "ocean",
            "paper": "a4", "citations": "apa", "messages": "es", "engine": "auto"}
CITATIONS = ("apa", "ieee", "vancouver", "chicago", "iso690", "harvard", "numeric")
PAPERS = ("a4", "letter", "a5", "legal")
ENGINES = ("auto", "pdflatex", "xelatex", "lualatex")
MESSAGES = ("es", "en", "pt")
FONTS = ("lmodern", "termes", "pagella", "heros")

UI = {
    "es": {"bad_key": "No conozco la preferencia «{key}». Hay: {keys}.",
           "bad_value": "Valor no válido para {key}: «{value}». Opciones: {options}.",
           "bad_pair": "Escribe las preferencias como clave=valor (p. ej., color=wine).",
           "saved": "Preferencias guardadas en {path}",
           "removed": "Preferencias borradas ({path})",
           "nothing": "No hay preferencias guardadas; uso los valores por defecto.",
           "applied": "Preferencias aplicadas a {file}: {changes}",
           "unchanged": "{file} ya sigue tus preferencias.",
           "default": "por defecto",
           "intro": "Preferencias de meowTeX. Pulsa Intro para dejar el valor entre corchetes.",
           "q_language": "Idioma de los documentos (es, en, pt, fr, de, it, ca...)",
           "q_font": "Fuente (lmodern = Latin Modern, termes = tipo Times, pagella = tipo Palatino, heros = sin serifa)",
           "q_color": "Paleta de documentos y presentaciones ({options})",
           "q_cv_color": "Paleta de los CV y cartas de presentación",
           "q_paper": "Tamaño de papel (a4, letter, a5, legal)",
           "q_citations": "Estilo de citas cuando haya bibliografía ({options})",
           "q_messages": "Idioma de los mensajes de los scripts (es, en, pt)",
           "q_engine": "Motor de LaTeX (auto, pdflatex, xelatex, lualatex)"},
    "en": {"bad_key": "Unknown preference '{key}'. Available: {keys}.",
           "bad_value": "Invalid value for {key}: '{value}'. Options: {options}.",
           "bad_pair": "Write preferences as key=value (e.g. color=wine).",
           "saved": "Preferences saved in {path}",
           "removed": "Preferences removed ({path})",
           "nothing": "No saved preferences; using the defaults.",
           "applied": "Preferences applied to {file}: {changes}",
           "unchanged": "{file} already follows your preferences.",
           "default": "default",
           "intro": "meowTeX preferences. Press Enter to keep the value in brackets.",
           "q_language": "Document language (es, en, pt, fr, de, it, ca...)",
           "q_font": "Font (lmodern = Latin Modern, termes = Times-like, pagella = Palatino-like, heros = sans serif)",
           "q_color": "Palette for documents and slides ({options})",
           "q_cv_color": "Palette for CVs and cover letters",
           "q_paper": "Paper size (a4, letter, a5, legal)",
           "q_citations": "Citation style when there is a bibliography ({options})",
           "q_messages": "Language of the scripts' messages (es, en, pt)",
           "q_engine": "LaTeX engine (auto, pdflatex, xelatex, lualatex)"},
    "pt": {"bad_key": "Não conheço a preferência «{key}». Há: {keys}.",
           "bad_value": "Valor inválido para {key}: «{value}». Opções: {options}.",
           "bad_pair": "Escreve as preferências como chave=valor (p. ex., color=wine).",
           "saved": "Preferências guardadas em {path}",
           "removed": "Preferências apagadas ({path})",
           "nothing": "Não há preferências guardadas; uso os valores por omissão.",
           "applied": "Preferências aplicadas a {file}: {changes}",
           "unchanged": "{file} já segue as tuas preferências.",
           "default": "por omissão",
           "intro": "Preferências do meowTeX. Carrega em Enter para manter o valor entre parênteses retos.",
           "q_language": "Idioma dos documentos (es, en, pt, fr, de, it, ca...)",
           "q_font": "Tipo de letra (lmodern = Latin Modern, termes = tipo Times, pagella = tipo Palatino, heros = sem serifa)",
           "q_color": "Paleta de documentos e apresentações ({options})",
           "q_cv_color": "Paleta dos CV e cartas de apresentação",
           "q_paper": "Tamanho do papel (a4, letter, a5, legal)",
           "q_citations": "Estilo de citações quando houver bibliografia ({options})",
           "q_messages": "Idioma das mensagens dos scripts (es, en, pt)",
           "q_engine": "Motor de LaTeX (auto, pdflatex, xelatex, lualatex)"},
}


def palettes() -> list[str]:
    """Palette names, read from tex/meowtex-base.sty (the single source)."""
    try:
        text = (ROOT / "tex" / "meowtex-base.sty").read_text(encoding="utf-8")
    except OSError:
        return ["blue"]
    return re.findall(r"^\\mtxdefinepalette\{([\w-]+)\}", text, re.M)


def user_file() -> Path:
    env = os.environ.get("MEOWTEX_PREFERENCES")
    if env:
        return Path(env).expanduser()
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "meowtex" / "preferences.json"


def project_file(start: Path | None) -> Path | None:
    folder = (start or Path.cwd()).resolve()
    if folder.is_file():
        folder = folder.parent
    for d in (folder, *folder.parents):
        f = d / PROJECT_FILE
        if f.is_file():
            return f
    return None


def _read(path: Path | None) -> dict:
    if not path or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: str(v) for k, v in data.items() if k in DEFAULTS} if isinstance(data, dict) else {}


def load(start: Path | None = None) -> dict:
    """Effective preferences: project file over user file over defaults.

    The result also says where each value came from ("sources") and whether
    the user has saved any preference at all ("configured").
    """
    user, project = _read(user_file()), _read(project_file(start))
    prefs, sources = {}, {}
    for key, value in DEFAULTS.items():
        for name, layer in (("project", project), ("user", user)):
            if key in layer:
                prefs[key], sources[key] = layer[key], name
                break
        else:
            prefs[key], sources[key] = value, "default"
    return {"preferences": prefs, "sources": sources, "configured": bool(user or project),
            "user_file": str(user_file()), "project_file": str(project_file(start) or "")}


def get(key: str, start: Path | None = None, only_saved: bool = False) -> str | None:
    """One preference; with only_saved, None when it was never saved."""
    try:
        info = load(start)
    except Exception:  # preferences must never break a script
        return None if only_saved else DEFAULTS.get(key)
    if only_saved and info["sources"].get(key) == "default":
        return None
    return info["preferences"].get(key)


def saved_messages() -> str | None:
    """Saved message language, for the scripts' --messages default."""
    return get("messages", only_saved=True)


def validate(key: str, value: str) -> str | None:
    """Return an error text, or None when the value is valid."""
    options = {"color": palettes(), "cv_color": palettes(), "paper": PAPERS,
               "citations": CITATIONS, "messages": MESSAGES, "engine": ENGINES}.get(key)
    if options and value not in options:
        return ", ".join(options)
    if key == "language" and not re.fullmatch(r"[a-z]{2,3}(-[A-Za-z]{2})?|[a-z]+", value):
        return "es, en, pt, fr, de, it, ca..."
    if key == "font" and not value.strip():
        return ", ".join(FONTS)
    return None


def write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Applying preferences to a .tex file
# ---------------------------------------------------------------------------
PACKAGES = ("meowtex", "meowtex-cv", "meowtex-letter", "meowtex-exam", "meowtex-invoice",
            "meowtex-poster", "meowtex-cheatsheet", "meowtex-language")
WITH_PAPER = ("meowtex", "meowtex-cv", "meowtex-letter", "meowtex-invoice", "meowtex-cheatsheet")
WITH_COLOR = ("meowtex", "meowtex-cv", "meowtex-letter", "meowtex-exam", "meowtex-invoice",
              "meowtex-poster", "meowtex-cheatsheet")
# A template can keep some options as they are with a comment such as
#   % meowtex: keep language, paper
KEEP = re.compile(r"^%\s*meowtex:\s*keep\s+([\w ,]+)$", re.M)
LOAD = re.compile(r"\\(usepackage|usetheme)\s*(?:\[([^\]]*)\])?\s*\{(meowtex[\w-]*)\}")


def _options(text: str) -> list[list[str]]:
    out = []
    for part in [p.strip() for p in text.split(",")] if text.strip() else []:
        k, _, v = part.partition("=")
        out.append([k.strip(), v.strip()] if "=" in part else [part, None])
    return out


def _set(opts: list[list[str]], key: str, value: str, add: bool = True) -> bool:
    for o in opts:
        if o[0] == key:
            if o[1] == value:
                return False
            o[1] = value
            return True
    if add:
        opts.append([key, value])
        return True
    return False


def apply(text: str, prefs: dict) -> tuple[str, list[str]]:
    keep = {k.strip() for m in KEEP.finditer(text) for k in m.group(1).split(",")}
    changes: list[str] = []

    def edit(m: re.Match) -> str:
        command, raw, pkg = m.group(1), m.group(2) or "", m.group(3)
        theme = command == "usetheme"
        if not theme and pkg not in PACKAGES:
            return m.group(0)
        opts = _options(raw)
        names = {o[0] for o in opts}
        apa = ("format", "apa") in [tuple(o) for o in opts]
        cv = pkg == "meowtex-cv" or ("letterhead", "cv") in [tuple(o) for o in opts]
        changed = []
        if theme:
            if "color" not in keep and _set(opts, "color", prefs["color"]):
                changed.append("color")
        else:
            if "language" not in keep and _set(opts, "language", prefs["language"]):
                changed.append("language")
            if "font" not in keep and not apa and _set(opts, "font", prefs["font"], add=prefs["font"] != "lmodern"):
                changed.append("font")
            if pkg in WITH_COLOR and "color" not in keep:
                color = prefs["cv_color"] if cv else prefs["color"]
                default = "ocean" if pkg == "meowtex-cv" else "blue"
                if _set(opts, "color", color, add=color != default):
                    changed.append("color")
            if pkg in WITH_PAPER and "paper" not in keep and not apa:
                if _set(opts, "paper", prefs["paper"], add=prefs["paper"] != "a4"):
                    changed.append("paper")
            if "citations" in names and "citations" not in keep and not apa and _set(opts, "citations", prefs["citations"], add=False):
                changed.append("citations")
        if not changed:
            return m.group(0)
        changes.extend(f"{k}={dict((o[0], o[1]) for o in opts)[k]}" for k in changed)
        body = ", ".join(k if v is None else f"{k}={v}" for k, v in opts)
        return f"\\{command}[{body}]{{{pkg}}}"

    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.lstrip().startswith("%"):
            continue
        code, sep, comment = line.partition("%") if "\\%" not in line else (line, "", "")
        lines[i] = LOAD.sub(edit, code) + sep + comment
    return "\n".join(lines), changes


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------
def message_language(arg: str | None) -> str:
    cand = arg or os.environ.get("MEOW_LANG") or saved_messages() or os.environ.get("LANG", "es")[:2]
    return cand if cand in UI else ("en" if cand not in ("es", "pt", "gl", "ca") else "es")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Preferencias por defecto de meowTeX para documentos nuevos.")
    ap.add_argument("--messages", choices=sorted(UI))
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("show")
    p.add_argument("--json", action="store_true")
    p.add_argument("--dir", help="carpeta del documento (busca meowtex.json hacia arriba)")
    p = sub.add_parser("set")
    p.add_argument("pairs", nargs="+", metavar="clave=valor")
    p.add_argument("--project", metavar="DIR", help="guarda en DIR/meowtex.json")
    p = sub.add_parser("unset")
    p.add_argument("keys", nargs="+")
    p.add_argument("--project", metavar="DIR")
    p = sub.add_parser("reset")
    p.add_argument("--project", metavar="DIR")
    sub.add_parser("ask")
    p = sub.add_parser("apply")
    p.add_argument("file")
    p.add_argument("--dry-run", action="store_true")
    sub.add_parser("path")
    a = ap.parse_args(argv)
    ui = UI[message_language(a.messages)]

    def target(project: str | None) -> Path:
        return Path(project) / PROJECT_FILE if project else user_file()

    if a.command == "path":
        print(user_file())
        return 0
    if a.command == "show":
        info = load(Path(a.dir) if a.dir else None)
        if a.json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return 0
        if not info["configured"]:
            print(ui["nothing"])
        for k, v in info["preferences"].items():
            src = info["sources"][k]
            print(f"  {k:<10} {v}" + (f"   ({ui['default']})" if src == "default" else f"   [{src}]"))
        return 0
    if a.command in ("set", "ask"):
        path = target(getattr(a, "project", None))
        data = _read(path)
        if a.command == "set":
            pairs = []
            for pair in a.pairs:
                if "=" not in pair:
                    print(ui["bad_pair"], file=sys.stderr)
                    return 2
                pairs.append([s.strip() for s in pair.split("=", 1)])
        else:
            print(ui["intro"])
            current = load()["preferences"]
            pairs = []
            for key in DEFAULTS:
                options = ", ".join(palettes()) if key == "color" else ", ".join(CITATIONS)
                while True:
                    try:
                        answer = input(f"{ui['q_' + key].format(options=options)} [{current[key]}]: ").strip()
                    except EOFError:
                        answer = ""
                    value = answer or current[key]
                    error = validate(key, value)
                    if not error:
                        break
                    print("  " + ui["bad_value"].format(key=key, value=value, options=error))
                pairs.append([key, value])
        for key, value in pairs:
            if key not in DEFAULTS:
                print(ui["bad_key"].format(key=key, keys=", ".join(DEFAULTS)), file=sys.stderr)
                return 2
            error = validate(key, value)
            if error:
                print(ui["bad_value"].format(key=key, value=value, options=error), file=sys.stderr)
                return 2
            data[key] = value
        write(path, data)
        print(ui["saved"].format(path=path))
        return 0
    if a.command == "unset":
        path = target(a.project)
        data = _read(path)
        for key in a.keys:
            if key not in DEFAULTS:
                print(ui["bad_key"].format(key=key, keys=", ".join(DEFAULTS)), file=sys.stderr)
                return 2
            data.pop(key, None)
        write(path, data)
        print(ui["saved"].format(path=path))
        return 0
    if a.command == "reset":
        path = target(a.project)
        if path.is_file():
            path.unlink()
        print(ui["removed"].format(path=path))
        return 0
    if a.command == "apply":
        f = Path(a.file)
        prefs = load(f.parent)["preferences"]
        text, changes = apply(f.read_text(encoding="utf-8"), prefs)
        if not changes:
            print(ui["unchanged"].format(file=f.name))
            return 0
        if not a.dry_run:
            f.write_text(text, encoding="utf-8")
        print(ui["applied"].format(file=f.name, changes=", ".join(changes)))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
