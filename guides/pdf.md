# Guide: PDF archiving, accessibility and operations

## When compiling: PDF/A and tagged PDF

| Request | `compile.py` option |
|---|---|
| "to deposit the thesis", "for archiving", "PDF/A" | `--pdfa` (PDF/A-2b; also `--pdfa 1b`, `2u`, `3b`, `3u`) |
| "accessible", "for screen readers", "tagged PDF" | `--tagged` |

```bash
python3 <skill>/scripts/compile.py thesis/main.tex --pdfa
python3 <skill>/scripts/compile.py report/main.tex --pdfa --tagged
```

- They work with modern LaTeX (`\DocumentMetadata`), without changing the
  `.tex`. The PDF language is taken from `language=`.
- If the document already starts with its own `\DocumentMetadata`, it is
  kept.
- With `--pdfa`, the JSON result has `pdfa` warnings when a font is not
  embedded. For an official deposit, recommend validating it with veraPDF.
- `--tagged` is **experimental** in LaTeX. In TeX Live 2023 it works with
  `report`, `article-2col`, `book`, `one-pager`, `letter`, `cover-letter`,
  every CV, `certificate`, `poster` and `cheatsheet-exam`. It fails with
  `tcolorbox` boxes and with some classes (`exam`, `notes`, `homework`,
  `thesis`, `apa`, `ieee-article`, `invoice`, `lab-report`, Beamer): the
  compiler explains it. If the person absolutely needs it, remove the boxes
  or deliver it untagged and say so.
- Fillable forms do not support `--pdfa` or `--tagged`.

## Afterwards: `scripts/pdf.py`

| Request | Command |
|---|---|
| Merge several PDFs | `pdf.py merge a.pdf b.pdf c.pdf -o all.pdf` |
| Take out some pages | `pdf.py extract thesis.pdf 1-3,7,10-z -o excerpt.pdf` |
| One PDF per page (or per block) | `pdf.py split book.pdf [--every 10] [-o folder]` |
| Rotate pages | `pdf.py rotate scan.pdf 90 [--pages 2,4]` |
| Reduce the size (for email or upload) | `pdf.py compress report.pdf [--quality screen\|ebook\|printer\|high] [--web]` |
| Add a password | `pdf.py protect contract.pdf --password X [--no-print] [--no-copy] [--no-modify]` |
| Remove the password (knowing it) | `pdf.py unprotect contract.pdf --password X` |
| "DRAFT", "COPY" on a finished PDF | `pdf.py stamp report.pdf --text DRAFT [--color red]` |
| Turn a PDF that does not come from LaTeX into PDF/A | `pdf.py pdfa document.pdf` |
| Pages, size, whether it is encrypted or tagged | `pdf.py info document.pdf` |

- The output never overwrites the input: by default it is
  `<name>-<operation>.pdf` next to the original.
- Pages: `1-3,7` · `5-z` (z is the last one) · `r1` (the last), `r2` (the
  one before).
- `compress`: `ebook` (150 dpi) is almost always fine; `screen` (72 dpi) for
  email; `printer` or `high` if it will be printed. If it cannot make it
  smaller, it returns a losslessly optimised copy and says so. `--web` makes
  the first page show sooner when opened from the internet.
- `protect` uses AES-256. With restrictions (`--no-…`) it generates a
  different owner password and shows it: give it to the person, because
  without it the restrictions cannot be removed. Passwords do not appear in
  the process list; they can also be given in `MEOW_PDF_PASSWORD`.
- For your own LaTeX document, a watermark at compile time
  (`watermark=DRAFT`) is better than `stamp`: it sits under the text and
  cannot be removed like a layer. `stamp --below` puts it behind the content.
- Never remove the password from a PDF that the person does not say is
  theirs or that they have the right to open.

It needs `qpdf` (everything except `compress` and `pdfa`) and Ghostscript
(`compress`, `pdfa`). If one is missing, the script says how to install it.
`merge`, `extract` and `split` also work with poppler alone.
