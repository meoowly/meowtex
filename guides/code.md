# Guía: código y pseudocódigo

`meowtex` ya carga `meowtex-code` (en Beamer, IEEE o `exam`:
`\usepackage{meowtex-code}`). Todo es LaTeX puro: no hace falta Pygments ni
`--shell-escape`. Modelo en `examples/code/main.tex`.

## Código

```latex
\begin{code}[file=busqueda.py, caption={Búsqueda binaria.}]{python}
def buscar(lista, x):
    ...
\end{code}
```

| Necesidad | Usa |
|---|---|
| Fragmento con resaltado | `code` con el lenguaje |
| Sin lenguaje (configuración, pseudotexto) | `codetext` |
| Comandos de consola | `terminal` |
| Lo que imprime un programa | `codeoutput` |
| Código en una frase | `\inlinecode{x = 1}` (no en títulos ni notas al pie: ahí `\texttt{}`) |
| Código de un archivo | `\codefile[lines=10-30]{python}{src/main.py}` |

Claves: `file=` (título del recuadro), `caption=` (numerada),
`from=` (primer número de línea), `lines=`, `nonumbers`.

## Explicar código

Marca líneas con llamadas numeradas y explícalas debajo:

```latex
\begin{code}{python}
total = sum(xs)      (*@\callout{1}@*)
media = total / n    (*@\callout{2}@*)
\end{code}
\begin{enumerate}[label=\protect\callout{\arabic*}]
  \item Suma todos los elementos.
  \item Divide entre el número de elementos.
\end{enumerate}
```

Para citar una línea: `(*@\label{lin:media}@*)` y «línea~\ref{lin:media}».
Para el flujo general, un diagrama de flujo (ver `guides/diagrams.md`).

## Pseudocódigo

```latex
\begin{algo}[Búsqueda binaria][alg:bb]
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
\end{algo}
```

- Las palabras clave («mientras», «si», «devolver»…) se traducen solas:
  no las escribas a mano. Para otra palabra con el mismo estilo: `\kw{hasta}`.
- Asignación con `\gets`, comentarios con `\Comment{…}`.
- Sin flotante (en una diapositiva o un recuadro): `pseudocode`.
- Estilo sin «fin si / fin mientras»: opción `noend` del paquete.

## Buenas prácticas

- Fragmentos cortos (menos de 30 líneas); el resto, en un anexo.
- Comprueba que el código funciona si puedes ejecutarlo; en un examen o
  tarea, que la salida mostrada sea la real.
