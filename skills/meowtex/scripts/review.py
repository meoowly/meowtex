#!/usr/bin/env python3
"""meowTeX · reviews a LaTeX document before (or after) compiling it.

  scripts/review.py main.tex                  # problems + statistics
  scripts/review.py main.tex --json           # machine-readable report
  scripts/review.py main.tex --statistics   # statistics only
  scripts/review.py main.tex --strict       # warnings also fail (exit 1)

Follows \\input and \\include. Three severities:

  error   the document will not compile or will print something wrong
          (unescaped % _ & # ^, undefined \\ref, \\cite without a .bib entry,
          duplicate labels or keys, packages that are not installed)
  warning it compiles, but it is a typographic or structural mistake
          (no ~ before \\ref/\\cite, straight quotes, \\\\ between paragraphs,
          $$...$$, eqnarray, \\bf and friends, \\label before \\caption,
          floats without caption, .bib entries missing fields, obsolete packages)
  note    worth a look (unused labels, uncited entries, repeated words,
          TODO/FIXME left in the text, very long sentences)

Statistics: words (body text, without commands or maths), words per section,
sentences, paragraphs, reading time, readability (Spanish: Fernández Huerta;
English: Flesch), floats, equations, footnotes and citations.

A line ending in "% review: ignore" is not checked.

--final checks a version that is about to be submitted or sent: it compiles
the document (cached when nothing changed) and makes errors of what must
not leave the authors: "??" or "[?]" in the PDF, TODO/FIXME, unresolved
transcription marks, draft settings (watermark=DRAFT, draft, \\todo), page
or word limits (--pages N, --words N), and, with --anonymous, names,
e-mails, \\thanks and acknowledgements. It also warns about acronyms used
before they are spelt out and figures or tables the text never mentions.

Exit status: 0 = no errors, 1 = errors (or warnings with --strict),
2 = the file could not be read.
"""
from __future__ import annotations

import argparse
import bisect
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------
M = {
    "percent": "“{x}%” starts a comment: the rest of the line is lost. Write {x}\\%.",
    "ampersand": "“&” outside a table or alignment. Write \\& for the symbol.",
    "underscore": "“_” in running text (only valid in maths). Write \\_ or wrap the expression in \\( \\).",
    "caret": "“^” in running text (only valid in maths). Use \\textsuperscript{} or \\( \\).",
    "hash": "“#” in running text. Write \\#.",
    "undefined_ref": "\\ref{{{x}}} points to a label that does not exist.",
    "duplicate_label": "Label “{x}” is defined more than once (also in {other}).",
    "citation_without_entry": "\\cite{{{x}}}: there is no entry “{x}” in {bib}.",
    "citation_without_bib": "There are citations but no .bib file (\\addbibresource or \\bibliography).",
    "bib_not_found": "Bibliography file “{x}” not found.",
    "duplicate_key": "Key “{x}” appears twice in {bib}.",
    "missing_package": "Package “{x}” is not installed. {tip}",
    "missing_class": "Class “{x}” is not installed. {tip}",
    "tilde": "Missing “~” before \\{cmd}: “{x}~\\{cmd}” keeps the number from starting a line alone.",
    "quotes": "Straight quotes \"…\". Use ``…'' or \\enquote{{…}} (csquotes package).",
    "backslash_paragraph": "“\\\\” used to separate paragraphs. Leave a blank line instead (set \\parskip for spacing).",
    "double_dollars": "$$…$$ is plain-TeX syntax (wrong spacing). Use \\[…\\] or equation.",
    "eqnarray": "eqnarray spaces “=” badly. Use align (amsmath).",
    "old_font": "\\{x} is obsolete. Use \\{new}{{…}}.",
    "label_before_caption": "In this float \\label comes before \\caption: \\ref will print the section number. Move \\label after it.",
    "float_without_caption": "{x} without \\caption: it will have no number and cannot be referenced.",
    "float_without_label": "{x} without \\label: it cannot be cited with \\ref.",
    "bib_field": "Entry “{x}” (@{type}) has no {fields}.",
    "obsolete_package": "Package “{x}” is obsolete: use {new}.",
    "space_before_footnote": "Space before \\footnote: the marker will be detached from the word. Remove the space.",
    "unused_label": "Label “{x}” is never referenced.",
    "uncited_entry": "Entry “{x}” in {bib} is never cited (it will not be listed).",
    "repeated_word": "Repeated word: “{x} {x}”.",
    "pending": "A “{x}” is left in the document.",
    "transcription_mark": "Unresolved \\{x}: check it against the original before the final version.",
    "long_sentence": "Sentence of {n} words: consider splitting it.",
    "missing_file": "\\input{{{x}}}: file not found.",
    "exam_points_twice": "\\{x} has points and so do its parts: both are added to the total. Give the points to the parts only.",
    "frame_not_fragile": "Frame with code ({x}) without [fragile]: it will not compile. Write \\begin{{frame}}[fragile].",
    "exam_no_correct": "{x} without \\CorrectChoice: the answer key will not show the answer.",
    # --final (before the document leaves the authors)
    "final_build": "The document does not compile: fix it before the final check.",
    "final_undefined": "The PDF prints “??” or “[?]”: {x}.",
    "venue_standin": "The PDF uses meowTeX's stand-in for the conference style: put the official style file next to main.tex (see the template's header).",
    "final_pages": "{n} pages: the limit is {max}.",
    "final_words": "{n} words: the limit is {max}.",
    "acronym_undefined": "“{x}” is used but never spelt out; write the full form first: “Full Name ({x})”.",
    "acronym_late": "“{x}” is used before it is spelt out (line {line}).",
    "float_unmentioned": "{x} “{label}” is never mentioned in the text (\\ref).",
    "draft_left": "Draft setting left in the final version: {x}.",
    "anonymous": "Not anonymous: {x}.",
}

