#!/usr/bin/env python3
"""meowTeX · everyday PDF operations, with clear messages.

  scripts/pdf.py info document.pdf
  scripts/pdf.py merge a.pdf b.pdf c.pdf -o all.pdf
  scripts/pdf.py extract thesis.pdf 1-3,7,10-z -o excerpt.pdf
  scripts/pdf.py split book.pdf [--every 10] [-o folder/]
  scripts/pdf.py rotate scan.pdf 90 [--pages 2,4]
  scripts/pdf.py compress report.pdf [--quality screen|ebook|printer|high] [--web]
  scripts/pdf.py protect contract.pdf --password SECRET [--no-print] [--no-copy] [--no-modify]
  scripts/pdf.py unprotect contract.pdf --password SECRET
  scripts/pdf.py stamp report.pdf --text BORRADOR [--color gray|red|blue] [--opacity 0.15]
  scripts/pdf.py pdfa thesis.pdf [--level 2b]
  scripts/pdf.py fields form.pdf                    # what a fillable form asks
  scripts/pdf.py words form.pdf --page 1            # text lines with positions
  scripts/pdf.py grid scan.pdf --page 1             # PNG with a coordinate grid
  scripts/pdf.py fill form.pdf values.json [--flatten]

Every command accepts -o (output; by default <name>-<command>.pdf next to
the input, never overwriting it), --json and.

Pages use qpdf's syntax: 1-3,7,10-z (z is the last page, r1 also the last,
r2 the one before...). Passwords can also be given in MEOW_PDF_PASSWORD; they
are passed to qpdf through a private temporary file, not on the command line.

Filling someone else's form: "fields" lists the fields of a fillable PDF
(name, kind, options, page); "fill" takes a JSON file with
  {"fields": {"name": "Ana", "privacy": true, "course": "Statistics"},
   "text": [{"page": 1, "after": "Date:", "value": "1 March"},
            {"page": 2, "x": 72, "y": 130, "value": "X", "size": 12}]}
"fields" sets the form's own fields (appearances are generated, so every
viewer shows them; --flatten makes them plain text); "text" writes on PDFs
without fields, after a label found in the page ("after", "below") or at
x, y in points from the top-left corner. "words" gives the labels and their
positions without reading the page as an image; "grid" draws a grid in
points over a page (for scans, whose text cannot be read).

Tools: qpdf (all but compression and PDF/A), Ghostscript (compress, pdfa),
poppler-utils (info, words, grid; merge/extract/split also work with it
when qpdf is missing), pdfLaTeX (stamp, fill with "text", grid).
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import escape  # noqa: E402

UI = {"not_found": "{x} does not exist.",
     "missing": "{h} is missing. Install it: {how}.",
     "same_file": "The output cannot be the same file as the input.",
     "pages": "Invalid pages: {x}. Examples: 1-3,7  ·  5-z  ·  r1 (the last one).",
     "encrypted": "{x} is password protected: run unprotect --password first.",
     "wrong_password": "Wrong password.",
     "no_password": "Password missing: --password or the MEOW_PDF_PASSWORD variable.",
     "failure": "{h} failed:\n{e}",
     "merge": "Merged PDF: {pdf} ({n} pages from {k} files).",
     "extract": "Extracted pages: {pdf} ({n} pages).",
     "split": "{k} files in {dir}.",
     "rotate": "Rotated PDF: {pdf}.",
     "compress": "Compressed PDF: {pdf} ({before} → {after}, {pct} smaller).",
     "no_reduce": "Could not reduce it further: {pdf} is a lossless optimised copy ({before} → {after}).",
     "protect": "Protected PDF (AES-256): {pdf}.",
     "owner": "Owner password (to lift the restrictions): {password}",
     "unprotect": "PDF without password: {pdf}.",
     "stamp": "PDF stamped with “{text}”: {pdf}.",
     "pdfa": "PDF/A-{level}: {pdf}. Check it with veraPDF if it goes to an official repository.",
     "icc": "Ghostscript's srgb.icc colour profile was not found.",
     "info_header": "{pdf}: {pages} pages, {tam}, PDF {version}",
     "no_fields": "{x} has no form fields: write on it with \"text\" entries (see pdf.py words).",
     "fields": "{n} fields in {x}.",
     "unknown_field": "No field named “{x}”. Fields: {names}.",
     "bad_option": "“{v}” is not an option of “{x}”. Options: {options}.",
     "label_missing": "“{x}” was not found on page {p}. Lines of that page: pdf.py words --page {p}.",
     "bad_values": "{x} must be a JSON object with \"fields\" and/or \"text\".",
     "fill": "Filled PDF: {pdf} ({f} fields, {t} texts{flat}).",
     "grid": "Grid image of page {p}: {png} (points from the top-left corner; page {w:.0f} x {h:.0f} pt)."}

INSTALL = {"qpdf": "apt install qpdf · brew install qpdf · choco install qpdf",
            "gs": "apt install ghostscript · brew install ghostscript",
            "pdfinfo": "apt install poppler-utils · brew install poppler",
            "pdflatex": "TeX Live"}

# Ghostscript presets: screen ~72 dpi images, ebook ~150, printer and prepress ~300.
QUALITY = {"screen": "/screen", "ebook": "/ebook", "printer": "/printer", "high": "/prepress"}
COLORS = {"gray": "black!60", "red": "red!75!black", "blue": "blue!60!black"}


class Failure(Exception):
    def __init__(self, msg: str, code: int = 1):
        super().__init__(msg)
        self.code = code


class Tools:
    def __init__(self, ui: dict):
        self.ui = ui

    def require(self, h: str) -> str:
        fpath = shutil.which(h)
        if not fpath:
            raise Failure(self.ui["missing"].format(h=h, how=INSTALL.get(h, h)), 2)
        return fpath

    def run(self, cmd: list[str], name: str, ok=(0,)) -> subprocess.CompletedProcess:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                           errors="replace")
        if p.returncode not in ok:
            err = (p.stderr or p.stdout).strip()
            if "invalid password" in err.lower():
                raise Failure(self.ui["wrong_password"])
            raise Failure(self.ui["failure"].format(h=name, e=err[-1500:]))
        return p


def tam(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return str(n)


def info_pdf(pdf: Path) -> dict:
    """pdfinfo as a dict (pages, size, version, encrypted, form, tagged...)."""
    data = {"file": str(pdf), "bytes": pdf.stat().st_size}
    if shutil.which("pdfinfo"):
        p = subprocess.run(["pdfinfo", str(pdf)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, errors="replace")
        if "password" in p.stderr.lower():
            # Opening needs a password: pdfinfo cannot read anything else.
            data.update(encrypted=True, pages=0)
            return data
        fields = {}
        for line in p.stdout.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                fields[k.strip()] = v.strip()
        data.update(
            pages=int(fields.get("Pages", "0") or 0),
            version=fields.get("PDF version", "?"),
            page_size=fields.get("Page size", ""),
            encrypted=fields.get("Encrypted", "no").startswith("yes"),
            form=fields.get("Form", "none") not in ("none", ""),
            tagged=fields.get("Tagged", "no") == "yes",
            title=fields.get("Title", ""),
            author=fields.get("Author", ""),
            producer=fields.get("Producer", ""))
    elif shutil.which("qpdf"):
        p = subprocess.run(["qpdf", "--show-npages", str(pdf)], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, text=True)
        data["pages"] = int(p.stdout.strip() or 0)
    return data


def encrypted(pdf: Path) -> bool:
    if shutil.which("qpdf"):
        # 0: a password is needed to open it; 2: not encrypted; 3: only
        # permission restrictions, which qpdf can work with.
        return subprocess.run(["qpdf", "--requires-password", str(pdf)]).returncode == 0
    return bool(info_pdf(pdf).get("encrypted"))


def page_points(pdf: Path) -> tuple[float, float]:
    """Width and height of page 1 in PostScript points (rotation applied)."""
    p = subprocess.run(["pdfinfo", "-f", "1", "-l", "1", str(pdf)], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, text=True, errors="replace")
    m = re.search(r"Page\s+1 size:\s*([\d.]+) x ([\d.]+)", p.stdout)
    r = re.search(r"Page\s+1 rot:\s*(\d+)", p.stdout)
    w, h = (float(m.group(1)), float(m.group(2))) if m else (595.28, 841.89)
    if r and int(r.group(1)) % 180 == 90:
        w, h = h, w
    return w, h


def check_pages(text: str, ui: dict) -> str:
    text = text.replace(" ", "")
    if not re.fullmatch(r"(r?\d+|z)(-(r?\d+|z))?(,(r?\d+|z)(-(r?\d+|z))?)*", text):
        raise Failure(ui["pages"].format(x=text), 2)
    return text


class ArgsFile:
    """qpdf @file with arguments that must not appear in the process list."""

    def __init__(self, args: list[str]):
        fd, self.fpath = tempfile.mkstemp(prefix="meow-", suffix=".args")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("\n".join(args) + "\n")
        os.chmod(self.fpath, 0o600)

    def __enter__(self):
        return "@" + self.fpath

    def __exit__(self, *exc):
        try:
            os.unlink(self.fpath)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def cmd_info(a, ui, h, res):
    d = info_pdf(a.input[0])
    res.update(d)
    lines = [ui["info_header"].format(pdf=a.input[0].name, pages=d.get("pages", "?"),
                                    tam=tam(d["bytes"]), version=d.get("version", "?"))]
    for k in ("page_size", "title", "author", "producer"):
        if d.get(k):
            lines.append(f"  {k}: {d[k]}")
    for k in ("encrypted", "form", "tagged"):
        if k in d:
            lines.append(f"  {k}: {'yes' if d[k] else 'no'}")
    return "\n".join(lines)


def cmd_merge(a, ui, h, res):
    output = a.output
    if shutil.which("qpdf"):
        h.run(["qpdf", "--empty", "--pages", *map(str, a.input), "--", str(output)], "qpdf")
    else:
        h.require("pdfunite")
        h.run(["pdfunite", *map(str, a.input), str(output)], "pdfunite")
    n = info_pdf(output).get("pages", 0)
    res.update(pdf=str(output), pages=n)
    return ui["merge"].format(pdf=output, n=n, k=len(a.input))


def cmd_extract(a, ui, h, res):
    span = check_pages(a.pages, ui)
    input, output = a.input[0], a.output
    if shutil.which("qpdf"):
        h.run(["qpdf", str(input), "--pages", ".", span, "--", str(output)], "qpdf")
    else:
        # poppler fallback: one file per page, then join them
        total = info_pdf(input).get("pages", 0)
        pages = expand(span, total, ui)
        with tempfile.TemporaryDirectory() as tmp:
            parts = []
            for i in pages:
                part = Path(tmp) / f"p{i}.pdf"
                h.run(["pdfseparate", "-f", str(i), "-l", str(i), str(input), str(part)], "pdfseparate")
                parts.append(str(part))
            h.run(["pdfunite", *parts, str(output)], "pdfunite")
    n = info_pdf(output).get("pages", 0)
    res.update(pdf=str(output), pages=n)
    return ui["extract"].format(pdf=output, n=n)


def expand(span: str, total: int, ui: dict) -> list[int]:
    def num(x: str) -> int:
        if x == "z":
            return total
        if x.startswith("r"):
            return total - int(x[1:]) + 1
        return int(x)
    pages = []
    for part in span.split(","):
        ab = part.split("-")
        i, j = num(ab[0]), num(ab[-1])
        if not (1 <= i <= total and 1 <= j <= total):
            raise Failure(ui["pages"].format(x=span), 2)
        pages.extend(range(i, j + 1) if i <= j else range(i, j - 1, -1))
    return pages


def cmd_split(a, ui, h, res):
    input = a.input[0]
    folder = Path(a.output_dir) if a.output_dir else input.with_name(input.stem + "-partes")
    folder.mkdir(parents=True, exist_ok=True)
    pattern = folder / f"{input.stem}-%d.pdf"
    if shutil.which("qpdf"):
        h.run(["qpdf", f"--split-pages={a.every}", str(input), str(folder / f"{input.stem}.pdf")], "qpdf")
    else:
        if a.every != 1:
            h.require("qpdf")
        h.run(["pdfseparate", str(input), str(pattern)], "pdfseparate")
    files = sorted(str(p) for p in folder.glob(f"{input.stem}-*.pdf"))
    res.update(files=files, folder=str(folder))
    return ui["split"].format(k=len(files), dir=folder)


def cmd_rotate(a, ui, h, res):
    h.require("qpdf")
    angle = a.degrees % 360
    if angle not in (0, 90, 180, 270):
        raise Failure("90, 180, 270, -90", 2)
    span = check_pages(a.pages, ui) if a.pages else "1-z"
    h.run(["qpdf", str(a.input[0]), f"--rotate=+{angle}:{span}", "--", str(a.output)], "qpdf")
    res.update(pdf=str(a.output))
    return ui["rotate"].format(pdf=a.output)


def cmd_compress(a, ui, h, res):
    input, output = a.input[0], a.output
    before = input.stat().st_size
    gs = shutil.which("gs") or shutil.which("gswin64c")
    if not gs and not shutil.which("qpdf"):
        h.require("gs")
    candidate = None
    with tempfile.TemporaryDirectory() as tmp:
        if gs:
            candidate = Path(tmp) / "gs.pdf"
            h.run([gs, "-q", "-dBATCH", "-dNOPAUSE", "-dSAFER", "-sDEVICE=pdfwrite",
                      "-dCompatibilityLevel=1.6", f"-dPDFSETTINGS={QUALITY[a.quality]}",
                      "-dDetectDuplicateImages=true", "-dCompressFonts=true",
                      f"-sOutputFile={candidate}", str(input)], "Ghostscript")
        # Lossless pass (object streams, recompressed streams), also on the
        # Ghostscript result; --linearize makes the first page show sooner
        # when the PDF is opened from the web.
        if shutil.which("qpdf"):
            base = candidate if candidate and candidate.stat().st_size < before else input
            lossless = Path(tmp) / "qpdf.pdf"
            cmd = ["qpdf", str(base), "--object-streams=generate", "--compress-streams=y",
                   "--recompress-flate", "--compression-level=9"]
            if a.web:
                cmd.append("--linearize")
            h.run(cmd + ["--", str(lossless)], "qpdf", ok=(0, 3))
            if not candidate or lossless.stat().st_size < candidate.stat().st_size or a.web:
                candidate = lossless
        after = candidate.stat().st_size
        if after >= before:
            # Never hand back something bigger than what came in.
            shutil.copy2(input, output)
            res.update(pdf=str(output), before=before, after=before, reduced=False)
            return ui["no_reduce"].format(pdf=output, before=tam(before), after=tam(before))
        shutil.copy2(candidate, output)
    pct = f"{100 * (before - after) / before:.0f} %"
    res.update(pdf=str(output), before=before, after=after, reduced=True)
    return ui["compress"].format(pdf=output, before=tam(before), after=tam(after), pct=pct)


def password(a, ui) -> str:
    c = a.password or os.environ.get("MEOW_PDF_PASSWORD", "")
    if not c:
        raise Failure(ui["no_password"], 2)
    return c


def generated_password() -> str:
    # One in 64 tokens starts with "-", which qpdf would read as an option.
    while True:
        token = secrets.token_urlsafe(12)
        if not token.startswith("-"):
            return token


def cmd_protect(a, ui, h, res):
    h.require("qpdf")
    user = password(a, ui)
    restricts = a.no_print or a.no_copy or a.no_modify
    # With restrictions, the owner password must differ from the user one,
    # otherwise opening the file with it lifts every restriction.
    owner = a.owner_password or (generated_password() if restricts else user)
    if user.startswith("-") or owner.startswith("-"):
        # qpdf reads a positional password that starts with "-" as an option;
        # the named form needs qpdf 11.7 or later.
        options = ["--encrypt", f"--user-password={user}", f"--owner-password={owner}", "--bits=256"]
    else:
        options = ["--encrypt", user, owner, "256"]
    if a.no_print:
        options.append("--print=none")
    if a.no_copy:
        options.append("--extract=n")
    if a.no_modify:
        options += ["--modify=none", "--annotate=n", "--form=n", "--assemble=n"]
    options.append("--")
    with ArgsFile(options) as arguments:
        h.run(["qpdf", str(a.input[0]), arguments, str(a.output)], "qpdf")
    res.update(pdf=str(a.output), restrictions=bool(restricts))
    msg = ui["protect"].format(pdf=a.output)
    if restricts and not a.owner_password:
        res["owner_password"] = owner
        msg += "\n" + ui["owner"].format(password=owner)
    return msg


def cmd_unprotect(a, ui, h, res):
    h.require("qpdf")
    with ArgsFile([f"--password={password(a, ui)}", "--decrypt"]) as arguments:
        h.run(["qpdf", arguments, str(a.input[0]), str(a.output)], "qpdf")
    res.update(pdf=str(a.output))
    return ui["unprotect"].format(pdf=a.output)


def cmd_stamp(a, ui, h, res):
    h.require("qpdf")
    pdflatex = h.require("pdflatex")
    input = a.input[0]
    w, height = page_points(input)
    text = a.text.strip()
    # Fit the text along the diagonal: Latin Modern Sans bold is ~0.62 em
    # per character on average.
    diagonal = (w ** 2 + height ** 2) ** 0.5
    pt = max(18.0, min(130.0, 0.6 * diagonal / (0.62 * max(len(text), 1))))
    angle = a.angle if a.angle is not None else round(math.degrees(math.atan2(height, w)))
    color = COLORS.get(a.color, a.color)
    stamp = rf"""\documentclass{{article}}
