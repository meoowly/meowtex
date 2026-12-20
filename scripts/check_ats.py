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
  scripts/check_ats.py cv.pdf [--job job.txt] [--json]

Needs poppler-utils (pdftotext, pdffonts, pdfinfo, pdfimages).
Only the Python 3.8+ standard library is required.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

# ---------------------------------------------------------------------------
# User-facing messages
# ---------------------------------------------------------------------------
UI = {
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
                 "key skills", "areas of expertise", "expertise",
                 "competências", "habilidades técnicas", "compétences", "kenntnisse",
                 "fähigkeiten", "competenze"],
}
EXAMPLES = {"s_exp": "Experience", "s_edu": "Education", "s_skills": "Skills"}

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


def t(key: str, **kw) -> str:
    return UI[key].format(**kw)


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


def review(pdf: Path, job: str | None) -> dict:
    res = {"pdf": str(pdf), "score": 100, "results": []}

    def annotate(level: str, text: str, penalty: int = 0):
        res["results"].append({"level": level, "text": text})
        res["score"] -= penalty

    text = run(["pdftotext", "-enc", "UTF-8", str(pdf), "-"])
    words = len(text.split())
    if words < 50:
        annotate("error", t("empty_text"), 60)
        res["score"] = max(res["score"], 0)
        return res
    annotate("ok", t("text_ok", n=words))

    # Fonts: embedded ("emb") and with a ToUnicode map ("uni")
    bad = []
    for line in run(["pdffonts", str(pdf)]).splitlines()[2:]:
        cols = line.split()
        if len(cols) >= 5 and (cols[-5] != "yes" or cols[-3] != "yes"):
            bad.append(cols[0])
    if bad:
        annotate("error", t("bad_fonts", f=", ".join(sorted(set(bad)))), 20)
    else:
        annotate("ok", t("fonts_ok"))

    unusual = sorted(set(UNUSUAL.findall(text)))
    if unusual:
        annotate("error", t("unusual", c=" ".join(unusual[:8])), 15)
    else:
        annotate("ok", t("unusual_ok"))

    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    annotate("ok", t("email", v=email.group(0))) if email else annotate("error", t("no_email"), 10)
    tel = next((c.strip() for c in re.findall(r"\+?\(?\d[\d ().-]{6,}\d", text)
                if 7 <= len(re.sub(r"\D", "", c)) <= 15), None)
    annotate("ok", t("phone", v=tel)) if tel else annotate("warning", t("no_phone"), 5)

    # Standard sections, and whether each heading sits on its own line
    lines = [normalize(l) for l in text.splitlines() if l.strip()]
    for key, names in SECTIONS.items():
        own = next((l for l in lines if l in names), None)
        inside = next((n for n in names for l in lines
                       if l.startswith(n + " ") and len(l) > len(n) + 25), None)
        if own:
            annotate("ok", t("section", s=own.title()))
        elif inside:
            annotate("warning", t("title_line", s=inside.title()), 10)
        else:
            annotate("warning", t("no_section", s=t(key), eg=EXAMPLES[key]), 8)

    images = max(len(run(["pdfimages", "-list", str(pdf)]).splitlines()) - 2, 0) \
        if shutil.which("pdfimages") else 0
    annotate("warning", t("images", n=images), 5) if images else annotate("ok", t("images_ok"))

    m = re.search(r"Pages:\s+(\d+)", run(["pdfinfo", str(pdf)]))
    pages = int(m.group(1)) if m else 0
    annotate("warning", t("pages", n=pages), 5) if pages > 2 else annotate("ok", t("pages_ok", n=pages))

    dates = re.findall(r"\b(?:\d{1,2}/)?(?:19|20)\d{2}\b", text)
    annotate("ok", t("dates", n=len(dates))) if dates else annotate("warning", t("no_dates"), 8)

    if job:
        keys = keywords(job)
        cv = text.lower()
        missing = [k for k in keys if not appears(k, cv)]
        res["keywords"] = {"total": len(keys), "missing": missing}
        level = "ok" if len(missing) <= len(keys) // 3 else "warning"
        annotate(level, t("kw_title", ok=len(keys) - len(missing), total=len(keys)),
              0 if level == "ok" else 5)
        if missing:
            annotate("warning", t("kw_missing", lst=", ".join(missing[:15])))

    res["score"] = max(res["score"], 0)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="check_ats.py",
                                 description="Checks whether a PDF CV is readable by an ATS.")
    ap.add_argument("pdf", help="CV as a PDF")
    ap.add_argument("--job", help="text file with the job posting, to compare keywords")
    ap.add_argument("--json", action="store_true", help="result as JSON")
    ap.add_argument("--all", action="store_true",
                    help="JSON: list the passed checks too (by default only problems and a count)")
    ap.add_argument("--minimum", type=int, default=0,
                    help="exit with code 1 if the score is lower (useful in CI)")
    args = ap.parse_args(argv)

    if not (shutil.which("pdftotext") and shutil.which("pdffonts")):
        print(t("no_poppler"), file=sys.stderr)
        return 2
    pdf = Path(args.pdf)
    if not pdf.exists():
        print(t("not_found", pdf=args.pdf), file=sys.stderr)
        return 2
    job = Path(args.job).read_text(encoding="utf-8", errors="replace") if args.job else None

    res = review(pdf, job)
    if args.json:
        if not args.all:  # agents act on problems; passed checks are only counted
            res = dict(res, results=[r for r in res["results"] if r["level"] != "ok"],
                       passed=sum(r["level"] == "ok" for r in res["results"]))
        print(json.dumps(res, ensure_ascii=False))
    else:
        print(t("title", pdf=pdf.name))
        for r in res["results"]:
            print(f"  {t(r['level'])} {r['text']}")
        print(t("score", p=res["score"]))
    return 1 if res["score"] < args.minimum else 0


if __name__ == "__main__":
    sys.exit(main())
