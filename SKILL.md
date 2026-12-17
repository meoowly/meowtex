---
name: meowtex
description: Crea, convierte, compila y revisa documentos LaTeX profesionales en cualquier idioma - CV y résumé aptos para ATS, informes, tesis/TFG/TFM, trabajos APA, artículos IEEE, presentaciones, pósteres, exámenes con solucionario, tareas, apuntes y cartas formales - con normas de citación (APA, IEEE, Vancouver, Chicago, ISO 690, Harvard), diagramas, matemáticas paso a paso, código y pseudocódigo. Convierte Markdown y Word a LaTeX y explica los errores de compilación. Úsala cuando pidan un PDF, CV, resume, report, thesis, paper, slides, poster, exam, letter, "un documento en LaTeX", compilar un .tex o pasar un .md/.docx a LaTeX.
---

# meowTeX

Documentos LaTeX sobrios y profesionales, compilados con el motor propio de
meowTeX. `<skill>` es la carpeta de esta skill.

## Principios

1. **Idioma:** escribe en el idioma que pida la persona o, si no lo dice, en
   el que te escribe. Pásalo con `idioma=` para que fechas, «Figura»,
   «Teorema», «Pregunta», el pseudocódigo y los números se adapten solos.
2. **Datos reales:** usa solo lo que te den. Nunca inventes experiencia,
   cifras ni referencias bibliográficas. Si falta algo imprescindible,
   pregunta; si es secundario, omítelo.
3. **Herramientas antes que trabajo a mano:** compila con `compilar.py`,
   convierte con `convertir.py`, haz cuentas de matrices con `matrices.py`,
   revisa CV con `revisar_ats.py`.
4. **Mira el resultado:** genera la vista previa y revísala antes de entregar.
5. **Estilo:** Latin Modern por defecto, paletas sobrias, sin adornos. No
   cambies la fuente salvo que lo pida una norma o la persona.

## Qué hacer según la petición

