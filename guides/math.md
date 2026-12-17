# Guía: matemáticas

`\usepackage{meowtex-math}` añade entornos de teoremas traducidos y notación
de matrices. Modelo en `examples/math/main.tex`.

## Entornos

| Entorno | Uso |
|---|---|
| `definition`, `theorem`, `lemma`, `proposition`, `corollary` | Resultados (comparten numeración) |
| `example`, `exercise`, `remark` | Apoyo |
| `proof`, `solution` | Terminan con □ |

Título opcional: `\begin{theorem}[Pitágoras]`. Opciones del paquete:
`boxed` (cajas suaves), `bychapter`, `continuous` (1, 2, 3… para tareas).

## Cuentas: no las hagas a mano

Para eliminación de Gauss, Gauss-Jordan, inversas y determinantes:

```bash
python3 <skill>/scripts/matrices.py gauss-jordan "2 1 -1 8; -3 -1 2 -11; -2 1 2 -3" --augmented 1 --language es
```

Pega la salida (un `align*`) en el documento. Usa fracciones exactas, así que
los pasos son correctos. Para otras cuentas (derivadas, integrales,
probabilidades), compruébalas antes de escribirlas; si puedes ejecutar Python,
verifica el resultado numéricamente.

## Escribir fórmulas

- En línea `\( … \)`; destacadas `\[ … \]`; numeradas `equation`; varias
  alineadas `align`. Evita `$$ … $$`.
- Funciones con `\sin`, `\log`, `\max`; operadores propios con
  `\operatorname{rang}`.
- Paréntesis que se ajustan: `\left( … \right)`; en notación de conjuntos,
  `\{ x : x > 0 \}`.
- Números con unidades: `\SI{9.8}{\metre\per\second\squared}`.
- Vectores en negrita `\mathbf{v}`; matrices con `\mat{1 & 2 \\ 3 & 4}`.
- Tras una ecuación destacada que continúa la frase, no dejes línea en blanco.

## Tareas y exámenes de matemáticas

`homework` usa `exercise` + `solution` con numeración continua; `exam` usa
la clase `exam` (ver `guides/exams.md`). Escribe la solución completa,
con los pasos intermedios que se esperarían del alumno.
