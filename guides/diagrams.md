# Guía: diagramas

Usa `\usepackage{meowtex-diagrams}` y sus comandos cortos en lugar de TikZ a
mano: mantienen el estilo y evitan errores de coordenadas. Modelo completo en
`examples/diagrams/main.tex`; referencia en `docs/reference.md`.

## Qué diagrama usar

| Para explicar… | Usa |
|---|---|
| Un algoritmo o proceso con decisiones | `flowchart` (diagrama de flujo) |
| Relaciones entre elementos, redes, rutas | `graphdiagram` o `\circulargraph` |
| Jerarquías (organigrama, clasificación) | `\tree` |
| Estructuras de datos (BST, montículos) | `\binarytree` |
| Lenguajes formales, estados de un sistema | `automata` |
| Datos numéricos | `pgfplots` (ver `guides/tables-images.md`) |
| Un diagrama que ya existe en Mermaid, Graphviz o PlantUML | `\externaldiagram` (abajo) |
| Secuencia de mensajes, clases UML, Gantt, entidad-relación | Mermaid o PlantUML con `\externaldiagram` |

## Diagramas de flujo

```latex
\begin{flowchart}
  \startnode{ini}{Inicio}
  \ionode{leer}{Leer $n$}
  \decisionnode{par}{¿$n$ es par?}
  \processnode{mitad}{$n \gets n/2$}
  \endnode{fin}{Fin}
  \processnode[right=of par]{triple}{$n \gets 3n+1$}
  \connectyes{par}{mitad}
  \connectno{par}{triple}
  \draw[mtx/arrow] (triple.south) |- (fin.east);
\end{flowchart}
```

- Los nodos sin posición se apilan hacia abajo y se unen solos, salvo
  después de una decisión: ahí conecta tú con `\connectyes` / `\connectno`.
- Camino principal en vertical; ramas a los lados con `[left=of …]` o `[right=of …]`.
- Bucles hacia atrás: `\connectback` (por la izquierda) o una línea
  `|-` como en el ejemplo.
- Texto de nodos corto (máximo 4–5 palabras); salto de línea con `\\`.
- «Sí» y «No» salen en el idioma del documento.

## Grafos

- Pocos vértices sin posición importante: `\circulargraph{A,B,C,D}{A-B/3, B-C/1, C-D}`.
- Elige el orden de los vértices para que **las aristas no se crucen**;
  si se cruzan, cambia el orden o usa `graphdiagram` con coordenadas.
- Dirigido: opción `directed`. Pesos tras `/`.

## Mermaid, Graphviz y PlantUML

Si la persona trae un diagrama en `.mmd`, `.dot`/`.gv` o `.puml` (o lo tiene
en Markdown entre ```` ```mermaid ````), no lo rehagas en TikZ: guárdalo como
archivo junto al documento e inclúyelo.

```latex
\usepackage{meowtex-diagrams}
...
\begin{figure}[H]
  \centering
  \externaldiagram{flujo.mmd}          % o [width=0.7\linewidth]
  \caption{...}
\end{figure}
```

`compile.py` genera `flujo.pdf` con `scripts/diagram.py` antes de compilar
(y solo lo regenera si cambia la fuente), con Latin Modern y el color del
documento. También a mano:

```bash
python3 <skill>/scripts/diagram.py flujo.mmd clases.puml red.dot
python3 <skill>/scripts/diagram.py flujo.mmd --format png    # para otra cosa
```

- Si falta la herramienta, el documento compila igual con un recuadro en
  lugar del diagrama y el JSON trae un aviso `diagrama` con cómo instalarla.
- Elige el tipo de Mermaid por lo que se explica: `flowchart TD` (proceso),
  `sequenceDiagram` (mensajes entre partes), `classDiagram`, `erDiagram`,
  `gantt`, `stateDiagram-v2`. Mejor `TD` que `LR` si tiene más de 5 pasos:
  un diagrama ancho se reduce y su texto queda diminuto.
- Para PlantUML no pongas `skinparam` de fuentes ni colores salvo que lo
  pidan: el estilo de meowTeX ya se aplica. `--no-style` lo desactiva.

## Comprobación

Revisa la vista previa: flechas que se cruzan, etiquetas encima de líneas y
nodos que se salen del margen son los fallos típicos. Para un póster,
envuelve el diagrama en `scaled` (ver `guides/poster.md`).
