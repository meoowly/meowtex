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
  scripts/check_ats.py cv.pdf [--job job.txt] [--messages es|en|pt] [--json]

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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preferences import saved_messages  # noqa: E402

# ---------------------------------------------------------------------------
# User-facing messages (es, en, pt)
# ---------------------------------------------------------------------------
UI = {
    "es": {
        "title": "Revisión ATS de {pdf}",
        "score": "Puntuación: {p}/100",
        "ok": "✓", "warning": "!", "error": "✗",
        "no_poppler": "Necesito pdftotext y pdffonts (paquete poppler-utils).",
        "not_found": "No existe el archivo {pdf}",
        "empty_text": "No se puede extraer texto: el ATS verá un documento vacío (¿PDF escaneado o de imágenes?).",
        "text_ok": "El texto se extrae correctamente ({n} palabras).",
        "bad_fonts": "Fuentes sin incrustar o sin mapa Unicode: {f}. El texto puede leerse con caracteres extraños.",
        "fonts_ok": "Todas las fuentes están incrustadas y tienen mapa Unicode.",
        "unusual": "Caracteres problemáticos en el texto extraído: {c}. Usa la opción ats de meowtex-cv.",
        "unusual_ok": "Sin ligaduras ni caracteres ilegibles.",
        "email": "Correo electrónico detectado: {v}",
        "no_email": "No encuentro un correo electrónico.",
        "phone": "Teléfono detectado: {v}",
        "no_phone": "No encuentro un teléfono.",
        "section": "Sección «{s}» encontrada.",
        "no_section": "No encuentro una sección de {s} con un nombre estándar (p. ej. {eg}).",
        "title_line": "El título «{s}» comparte línea con otro texto: puede que el diseño tenga varias columnas y el ATS lo lea desordenado.",
        "images": "El PDF contiene {n} imágenes. Muchos ATS las ignoran; evita fotos y logotipos con texto.",
        "images_ok": "Sin imágenes.",
        "pages": "{n} páginas. Lo habitual es 1 o 2.",
        "pages_ok": "{n} página(s).",
        "dates": "{n} fechas o periodos detectados.",
        "no_dates": "No encuentro fechas: indica el periodo de cada puesto y estudio.",
        "kw_title": "Palabras clave de la oferta: {ok} de {total} aparecen en el CV.",
        "kw_missing": "Faltan: {lst}",
        "s_exp": "experiencia", "s_edu": "formación", "s_skills": "competencias",
    },
    "en": {
        "title": "ATS check of {pdf}",
        "score": "Score: {p}/100",
        "ok": "✓", "warning": "!", "error": "✗",
        "no_poppler": "pdftotext and pdffonts are required (poppler-utils package).",
        "not_found": "File {pdf} does not exist",
        "empty_text": "No text can be extracted: the ATS will see an empty document (scanned or image-only PDF?).",
        "text_ok": "Text extracts correctly ({n} words).",
        "bad_fonts": "Fonts not embedded or without a Unicode map: {f}. Text may be read as garbage.",
        "fonts_ok": "All fonts are embedded and have a Unicode map.",
        "unusual": "Problematic characters in the extracted text: {c}. Use the ats option of meowtex-cv.",
        "unusual_ok": "No ligatures or unreadable characters.",
        "email": "E-mail found: {v}",
        "no_email": "No e-mail address found.",
        "phone": "Phone found: {v}",
        "no_phone": "No phone number found.",
        "section": "Section '{s}' found.",
        "no_section": "No {s} section with a standard name (e.g. {eg}).",
        "title_line": "Heading '{s}' shares a line with other text: the layout may have several columns and be read out of order.",
        "images": "The PDF contains {n} images. Many ATS ignore them; avoid photos and logos with text.",
        "images_ok": "No images.",
        "pages": "{n} pages. One or two is usual.",
        "pages_ok": "{n} page(s).",
        "dates": "{n} dates or periods found.",
        "no_dates": "No dates found: give the period of every job and degree.",
        "kw_title": "Job posting keywords: {ok} of {total} appear in the CV.",
        "kw_missing": "Missing: {lst}",
        "s_exp": "experience", "s_edu": "education", "s_skills": "skills",
    },
    "pt": {
        "title": "Verificação ATS de {pdf}",
        "score": "Pontuação: {p}/100",
        "ok": "✓", "warning": "!", "error": "✗",
        "no_poppler": "São necessários pdftotext e pdffonts (pacote poppler-utils).",
        "not_found": "O arquivo {pdf} não existe",
        "empty_text": "Não é possível extrair texto: o ATS verá um documento vazio (PDF digitalizado ou de imagens?).",
        "text_ok": "O texto é extraído corretamente ({n} palavras).",
        "bad_fonts": "Fontes não incorporadas ou sem mapa Unicode: {f}. O texto pode sair com caracteres estranhos.",
        "fonts_ok": "Todas as fontes estão incorporadas e têm mapa Unicode.",
        "unusual": "Caracteres problemáticos no texto extraído: {c}. Use a opção ats do meowtex-cv.",
        "unusual_ok": "Sem ligaduras nem caracteres ilegíveis.",
        "email": "E-mail encontrado: {v}",
        "no_email": "Nenhum e-mail encontrado.",
        "phone": "Telefone encontrado: {v}",
        "no_phone": "Nenhum telefone encontrado.",
        "section": "Seção «{s}» encontrada.",
        "no_section": "Nenhuma seção de {s} com nome padrão (ex.: {eg}).",
        "title_line": "O título «{s}» divide a linha com outro texto: o layout pode ter várias colunas e ser lido fora de ordem.",
        "images": "O PDF contém {n} imagens. Muitos ATS as ignoram; evite fotos e logotipos com texto.",
        "images_ok": "Sem imagens.",
        "pages": "{n} páginas. O habitual é 1 ou 2.",
        "pages_ok": "{n} página(s).",
        "dates": "{n} datas ou períodos encontrados.",
        "no_dates": "Nenhuma data encontrada: indique o período de cada cargo e formação.",
        "kw_title": "Palavras-chave da vaga: {ok} de {total} aparecem no CV.",
        "kw_missing": "Faltam: {lst}",
        "s_exp": "experiência", "s_edu": "formação", "s_skills": "competências",
    },
}

