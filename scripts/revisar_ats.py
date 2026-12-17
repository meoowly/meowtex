#!/usr/bin/env python3
"""meowTeX · ATS readiness checker for CV / résumé PDFs.

Reads a PDF the way an applicant tracking system does (plain text
extraction) and reports problems that make parsers fail:

  * text that cannot be extracted (scanned or image-only PDFs);
  * fonts that are not embedded or lack a Unicode map;
  * ligatures, private-use glyphs or "(cid:...)" garbage in the text;
  * missing contact details (e-mail, phone);
  * missing standard sections (experience, education, skills);
  * section headings that are not on their own line (a sign of
    multi-column layouts that get read out of order);
  * images, too many pages and entries without dates;
  * optionally, keywords from a job posting that the CV does not mention.

Usage:
  scripts/revisar_ats.py cv.pdf [--oferta job.txt] [--mensajes es|en|pt] [--json]

Needs poppler-utils (pdftotext, pdffonts, pdfinfo, pdfimages).
Only the Python 3.8+ standard library is required.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

# ---------------------------------------------------------------------------
# User-facing messages (es, en, pt)
# ---------------------------------------------------------------------------
UI = {
    "es": {
        "titulo": "Revisión ATS de {pdf}",
        "puntuacion": "Puntuación: {p}/100",
        "ok": "✓", "aviso": "!", "error": "✗",
        "sin_poppler": "Necesito pdftotext y pdffonts (paquete poppler-utils).",
        "no_existe": "No existe el archivo {pdf}",
        "texto_vacio": "No se puede extraer texto: el ATS verá un documento vacío (¿PDF escaneado o de imágenes?).",
        "texto_ok": "El texto se extrae correctamente ({n} palabras).",
        "fuentes_mal": "Fuentes sin incrustar o sin mapa Unicode: {f}. El texto puede leerse con caracteres extraños.",
        "fuentes_ok": "Todas las fuentes están incrustadas y tienen mapa Unicode.",
        "raros": "Caracteres problemáticos en el texto extraído: {c}. Usa la opción ats de meowtex-cv.",
        "raros_ok": "Sin ligaduras ni caracteres ilegibles.",
        "email": "Correo electrónico detectado: {v}",
        "sin_email": "No encuentro un correo electrónico.",
        "telefono": "Teléfono detectado: {v}",
        "sin_telefono": "No encuentro un teléfono.",
        "seccion": "Sección «{s}» encontrada.",
        "sin_seccion": "No encuentro una sección de {s} con un nombre estándar (p. ej. {ej}).",
        "titulo_linea": "El título «{s}» comparte línea con otro texto: puede que el diseño tenga varias columnas y el ATS lo lea desordenado.",
        "imagenes": "El PDF contiene {n} imágenes. Muchos ATS las ignoran; evita fotos y logotipos con texto.",
        "imagenes_ok": "Sin imágenes.",
        "paginas": "{n} páginas. Lo habitual es 1 o 2.",
        "paginas_ok": "{n} página(s).",
        "fechas": "{n} fechas o periodos detectados.",
        "sin_fechas": "No encuentro fechas: indica el periodo de cada puesto y estudio.",
        "kw_titulo": "Palabras clave de la oferta: {ok} de {total} aparecen en el CV.",
        "kw_faltan": "Faltan: {lista}",
        "s_exp": "experiencia", "s_edu": "formación", "s_skills": "competencias",
    },
    "en": {
        "titulo": "ATS check of {pdf}",
        "puntuacion": "Score: {p}/100",
        "ok": "✓", "aviso": "!", "error": "✗",
        "sin_poppler": "pdftotext and pdffonts are required (poppler-utils package).",
        "no_existe": "File {pdf} does not exist",
        "texto_vacio": "No text can be extracted: the ATS will see an empty document (scanned or image-only PDF?).",
        "texto_ok": "Text extracts correctly ({n} words).",
        "fuentes_mal": "Fonts not embedded or without a Unicode map: {f}. Text may be read as garbage.",
        "fuentes_ok": "All fonts are embedded and have a Unicode map.",
        "raros": "Problematic characters in the extracted text: {c}. Use the ats option of meowtex-cv.",
        "raros_ok": "No ligatures or unreadable characters.",
        "email": "E-mail found: {v}",
        "sin_email": "No e-mail address found.",
        "telefono": "Phone found: {v}",
        "sin_telefono": "No phone number found.",
        "seccion": "Section '{s}' found.",
        "sin_seccion": "No {s} section with a standard name (e.g. {ej}).",
        "titulo_linea": "Heading '{s}' shares a line with other text: the layout may have several columns and be read out of order.",
        "imagenes": "The PDF contains {n} images. Many ATS ignore them; avoid photos and logos with text.",
        "imagenes_ok": "No images.",
        "paginas": "{n} pages. One or two is usual.",
        "paginas_ok": "{n} page(s).",
        "fechas": "{n} dates or periods found.",
        "sin_fechas": "No dates found: give the period of every job and degree.",
        "kw_titulo": "Job posting keywords: {ok} of {total} appear in the CV.",
        "kw_faltan": "Missing: {lista}",
        "s_exp": "experience", "s_edu": "education", "s_skills": "skills",
    },
    "pt": {
        "titulo": "Verificação ATS de {pdf}",
        "puntuacion": "Pontuação: {p}/100",
        "ok": "✓", "aviso": "!", "error": "✗",
        "sin_poppler": "São necessários pdftotext e pdffonts (pacote poppler-utils).",
        "no_existe": "O arquivo {pdf} não existe",
        "texto_vacio": "Não é possível extrair texto: o ATS verá um documento vazio (PDF digitalizado ou de imagens?).",
        "texto_ok": "O texto é extraído corretamente ({n} palavras).",
        "fuentes_mal": "Fontes não incorporadas ou sem mapa Unicode: {f}. O texto pode sair com caracteres estranhos.",
        "fuentes_ok": "Todas as fontes estão incorporadas e têm mapa Unicode.",
        "raros": "Caracteres problemáticos no texto extraído: {c}. Use a opção ats do meowtex-cv.",
        "raros_ok": "Sem ligaduras nem caracteres ilegíveis.",
        "email": "E-mail encontrado: {v}",
        "sin_email": "Nenhum e-mail encontrado.",
        "telefono": "Telefone encontrado: {v}",
        "sin_telefono": "Nenhum telefone encontrado.",
        "seccion": "Seção «{s}» encontrada.",
        "sin_seccion": "Nenhuma seção de {s} com nome padrão (ex.: {ej}).",
        "titulo_linea": "O título «{s}» divide a linha com outro texto: o layout pode ter várias colunas e ser lido fora de ordem.",
        "imagenes": "O PDF contém {n} imagens. Muitos ATS as ignoram; evite fotos e logotipos com texto.",
        "imagenes_ok": "Sem imagens.",
        "paginas": "{n} páginas. O habitual é 1 ou 2.",
        "paginas_ok": "{n} página(s).",
        "fechas": "{n} datas ou períodos encontrados.",
        "sin_fechas": "Nenhuma data encontrada: indique o período de cada cargo e formação.",
        "kw_titulo": "Palavras-chave da vaga: {ok} de {total} aparecem no CV.",
        "kw_faltan": "Faltam: {lista}",
        "s_exp": "experiência", "s_edu": "formação", "s_skills": "competências",
    },
}

# Standard section names that parsers recognise, across languages.
SECCIONES = {
    "s_exp": ["experiencia profesional", "experiencia laboral", "experiencia", "experience",
              "work experience", "professional experience", "employment history",
              "experiência profissional", "experiência", "expérience professionnelle",
              "expérience", "berufserfahrung", "esperienza professionale", "esperienza"],
    "s_edu": ["formación académica", "formación", "educación", "estudios", "education",
              "academic background", "formação acadêmica", "formação", "educação",
              "formation", "ausbildung", "istruzione", "formazione"],
    "s_skills": ["competencias técnicas", "competencias", "habilidades", "aptitudes",
                 "conocimientos", "skills", "technical skills", "core competencies",
                 "competências", "habilidades técnicas", "compétences", "kenntnisse",
                 "fähigkeiten", "competenze"],
}
EJEMPLOS = {"s_exp": "Experiencia / Experience", "s_edu": "Formación / Education",
            "s_skills": "Competencias / Skills"}

# Words ignored when extracting keywords from a job posting.
VACIAS = set("""
a al algo and are as at be by con de del el en entre es esta este for from has have
in is la las le les los o of on or para por que se sin son su sus the to un una uno
y you your we our will with e em do da das dos no na nas um uma ou ser como mais
des du et est la le les pour sur une avec dans der die das und mit für von zu ist
experiencia experience años years trabajo work equipo team empresa company puesto
buscamos ofrecemos requisitos requirements responsabilidades responsibilities
valoramos valorable deseable nice plus looking seeking must should ideal candidate
candidato candidata persona perfil profile role rol junior senior sénior
""".split())

RAROS = re.compile(r"[\ufb00-\ufb06\ue000-\uf8ff\ufffd]|\(cid:\d+\)")


def t(lang: str, clave: str, **kw) -> str:
    return UI[lang][clave].format(**kw)


def correr(cmd: list[str]) -> str:
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          text=True, errors="replace").stdout


def normalizar(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def palabras_clave(texto: str, n: int = 20) -> list[str]:
    """Most frequent meaningful terms of a job posting (tools, skills, roles)."""
    tokens = re.findall(r"[a-záéíóúüñçãõâêôàèìòùäöß0-9+#/]+(?:\.[a-z0-9]+)?", texto.lower())
    tokens = [w.strip("/.") for w in tokens]
    tokens = [w for w in tokens if len(w) > 1 and w not in VACIAS and not w.isdigit()]
    return [w for w, _ in Counter(tokens).most_common(n)]


def aparece(termino: str, texto: str) -> bool:
    """Loose match that tolerates gender/plural endings (ingeniero ~ ingeniera)."""
    if termino in texto:
        return True
    if "/" in termino and not re.match(r"^\w{1,3}/\w{1,3}$", termino):
        termino = termino.split("/")[0]  # "ingeniero/a" -> "ingeniero"
    raiz = termino[:max(4, len(termino) - 2)]
    return len(termino) > 5 and re.search(r"\b" + re.escape(raiz), texto) is not None


def revisar(pdf: Path, lang: str, oferta: str | None) -> dict:
    res = {"pdf": str(pdf), "puntuacion": 100, "resultados": []}

    def anota(nivel: str, texto: str, penal: int = 0):
        res["resultados"].append({"nivel": nivel, "texto": texto})
        res["puntuacion"] -= penal

    texto = correr(["pdftotext", "-enc", "UTF-8", str(pdf), "-"])
    palabras = len(texto.split())
    if palabras < 50:
        anota("error", t(lang, "texto_vacio"), 60)
        res["puntuacion"] = max(res["puntuacion"], 0)
        return res
    anota("ok", t(lang, "texto_ok", n=palabras))

    # Fonts: embedded ("emb") and with a ToUnicode map ("uni")
    malas = []
    for linea in correr(["pdffonts", str(pdf)]).splitlines()[2:]:
        cols = linea.split()
        if len(cols) >= 5 and (cols[-5] != "yes" or cols[-3] != "yes"):
            malas.append(cols[0])
    if malas:
        anota("error", t(lang, "fuentes_mal", f=", ".join(sorted(set(malas)))), 20)
    else:
        anota("ok", t(lang, "fuentes_ok"))

    raros = sorted(set(RAROS.findall(texto)))
    if raros:
        anota("error", t(lang, "raros", c=" ".join(raros[:8])), 15)
    else:
        anota("ok", t(lang, "raros_ok"))

    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", texto)
    anota("ok", t(lang, "email", v=email.group(0))) if email else anota("error", t(lang, "sin_email"), 10)
    tel = next((c.strip() for c in re.findall(r"\+?\(?\d[\d ().-]{6,}\d", texto)
                if 7 <= len(re.sub(r"\D", "", c)) <= 15), None)
    anota("ok", t(lang, "telefono", v=tel)) if tel else anota("aviso", t(lang, "sin_telefono"), 5)

    # Standard sections, and whether each heading sits on its own line
    lineas = [normalizar(l) for l in texto.splitlines() if l.strip()]
    for clave, nombres in SECCIONES.items():
        propia = next((l for l in lineas if l in nombres), None)
        dentro = next((n for n in nombres for l in lineas
                       if l.startswith(n + " ") and len(l) > len(n) + 25), None)
        if propia:
            anota("ok", t(lang, "seccion", s=propia.title()))
        elif dentro:
            anota("aviso", t(lang, "titulo_linea", s=dentro.title()), 10)
        else:
            anota("aviso", t(lang, "sin_seccion", s=t(lang, clave), ej=EJEMPLOS[clave]), 8)

    imagenes = max(len(correr(["pdfimages", "-list", str(pdf)]).splitlines()) - 2, 0) \
        if shutil.which("pdfimages") else 0
    anota("aviso", t(lang, "imagenes", n=imagenes), 5) if imagenes else anota("ok", t(lang, "imagenes_ok"))

    m = re.search(r"Pages:\s+(\d+)", correr(["pdfinfo", str(pdf)]))
    paginas = int(m.group(1)) if m else 0
    anota("aviso", t(lang, "paginas", n=paginas), 5) if paginas > 2 else anota("ok", t(lang, "paginas_ok", n=paginas))

    fechas = re.findall(r"\b(?:\d{1,2}/)?(?:19|20)\d{2}\b", texto)
    anota("ok", t(lang, "fechas", n=len(fechas))) if fechas else anota("aviso", t(lang, "sin_fechas"), 8)

    if oferta:
        claves = palabras_clave(oferta)
        cv = texto.lower()
        faltan = [k for k in claves if not aparece(k, cv)]
        res["palabras_clave"] = {"total": len(claves), "faltan": faltan}
        nivel = "ok" if len(faltan) <= len(claves) // 3 else "aviso"
        anota(nivel, t(lang, "kw_titulo", ok=len(claves) - len(faltan), total=len(claves)),
              0 if nivel == "ok" else 5)
        if faltan:
            anota("aviso", t(lang, "kw_faltan", lista=", ".join(faltan[:15])))

    res["puntuacion"] = max(res["puntuacion"], 0)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="revisar_ats.py",
                                 description="Comprueba si un CV en PDF es legible para un ATS.")
    ap.add_argument("pdf", help="CV en PDF")
    ap.add_argument("--oferta", help="archivo de texto con la oferta de empleo, para comparar palabras clave")
    ap.add_argument("--mensajes", choices=sorted(UI), help="idioma de los mensajes (es, en, pt)")
    ap.add_argument("--json", action="store_true", help="resultado en JSON")
    ap.add_argument("--minimo", type=int, default=0,
                    help="sale con código 1 si la puntuación es menor (útil en CI)")
    args = ap.parse_args(argv)
    cand = args.mensajes or os.environ.get("MEOW_LANG") or os.environ.get("LANG", "es")[:2]
    lang = cand if cand in UI else "es"

    if not (shutil.which("pdftotext") and shutil.which("pdffonts")):
        print(t(lang, "sin_poppler"), file=sys.stderr)
        return 2
    pdf = Path(args.pdf)
    if not pdf.exists():
        print(t(lang, "no_existe", pdf=args.pdf), file=sys.stderr)
        return 2
    oferta = Path(args.oferta).read_text(encoding="utf-8", errors="replace") if args.oferta else None

    res = revisar(pdf, lang, oferta)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(t(lang, "titulo", pdf=pdf.name))
        for r in res["resultados"]:
            print(f"  {t(lang, r['nivel'])} {r['texto']}")
        print(t(lang, "puntuacion", p=res["puntuacion"]))
    return 1 if res["puntuacion"] < args.minimo else 0


if __name__ == "__main__":
    sys.exit(main())
