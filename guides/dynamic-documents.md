# Documentos dinámicos

Cuatro herramientas para documentos que cambian sin reescribirlos:

| Necesidad | Herramienta |
|---|---|
| Un documento por persona (certificados, cartas, diplomas, etiquetas) | `scripts/merge.py` + `meowtex-dynamic` |
| Dos versiones del mismo archivo (alumno/profesor, corta/larga, interna/pública) | interruptores de `meowtex-dynamic` + `compile.py --define` |
| Un PDF que se rellena en pantalla (inscripción, encuesta, solicitud) | `meowtex-forms` |
| Ver qué cambió entre dos versiones | `scripts/diff.py` |

## Campos y combinación de correspondencia

1. Parte de la plantilla `certificate` o de cualquier documento, y carga el paquete:

   ```latex
   \usepackage{meowtex-dynamic}
   ```
2. Escribe `\field{columna}` donde va cada valor. El nombre es la cabecera de
   la columna tal cual («Nombre completo» → `\field{Nombre completo}`). Un
   campo sin valor se ve como una caja gris con su nombre, para notar los
   huecos al revisar.
3. Pon valores de ejemplo en el preámbulo con `\fields{nombre=…, curso=…}`, así
   la plantilla compila sola y se puede revisar la composición.
4. Texto que depende de la fila:
   - `\iffield{nota}{con una calificación de \field{nota}}{}` solo si la celda tiene algo.
   - `\iffieldis{modalidad}{en línea}{a través del campus virtual}{}` compara el valor.
   - Género o trato: mejor una columna con la palabra (`el alumno`/`la alumna`)
     que reglas en LaTeX.
5. Genera los PDF:

   ```bash
   python3 <skill>/scripts/merge.py main.tex personas.csv --name "certificado-{apellidos}"
   python3 <skill>/scripts/merge.py main.tex clientes.xlsx --sheet 2025 --merge   # un único PDF
   python3 <skill>/scripts/merge.py main.tex datos.json --rows 1-3 --json      # prueba con 3 filas
   ```

   Por defecto deja los PDF en `merge/` junto a la plantilla. `{n}` en
   `--name` es el número de fila. Los valores se escapan (`&`, `%`, `_`…);
   usa `--latex` si las celdas ya traen código LaTeX.
6. Comprueba al menos el PDF de la fila más larga (nombre, curso) y el de una
   fila con celdas vacías. Para la tirada final, `\usepackage[strict]{meowtex-dynamic}`
   hace que un campo vacío detenga la compilación en vez de imprimir la caja gris.

Con `--merge`, cada registro empieza en página nueva y la numeración vuelve a 1.
No uses `\label` dentro del cuerpo con `--merge`: se repetirían.

## Interruptores: varias versiones de un archivo

```latex
\when{profesor}{Solución: $x = 2$.}
\whennot{profesor}{\vspace{3cm}}
\ifswitch{largo}{versión extensa}{versión breve}
\begin{variant}{anexos}
  ... bloque largo ...
\end{variant}
\begin{variant}{!anexos} Los anexos están disponibles a petición. \end{variant}
```

Se activan en el documento (`\switchon{profesor}`) o al compilar, sin tocar el
archivo:

```bash
python3 <skill>/scripts/compile.py main.tex --define profesor --name main-profesor
```

El cuerpo de `variant` se lee como argumento: no puede contener `\verb` ni
`lstlisting`. Para bloques con código, pon el código en otro archivo y usa
`\when{nombre}{\input{bloque}}`.

## Formularios PDF rellenables

Plantilla `form`. Los campos van dentro de `\begin{form}`:

```latex
\usepackage{meowtex-forms}
...
\begin{form}
\formsection{Datos personales}
\textfield[width=0.485\linewidth, required]{nombre}{Nombre}\hfill
\textfield[width=0.485\linewidth]{apellidos}{Apellidos}\par
\areafield[lines=3, help={Máximo 500 caracteres.}]{comentarios}{Comentarios}\par
\radiofield{modalidad}{Modalidad}{Presencial, En línea}\par
\menufield[width=0.5\linewidth]{curso}{Curso}{Python, Estadística, R}\par
\checkfield[required]{privacidad}{Acepto la política de privacidad.}\par
\formbuttons
\end{form}
```

- El primer argumento es el nombre interno del campo: corto, sin espacios y
  único. Es lo que lee un programa que procese las respuestas.
- Para varios campos en una línea, la suma de anchos debe quedar por debajo de
  `\linewidth`; separa con `\hfill` y termina la línea con `\par`.
- Versión para imprimir y rellenar a mano: `--define printable` (o la opción
  `printable`). Dibuja los mismos recuadros y círculos sin campos interactivos.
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
diferencias se conserva para revisarlo (`--keep` lo guarda siempre).
Cambios dentro de fórmulas o tablas muy grandes se marcan por bloques.