UI = {"title": "Review of {doc}", "errors": "errors", "warnings": "warnings", "notes": "notes",
     "no_problems": "No problems found.", "error": "error", "warning": "warning", "note": "note",
     "statistics": "Statistics", "words": "Words", "sentences": "Sentences",
     "media": "Average words per sentence", "paragraphs": "Paragraphs", "reading": "Reading time",
     "min": "min", "readability": "Readability", "figures": "Figures", "tables": "Tables",
     "equations": "Numbered equations", "footnotes": "Footnotes", "citations": "Works cited",
     "entries": "Entries in the .bib", "sections": "Words per section",
     "easy": ["very difficult", "difficult", "fairly difficult", "standard", "fairly easy", "easy", "very easy"],
     "more": "and {n} more of the same kind", "install": "Install it with: tlmgr install {p} (or your system's texlive-* package).",
     "summary": "{e} errors, {a} warnings, {n} notes",
     "ready": "Final check passed: ready to send.", "not_ready": "Final check: not ready (fix the errors)."}

# ---------------------------------------------------------------------------
# Tokenizer: marks which characters are running text
# ---------------------------------------------------------------------------
VERBATIM = {"verbatim", "verbatim*", "Verbatim", "lstlisting", "minted", "code", "codetext",
            "terminal", "output", "comment", "filecontents", "filecontents*", "alltt"}
# Environments whose content is not prose (drawing code, key=value lists)
CODE = {"tikzpicture", "axis", "pgfpicture", "forest", "circuitikz", "scope"}
MATH = {"equation", "equation*", "align", "align*", "gather", "gather*", "multline", "multline*",
         "flalign", "flalign*", "alignat", "alignat*", "eqnarray", "eqnarray*", "math", "displaymath",
         "dmath", "dmath*", "subequations"}
ALIGN = re.compile(r"tab|array|align|matrix|cases|split|gather|eqnarray|tblr|cuadro")
# Commands whose arguments are not prose (paths, keys, URLs, definitions)
NO_TEXT = {"label", "ref", "eqref", "pageref", "autoref", "cref", "Cref", "nameref", "url", "href",
             "path", "nolinkurl", "includegraphics", "input", "include", "includeonly", "bibliography",
             "addbibresource", "bibliographystyle", "usepackage", "RequirePackage", "documentclass",
             "begin", "end", "newcommand", "renewcommand", "providecommand", "newenvironment",
             "renewenvironment", "NewDocumentCommand", "RenewDocumentCommand", "DeclareMathOperator",
             "def", "edef", "gdef", "let", "definecolor", "colorlet", "hypersetup", "setlength",
             "addtolength", "setcounter", "addtocounter", "usetikzlibrary", "tikzset", "pgfplotsset",
             "sisetup", "lstset", "lstinputlisting", "codefile", "inlinecode", "verb", "lstinline",
             "graphicspath", "pagestyle", "thispagestyle", "pagenumbering", "num", "si", "SI", "qty",
             "unit", "ang", "color", "textcolor", "pagecolor", "geometry", "newgeometry", "bibitem",
             "fontspec", "setmainfont", "setsansfont", "setmonofont", "newfontfamily", "selectlanguage",
             "foreignlanguage", "hyphenation", "nocite", "mtxdefinepseudocode", "contact"}


@dataclass
class Problem:
    type: str      # error | warning | note
    code: str
    file: str
    line: int | None
    message: str


@dataclass
class SourceFile:
    fpath: Path
    text: str
    mask: list[str] = field(default_factory=list)  # per char: t (text) m (math) c (comment) v (verbatim) a (argument/code)
    body_start: int = 0
    nl: list[int] = field(default_factory=list)

    def line(self, pos: int) -> int:
        return bisect.bisect_right(self.nl, pos) + 1


def _brace(text: str, i: int) -> int:
    """Index after the balanced group starting at texto[i] ('{' or '[')."""
    opens = text[i]
    closes = "}" if opens == "{" else "]"
    prof = 0
    j = i
    while j < len(text):
        c = text[j]
        if c == "\\":
            j += 2
            continue
        if c == opens:
            prof += 1
        elif c == closes:
            prof -= 1
            if prof == 0:
                return j + 1
        j += 1
    return len(text)


