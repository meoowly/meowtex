# Guide: long documents (reports, theses, books)

A document of more than five pages generated in one go tends to have the
same flaws. Go through this list **before compiling** and again on the
preview.

## Typical flaws and how to avoid them

1. **Everything in bullets.** Lists are for parallel items (requirements,
   steps). Ideas, arguments and conclusions go in paragraphs, because a list
   drops the reasoning that joins them.
2. **Cloned sections.** Not every section needs the same "paragraph + list +
   table". Let the content of each one decide its form, and add a figure, a
   table or a `note` box only when it says something the prose does not.
3. **`\newpage` everywhere.** Let LaTeX paginate. `\chapter` already starts
   a page; use `\clearpage` only before appendices or the bibliography.
4. **Huge or pinned figures.** Width between `0.6\linewidth` and
   `0.85\linewidth`; placement `[htbp]`, never `[H]` unless essential. Refer
   to them with `\ref`, not with "the figure below".
5. **Fixed sizes.** Use `\linewidth`, `\textwidth`, `em`; not `15cm`.
6. **Tables that overflow.** With long text, `tabularx` and `X` columns;
   with many columns, `\small` or a rotated page with `landscapepage`.
7. **Indent after an equation.** If the paragraph continues the same
   sentence, start the next line without leaving a blank line.
8. **Widows and orphans.** `meowtex` already penalises them; if some are
   left, rewrite a sentence rather than forcing breaks.
9. **Unescaped characters.** `%` silently cuts the line; `&` and `_` break
   the build. Check figures ("50 %"), URLs and file names.
10. **Straight quotes.** Write «» in Spanish, “” in English (or use
    `\enquote{}`, which follows the language).

## Book

For a book use the `book` template: two-sided `book` class, with
`\frontmatter` (title page, copyright, dedication, contents and preface
with roman numerals), `\mainmatter` (parts and chapters) and `\backmatter`.
Running heads show the chapter on even pages and the section on odd pages.
Put each chapter in its own file and use `\include`, which also lets you
compile only some of them with `\includeonly{…}`.

## Recommended structure

| Document | Structure |
|---|---|
| Report | Executive summary → Introduction → Analysis (2–4 sections) → Conclusions and recommendations → Appendices |
| Thesis | Title page → Abstract (in both languages if required) → Contents → Introduction → State of the art → Methodology → Results → Discussion → Conclusions → Bibliography → Appendices |
| Book | Optional parts → chapters of similar length → index if it is technical |

In a thesis or a book, each chapter opens by saying what it covers, and a
thesis chapter closes with a summary paragraph. In a report, each section
opens with its main point.

## Check before delivering

- [ ] `compile.py` without undefined reference or citation warnings.
- [ ] No lines in the margin (`overfull` warnings).
- [ ] Contents, figures and tables numbered and referred to in the text.
- [ ] No nearly empty page because of a figure that did not fit.
- [ ] No sample text from the template left.
