#!/usr/bin/env python3
"""meowTeX · spelling, grammar and style of a LaTeX document with LanguageTool,
in the document's own language (Spanish, English, Portuguese, French,
German, Italian, Catalan, Russian... about 30 languages).

  scripts/grammar.py main.tex                     # local server (default)
  scripts/grammar.py main.tex --json              # one line for agents
  scripts/grammar.py main.tex --server http://lt.example.org
  scripts/grammar.py main.tex --public            # LanguageTool's public API

Only the prose is sent: commands, maths, code, comments and references are
sent as markup that LanguageTool skips (maths reads as "X", references and
citations as "1"), so it does not flag LaTeX as mistakes. Every finding
points to its file and line.

Server: --server, else $LANGUAGETOOL_URL, else http://localhost:8081. Start
a local one with Docker (docker run -d -p 8081:8010 erikvl87/languagetool)
or Java (java -cp languagetool-server.jar org.languagetool.server.HTTPServer
--port 8081). --public sends the text to api.languagetool.org: ask the
person first, and never for confidential documents.

Options:
  --language CODE     es, en-GB, pt-BR... (default: from the document; "auto" lets LT guess)
  --words FILE        words that are right (names, terms), one per line
                      (default: meowtex-words.txt next to the document, if any)
  --disable IDS       LanguageTool rule ids to skip, comma separated
  --picky             also style suggestions (LanguageTool's "picky" level)
  --json              one line of JSON: findings grouped and capped per rule
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from review import document_language, load, parse  # noqa: E402

PUBLIC = "https://api.languagetool.org"
CHUNK = 18000        # characters per request (the public API takes 20 KB)
PER_RULE = 6         # findings kept per rule in --json (the rest are counted)
# LanguageTool codes for meowTeX's language= values (the variant decides spelling)
CODES = {"en": "en-US", "british": "en-GB", "es": "es", "pt": "pt-PT", "brazilian": "pt-BR",
         "fr": "fr", "de": "de-DE", "it": "it", "ca": "ca-ES", "gl": "gl-ES", "nl": "nl",
         "pl": "pl-PL", "ru": "ru-RU", "uk": "uk-UA", "el": "el-GR", "sv": "sv", "da": "da-DK",
         "ar": "ar", "fa": "fa", "zh": "zh-CN", "ja": "ja-JP", "ro": "ro-RO", "sk": "sk-SK",
         "sl": "sl-SI", "eo": "eo", "ga": "ga-IE", "ta": "ta-IN", "tl": "tl-PH", "km": "km-KH",
         "be": "be-BY", "br": "br-FR", "ast": "ast-ES"}
# Rules that only see the gaps left by the markup
OFF = ["WHITESPACE_RULE", "COMMA_PARENTHESIS_WHITESPACE", "CONSECUTIVE_SPACES",
       "EN_QUOTES", "TYPOGRAFISCHE_ANFUEHRUNGSZEICHEN", "ES_QUOTES", "FRENCH_WHITESPACE"]
ESCAPED = {"\\%": "%", "\\&": "&", "\\_": "_", "\\#": "#", "\\$": "$", "\\{": "{", "\\}": "}"}
SAME_AS_TEXT = re.compile(r"\\(?:[A-Za-z]*ref|[A-Za-z]*cite[A-Za-z]*|num|SI|si|qty)\b")


def annotate(f) -> list[dict]:
    """The body of one file as LanguageTool "annotation" items: prose as text,
    everything else as markup with what it reads like."""
    t, m = f.text, f.mask
    items: list[dict] = []
    i, n = f.body_start, len(t)

    def markup(s: str, reads: str = ""):
        if items and "markup" in items[-1] and items[-1].get("interpretAs", "") == "" and not reads:
            items[-1]["markup"] += s
        else:
            items.append({"markup": s, "interpretAs": reads} if reads else {"markup": s})

    while i < n:
        kind = m[i]  # newlines always count as prose
        j = i + 1
        while j < n and m[j] == kind:
            j += 1
        chunk = t[i:j]
        if kind == "t":
            # braces and ~ are TeX syntax inside the prose
            for piece in re.split(r"([{}~]|``|'')", chunk):
                if not piece:
                    continue
                if piece in "{}":
                    markup(piece)
                elif piece == "~":
                    markup(piece, " ")
                elif piece in ("``", "''"):
                    markup(piece, '"')
                elif items and "text" in items[-1]:
                    items[-1]["text"] += piece
                else:
                    items.append({"text": piece})
        elif kind == "m":
            markup(chunk, "X")
        elif kind == "a" and chunk in ESCAPED:
            markup(chunk, ESCAPED[chunk])
        elif kind == "a" and SAME_AS_TEXT.match(chunk):
            markup(chunk, "1")
        elif "\n\n" in chunk.replace(" ", ""):
            markup(chunk, "\n\n")
        else:
            markup(chunk)
        i = j
    return items


def chunks(items: list[dict]) -> list[tuple[int, list[dict]]]:
    """Requests of at most CHUNK characters, cut at paragraph breaks, with the
    offset of each one in the file (LanguageTool counts text and markup)."""
    out, cur, start, size, pos = [], [], 0, 0, 0
    for it in items:
        length = len(it.get("text", it.get("markup", "")))
        breaks = "\n\n" in it.get("text", "") or it.get("interpretAs") == "\n\n"
        if cur and size + length > CHUNK and breaks:
            out.append((start, cur))
            cur, start, size = [], pos, 0
        cur.append(it)
        size += length
        pos += length
    if any("text" in it and it["text"].strip() for it in cur):
        out.append((start, cur))
    return out


def check(server: str, language: str, items: list[dict], disabled: list[str], picky: bool) -> list[dict]:
    form = {"data": json.dumps({"annotation": items}, ensure_ascii=False), "language": language,
            "disabledRules": ",".join(OFF + disabled)}
    if picky:
        form["level"] = "picky"
    req = urllib.request.Request(server.rstrip("/") + "/v2/check",
                                 data=urllib.parse.urlencode(form).encode(),
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8")).get("matches", [])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Spelling and grammar of a LaTeX document with LanguageTool.")
    ap.add_argument("document")
    ap.add_argument("--server")
    ap.add_argument("--public", action="store_true", help="use api.languagetool.org (the text leaves the machine)")
    ap.add_argument("--language")
    ap.add_argument("--words")
    ap.add_argument("--disable", default="")
    ap.add_argument("--picky", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    tex = Path(args.document)
    if tex.is_dir():
        tex = tex / "main.tex"
    if not tex.is_file():
        print(f"meowTeX: {tex} does not exist.", file=sys.stderr)
        return 2
    server = PUBLIC if args.public else (args.server or os.environ.get("LANGUAGETOOL_URL")
                                         or "http://localhost:8081")
    sources = load(tex, [], set())
    for f in sources:
        parse(f, [])
    lang = args.language or document_language(sources[0].text)
    code = CODES.get(lang, lang)
    words_file = Path(args.words) if args.words else tex.parent / "meowtex-words.txt"
    known = set()
    if words_file.is_file():
        known = {w.strip().lower() for w in words_file.read_text(encoding="utf-8").splitlines()
                 if w.strip() and not w.startswith("#")}
    disabled = [d.strip() for d in args.disable.split(",") if d.strip()]

    found = []
    try:
        for f in sources:
            for base, items in chunks(annotate(f)):
                for mt in check(server, code, items, disabled, args.picky):
                    pos = base + f.body_start + mt["offset"]
                    bad = f.text[pos:pos + mt["length"]]
                    if bad.lower() in known:
                        continue
                    found.append({"file": os.path.relpath(f.fpath, tex.parent), "line": f.line(pos),
                                  "bad": bad, "message": mt.get("message", ""),
                                  "fix": [r["value"] for r in mt.get("replacements", [])[:3]],
                                  "rule": mt.get("rule", {}).get("id", "")})
    except (urllib.error.URLError, OSError) as e:
        print(f"meowTeX: no LanguageTool server at {server} ({getattr(e, 'reason', e)}).\n"
              "Start one: docker run -d -p 8081:8010 erikvl87/languagetool\n"
              "or ask the person whether the text may go to the public service (--public).",
              file=sys.stderr)
        return 3

    if args.json:
        per, kept = {}, []
        for x in found:
            per[x["rule"]] = per.get(x["rule"], 0) + 1
            if per[x["rule"]] <= PER_RULE:
                kept.append(x)
        res = {"language": code, "server": "public" if args.public else server, "count": len(found),
               "findings": kept}
        more = {r: n - PER_RULE for r, n in per.items() if n > PER_RULE}
        if more:
            res["more"] = more
        print(json.dumps(res, ensure_ascii=False))
    else:
        print(f"== Language check ({code}): {len(found)} findings")
        for x in found:
            fix = f" → {' / '.join(x['fix'])}" if x["fix"] else ""
            print(f"  {x['file']}:{x['line']}: “{x['bad']}”{fix}  {x['message']} [{x['rule']}]")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
