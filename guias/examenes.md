# Guía: exámenes, tareas y apuntes

## Examen

Plantilla `examen` (clase `exam` + `meowtex-examen`). Las soluciones se
escriben junto a cada pregunta y solo aparecen en el solucionario.

### Antes de redactar, aclara

- Número de preguntas, puntos totales y duración.
- Tipo de preguntas: opción múltiple, verdadero/falso, respuesta corta,
  problemas con apartados, código.
- Si quieren solucionario (casi siempre sí).

### Tipos de pregunta

```latex
\question[2] Enunciado con opción múltiple.
\begin{choices}
  \choice Incorrecta
  \CorrectChoice Correcta
\end{choices}

\question[1] La capital de Francia es \fillin[París][3cm].

\question Problema con apartados.
\begin{parts}
  \part[2] Primer apartado.
  \begin{solutionorlines}[3cm]
    Solución completa, con los pasos.
  \end{solutionorlines}
\end{parts}
```

- Varias correctas: `checkboxes` en lugar de `choices`.
- `solutionorlines[alto]`: líneas para responder (alumno) o la solución
  (profesor). `solution[alto]` deja espacio en blanco; `solutionorbox`, un recuadro.
- El espacio reservado debe ser realista para la respuesta esperada.

### Calidad

- Opciones de longitud parecida; la correcta no siempre en la misma posición.
- Distractores plausibles (errores típicos), nunca absurdos.
- Un concepto por pregunta; enunciados sin ambigüedad ni dobles negaciones.
- Puntos proporcionales al tiempo que lleva cada pregunta.

### Compilar las dos versiones

```bash
python3 <skill>/scripts/compilar.py examen/main.tex --nombre examen
python3 <skill>/scripts/compilar.py examen/main.tex --definir soluciones --nombre examen-soluciones
```

Comprueba en la cabecera que el total coincide con lo pedido y que el
solucionario muestra «SOLUCIONES» y todas las respuestas.

## Tarea

Plantilla `tarea`: `\cabecera` con título, asignatura, autor y fecha;
ejercicios con `ejercicio` y `solucion` (numeración 1, 2, 3). Copia el
enunciado tal cual y escribe la solución con los pasos que se esperarían del
alumno.

## Apuntes

Plantilla `apuntes` (opción `margen`): margen ancho para `\notamargen{…}`
con aclaraciones breves. Alterna definiciones, ejemplos, diagramas y
recuadros `nota[Resumen]` al final de cada tema.
