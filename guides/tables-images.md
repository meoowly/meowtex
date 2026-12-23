# Guide: tables and images

## Tables

Always `booktabs`, no vertical rules:

```latex
\begin{table}[htbp]
  \centering
  \caption{Sales by region.}\label{tab:sales}
  \begin{tabular}{l S[table-format=4.1] S[table-format=+2.1]}
    \toprule
    Region & {Sales (k€)} & {Change (\%)} \\
    \midrule
    North  & 1340.5 & +2.3 \\
    South  &  910.0 & -1.8 \\
    \bottomrule
  \end{tabular}
\end{table}
```

- `S` columns (siunitx) align on the decimal marker and print it for the
  language (a comma in Spanish). Write numbers with a point in the code.
- A table caption goes **above**; a figure caption, **below**.
- Long text in cells: `tabularx` with `X` columns
  (`\begin{tabularx}{\linewidth}{l X X}`).
- Table longer than a page: `longtable` (header with `\endhead`).
- Many columns: `\small`, or `\resizebox{\linewidth}{!}{...}` as a last
  resort.
- Highlight what matters with `\textbf`, not with background colours.

## Images

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.8\linewidth]{figures/overview.pdf}
  \caption{Overview of the system.}\label{fig:overview}
\end{figure}
```

- Formats: PDF for vector graphics, PNG for screenshots, JPG for photos.
  pdfLaTeX does not accept SVG or WebP: convert them first.
- Relative width (`\linewidth`), never in centimetres.
- Two images side by side: two `minipage`s of `0.48\linewidth` inside one
  `figure`, each with its own `\caption` if needed.
- Always refer to it in the text: "as figure~\ref{fig:overview} shows".

## Tables from data

With a CSV, Excel (`.xlsx`) or JSON file, or a table pasted in the message
(save it as a CSV), generate the table or the [chart](#charts) and never copy
numbers by hand. Start with `--info`: it describes the data in a few hundred
bytes, so there is no need to print the file.

```bash
python3 <skill>/scripts/table.py sales.csv --info     # rows, columns, kinds, ranges: read this, not the file
python3 <skill>/scripts/table.py sales.csv --caption "Sales by region" --label tab:sales --total -o table.tex
```

It detects the separator (`,` `;` tab) and whether numbers use a decimal
comma or point, aligns numeric columns with `S`, evens out the decimals of
each column and escapes `&`, `%`, `_` or quotes. Useful options:
`--columns A,B`, `--decimals N`, `--sheet NAME` (Excel), `--long`
(`longtable`, needs `\usepackage{longtable}`), `--position H`. Put it in the
document with `\input{table}`.

## Charts

For data charts use `pgfplots` with `\usepackage{meowtex-charts}`: it
inherits the document font, uses the palette (`mtxPrimary`, `mtxAccent`,
`mtxSeries3`…`mtxSeries6`) and prints numbers with the language's decimal
marker. The quickest way is to generate it:

```bash
python3 <skill>/scripts/chart.py sales.csv --type bars --ylabel "Thousands of €" --caption "Sales" -o chart.tex
```

Load `\usepackage{meowtex-charts}` in the preamble and put the chart in the
document with `\input{chart}`. `--x COL` and `--y A,B` choose
the columns, `--labels` prints the values and `--error A,B` adds error bars.

| Message | Type |
|---|---|
| Compare categories | `bars` (`bars-h` if the names are long) |
| Composition by category | `stacked` |
| Actual against target | `combo` (first series as bars, the rest as lines) |
| Change over time | `lines` (`area` if they add up) |
| Values that change in jumps (rates, tariffs) | `steps` |
| Measurements with uncertainty | `lines` or `bars` with `--error COL` |
| Distribution of one variable | `histogram` (`--bins N`) |
| Compare distributions between groups | `boxplot` |
| Relationship between two measures | `scatter` |
| Relationship with a third measure | `bubble` (`--size COL`) |
| Intensity in a table (day × hour…) | `heatmap` |
| Parts of a whole, up to 6 | `pie` or `donut` (total in the centre) |
| Profile across several dimensions | `radar` (`--max N` sets the scale) |

By hand, each style is an axis key:

```latex
\begin{tikzpicture}
  \begin{axis}[mtx/lines, xtick=data, xlabel={Year}, ylabel={Revenue (M€)}]
    \addplot coordinates {(2022,4.1) (2023,4.8) (2024,5.6)};
    \addplot coordinates {(2022,3.9) (2023,4.0) (2024,4.4)};
    \legend{Revenue, Costs}
  \end{axis}
\end{tikzpicture}
```

Styles: `mtx/bars`, `mtx/bars-h`, `mtx/stacked`, `mtx/combo` (with
`\addplot[mtx/bar]` for the bar series), `mtx/lines`, `mtx/steps`,
`mtx/area`, `mtx/scatter`, `mtx/bubble`, `mtx/histogram`, `mtx/boxplot`
(with `\addplot[mtx/box=colour, boxplot prepared={…}]`), `mtx/heatmap` and
`mtx/errors` for error bars. Pie, donut and radar are drawn in TikZ:
generate them with `chart.py`. Always check: axes with units, a legend that
does not cover data, 6 series at most and no 3D or shadows. Gallery in
`examples/charts/`.
