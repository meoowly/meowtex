# Documentos dinámicos

Cuatro herramientas para documentos que cambian sin reescribirlos:

| Necesidad | Herramienta |
|---|---|
| Un documento por persona (certificados, cartas, diplomas, etiquetas) | `scripts/merge.py` + `meowtex-dynamic` |
| Dos versiones del mismo archivo (alumno/profesor, corta/larga, interna/pública) | interruptores de `meowtex-dynamic` + `compile.py --definir` |
| Un PDF que se rellena en pantalla (inscripción, encuesta, solicitud) | `meowtex-forms` |
| Ver qué cambió entre dos versiones | `scripts/diff.py` |

## Campos y combinación de correspondencia

1. Parte de la plantilla `certificate` o de cualquier documento, y carga el paquete:

   ```latex
   \usepackage{meowtex-dynamic}
   ```
2. Escribe `\dato{columna}` donde va cada valor. El nombre es la cabecera de
   la columna tal cual («Nombre completo» → `\dato{Nombre completo}`). Un
   campo sin valor se ve como una caja gris con su nombre, para notar los
   huecos al revisar.
3. Pon valores de ejemplo en el preámbulo con `\datos{nombre=…, curso=…}`, así
   la plantilla compila sola y se puede revisar la composición.
4. Texto que depende de la fila:
   - `\sidato{nota}{con una calificación de \dato{nota}}{}` solo si la celda tiene algo.
   - `\siigual{modalidad}{en línea}{a través del campus virtual}{}` compara el valor.
   - Género o trato: mejor una columna con la palabra (`el alumno`/`la alumna`)
     que reglas en LaTeX.
5. Genera los PDF:

   ```bash
   python3 <skill>/scripts/merge.py main.tex personas.csv --nombre "certificado-{apellidos}"
   python3 <skill>/scripts/merge.py main.tex clientes.xlsx --hoja 2025 --unir   # un único PDF
   python3 <skill>/scripts/merge.py main.tex datos.json --filas 1-3 --json      # prueba con 3 filas
   ```

   Por defecto deja los PDF en `merge/` junto a la plantilla. `{n}` en
   `--nombre` es el número de fila. Los valores se escapan (`&`, `%`, `_`…);
   usa `--latex` si las celdas ya traen código LaTeX.
6. Comprueba al menos el PDF de la fila más larga (nombre, curso) y el de una
   fila con celdas vacías. Para la tirada final, `\usepackage[estricto]{meowtex-dynamic}`
   hace que un campo vacío detenga la compilación en vez de imprimir la caja gris.

Con `--unir`, cada registro empieza en página nueva y la numeración vuelve a 1.
No uses `\label` dentro del cuerpo con `--unir`: se repetirían.

## Interruptores: varias versiones de un archivo

```latex
\cuando{profesor}{Solución: $x = 2$.}
\cuandono{profesor}{\vspace{3cm}}
\siactivo{largo}{versión extensa}{versión breve}
\begin{variante}{anexos}
  ... bloque largo ...
\end{variante}
\begin{variante}{!anexos} Los anexos están disponibles a petición. \end{variante}
```

Se activan en el documento (`\activar{profesor}`) o al compilar, sin tocar el
archivo:

```bash
python3 <skill>/scripts/compile.py main.tex --definir profesor --nombre main-profesor
```

El cuerpo de `variante` se lee como argumento: no puede contener `\verb` ni
`lstlisting`. Para bloques con código, pon el código en otro archivo y usa
`\cuando{nombre}{\input{bloque}}`.

## Formularios PDF rellenables

Plantilla `form`. Los campos van dentro de `\begin{formulario}`:

```latex
\usepackage{meowtex-forms}
...
\begin{formulario}
\seccionformulario{Datos personales}
\campotexto[ancho=0.485\linewidth, obligatorio]{nombre}{Nombre}\hfill
\campotexto[ancho=0.485\linewidth]{apellidos}{Apellidos}\par
\campoarea[lineas=3, ayuda={Máximo 500 caracteres.}]{comentarios}{Comentarios}\par
\opciones{modalidad}{Modalidad}{Presencial, En línea}\par
\desplegable[ancho=0.5\linewidth]{curso}{Curso}{Python, Estadística, R}\par
\casilla[obligatorio]{privacidad}{Acepto la política de privacidad.}\par
\botonesformulario
\end{formulario}
```

- El primer argumento es el nombre interno del campo: corto, sin espacios y
  único. Es lo que lee un programa que procese las respuestas.
- Para varios campos en una línea, la suma de anchos debe quedar por debajo de
  `\linewidth`; separa con `\hfill` y termina la línea con `\par`.
- Versión para imprimir y rellenar a mano: `--definir imprimir` (o la opción
  `imprimir`). Dibuja los mismos recuadros y círculos sin campos interactivos.
- Los campos funcionan en Acrobat, Firefox, Chrome, Edge, Evince y Okular. Algunos
  visores sencillos (vista previa de correo, móviles) muestran el PDF sin
  dejar escribir: avísalo si el formulario va a enviarse por correo.

## PDF con los cambios marcados

```bash
python3 <skill>/scripts/diff.py version1.tex version2.tex             # version2-diff.pdf
python3 <skill>/scripts/diff.py main.tex --git HEAD~3 -o cambios.pdf  # contra un commit
```

Lo añadido sale subrayado en el color del documento y lo borrado, tachado en
rojo. Sigue los `\input` y `\include`. Necesita `latexdiff`; si no está, el
script lo dice y cómo instalarlo. Si el PDF no compila, el `.tex` de
diferencias se conserva para revisarlo (`--conservar` lo guarda siempre).
Cambios dentro de fórmulas o tablas muy grandes se marcan por bloques.