| Petición | Flujo | Guía (léela antes de empezar) |
|---|---|---|
| CV, résumé, currículum | [CV](#flujo-cv) | `guias/cv-ats.md` |
| Informe, memoria, documentación | [Documento](#flujo-documento) | `guias/documentos-largos.md` si pasa de 5 páginas |
| Tesis, TFG, TFM | [Documento](#flujo-documento) | `guias/normas-citas.md`, `guias/documentos-largos.md` |
| Trabajo «con normas APA», artículo IEEE u otra norma | [Documento](#flujo-documento) | `guias/normas-citas.md` |
| Presentación, diapositivas | [Documento](#flujo-documento) | `guias/presentaciones.md` |
| Póster de congreso | [Documento](#flujo-documento) | `guias/poster.md` |
| Examen, prueba, test | [Examen](#flujo-examen) | `guias/examenes.md` |
| Tarea, ejercicios resueltos, apuntes | [Documento](#flujo-documento) | `guias/matematicas.md`, `guias/codigo.md` |
| Carta formal o de presentación | [Documento](#flujo-documento) | — |
| Tablas, figuras, imágenes | dentro de cualquier flujo | `guias/tablas-imagenes.md` |
| Diagramas de flujo, grafos, árboles, autómatas | dentro de cualquier flujo | `guias/diagramas.md` |
| Matemáticas, teoremas, matrices paso a paso | dentro de cualquier flujo | `guias/matematicas.md` |
| Código, pseudocódigo, algoritmos | dentro de cualquier flujo | `guias/codigo.md` |
| Documento en ruso, árabe, chino… o con varios idiomas | dentro de cualquier flujo | `guias/idiomas-fuentes.md` |
| Pasar un `.md`, `.docx`, `.odt` o `.html` a LaTeX | [Convertir](#flujo-convertir) | `guias/conversion.md` |
| «No compila», «arregla este .tex» | [Depurar](#flujo-depurar) | `guias/errores.md` |

`docs/referencia.md` tiene todas las opciones y comandos de los paquetes.
Consúltala cuando necesites algo que no está en la plantilla.

## Flujo: documento

1. **Plantilla.** Elige con la tabla y cópiala:

   | Petición | Plantilla |
   |---|---|
   | informe, reporte, memoria | `informe` |
   | tesis, TFG, TFM | `tesis` |
   | trabajo o ensayo con normas APA | `apa` |
   | artículo IEEE | `articulo-ieee` |
   | presentación | `presentacion` |
   | póster | `poster` |
   | tarea, boletín de ejercicios | `tarea` |
   | apuntes de clase | `apuntes` |
   | carta formal o de presentación | `carta` |

   Si nada encaja, parte de `informe`.

   ```bash
   <skill>/scripts/nuevo.sh <plantilla> <carpeta-de-trabajo>
   ```
2. **Opciones.** Ajusta `idioma=`, `citas=` y `formato=` en el `\usepackage`
   (ver `guias/normas-citas.md`).
3. **Contenido.** Sustituye todo el texto de ejemplo. Escapa `& % $ # _ { } ~ ^ \`
   en el texto. Números con `\num{}`, unidades con `\SI{}{}`.
4. **Compila** y **revisa** (ver [Compilar y revisar](#compilar-y-revisar)).
5. **Entrega** el PDF y, si la persona va a seguir editando, el `.tex` y el
   `.bib`. Di qué idioma y qué norma aplicaste.

## Flujo: CV

1. Lee `guias/cv-ats.md`.
2. Plantilla: `cv-ats` (por defecto), `cv-ats-junior` (estudiantes),
   `cv-ats-en` (EE. UU., en inglés) o `cv` (para entregar en mano).
3. Rellena solo con datos reales; pregunta lo imprescindible (nombre, contacto, experiencia).
4. Compila y ejecuta el revisor:

   ```bash
   python3 <skill>/scripts/revisar_ats.py <carpeta>/main.pdf --json [--oferta oferta.txt]
   ```
5. Corrige lo que marque como `error` o `aviso` y entrega.

## Flujo: examen

1. Lee `guias/examenes.md` y copia la plantilla `examen`.
2. Escribe preguntas y soluciones juntas.
3. Compila dos veces:

   ```bash
   python3 <skill>/scripts/compilar.py examen/main.tex --nombre examen
   python3 <skill>/scripts/compilar.py examen/main.tex --definir soluciones --nombre examen-soluciones
   ```
4. Comprueba el total de puntos y entrega los dos PDF.

## Flujo: convertir

```bash
python3 <skill>/scripts/convertir.py entrada.docx -o <carpeta-de-trabajo>/ --json
```

No reescribas el documento a mano. Después sigue `guias/conversion.md` para
repasar el resultado y compila.

## Flujo: depurar

1. Compila con `--json` y lee `errores[]`: archivo, línea, explicación y solución.
2. Corrige **solo el primer error** y vuelve a compilar; los siguientes suelen
   ser consecuencia del primero.
3. Si el error no está explicado, sigue `guias/errores.md`.

## Compilar y revisar

```bash
python3 <skill>/scripts/compilar.py <carpeta>/main.tex --vista --json
```

- El compilador elige pdfLaTeX, XeLaTeX o LuaLaTeX, y ejecuta Biber o BibTeX
  y las pasadas necesarias. No llames a `pdflatex` a mano.
- `ok: false` → [Depurar](#flujo-depurar).
- `avisos`: corrige citas o referencias sin definir, líneas fuera del margen
  y caracteres que la fuente no tiene.
- Abre las imágenes de `vistas` y revisa portada, márgenes, tablas, saltos de
  página, número de páginas y que no quede texto de ejemplo.

## Archivos

```
templates/<nombre>/main.tex   plantillas
tex/                          paquetes (el compilador los encuentra solo)
guias/                        guías por tema (léelas cuando la tabla lo indique)
docs/referencia.md            referencia completa de opciones y comandos
ejemplos/                     galerías: idiomas, diagramas, matemáticas, código, conversión
scripts/compilar.py           compila, explica errores, vistas previas
scripts/convertir.py          Markdown/Word → LaTeX
scripts/revisar_ats.py        revisión ATS de un CV en PDF
scripts/matrices.py           pasos de matrices con fracciones exactas
scripts/nuevo.sh              copia una plantilla
```

## Dependencias

Si falta TeX y puedes instalar paquetes (Debian/Ubuntu), instala lo que indica
la sección «Requirements» de `README.md` (o «Requisitos» de `README.es.md`). Si falta un paquete concreto, el
compilador lo dirá: instala solo ese.