\usepackage[paperwidth={w}bp, paperheight={height}bp, margin=0pt]{{geometry}}
\usepackage[T1]{{fontenc}}
\usepackage{{lmodern}}
\usepackage{{tikz}}
\pagestyle{{empty}}
\begin{{document}}\noindent
\begin{{tikzpicture}}[remember picture, overlay]
  \node[rotate={angle}, opacity={a.opacity}, text={color},
        font=\sffamily\bfseries\fontsize{{{pt:.1f}}}{{{pt * 1.1:.1f}}}\selectfont]
    at (current page.center) {{{escape(text)}}};
\end{{tikzpicture}}
\end{{document}}
"""
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "sello.tex").write_text(stamp, encoding="utf-8")
        for _ in range(2):  # remember picture needs two runs
            h.run([pdflatex, "-interaction=nonstopmode", "-halt-on-error",
                      f"-output-directory={tmp}", str(Path(tmp) / "sello.tex")], "pdflatex")
        layer = "--underlay" if a.below else "--overlay"
        h.run(["qpdf", str(input), layer, str(Path(tmp) / "sello.pdf"), "--repeat=1", "--",
                  str(a.output)], "qpdf")
    res.update(pdf=str(a.output))
    return ui["stamp"].format(pdf=a.output, text=text)


def profile_srgb() -> str | None:
    candidates = ["/usr/share/color/icc/ghostscript/srgb.icc"]
    for root in ("/usr/share/ghostscript", "/usr/local/share/ghostscript",
                 "/opt/homebrew/share/ghostscript", "C:/Program Files/gs"):
        candidates += sorted(glob.glob(f"{root}/*/iccprofiles/srgb.icc"), reverse=True)
        candidates += sorted(glob.glob(f"{root}/*/Resource/ColorSpace/srgb.icc"), reverse=True)
    for c in candidates:
        if Path(c).is_file():
            return c
    return None


def cmd_pdfa(a, ui, h, res):
    gs = shutil.which("gs") or shutil.which("gswin64c") or h.require("gs")
    icc = profile_srgb()
    if not icc:
        raise Failure(ui["icc"], 2)
    part = a.level[0]
    # Output intent with the sRGB profile, as PDF/A requires; written here
    # rather than taken from Ghostscript's sample file so no editing is needed.
    definition = f"""%!
