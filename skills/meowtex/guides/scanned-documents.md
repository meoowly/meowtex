# Guide: from scans, photos or handwriting to LaTeX

For handwritten notes, photos of a whiteboard, scanned PDFs or paper
documents that have to become LaTeX. You read the images; the scripts
prepare the pages, split the work into batches and keep track of what is
left. If you cannot view images, say so instead of transcribing: these
files have no text to extract.

## 1. Prepare

For a PDF, run `python3 <skill>/scripts/source.py outline FILE` before
anything else. If it has a text layer it is digital, and
`guides/source-documents.md` reads it for a fraction of the cost.

```bash
python3 <skill>/scripts/transcribe.py prepare notes.pdf --profile notes --halves
python3 <skill>/scripts/transcribe.py prepare photo1.jpg photo2.jpg --profile general --language en
```

| Profile | For | Batch |
|---|---|---|
| `general` | Printed or typewritten text | 5 pages |
| `notes` | Handwritten notes, whiteboards | 3 |
| `math` | Exercises, proofs, formulas | 3 |
| `business` | Reports, invoices, tables with figures | 5 |
| `legal` | Contracts, minutes, deeds: literal text | 4 |

- `--halves` (handwriting and small print) also saves the top and bottom
  half of each page (`pNNNa`, `pNNNb`) at the same resolution: look at them
  instead of the whole page.
- `--dpi 200` if the writing is very small; `--gray` reduces the size of
  the images of black-and-white documents.
- If the PDF has digital text, it is saved in `pages/pNNN.txt`. Read it
  first (text costs far less than an image) and use it as a draft; look at
  the image to check formulas, tables and accents, which often come out
  wrong in that layer. If **every** page has text, the PDF is digital: use
  `scripts/source.py` instead (see `guides/source-documents.md`).

It creates `<name>-latex/` with `pages/`, `parts/batch-NN.tex` (one per
batch, with the profile rules and the list of images), `main.tex` and
`manifest.json`.

## 2. Transcribe batch by batch

```bash
python3 <skill>/scripts/transcribe.py status notes-latex
```

gives the next batch and its images. For each batch:

1. Look at the batch images (the halves, if there are any) and read the
   rules at the top of `parts/batch-NN.tex`.
2. Write the transcription in that file, below each `\originalpage{n}`.
   Delete the line `% meowtex: pending` when you finish.
3. Compile now and then (`compile.py main.tex`) so that errors do not pile up.

Do not do more than one batch per step: with many pages at once, details
get lost. If the person is in a hurry, tell them how many batches there are
and keep them posted.

### Rules for every profile

- **Faithfulness:** transcribe what is there. Do not summarise, complete or
  "correct" figures or steps of a calculation. If something looks like a
  mistake in the original, transcribe it and add
  `\transcribernote{error in the original?}`.
- **Doubts:** `\doubtful{text}` for an uncertain reading; `\unreadable` or
  `\unreadable[guess]` for what cannot be read. Better to mark too much than
  to invent.
- **Structure:** headings → `\section`; lists → `itemize`/`enumerate`;
  boxes → `note`/`warning`; tables → `booktabs`; footnotes of the original →
  `\footnote`.
- **Figures:** if the original has a drawing or a photo, crop it from the
  page and link it:

  ```bash
  pdftoppm -r 200 -f 3 -l 3 -x 300 -y 900 -W 1000 -H 700 -png -singlefile original.pdf figures/fig3
  ```

  (coordinates in pixels at that dpi). A simple diagram (flowchart, tree,
  graph) can be redrawn with `meowtex-diagrams`: see `guides/diagrams.md`.
- **Crossed-out text:** left out; if it matters (minutes, a contract),
  `\struckout{…}`.
- **Signatures and stamps:** `[Signature]`, `[Stamp: text]`. Never
  reproduce them.

## 3. Review and deliver

1. `transcribe.py status` must say that no batch is left.
2. Compile the working version and look at the preview next to the original
   images, page by page (the "p. n" notes in the margin help).
3. `review.py main.tex` lists every unresolved `\doubtful` and `\unreadable`.
   Resolve what you can by looking at the image again and show the rest to
   the person: they are the one who can read their handwriting.
4. In `business`, check that the table totals add up.
5. Final version, without marks:

   ```bash
   python3 <skill>/scripts/compile.py main.tex --define clean --name final
   ```

Deliver `final.pdf` and the sources, packed so that they compile anywhere
(`export.py main.tex --define clean`). Say how many doubtful
readings are left and where, if any.
