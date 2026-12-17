# Guía: tablas e imágenes

## Tablas

Siempre `booktabs`, sin líneas verticales:

```latex
\begin{table}[htbp]
  \centering
  \caption{Ventas por región.}\label{tab:ventas}
  \begin{tabular}{l S[table-format=4.1] S[table-format=+2.1]}
    \toprule
    Región & {Ventas (k€)} & {Variación (\%)} \\
    \midrule
    Norte  & 1340.5 & +2.3 \\
    Sur    &  910.0 & -1.8 \\
    \bottomrule
  \end{tabular}
\end{table}
```

- Columnas `S` (siunitx) alinean por la coma decimal y la muestran según el
  idioma (coma en español). Escribe los números con punto en el código.
- La leyenda de una tabla va **encima**; la de una figura, **debajo**.
- Texto largo en celdas: `tabularx` con columnas `X`
  (`\begin{tabularx}{\linewidth}{l X X}`).
- Tabla de más de una página: `longtable` (cabecera con `\endhead`).
- Muchas columnas: `\small` o `\resizebox{\linewidth}{!}{...}` como último recurso.
- Resalta lo importante con `\textbf`, no con colores de fondo.

## Imágenes

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.8\linewidth]{figuras/esquema.pdf}
  \caption{Esquema del sistema.}\label{fig:esquema}
\end{figure}
```

- Formatos: PDF para gráficos vectoriales, PNG para capturas, JPG para fotos.
  pdfLaTeX no admite SVG ni WebP: conviértelos antes.
- Ancho relativo (`\linewidth`), nunca en centímetros.
- Dos imágenes lado a lado: dos `minipage` de `0.48\linewidth` dentro de
  una `figure`, cada una con su `\caption` si hace falta.
- Cita siempre en el texto: «como muestra la figura~\ref{fig:esquema}».

## Tablas desde datos

Con un CSV, Excel (`.xlsx`) o JSON, genera la tabla en lugar de copiarla:

```bash
python3 scripts/table.py ventas.csv --leyenda "Ventas por región" --etiqueta tab:ventas --total -o tabla.tex
```

Detecta el separador (`,` `;` tabulador) y si los números usan coma o punto
decimal, alinea las columnas numéricas con `S`, iguala los decimales de cada
columna y escapa `&`, `%`, `_` o comillas. Opciones útiles: `--columnas`,
`--decimales`, `--larga` (`longtable`, necesita `\usepackage{longtable}`),
`--posicion H`.

## Gráficos

Para gráficos de datos usa `pgfplots` con `\usepackage{meowtex-charts}`:
hereda la fuente del documento, usa la paleta (`mtxPrimario`, `mtxAcento`,
`mtxSerie3`…`mtxSerie6`) y muestra los números con la coma decimal del
idioma. Lo más rápido es generarlo:

```bash
python3 scripts/chart.py ventas.csv --tipo barras --ylabel "Miles de €" --leyenda "Ventas" -o grafico.tex
```

| Mensaje | Tipo |
|---|---|
| Comparar categorías | `barras` (`barras-h` si los nombres son largos) |
| Composición por categoría | `apiladas` |
| Evolución en el tiempo | `lineas` (`area` si se suman) |
| Partes de un total, hasta 6 | `tarta` |
| Relación entre dos medidas | `dispersion` |

A mano, cada estilo es una clave del eje:

```latex
\begin{tikzpicture}
  \begin{axis}[mtx/lineas, xtick=data, xlabel={Año}, ylabel={Ingresos (M€)}]
    \addplot coordinates {(2022,4.1) (2023,4.8) (2024,5.6)};
    \addplot coordinates {(2022,3.9) (2023,4.0) (2024,4.4)};
    \legend{Ingresos, Gastos}
  \end{axis}
\end{tikzpicture}
```

Estilos: `mtx/barras`, `mtx/barras-h`, `mtx/apiladas`, `mtx/lineas`,
`mtx/dispersion`, `mtx/area`. Revisa siempre: ejes con unidades, leyenda que
no tape datos, como mucho 6 series y nada de 3D ni sombras. Galería en
`examples/charts/`.
