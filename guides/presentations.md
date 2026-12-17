# Guía: presentaciones (Beamer)

Plantilla `presentation` (16:9, tema `meowtex`, Latin Modern Sans).

## Contenido

- Una idea por diapositiva; el título de la diapositiva la resume
  («Las ventas crecen en el sur», mejor que «Ventas»).
- Máximo 5–6 líneas o viñetas, con frases cortas. El detalle va en lo que se
  dice, no en la diapositiva.
- Calcula 1–2 minutos por diapositiva.
- Estructura: título → agenda (si dura más de 10 min) → contenido por
  secciones → conclusiones → preguntas.

## Elementos

```latex
\begin{frame}{Título}
  \begin{columns}[T]
    \column{0.5\textwidth} Texto
    \column{0.5\textwidth} \includegraphics[width=\linewidth]{fig.pdf}
  \end{columns}
\end{frame}
```

- Bloques: `block`, `alertblock`, `exampleblock`.
- Revelar por partes: `\pause` o `\item<2->`; con moderación.
- Código: `\begin{frame}[fragile]` y `\usepackage{meowtex-code}`.
- Diagramas: `meowtex-diagrams` funciona igual que en un documento.
- Paleta: `\usetheme[color=NOMBRE]{meowtex}` con cualquiera de las 13 paletas
  (`blue`, `slate`, `teal`, `wine`, `blues`…; lista en `docs/reference.md`).

## Versión para imprimir

`\documentclass[handout]{beamer}` junta las pausas en una sola diapositiva;
útil para repartir.
