---
name: meowtex
description: Crea, convierte, compila y revisa documentos LaTeX profesionales en cualquier idioma - CV y résumé aptos para ATS, informes, tesis/TFG/TFM, trabajos APA, artículos IEEE, presentaciones, pósteres, exámenes con solucionario, tareas, apuntes y cartas formales - con normas de citación (APA, IEEE, Vancouver, Chicago, ISO 690, Harvard), diagramas, matemáticas paso a paso, código y pseudocódigo. Convierte Markdown y Word a LaTeX y explica los errores de compilación. Úsala cuando pidan un PDF, CV, resume, report, thesis, paper, slides, poster, exam, letter, "un documento en LaTeX", compilar un .tex o pasar un .md/.docx a LaTeX.
---

# meowTeX

Documentos LaTeX sobrios y profesionales, compilados con el motor propio de
meowTeX. `<skill>` es la carpeta de esta skill.

## Principios

1. **Idioma:** escribe en el idioma que pida la persona o, si no lo dice, en
   el que te escribe. Pásalo con `language=` para que fechas, «Figura»,
   «Teorema», «Pregunta», el pseudocódigo y los números se adapten solos.
2. **Datos reales:** usa solo lo que te den. Nunca inventes experiencia,
   cifras ni referencias bibliográficas. Si falta algo imprescindible,
   pregunta; si es secundario, omítelo.
3. **Herramientas antes que trabajo a mano:** compila con `compile.py`,
   convierte con `convert.py`, haz cuentas de matrices con `matrices.py`,
   revisa CV con `check_ats.py`.
4. **Mira el resultado:** genera la vista previa y revísala antes de entregar.
5. **Estilo:** Latin Modern por defecto, paletas sobrias, sin adornos. No
   cambies la fuente salvo que lo pida una norma o la persona.
