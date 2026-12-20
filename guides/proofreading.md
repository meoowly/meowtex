# Proofreading and the final check

Five tools, from cheapest to most thorough. None of them needs the PDF to
be read into the conversation.

| Tool | What it finds | Cost |
|---|---|---|
| `review.py --json --level warning` | LaTeX mistakes, references, citations, statistics | local, instant |
| `grammar.py --json` | spelling, grammar and style in the document's language | needs a LanguageTool server |
| `bib.py coverage --json` | how sources are cited: missing, unused or duplicated entries, uncited sections, age | local, instant |
| `review.py --final` | what must not leave the authors | compiles (cached) |
| `qa.py --json --render DIR` | what the eye sees: text off the page or overlapping, lines past the margin, blurry images, gaps, stranded headings | compiles (cached), one 20 dpi render |

## Spelling and grammar (`scripts/grammar.py`)

Only the prose goes to LanguageTool: commands, maths, code, comments,
`\ref` and `\cite` are sent as markup it skips, so LaTeX is never flagged.
The language comes from `language=` (or `--language es`, `en-GB`, `pt-BR`).

```bash
python3 <skill>/scripts/grammar.py <folder>/main.tex --json
```

- **Server.** `--server URL`, else `$LANGUAGETOOL_URL`, else
  `http://localhost:8081`. Exit code 3 means there is none: offer to start
  one (`docker run -d -p 8081:8010 erikvl87/languagetool`) or, **only if the
  person agrees and the document is not confidential**, `--public`, which
  sends the text to api.languagetool.org.
- **Names and terms** that are right go in `meowtex-words.txt` next to the
  document, one per line; they are never reported again.
- **Reading the result.** `findings` gives file, line, the text, up to three
  fixes and the rule; at most 6 per rule (`more` counts the rest). Fix
  real mistakes; a rule that only produces noise for this text goes to
  `--disable RULE_ID`. `--picky` adds style suggestions: only when asked.
- Apply fixes with targeted edits at the given lines; do not rewrite
  paragraphs the person did not ask to change.

## Final check (`review.py --final`)

For a version that leaves for good: a submission, a deposit, a client's
copy. Deliver only with `"ready": true`.

```bash
python3 <skill>/scripts/review.py <folder>/main.tex --final --json --level warning \
        [--pages 10] [--words 8000] [--anonymous]
```

- **Errors:** `??` or `[?]` in the PDF, `TODO`/`FIXME`, unresolved
  transcription marks, draft settings (`watermark=`, `draft`, `\todo`),
  page or word limits, and with `--anonymous` (blind review) authors,
  e-mails, `\thanks` and acknowledgements.
- **Warnings:** acronyms used before they are spelt out as
  "Full Name (ABC)", and figures or tables the text never cites.
- Take the limits from the call for papers or the brief; ask for them when
  the person mentions a submission but not the limits.
- An acronym everybody in the field knows can stay as it is; add
  `% review: ignore` at the end of its first line to silence it.

## Visual check (`scripts/qa.py`)

`qa.py` looks at the PDF as a reader would, page by page, without anyone
reading it:

- **error**: text off the paper, text overlapping other text (chart labels,
  TikZ nodes), fonts not embedded.
- **warning**: lines past the margin, with their page and source lines;
  bitmap (Type 3) fonts; images below `--dpi` (150 by default, use 300 for
  print); a heading left at the foot of a page.
- **note**: a page left half empty before one that is not a chapter start
  (usually a float that did not fit), blank pages, and loose lines with
  `--underfull`.

The score starts at 100 and loses 10 per error, 4 per warning and 1 per
note. `--render DIR` writes a 60 dpi image of each page with an error or
warning, and only those. That is the cheap way to see a problem: never
render or read the whole document to look for layout faults.

Typical fixes:

- Overlapping chart labels: shorter names, `--width`, or fewer ticks.
- Lines past the margin: `\url{}` for addresses, `\allowbreak`, or
  rephrase.
- A half-empty page: a smaller float, `[tbp]` placement, or moving the
  float earlier in the source.
- A stranded heading: remove the manual `\newpage` or `\clearpage` that
  causes it.

