# Guide: diagrams

Use `\usepackage{meowtex-diagrams}` and its short commands instead of
hand-written TikZ: they keep the style and avoid coordinate mistakes. Full
model in `examples/diagrams/main.tex`; reference in
`docs/reference.md`.

## Which diagram to use

| To explain… | Use |
|---|---|
| An algorithm or process with decisions | `flowchart` |
| Relationships between items, networks, routes | `graphdiagram` or `\circulargraph` |
| Hierarchies (org chart, classification) | `\tree` |
| Data structures (BST, heaps) | `\binarytree` |
| Formal languages, states of a system | `automaton` |
| Numeric data | `pgfplots` (see `guides/tables-images.md`) |
| A diagram that already exists in Mermaid, Graphviz or PlantUML | `\externaldiagram` (below) |
| A project schedule (tasks, phases, milestones) | `ganttchart` from `pgfgantt` (below) |
| Message sequences, UML classes, entity-relationship | Mermaid or PlantUML with `\externaldiagram` |

## Flowcharts

```latex
\begin{flowchart}
  \startnode{start}{Start}
  \ionode{read}{Read $n$}
  \decisionnode{even}{Is $n$ even?}
  \processnode{half}{$n \gets n/2$}
  \endnode{stop}{End}
  \processnode[right=of even]{triple}{$n \gets 3n+1$}
  \connectyes{even}{half}
  \connectno{even}{triple}
  \draw[mtx/arrow] (triple.south) |- (stop.east);
\end{flowchart}
```

- Nodes without a position stack downwards and are joined automatically,
  except after a decision: connect those yourself with `\connectyes` /
  `\connectno`.
- Main path vertical; branches to the sides with `[left=of …]` or
  `[right=of …]`.
- Loops back: `\connectback` (on the left) or a `|-` line as in the example.
- Short node text (4–5 words at most); line break with `\\`.
- "Yes" and "No" come out in the document's language.

## Graphs

- A few vertices whose position does not matter:
  `\circulargraph{A,B,C,D}{A-B/3, B-C/1, C-D}`.
- Choose the order of the vertices so that **edges do not cross**; if they
  cross, change the order or use `graphdiagram` with coordinates.
- Directed: `directed` option. Weights after `/`.

## Gantt charts

Load `pgfgantt` after `meowtex-diagrams`; bars, groups and milestones take the
palette and the document font with no options.

```latex
\usepackage{meowtex-diagrams}
\usepackage{pgfgantt}
...
\begin{ganttchart}[x unit=1.9em, time slot format=simple]{1}{12}
  \gantttitle{Weeks}{12} \\ \gantttitlelist{1,...,12}{1} \\
  \ganttgroup{Analysis}{1}{4} \\
  \ganttbar[name=req]{Requirements}{1}{2} \\
  \ganttmilestone[name=go]{Sign-off}{4}
  \ganttlink{req}{go}
\end{ganttchart}
```

- One row per task, `\\` between rows; a group spans its tasks.
- Choose `x unit` so the chart fits the text width: width ≈ slots × x unit plus
  the label column. For 12 slots in a portrait page, 1.9em works; with more
  than 16 slots use months or a landscape page (`\begin{landscape}` from
  `pdflscape`).
- For calendar dates use `time slot format=isodate` and give dates as
  `2027-03-01`.
- Long task names widen the label column: keep them under about 20 characters.

## Mermaid, Graphviz and PlantUML

If the person brings a diagram in `.mmd`, `.dot`/`.gv` or `.puml` (or has it
in Markdown inside ```` ```mermaid ````), do not redo it in TikZ: save it as
a file next to the document and include it.

```latex
\usepackage{meowtex-diagrams}
...
\begin{figure}[H]
  \centering
  \externaldiagram{flow.mmd}          % or [width=0.7\linewidth]
  \caption{...}
\end{figure}
```

`compile.py` generates `flow.pdf` with `scripts/diagram.py` before compiling
(and only regenerates it when the source changes), with Latin Modern and
the document's colour. Also by hand:

```bash
python3 <skill>/scripts/diagram.py flow.mmd classes.puml network.dot
python3 <skill>/scripts/diagram.py flow.mmd --format png    # for something else
```

- If the tool is missing, the document still compiles with a box instead
  of the diagram and the JSON has a `diagram` warning that says how to
  install it.
- Choose the Mermaid type by what is being explained: `flowchart TD`
  (process), `sequenceDiagram` (messages between parties), `classDiagram`,
  `erDiagram`, `gantt`, `stateDiagram-v2`. Prefer `TD` to `LR` with more
  than 5 steps: a wide diagram gets scaled down and its text becomes tiny.
- In PlantUML do not add font or colour `skinparam`s unless asked: the
  meowTeX style is already applied. `--no-style` turns it off.

## Check

Look at the preview: crossing arrows, labels on top of lines and nodes
running into the margin are the typical flaws. For a poster, wrap the
diagram in `scaled` (see `guides/poster.md`).
