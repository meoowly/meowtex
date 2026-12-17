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

## Gráficos

Para gráficos de datos usa `pgfplots`: hereda la fuente del documento y se
ve nítido a cualquier tamaño. Colores de la paleta: `mtxPrimario`,
`mtxAcento`, `mtxGris`. Ejemplo en `templates/poster/main.tex`.
