# Guía: diagramas

Usa `\usepackage{meowtex-diagramas}` y sus comandos cortos en lugar de TikZ a
mano: mantienen el estilo y evitan errores de coordenadas. Modelo completo en
`ejemplos/diagramas/main.tex`; referencia en `docs/referencia.md`.

## Qué diagrama usar

| Para explicar… | Usa |
|---|---|
| Un algoritmo o proceso con decisiones | `flujo` (diagrama de flujo) |
| Relaciones entre elementos, redes, rutas | `grafo` o `\grafocircular` |
| Jerarquías (organigrama, clasificación) | `\arbol` |
| Estructuras de datos (BST, montículos) | `\arbolbinario` |
| Lenguajes formales, estados de un sistema | `automata` |
| Datos numéricos | `pgfplots` (ver `guias/tablas-imagenes.md`) |

## Diagramas de flujo

```latex
\begin{flujo}
  \inicio{ini}{Inicio}
  \es{leer}{Leer $n$}
  \decision{par}{¿$n$ es par?}
  \proceso{mitad}{$n \gets n/2$}
  \fin{fin}{Fin}
  \proceso[right=of par]{triple}{$n \gets 3n+1$}
  \conectasi{par}{mitad}
  \conectano{par}{triple}
  \draw[mtx/flecha] (triple.south) |- (fin.east);
\end{flujo}
```

- Los nodos sin posición se apilan hacia abajo y se unen solos, salvo
  después de una decisión: ahí conecta tú con `\conectasi` / `\conectano`.
- Camino principal en vertical; ramas a los lados con `[left=of …]` o `[right=of …]`.
- Bucles hacia atrás: `\conectaretorno` (por la izquierda) o una línea
  `|-` como en el ejemplo.
- Texto de nodos corto (máximo 4–5 palabras); salto de línea con `\\`.
- «Sí» y «No» salen en el idioma del documento.

## Grafos

- Pocos vértices sin posición importante: `\grafocircular{A,B,C,D}{A-B/3, B-C/1, C-D}`.
- Elige el orden de los vértices para que **las aristas no se crucen**;
  si se cruzan, cambia el orden o usa `grafo` con coordenadas.
- Dirigido: opción `dirigido`. Pesos tras `/`.

## Comprobación

Revisa la vista previa: flechas que se cruzan, etiquetas encima de líneas y
nodos que se salen del margen son los fallos típicos. Para un póster,
envuelve el diagrama en `escalado` (ver `guias/poster.md`).
