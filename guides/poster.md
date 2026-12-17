# Guide: posters

`poster` template (`tikzposter` + `meowtex-poster`).

## Size

| Use | Class options |
|---|---|
| Typical European conference (A0 portrait) | `a0paper, portrait` |
| Conferences that ask for landscape | `a0paper, landscape` |
| Smaller size or office printing | `a1paper` or `a2paper` |
| US (48 × 36 in) | `a0paper, landscape` and adjust with `\geometry{paperwidth=48in, paperheight=36in}` |

Always ask whether the organisers set the size and orientation.

## Type

With a 25 pt base: title ≈ 80 pt, block headings ≈ 40 pt, text
≈ 25–28 pt. It must be readable from two metres. If you have to go below
20 pt to make it fit, there is too much text.

## Structure

- Portrait: two columns (`\column{0.5}`); landscape: three.
- Reading path: top to bottom, column by column.
- Typical blocks: Introduction, Objectives, Methods, Results (the largest),
  Conclusions, References (short), Acknowledgements.
- One visible **main message** with `\keyresult{…}`.
- More figures, less text: 300–800 words in total.

## Figures and diagrams

- `pgfplots` charts with `width=0.9\linewidth` and thick lines (2–3 pt).
- `meowtex-diagrams` diagrams and tables designed for a paper: wrap them
  in `\begin{scaled}[2.5] … \end{scaled}`.

## Check

Look at the reduced preview: if more than 15 % of the space is left at the
bottom, enlarge figures or add a block; if it does not fit, cut text.
Columns of similar height.