/ICCProfile ({icc}) def
[/_objdef {{icc_PDFA}} /type /stream /OBJ pdfmark
[{{icc_PDFA}} << /N 3 >> /PUT pdfmark
[{{icc_PDFA}} ICCProfile (r) file /PUT pdfmark
[/_objdef {{OutputIntent_PDFA}} /type /dict /OBJ pdfmark
[{{OutputIntent_PDFA}} << /Type /OutputIntent /S /GTS_PDFA1
  /DestOutputProfile {{icc_PDFA}} /OutputConditionIdentifier (sRGB) >> /PUT pdfmark
[{{Catalog}} << /OutputIntents [ {{OutputIntent_PDFA}} ] >> /PUT pdfmark
"""
    with tempfile.TemporaryDirectory() as tmp:
        ps = Path(tmp) / "pdfa.ps"
        ps.write_text(definition, encoding="latin-1")
        h.run([gs, "-q", "-dBATCH", "-dNOPAUSE", "-dNOOUTERSAVE", f"-dPDFA={part}",
                  "-dPDFACompatibilityPolicy=1", "-sColorConversionStrategy=RGB",
                  "-sDEVICE=pdfwrite", f"--permit-file-read={icc}",
                  f"-sOutputFile={a.output}", str(ps), str(a.input[0])], "Ghostscript")
    res.update(pdf=str(a.output), level=a.level)
    return ui["pdfa"].format(pdf=a.output, level=a.level.upper())



# ---------------------------------------------------------------------------
# Forms: someone else's PDF, with or without fields
# ---------------------------------------------------------------------------
def pdf_name(name: str) -> str:
    """A PDF name as qpdf's JSON writes it (/On#20site or /\376\377...) -> text."""
    raw = name[1:] if name.startswith("/") else name
    raw = re.sub(r"#([0-9A-Fa-f]{2})", lambda m: chr(int(m.group(1), 16)), raw)
    raw = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), raw)
    data = raw.encode("latin-1", "replace")
    if data.startswith(b"\xfe\xff"):
        return data[2:].decode("utf-16-be", "replace")
    return data.decode("utf-8", "replace")


def pdf_text(value) -> str:
    if isinstance(value, str):
        if value.startswith("u:"):
            return value[2:]
        if value.startswith("b:"):
            try:
                return bytes.fromhex(value[2:]).decode("utf-16" if value[2:6].lower() == "feff" else "latin-1")
            except ValueError:
                return ""
        if value.startswith("/"):
            return pdf_name(value)
    return "" if value is None else str(value)


def form_json(pdf: Path, h) -> dict:
    p = h.run(["qpdf", "--json=2", str(pdf)], "qpdf", ok=(0, 3))
    return json.loads(p.stdout)


def form_fields(data: dict) -> list[dict]:
    """Fields of the form, one entry per name (radio buttons gathered)."""
    objs = data["qpdf"][1]
    fields: dict[str, dict] = {}
    for f in data.get("acroform", {}).get("fields", []):
        if f.get("fieldflags", 0) & 65536:    # push buttons (print, reset) are not data
            continue
        name = f["fullname"]
        if f.get("istext"):
            kind = "text"
        elif f.get("ischoice"):
            kind = "choice"
        elif f.get("isradiobutton"):
            kind = "radio"
        elif f.get("ischeckbox"):
            kind = "checkbox"
        else:
            continue
        widget = objs.get("obj:" + f["annotation"]["object"], {}).get("value", {})
        states = [k for k in widget.get("/AP", {}).get("/N", {}) if k != "/Off"]
        e = fields.setdefault(name, {"name": name, "kind": kind, "page": f.get("pageposfrom1"),
                                      "objects": [], "states": []})
        e["objects"].append(f["object"])
        e["widgets"] = e.get("widgets", []) + [f["annotation"]["object"]]
        e["states"] += [s for s in states if s not in e["states"]]
        if f.get("fieldflags", 0) & 2:
            e["required"] = True
        if kind == "text" and f.get("fieldflags", 0) & 4096:
            e["multiline"] = True
        if kind == "choice":
            e["options"] = f.get("choices", [])
        value = pdf_text(f.get("value"))
        if value and value != "Off":
            e["value"] = value
    for e in fields.values():
        if e["kind"] == "radio":
            e["options"] = [pdf_name(s) for s in e["states"]]
        elif e["kind"] == "checkbox":
            e["on"] = pdf_name(e["states"][0]) if e["states"] else "Yes"
    return list(fields.values())


def page_words(pdf: Path, page: int) -> tuple[float, float, list[dict]]:
    """Lines of one page with their box in points from the top-left corner."""
    p = subprocess.run(["pdftotext", "-bbox-layout", "-f", str(page), "-l", str(page), str(pdf), "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace")
    size = re.search(r'<page width="([\d.]+)" height="([\d.]+)"', p.stdout)
    w, hgt = (float(size.group(1)), float(size.group(2))) if size else page_points(pdf)
    lines = []
    for line in re.finditer(r"<line ([^>]*)>(.*?)</line>", p.stdout, re.S):
        words = [(dict(re.findall(r'(\w+)="([\d.]+)"', m.group(1))), html_unescape(m.group(2)))
                 for m in re.finditer(r"<word ([^>]*)>(.*?)</word>", line.group(2), re.S)]
        if words:
            lines.append({"text": " ".join(t for _, t in words),
                          "words": [(t, float(b["xMin"]), float(b["yMin"]), float(b["xMax"]), float(b["yMax"]))
                                    for b, t in words]})
    return w, hgt, lines


def html_unescape(text: str) -> str:
    import html
    return html.unescape(text)


def find_label(lines: list[dict], label: str) -> tuple[float, float, float, float] | None:
    """Box (x1, y1, x2, y2) of the words that spell the label, first match."""
    want = label.lower().split()
    for line in lines:
        words = line["words"]
        low = [w[0].lower() for w in words]
        for i in range(len(words) - len(want) + 1):
            if all(low[i + k] == want[k] or (k == len(want) - 1 and low[i + k].startswith(want[k]))
                   for k in range(len(want))):
                chosen = words[i:i + len(want)]
                return (chosen[0][1], min(w[2] for w in chosen), chosen[-1][3], max(w[4] for w in chosen))
    return None


def overlay_tex(pages: dict[int, list[str]], sizes: dict[int, tuple[float, float]], grid: bool = False) -> str:
    """One LaTeX page per page that gets text: TikZ nodes placed in points
    from the top-left corner, in Latin Modern."""
    body = []
    for n, (p, nodes) in enumerate(sorted(pages.items())):
        w, hgt = sizes[p]
        body.append(("" if n == 0 else "\\newpage\n")
                    + f"\\pdfpagewidth={w}bp \\pdfpageheight={hgt}bp \\paperwidth={w}bp \\paperheight={hgt}bp\n"
                    + "\\noindent\\begin{tikzpicture}[remember picture, overlay, x=1bp, y=-1bp,\n"
                    + "  shift={(current page.north west)}]\n" + "\n".join(nodes) + "\n\\end{tikzpicture}")
    return ("\\documentclass{article}\n\\usepackage[margin=0pt]{geometry}\n\\usepackage[T1]{fontenc}\n"
            "\\usepackage[utf8]{inputenc}\n\\usepackage{lmodern}\n\\usepackage{tikz}\n\\pagestyle{empty}\n"
            "\\begin{document}\n" + "\n".join(body) + "\n\\end{document}\n")


def render_overlay(tex: str, h, tmp: Path) -> Path:
    pdflatex = h.require("pdflatex")
    (tmp / "overlay.tex").write_text(tex, encoding="utf-8")
    for _ in range(2):  # remember picture needs two runs
        h.run([pdflatex, "-interaction=nonstopmode", "-halt-on-error", f"-output-directory={tmp}",
               str(tmp / "overlay.tex")], "pdflatex")
    return tmp / "overlay.pdf"


def page_sizes(pdf: Path, pages: list[int]) -> dict[int, tuple[float, float]]:
    out = {}
    p = subprocess.run(["pdfinfo", "-f", str(min(pages)), "-l", str(max(pages)), str(pdf)],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace")
    for m in re.finditer(r"Page\s+(\d+) size:\s*([\d.]+) x ([\d.]+)", p.stdout):
        out[int(m.group(1))] = (float(m.group(2)), float(m.group(3)))
    for n in pages:
        out.setdefault(n, page_points(pdf))
    return out


def cmd_fields(a, ui, h, res):
    h.require("qpdf")
    try:
        fields = form_fields(form_json(a.input[0], h))
    except Failure:  # a form that was flattened can keep a broken /AcroForm
        fields = []
    if not fields:
        raise Failure(ui["no_fields"].format(x=a.input[0].name))
    shown = [{k: v for k, v in f.items() if k not in ("objects", "widgets", "states")} for f in fields]
    res["fields"] = shown
    lines = [ui["fields"].format(n=len(shown), x=a.input[0].name)]
    for f in shown:
        extra = f" [{', '.join(f['options'])}]" if f.get("options") else ""
        lines.append(f"  {f['name']}: {f['kind']}{extra}{' *' if f.get('required') else ''}"
                     + (f" = {f['value']}" if f.get("value") else ""))
    return "\n".join(lines)


def cmd_words(a, ui, h, res):
    h.require("pdftotext")
    w, hgt, lines = page_words(a.input[0], a.page)
    res.update(page=a.page, width=round(w, 1), height=round(hgt, 1),
               lines=[{"text": l["text"], "x": round(l["words"][0][1], 1), "y": round(min(x[2] for x in l["words"]), 1),
                       "x2": round(l["words"][-1][3], 1), "y2": round(max(x[4] for x in l["words"]), 1)}
                      for l in lines])
    return "\n".join(f"  ({l['x']:.0f}, {l['y']:.0f})–({l['x2']:.0f}, {l['y2']:.0f})  {l['text']}"
                     for l in res["lines"]) or "  (no text layer: use pdf.py grid)"


def cmd_grid(a, ui, h, res):
    h.require("pdftoppm")
    sizes = page_sizes(a.input[0], [a.page])
    w, hgt = sizes[a.page]
    step = 50
    nodes = []
    for x in range(0, int(w) + 1, step):
        major = x % 100 == 0
        nodes.append(rf"\draw[{'red!70' if major else 'red!35'}, line width={'0.5' if major else '0.25'}pt] ({x},0) -- ({x},{hgt:.1f});")
        if major:
            nodes.append(rf"\node[red!80!black, font=\scriptsize\sffamily, anchor=north west, inner sep=1pt] at ({x},0) {{{x}}};")
    for y in range(0, int(hgt) + 1, step):
        major = y % 100 == 0
        nodes.append(rf"\draw[{'blue!70' if major else 'blue!35'}, line width={'0.5' if major else '0.25'}pt] (0,{y}) -- ({w:.1f},{y});")
        if major:
            nodes.append(rf"\node[blue!80!black, font=\scriptsize\sffamily, anchor=south west, inner sep=1pt] at (0,{y}) {{{y}}};")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        layer = render_overlay(overlay_tex({a.page: nodes}, sizes), h, tmp)
        page = tmp / "page.pdf"
        h.run(["qpdf", str(a.input[0]), "--pages", str(a.input[0]), str(a.page), "--", str(page)], "qpdf")
        h.run(["qpdf", str(page), "--overlay", str(layer), "--", str(tmp / "grid.pdf")], "qpdf")
        out = Path(a.output) if a.output else a.input[0].with_name(f"{a.input[0].stem}-grid-{a.page}.png")
        h.run(["pdftoppm", "-png", "-r", str(a.dpi), "-singlefile", str(tmp / "grid.pdf"), str(out.with_suffix(""))], "pdftoppm")
    res.update(png=str(out), page=a.page, width=round(w, 1), height=round(hgt, 1))
    return ui["grid"].format(p=a.page, png=out, w=w, h=hgt)


def set_fields(pdf: Path, values: dict, h, ui, tmp: Path) -> tuple[Path, int]:
    """Writes the values into the form's own fields (qpdf JSON update)."""
    data = form_json(pdf, h)
    objs = data["qpdf"][1]
    fields = {f["name"]: f for f in form_fields(data)}
    if not fields:
        raise Failure(ui["no_fields"].format(x=pdf.name))
    update: dict = {}

    def obj(ref: str) -> dict:
        key = "obj:" + ref
        if key not in update:
            update[key] = json.loads(json.dumps(objs[key]))
        return update[key]["value"]

    for name, value in values.items():
        f = fields.get(name)
        if f is None:
            raise Failure(ui["unknown_field"].format(x=name, names=", ".join(fields)), 2)
        if f["kind"] == "text":
            for ref in f["objects"]:
                obj(ref)["/V"] = "u:" + str(value)
        elif f["kind"] == "choice":
            if f.get("options") and str(value) not in f["options"]:
                raise Failure(ui["bad_option"].format(v=value, x=name, options=", ".join(f["options"])), 2)
            for ref in f["objects"]:
                obj(ref)["/V"] = "u:" + str(value)
        elif f["kind"] == "checkbox":
            on = f["states"][0] if f["states"] else "/Yes"
            state = on if value in (True, "true", "yes", "Yes", "on", "1", 1, "X", "x") else "/Off"
            for ref in f["objects"]:
                obj(ref)["/V"] = state
            for ref in f["widgets"]:
                obj(ref)["/AS"] = state
        elif f["kind"] == "radio":
            chosen = next((s for s in f["states"] if pdf_name(s) == str(value)), None)
            if chosen is None:
                raise Failure(ui["bad_option"].format(v=value, x=name, options=", ".join(f["options"])), 2)
            for ref in f["objects"]:
                obj(ref)["/V"] = chosen
            for ref in f["widgets"]:
                states = obj(ref).get("/AP", {}).get("/N", {})
                obj(ref)["/AS"] = chosen if chosen in states else "/Off"
    # Boxes ticked whose "on" look is empty (hyperref draws none): the mark is
    # drawn on top later, so every viewer and the flattened copy show it.
    marks = []
    for name, value in values.items():
        f = fields[name]
        if f["kind"] not in ("checkbox", "radio"):
            continue
        for ref in f["widgets"]:
            w = obj(ref) if "obj:" + ref in update else objs["obj:" + ref]["value"]
            state = w.get("/AS", "/Off")
            look = w.get("/AP", {}).get("/N", {}).get(state)
            if state != "/Off" and (look is None or look == {}) and "/Rect" in w:
                marks.append((page_of(data, ref) or f.get("page") or 1, w["/Rect"]))
    # Ask viewers (and qpdf below) to draw the new values
    root = data["qpdf"][1].get("trailer", {}).get("value", {}).get("/Root")
    if root and "obj:" + root in objs:
        form = objs["obj:" + root]["value"].get("/AcroForm")
        if isinstance(form, str):
            obj(form)["/NeedAppearances"] = True
            form_dict = obj(form)
        elif isinstance(form, dict):
            obj(root)["/AcroForm"]["/NeedAppearances"] = True
            form_dict = obj(root)["/AcroForm"]
        else:
            form_dict = {}
        # qpdf draws accented text only with a standard encoding: the base 14
        # fonts of the form get WinAnsi (é, ñ, ü...), as Acrobat itself does
        fonts = form_dict.get("/DR", {}).get("/Font", {}) if isinstance(form_dict.get("/DR"), dict) else {}
        for ref in fonts.values():
            if isinstance(ref, str) and "obj:" + ref in objs:
                font = objs["obj:" + ref]["value"]
                if font.get("/BaseFont", "").startswith(("/Helvetica", "/Times", "/Courier")) \
                        and not (isinstance(font.get("/Encoding"), str) and font["/Encoding"].startswith("/")):
                    obj(ref)["/Encoding"] = "/WinAnsiEncoding"
    upd = tmp / "fields.json"
    upd.write_text(json.dumps({"qpdf": [data["qpdf"][0], update]}), encoding="utf-8")
    out = tmp / "fields.pdf"
    h.run(["qpdf", str(pdf), f"--update-from-json={upd}", "--generate-appearances", "--", str(out)],
          "qpdf", ok=(0, 3))
    return out, len(values), marks


def page_of(data: dict, ref: str) -> int | None:
    for n, page in enumerate(data.get("pages", []), 1):
        if ref in page.get("annotations", []) or any(a.get("object") == ref for a in page.get("annotations", [])
                                                      if isinstance(a, dict)):
            return n
    return None


def cmd_fill(a, ui, h, res):
    h.require("qpdf")
    try:
        values = json.loads(Path(a.values).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Failure(f"{a.values}: {e}", 2)
    if not isinstance(values, dict):
        raise Failure(ui["bad_values"].format(x=a.values), 2)
    if "fields" not in values and "text" not in values:
        values = {"fields": values}
    pdf = a.input[0]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        n_fields, marks = 0, []
        if values.get("fields"):
            pdf, n_fields, marks = set_fields(pdf, values["fields"], h, ui, tmp)
        texts = values.get("text", [])
        pages: dict[int, list[str]] = {}
        if marks:
            sizes = page_sizes(a.input[0], sorted({p for p, _ in marks}))
            for p, (x1, y1, x2, y2) in marks:   # PDF rectangles count from the bottom
                hgt = sizes[p][1]
                side = min(x2 - x1, y2 - y1)
                cx, cy = (x1 + x2) / 2, hgt - (y1 + y2) / 2
                pages.setdefault(p, []).append(
                    rf"\draw[line width={side * 0.12:.2f}bp, line cap=round, line join=round] "
                    rf"({cx - side * 0.28:.1f},{cy:.1f}) -- ({cx - side * 0.06:.1f},{cy + side * 0.24:.1f}) -- "
                    rf"({cx + side * 0.3:.1f},{cy - side * 0.28:.1f});")
        if texts or marks:
            h.require("pdftotext")
            words: dict[int, list[dict]] = {}
            for t in texts:
                p = int(t.get("page", 1))
                size = float(t.get("size", 10))
                value = escape(str(t.get("value", "")))
                dx, dy = float(t.get("dx", 0)), float(t.get("dy", 0))
                if "after" in t or "below" in t:
                    if p not in words:
                        words[p] = page_words(a.input[0], p)[2]
                    label = t.get("after") or t.get("below")
                    box = find_label(words[p], label)
                    if box is None:
                        raise Failure(ui["label_missing"].format(x=label, p=p), 2)
                    x1, y1, x2, y2 = box
                    if "after" in t:   # on the label's baseline, a little to its right
                        x, y, anchor = x2 + 4, y2 - 0.22 * (y2 - y1), "base west"
                    else:              # under the label, aligned with its start
                        x, y, anchor = x1, y2 + size * 1.25, "base west"
                else:
                    x, y, anchor = float(t["x"]), float(t["y"]), t.get("anchor", "base west")
                pages.setdefault(p, []).append(
                    rf"\node[anchor={anchor}, inner sep=0pt, font=\fontsize{{{size}}}{{{size * 1.2:.1f}}}\selectfont] "
                    rf"at ({x + dx:.1f},{y + dy:.1f}) {{{value}}};")
        if pages:
            layer = render_overlay(overlay_tex(pages, page_sizes(a.input[0], list(pages))), h, tmp)
            order = sorted(pages)
            stamped = tmp / "text.pdf"
            h.run(["qpdf", str(pdf), "--overlay", str(layer), f"--to={','.join(map(str, order))}",
                   f"--from=1-{len(order)}", "--", str(stamped)], "qpdf", ok=(0, 3))
            pdf = stamped
        final = Path(a.output)
        if a.flatten:
            h.run(["qpdf", str(pdf), "--generate-appearances", "--flatten-annotations=all", "--", str(final)],
                  "qpdf", ok=(0, 3))
        else:
            shutil.copyfile(pdf, final)
    res.update(pdf=str(final), fields=n_fields, texts=len(texts))
    return ui["fill"].format(pdf=final, f=n_fields, t=len(texts), flat=", flattened" if a.flatten else "")

COMMANDS = {"info": cmd_info, "merge": cmd_merge, "extract": cmd_extract, "split": cmd_split,
            "rotate": cmd_rotate, "compress": cmd_compress, "protect": cmd_protect,
            "unprotect": cmd_unprotect, "stamp": cmd_stamp, "pdfa": cmd_pdfa,
            "fields": cmd_fields, "words": cmd_words, "grid": cmd_grid, "fill": cmd_fill}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="meowTeX · PDF operations")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-o", "--output")
    common.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="command", required=True)

    s = sub.add_parser("info", parents=[common]); s.add_argument("input", nargs=1)
    s = sub.add_parser("merge", parents=[common]); s.add_argument("input", nargs="+")
    s = sub.add_parser("extract", parents=[common])
    s.add_argument("input", nargs=1); s.add_argument("pages")
    s = sub.add_parser("split", parents=[common])
    s.add_argument("input", nargs=1); s.add_argument("--every", type=int, default=1)
    s = sub.add_parser("rotate", parents=[common])
    s.add_argument("input", nargs=1); s.add_argument("degrees", type=int)
    s.add_argument("--pages")
    s = sub.add_parser("compress", parents=[common])
    s.add_argument("input", nargs=1)
    s.add_argument("--quality", choices=sorted(QUALITY), default="ebook")
    s.add_argument("--web", action="store_true")
    s = sub.add_parser("protect", parents=[common])
    s.add_argument("input", nargs=1); s.add_argument("--password")
    s.add_argument("--owner-password")
    s.add_argument("--no-print", action="store_true")
    s.add_argument("--no-copy", action="store_true")
    s.add_argument("--no-modify", action="store_true")
    s = sub.add_parser("unprotect", parents=[common])
    s.add_argument("input", nargs=1); s.add_argument("--password")
    s = sub.add_parser("stamp", parents=[common])
    s.add_argument("input", nargs=1); s.add_argument("--text", required=True)
    s.add_argument("--color", default="gray")
    s.add_argument("--opacity", type=float, default=0.15)
    s.add_argument("--angle", type=float)
    s.add_argument("--below", action="store_true")
    s = sub.add_parser("pdfa", parents=[common])
    s.add_argument("input", nargs=1)
    s.add_argument("--level", choices=["1b", "2b", "3b"], default="2b")
    s = sub.add_parser("fields", parents=[common]); s.add_argument("input", nargs=1)
    s = sub.add_parser("words", parents=[common]); s.add_argument("input", nargs=1)
    s.add_argument("--page", type=int, default=1)
    s = sub.add_parser("grid", parents=[common]); s.add_argument("input", nargs=1)
    s.add_argument("--page", type=int, default=1); s.add_argument("--dpi", type=int, default=100)
    s = sub.add_parser("fill", parents=[common])
    s.add_argument("input", nargs=1); s.add_argument("values")
    s.add_argument("--flatten", action="store_true")

    a = ap.parse_args(argv)
    ui = UI
    h = Tools(ui)
    res: dict = {"ok": False, "command": a.command}
    try:
        a.input = [Path(e).resolve() for e in a.input]
        for e in a.input:
            if not e.is_file():
                raise Failure(ui["not_found"].format(x=e), 2)
            if a.command not in ("info", "unprotect") and encrypted(e):
                raise Failure(ui["encrypted"].format(x=e.name), 2)
        a.output_dir = None
        if a.command == "split":
            a.output_dir = Path(a.output).resolve() if a.output else None
        elif a.command not in ("info", "fields", "words", "grid"):
            first = a.input[0]
            suffix = {"merge": "merged", "extract": "excerpt", "rotate": "rotated",
                      "compress": "compressed", "protect": "protected",
                      "unprotect": "no-password", "stamp": "stamped", "pdfa": "pdfa",
                      "fill": "filled"}[a.command]
            a.output = Path(a.output).resolve() if a.output else first.with_name(f"{first.stem}-{suffix}.pdf")
            if a.output in a.input:
                raise Failure(ui["same_file"], 2)
            a.output.parent.mkdir(parents=True, exist_ok=True)
        msg = COMMANDS[a.command](a, ui, h, res)
        res["ok"] = True
        if a.command not in ("info", "fields", "words"):  # their message repeats the fields above
            res["message"] = msg
        code = 0
    except Failure as f:
        res["message"] = str(f)
        msg, code = str(f), f.code
    if a.json:
        print(json.dumps(res, ensure_ascii=False))
    else:
        print(msg, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())
