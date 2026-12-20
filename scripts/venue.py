#!/usr/bin/env python3
"""meowTeX · move a paper from one venue's format to another.

  scripts/venue.py paper/main.tex --to lncs
  scripts/venue.py paper/main.tex --to neurips -o paper-neurips
  scripts/venue.py --list

Reads the title, authors (names, affiliations, e-mails), abstract,
keywords, acknowledgements, body and bibliography of a paper written for
IEEE (IEEEtran), ACM (acmart), Springer LNCS (llncs), Elsevier
(elsarticle), NeurIPS-style or a plain article, and writes the same paper
for another venue. The new folder is a copy of the old one, so figures,
\\input files and the .bib come along; only main.tex is rewritten.

What it changes besides the front matter: the bibliography style, citation
commands that the target does not have (\\citet / \\textcite and friends),
figure* and table* when the target has one column, and class-only commands
such as \\IEEEPARstart. Everything it could not carry over or that the new
venue needs from the authors is listed under "todo".

Options:
  --to VENUE   ieee | acm | lncs | elsevier | neurips | article
  -o DIR       output folder (default: <source folder>-<venue>)
  --force      write into a folder that already exists
  --json       machine-readable result

Exit codes: 0 written, 2 bad input.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

VENUES = {
    "ieee": "IEEE conference (IEEEtran, two columns)",
    "acm": "ACM proceedings (acmart sigconf, two columns)",
    "lncs": "Springer LNCS and other Springer proceedings (llncs)",
    "elsevier": "Elsevier journals (elsarticle, preprint layout)",
    "neurips": "NeurIPS (official style if present, else meowTeX's stand-in); a start for ICML and ICLR",
    "article": "plain meowTeX article (one column, biblatex)",
}
LABEL = {"ieee": "IEEE", "acm": "ACM", "lncs": "Springer LNCS", "elsevier": "Elsevier",
         "neurips": "NeurIPS", "article": "plain article"}
TWO_COLUMN = {"ieee", "acm"}
NATBIB = {"acm", "elsevier", "neurips"}
BIBSTYLE = {"ieee": "IEEEtran", "acm": "ACM-Reference-Format", "lncs": "splncs04",
            "elsevier": "elsarticle-num", "neurips": "plainnat"}
# Packages the target classes load themselves or forbid; the rest are kept
DROP = {"cite", "natbib", "biblatex", "hyperref", "geometry", "fontenc", "inputenc", "lmodern", "times",
        "mathptmx", "newtxtext", "newtxmath", "tgtermes", "fancyhdr", "titlesec", "setspace", "authblk",
        "caption", "url", "meowtex", "meowtex-language", "meowtex-mlconf", "amsthm", "babel",
        "polyglossia", "csquotes", "microtype", "nicefrac", "lineno", "orcidlink"}
# meowTeX packages that only add commands (no page layout): they travel with the paper
PORTABLE = {"meowtex-charts", "meowtex-diagrams", "meowtex-math", "meowtex-code", "meowtex-base"}
# Commands meowtex.sty brings that a venue class lacks -> package that provides them
NEEDS = [(r"\\(num|SI|si|qty|unit|ang)\b", "siunitx"), (r"\\begin\{tabularx\}", "tabularx"),
         (r"\\begin\{(itemize|enumerate)\}\[", "enumitem"), (r"\\(begin\{tikzpicture\}|tikz\b)", "tikz"),
         (r"\b(mtx[A-Z]\w*)", "meowtex-base"), (r"\\(url|href)\{", "url")]
TODO = {
    "ieee": ["Check the page limit and whether the conference wants \\IEEEoverridecommandlockouts and a copyright notice."],
    "acm": ["Add the CCS concepts (https://dl.acm.org/ccs) after the abstract.",
            "Replace \\setcopyright{none} and \\acmConference with the rights block ACM sends after acceptance."],
    "lncs": ["Add \\titlerunning and \\authorrunning if the title or author list is long.",
             "Springer page limits count the references."],
    "elsevier": ["Set \\journal{} to the journal's name and check its Guide for Authors (highlights, graphical abstract, CRediT statement)."],
    "neurips": ["Anonymous submission layout: authors are hidden until you add the [final] or [preprint] option.",
                "Put the official style file of the year next to main.tex (the stand-in says \"Do not submit\" on every page).",
                "Add the NeurIPS paper checklist after the references."],
    "article": [],
}


# ---------------------------------------------------------------------------
# Small LaTeX reading helpers
# ---------------------------------------------------------------------------
def group(text: str, i: int) -> tuple[str, int]:
    """Content of the {...} or [...] group starting at text[i] and the index after it."""
    opens = text[i]
    closes = "}" if opens == "{" else "]"
    depth, j = 0, i
    while j < len(text):
        c = text[j]
        if c == "\\":
            j += 2
            continue
        if c == opens:
            depth += 1
        elif c == closes:
            depth -= 1
            if depth == 0:
                return text[i + 1:j], j + 1
        j += 1
    return text[i + 1:], len(text)


def command(text: str, name: str, start: int = 0) -> list[tuple[str, int, int, str]]:
    """Every \\name[opt]{arg}: (arg, start, end, opt)."""
    out = []
    for mt in re.finditer(r"\\" + re.escape(name) + r"\*?(?![A-Za-z])\s*", text[start:]):
        i = start + mt.end()
        opt = ""
        if i < len(text) and text[i] == "[":
            opt, i = group(text, i)
            while i < len(text) and text[i] in " \t\n":
                i += 1
        if i < len(text) and text[i] == "{":
            arg, end = group(text, i)
            out.append((arg, start + mt.start(), end, opt))
    return out


def env(text: str, name: str) -> tuple[str, int, int] | None:
    mt = re.search(r"\\begin\{" + re.escape(name) + r"\}(.*?)\\end\{" + re.escape(name) + r"\}", text, re.S)
    return (mt.group(1), mt.start(), mt.end()) if mt else None


def uncomment(text: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", text)


def drop(text: str, names: str) -> tuple[str, list[str]]:
    """Text without \\name{...} (balanced), and the arguments removed."""
    found = []
    while True:
        mt = re.search(r"\\(?:" + names + r")\s*(?=\{)", text)
        if not mt:
            return text, found
        arg, end = group(text, mt.end())
        found.append(arg)
        text = text[:mt.start()] + text[end:]


def clean(text: str) -> str:
    """One line of front matter: no \\thanks, markup or extra spaces."""
    t, _ = drop(text, "thanks|orcidID|inst|corref|fnref|IEEEauthorrefmark")
    t = re.sub(r"\\(texttt|textit|textbf|emph|url|email|small|footnotesize|normalsize)\b\s*", "", t)
    t = t.replace("~", " ").replace("{", "").replace("}", "")
    return " ".join(t.split()).strip(" ,;")


def lines_of(text: str) -> list[str]:
    return [clean(x) for x in re.split(r"\\\\(?:\[[^\]]*\])?", text) if clean(x)]


EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


# ---------------------------------------------------------------------------
# Reading a paper
# ---------------------------------------------------------------------------
def detect(pre: str) -> str:
    mt = re.search(r"\\documentclass(?:\[([^\]]*)\])?\{([^}]+)\}", pre)
    cls = mt.group(2) if mt else "article"
    if cls == "IEEEtran":
        return "ieee"
    if cls == "acmart":
        return "acm"
    if cls == "llncs":
        return "lncs"
    if cls == "elsarticle":
        return "elsevier"
    if re.search(r"\\usepackage(\[[^\]]*\])?\{(neurips|icml|iclr)\w*\}|meowtex-mlconf|\\venuestyle", pre):
        return "neurips"
    return "article"


def authors_of(kind: str, front: str, notes: list[str]) -> list[dict]:
    people: list[dict] = []
    if kind == "ieee":
        for n, s, e, _ in command(front, "IEEEauthorblockN"):
            a = command(front, "IEEEauthorblockA", e)
            raw = lines_of(a[0][0]) if a and a[0][1] - e < 40 else []
            people.append({"name": clean(n), "lines": [y for y in (clean(EMAIL.sub("", x)) for x in raw) if y],
                           "email": next((EMAIL.search(x).group(0) for x in raw if EMAIL.search(x)), "")})
    elif kind == "acm":
        found = command(front, "author")
        for k, (n, s, e, _) in enumerate(found):
            stop = found[k + 1][1] if k + 1 < len(found) else len(front)
            part = front[e:stop]
            aff = command(part, "affiliation")
            lines = []
            if aff:
                body = aff[0][0]
                get = lambda c: clean(command(body, c)[0][0]) if command(body, c) else ""  # noqa: E731
                lines = [x for x in (get("department"), get("institution"),
                                     ", ".join(y for y in (get("city"), get("country")) if y)) if x]
            mail = command(part, "email")
            people.append({"name": clean(n), "lines": lines, "email": clean(mail[0][0]) if mail else ""})
    elif kind == "lncs":
        au = command(front, "author")
        inst = command(front, "institute")
        insts = [x for x in re.split(r"\\and\b", inst[0][0])] if inst else []
        for chunk in re.split(r"\\and\b", au[0][0]) if au else []:
            refs = re.findall(r"\\inst\{([^}]*)\}", chunk)
            numbers = [int(x) for x in re.findall(r"\d+", refs[0])] if refs else [1]
            lines, email = [], ""
            for nmb in numbers[:1]:
                if 0 < nmb <= len(insts):
                    text = insts[nmb - 1]
                    mails = EMAIL.findall(text)
                    sharing = sum(1 for c in re.split(r"\\and\b", au[0][0])
                                  if re.search(r"\\inst\{[^}]*\b%d\b" % nmb, c))
                    email = mails[0] if len(mails) == 1 and sharing == 1 else ""
                    lines = [x for x in lines_of(re.sub(r"\\email\{[^}]*\}", "", text)) if x]
            people.append({"name": clean(chunk), "lines": lines, "email": email})
    elif kind == "elsevier":
        affs = {}
        for name in ("affiliation", "address"):
            for body, s, e, opt in command(front, name):
                if "=" in body:
                    vals = dict((k.strip(), clean(v)) for k, v in
                                re.findall(r"(\w+)\s*=\s*\{((?:[^{}]|\{[^{}]*\})*)\}", body))
                    lines = [vals.get("organization", "")] + [", ".join(
                        x for x in (vals.get("city", ""), vals.get("country", "")) if x)]
                else:
                    lines = [clean(body)]
                for label in (opt or "_").split(","):
                    affs[label.strip()] = [x for x in lines if x]
        found = command(front, "author")
        for k, (n, s, e, opt) in enumerate(found):
            stop = found[k + 1][1] if k + 1 < len(found) else len(front)
            mail = command(front[e:stop], "ead")
            labels = [x.strip() for x in (opt or "_").split(",")]
            people.append({"name": clean(n), "lines": affs.get(labels[0], []),
                           "email": clean(mail[0][0]) if mail else ""})
    else:
        au = command(front, "author")
        if au:
            sep = r"\\And\b|\\AND\b|\\and\b" if re.search(r"\\(And|AND|and)\b", au[0][0]) else r"\s+and\s+|,\s*"
            for chunk in re.split(sep, au[0][0]):
                chunk, thanks = drop(chunk, "thanks")
                raw = lines_of(chunk)
                if not raw:
                    continue
                for th in thanks:   # affiliation and e-mail given as a footnote
                    raw += [x.strip() for x in re.split(r"\\\\|;", th) if clean(x)]
                name = re.sub(EMAIL, "", raw[0]).strip()
                people.append({"name": name,
                               "lines": [y for y in (clean(EMAIL.sub("", x)) for x in raw[1:]) if y],
                               "email": next((EMAIL.search(x).group(0) for x in raw if EMAIL.search(x)), "")})
    if not people:
        notes.append("No authors found: fill them in by hand.")
    return people


def read_paper(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    begin = text.find("\\begin{document}")
    end = text.rfind("\\end{document}")
    if begin < 0:
        raise ValueError("no \\begin{document}")
    pre, body = text[:begin], text[begin + len("\\begin{document}"):end if end > 0 else None]
    kind = detect(uncomment(pre))
    uses_meowtex = bool(re.search(r"\\usepackage(\[[^\]]*\])?\{meowtex\}", uncomment(pre)))
    notes: list[str] = []
    # front matter: everything up to \maketitle or, for elsarticle, \end{frontmatter}
    cut = re.search(r"\\end\{frontmatter\}|\\maketitle", body)
    front_end = cut.end() if cut else 0
    front = uncomment(pre) + uncomment(body[:front_end])
    rest = body[front_end:]
    title = command(front, "title")
    paper = {"kind": kind, "title": clean(re.sub(r"\\\\", " ", title[0][0])) if title else "",
             "authors": authors_of(kind, front, notes), "notes": notes}
    # abstract (in the front matter or right after \maketitle) and keywords
    abstract = env(front, "abstract") or env(rest, "abstract")
    keywords: list[str] = []
    if abstract:
        text_abs = abstract[0]
        kw = command(text_abs, "keywords")
        if kw:
            keywords = [clean(x) for x in re.split(r"\\and\b|,", kw[0][0]) if clean(x)]
            text_abs = text_abs[:kw[0][1]] + text_abs[kw[0][2]:]
        paper["abstract"] = text_abs.strip()
        if env(rest, "abstract") and not env(front, "abstract"):
            rest = rest[:abstract[1]] + rest[abstract[2]:]
    else:
        notes.append("No abstract found: write it in the new main.tex.")
        paper["abstract"] = ""
    for name in ("IEEEkeywords", "keyword"):
        found = env(front, name) or env(rest, name)
        if found:
            keywords = [clean(x) for x in re.split(r"\\sep\b|,", found[0]) if clean(x)]
            rest = rest.replace(rest[found[1]:found[2]], "") if env(rest, name) else rest
    kw = command(front, "keywords")
    if kw and not keywords:
        keywords = [clean(x) for x in re.split(r"\\and\b|,", kw[0][0]) if clean(x)]
    paper["keywords"] = keywords
    # a hand-made title block (\twocolumn[...] at the start of the body)
    mt = re.match(r"\s*(?:%[^\n]*\n\s*)*\\twocolumn\s*\[", rest)
    if mt:
        _, after = group(rest, mt.end() - 1)
        rest = rest[after:]
        notes.append("The hand-made title block was dropped: check title, authors and abstract.")
    # acknowledgements
    ack = ""
    for name in ("ack", "acks", "credits"):
        found = env(rest, name)
        if found:
            ack = re.sub(r"\\subsubsection\{\\(ackname|discintname)\}", "", found[0]).strip()
            rest = rest[:found[1]] + rest[found[2]:]
            break
    if not ack:
        mt = re.search(r"\\section\*?\{(Acknowledg[^}]*)\}(.*?)(?=\\section|\\bibliography|\\printbibliography|\\appendix|$)",
                       rest, re.S | re.I)
        if mt:
            ack = mt.group(2).strip()
            rest = rest[:mt.start()] + rest[mt.end():]
    paper["ack"] = ack
    # bibliography
    bibs = [b.strip() for arg, *_ in command(uncomment(pre + body), "bibliography") for b in arg.split(",")]
    bibs += [arg.strip() for arg, *_ in command(uncomment(pre), "addbibresource")]
    paper["bib"] = [re.sub(r"\.bib$", "", b) for b in bibs if b]
    tail = re.search(r"\\bibliographystyle|\\bibliography\{|\\printbibliography", rest)
    appendix = ""
    if tail:
        after = rest[tail.start():]
        after = re.sub(r"\\bibliographystyle\{[^}]*\}|\\bibliography\{[^}]*\}|\\printbibliography(\[[^\]]*\])?",
                       "", after)
        appendix = after.strip()
        rest = rest[:tail.start()]
    paper["body"] = rest.strip("\n")
    paper["appendix"] = appendix
    # preamble: packages and definitions worth keeping
    keep = []
    for mt in re.finditer(r"^[ \t]*\\(?:usepackage|RequirePackage)(\[[^\]]*\])?\{([^}]+)\}[^\n]*$", uncomment(pre), re.M):
        names = [n.strip() for n in mt.group(2).split(",")]
        kept = [n for n in names if n not in DROP and (n in PORTABLE or not n.startswith(("meowtex", "IEEE", "acm", "neurips", "\\")))]
        if kept:
            keep.append(f"\\usepackage{mt.group(1) or ''}{{{','.join(kept)}}}")
    for mt in re.finditer(r"^[ \t]*\\(?:newcommand|renewcommand|DeclareMathOperator|newtheorem|"
                          r"providecommand|def\\(?!venuestyle))[^\n]*$", uncomment(pre), re.M):
        if not re.search(r"copyright|\\acm|\\IEEE|neurips|venuestyle|\\mtx", mt.group(0)):
            keep.append(mt.group(0).strip())
    paper["preamble"] = keep
    paper["meowtex"] = uses_meowtex
    return paper


# ---------------------------------------------------------------------------
# Writing it for another venue
# ---------------------------------------------------------------------------
def split_place(lines: list[str]) -> tuple[list[str], str, str]:
    """Organisation parts, city and country from lines such as
    ["Dept. of X", "University", "City, Country"] or ["University, City, Country"]."""
    parts = [x.strip() for line in lines for x in line.split(",") if x.strip()]
    if len(parts) >= 3 or (len(parts) == 2 and len(lines) > 1 and "," in lines[-1]):
        return parts[:-2], parts[-2], parts[-1]
    return parts, "", ""


def front_matter(venue: str, p: dict) -> tuple[str, str]:
    """(preamble lines after the packages, front matter in the body)."""
    title, people = p["title"] or "Title", p["authors"]
    abstract = p["abstract"] or "Abstract."
    kws = p["keywords"]
    if venue == "ieee":
        blocks = []
        for a in people:
            lines = a["lines"] + ([a["email"]] if a["email"] else [])
            blocks.append("\\IEEEauthorblockN{%s}\n\\IEEEauthorblockA{%s}" % (a["name"], "\\\\\n".join(lines)))
        fm = (f"\\title{{{title}}}\n\n\\author{{" + "\n\\and\n".join(blocks) + "}\n\n\\maketitle\n\n"
              f"\\begin{{abstract}}\n{abstract}\n\\end{{abstract}}\n")
        if kws:
            fm += "\n\\begin{IEEEkeywords}\n" + ", ".join(kws) + "\n\\end{IEEEkeywords}\n"
        return "", fm
    if venue == "acm":
        parts = [f"\\title{{{title}}}\n"]
        for a in people:
            org, city, country = split_place(a["lines"])
            dept = [x for x in org if re.search(r"depart|school|faculty|division|lab", x, re.I)]
            inst = [x for x in org if x not in dept] or org[:1] or ["Institution"]
            aff = "  \\institution{%s}" % ", ".join(inst)
            if dept:
                aff += "\n  \\department{%s}" % ", ".join(dept)
            if city:
                aff += "\n  \\city{%s}" % city
            aff += "\n  \\country{%s}" % (country or "Country")
            parts.append(f"\\author{{{a['name']}}}\n\\affiliation{{%\n{aff}}}"
                         + (f"\n\\email{{{a['email']}}}" if a["email"] else "") + "\n")
        parts.append(f"\\begin{{abstract}}\n{abstract}\n\\end{{abstract}}\n")
        if kws:
            parts.append("\\keywords{" + ", ".join(kws) + "}\n")
        parts.append("\\maketitle\n")
        return "", "\n".join(parts)
    if venue == "lncs":
        places: list[tuple] = []
        names = []
        for a in people:
            key = tuple(a["lines"])
            if key not in [k for k, _ in places]:
                places.append((key, []))
            idx = [k for k, _ in places].index(key)
            if a["email"]:
                places[idx][1].append(a["email"])
            names.append(f"{a['name']}\\inst{{{idx + 1}}}")
        insts = []
        for key, mails in places:
            text = ", ".join(key) or "Institution"
            if mails:
                text += "\\\\\n  \\email{" + ", ".join(mails) + "}"
            insts.append(text)
        fm = (f"\\title{{{title}}}\n\n\\author{{" + " \\and\n  ".join(names) + "}\n\n"
              "\\institute{" + " \\and\n  ".join(insts) + "}\n\n\\maketitle\n\n"
              f"\\begin{{abstract}}\n{abstract}\n")
        if kws:
            fm += "\n\\keywords{" + " \\and ".join(kws) + "}\n"
        return "", fm + "\\end{abstract}\n"
    if venue == "elsevier":
        labels, affs, lines = {}, [], []
        for a in people:
            key = tuple(a["lines"])
            if key not in labels:
                labels[key] = f"a{len(labels) + 1}"
                org, city, country = split_place(list(key))
                fields = [f"organization={{{', '.join(org) or 'Institution'}}}"]
                if city:
                    fields.append(f"city={{{city}}}")
                fields.append(f"country={{{country or 'Country'}}}")
                affs.append(f"\\affiliation[{labels[key]}]{{{', '.join(fields)}}}")
            lines.append(f"\\author[{labels[key]}]{{{a['name']}}}" + (f"\n\\ead{{{a['email']}}}" if a["email"] else ""))
        fm = ("\\begin{frontmatter}\n\n" f"\\title{{{title}}}\n\n" + "\n".join(lines) + "\n\n"
              + "\n".join(affs) + "\n\n" f"\\begin{{abstract}}\n{abstract}\n\\end{{abstract}}\n")
        if kws:
            fm += "\n\\begin{keyword}\n" + " \\sep ".join(kws) + "\n\\end{keyword}\n"
        return "\\journal{Journal name}\n", fm + "\n\\end{frontmatter}\n"
    if venue == "neurips":
        blocks = []
        for a in people:
            lines = [a["name"]] + a["lines"] + ([f"\\texttt{{{a['email']}}}"] if a["email"] else [])
            blocks.append("\\\\\n  ".join(lines))
        pre = f"\\title{{{title}}}\n\n\\author{{%\n  " + "\n  \\And\n  ".join(blocks) + "\n}\n"
        return pre, f"\\maketitle\n\n\\begin{{abstract}}\n{abstract}\n\\end{{abstract}}\n"
    # plain meowTeX article
    names = []
    for a in people:
        extra = ", ".join(a["lines"] + ([f"\\texttt{{{a['email']}}}"] if a["email"] else []))
        names.append(a["name"] + (f"\\thanks{{{extra}}}" if extra else ""))
    pre = f"\\title{{{title}}}\n\\author{{" + " \\and ".join(names) + "}\n"
    fm = f"\\maketitle\n\n\\begin{{abstract}}\n{abstract}\n\\end{{abstract}}\n"
    if kws:
        fm += "\n\\noindent\\textbf{Keywords:} " + ", ".join(kws) + "\n"
    return pre, fm


def convert_body(text: str, venue: str, source: str, changes: list[str]) -> str:
    t = text
    n = len(re.findall(r"\\IEEEPARstart", t))
    t = re.sub(r"\\IEEEPARstart\{([^}]*)\}\{([^}]*)\}", r"\1\2", t)
    if n:
        changes.append(f"{n} \\IEEEPARstart replaced with plain text")
    if venue not in TWO_COLUMN:
        n = len(re.findall(r"\\(begin|end)\{(figure|table)\*\}", t)) // 2
        t = re.sub(r"\\(begin|end)\{(figure|table)\*\}", r"\\\1{\2}", t)
        if n:
            changes.append(f"{n} figure*/table* made single-column")
    # citation commands
    if venue in NATBIB:
        table = {"textcite": "citet", "parencite": "citep", "autocite": "citep", "Textcite": "Citet"}
    elif venue == "article":
        table = {"citet": "textcite", "citep": "parencite", "Citet": "Textcite", "citealp": "cite"}
    else:
        table = {"textcite": "cite", "parencite": "cite", "autocite": "cite", "citet": "cite",
                 "citep": "cite", "Citet": "cite", "Textcite": "cite", "citealp": "cite"}
    for old, new in table.items():
        k = len(re.findall(r"\\" + old + r"(?![A-Za-z])", t))
        if k:
            t = re.sub(r"\\" + old + r"(?![A-Za-z])", lambda _: "\\" + new, t)
            changes.append(f"{k} \\{old} → \\{new}" + (" (write the author names in the text)"
                                                       if new == "cite" and old in ("textcite", "citet", "Citet", "Textcite") else ""))
    return t


def write_paper(p: dict, venue: str) -> tuple[str, list[str]]:
    changes: list[str] = []
    extra_pre, fm = front_matter(venue, p)
    body = convert_body(p["body"], venue, p["kind"], changes)
    appendix = convert_body(p["appendix"], venue, p["kind"], changes) if p["appendix"] else ""
    keep = "\n".join(p["preamble"])
    bib = ",".join(p["bib"]) or "references"
    common = "\\usepackage{amsmath,amssymb}\n\\usepackage{graphicx}\n\\usepackage{booktabs}\n"
    if p.get("meowtex") and venue != "article":
        have = " ".join(p["preamble"])
        for rx, pkg in NEEDS:
            if re.search(rx, p["body"] + p["appendix"]) and pkg not in have and not (pkg == "tikz" and "meowtex-" in have):
                keep += f"\n\\usepackage{{{pkg}}}"
                changes.append(f"\\usepackage{{{pkg}}} added for commands meowtex.sty used to provide")
                have += " " + pkg
    keep = "\n".join(x for x in keep.splitlines() if not re.fullmatch(r"\\usepackage\{(amsmath|amssymb|amsmath,amssymb|graphicx|booktabs)\}", x))
    ack = p["ack"]
    if venue == "ieee":
        head = "\\documentclass[conference]{IEEEtran}\n" + common + "\\usepackage{cite}\n\\usepackage[hidelinks]{hyperref}\n"
        ack_tex = f"\\section*{{Acknowledgment}}\n{ack}\n\n" if ack else ""
    elif venue == "acm":
        head = ("\\documentclass[sigconf]{acmart}\n\\setcopyright{none}\n\\settopmatter{printacmref=false}\n"
                "\\renewcommand\\footnotetextcopyrightpermission[1]{}\n"
                "\\acmConference[Conf]{Conference name}{Month Year}{City, Country}\n\\usepackage{booktabs}\n")
        ack_tex = f"\\begin{{acks}}\n{ack}\n\\end{{acks}}\n\n" if ack else ""
    elif venue == "lncs":
        head = ("\\documentclass[runningheads]{llncs}\n\\usepackage[T1]{fontenc}\n\\usepackage{lmodern}\n"
                + common + "\\usepackage[hidelinks]{hyperref}\n")
        ack_tex = (f"\\begin{{credits}}\n\\subsubsection{{\\ackname}} {ack}\n\\end{{credits}}\n\n" if ack else "")
    elif venue == "elsevier":
        head = "\\documentclass[preprint,12pt]{elsarticle}\n" + common + "\\usepackage[hidelinks]{hyperref}\n"
        ack_tex = f"\\section*{{Acknowledgements}}\n{ack}\n\n" if ack else ""
    elif venue == "neurips":
        head = ("\\documentclass{article}\n\\def\\venuestyle{neurips_2026}\n\\IfFileExists{\\venuestyle.sty}\n"
                "  {\\usepackage{\\venuestyle}}\n  {\\usepackage{meowtex-mlconf}}\n"
                "\\usepackage[T1]{fontenc}\n\\usepackage[hidelinks]{hyperref}\n\\usepackage{booktabs}\n"
                "\\usepackage{amsfonts,amsmath}\n\\usepackage{microtype}\n")
        ack_tex = f"\\begin{{ack}}\n{ack}\n\\end{{ack}}\n\n" if ack else ""
    else:
        head = ("\\documentclass[11pt]{article}\n\\usepackage[language=en, citations=numeric]{meowtex}\n"
                + "".join(f"\\addbibresource{{{b}.bib}}\n" for b in (p["bib"] or ["references"])))
        ack_tex = f"\\section*{{Acknowledgements}}\n{ack}\n\n" if ack else ""
    biblio = ("\\printbibliography\n" if venue == "article"
              else f"\\bibliographystyle{{{BIBSTYLE[venue]}}}\n\\bibliography{{{bib}}}\n")
    if not p["bib"]:
        biblio = ""
    out = (f"% Converted by meowTeX scripts/venue.py: {LABEL[p['kind']]} -> {LABEL[venue]}.\n"
           + head + (keep + "\n" if keep else "") + extra_pre
           + "\n\\begin{document}\n\n" + fm + "\n" + body.strip("\n") + "\n\n" + ack_tex + biblio
           + (("\n" + appendix + "\n") if appendix else "") + "\n\\end{document}\n")
    return out, changes


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="venue.py", description="Move a paper to another venue's format.")
    ap.add_argument("source", nargs="?")
    ap.add_argument("--to", choices=sorted(VENUES))
    ap.add_argument("-o", "--output")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.list:
        for k, v in VENUES.items():
            print(f"{k:9} {v}")
        return 0
    if not args.source or not args.to:
        ap.error("give the paper's main .tex and --to VENUE")
    src = Path(args.source)
    if not src.is_file():
        print(f"{src}: file not found", file=sys.stderr)
        return 2
    try:
        paper = read_paper(src)
    except (ValueError, UnicodeDecodeError) as e:
        print(f"{src}: {e}", file=sys.stderr)
        return 2
    folder = src.resolve().parent
    out = Path(args.output) if args.output else folder.parent / f"{folder.name}-{args.to}"
    if out.exists() and any(out.iterdir()) and not args.force:
        print(f"{out} already exists and is not empty (use --force or -o).", file=sys.stderr)
        return 2
    shutil.copytree(folder, out, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns(".meowtex-aux", "*.aux", "*.log", "*.bbl", "*.blg",
                                                  "*.out", "*.fls", "*.fdb_latexmk", src.stem + ".pdf"))
    text, changes = write_paper(paper, args.to)
    (out / src.name).write_text(text, encoding="utf-8")
    todo = paper["notes"] + TODO[args.to]
    if paper["kind"] in TWO_COLUMN and args.to not in TWO_COLUMN:
        todo.append("One column now: wide tables and figures may need resizing.")
    if args.to in TWO_COLUMN and paper["kind"] not in TWO_COLUMN:
        todo.append("Two columns now: check that tables and figures fit \\columnwidth (or use figure*).")
    result = {"ok": True, "from": paper["kind"], "to": args.to, "main": str(out / src.name),
              "title": paper["title"], "authors": [a["name"] for a in paper["authors"]],
              "keywords": len(paper["keywords"]), "changes": changes, "todo": todo}
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(f"{paper['kind']} → {args.to}: {out / src.name}")
        print(f"  {len(paper['authors'])} authors, {len(paper['keywords'])} keywords"
              + (", acknowledgements" if paper["ack"] else ""))
        for c in changes:
            print(f"  changed: {c}")
        for t in todo:
            print(f"  to do: {t}")
        print(f"Next: scripts/compile.py {out / src.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
