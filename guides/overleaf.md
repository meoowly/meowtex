# Overleaf and other editors

`scripts/export.py` packages a document so that it compiles without
meowTeX: the document's own files keep their folders, and only the meowTeX
packages it uses go next to the main file. Use it whenever the person will
keep working somewhere else (Overleaf, a cloud editor, a co-author's TeX
Live, a journal that wants the sources).

```bash
python3 <skill>/scripts/export.py <folder>/main.tex --json        # <folder>/main-overleaf.zip
python3 <skill>/scripts/export.py <folder>/main.tex --dir upload/ # loose files
```

The JSON gives `overleaf_compiler` (pdfLaTeX, XeLaTeX or LuaLaTeX),
`binary` (pictures and other non-text files) and `outside` (files read
from outside the document's folder, which are not copied: move them into
it and export again).

## Without the Overleaf connector

Deliver the zip and say: *New Project > Upload Project*, then set
*Menu > Compiler* to the value of `overleaf_compiler` if it is not pdfLaTeX.

## With the Overleaf connector

When the Overleaf tools are available (they create projects and files,
edit, change settings and compile; they cannot upload pictures or delete):

1. `export.py --dir` to a scratch folder.
2. Create the project, then one file per text file of the folder, with the
   same path. Do not read the `.sty` files into the conversation to check
   them; send them as they are.
3. Set the compiler (`overleaf_compiler`) and the main file.
4. Compile and read the result; fix errors in the local copy first, then
   send only the changed files.
5. If `binary` is not empty, the person uploads those files by hand: list
   them, with their paths.

Edits the person makes in Overleaf are theirs; to continue locally, ask for
*Menu > Download > Source* rather than overwriting the project.

## Limits

- Variants made with `--define` (answer keys, `clean` transcriptions):
  export each one with the same `--define`; the macro is then defined on
  the first line of the exported main file (`main-solutions-overleaf.zip`).
- PDF/A and tagged PDF (`--pdfa`, `--tagged`) are compile options, not
  part of the sources.
