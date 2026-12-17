# Guía: código y pseudocódigo

`meowtex` ya carga `meowtex-codigo` (en Beamer, IEEE o `exam`:
`\usepackage{meowtex-codigo}`). Todo es LaTeX puro: no hace falta Pygments ni
`--shell-escape`. Modelo en `ejemplos/codigo/main.tex`.

## Código

```latex
\begin{codigo}[archivo=busqueda.py, leyenda={Búsqueda binaria.}]{python}
def buscar(lista, x):
    ...
\end{codigo}
```

| Necesidad | Usa |
|---|---|
| Fragmento con resaltado | `codigo` con el lenguaje |
| Sin lenguaje (configuración, pseudotexto) | `codigotexto` |
| Comandos de consola | `terminal` |
| Lo que imprime un programa | `salida` |
| Código en una frase | `\cod{x = 1}` (no en títulos ni notas al pie: ahí `\texttt{}`) |
| Código de un archivo | `\codigoarchivo[lineas=10-30]{python}{src/main.py}` |

Claves: `archivo=` (título del recuadro), `leyenda=` (numerada),
`desde=` (primer número de línea), `lineas=`, `sinnumeros`.

## Explicar código

Marca líneas con llamadas numeradas y explícalas debajo:

```latex
\begin{codigo}{python}
total = sum(xs)      (*@\llamada{1}@*)
media = total / n    (*@\llamada{2}@*)
\end{codigo}
\begin{enumerate}[label=\protect\llamada{\arabic*}]
  \item Suma todos los elementos.
  \item Divide entre el número de elementos.
\end{enumerate}
```

Para citar una línea: `(*@\label{lin:media}@*)` y «línea~\ref{lin:media}».
Para el flujo general, un diagrama de flujo (ver `guias/diagramas.md`).

## Pseudocódigo

```latex
\begin{algoritmo}[Búsqueda binaria][alg:bb]
  \Require vector ordenado $A$, valor $x$
  \Ensure posición de $x$ o $-1$
  \Function{Buscar}{$A, x$}
    \State $i \gets 1$; $j \gets n$
    \While{$i \le j$}
      \State $m \gets \lfloor (i+j)/2 \rfloor$
      \If{$A[m] = x$} \State \Return $m$
      \ElsIf{$A[m] < x$} \State $i \gets m + 1$
      \Else \State $j \gets m - 1$
      \EndIf
    \EndWhile
    \State \Return $-1$
  \EndFunction
\end{algoritmo}
```

- Las palabras clave («mientras», «si», «devolver»…) se traducen solas:
  no las escribas a mano. Para otra palabra con el mismo estilo: `\kw{hasta}`.
- Asignación con `\gets`, comentarios con `\Comment{…}`.
- Sin flotante (en una diapositiva o un recuadro): `pseudocodigo`.
- Estilo sin «fin si / fin mientras»: opción `sinfin` del paquete.

## Buenas prácticas

- Fragmentos cortos (menos de 30 líneas); el resto, en un anexo.
- Comprueba que el código funciona si puedes ejecutarlo; en un examen o
  tarea, que la salida mostrada sea la real.
