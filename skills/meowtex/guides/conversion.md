# Guide: converting Markdown and Word to LaTeX

```bash
python3 <skill>/scripts/convert.py input.(md|docx|odt|html) -o <folder>/ --json
```

It uses pandoc if it is installed; otherwise its built-in converter
(Markdown and `.docx`). Useful options: `--language es`, `--doc-class report`
(chapters), `--title-page` (title page and contents), `--citations apa`,
`--compile`.

A saved web page (`.html`) keeps only its article (`<article>` or `<main>`):
menus, footers, forms and share buttons are dropped. The JSON says what was
kept in `kept`; `--whole-page` converts everything.

## What it converts

- Headings (a single `#` at the start becomes the document title).
- YAML metadata (`title`, `author`, `date`, `lang`) or `.docx` properties.
- Lists, check boxes, tables (with `booktabs`), links, footnotes, formulas
  and Word equations.
- Images are copied to `img/` next to the output; images on the web are
  downloaded and formats LaTeX cannot read (GIF, WebP, SVG) are converted. An
  image that cannot be found or read becomes a grey placeholder box with a
  warning: the document still compiles.
- "Figure 3: …" and "Table 2. …" paragraphs next to an image or a table
  become real captions; numbers typed by hand in headings ("2.1 Method") are
  removed, since LaTeX numbers them.
- Dates like `2026-03-15` are written out in the document language.
- Code blocks with a language → `code`; `console` → `terminal`;
  `output` → `codeoutput`.
- `> [!NOTE]`, `> [!TIP]`, `> [!WARNING]` → `note`, `tip`, `warning` boxes.
- `::: theorem` and similar → `meowtex-math` environments.

## After converting, go over

1. **Title, author and date** in the preamble; if they are missing, ask for
   them or leave them empty.
2. **Template:** if the person wants a thesis, an APA paper or a report with
   a title page, copy the body into that template instead of delivering the
   generic document.
3. **Wide tables:** switch to `tabularx` or shrink them with `\small`.
4. **Images:** adjust widths (`width=0.7\linewidth`) if one dominates the page.
5. **Mermaid diagrams:** they stay as text in the output. Save each one as a
   `.mmd` file next to the document and include it with `\externaldiagram`
   (see `guides/diagrams.md`).
6. **`convert.py` warnings:** missing images (look for the placeholder
   boxes and ask for the files), ignored HTML.
7. Compile with `compile.py --preview` and check it like any other document.

Do not summarise or rewrite the content unless asked: the conversion must
keep the original text.
