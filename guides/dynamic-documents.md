# Guide: dynamic documents

Four tools for documents that change without being rewritten:

| Need | Tool |
|---|---|
| One document per person (certificates, letters, diplomas, labels) | `scripts/merge.py` + `meowtex-dynamic` |
| Two versions of the same file (student/teacher, short/long, internal/public) | `meowtex-dynamic` switches + `compile.py --define` |
| A PDF filled in on screen (registration, survey, application) | `meowtex-forms` |
| See what changed between two versions | `scripts/diff.py` |

## Fields and mail merge

1. Start from the `certificate` template or any document, and load the
   package:

   ```latex
   \usepackage{meowtex-dynamic}
   ```
2. Write `\field{column}` where each value goes. The name is the column
   header as it is ("Full name" → `\field{Full name}`). A field without a
   value shows as a grey box with its name, so gaps stand out when
   checking.
3. Put sample values in the preamble with `\fields{name=…, course=…}`, so
   the template compiles on its own and the layout can be checked.
4. Text that depends on the row:
   - `\iffield{grade}{with a grade of \field{grade}}{}` only if the cell has something.
   - `\iffieldis{mode}{online}{through the virtual campus}{}` compares the value.
   - Gender or forms of address: better a column with the word
     (`Mr`/`Ms`, `el alumno`/`la alumna`) than rules in LaTeX.
5. Generate the PDFs:

   ```bash
   python3 <skill>/scripts/merge.py main.tex people.csv --rows 1-2 --json       # a trial with a few rows
   python3 <skill>/scripts/merge.py main.tex people.csv --name "certificate-{surname}"
   python3 <skill>/scripts/merge.py main.tex clients.xlsx --sheet 2025 --merge   # a single PDF
   ```

   By default the PDFs go to `merge/` next to the template. `{n}` in
   `--name` is the row number. Values are escaped (`&`, `%`, `_`…); use
   `--latex` if the cells already contain LaTeX code. Keep `\field` out of the
   preamble when possible: then all the rows compile in one run and are split,
   many times faster.
6. Check at least the PDF of the longest row (name, course) and one of a
   row with empty cells. For the final run, `\usepackage[strict]{meowtex-dynamic}`
   makes an empty field stop the build instead of printing the grey box.

With `--merge`, each record starts on a new page and numbering goes back to
1. Do not use `\label` in the body with `--merge`: the labels would repeat.

## Switches: several versions of one file

```latex
\when{teacher}{Solution: $x = 2$.}
\whennot{teacher}{\vspace{3cm}}
\ifswitch{long}{extended version}{short version}
\begin{variant}{appendices}
  ... long block ...
\end{variant}
\begin{variant}{!appendices} The appendices are available on request. \end{variant}
```

They are turned on in the document (`\switchon{teacher}`) or when
compiling, without touching the file:

```bash
python3 <skill>/scripts/compile.py main.tex --define teacher --name main-teacher
```

The body of `variant` is read as an argument: it cannot contain `\verb` or
`lstlisting`. For blocks with code, put the code in another file and use
`\when{name}{\input{block}}`.

## Fillable PDF forms

`form` template. Fields go inside `\begin{form}`:

```latex
\usepackage{meowtex-forms}
...
\begin{form}
\formsection{Personal details}
\textfield[width=0.485\linewidth, required]{firstname}{First name}\hfill
\textfield[width=0.485\linewidth]{lastname}{Last name}\par
\areafield[lines=3, help={500 characters at most.}]{comments}{Comments}\par
\radiofield{mode}{Mode}{In person, Online}\par
\menufield[width=0.5\linewidth]{course}{Course}{Python, Statistics, R}\par
\checkfield[required]{privacy}{I accept the privacy policy.}\par
\formbuttons
\end{form}
```

- The first argument is the field's internal name: short, without spaces
  and unique. It is what a program that processes the answers reads.
- For several fields on one line, the widths must add up to less than
  `\linewidth`; separate them with `\hfill` and end the line with `\par`.
- Version to print and fill in by hand: `--define printable` (or the
  `printable` option). It draws the same boxes and circles without
  interactive fields.
- The fields work in Acrobat, Firefox, Chrome, Edge, Evince and Okular.
  Some simple viewers (email previews, phones) show the PDF without letting
  you type: mention it if the form will be sent by email.

## PDF with tracked changes

```bash
python3 <skill>/scripts/diff.py version1.tex version2.tex             # version2-diff.pdf
python3 <skill>/scripts/diff.py main.tex --git HEAD~3 -o changes.pdf  # against a commit
```

Additions are underlined in the document colour and deletions struck
through in red. It follows `\input` and `\include`. It needs `latexdiff`; if
it is missing, the script says so and how to install it. If the PDF does
not compile, the difference `.tex` is kept for review (`--keep` always keeps
it). Changes inside very large formulas or tables are marked by blocks.
