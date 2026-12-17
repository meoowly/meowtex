#!/usr/bin/env python3
"""meowTeX · from scanned, photographed or handwritten pages to LaTeX.

Prepares the work so that Claude (or a person) can transcribe the pages in
small batches, looking at each page image, and keeps track of what is left.

  scripts/transcribe.py preparar notes.pdf --perfil matematicas
  scripts/transcribe.py preparar photo1.jpg photo2.jpg --perfil general --idioma en
  scripts/transcribe.py preparar contract.pdf --perfil legal -o contract-latex
  scripts/transcribe.py estado notes-latex [--json]

preparar
  * renders every PDF page to pages/pNNN.png (input images are copied);
    --mitades also writes the top and bottom halves (pNNNa/pNNNb) at the
    same resolution, which helps with small handwriting;
  * saves the text layer of digital PDFs to pages/pNNN.txt as a draft;
  * splits the pages into batches (parts/batch-NN.tex), each with the list
    of its images and the rules of the profile, marked as pending;
  * writes main.tex (meowTeX + meowtex-transcription) that \\input's every
    batch, and manifest.json.
  Profiles: general, apuntes (handwritten notes), matematicas, empresa,
  legal. Options: -o FOLDER, --idioma, --lote N, --dpi N, --mitades,
  --gris, --titulo, --json, --mensajes.

estado
  Lists done and pending batches (a batch is done when its
  "% meowtex: pendiente" line is gone), the next batch with its images,
  and how many \\dudoso and \\ilegible marks remain.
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

PENDIENTE = "% meowtex: pendiente"
IMAGENES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".gif", ".bmp"}

UI = {
    "es": {"no_existe": "No existe {x}.",
           "tipo": "{x} no es un PDF ni una imagen.",
           "falta": "Falta pdftoppm (poppler-utils) para leer PDF.",
           "existe": "{x} ya existe y no está vacía; usa otra carpeta con -o.",
           "listo": "Páginas: {p}. Lotes: {l}. Carpeta: {dir}.",
           "texto": "{n} de {p} páginas tienen texto digital (pages/pNNN.txt): úsalo como borrador y compruébalo con la imagen.",
           "siguiente": "Siguiente: {lote} (páginas {pags}). Imágenes: {imgs}",
           "fin": "Todos los lotes están transcritos. Compila main.tex y revisa las marcas.",
           "marcas": "Marcas por revisar: {d} \\dudoso, {i} \\ilegible.",
           "resumen": "Lotes transcritos: {hechos} de {total}.",
           "sin_manifiesto": "{x} no tiene manifest.json: prepárala con 'transcribe.py preparar'."},
    "en": {"no_existe": "{x} does not exist.",
           "tipo": "{x} is neither a PDF nor an image.",
           "falta": "pdftoppm (poppler-utils) is needed to read PDFs.",
           "existe": "{x} already exists and is not empty; choose another folder with -o.",
           "listo": "Pages: {p}. Batches: {l}. Folder: {dir}.",
           "texto": "{n} of {p} pages have a digital text layer (pages/pNNN.txt): use it as a draft and check it against the image.",
           "siguiente": "Next: {lote} (pages {pags}). Images: {imgs}",
           "fin": "Every batch is transcribed. Compile main.tex and check the marks.",
           "marcas": "Marks to check: {d} \\dudoso, {i} \\ilegible.",
           "resumen": "Batches transcribed: {hechos} of {total}.",
           "sin_manifiesto": "{x} has no manifest.json: prepare it with 'transcribe.py preparar'."},
    "pt": {"no_existe": "{x} não existe.",
           "tipo": "{x} não é um PDF nem uma imagem.",
           "falta": "Falta o pdftoppm (poppler-utils) para ler PDF.",
           "existe": "{x} já existe e não está vazia; escolha outra pasta com -o.",
           "listo": "Páginas: {p}. Lotes: {l}. Pasta: {dir}.",
           "texto": "{n} de {p} páginas têm texto digital (pages/pNNN.txt): use-o como rascunho e confirme com a imagem.",
           "siguiente": "Seguinte: {lote} (páginas {pags}). Imagens: {imgs}",
           "fin": "Todos os lotes estão transcritos. Compile o main.tex e reveja as marcas.",
           "marcas": "Marcas por rever: {d} \\dudoso, {i} \\ilegible.",
           "resumen": "Lotes transcritos: {hechos} de {total}.",
           "sin_manifiesto": "{x} não tem manifest.json: prepare-a com 'transcribe.py preparar'."},
}

# Per profile: default batch size, extra packages, document class and the
# rules repeated at the top of every batch file (in Spanish, like the guides).
PERFILES = {
    "general": {
        "lote": 5, "clase": "article", "paquetes": [],
        "reglas": [
            "Transcribe el texto tal cual: no resumas, no corrijas el estilo, no completes huecos.",
            "Respeta títulos, listas, tablas y notas al pie con sus equivalentes LaTeX.",
            "Lectura insegura: \\dudoso{texto}. Ilegible: \\ilegible o \\ilegible[conjetura].",
            "Figuras o fotos: \\begin{figure} con una descripción en \\caption y % FIGURA: qué muestra.",
        ]},
    "apuntes": {
        "lote": 3, "clase": "article", "paquetes": ["meowtex-math"],
        "reglas": [
            "Apuntes a mano: conserva la estructura (títulos subrayados -> \\section, recuadros -> nota).",
            "Fórmulas en entornos de amsmath; flechas y llaves del margen como \\notatranscripcion.",
            "Abreviaturas del autor (q, xq, tb...): transcríbelas como están salvo que pidan desarrollarlas.",
            "Lo tachado no se copia, salvo que importe: \\tachado{...}.",
            "Lectura insegura: \\dudoso{...}. Ilegible: \\ilegible[conjetura].",
        ]},
    "matematicas": {
        "lote": 3, "clase": "article", "paquetes": ["meowtex-math"],
        "reglas": [
            "Cada fórmula exactamente como en la imagen: índices, primas, signos, límites.",
            "Displays en equation/align (con la misma numeración si el original numera).",
            "Teoremas, definiciones y demostraciones con teorema/definicion/demostracion de meowtex-math.",
            "Matrices con pmatrix/bmatrix según los delimitadores del original.",
            "Símbolo dudoso: \\dudoso{$...$}; nunca inventes un paso que no está.",
        ]},
    "empresa": {
        "lote": 5, "clase": "article", "paquetes": [],
        "reglas": [
            "Tablas con booktabs; cifras con \\num{} y columnas S alineadas en la coma decimal.",
            "Comprueba que los totales de cada tabla suman; si no cuadran, \\notatranscripcion{no suma}.",
            "Fechas, importes, nombres y referencias: copia carácter a carácter.",
            "Membretes y sellos: % MEMBRETE / % SELLO con su texto, sin imitar el logotipo.",
        ]},
    "legal": {
        "lote": 4, "clase": "article", "paquetes": [],
        "reglas": [
            "Texto literal: ni una palabra cambiada, ni ortografía modernizada, ni resumen.",
            "Conserva la numeración del original (artículos, cláusulas, apartados) como texto, no automática.",
            "Firmas, sellos y rúbricas: [Firma], [Sello: texto legible], sin reproducirlos.",
            "Notas manuscritas al margen: \\notatranscripcion{Nota manuscrita: ...}.",
            "Cualquier lectura insegura se marca con \\dudoso: aquí una letra cambia el sentido.",
        ]},
}


def idioma(forzado: str | None) -> str:
    if forzado:
        return forzado
    lang = (os.environ.get("MEOW_LANG") or os.environ.get("LANG") or "es")[:2].lower()
    return lang if lang in UI else "es"


class Fallo(Exception):
    pass


def paginas_pdf(pdf: Path) -> tuple[int, float, float]:
    p = subprocess.run(["pdfinfo", str(pdf)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                       text=True, errors="replace")
    n = re.search(r"^Pages:\s+(\d+)", p.stdout, re.M)
    t = re.search(r"^Page size:\s+([\d.]+) x ([\d.]+)", p.stdout, re.M)
    return (int(n.group(1)) if n else 0,
            float(t.group(1)) if t else 595.0, float(t.group(2)) if t else 842.0)


def texto_pagina(pdf: Path, i: int) -> str:
    if not shutil.which("pdftotext"):
        return ""
    p = subprocess.run(["pdftotext", "-layout", "-f", str(i), "-l", str(i), str(pdf), "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace")
    return p.stdout


def preparar(a, ui) -> dict:
    entradas = []
    for e in a.entradas:
        p = Path(e).resolve()
        if p.is_dir():
            entradas += sorted(x for x in p.iterdir() if x.suffix.lower() in IMAGENES)
        elif not p.exists():
            raise Fallo(ui["no_existe"].format(x=e))
        elif p.suffix.lower() == ".pdf" or p.suffix.lower() in IMAGENES:
            entradas.append(p)
        else:
            raise Fallo(ui["tipo"].format(x=e))
    if any(p.suffix.lower() == ".pdf" for p in entradas) and not shutil.which("pdftoppm"):
        raise Fallo(ui["falta"])

    perfil = PERFILES[a.perfil]
    destino = Path(a.salida).resolve() if a.salida else entradas[0].with_name(entradas[0].stem + "-latex")
    if destino.exists() and any(destino.iterdir()):
        raise Fallo(ui["existe"].format(x=destino))
    (destino / "pages").mkdir(parents=True, exist_ok=True)
    (destino / "parts").mkdir(exist_ok=True)

    paginas = []  # one dict per page of the original
    for e in entradas:
        if e.suffix.lower() == ".pdf":
            n, w, h = paginas_pdf(e)
            for i in range(1, n + 1):
                k = len(paginas) + 1
                base = destino / "pages" / f"p{k:03d}"
                cmd = ["pdftoppm", "-r", str(a.dpi), "-f", str(i), "-l", str(i), "-png", "-singlefile"]
                if a.gris:
                    cmd.append("-gray")
                subprocess.run(cmd + [str(e), str(base)], check=True)
                imagenes = [f"pages/p{k:03d}.png"]
                if a.mitades:
                    # Top and bottom 55 % of the page, so a line cut in the
                    # middle appears whole in one of them.
                    ancho = round(w / 72 * a.dpi)
                    alto = round(h / 72 * a.dpi)
                    mitad = round(alto * 0.55)
                    for sufijo, y in (("a", 0), ("b", alto - mitad)):
                        subprocess.run(cmd + ["-x", "0", "-y", str(y), "-W", str(ancho), "-H", str(mitad),
                                              str(e), f"{base}{sufijo}"], check=True)
                        imagenes.append(f"pages/p{k:03d}{sufijo}.png")
                texto = texto_pagina(e, i)
                tiene_texto = len(re.sub(r"\s", "", texto)) >= 80
                if tiene_texto:
                    (destino / "pages" / f"p{k:03d}.txt").write_text(texto, encoding="utf-8")
                paginas.append({"n": k, "origen": f"{e.name}#{i}", "imagenes": imagenes,
                                "texto": f"pages/p{k:03d}.txt" if tiene_texto else None})
        else:
            k = len(paginas) + 1
            nombre = f"p{k:03d}{e.suffix.lower()}"
            shutil.copy2(e, destino / "pages" / nombre)
            paginas.append({"n": k, "origen": e.name, "imagenes": [f"pages/{nombre}"], "texto": None})

    lote = a.lote or perfil["lote"]
    lotes = []
    for j in range(0, len(paginas), lote):
        grupo = paginas[j:j + lote]
        nombre = f"batch-{len(lotes) + 1:02d}"
        rango = f"{grupo[0]['n']}-{grupo[-1]['n']}" if len(grupo) > 1 else str(grupo[0]["n"])
        lineas = [
            f"% Batch {len(lotes) + 1}: original pages {rango}. Profile: {a.perfil}.",
            PENDIENTE + "  (delete this line when the batch is transcribed)",
            "%",
            "% Reglas del perfil:",
            *[f"%   - {r}" for r in perfil["reglas"]],
            "%",
        ]
        for pg in grupo:
            lineas.append(f"% Página {pg['n']}: {', '.join(pg['imagenes'])}"
                          + (f"  (texto digital: {pg['texto']})" if pg["texto"] else ""))
        lineas.append("")
        for pg in grupo:
            lineas += [f"\\paginaoriginal{{{pg['n']}}}", f"% TODO: transcribir la página {pg['n']}.", ""]
        (destino / "parts" / f"{nombre}.tex").write_text("\n".join(lineas), encoding="utf-8")
        lotes.append({"nombre": nombre, "archivo": f"parts/{nombre}.tex",
                      "paginas": [pg["n"] for pg in grupo]})

    paquetes = "".join(f"\\usepackage{{{p}}}\n" for p in perfil["paquetes"])
    titulo = (a.titulo or entradas[0].stem).replace("_", " ")
    main = (
        f"% Transcription of {', '.join(e.name for e in entradas)} (profile: {a.perfil}).\n"
        "% Working version with marks; final version:\n"
        "%   scripts/compile.py main.tex --definir limpio --nombre final\n"
        f"\\documentclass[11pt]{{{perfil['clase']}}}\n"
        f"\\usepackage[idioma={a.idioma}, margen]{{meowtex}}\n"
        f"{paquetes}"
        "\\usepackage{meowtex-transcription}\n\n"
        f"\\title{{{titulo}}}\n\\author{{}}\n\\date{{}}\n\n"
        "\\begin{document}\n\\maketitle\n\n"
        + "".join(f"\\input{{parts/{l['nombre']}}}\n" for l in lotes)
        + "\n\\end{document}\n")
    (destino / "main.tex").write_text(main, encoding="utf-8")

    manifiesto = {"perfil": a.perfil, "idioma": a.idioma, "dpi": a.dpi,
                  "entradas": [str(e) for e in entradas], "paginas": paginas, "lotes": lotes}
    (destino / "manifest.json").write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    con_texto = sum(1 for p in paginas if p["texto"])
    msg = ui["listo"].format(p=len(paginas), l=len(lotes), dir=destino)
    if con_texto:
        msg += "\n" + ui["texto"].format(n=con_texto, p=len(paginas))
    est = estado(destino, ui)
    msg += "\n" + est["mensaje"]
    return {"ok": True, "carpeta": str(destino), "paginas": len(paginas), "lotes": len(lotes),
            "con_texto": con_texto, "siguiente": est.get("siguiente"), "mensaje": msg}


def estado(carpeta: Path, ui) -> dict:
    man = carpeta / "manifest.json"
    if not man.exists():
        raise Fallo(ui["sin_manifiesto"].format(x=carpeta))
    datos = json.loads(man.read_text(encoding="utf-8"))
    paginas = {p["n"]: p for p in datos["paginas"]}
    hechos, pendientes = [], []
    dudosos = ilegibles = 0
    for l in datos["lotes"]:
        f = carpeta / l["archivo"]
        texto = f.read_text(encoding="utf-8") if f.exists() else PENDIENTE
        sin_comentarios = "\n".join(x.split("%", 1)[0] for x in texto.splitlines())
        dudosos += len(re.findall(r"\\dudoso\b", sin_comentarios))
        ilegibles += len(re.findall(r"\\ilegible\b", sin_comentarios))
        (pendientes if PENDIENTE in texto else hechos).append(l)
    res = {"ok": True, "carpeta": str(carpeta), "hechos": [l["nombre"] for l in hechos],
           "pendientes": [l["nombre"] for l in pendientes], "dudosos": dudosos, "ilegibles": ilegibles}
    lineas = [ui["resumen"].format(hechos=len(hechos), total=len(datos["lotes"]))]
    if pendientes:
        sig = pendientes[0]
        imgs = [img for n in sig["paginas"] for img in paginas[n]["imagenes"]]
        pags = f"{sig['paginas'][0]}-{sig['paginas'][-1]}" if len(sig["paginas"]) > 1 else str(sig["paginas"][0])
        res["siguiente"] = {"lote": sig["nombre"], "archivo": sig["archivo"], "paginas": sig["paginas"],
                            "imagenes": imgs,
                            "textos": [paginas[n]["texto"] for n in sig["paginas"] if paginas[n]["texto"]]}
        lineas.append(ui["siguiente"].format(lote=sig["archivo"], pags=pags, imgs=", ".join(imgs)))
    else:
        lineas.append(ui["fin"])
    if dudosos or ilegibles:
        lineas.append(ui["marcas"].format(d=dudosos, i=ilegibles))
    res["mensaje"] = "\n".join(lineas)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="meowTeX · de escaneos o manuscritos a LaTeX")
    comun = argparse.ArgumentParser(add_help=False)
    comun.add_argument("--json", action="store_true")
    comun.add_argument("--mensajes", choices=sorted(UI))
    sub = ap.add_subparsers(dest="comando", required=True)
    p = sub.add_parser("preparar", parents=[comun])
    p.add_argument("entradas", nargs="+")
    p.add_argument("-o", "--salida")
    p.add_argument("--perfil", choices=sorted(PERFILES), default="general")
    p.add_argument("--idioma", default="es")
    p.add_argument("--lote", type=int)
    p.add_argument("--dpi", type=int, default=150)
    p.add_argument("--mitades", action="store_true")
    p.add_argument("--gris", action="store_true")
    p.add_argument("--titulo")
    e = sub.add_parser("estado", parents=[comun])
    e.add_argument("carpeta")
    a = ap.parse_args(argv)
    ui = UI[idioma(a.mensajes)]
    try:
        res = preparar(a, ui) if a.comando == "preparar" else estado(Path(a.carpeta).resolve(), ui)
        codigo = 0
    except (Fallo, subprocess.CalledProcessError) as f:
        res = {"ok": False, "mensaje": str(f)}
        codigo = 2
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(res["mensaje"], file=sys.stderr if codigo else sys.stdout)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