6. **Preferencias:** antes del primer documento, mira si la persona tiene
   preferencias guardadas (ver [Preferencias](#preferencias)). Son la base de
   todo lo que crees; lo que pida en el mensaje manda sobre ellas.

## Preferencias

La primera vez que uses la skill (o cuando la persona pida cambiar su
configuración), comprueba si hay preferencias:

```bash
python3 <skill>/scripts/preferences.py show --json
```

Si `configured` es `false`, **antes de crear el primer documento** pregúntale
en una sola tanda, con opciones para elegir (usa una pregunta de opción
múltiple si la interfaz la tiene) y la recomendación marcada:

| Clave | Pregunta | Opciones (recomendada primero) |
|---|---|---|
| `language` | Idioma de los documentos | el idioma en que te escribe; `es`, `en`, `pt`, `fr`, `de`… |
| `color` | Paleta de color | `blue`; dos tonos: `ocean`, `slate`, `teal`, `green`, `burgundy`, `earth`, `navy-gold`, `gray`; un tono: `blues`, `greens`, `wine` (carmesí y vino), `plum` |
| `font` | Fuente | `lmodern` (Latin Modern), `termes` (tipo Times), `pagella` (tipo Palatino), `heros` (sin serifa) |
| `paper` | Papel | `a4`; `letter` en EE. UU., Canadá, México y Filipinas |
| `citations` | Norma de citas por defecto | `apa`, `ieee`, `vancouver`, `chicago`, `iso690`, `harvard`, `numeric` |
| `cv_color` | Paleta de los CV | `ocean` u otra de la lista |
| `messages` | Idioma de los avisos de los scripts | `es`, `en`, `pt` |

Puede contestar «lo de siempre» o saltarse preguntas: deja esas claves sin
guardar. Guarda lo que conteste y confírmalo en una línea:

```bash
python3 <skill>/scripts/preferences.py set language=es color=wine paper=a4 citations=apa
```

Después:

- `new.sh` escribe las preferencias en la plantilla que copia (idioma,
  fuente, paleta, papel y norma de citas) y usa la versión de la plantilla en
  ese idioma si existe. Las plantillas con un formato fijo lo conservan: `apa`
  mantiene Times y carta, `cv-ats-en` el inglés de EE. UU. y el papel carta.
- Si escribes un documento sin plantilla, toma de las preferencias las
  opciones de `\usepackage[...]{meowtex}` que la petición no fije.
- `chart.py` y `table.py` usan su idioma; los scripts responden en `messages`;
  `compile.py` usa `engine` si está guardado.
- Lo que la persona pida en un mensaje («esta vez en inglés», «en verde»)
  vale solo para ese documento. Si dice que lo quiere **siempre** así,
  actualiza con `preferences.py set clave=valor`.
- Preferencias de un proyecto (por ejemplo, un equipo que siempre usa IEEE):
  `preferences.py set citations=ieee --project <carpeta>` crea
  `<carpeta>/meowtex.json`, que manda sobre las personales en esa carpeta.
- Si el entorno no conserva archivos entre conversaciones, las preferencias
  no se guardan de una vez para otra: díselo a la persona y, si tienes
  memoria entre conversaciones, recuérdalas allí y pásalas con `set` al
  empezar.

## Qué hacer según la petición

| Petición | Flujo | Guía (léela antes de empezar) |
|---|---|---|
| CV, résumé, currículum | [CV](#flujo-cv) | `guides/cv-ats.md` |
| Informe, memoria, documentación | [Documento](#flujo-documento) | `guides/long-documents.md` si pasa de 5 páginas |
| Tesis, TFG, TFM | [Documento](#flujo-documento) | `guides/citation-styles.md`, `guides/long-documents.md` |
| Trabajo «con normas APA», artículo IEEE u otra norma | [Documento](#flujo-documento) | `guides/citation-styles.md` |
| Presentación, diapositivas | [Documento](#flujo-documento) | `guides/presentations.md` |
| Póster de congreso | [Documento](#flujo-documento) | `guides/poster.md` |
| Examen, prueba, test | [Examen](#flujo-examen) | `guides/exams.md` |
| Tarea, ejercicios resueltos, apuntes | [Documento](#flujo-documento) | `guides/math.md`, `guides/code.md` |
| Carta formal o de presentación | [Documento](#flujo-documento) | — |
| Libro, factura, chuleta, ficha, informe de laboratorio | [Documento](#flujo-documento) | — |
| Tablas, figuras, imágenes | dentro de cualquier flujo | `guides/tables-images.md` |
| Tabla o gráfico a partir de un CSV, Excel o JSON | [Datos](#flujo-datos) | `guides/tables-images.md` |
| Diagramas de flujo, grafos, árboles, autómatas | dentro de cualquier flujo | `guides/diagrams.md` |
| Diagrama en Mermaid, Graphviz (`.dot`) o PlantUML | dentro de cualquier flujo (`\externaldiagram`) | `guides/diagrams.md` |
| Matemáticas, teoremas, matrices paso a paso | dentro de cualquier flujo | `guides/math.md` |
| Código, pseudocódigo, algoritmos | dentro de cualquier flujo | `guides/code.md` |
| Documento en ruso, árabe, chino… o con varios idiomas | dentro de cualquier flujo | `guides/languages-fonts.md` |
| Pasar un `.md`, `.docx`, `.odt` o `.html` a LaTeX | [Convertir](#flujo-convertir) | `guides/conversion.md` |
| Pasar a LaTeX un PDF escaneado, fotos o apuntes a mano | [Transcribir](#flujo-transcribir) | `guides/scanned-documents.md` |
| «No compila», «arregla este .tex» | [Depurar](#flujo-depurar) | `guides/errors.md` |
| «Revísalo», «cuántas palabras tiene», antes de entregar | [Compilar y revisar](#compilar-y-revisar) | `guides/errors.md` |
| Añadir referencias a partir de DOI | dentro de cualquier flujo | `guides/citation-styles.md` |
| Certificados, cartas o diplomas para una lista de personas | [Correspondencia](#flujo-correspondencia) | `guides/dynamic-documents.md` |
| Formulario PDF rellenable (inscripción, encuesta, solicitud) | [Documento](#flujo-documento) con `form` | `guides/dynamic-documents.md` |
| Versiones de un mismo archivo (alumno/profesor, corta/larga) | dentro de cualquier flujo | `guides/dynamic-documents.md` |
| «Qué cambió entre estas versiones», PDF con cambios marcados | `scripts/diff.py` | `guides/dynamic-documents.md` |
| PDF/A para archivo o depósito, PDF accesible | [Compilar](#compilar-y-revisar) con `--pdfa` / `--tagged` | `guides/pdf.md` |
| Unir, extraer, comprimir, proteger o sellar un PDF | `scripts/pdf.py` | `guides/pdf.md` |

`docs/reference.md` tiene todas las opciones y comandos de los paquetes.
Consúltala cuando necesites algo que no está en la plantilla.

## Flujo: datos

Cuando la persona da un CSV, un Excel o un JSON (o pega una tabla), no
copies los números a mano: genera el código con los scripts.

1. Mira las columnas: `python3 <skill>/scripts/table.py datos.csv` muestra la
   tabla tal como la entiende (detecta `;` o `,`, coma o punto decimal).
2. Tabla: `scripts/table.py datos.csv --caption "…" --label tab:x -o tabla.tex`
   (`--total`, `--decimals N`, `--columns A,B`, `--long` para varias páginas,
   `--sheet` para Excel).
3. Gráfico: `scripts/chart.py datos.csv --type TIPO --caption "…" -o grafico.tex`
   (`--x`, `--y A,B`, `--xlabel`, `--ylabel`, `--labels`, `--error A,B`).
   Elige el tipo por el mensaje: comparar categorías → `bars` (`bars-h` con
   nombres largos, `stacked` para composición, `combo` para real frente a
   objetivo); evolución → `lines` (`area` si se suman, `steps` si cambia a
   saltos); distribución → `histogram` o `boxplot`; relación → `scatter`
   (`bubble` con una tercera medida); tabla de intensidades → `heatmap`;
   partes de un total (≤ 6) → `pie` o `donut`; perfil en varias dimensiones
   → `radar`. Incertidumbre → `--error` con las columnas de error.
4. Añade `\usepackage{meowtex-charts}` al documento e incluye con `\input{grafico}`.
5. Compila y mira la vista previa: etiquetas que se pisan, leyenda tapando
   datos, ejes sin unidades.

## Flujo: correspondencia

Un documento por fila de un CSV, Excel o JSON (certificados, cartas, diplomas).

1. Plantilla con `\usepackage{meowtex-dynamic}` (parte de `certificate` si es
   un certificado) y `\field{columna}` donde va cada valor; `\fields{…}` en el
   preámbulo con valores de ejemplo para que compile sola.
2. Texto que depende de la fila: `\iffield{col}{sí}{no}`, `\iffieldis{col}{valor}{sí}{no}`.
3. Prueba con pocas filas: `scripts/merge.py main.tex datos.csv --rows 1-2`.
   Revisa la fila con el texto más largo y una con celdas vacías.
4. Tirada completa: `--name "certificado-{apellidos}"` (un PDF por fila) o
   `--merge` (un PDF). Opción `strict` del paquete para que un campo vacío
   sea un error.

## Flujo: documento

1. **Plantilla.** Elige con la tabla y cópiala:

   | Petición | Plantilla |
   |---|---|
   | informe, reporte, memoria | `report` |
   | tesis, TFG, TFM | `thesis` |
   | trabajo o ensayo con normas APA | `apa` |
   | artículo IEEE | `ieee-article` |
   | presentación | `presentation` |
   | póster | `poster` |
   | tarea, boletín de ejercicios | `homework` |
   | apuntes de clase | `notes` |
   | carta formal | `letter` |
   | carta de presentación para un empleo | `cover-letter` (misma cabecera que el CV) |
   | libro, manual largo | `book` |
   | artículo a dos columnas (no IEEE) | `article-2col` |
   | informe o práctica de laboratorio | `lab-report` |
   | factura, presupuesto | `invoice` (opción `quote`) |
   | ficha, resumen de proyecto en una página | `one-pager` |
   | chuleta, hoja de fórmulas, resumen | `cheatsheet`; `cheatsheet-exam` si debe caber todo; `refcard` para órdenes o atajos |
   | certificado, diploma | `certificate` (con datos: [Correspondencia](#flujo-correspondencia)) |
   | formulario para rellenar en pantalla o a mano | `form` |

   Si nada encaja, parte de `report`. Borrador o documento confidencial:
   opción `watermark=BORRADOR`. Tabla o figura muy ancha: `\begin{landscapepage}`.

   ```bash
   <skill>/scripts/new.sh <plantilla> <carpeta-de-trabajo>
   ```
2. **Opciones.** `new.sh` ya aplicó las preferencias; ajusta solo lo que
   pida la petición: `language=`, `color=`, `citations=` y `format=` en el
   `\usepackage` (ver `guides/citation-styles.md`).
3. **Contenido.** Sustituye todo el texto de ejemplo. Escapa `& % $ # _ { } ~ ^ \`
   en el texto. Números con `\num{}`, unidades con `\SI{}{}`.
4. **Compila** y **revisa** (ver [Compilar y revisar](#compilar-y-revisar)).
5. **Entrega** el PDF y, si la persona va a seguir editando, el `.tex` y el
   `.bib`. Di qué idioma y qué norma aplicaste.

## Flujo: CV

1. Lee `guides/cv-ats.md`.
2. Plantilla: `cv-ats` (por defecto), `cv-ats-junior` (estudiantes),
   `cv-ats-en` (EE. UU., en inglés), `cv` (para entregar en mano) o
   `cv-academic` (plazas docentes e investigación, sin límite de páginas).
   Si piden carta de presentación, usa `cover-letter`.
3. Rellena solo con datos reales; pregunta lo imprescindible (nombre, contacto, experiencia).
4. Compila y ejecuta el revisor:

   ```bash
   python3 <skill>/scripts/check_ats.py <carpeta>/main.pdf --json [--job oferta.txt]
   ```
5. Corrige lo que marque como `error` o `warning` y entrega.

## Flujo: examen

1. Lee `guides/exams.md` y copia la plantilla `exam`.
2. Escribe preguntas y soluciones juntas.
3. Compila dos veces:

   ```bash
   python3 <skill>/scripts/compile.py exam/main.tex --name exam
   python3 <skill>/scripts/compile.py exam/main.tex --define solutions --name exam-solutions
   ```
4. Comprueba el total de puntos y entrega los dos PDF.

## Flujo: convertir

```bash
python3 <skill>/scripts/convert.py entrada.docx -o <carpeta-de-trabajo>/ --json
```

No reescribas el documento a mano. Después sigue `guides/conversion.md` para
repasar el resultado y compila.

## Flujo: transcribir

Escaneos, fotos o manuscritos. Lee `guides/scanned-documents.md` antes de empezar.

1. `scripts/transcribe.py prepare ORIGINAL --profile general|notes|math|business|legal`
   (`--halves` para letra a mano o pequeña).
2. `scripts/transcribe.py status CARPETA` → siguiente lote: mira sus imágenes y
   escribe la transcripción en `parts/batch-NN.tex`; borra la línea
   `% meowtex: pending`. Un lote por paso.
3. Fidelidad ante todo: `\doubtful{}` e `\unreadable[]` en vez de inventar.
4. Compila, revisa con `review.py` (lista las marcas sin resolver) y entrega
   la versión limpia: `compile.py main.tex --define clean --name final`.

## Flujo: depurar

1. Compila con `--json` y lee `errors[]` (campos `file`, `line`, `explanation` y `solution`).
2. Corrige **solo el primer error** y vuelve a compilar; los siguientes suelen
   ser consecuencia del primero.
3. Si el error no está explicado, sigue `guides/errors.md`.

## Compilar y revisar

```bash
python3 <skill>/scripts/compile.py <carpeta>/main.tex --preview --json
```

- El compilador elige pdfLaTeX, XeLaTeX o LuaLaTeX, y ejecuta Biber o BibTeX
  y las pasadas necesarias. No llames a `pdflatex` a mano.
- `ok: false` → [Depurar](#flujo-depurar).
- `avisos`: corrige citas o referencias sin definir, líneas fuera del margen
  y caracteres que la fuente no tiene.
- Abre las imágenes de `vistas` y revisa portada, márgenes, tablas, saltos de
  página, número de páginas y que no quede texto de ejemplo.
- Antes de entregar, pasa la revisión del código fuente:

  ```bash
  python3 <skill>/scripts/review.py <carpeta>/main.tex --json
  ```

  Corrige todos los `error` (rompen la compilación o imprimen algo mal) y los
  `warning` que tengan sentido en el documento. Las `note` son sugerencias.
  `estadisticas` da palabras, palabras por sección, legibilidad y recuentos:
  úsalas si piden un límite de palabras.

## Archivos

```
templates/<nombre>/main.tex   plantillas
tex/                          paquetes (el compilador los encuentra solo)
guides/                        guías por tema (léelas cuando la tabla lo indique)
docs/reference.md            referencia completa de opciones y comandos
examples/                     galerías: idiomas, diagramas, matemáticas, código, conversión
scripts/compile.py           compila, explica errores, vistas previas
scripts/convert.py          Markdown/Word → LaTeX
scripts/table.py            CSV/Excel/JSON → tabla booktabs
scripts/review.py           revisión del .tex y estadísticas
scripts/doi.py              entradas .bib a partir de DOI
scripts/merge.py            un PDF por fila de datos (correspondencia)
scripts/diff.py             PDF con los cambios entre dos versiones (latexdiff)
scripts/pdf.py              merge, extract, compress, protect, stamp, PDF/A
scripts/transcribe.py       escaneos y manuscritos: páginas, lotes y estado
scripts/diagram.py          Mermaid, Graphviz y PlantUML → PDF
scripts/chart.py            CSV/Excel/JSON → gráfico pgfplots
scripts/check_ats.py        revisión ATS de un CV en PDF
scripts/matrices.py           pasos de matrices con fracciones exactas
scripts/new.sh              copia una plantilla con tus preferencias
scripts/preferences.py      preferencias por defecto (idioma, paleta, fuente, papel, citas)
```

## Dependencias

Si falta TeX y puedes instalar paquetes (Debian/Ubuntu), instala lo que indica
la sección «Requirements» de `README.md` (o «Requisitos» de `README.es.md`). Si falta un paquete concreto, el
compilador lo dirá: instala solo ese.