def parse(f: SourceFile, problems: list[Problem]) -> None:
    t = f.text
    n = len(t)
    m = ["t"] * n
    stack: list[str] = []
    math = None  # None, "$", "$$", "\\(", "\\["
    i = 0
    rel = str(f.fpath)

    def put(a: int, b: int, k: str):
        for x in range(a, min(b, n)):
            if t[x] != "\n":
                m[x] = k

    def prob(type, cod, pos, **kw):
        problems.append(Problem(type, cod, rel, f.line(pos), M[cod].format(**kw)))

    while i < n:
        c = t[i]
        if c == "%":
            fin = t.find("\n", i)
            fin = n if fin < 0 else fin
            put(i, fin, "c")
            if i > 0 and math is None and i >= f.body_start \
                    and not any(e in CODE for e in stack):
                # "50%", "50 %" (the norm in Spanish or French) and any % that
                # hides the brace closing a group opened on the same line.
                k = i
                while k > 0 and t[k - 1] in " \t":
                    k -= 1
                start = t.rfind("\n", 0, i) + 1
                before = re.sub(r"\\.", "", t[start:i])
                after = re.sub(r"\\.", "", t[i + 1:fin])
                hidden = (before.count("{") > before.count("}")
                          and after.count("}") > after.count("{"))
                if k > 0 and t[k - 1].isdigit() and (k == i or hidden or re.match(
                        r"\s+[^\W\d]", t[i + 1:fin])):
                    j = k - 1
                    while j > 0 and (t[j - 1].isdigit() or t[j - 1] in ".,"):
                        j -= 1
                    prob("error", "percent", i, x=t[j:k])
                elif hidden:
                    prob("error", "percent", i, x=t[max(start, k - 12):k].strip())
            i = fin
            continue
        if c == "\\":
            if t.startswith("\\begin{", i):
                fin = t.find("}", i)
                name = t[i + 7:fin]
                if name in VERBATIM:
                    closing = t.find("\\end{" + name + "}", fin)
                    closing = n if closing < 0 else closing
                    put(i, closing + len(name) + 6, "v")  # \end{name} included
                    i = closing + len(name) + 6
                    continue
                if name in ("eqnarray", "eqnarray*"):
                    prob("warning", "eqnarray", i)
                stack.append(name)
                put(i, fin + 1, "a")
                i = fin + 1
                # optional/mandatory arguments of the environment are not prose
                while i < n and t[i] in "[{":
                    j = _brace(t, i)
                    put(i, j, "a")
                    i = j
                continue
            if t.startswith("\\end{", i):
                fin = t.find("}", i)
                name = t[i + 5:fin]
                if name in stack:
                    while stack and stack.pop() != name:
                        pass
                put(i, fin + 1, "a")
                i = fin + 1
                continue
            sig = t[i + 1] if i + 1 < n else ""
            if sig in "([" and math is None:
                math = "\\" + sig
                put(i, i + 2, "m")
                i += 2
                continue
            if sig in ")]" and math == "\\" + {")": "(", "]": "["}[sig]:
                math = None
                put(i, i + 2, "m")
                i += 2
                continue
            mt = re.match(r"\\([A-Za-z@]+)\*?", t[i:])
            if mt:
                name = mt.group(1)
                j = i + mt.end()
                if name in ("verb", "lstinline", "inlinecode") and j < n:
                    delim = t[j]
                    if delim == "{":
                        fin = _brace(t, j)
                    else:
                        fin = t.find(delim, j + 1) + 1 or n
                    put(i, fin, "v")
                    i = fin
                    continue
                put(i, j, "a")
                if name in NO_TEXT or "cite" in name.lower() or name.endswith("ref"):
                    while j < n and t[j] in " \t" and j + 1 < n and t[j + 1] in "[{":
                        j += 1
                    while j < n and t[j] in "[{":
                        k = _brace(t, j)
                        put(j, k, "a")
                        j = k
                i = j
                continue
            # escaped character: \% \& \_ \\ ...
            put(i, i + 2, "a")
            i += 2
            continue
        if c == "$":
            double = t.startswith("$$", i)
            if math is None:
                math = "$$" if double else "$"
                if double and i >= f.body_start:
                    prob("warning", "double_dollars", i)
            elif math == ("$$" if double else "$"):
                math = None
            put(i, i + (2 if double else 1), "m")
            i += 2 if double else 1
            continue
        in_math = math is not None or any(e in MATH for e in stack)
        in_code = any(e in CODE for e in stack)
        if in_math:
            m[i] = "m"
        elif in_code:
            m[i] = "a"
        elif i >= f.body_start:
            if c == "&" and not any(ALIGN.search(e) for e in stack):
                prob("error", "ampersand", i)
            elif c == "_":
                prob("error", "underscore", i)
            elif c == "^":
                prob("error", "caret", i)
            elif c == "#":
                prob("error", "hash", i)
        i += 1
    f.mask = m


def visible_text(f: SourceFile, cuts: bool = False) -> str:
    """Body text with maths, comments, verbatim and command arguments blanked.
    With cortes=True, headings, list items, line breaks and environment
    boundaries become blank lines, so they also end sentences."""
    v = [ch if (k == "t" or ch == "\n") else " " for ch, k in zip(f.text, f.mask)]
    if cuts:
        for mt in CUT.finditer(f.text):
            if f.mask[mt.start()] == "a":
                v[mt.start()] = "\n"
                if mt.start() + 1 < len(v):
                    v[mt.start() + 1] = "\n"
    return "".join(v)


CUT = re.compile(r"\\(?:part|chapter|section|subsection|subsubsection|paragraph|item|caption|"
                   r"begin|end|title|maketitle|cv[A-Za-z]*|block|question|part|choice)\b|\\\\")


# ---------------------------------------------------------------------------
# Reading the document tree
# ---------------------------------------------------------------------------
def load(fpath: Path, problems: list[Problem], seen: set) -> list[SourceFile]:
    fpath = fpath.resolve()
    if fpath in seen:
        return []
    seen.add(fpath)
    text = fpath.read_text(encoding="utf-8", errors="replace")
    f = SourceFile(fpath, text)
    f.nl = [k for k, ch in enumerate(text) if ch == "\n"]
    start = text.find("\\begin{document}")
    f.body_start = start if start >= 0 else 0
    sources = [f]
    uncommented = re.sub(r"(?<!\\)%.*", "", text)
    for mt in re.finditer(r"\\(?:input|include|subfile)\{([^}]+)\}", uncommented):
        name = mt.group(1).strip()
        cand = (fpath.parent / name)
        if cand.suffix != ".tex":
            cand = cand.with_name(cand.name + ".tex") if not cand.exists() else cand
        if cand.exists() and cand.is_file():
            sources += load(cand, problems, seen)
        else:
            line = uncommented.count("\n", 0, mt.start()) + 1
            problems.append(Problem("error", "missing_file", str(fpath), line,
                                      M["missing_file"].format(x=name)))
    return sources


def read_bib(fpath: Path) -> tuple[dict, list[str]]:
    """{key: (type, {field: value}, line)} and duplicate keys."""
    text = fpath.read_text(encoding="utf-8", errors="replace")
    entries: dict = {}
    duplicates = []
    for mt in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", text):
        type = mt.group(1).lower()
        if type in ("comment", "preamble", "string"):
            continue
        key = mt.group(2)
        opens = text.find("{", mt.start())
        fin = _brace(text, opens)
        body = text[opens + 1:fin - 1]
        fields = {c.lower() for c in re.findall(r"(?:^|,)\s*([A-Za-z-]+)\s*=", body)}
        line = text.count("\n", 0, mt.start()) + 1
        if key in entries:
            duplicates.append(key)
        entries[key] = (type, fields, line)
    return entries, duplicates


# Required fields (alternatives separated by |), biblatex and BibTeX names
REQUIRED = {
    "article": ["author", "title", "journaltitle|journal", "date|year"],
    "book": ["author|editor", "title", "date|year"],
    "inbook": ["author", "title", "booktitle", "date|year"],
    "incollection": ["author", "title", "booktitle", "date|year"],
    "inproceedings": ["author", "title", "booktitle", "date|year"],
    "conference": ["author", "title", "booktitle", "date|year"],
    "thesis": ["author", "title", "institution|school", "date|year"],
    "phdthesis": ["author", "title", "school|institution", "date|year"],
    "mastersthesis": ["author", "title", "school|institution", "date|year"],
    "report": ["author", "title", "institution", "date|year"],
    "techreport": ["author", "title", "institution", "date|year"],
    "online": ["title", "url|doi"],
    "misc": ["title"],
}
OBSOLETE = {"subfigure": "subcaption", "subfig": "subcaption", "epsfig": "graphicx",
             "times": "newtxtext/newtxmath", "mathptm": "newtxmath", "palatino": "newpxtext",
             "a4wide": "geometry", "fullpage": "geometry", "doublespace": "setspace",
             "scrpage2": "scrlayer-scrpage", "caption2": "caption", "isolatin1": "inputenc",
             "t1enc": "fontenc", "psfig": "graphicx", "glossary": "glossaries", "algorithmic": "algpseudocode"}
