#!/usr/bin/env python3
"""meowTeX · from scanned, photographed or handwritten pages to LaTeX.

Prepares the work so that Claude (or a person) can transcribe the pages in
small batches, looking at each page image, and keeps track of what is left.

  scripts/transcribe.py prepare notes.pdf --profile math
  scripts/transcribe.py prepare photo1.jpg photo2.jpg --profile general --language en
  scripts/transcribe.py prepare contract.pdf --profile legal -o contract-latex
  scripts/transcribe.py status notes-latex [--json]

prepare
  * renders every PDF page to pages/pNNN.png (input images are copied);
    --halves also writes the top and bottom halves (pNNNa/pNNNb) at the
    same resolution, which helps with small handwriting;
  * saves the text layer of digital PDFs to pages/pNNN.txt as a draft;
  * splits the pages into batches (parts/batch-NN.tex), each with the list
    of its images and the rules of the profile, marked as pending;
  * writes main.tex (meowTeX + meowtex-transcription) that \\input's every
    batch, and manifest.json.
  Profiles: general, notes (handwritten notes), math, business,
  legal. Options: -o FOLDER, --language, --batch N, --dpi N, --halves,
  --gray, --title, --json, --messages.

status
  Lists done and pending batches (a batch is done when its
  "% meowtex: pending" line is gone), the next batch with its images,
  and how many \\doubtful and \\unreadable marks remain.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preferences import get as preference, saved_messages  # noqa: E402

PENDING = "% meowtex: pending"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".gif", ".bmp"}

UI = {
    "es": {"not_found": "No existe {x}.",
           "type": "{x} no es un PDF ni una imagen.",
           "missing": "Falta pdftoppm (poppler-utils) para leer PDF.",
           "exists": "{x} ya existe y no está vacía; usa otra carpeta con -o.",
           "ready": "Páginas: {p}. Lotes: {l}. Carpeta: {dir}.",
           "text": "{n} de {p} páginas tienen texto digital (pages/pNNN.txt): úsalo como borrador y compruébalo con la imagen.",
           "next": "Siguiente: {batch} (páginas {pages}). Imágenes: {imgs}",
           "all_done": "Todos los lotes están transcritos. Compila main.tex y revisa las marcas.",
           "marks": "Marcas por revisar: {d} \\doubtful, {i} \\unreadable.",
           "summary": "Lotes transcritos: {done} de {total}.",
           "no_manifest": "{x} no tiene manifest.json: prepárala con 'transcribe.py prepare'."},
    "en": {"not_found": "{x} does not exist.",
           "type": "{x} is neither a PDF nor an image.",
           "missing": "pdftoppm (poppler-utils) is needed to read PDFs.",
           "exists": "{x} already exists and is not empty; choose another folder with -o.",
           "ready": "Pages: {p}. Batches: {l}. Folder: {dir}.",
           "text": "{n} of {p} pages have a digital text layer (pages/pNNN.txt): use it as a draft and check it against the image.",
           "next": "Next: {batch} (pages {pages}). Images: {imgs}",
           "all_done": "Every batch is transcribed. Compile main.tex and check the marks.",
           "marks": "Marks to check: {d} \\doubtful, {i} \\unreadable.",
           "summary": "Batches transcribed: {done} of {total}.",
           "no_manifest": "{x} has no manifest.json: prepare it with 'transcribe.py prepare'."},
    "pt": {"not_found": "{x} não existe.",
           "type": "{x} não é um PDF nem uma imagem.",
           "missing": "Falta o pdftoppm (poppler-utils) para ler PDF.",
           "exists": "{x} já existe e não está vazia; escolha outra pasta com -o.",
           "ready": "Páginas: {p}. Lotes: {l}. Pasta: {dir}.",
           "text": "{n} de {p} páginas têm texto digital (pages/pNNN.txt): use-o como rascunho e confirme com a imagem.",
           "next": "Seguinte: {batch} (páginas {pages}). Imagens: {imgs}",
           "all_done": "Todos os lotes estão transcritos. Compile o main.tex e reveja as marcas.",
           "marks": "Marcas por rever: {d} \\doubtful, {i} \\unreadable.",
           "summary": "Lotes transcritos: {done} de {total}.",
           "no_manifest": "{x} não tem manifest.json: prepare-a com 'transcribe.py prepare'."},
}

# Per profile: default batch size, extra packages, document class and the
# rules repeated at the top of every batch file (read by Claude, in English).
PROFILES = {
    "general": {
        "batch": 5, "doc_class": "article", "packages": [],
        "rules": [
            "Transcribe the text as it is: do not summarise, fix the style or fill gaps.",
            "Keep headings, lists, tables and footnotes with their LaTeX equivalents.",
            "Uncertain reading: \\doubtful{text}. Unreadable: \\unreadable or \\unreadable[guess].",
            "Figures or photos: \\begin{figure} with a description in \\caption and % FIGURE: what it shows.",
        ]},
    "notes": {
        "batch": 3, "doc_class": "article", "packages": ["meowtex-math"],
        "rules": [
            "Handwritten notes: keep the structure (underlined titles -> \\section, boxes -> note).",
            "Formulas in amsmath environments; arrows and braces in the margin as \\transcribernote.",
            "The author's abbreviations: transcribe them as they are unless asked to expand them.",
            "Crossed-out text is not copied unless it matters: \\struckout{...}.",
            "Uncertain reading: \\doubtful{...}. Unreadable: \\unreadable[guess].",
        ]},
    "math": {
        "batch": 3, "doc_class": "article", "packages": ["meowtex-math"],
        "rules": [
            "Every formula exactly as in the image: subscripts, primes, signs, limits.",
            "Displays in equation/align (with the same numbering if the original numbers them).",
            "Theorems, definitions and proofs with the theorem/definition/proof environments of meowtex-math.",
            "Matrices with pmatrix/bmatrix according to the delimiters of the original.",
            "Doubtful symbol: \\doubtful{$...$}; never invent a step that is not there.",
        ]},
    "business": {
        "batch": 5, "doc_class": "article", "packages": [],
        "rules": [
            "Tables with booktabs; figures with \\num{} and S columns aligned on the decimal marker.",
            "Check that the totals of each table add up; if they do not, \\transcribernote{does not add up}.",
            "Dates, amounts, names and references: copy them character by character.",
            "Letterheads and stamps: % LETTERHEAD / % STAMP with their text, without imitating the logo.",
        ]},
    "legal": {
        "batch": 4, "doc_class": "article", "packages": [],
        "rules": [
            "Literal text: not a single word changed, no modernised spelling, no summary.",
            "Keep the numbering of the original (articles, clauses, sections) as text, not automatic.",
            "Signatures, stamps and flourishes: [Signature], [Stamp: readable text], without reproducing them.",
            "Handwritten notes in the margin: \\transcribernote{Handwritten note: ...}.",
            "Mark any uncertain reading with \\doubtful: here one letter changes the meaning.",
        ]},
}


def language(forced: str | None) -> str:
    if forced:
        return forced
    lang = (os.environ.get("MEOW_LANG") or saved_messages() or os.environ.get("LANG") or "es")[:2].lower()
    return lang if lang in UI else "es"


class Failure(Exception):
    pass


def pages_pdf(pdf: Path) -> tuple[int, float, float]:
    p = subprocess.run(["pdfinfo", str(pdf)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                       text=True, errors="replace")
    n = re.search(r"^Pages:\s+(\d+)", p.stdout, re.M)
    t = re.search(r"^Page size:\s+([\d.]+) x ([\d.]+)", p.stdout, re.M)
    return (int(n.group(1)) if n else 0,
            float(t.group(1)) if t else 595.0, float(t.group(2)) if t else 842.0)


def text_page(pdf: Path, i: int) -> str:
    if not shutil.which("pdftotext"):
        return ""
    p = subprocess.run(["pdftotext", "-layout", "-f", str(i), "-l", str(i), str(pdf), "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace")
    return p.stdout


def prepare(a, ui) -> dict:
    inputs = []
    for e in a.inputs:
        p = Path(e).resolve()
        if p.is_dir():
            inputs += sorted(x for x in p.iterdir() if x.suffix.lower() in IMAGE_EXTS)
        elif not p.exists():
            raise Failure(ui["not_found"].format(x=e))
        elif p.suffix.lower() == ".pdf" or p.suffix.lower() in IMAGE_EXTS:
            inputs.append(p)
        else:
            raise Failure(ui["type"].format(x=e))
    if any(p.suffix.lower() == ".pdf" for p in inputs) and not shutil.which("pdftoppm"):
        raise Failure(ui["missing"])

    profile = PROFILES[a.profile]
    target = Path(a.output).resolve() if a.output else inputs[0].with_name(inputs[0].stem + "-latex")
    if target.exists() and any(target.iterdir()):
        raise Failure(ui["exists"].format(x=target))
    (target / "pages").mkdir(parents=True, exist_ok=True)
    (target / "parts").mkdir(exist_ok=True)

    pages = []  # one dict per page of the original
    for e in inputs:
        if e.suffix.lower() == ".pdf":
            n, w, h = pages_pdf(e)
            for i in range(1, n + 1):
                k = len(pages) + 1
                base = target / "pages" / f"p{k:03d}"
                cmd = ["pdftoppm", "-r", str(a.dpi), "-f", str(i), "-l", str(i), "-png", "-singlefile"]
                if a.gray:
                    cmd.append("-gray")
                subprocess.run(cmd + [str(e), str(base)], check=True)
                images = [f"pages/p{k:03d}.png"]
                if a.halves:
                    # Top and bottom 55 % of the page, so a line cut in the
                    # middle appears whole in one of them.
                    width = round(w / 72 * a.dpi)
                    height = round(h / 72 * a.dpi)
                    half = round(height * 0.55)
                    for suffix, y in (("a", 0), ("b", height - half)):
                        subprocess.run(cmd + ["-x", "0", "-y", str(y), "-W", str(width), "-H", str(half),
                                              str(e), f"{base}{suffix}"], check=True)
                        images.append(f"pages/p{k:03d}{suffix}.png")
                text = text_page(e, i)
                has_text = len(re.sub(r"\s", "", text)) >= 80
                if has_text:
                    (target / "pages" / f"p{k:03d}.txt").write_text(text, encoding="utf-8")
                pages.append({"n": k, "origin": f"{e.name}#{i}", "images": images,
                                "text": f"pages/p{k:03d}.txt" if has_text else None})
        else:
            k = len(pages) + 1
            name = f"p{k:03d}{e.suffix.lower()}"
            shutil.copy2(e, target / "pages" / name)
            pages.append({"n": k, "origin": e.name, "images": [f"pages/{name}"], "text": None})

    batch = a.batch or profile["batch"]
    batches = []
    for j in range(0, len(pages), batch):
        group = pages[j:j + batch]
        name = f"batch-{len(batches) + 1:02d}"
        span = f"{group[0]['n']}-{group[-1]['n']}" if len(group) > 1 else str(group[0]["n"])
        lines = [
            f"% Batch {len(batches) + 1}: original pages {span}. Profile: {a.profile}.",
            PENDING + "  (delete this line when the batch is transcribed)",
            "%",
            "% Profile rules:",
            *[f"%   - {r}" for r in profile["rules"]],
            "%",
        ]
        for pg in group:
            lines.append(f"% Page {pg['n']}: {', '.join(pg['images'])}"
                          + (f"  (digital text: {pg['text']})" if pg["text"] else ""))
        lines.append("")
        for pg in group:
            lines += [f"\\originalpage{{{pg['n']}}}", f"% TODO: transcribe page {pg['n']}.", ""]
        (target / "parts" / f"{name}.tex").write_text("\n".join(lines), encoding="utf-8")
        batches.append({"name": name, "file": f"parts/{name}.tex",
                      "pages": [pg["n"] for pg in group]})

    packages = "".join(f"\\usepackage{{{p}}}\n" for p in profile["packages"])
    title = (a.title or inputs[0].stem).replace("_", " ")
    main = (
        f"% Transcription of {', '.join(e.name for e in inputs)} (profile: {a.profile}).\n"
        "% Working version with marks; final version:\n"
        "%   scripts/compile.py main.tex --define clean --name final\n"
        f"\\documentclass[11pt]{{{profile['doc_class']}}}\n"
        f"\\usepackage[language={a.language}, marginnotes]{{meowtex}}\n"
        f"{packages}"
        "\\usepackage{meowtex-transcription}\n\n"
        f"\\title{{{title}}}\n\\author{{}}\n\\date{{}}\n\n"
        "\\begin{document}\n\\maketitle\n\n"
        + "".join(f"\\input{{parts/{l['name']}}}\n" for l in batches)
        + "\n\\end{document}\n")
    (target / "main.tex").write_text(main, encoding="utf-8")

    manifest = {"profile": a.profile, "language": a.language, "dpi": a.dpi,
                  "inputs": [str(e) for e in inputs], "pages": pages, "batches": batches}
    (target / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    with_text = sum(1 for p in pages if p["text"])
    msg = ui["ready"].format(p=len(pages), l=len(batches), dir=target)
    if with_text:
        msg += "\n" + ui["text"].format(n=with_text, p=len(pages))
    est = status(target, ui)
    msg += "\n" + est["message"]
    return {"ok": True, "folder": str(target), "pages": len(pages), "batches": len(batches),
            "with_text": with_text, "next": est.get("next"), "message": msg}


def status(folder: Path, ui) -> dict:
    man = folder / "manifest.json"
    if not man.exists():
        raise Failure(ui["no_manifest"].format(x=folder))
    data = json.loads(man.read_text(encoding="utf-8"))
    pages = {p["n"]: p for p in data["pages"]}
    done, pending = [], []
    doubtful = unreadable = 0
    for l in data["batches"]:
        f = folder / l["file"]
        text = f.read_text(encoding="utf-8") if f.exists() else PENDING
        uncommented = "\n".join(x.split("%", 1)[0] for x in text.splitlines())
        doubtful += len(re.findall(r"\\doubtful\b", uncommented))
        unreadable += len(re.findall(r"\\unreadable\b", uncommented))
        (pending if PENDING in text else done).append(l)
    res = {"ok": True, "folder": str(folder), "done": [l["name"] for l in done],
           "pending": [l["name"] for l in pending], "doubtful": doubtful, "unreadable": unreadable}
    lines = [ui["summary"].format(done=len(done), total=len(data["batches"]))]
    if pending:
        sig = pending[0]
        imgs = [img for n in sig["pages"] for img in pages[n]["images"]]
        span = f"{sig['pages'][0]}-{sig['pages'][-1]}" if len(sig["pages"]) > 1 else str(sig["pages"][0])
        res["next"] = {"batch": sig["name"], "file": sig["file"], "pages": sig["pages"],
                            "images": imgs,
                            "texts": [pages[n]["text"] for n in sig["pages"] if pages[n]["text"]]}
        lines.append(ui["next"].format(batch=sig["file"], pages=span, imgs=", ".join(imgs)))
    else:
        lines.append(ui["all_done"])
    if doubtful or unreadable:
        lines.append(ui["marks"].format(d=doubtful, i=unreadable))
    res["message"] = "\n".join(lines)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="meowTeX · from scans or handwriting to LaTeX")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true")
    common.add_argument("--messages", choices=sorted(UI))
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare", parents=[common])
    p.add_argument("inputs", nargs="+")
    p.add_argument("-o", "--output")
    p.add_argument("--profile", choices=sorted(PROFILES), default="general")
    p.add_argument("--language", default=None)
    p.add_argument("--batch", type=int)
    p.add_argument("--dpi", type=int, default=150)
    p.add_argument("--halves", action="store_true")
    p.add_argument("--gray", action="store_true")
    p.add_argument("--title")
    e = sub.add_parser("status", parents=[common])
    e.add_argument("folder")
    a = ap.parse_args(argv)
    if getattr(a, "language", "") is None:  # saved preference (scripts/preferences.py)
        a.language = preference("language") or "es"
    ui = UI[language(a.messages)]
    try:
        res = prepare(a, ui) if a.command == "prepare" else status(Path(a.folder).resolve(), ui)
        code = 0
    except (Failure, subprocess.CalledProcessError) as f:
        res = {"ok": False, "message": str(f)}
        code = 2
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(res["message"], file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())
