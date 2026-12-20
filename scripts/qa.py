#!/usr/bin/env python3
"""meowTeX · visual check of a PDF, page by page, without reading it.

  scripts/qa.py main.tex                 # compiles (cached) and checks
  scripts/qa.py document.pdf --log build/main.log
  scripts/qa.py main.tex --render qa/     # images of the flagged pages only

Finds what a person would notice when leafing through the PDF:

  error    text running off the page, overlapping text, fonts not embedded
  warning  lines past the margin (with page and source lines), bitmap
           (Type 3) fonts, images below --dpi, a heading stranded at the
           foot of a page
  note     pages left half empty, blank pages, underfull lines (--underfull)

The result is a score out of 100 and a checklist per page. --render writes
small images of the flagged pages only, so whoever checks looks at those
and not at the whole document.

Options:
  --log FILE        LaTeX log for a PDF given directly (default: NAME.log
                    next to it or in .meowtex-aux/)
  --dpi N           lowest acceptable image resolution (default 150; 300 for print)
  --threshold PT    ignore overfull lines smaller than PT points (default 2)
  --underfull       also report underfull lines (badness 10000)
  --render DIR      PNG of each flagged page at 60 dpi in DIR
  --json            machine-readable result

Needs poppler-utils (pdftotext, pdftoppm, pdffonts, pdfimages).
Exit codes: 0 no errors or warnings, 1 something to fix, 2 bad input.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import statistics
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEIGHT = {"error": 10, "warning": 4, "note": 1}
EDGE = 14.0           # points: closer than this to the paper edge is off the page
MESSAGES = {
    "off_page": "Text runs off the page: “{x}”.",
    "overlap": "Text overlaps other text: “{x}” and “{y}”.",
    "font_not_embedded": "Font {x} is not embedded (printers and submission systems reject it).",
    "type3_font": "Font {x} is a bitmap (Type 3) font: it looks blurry when zoomed. Install cm-super or use lmodern.",
    "overfull": "A line sticks out {pt} pt past the margin (source lines {lines}): “{x}”.",
    "underfull": "Loose line, badly spaced (source lines {lines}).",
    "low_resolution": "Image {w}×{h} px shown at {ppi} ppi (below {dpi}).",
    "heading_at_bottom": "Heading at the foot of the page, its text starts on the next page: “{x}”.",
    "half_empty": "Page only {fill} % full while the next one does not start a chapter.",
    "blank": "Blank page.",
}


def run(cmd: list[str]) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace").stdout


# ---------------------------------------------------------------------------
# LaTeX log: overfull and underfull lines with their page
# ---------------------------------------------------------------------------
def log_issues(log: str, threshold: float, underfull: bool) -> list[dict]:
    """Shipped pages appear as [N in the log, in order; a box reported before
    page N+1 is shipped is on that page (or the one after, for paragraphs
    split across pages)."""
    issues, page = [], 0
    joined = re.sub(r"\n(?=\S)", "\n", log)
    pattern = re.compile(r"(Overfull|Underfull) \\hbox \((?:([\d.]+)pt too wide|badness (\d+))\)"
                         r"[^\n]*?(?:lines? (\d+)(?:--(\d+))?)?\n([^\n]*)"
                         r"|\[(\d+)(?=[\s\]{<]|$)", re.M)
    for mt in pattern.finditer(joined):
        if mt.group(7):
            if int(mt.group(7)) == page + 1:
                page += 1
            continue
        kind = mt.group(1).lower()
        lines = mt.group(4) + (f"–{mt.group(5)}" if mt.group(5) and mt.group(5) != mt.group(4) else "") \
            if mt.group(4) else "?"
        if kind == "overfull":
            pt = float(mt.group(2))
            if pt < threshold:
                continue
            text = re.sub(r"\\[A-Za-z0-9]+/[^ ]*\s?|\[\]|\$|\(-?\d+\)|\s+", " ", mt.group(6)).strip()
            text = text if len(text) <= 60 else "…" + text[-60:]
            issues.append({"page": page + 1, "type": "warning", "code": "overfull",
                           "message": MESSAGES["overfull"].format(pt=f"{pt:.1f}", lines=lines, x=text),
                           "lines": lines})
        elif underfull and mt.group(3) == "10000":
            issues.append({"page": page + 1, "type": "note", "code": "underfull",
                           "message": MESSAGES["underfull"].format(lines=lines), "lines": lines})
    return issues


# ---------------------------------------------------------------------------
# Page geometry from pdftotext -bbox-layout
# ---------------------------------------------------------------------------
def pages_layout(pdf: Path) -> list[dict]:
    xml = run(["pdftotext", "-bbox-layout", str(pdf), "-"])
    xml = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", xml)
    xml = re.sub(r"<!DOCTYPE[^>]*>", "", xml).replace('xmlns="http://www.w3.org/1999/xhtml"', "")
    root = ET.fromstring(xml)
    out = []
    for p in root.iter("page"):
        W, H = float(p.get("width")), float(p.get("height"))
        lines = []
        for ln in p.iter("line"):
            words = [(float(w.get("xMin")), float(w.get("yMin")), float(w.get("xMax")), float(w.get("yMax")),
                      w.text or "") for w in ln.iter("word")]
            if words:
                box = [float(ln.get(k)) for k in ("xMin", "yMin", "xMax", "yMax")]
                lines.append({"box": box, "words": words})
        out.append({"width": W, "height": H, "lines": lines})
    return out


def overlaps(lines: list[dict]) -> list[tuple[str, str]]:
    """Words of different lines whose boxes cover each other substantially."""
    cells: dict[tuple[int, int], list] = {}
    found, seen = [], set()
    for li, ln in enumerate(lines):
        for w in ln["words"]:
            x0, y0, x1, y1, text = w
            # glyph boxes include the font's ascent and descent: keep the middle 60 %
            y0, y1 = y0 + 0.2 * (y1 - y0), y1 - 0.2 * (y1 - y0)
            if x1 - x0 < 1 or y1 - y0 < 1 or not any(c.isalnum() for c in text) \
                    or any(unicodedata.category(c) in ("Sm", "So", "Sk", "Lm", "Mn", "Pd") for c in text):
                continue
            box = (x0, y0, x1, y1, text)
            for cx in range(int(x0 // 40), int(x1 // 40) + 1):
                for cy in range(int(y0 // 40), int(y1 // 40) + 1):
                    for lj, v in cells.get((cx, cy), []):
                        if lj == li or (id(v), id(box)) in seen:
                            continue
                        seen.add((id(v), id(box)))
                        ix = min(x1, v[2]) - max(x0, v[0])
                        iy = min(y1, v[3]) - max(y0, v[1])
                        if ix > 0 and iy > 0:
                            small = min((x1 - x0) * (y1 - y0), (v[2] - v[0]) * (v[3] - v[1]))
                            if ix * iy > 0.3 * small:
                                found.append((v[4], text))
                    cells.setdefault((cx, cy), []).append((li, box))
    return found


def ink_rows(pdf: Path, pages: int) -> list[tuple[float, float] | None]:
    """(first, last) inked row of each page as a fraction of its height, from a
    20 dpi greyscale render; None for a blank page."""
    tmp = Path(subprocess.run(["mktemp", "-d"], capture_output=True, text=True).stdout.strip())
    try:
        subprocess.run(["pdftoppm", "-gray", "-r", "20", str(pdf), str(tmp / "p")], check=True,
                       capture_output=True)
        out = []
        for f in sorted(tmp.glob("p-*.pgm"), key=lambda f: int(f.stem.split("-")[-1])):
            data = f.read_bytes()
            mt = re.match(rb"P5\s+(\d+)\s+(\d+)\s+(\d+)\s", data)
            w, h = int(mt.group(1)), int(mt.group(2))
            px = data[mt.end():]
            rows = [y for y in range(h) if min(px[y * w:(y + 1) * w]) < 200]
            out.append((rows[0] / h, (rows[-1] + 1) / h) if rows else None)
        return out + [None] * (pages - len(out))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def page_issues(pdf: Path, layout: list[dict]) -> list[dict]:
    issues = []
    ink = ink_rows(pdf, len(layout))
    heights = [ln["box"][3] - ln["box"][1] for p in layout for ln in p["lines"]]
    body = statistics.median(heights) if heights else 10
    for n, p in enumerate(layout, 1):
        W, H, lines = p["width"], p["height"], p["lines"]
        # off the page
        off = [w[4] for ln in lines for w in ln["words"]
               if w[0] < EDGE * 0.5 or w[2] > W - EDGE or w[3] > H - EDGE * 0.5 or w[1] < EDGE * 0.3]
        if off:
            issues.append({"page": n, "type": "error", "code": "off_page",
                           "message": MESSAGES["off_page"].format(x=" ".join(off[:6]))})
        for a, b in overlaps(lines)[:3]:
            issues.append({"page": n, "type": "error", "code": "overlap",
                           "message": MESSAGES["overlap"].format(x=a, y=b)})
        # body lines: not running headers or footers
        content = [ln for ln in lines if 0.08 * H < ln["box"][1] < 0.92 * H]
        if content and 1 < n < len(layout) and H > W:
            last = max(content, key=lambda ln: ln["box"][3])
            h = last["box"][3] - last["box"][1]
            text = " ".join(w[4] for w in last["words"])
            below = [ln for ln in content if ln["box"][1] > last["box"][1] - 0.5]
            prose = [ln for ln in content if ln["box"][3] - ln["box"][1] <= 1.1 * body]
            letters = sum(c.isalpha() for c in text)
            if h > 1.15 * body and len(last["words"]) <= 10 and len(below) == 1 and len(prose) >= 3 \
                    and letters >= 0.6 * len(text.replace(" ", "")) and re.search(r"[^\W\d_]{3}", text) and not re.search(r"[.:;,]$", text):
                issues.append({"page": n, "type": "warning", "code": "heading_at_bottom",
                               "message": MESSAGES["heading_at_bottom"].format(x=text[:60])})
        # a deliberate break: the next page with ink opens with a heading (chapter,
        # part, or a section after \clearpage), or this page holds a large one
        k = n
        while k < len(layout) and ink[k] is None:
            k += 1
        nxt = sorted((ln for ln in layout[k]["lines"] if 0.08 * H < ln["box"][1] < 0.92 * H),
                     key=lambda ln: ln["box"][1]) if k < len(layout) else []
        size = lambda ln: ln["box"][3] - ln["box"][1]  # noqa: E731
        starts_chapter = bool(nxt) and (size(nxt[0]) > 1.25 * body or any(
            ln["box"][1] < 0.3 * H and size(ln) > 1.4 * body for ln in nxt))
        title_page = n == 1 or any(size(ln) > 1.4 * body for ln in content)
        if ink[n - 1] is None:
            if not starts_chapter:
                issues.append({"page": n, "type": "note", "code": "blank", "message": MESSAGES["blank"]})
        elif n < len(layout) and H > W and content and not starts_chapter and not title_page:
            bottom = max(ln["box"][3] for ln in content) / H
            if bottom < 0.55 and ink[n - 1][1] < 0.6:
                issues.append({"page": n, "type": "note", "code": "half_empty",
                               "message": MESSAGES["half_empty"].format(fill=round(bottom * 100))})
    return issues


def font_issues(pdf: Path) -> list[dict]:
    issues = []
    seen = set()
    for line in run(["pdffonts", str(pdf)]).splitlines()[2:]:
        mt = re.match(r"(\S+)\s+(.*?)\s{2,}(\S+)\s+(yes|no)\s+(yes|no)\s+(yes|no)", line)
        if not mt:
            continue
        name, type, emb = mt.group(1), mt.group(2), mt.group(4)
        if name in seen:
            continue
        seen.add(name)
        if emb == "no":
            issues.append({"page": None, "type": "error", "code": "font_not_embedded",
                           "message": MESSAGES["font_not_embedded"].format(x=name)})
        elif type.startswith("Type 3"):
            issues.append({"page": None, "type": "warning", "code": "type3_font",
                           "message": MESSAGES["type3_font"].format(x=name)})
    return issues


def image_issues(pdf: Path, dpi: int) -> list[dict]:
    issues = []
    for line in run(["pdfimages", "-list", str(pdf)]).splitlines()[2:]:
        f = line.split()
        if len(f) < 14 or f[2] in ("smask", "stencil"):
            continue
        try:
            page, w, h, xppi, yppi = int(f[0]), int(f[3]), int(f[4]), int(f[12]), int(f[13])
        except ValueError:
            continue
        if min(xppi, yppi) < dpi and w * h > 64 * 64:
            issues.append({"page": page, "type": "warning", "code": "low_resolution",
                           "message": MESSAGES["low_resolution"].format(w=w, h=h, ppi=min(xppi, yppi), dpi=dpi)})
    return issues


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="qa.py", description="Page-by-page visual check of a PDF.")
    ap.add_argument("document", help=".tex (compiled first, cached) or .pdf")
    ap.add_argument("--log")
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--threshold", type=float, default=2.0)
    ap.add_argument("--underfull", action="store_true")
    ap.add_argument("--render")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    for tool in ("pdftotext", "pdftoppm", "pdffonts", "pdfimages"):
        if not shutil.which(tool):
            print(f"{tool} is missing: install poppler-utils (scripts/doctor.py pdf).", file=sys.stderr)
            return 2
    doc = Path(args.document)
    if not doc.exists():
        print(f"{doc}: file not found", file=sys.stderr)
        return 2
    log_path = Path(args.log) if args.log else None
    if doc.suffix == ".tex":
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "compile.py"), str(doc), "--json"],
                           capture_output=True, text=True)
        try:
            res = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            res = {"ok": False}
        if not res.get("ok"):
            print("The document does not compile; run compile.py first.", file=sys.stderr)
            return 2
        pdf = Path(res["pdf"])
        log_path = log_path or (Path(res["log"]) if res.get("log") else None)
    else:
        pdf = doc
        if not log_path:
            for c in (pdf.with_suffix(".log"), pdf.parent / ".meowtex-aux" / (pdf.stem + ".log")):
                if c.exists():
                    log_path = c
                    break

    layout = pages_layout(pdf)
    issues = []
    if log_path and log_path.exists():
        issues += log_issues(log_path.read_text(encoding="utf-8", errors="replace"), args.threshold, args.underfull)
    issues += font_issues(pdf) + image_issues(pdf, args.dpi) + page_issues(pdf, layout)
    issues.sort(key=lambda i: (i["page"] or 0, -WEIGHT[i["type"]]))
    score = max(0, 100 - sum(WEIGHT[i["type"]] for i in issues))
    flagged = sorted({i["page"] for i in issues if i["page"] and i["type"] != "note"})
    images = []
    if args.render and flagged:
        out = Path(args.render)
        out.mkdir(parents=True, exist_ok=True)
        for n in flagged:
            base = out / f"{pdf.stem}-page-{n}"
            subprocess.run(["pdftoppm", "-png", "-r", "60", "-f", str(n), "-l", str(n), "-singlefile",
                            str(pdf), str(base)], capture_output=True)
            images.append(str(base) + ".png")
    counts = {t: sum(1 for i in issues if i["type"] == t) for t in WEIGHT}
    result = {"pdf": str(pdf), "pages": len(layout), "score": score, "counts": counts,
              "flagged_pages": flagged, "issues": issues, "log": str(log_path) if log_path else None}
    if images:
        result["images"] = images
    if args.json:
        print(json.dumps({k: v for k, v in result.items() if v not in (None, [], {})}, ensure_ascii=False))
    else:
        print(f"{pdf.name}: {len(layout)} pages, score {score}/100 "
              f"({counts['error']} errors, {counts['warning']} warnings, {counts['note']} notes).")
        if not log_path:
            print("  (no LaTeX log found: lines past the margin are not checked)")
        current = object()
        for i in issues:
            if i["page"] != current:
                current = i["page"]
                print("Whole document:" if current is None else f"Page {current}:")
            print(f"  [{i['type']}] {i['message']}")
        for img in images:
            print(f"  image: {img}")
    return 1 if counts["error"] or counts["warning"] else 0


if __name__ == "__main__":
    sys.exit(main())