OLD_FONTS = {"bf": "textbf", "it": "textit", "rm": "textrm", "sc": "textsc", "tt": "texttt",
                  "sl": "textsl", "sf": "textsf"}
CITATION = re.compile(r"\\(?:[A-Za-z]*cite[A-Za-z]*|nocite)\*?(?:\s*\[[^\]]*\]){0,2}\s*\{([^}]*)\}")
REF = re.compile(r"\\(ref|eqref|pageref|autoref|cref|Cref|nameref|vref)\*?\{([^}]*)\}")


def installed(name: str, ext: str, dirs: list[Path]) -> bool | None:
    for d in dirs:
        if (d / f"{name}.{ext}").exists():
            return True
    if (ROOT / "tex" / f"{name}.{ext}").exists():
        return True
    if not shutil.which("kpsewhich"):
        return None
    r = subprocess.run(["kpsewhich", f"{name}.{ext}"], capture_output=True, text=True)
    return bool(r.stdout.strip())


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------
WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")  # words with letters (numbers not counted)


def syllables(word: str) -> int:
    return max(1, len(re.findall(r"[aeiouyáéíóúüàèìòùâêîôûãõ]+", word.lower())))


def readability(lang: str, words: list[str], sentences: int) -> float | None:
    if not words or not sentences:
        return None
    s = sum(syllables(p) for p in words if not p[0].isdigit())
    if lang.startswith("es"):   # Fernández Huerta
        return 206.84 - 0.60 * (100 * s / len(words)) - 1.02 * (100 * sentences / len(words))
    if lang.startswith("en"):   # Flesch reading ease
        return 206.835 - 1.015 * (len(words) / sentences) - 84.6 * (s / len(words))
    if lang.startswith("pt"):   # Flesch adapted by Martins et al.
        return 248.835 - 1.015 * (len(words) / sentences) - 84.6 * (s / len(words))
    return None


def level(value: float) -> int:
    for k, lim in enumerate((30, 50, 60, 70, 80, 90)):
        if value < lim:
            return k
    return 6


def document_language(text: str) -> str:
    mt = re.search(r"language\s*=\s*([a-z-]+)", text) or \
        re.search(r"\\usepackage\[([^\]]*)\]\{babel\}", text)
    if not mt:
        return "en"
    v = mt.group(1).split(",")[-1].strip()
    return {"spanish": "es", "english": "en", "american": "en", "british": "en",
            "portuguese": "pt", "brazilian": "pt"}.get(v, v[:2])


# ---------------------------------------------------------------------------
# Review
# ---------------------------------------------------------------------------
def without_ignored(problems: list[Problem], sources: list[SourceFile]) -> list[Problem]:
    """Drops problems on lines marked "% review: ignore"."""
    ignore = set()
    for f in sources:
        for k, line in enumerate(f.text.split("\n"), 1):
            if re.search(r"%.*\breview:\s*ignore", line):
                ignore.add((str(f.fpath), k))
    return [p for p in problems if (p.file, p.line) not in ignore]


EXAM_ITEM = re.compile(r"\\(?:bonus)?(titledquestion|question|part|subpart|subsubpart)(?![A-Za-z@])"
                       r"(?:\s*\{[^{}]*\})?\s*(\[[^\]]*\])?")
EXAM_LEVEL = {"titledquestion": 0, "question": 0, "part": 1, "subpart": 2, "subsubpart": 3}
EXAM_CHOICES = re.compile(r"\\begin\{((?:onepar)?(?:choices|checkboxes))\}(.*?)\\end\{\1\}", re.S)


FRAME = re.compile(r"\\begin\{frame\}(?P<opt>(?:<[^>]*>)?(?:\[[^\]]*\])?)(?P<body>.*?)\\end\{frame\}", re.S)
FRAME_CODE = re.compile(r"\\begin\{(lstlisting|verbatim\*?|Verbatim|minted)\}|\\(verb|lstinline|mintinline)\b")


def frame_checks(f: SourceFile, text: str, prob) -> None:
    """Beamer: a frame with code needs [fragile]."""
    for m in FRAME.finditer(text):
        code = FRAME_CODE.search(m.group("body"))
        if code and "fragile" not in m.group("opt") and f.mask[m.start()] != "c":
            prob("error", "frame_not_fragile", f, m.start(), x=code.group(1) or "\\" + code.group(2))


def exam_checks(f: SourceFile, text: str, prob) -> None:
    """exam class: scores counted twice and choices with no marked answer."""
    stack: list[list] = []  # [level, position, name, has points, reported]
    for m in EXAM_ITEM.finditer(text):
        if m.start() < f.body_start or f.mask[m.start()] in "cv":
            continue
        level = EXAM_LEVEL[m.group(1)]
        while stack and stack[-1][0] >= level:
            stack.pop()
        if m.group(2):
            for parent in stack:
                if parent[3] and not parent[4]:
                    parent[4] = True
                    prob("warning", "exam_points_twice", f, parent[1], x=parent[2])
        stack.append([level, m.start(), m.group(1), bool(m.group(2)), False])
    for m in EXAM_CHOICES.finditer(text):
        if f.mask[m.start()] not in "cv" and not re.search(r"\\[Cc]orrect[Cc]hoice\b", m.group(2)):
            prob("warning", "exam_no_correct", f, m.start(), x=m.group(1))


