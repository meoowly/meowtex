# Guía: matemáticas

`\usepackage{meowtex-mate}` añade entornos de teoremas traducidos y notación
de matrices. Modelo en `ejemplos/matematicas/main.tex`.

## Entornos

| Entorno | Uso |
|---|---|
| `definicion`, `teorema`, `lema`, `proposicion`, `corolario` | Resultados (comparten numeración) |
| `ejemplo`, `ejercicio`, `observacion` | Apoyo |
| `demostracion`, `solucion` | Terminan con □ |

Título opcional: `\begin{teorema}[Pitágoras]`. Opciones del paquete:
`recuadros` (cajas suaves), `porcapitulo`, `continua` (1, 2, 3… para tareas).

## Cuentas: no las hagas a mano

Para eliminación de Gauss, Gauss-Jordan, inversas y determinantes:

```bash
python3 <skill>/scripts/matrices.py gauss-jordan "2 1 -1 8; -3 -1 2 -11; -2 1 2 -3" --aumentada 1 --idioma es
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
- Vectores en negrita `\mathbf{v}`; matrices con `\matriz{1 & 2 \\ 3 & 4}`.
- Tras una ecuación destacada que continúa la frase, no dejes línea en blanco.

## Tareas y exámenes de matemáticas

`tarea` usa `ejercicio` + `solucion` con numeración continua; `examen` usa
la clase `exam` (ver `guias/examenes.md`). Escribe la solución completa,
con los pasos intermedios que se esperarían del alumno.
