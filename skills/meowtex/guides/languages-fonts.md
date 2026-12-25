# Guide: languages, scripts and fonts

## Language

`language=` in `meowtex`, `meowtex-cv`, `meowtex-language`, `meowtex-exam`,
`meowtex-letter` or `meowtex-poster`:

`es, es-mx, en, en-gb, en-us, pt, pt-br, fr, de, it, ca, gl, eu, nl, pl, ru, uk, el, ar, he`
(or any babel name).

`es-mx` is Spanish as written in Mexico and most of Latin America: decimal
point (`1,250.50`), `$` before the amount in invoices, "Matrícula" in exams.
Use it when the person writes from Mexico or uses that number format.

It changes: hyphenation, dates (`\today`), "Figure/Table/Contents", theorem
names, pseudocode, exam and letter labels, the decimal separator of `\num`
and the quotes of `\enquote`.

Several languages: `secondary=en/fr` and, in the text,
`\begin{otherlanguage}{english} … \end{otherlanguage}` (single phrases:
`\foreignlanguage{english}{…}`).

## Engine

`compile.py` picks it on its own:

| Case | Engine |
|---|---|
| Latin alphabet with TeX fonts | pdfLaTeX |
| Cyrillic, Greek with a system font, CJK | XeLaTeX |
| Arabic, Hebrew (right to left) | LuaLaTeX |
| `% !TEX program = xelatex` on the first line | the one given |

## Fonts

| `font=` | Style | When |
|---|---|---|
| `lmodern` (default) | Latin Modern, the LaTeX classic | Whenever nothing else is required |
| `termes` | Times-like | APA, IEEE, style guides that ask for Times |
| `pagella` | Palatino-like | Books, humanities |
| `heros` | Helvetica-like | When sans serif is requested |
| System name, e.g. `{Noto Serif}` | Whatever it is | Scripts that Latin Modern does not cover |

Scripts and fonts that work: Cyrillic and Greek with `{DejaVu Serif}`;
Arabic with `{Noto Naskh Arabic}` or `{DejaVu Sans}`; Hebrew with
`{Noto Serif Hebrew}`; Chinese, Japanese and Korean with
`{Noto Serif CJK SC}` (or JP/KR). If empty boxes appear, the `glyph` warning
of `compile.py` says so: change the font.

Common symbols typed directly (≤ ≥ ≠ → × ° α β π ✓ ✗ ½ …) work with
pdfLaTeX. A character with no glyph (most emoji) no longer stops the build:
it is left out of the PDF and the `glyph` warning lists it, so replace it.

## Right to left

In Arabic and Hebrew avoid `tcolorbox` boxes and siunitx `S` columns: they
get misplaced. Use simple tables and text. In the preview, check the column
order of the tables and any numbers or Latin words inside a sentence.