def review(primary: Path, packages: bool = True) -> dict:
    problems: list[Problem] = []
    sources = load(primary, problems, set())
    for f in sources:
        parse(f, problems)

    def prob(type, cod, f: SourceFile | None, pos, **kw):
        problems.append(Problem(type, cod, str(f.fpath) if f else str(primary),
                                  f.line(pos) if f and pos is not None else None,
                                  M[cod].format(**kw)))

    labels: dict[str, tuple] = {}
    refs: list[tuple] = []
    citations: list[tuple] = []
    bibs: list[Path] = []
    stats = {"figures": 0, "tables": 0, "equations": 0, "footnotes": 0}
    all_visible = []
    sections: list[list] = []
    preamble_txt = ""

    for f in sources:
        t = f.text
        uncommented = "".join(" " if k == "c" else ch for ch, k in zip(t, f.mask))
        if f is sources[0]:
            preamble_txt = uncommented[:f.body_start]
        if re.search(r"\\documentclass(?:\[[^\]]*\])?\{exam\}", preamble_txt):
            exam_checks(f, uncommented, prob)
        if "\\begin{frame}" in uncommented:
            frame_checks(f, uncommented, prob)
        # labels, refs and citations (anywhere except comments/verbatim)
        # \label anywhere but in comments (code listings use (*@\label{..}@*)),
        # plus the label argument of meowTeX's algo environment
        new = [(m_.group(1), m_.start()) for m_ in re.finditer(r"\\label\{([^}]*)\}", uncommented)
                  if f.mask[m_.start()] != "c"]
        new += [(m_.group(1), m_.start()) for m_ in
                   re.finditer(r"\\begin\{algo\}\[[^\]]*\]\[([^\]]+)\]", uncommented)]
        for k, start in new:
            pos_label = start
            if k in labels:
                other = f"{Path(labels[k][0].fpath).name}:{labels[k][0].line(labels[k][1])}"
                prob("error", "duplicate_label", f, pos_label, x=k, other=other)
            else:
                labels[k] = (f, pos_label)
        for mt in REF.finditer(uncommented):
            if f.mask[mt.start()] == "v":
                continue
            for k in mt.group(2).split(","):
                refs.append((k.strip(), f, mt.start()))
        for mt in CITATION.finditer(uncommented):
            if f.mask[mt.start()] == "v":
                continue
            for k in mt.group(1).split(","):
                if k.strip():
                    citations.append((k.strip(), f, mt.start()))
        for mt in re.finditer(r"\\(?:addbibresource(?:\[[^\]]*\])?|bibliography)\{([^}]+)\}", uncommented):
            for b in mt.group(1).split(","):
                b = b.strip()
                p = f.fpath.parent / (b if b.endswith(".bib") else b + ".bib")
                bibs.append(p)
        # packages and class
        if packages:
            for mt in re.finditer(r"\\(usepackage|RequirePackage)(?:\[[^\]]*\])?\{([^}]+)\}", uncommented):
                for p in mt.group(2).split(","):
                    p = p.strip()
                    if not p or p.startswith("\\"):   # a name held in a macro
                        continue
                    if p in OBSOLETE:
                        prob("warning", "obsolete_package", f, mt.start(), x=p, new=OBSOLETE[p])
                    if installed(p, "sty", [f.fpath.parent]) is False:
                        prob("error", "missing_package", f, mt.start(), x=p,
                             tip=UI["install"].format(p=p))
            mt = re.search(r"\\documentclass(?:\[[^\]]*\])?\{([^}]+)\}", uncommented)
            if mt and installed(mt.group(1).strip(), "cls", [f.fpath.parent]) is False:
                p = mt.group(1).strip()
                prob("error", "missing_class", f, mt.start(), x=p, tip=UI["install"].format(p=p))

        visible = visible_text(f)
        body = visible[f.body_start:]
        from_pos = f.body_start

        # Missing ~ before references and citations
        for mt in re.finditer(r"([^\W\d_]+\.?)[ \t]+(\\(ref|eqref|pageref|cite|autoref|cref)\b)",
                              uncommented[from_pos:]):
            pos = from_pos + mt.start(2)
            if f.mask[pos] in "cv" or f.mask[from_pos + mt.start(1)] != "t":
                continue
            prob("warning", "tilde", f, pos, x=mt.group(1), cmd=mt.group(3))
        # Straight double quotes around words
        for mt in re.finditer(r'(?<![\w"])"[^"\n]{1,80}?"(?![\w"])', body):
            pos = from_pos + mt.start()
            # Quotes inside \texttt{...} are code, not prose
            if re.search(r"\\(?:texttt|code)\{[^}\n]*$", t[t.rfind("\n", 0, pos) + 1:pos]):
                continue
            prob("warning", "quotes", f, pos)
        # \\ used to separate paragraphs
        for mt in re.finditer(r"\\\\[ \t]*(?:%[^\n]*)?\n[ \t]*\n", t[from_pos:]):
            pos = from_pos + mt.start()
            if f.mask[pos] in "cv":
                continue
            environment = t[:pos]
            # inside tabular-like environments \\ ends a row: skip
            opened = re.findall(r"\\(begin|end)\{([^}]*)\}", environment)
            stack = []
            for be, nom in opened:
                if be == "begin":
                    stack.append(nom)
                elif nom in stack:
                    while stack and stack.pop() != nom:
                        pass
            if any(ALIGN.search(e) or e in MATH for e in stack):
                continue
            prob("warning", "backslash_paragraph", f, pos)
        # Old font switches
        for mt in re.finditer(r"\\(bf|it|rm|sc|tt|sl|sf)(?![A-Za-z@])", t[from_pos:]):
            pos = from_pos + mt.start()
            if f.mask[pos] in "cv":
                continue
            prob("warning", "old_font", f, pos, x=mt.group(1), new=OLD_FONTS[mt.group(1)])
        # Space before \footnote
        for mt in re.finditer(r"\w[ \t]+\\footnote\b", t[from_pos:]):
            pos = from_pos + mt.start() + 1
            if f.mask[pos] in "cv":
                continue
            prob("warning", "space_before_footnote", f, pos)
        # Floats: caption and label
        for mt in re.finditer(r"\\begin\{(figure|table|figure\*|table\*)\}(.*?)\\end\{\1\}", t, re.S):
            if f.mask[mt.start()] in "cv":
                continue
            inner = re.sub(r"(?<!\\)%.*", "", mt.group(2))
            type = "figure" if mt.group(1).startswith("figure") else "table"
            stats["figures" if type == "figure" else "tables"] += 1
            cap = inner.find("\\caption")
            lab = inner.find("\\label")
            name = {"figure": "Figure", "table": "Table"}[type]
            if cap < 0:
                prob("warning", "float_without_caption", f, mt.start(), x=name)
            elif lab < 0:
                prob("note", "float_without_label", f, mt.start(), x=name)
            elif lab < cap:
                # a \label inside the \caption argument is fine
                prob("warning", "label_before_caption", f, mt.start() + len(mt.group(1)) + 8 + lab)
        stats["equations"] += len(re.findall(r"\\begin\{(equation|align|gather|multline|flalign|alignat)\}", t[from_pos:]))
        stats["footnotes"] += len(re.findall(r"\\footnote\b", uncommented[from_pos:]))
        # Repeated words
        for mt in re.finditer(r"\b([^\W\d_]{2,})\s+\1\b", body, re.I):
            if mt.group(1).lower() in ("nous", "vous", "had", "that", "is", "do"):
                continue
            prob("note", "repeated_word", f, from_pos + mt.start(), x=mt.group(1))
        # TODO / FIXME
        for mt in re.finditer(r"\b(TODO|FIXME|XXX)\b", t[from_pos:]):
            prob("note", "pending", f, from_pos + mt.start(), x=mt.group(1))

        # Transcription marks (meowtex-transcription) still in the text
        for mt in re.finditer(r"\\(doubtful|unreadable)\b", uncommented[from_pos:]):
            prob("note", "transcription_mark", f, from_pos + mt.start(), x=mt.group(1))

        # Sections for statistics: blank everything but text, keep titles
        for mt in re.finditer(r"\\(part|chapter|section)\*?(?:\[[^\]]*\])?\{([^}]*)\}", t[from_pos:]):
            sections.append([f, from_pos + mt.start(), mt.group(2)])
        all_visible.append((f, visible_text(f, cuts=True), from_pos))

    # References and labels
    used = set()
    for k, f, pos in refs:
        used.add(k)
        if k not in labels and "#" not in k:
            prob("error", "undefined_ref", f, pos, x=k)
    for k, (f, pos) in labels.items():
        if k not in used:
            prob("note", "unused_label", f, pos, x=k)

    # Citations against the .bib files
    entries: dict = {}
    for b in bibs:
        if not b.exists():
            prob("error", "bib_not_found", None, None, x=str(b))
            continue
        e, dup = read_bib(b)
        for k in dup:
            problems.append(Problem("error", "duplicate_key", str(b), e[k][2],
                                      M["duplicate_key"].format(x=k, bib=b.name)))
        for k, (type, fields, line) in e.items():
            missing = [r.split("|")[0] for r in REQUIRED.get(type, [])
                      if not any(a in fields for a in r.split("|"))]
            if missing:
                problems.append(Problem("warning", "bib_field", str(b), line,
                                          M["bib_field"].format(x=k, type=type, fields=", ".join(missing))))
            entries[k] = (b, line)
    keys_cited = {k for k, _, _ in citations}
    if citations and not bibs and "thebibliography" not in "".join(f.text for f in sources):
        prob("error", "citation_without_bib", sources[0], citations[0][2])
    elif bibs:
        names_bib = ", ".join(b.name for b in bibs)
        previews = set()
        for k, f, pos in citations:
            if k == "*" or k in previews:
                continue
            previews.add(k)
            if k not in entries:
                prob("error", "citation_without_entry", f, pos, x=k, bib=names_bib)
        if "*" not in keys_cited:
            for k, (b, line) in entries.items():
                if k not in keys_cited:
                    problems.append(Problem("note", "uncited_entry", str(b), line,
                                              M["uncited_entry"].format(x=k, bib=b.name)))

    # Statistics over the body text
    language = document_language(sources[0].text)
    words: list[str] = []
    sentences = 0
    paragraphs = 0
    by_section: list[dict] = []
    long = 0
    for f, visible, from_pos in all_visible:
        body = visible[from_pos:]
        body = re.sub(r"\\[A-Za-z@]+\*?|[{}\[\]~]", " ", body)
        ws = WORD.findall(body)
        words += ws
        for p in re.split(r"\n[ \t]*\n", body):
            if WORD.search(p):
                paragraphs += 1
        for fr in re.split(r"(?<=[.!?…:;])\s+(?=[\"«“¿¡(]?[A-ZÁÉÍÓÚÑÇ])|\n[ \t]*\n", body):
            n_ws = len(WORD.findall(fr))
            if n_ws >= 3:
                sentences += 1
                if n_ws > 45:
                    long += 1
                    pos = from_pos + visible[from_pos:].find(fr.strip()[:20]) if fr.strip() else from_pos
                    prob("note", "long_sentence", f, max(pos, from_pos), n=n_ws)
    for idx, (f, pos, title) in enumerate(sections):
        end = len(f.text)
        if idx + 1 < len(sections) and sections[idx + 1][0] is f:
            end = sections[idx + 1][1]
        vis = next(v for g, v, _ in all_visible if g is f)[pos:end]
        vis = re.sub(r"\\[A-Za-z@]+\*?|[{}\[\]~]", " ", vis)
        by_section.append({"section": title, "words": len(WORD.findall(vis))})
    leg = readability(language, words, sentences)
    statistics = {
        "words": len(words), "sentences": sentences,
        "mean_sentence": round(len(words) / sentences, 1) if sentences else 0,
        "paragraphs": paragraphs, "reading_min": max(1, round(len(words) / 230)) if words else 0,
        "readability": round(min(100.0, max(0.0, leg)), 1) if leg is not None else None, "language": language,
        "sentences_long": long, **stats,
        "citations": len(keys_cited - {"*"}), "entries_bib": len(entries),
        "sections": by_section,
    }
    problems = without_ignored(problems, sources)
    order = {"error": 0, "warning": 1, "note": 2}
    problems.sort(key=lambda p: (order[p.type], p.file, p.line or 0))
    return {"document": str(primary), "problems": [asdict(p) for p in problems],
            "statistics": statistics,
            "summary": {t: sum(1 for p in problems if p.type == t) for t in order}}

