# Guía: pósteres

Plantilla `poster` (`tikzposter` + `meowtex-poster`).

## Tamaño

| Uso | Opciones de clase |
|---|---|
| Congreso europeo típico (A0 vertical) | `a0paper, portrait` |
| Congresos que piden horizontal | `a0paper, landscape` |
| Tamaño reducido o impresión en oficina | `a1paper` o `a2paper` |
| EE. UU. (48 × 36 in) | `a0paper, landscape` y ajusta con `\geometry{paperwidth=48in, paperheight=36in}` |

Pregunta siempre si la organización fija tamaño y orientación.

## Tipografía

A 25 pt de base: título ≈ 80 pt, encabezados de bloque ≈ 40 pt, texto
≈ 25–28 pt. Debe leerse a dos metros. Si tienes que bajar de 20 pt para que
quepa, sobra texto.

## Estructura

- Vertical: dos columnas (`\column{0.5}`); horizontal: tres.
- Recorrido de lectura: de arriba abajo por columnas.
- Bloques típicos: Introducción, Objetivos, Métodos, Resultados (el más
  grande), Conclusiones, Referencias (cortas), Agradecimientos.
- Un **mensaje principal** visible con `\destacado{…}`.
- Más figura y menos texto: 300–800 palabras en total.

## Figuras y diagramas

- Gráficos `pgfplots` con `width=0.9\linewidth` y líneas gruesas (2–3 pt).
- Diagramas de `meowtex-diagramas` y tablas pensadas para un artículo:
  envuélvelos en `\begin{escalado}[2.5] … \end{escalado}`.

## Comprobación

Mira la vista previa reducida: si sobra más de un 15 % de espacio abajo,
agranda figuras o añade un bloque; si no cabe, recorta texto. Columnas de
altura parecida.