# Standard section names that parsers recognise, across languages.
SECTIONS = {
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
EXAMPLES = {"s_exp": "Experiencia / Experience", "s_edu": "Formación / Education",
            "s_skills": "Competencias / Skills"}

# Words ignored when extracting keywords from a job posting.
STOPWORDS = set("""
a al algo and are as at be by con de del el en entre es esta este for from has have
in is la las le les los o of on or para por que se sin son su sus the to un una uno
y you your we our will with e em do da das dos no na nas um uma ou ser como mais
des du et est la le les pour sur une avec dans der die das und mit für von zu ist
experiencia experience años years trabajo work equipo team empresa company puesto
buscamos ofrecemos requisitos requirements responsabilidades responsibilities
valoramos valorable deseable nice plus looking seeking must should ideal candidate
candidato candidata persona perfil profile role rol junior senior sénior
""".split())

UNUSUAL = re.compile(r"[\ufb00-\ufb06\ue000-\uf8ff\ufffd]|\(cid:\d+\)")


def t(lang: str, key: str, **kw) -> str:
    return UI[lang][key].format(**kw)


def run(cmd: list[str]) -> str:
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          text=True, errors="replace").stdout


def normalize(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def keywords(text: str, n: int = 20) -> list[str]:
    """Most frequent meaningful terms of a job posting (tools, skills, roles)."""
    tokens = re.findall(r"[a-záéíóúüñçãõâêôàèìòùäöß0-9+#/]+(?:\.[a-z0-9]+)?", text.lower())
    tokens = [w.strip("/.") for w in tokens]
    tokens = [w for w in tokens if len(w) > 1 and w not in STOPWORDS and not w.isdigit()]
    return [w for w, _ in Counter(tokens).most_common(n)]


def appears(term: str, text: str) -> bool:
    """Loose match that tolerates gender/plural endings (ingeniero ~ ingeniera)."""
    if term in text:
        return True
    if "/" in term and not re.match(r"^\w{1,3}/\w{1,3}$", term):
        term = term.split("/")[0]  # "ingeniero/a" -> "ingeniero"
    root = term[:max(4, len(term) - 2)]
    return len(term) > 5 and re.search(r"\b" + re.escape(root), text) is not None


def review(pdf: Path, lang: str, job: str | None) -> dict:
    res = {"pdf": str(pdf), "score": 100, "results": []}

    def annotate(level: str, text: str, penalty: int = 0):
        res["results"].append({"level": level, "text": text})
        res["score"] -= penalty

    text = run(["pdftotext", "-enc", "UTF-8", str(pdf), "-"])
    words = len(text.split())
    if words < 50:
        annotate("error", t(lang, "empty_text"), 60)
        res["score"] = max(res["score"], 0)
        return res
    annotate("ok", t(lang, "text_ok", n=words))

    # Fonts: embedded ("emb") and with a ToUnicode map ("uni")
    bad = []
    for line in run(["pdffonts", str(pdf)]).splitlines()[2:]:
        cols = line.split()
        if len(cols) >= 5 and (cols[-5] != "yes" or cols[-3] != "yes"):
            bad.append(cols[0])
    if bad:
        annotate("error", t(lang, "bad_fonts", f=", ".join(sorted(set(bad)))), 20)
    else:
        annotate("ok", t(lang, "fonts_ok"))

    unusual = sorted(set(UNUSUAL.findall(text)))
    if unusual:
        annotate("error", t(lang, "unusual", c=" ".join(unusual[:8])), 15)
    else:
        annotate("ok", t(lang, "unusual_ok"))

    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    annotate("ok", t(lang, "email", v=email.group(0))) if email else annotate("error", t(lang, "no_email"), 10)
    tel = next((c.strip() for c in re.findall(r"\+?\(?\d[\d ().-]{6,}\d", text)
                if 7 <= len(re.sub(r"\D", "", c)) <= 15), None)
    annotate("ok", t(lang, "phone", v=tel)) if tel else annotate("warning", t(lang, "no_phone"), 5)

    # Standard sections, and whether each heading sits on its own line
    lines = [normalize(l) for l in text.splitlines() if l.strip()]
    for key, names in SECTIONS.items():
        own = next((l for l in lines if l in names), None)
        inside = next((n for n in names for l in lines
                       if l.startswith(n + " ") and len(l) > len(n) + 25), None)
        if own:
            annotate("ok", t(lang, "section", s=own.title()))
        elif inside:
            annotate("warning", t(lang, "title_line", s=inside.title()), 10)
        else:
            annotate("warning", t(lang, "no_section", s=t(lang, key), eg=EXAMPLES[key]), 8)

    images = max(len(run(["pdfimages", "-list", str(pdf)]).splitlines()) - 2, 0) \
        if shutil.which("pdfimages") else 0
    annotate("warning", t(lang, "images", n=images), 5) if images else annotate("ok", t(lang, "images_ok"))

    m = re.search(r"Pages:\s+(\d+)", run(["pdfinfo", str(pdf)]))
    pages = int(m.group(1)) if m else 0
    annotate("warning", t(lang, "pages", n=pages), 5) if pages > 2 else annotate("ok", t(lang, "pages_ok", n=pages))

    dates = re.findall(r"\b(?:\d{1,2}/)?(?:19|20)\d{2}\b", text)
    annotate("ok", t(lang, "dates", n=len(dates))) if dates else annotate("warning", t(lang, "no_dates"), 8)

    if job:
        keys = keywords(job)
        cv = text.lower()
        missing = [k for k in keys if not appears(k, cv)]
        res["keywords"] = {"total": len(keys), "missing": missing}
        level = "ok" if len(missing) <= len(keys) // 3 else "warning"
        annotate(level, t(lang, "kw_title", ok=len(keys) - len(missing), total=len(keys)),
              0 if level == "ok" else 5)
        if missing:
            annotate("warning", t(lang, "kw_missing", lst=", ".join(missing[:15])))

    res["score"] = max(res["score"], 0)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="check_ats.py",
                                 description="Comprueba si un CV en PDF es legible para un ATS.")
    ap.add_argument("pdf", help="CV en PDF")
    ap.add_argument("--job", help="archivo de texto con la oferta de empleo, para comparar palabras clave")
    ap.add_argument("--messages", choices=sorted(UI), help="idioma de los mensajes (es, en, pt)")
    ap.add_argument("--json", action="store_true", help="resultado en JSON")
    ap.add_argument("--minimum", type=int, default=0,
                    help="sale con código 1 si la puntuación es menor (útil en CI)")
    args = ap.parse_args(argv)
    cand = args.messages or os.environ.get("MEOW_LANG") or saved_messages() or os.environ.get("LANG", "es")[:2]
    lang = cand if cand in UI else "es"

    if not (shutil.which("pdftotext") and shutil.which("pdffonts")):
        print(t(lang, "no_poppler"), file=sys.stderr)
        return 2
    pdf = Path(args.pdf)
    if not pdf.exists():
        print(t(lang, "not_found", pdf=args.pdf), file=sys.stderr)
        return 2
    job = Path(args.job).read_text(encoding="utf-8", errors="replace") if args.job else None

    res = review(pdf, lang, job)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(t(lang, "title", pdf=pdf.name))
        for r in res["results"]:
            print(f"  {t(lang, r['level'])} {r['text']}")
        print(t(lang, "score", p=res["score"]))
    return 1 if res["score"] < args.minimum else 0


if __name__ == "__main__":
    sys.exit(main())