# ---------------------------------------------------------------------------
# --final: checks before a version leaves the authors
# ---------------------------------------------------------------------------
# Acronyms nobody spells out (or that are not acronyms at all)
KNOWN = {"PDF", "URL", "HTML", "CSS", "XML", "JSON", "CSV", "API", "USB", "CPU", "GPU", "RAM",
         "ID", "OK", "TV", "PC", "UK", "USA", "EU", "UN", "UNESCO", "NASA", "DNA", "RNA", "ISBN",
         "ISSN", "DOI", "ORCID", "IEEE", "APA", "ISO", "AM", "PM", "BC", "AD", "CEO", "PhD", "MSc",
         "BSc", "MBA", "SQL", "HTTP", "HTTPS", "IT", "AI", "GPS", "LED", "NB", "PS", "QR", "UTC",
         "LaTeX", "TeX", "FAQ", "TODO", "FIXME", "XXX", "SD", "SE", "CI", "OR", "ANOVA", "SI", "IVA", "VAT", "IBAN", "SWIFT", "NIF", "DNI", "RFC", "CURP"}
ROMAN = re.compile(r"^(?=[MDCLXVI])M*(C[MD]|D?C{0,3})(X[CL]|L?X{0,3})(I[XV]|V?I{0,3})$")
ACRONYM = re.compile(r"(?<![\w\\])([A-Z][A-Z0-9]{1,4}s?)(?![\w])")
DRAFT = [(re.compile(r"\\usepackage\[[^\]]*\bwatermark\s*=\s*[^,\]\s]+"), "watermark= option"),
         (re.compile(r"\\documentclass\[[^\]]*\bdraft\b"), "class option draft"),
         (re.compile(r"\\(?:todo|listoftodos|missingfigure)\b"), "\\todo notes"),
         (re.compile(r"\\watermark\{[^}]+\}"), "\\watermark")]


def final_checks(primary: Path, r: dict, pages: int | None, words: int | None,
                 anonymous: bool) -> list[Problem]:
    out: list[Problem] = []
    sources = load(primary, [], set())
    for f in sources:
        parse(f, [])

    def add(type, code, f, pos, **kw):
        out.append(Problem(type, code, str(f.fpath) if f else str(primary),
                           f.line(pos) if f is not None and pos is not None else None,
                           M[code].format(**kw)))

    # The PDF as it is now: undefined references and citations, page count
    build = subprocess.run([sys.executable, str(ROOT / "scripts" / "compile.py"), str(primary), "--json"],
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        result = json.loads(build.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        result = {"ok": False}
    if not result.get("ok"):
        add("error", "final_build", None, None)
    else:
        for w in result.get("warnings", []):
            if w.get("type") in ("ref", "citation"):
                add("error", "final_undefined", None, None, x=w["text"].rstrip("."))
        first = subprocess.run(["pdftotext", "-l", "1", result["pdf"], "-"], capture_output=True,
                               text=True).stdout if shutil.which("pdftotext") else ""
        if "Layout stand-in by meowTeX" in first:
            add("error", "venue_standin", None, None)
        n = result.get("pages")
        if pages and n and n > pages:
            add("error", "final_pages", None, None, n=n, max=pages)
    if words and r["statistics"]["words"] > words:
        add("error", "final_words", None, None, n=r["statistics"]["words"], max=words)

    first_use: dict[str, tuple] = {}
    spelt: dict[str, tuple] = {}
    float_labels: list[tuple] = []
    referenced: set[str] = set()
    for f in sources:
        t = f.text
        uncommented = "".join(" " if k == "c" else ch for ch, k in zip(t, f.mask))
        pre, body_from = uncommented[:f.body_start], f.body_start
        for rx, what in DRAFT:
            for mt in rx.finditer(uncommented):
                add("error", "draft_left", f, mt.start(), x=what)
        for mt in REF.finditer(uncommented):
            referenced.update(k.strip() for k in mt.group(2).split(","))
        for mt in re.finditer(r"\\begin\{(figure|table)\*?\}(.*?)\\end\{\1\*?\}", uncommented, re.S):
            lab = re.search(r"\\label\{([^}]*)\}", mt.group(2))
            if lab:
                float_labels.append((lab.group(1), f, mt.start(), mt.group(1)))
        # Acronyms in running text: where first used and where spelt out "Full Name (ABC)"
        visible = visible_text(f)
        for mt in ACRONYM.finditer(visible, body_from):
            a = mt.group(1)
            base = a[:-1] if a.endswith("s") and len(a) > 2 else a
            if base in KNOWN or ROMAN.match(base) or not re.search("[A-Z].*[A-Z]", base):
                continue
            here = (f, mt.start(), sources.index(f))
            before = visible[max(0, mt.start() - 2):mt.start()]
            if before.endswith("(") and re.search(r"\w\s*\($", visible[max(0, mt.start() - 40):mt.start()]):
                spelt.setdefault(base, here)
            first_use.setdefault(base, here)
        for mt in re.finditer(r"\\(?:newacronym|acro|DeclareAcronym)\s*(?:\[[^\]]*\])?\{([^}]*)\}", uncommented):
            spelt.setdefault(mt.group(1).strip(), (f, mt.start(), -1))
        if anonymous:
            for mt in re.finditer(r"\\author(?:\[[^\]]*\])?\{((?:[^{}]|\{[^{}]*\})*)\}", uncommented):
                name = re.sub(r"\\thanks\{[^{}]*\}", "", mt.group(1))
                name = " ".join(re.sub(r"\\[A-Za-z]+|[{}~]", " ", name).split())
                if name and not re.search(r"anonym|anónim|blind|redact", name, re.I):
                    add("error", "anonymous", f, mt.start(), x=f"\\author{{{name[:40]}}}")
            for mt in re.finditer(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", uncommented):
                add("error", "anonymous", f, mt.start(), x=f"e-mail {mt.group(0)}")
            for mt in re.finditer(r"\\thanks\b", uncommented):
                add("error", "anonymous", f, mt.start(), x="\\thanks note")
            for mt in re.finditer(r"\\(?:section|chapter)\*?\{(?:Acknowledg|Agradecimient|Remerciement|"
                                  r"Danksagung|Ringraziament|Agradeciment)", uncommented):
                add("error", "anonymous", f, mt.start(), x="acknowledgements section")
    for a, (f, pos, k) in first_use.items():
        if a not in spelt:
            add("warning", "acronym_undefined", f, pos, x=a)
        else:
            g, spos, sk = spelt[a]
            if sk >= 0 and (sk, spos) > (k, pos):
                add("warning", "acronym_late", f, pos, x=a, line=g.line(spos))
    for label, f, pos, kind in float_labels:
        if label not in referenced:
            add("warning", "float_unmentioned", f, pos, x={"figure": "Figure", "table": "Table"}[kind], label=label)
    return without_ignored(out, sources)


def report(r: dict, only_statistics: bool, level_min: str, base: Path) -> None:
    ui = UI
    if not only_statistics:
        print("== " + ui["title"].format(doc=Path(r["document"]).name))
        include = {"error": ["error"], "warning": ["error", "warning"],
                   "note": ["error", "warning", "note"]}[level_min]
        shown = [p for p in r["problems"] if p["type"] in include]
        if not shown:
            print("  " + ui["no_problems"])
        by_code: dict[str, int] = {}
        for p in shown:
            by_code[p["code"]] = by_code.get(p["code"], 0) + 1
            if by_code[p["code"]] > 8:
                continue
            try:
                arch = os.path.relpath(p["file"], base)
            except ValueError:
                arch = p["file"]
            where = f"{arch}:{p['line']}" if p["line"] else arch
            mark = {"error": "✗", "warning": "!", "note": "·"}[p["type"]]
            print(f"  {mark} {where}: {p['message']}")
        for cod, how_many in by_code.items():
            if how_many > 8:
                print("    … " + ui["more"].format(n=how_many - 8) + f" ({cod})")
        s = r["summary"]
        print("  " + ui["summary"].format(e=s["error"], a=s["warning"], n=s["note"]))
        if "ready" in r:
            print("  " + (ui["ready"] if r["ready"] else ui["not_ready"]))
        print()
    e = r["statistics"]
    print("== " + ui["statistics"])
    rows = [(ui["words"], e["words"]), (ui["sentences"], e["sentences"]),
             (ui["media"], e["mean_sentence"]), (ui["paragraphs"], e["paragraphs"]),
             (ui["reading"], f"{e['reading_min']} {ui['min']}")]
    if e["readability"] is not None:
        rows.append((ui["readability"], f"{e['readability']} ({ui['easy'][level(e['readability'])]})"))
    rows += [(ui["figures"], e["figures"]), (ui["tables"], e["tables"]),
              (ui["equations"], e["equations"]), (ui["footnotes"], e["footnotes"]),
              (ui["citations"], e["citations"]), (ui["entries"], e["entries_bib"])]
    width = max(len(a) for a, _ in rows)
    for a, b in rows:
        print(f"  {a.ljust(width)}  {b}")
    if e["sections"]:
        print("  " + ui["sections"] + ":")
        for s in e["sections"]:
            print(f"    {s['words']:>6}  {s['section']}")


def brief(r: dict, base: Path, statistics: bool, level_min: str) -> dict:
    """The JSON report, trimmed for agents: paths relative to the document,
    only the problems from --level up, at most 8 per code (the rest counted),
    and words per section only with --statistics (which leaves out problems)."""
    out = dict(r)
    stats = dict(r["statistics"])
    if statistics:
        out.pop("problems")
    else:
        stats.pop("sections", None)
        include = {"error": ["error"], "warning": ["error", "warning"],
                   "note": ["error", "warning", "note"]}[level_min]
        problems, per_code = [], {}
        for p in r["problems"]:
            if p["type"] not in include:
                continue
            per_code[p["code"]] = per_code.get(p["code"], 0) + 1
            if per_code[p["code"]] > 8:
                continue
            p = dict(p)
            try:
                p["file"] = os.path.relpath(p["file"], base)
            except ValueError:
                pass
            problems.append(p)
        out["problems"] = problems
        more = {c: n - 8 for c, n in per_code.items() if n > 8}
        if more:
            out["more"] = more
    out["statistics"] = stats
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="review.py",
                                 description="Reviews a LaTeX document: common mistakes, "
                                             "references, citations, packages and statistics.")
    ap.add_argument("document", help="main .tex file (or the folder that contains main.tex)")
    ap.add_argument("--json", action="store_true", help="report as JSON")
    ap.add_argument("--statistics", action="store_true", help="statistics only")
    ap.add_argument("--level", choices=["error", "warning", "note"], default="note",
                    help="show from this level up (default: everything)")
    ap.add_argument("--strict", action="store_true", help="warnings also make it fail")
    ap.add_argument("--no-packages", action="store_true", help="do not check whether packages are installed")
    ap.add_argument("--final", action="store_true",
                    help="final version: compile and check what must not leave the authors")
    ap.add_argument("--pages", type=int, help="page limit (with --final)")
    ap.add_argument("--words", type=int, help="word limit (with --final)")
    ap.add_argument("--anonymous", action="store_true", help="blind review: no names, e-mails or thanks (with --final)")
    args = ap.parse_args(argv)
    if (args.pages or args.words or args.anonymous) and not args.final:
        args.final = True

    fpath = Path(args.document)
    if fpath.is_dir():
        fpath = fpath / "main.tex"
    if not fpath.exists():
        print(f"{fpath} does not exist", file=sys.stderr)
        return 2
    r = review(fpath, packages=not args.no_packages)
    if args.final:
        promote = {"pending", "transcription_mark", "undefined_ref", "citation_without_entry"}
        problems = [Problem(**p) for p in r["problems"]]
        for p in problems:
            if p.code in promote:
                p.type = "error"
        problems += final_checks(fpath, r, args.pages, args.words, args.anonymous)
        order = {"error": 0, "warning": 1, "note": 2}
        problems.sort(key=lambda p: (order[p.type], p.file, p.line or 0))
        r["problems"] = [asdict(p) for p in problems]
        r["summary"] = {t: sum(1 for p in problems if p.type == t) for t in order}
        r["ready"] = r["summary"]["error"] == 0
    if args.json:
        print(json.dumps(brief(r, fpath.parent, args.statistics, args.level), ensure_ascii=False))
    else:
        report(r, args.statistics, args.level, Path.cwd())
    s = r["summary"]
    return 1 if s["error"] or (args.strict and s["warning"]) else 0


if __name__ == "__main__":
    sys.exit(main())
