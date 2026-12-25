<div align="center">

[English](README.md) · **Español**

<img src="docs/img/cover.jpg" width="640" alt="Un gato apoyado en una hoja con una m, entre libros, un tintero y una taza">

# meowTeX

**Documentos LaTeX profesionales en cualquier idioma, con un motor de compilación que piensa por ti.**

Plantillas sobrias para el trabajo, la universidad y la investigación, normas
de citación (APA, IEEE, Vancouver, Chicago, ISO 690…) listas para usar y una
*skill* para que Claude, Codex, Gemini y otros asistentes de IA redacten y
compilen tus documentos.

[![Compilar y probar](https://github.com/meoowly/meowtex/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/meoowly/meowtex/actions/workflows/build.yml)
![LaTeX](https://img.shields.io/badge/LaTeX-pdf%20%7C%20Xe%20%7C%20Lua-1F3A5F)
![Idiomas](https://img.shields.io/badge/idiomas-es%20en%20pt%20fr%20de%20it%20ca%20ru%20ar%20%E2%80%A6-2E6DA4)
![Licencia](https://img.shields.io/badge/licencia-MIT-5F6368)

</div>

---

> Todo meowTeX está en inglés: opciones de los paquetes, comandos, entornos,
> flags y mensajes de los scripts, plantillas y ejemplos (`language=en`,
> `\cventry`, `\begin{code}`, `--output`). Tus documentos pueden estar en
> cualquier idioma con `language=` (por ejemplo, `language=es`).

## Plantillas

Plantillas agrupadas por uso. Todas compilan tal cual y aceptan las mismas opciones de idioma, fuente y paleta.

[Académicos e investigación](#académicos-e-investigación) · [Docencia y estudio](#docencia-y-estudio) · [Empleo](#empleo) · [Empresa y administración](#empresa-y-administración) · [Presentaciones y pósteres](#presentaciones-y-pósteres)

### Académicos e investigación

| Plantilla | Para qué sirve | Base |
|---|---|---|
| [`report`](skills/meowtex/templates/report/main.tex) | Informes técnicos o de gestión: portada, índice, tablas, gráficos y recuadros. | `article` + `meowtex` |
| [`thesis`](skills/meowtex/templates/thesis/main.tex) | TFG, TFM o tesis: preliminares, resumen bilingüe, capítulos, bibliografía y apéndices. | `report` + `meowtex` |
| [`apa`](skills/meowtex/templates/apa/main.tex) | Trabajo académico con **formato y citas APA 7** (portada de estudiante, doble espacio, encabezados APA). | `article` + `meowtex` |
| [`ieee-article`](skills/meowtex/templates/ieee-article/main.tex) | Artículo de congreso con la **clase oficial IEEEtran** y bibliografía IEEE. | `IEEEtran` |
| [`acm-article`](skills/meowtex/templates/acm-article/main.tex) | Artículo para actas de ACM con la **clase oficial acmart** (sigconf; opciones de revisión y anónimo). | `acmart` |
| [`lncs-paper`](skills/meowtex/templates/lncs-paper/main.tex) | Artículo para actas de Springer LNCS / LNAI / CCIS con la **clase oficial llncs**. | `llncs` |
| [`elsevier-article`](skills/meowtex/templates/elsevier-article/main.tex) | Artículo para revistas de Elsevier con la **clase oficial elsarticle** (formato preprint o de revista). | `elsarticle` |
| [`neurips-paper`](skills/meowtex/templates/neurips-paper/main.tex) | Artículo para NeurIPS: usa el estilo oficial del año, o un sustituto marcado hasta que lo añadas. | `neurips_YYYY` / `meowtex-mlconf` |
| [`article-2col`](skills/meowtex/templates/article-2col/main.tex) | Artículo genérico a dos columnas, con resumen a todo el ancho y figuras anchas. | `article` + `meowtex` |
| [`lab-report`](skills/meowtex/templates/lab-report/main.tex) | Informe de laboratorio: objetivo, método, tabla de datos, gráfica con ajuste por mínimos cuadrados, incertidumbres y conclusiones. | `article` + `meowtex-charts` |
| [`book`](skills/meowtex/templates/book/main.tex) | Libro a doble cara: portada, página de créditos y dedicatoria, partes, capítulos y apéndice; cabeceras según la página. | `book` + `meowtex` |

<table>
  <tr>
    <td align="center"><img src="docs/img/academic/report.webp" width="170" alt="Portada del informe"><br><sub>report</sub></td>
    <td align="center"><img src="docs/img/academic/report-inside.webp" width="170" alt="Página interior del informe"><br><sub>report (interior)</sub></td>
    <td align="center"><img src="docs/img/academic/thesis.webp" width="170" alt="Portada de la tesis"><br><sub>thesis</sub></td>
    <td align="center"><img src="docs/img/academic/thesis-chapter.webp" width="170" alt="Capítulo de la tesis"><br><sub>thesis (capítulo)</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/academic/apa.webp" width="170" alt="Artículo APA"><br><sub>apa</sub></td>
    <td align="center"><img src="docs/img/academic/ieee-article.webp" width="170" alt="Artículo IEEE"><br><sub>ieee-article</sub></td>
    <td align="center"><img src="docs/img/academic/article-2col.webp" width="170" alt="Artículo a dos columnas"><br><sub>article-2col</sub></td>
    <td align="center"><img src="docs/img/academic/lab-report.webp" width="170" alt="Informe de laboratorio"><br><sub>lab-report</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/academic/book.webp" width="170" alt="Portada del libro"><br><sub>book</sub></td>
    <td align="center"><img src="docs/img/academic/book-chapter.webp" width="170" alt="Capítulo del libro"><br><sub>book (capítulo)</sub></td>
    <td align="center"><img src="docs/img/academic/acm-article.webp" width="170" alt="Artículo ACM"><br><sub>acm-article</sub></td>
    <td align="center"><img src="docs/img/academic/lncs-paper.webp" width="170" alt="Artículo LNCS"><br><sub>lncs-paper</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/academic/elsevier-article.webp" width="170" alt="Artículo Elsevier"><br><sub>elsevier-article</sub></td>
    <td align="center"><img src="docs/img/academic/neurips-paper.webp" width="170" alt="Artículo NeurIPS"><br><sub>neurips-paper</sub></td>
  </tr>
</table>

### Docencia y estudio

| Plantilla | Para qué sirve | Base |
|---|---|---|
| [`exam`](skills/meowtex/templates/exam/main.tex) | Examen con tabla de puntos y **solucionario generado del mismo archivo**. | `exam` + `meowtex-exam` |
| [`homework`](skills/meowtex/templates/homework/main.tex) | Tarea o boletín de ejercicios resueltos. | `article` + `meowtex-math` |
| [`notes`](skills/meowtex/templates/notes/main.tex) | Apuntes de clase con margen ancho para notas, teoremas, código y pseudocódigo. | `article` + `meowtex` |
| [`cheatsheet`](skills/meowtex/templates/cheatsheet/main.tex) | Hoja de fórmulas en tres columnas apaisadas con bloques por tema. | `meowtex-cheatsheet` |
| [`cheatsheet-exam`](skills/meowtex/templates/cheatsheet-exam/main.tex) | Chuleta de examen densa: letra de 7 pt y tres columnas equilibradas. | `meowtex-cheatsheet` con `dense` |
| [`refcard`](skills/meowtex/templates/refcard/main.tex) | Tarjeta de referencia de órdenes (p. ej., Git) con tablas de clave y descripción. | `meowtex-cheatsheet` |

<table>
  <tr>
    <td align="center"><img src="docs/img/teaching/exam.webp" width="170" alt="Examen"><br><sub>exam</sub></td>
    <td align="center"><img src="docs/img/teaching/exam-solutions.webp" width="170" alt="Solucionario del examen"><br><sub>exam (solucionario)</sub></td>
    <td align="center"><img src="docs/img/teaching/homework.webp" width="170" alt="Tarea"><br><sub>homework</sub></td>
    <td align="center"><img src="docs/img/teaching/notes.webp" width="170" alt="Apuntes"><br><sub>notes</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="docs/img/teaching/cheatsheet.webp" width="340" alt="Hoja de fórmulas"><br><sub>cheatsheet</sub></td>
    <td align="center"><img src="docs/img/teaching/cheatsheet-exam.webp" width="170" alt="Chuleta de examen"><br><sub>cheatsheet-exam</sub></td>
    <td align="center"><img src="docs/img/teaching/refcard.webp" width="170" alt="Tarjeta de referencia"><br><sub>refcard</sub></td>
  </tr>
</table>

### Empleo

| Plantilla | Para qué sirve | Base |
|---|---|---|
| [`cv`](skills/meowtex/templates/cv/main.tex) | Currículum de una página, limpio y fácil de leer. | `article` + `meowtex-cv` |
| [`cv-ats`](skills/meowtex/templates/cv-ats/main.tex) | CV **apto para ATS**, cronológico inverso, para perfiles con experiencia. | `meowtex-cv` con `ats` |
| [`cv-ats-junior`](skills/meowtex/templates/cv-ats-junior/main.tex) | CV apto para ATS para recién titulados: formación y proyectos primero. | `meowtex-cv` con `ats` |
| [`cv-ats-en`](skills/meowtex/templates/cv-ats-en/main.tex) | *Résumé* en inglés de EE. UU., carta, híbrido (competencias primero). | `meowtex-cv` con `ats` |
| [`cv-executive`](skills/meowtex/templates/cv-executive/main.tex) | CV ejecutivo: resumen, logros destacados con cifras, alcance de cada puesto y consejos. | `meowtex-cv` con `ats` |
| [`cv-technical`](skills/meowtex/templates/cv-technical/main.tex) | CV técnico: habilidades agrupadas por área y proyectos destacados antes de la experiencia. | `meowtex-cv` con `ats` |
| [`cv-academic`](skills/meowtex/templates/cv-academic/main.tex) | CV académico: publicaciones con tu nombre en negrita, proyectos, docencia, dirección y ponencias. | `meowtex-cv` |
| [`cover-letter`](skills/meowtex/templates/cover-letter/main.tex) | Carta de presentación para un empleo con la misma cabecera y paleta que los CV. | `meowtex-letter` con `letterhead=cv` |

<table>
  <tr>
    <td align="center"><img src="docs/img/career/cv.webp" width="170" alt="CV"><br><sub>cv</sub></td>
    <td align="center"><img src="docs/img/career/cv-ats.webp" width="170" alt="CV apto para ATS"><br><sub>cv-ats</sub></td>
    <td align="center"><img src="docs/img/career/cv-ats-junior.webp" width="170" alt="CV ATS para recién titulados"><br><sub>cv-ats-junior</sub></td>
    <td align="center"><img src="docs/img/career/cv-ats-en.webp" width="170" alt="Résumé estadounidense"><br><sub>cv-ats-en</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/career/cv-academic.webp" width="170" alt="CV académico"><br><sub>cv-academic</sub></td>
    <td align="center"><img src="docs/img/career/cover-letter.webp" width="170" alt="Carta de presentación"><br><sub>cover-letter</sub></td>
    <td align="center"><img src="docs/img/career/cv-executive.webp" width="170" alt="CV ejecutivo"><br><sub>cv-executive</sub></td>
    <td align="center"><img src="docs/img/career/cv-technical.webp" width="170" alt="CV técnico"><br><sub>cv-technical</sub></td>
  </tr>
</table>

### Empresa y administración

| Plantilla | Para qué sirve | Base |
|---|---|---|
| [`letter`](skills/meowtex/templates/letter/main.tex) | Carta formal con membrete, fecha, asunto, firma y anexos. | `article` + `meowtex-letter` |
| [`invoice`](skills/meowtex/templates/invoice/main.tex) | Factura o presupuesto con **importes, IVA, retención y total calculados por LaTeX**. | `meowtex-invoice` |
| [`one-pager`](skills/meowtex/templates/one-pager/main.tex) | Ficha de una página de un proyecto o producto: franja de título, cifras clave y un gráfico. | `article` + `meowtex` |
| [`form`](skills/meowtex/templates/form/main.tex) | **Formulario PDF rellenable** (inscripción, solicitud, encuesta) o su versión en papel. | `meowtex-forms` |
| [`certificate`](skills/meowtex/templates/certificate/main.tex) | Certificado de asistencia o aprovechamiento, listo para **combinar** con una lista de personas. | `meowtex-dynamic` |

<table>
  <tr>
    <td align="center"><img src="docs/img/business/letter.webp" width="170" alt="Carta formal"><br><sub>letter</sub></td>
    <td align="center"><img src="docs/img/business/invoice.webp" width="170" alt="Factura"><br><sub>invoice</sub></td>
    <td align="center"><img src="docs/img/business/one-pager.webp" width="170" alt="Ficha de una página"><br><sub>one-pager</sub></td>
    <td align="center"><img src="docs/img/business/form.webp" width="170" alt="Formulario rellenable"><br><sub>form</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="docs/img/business/certificate.webp" width="340" alt="Certificado"><br><sub>certificate</sub></td>
  </tr>
</table>

### Presentaciones y pósteres

| Plantilla | Para qué sirve | Base |
|---|---|---|
| [`presentation`](skills/meowtex/templates/presentation/main.tex) | Diapositivas 16:9 con un tema Beamer sobrio. | `beamer` + tema `meowtex` |
| [`poster`](skills/meowtex/templates/poster/main.tex) | Póster científico A0 en dos columnas. | `tikzposter` + `meowtex-poster` |
| [`poster-landscape`](skills/meowtex/templates/poster-landscape/main.tex) | Póster A0 horizontal en tres columnas (o la medida del tablón). | `tikzposter` + `meowtex-poster` |

<table>
  <tr>
    <td colspan="2" align="center"><img src="docs/img/presentations/presentation.webp" width="340" alt="Diapositiva de título"><br><sub>presentation</sub></td>
    <td colspan="2" align="center"><img src="docs/img/presentations/presentation-blocks.webp" width="340" alt="Diapositiva con bloques"><br><sub>presentation (bloques)</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/presentations/poster.webp" width="170" alt="Póster científico"><br><sub>poster</sub></td>
    <td colspan="2" align="center"><img src="docs/img/presentations/poster-landscape.webp" width="340" alt="Póster horizontal"><br><sub>poster-landscape</sub></td>
  </tr>
</table>

Los PDF de todas las plantillas y ejemplos se generan en cada *push*: abre la
última ejecución de **Build and test** y descarga el artefacto `meowtex-pdf`. Para regenerar
estas capturas, ejecuta `scripts/previews.sh` desde la raíz del repositorio.

## Empezar

Las herramientas están en la carpeta `skills/meowtex/`. Los comandos de este
README se ejecutan desde ahí.

```bash
git clone https://github.com/meoowly/meowtex.git && cd meowtex/skills/meowtex

python3 scripts/preferences.py ask                    # una vez: idioma, paleta, fuente, papel…
scripts/new.sh report ~/documentos/mi-informe       # copia una plantilla con tus preferencias
python3 scripts/compile.py ~/documentos/mi-informe     # compila (acepta carpeta o .tex)
```

Tus preferencias son la base de cada documento nuevo: idioma, fuente,
paleta, tamaño de papel, norma de citas y motor de LaTeX. Cámbialas cuando quieras
(`scripts/preferences.py set color=wine`) o pide otra cosa para un documento
concreto. Como skill, meowTeX te las pregunta la primera vez que la
usas. Un `meowtex.json` en la carpeta de un proyecto (`set … --project DIR`)
manda sobre ellas en ese proyecto.

## El motor de compilación

`scripts/compile.py` es un compilador propio (Python, sin dependencias) que
sustituye a `latexmk` y añade lo que normalmente se hace a mano:

| Qué hace | Cómo |
|---|---|
| **Elige el motor** | Lee el documento: `% !TEX program`, paquetes (`fontspec`, `polyglossia`, `luacode`…), el `language` y la `font` de meowTeX y la escritura del texto (CJK, árabe, hebreo…). Árabe y hebreo van a LuaLaTeX; otras escrituras no latinas, a XeLaTeX; el resto, a pdfLaTeX. |
| **Bibliografía e índices** | Tras la primera pasada mira qué generó LaTeX: `.bcf` → Biber, `\bibdata` → BibTeX, `.idx` → makeindex, `.glo` → makeglossaries. |
| **Pasadas justas** | Repite hasta que el `.aux`, el índice y la bibliografía dejan de cambiar (máximo configurable). Si no hay nada que resolver, se detiene en una pasada. Tras una edición suele bastar una pasada; Biber y BibTeX solo se ejecutan si cambian las citas o el `.bib`. |
| **Nada dos veces** | Si nada de lo que leyó la última compilación ha cambiado, reutiliza el PDF al instante (`--force` recompila). |
| **Errores explicados** | Convierte los errores habituales (comando desconocido, `$` que falta, llaves, entornos, `&`, paquetes que faltan, caracteres Unicode, fuentes…) a una explicación y una solución, con archivo, línea y el fragmento de código. |
| **Avisos útiles** | Resume referencias y citas sin definir, líneas que se salen del margen, **caracteres que la fuente no tiene** y **idiomas sin patrones de separación silábica**. |
| **Recuperación automática** | Si los auxiliares están dañados, los borra y repite; si pdfLaTeX no admite un carácter, reintenta con XeLaTeX; si la caché de Biber está rota, la limpia. Nunca modifica tus archivos. |
| **Vistas previas** | `--preview` genera PNG de las páginas (`--preview-dpi`, `--preview-pages 1-3`) para revisarlas sin abrir el PDF. Con 5 páginas o más da la página 1 y una hoja-resumen con todas las páginas en miniatura: una imagen en lugar de decenas. |
| **PDF de archivo y accesible** | `--pdfa` genera PDF/A-2b (o 1b, 2u, 3b, 3u) y `--tagged`, un PDF etiquetado para lectores de pantalla, sin tocar el documento. |
| **Salida para agentes** | `--json` devuelve motor, pasadas, páginas, errores y avisos en una línea de JSON, sin campos vacíos. |

```bash
python3 scripts/compile.py thesis/main.tex --preview          # PDF + vistas previas
python3 scripts/compile.py doc.tex --engine lualatex --json # forzar motor y salida JSON
python3 scripts/compile.py tesis/main.tex --pdfa          # PDF/A para el repositorio
```

Ejemplo de error explicado:

```
✗ La compilación falló.

Error en main.tex, línea 4:
  Missing $ inserted.
  → El archivo mi_
  Hay un símbolo matemático fuera de modo matemático.
  Cómo arreglarlo: Rodea la expresión con $...$, o escapa el carácter si es texto: \_ \^{} \&.
```

Para pasar las fuentes a un coautor, a una revista o a Overleaf,
`scripts/export.py` empaqueta justo los archivos que leyó la compilación,
más los paquetes de meowTeX, en un zip que compila en cualquier sitio
(`--define` conserva una variante, como la hoja de soluciones):

```bash
python3 scripts/export.py tesis/main.tex           # tesis-overleaf.zip
```

## Revisar un documento

`scripts/review.py` lee el código fuente (siguiendo `\input`/`\include`) e
indica los problemas con archivo y línea antes de compilar o entregar:

- **Errores:** `25%` (empieza un comentario), `&`, `_` o `^` en texto
  normal, `\ref` a etiquetas inexistentes, etiquetas duplicadas, citas sin
  entrada en el `.bib`, claves duplicadas, paquetes no instalados.
- **Avisos:** falta `~` antes de `\ref`/`\cite`, comillas rectas, `\\` entre
  párrafos, `$$…$$`, `eqnarray`, `\bf`, `\label` antes de `\caption`,
  entradas del `.bib` sin campos obligatorios, paquetes obsoletos.
- **Notas:** etiquetas y entradas sin citar, palabras repetidas, `TODO`,
  frases muy largas.
- **Estadísticas:** palabras (total y por sección), frases, tiempo de
  lectura, legibilidad, figuras, tablas, ecuaciones y citas.

```bash
python3 scripts/review.py tesis/main.tex                  # informe + estadísticas
python3 scripts/review.py tesis/main.tex --statistics   # solo el recuento
```

Tres comprobaciones más antes de que un documento salga del todo:

- **`review.py --final`** compila y bloquea lo que no debe salir. Eso
  incluye `??` en el PDF, marcas de borrador, `\todo` y límites de páginas
  o palabras (`--pages`, `--words`). Con `--anonymous` comprueba además que
  no queden autores, correos ni agradecimientos, para la revisión ciega.
- **`grammar.py`** revisa ortografía y gramática con LanguageTool en el
  idioma del documento. Solo envía la prosa, nunca el LaTeX. Por defecto
  usa un servidor local.
- **`qa.py`** revisa cada página como la vería un lector: texto que se sale
  de la página o se solapa, líneas que invaden el margen, imágenes
  borrosas, páginas medio vacías y títulos huérfanos. Da una nota e
  imágenes solo de las páginas que hay que mirar.

```bash
python3 scripts/review.py articulo/main.tex --final --pages 8 --anonymous
python3 scripts/grammar.py articulo/main.tex
python3 scripts/qa.py articulo/main.tex --render qa/
```

## CV aptos para ATS

Muchas empresas filtran los CV con un ATS (*applicant tracking system*) que
lee el texto del PDF. La opción `ats` de `meowtex-cv` genera un diseño que
estos sistemas leen bien: una sola columna, nombres de sección estándar, sin
tablas ni iconos, separadores de texto, sin ligaduras ni guiones y con el
texto mapeado a Unicode. Los mismos comandos (`\cventry`, `\cvskill`…)
sirven para el diseño normal y para el ATS.

`scripts/check_ats.py` comprueba el PDF como lo haría un ATS y da una
puntuación: texto extraíble, fuentes, caracteres raros, contacto, secciones
estándar, posibles columnas, imágenes, páginas y fechas. Con `--job` compara
el CV con el texto de una oferta y lista las palabras clave que faltan.

```bash
python3 scripts/check_ats.py mi-cv.pdf --job oferta.txt
```

```
Revisión ATS de mi-cv.pdf
  ✓ Todas las fuentes están incrustadas y tienen mapa Unicode.
  ✓ Sección «Experiencia Profesional» encontrada.
  ! Palabras clave de la oferta: 11 de 14 aparecen en el CV.
  ! Faltan: terraform, ci/cd, kafka
Puntuación: 100/100
```

<img src="docs/img/career/cv-ats.webp" width="260" alt="CV apto para ATS">

## Diagramas

`meowtex-diagrams` dibuja con comandos cortos y la paleta de meowTeX:

- **Diagramas de flujo** para explicar código: `\startnode`, `\processnode`,
  `\decisionnode`, `\ionode` (entrada/salida), `\subroutinenode`, `\endnode`. Los nodos se
  apilan y se unen solos; `\connectyes`, `\connectno`, `\connectelbow` y
  `\connectback` resuelven ramas y bucles, con «Sí/No» en el idioma del documento.
- **Grafos:** `\vertex`, `\edge[peso]`, `\arc` (dirigido) y
  `\circulargraph{A,B,C}{A-B/3, B-C}`, que coloca los vértices solo.
- **Árboles:** `\tree{[Raíz [Hijo] [Hijo]]}` para jerarquías y `\binarytree` para estructuras de datos.
- **Autómatas:** `\state[initial, final]`, `\transition` y `\stateloop`.

<img src="docs/img/features/diagrams.webp" width="420" alt="Diagrama de flujo de una búsqueda lineal">

Galería completa en [`examples/diagrams/`](skills/meowtex/examples/diagrams/main.tex).

Los diagramas que ya existen en **Mermaid, Graphviz o PlantUML** se incluyen
tal cual: `\externaldiagram{flujo.mmd}` (también `.dot` y `.puml`), y el
compilador genera el PDF con `scripts/diagram.py` cuando cambia la fuente, en
Latin Modern y con el color del documento. Galería en
[`examples/external-diagrams/`](skills/meowtex/examples/external-diagrams/main.tex).

<img src="docs/img/features/external-diagrams.webp" width="300" alt="Diagrama de secuencia de Mermaid en un documento">

## Matemáticas

`meowtex-math` añade entornos de teoremas **traducidos al idioma del
documento** (`theorem`, `lemma`, `proposition`, `corollary`, `definition`,
`example`, `exercise`, `remark`, `proof`, `solution`), con una
línea de color o en recuadros (`boxed`), y notación para matrices:
`\mat`, `\determinant`, `\augmented` (con barra), `\rowops` (flecha con
operaciones de fila) y `\pivot`.

`scripts/matrices.py` hace las cuentas **con fracciones exactas** y escribe el
LaTeX de cada paso: eliminación de Gauss, Gauss-Jordan, inversa y
determinante. Así los pasos no tienen errores aritméticos.

```bash
python3 scripts/matrices.py gauss-jordan "2 1 -1 8; -3 -1 2 -11; -2 1 2 -3" --augmented 1
python3 scripts/matrices.py determinant "0 2 3; 4 5 6; 7 8 10" --language en
```

<img src="docs/img/features/math.webp" width="420" alt="Reducción de Gauss-Jordan paso a paso">

## Código y pseudocódigo

`meowtex-code` (lo carga `meowtex`) da listados de código en LaTeX puro, sin
Pygments ni `--shell-escape`, así que compila en cualquier sitio:

- `\begin{code}[file=main.py, caption=..., from=10]{python}`: recuadro
  con nombre de archivo, números de línea y leyenda numerada («Código 1»,
  «Listing 1», «Quelltext 1»… según el idioma). `\codefile` lo lee de un archivo.
- **Llamadas** `(*@\callout{1}@*)` dentro del código para explicarlo después
  sin llenarlo de comentarios, y `(*@\label{lin:x}@*)` para citar líneas con `\ref`.
- `terminal` para sesiones de consola, `codeoutput` para la salida de un programa
  y `\inlinecode{...}` para código en el texto.
- Además de los lenguajes de `listings` (Python, C, C++, Java, SQL, bash, R,
  MATLAB…): JavaScript, TypeScript, Go, Rust, Kotlin, Swift, JSON y YAML.

<img src="docs/img/features/code.webp" width="420" alt="Búsqueda binaria en Python con llamadas numeradas">

El **pseudocódigo** usa la sintaxis conocida de `algpseudocode` (`\If`,
`\For`, `\While`, `\Function`, `\Return`…), pero las palabras clave salen en
el idioma del documento: «mientras … hacer / fin mientras», «pour tout … faire»,
«solange … tue»…

```latex
\begin{algo}[Algoritmo de Euclides][alg:euclides]
  \Require enteros $a \ge b \ge 0$
  \Function{Euclides}{$a, b$}
    \While{$b \neq 0$} \State $(a, b) \gets (b, a \bmod b)$ \EndWhile
    \State \Return $a$
  \EndFunction
\end{algo}
```

<img src="docs/img/features/pseudocode.webp" width="420" alt="Algoritmo de Euclides en pseudocódigo">

Galería completa en [`examples/code/`](skills/meowtex/examples/code/main.tex).

## Docencia y documentos académicos

- **Examen con solucionario.** Las soluciones se escriben junto a cada pregunta
  y solo aparecen en la versión del profesor, que sale del mismo archivo:

  ```bash
  python3 scripts/compile.py exam.tex                                   # alumnos
  python3 scripts/compile.py exam.tex --define solutions --name exam-solutions
  ```

  Admite opción múltiple, casillas, huecos para completar, apartados y
  líneas para responder. «Pregunta», «puntos», «Solución», «Página 1 de 2» y
  la tabla de notas salen en el idioma del documento.
- **Tarea:** `\compactheader` (título, asignatura, alumno y fecha en un bloque) y
  ejercicios con `exercise` + `solution`, numerados 1, 2, 3 (`continuous`).
- **Apuntes:** opción `marginnotes` de `meowtex` para un margen ancho con
  `\margintext{...}`.
- **Carta formal:** membrete discreto, lugar y fecha en el idioma de la carta,
  «Asunto», despedida, firma, anexos y copias.
- **Póster:** tema sobrio para `tikzposter`; `scaled` permite usar
  diagramas y tablas pensados para un artículo sin que se descuadren.

## Tablas y gráficos desde datos

Dale un CSV, un Excel o un JSON y escribe el LaTeX por ti, sin copiar
números a mano:

```bash
python3 scripts/table.py ventas.csv --total --caption "Ventas por región" -o tabla.tex
python3 scripts/chart.py ventas.csv --type bars --ylabel "Miles de €" -o grafico.tex
```

- Detecta el separador y si los números van como `1.234,5` o `1,234.5`
  (también con `%`, símbolos de moneda o negativos `(3)`).
- Las tablas usan `booktabs` y columnas `siunitx` alineadas por la coma, con
  fila de total opcional o `longtable` para datos largos.
- Gráficos: quince tipos (barras, líneas, distribuciones, relaciones y
  proporciones, abajo) más barras de error, con el estilo del paquete
  `meowtex-charts` (colores de la paleta, rejilla suave, marcadores legibles
  en blanco y negro).
- Los números se muestran con el separador decimal del idioma del documento.

<table>
  <tr>
    <td align="center"><img src="docs/img/charts/bars.webp" width="200" alt="Barras agrupadas"><br><sub>Barras agrupadas · <code>bars</code></sub></td>
    <td align="center"><img src="docs/img/charts/stacked.webp" width="200" alt="Barras apiladas"><br><sub>Barras apiladas · <code>stacked</code></sub></td>
    <td align="center"><img src="docs/img/charts/hbars.webp" width="200" alt="Barras horizontales"><br><sub>Barras horizontales · <code>bars-h</code></sub></td>
    <td align="center"><img src="docs/img/charts/combo.webp" width="200" alt="Barras y línea"><br><sub>Barras y línea · <code>combo</code></sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/charts/lines.webp" width="200" alt="Líneas"><br><sub>Líneas · <code>lines</code></sub></td>
    <td align="center"><img src="docs/img/charts/area.webp" width="200" alt="Áreas apiladas"><br><sub>Áreas apiladas · <code>area</code></sub></td>
    <td align="center"><img src="docs/img/charts/steps.webp" width="200" alt="Escalones"><br><sub>Escalones · <code>steps</code></sub></td>
    <td align="center"><img src="docs/img/charts/errors.webp" width="200" alt="Barras de error"><br><sub>Barras de error · <code>lines --error</code></sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/charts/histogram.webp" width="200" alt="Histograma"><br><sub>Histograma · <code>histogram</code></sub></td>
    <td align="center"><img src="docs/img/charts/boxplot.webp" width="200" alt="Diagrama de caja"><br><sub>Diagrama de caja · <code>boxplot</code></sub></td>
    <td align="center"><img src="docs/img/charts/scatter.webp" width="200" alt="Dispersión"><br><sub>Dispersión · <code>scatter</code></sub></td>
    <td align="center"><img src="docs/img/charts/bubble.webp" width="200" alt="Burbujas"><br><sub>Burbujas · <code>bubble</code></sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/charts/heatmap.webp" width="200" alt="Mapa de calor"><br><sub>Mapa de calor · <code>heatmap</code></sub></td>
    <td align="center"><img src="docs/img/charts/pie.webp" width="200" alt="Tarta"><br><sub>Tarta · <code>pie</code></sub></td>
    <td align="center"><img src="docs/img/charts/donut.webp" width="200" alt="Rosquilla"><br><sub>Rosquilla · <code>donut</code></sub></td>
    <td align="center"><img src="docs/img/charts/radar.webp" width="200" alt="Radar"><br><sub>Radar · <code>radar</code></sub></td>
  </tr>
</table>

Todos salen de los archivos de
[`examples/charts/data`](skills/meowtex/examples/charts/data); `examples/charts/generate.sh`
tiene las órdenes exactas.

## Documentos dinámicos

- **Combinación de correspondencia.** Escribe `\field{nombre}` en una plantilla
  y obtén un PDF por cada fila de un CSV, un Excel o un JSON, o uno solo con
  todas. El texto puede depender de la fila (`\iffield`, `\iffieldis`).

  ```bash
  python3 scripts/merge.py templates/certificate/main.tex templates/certificate/participants.csv \
    --name "certificado-{codigo}"
  ```
- **Varias versiones de un archivo.** `\when{profesor}{…}` y
  `\begin{variant}{larga}…\end{variant}` se activan en el documento o con
  `compile.py --define profesor`.
- **Formularios PDF rellenables.** Campos de texto, áreas, casillas, botones de
  opción y listas desplegables con la etiqueta encima, y una versión para
  imprimir desde el mismo archivo (`--define printable`).
- **Control de cambios.** `scripts/diff.py antiguo.tex nuevo.tex` (o
  `--git HEAD~3`) genera un PDF con lo añadido subrayado y lo borrado tachado,
  con `latexdiff`.

## Herramientas PDF

`scripts/pdf.py` resuelve las tareas habituales con PDF ya hechos, con
mensajes tan claros como los del compilador:

```bash
python3 scripts/pdf.py merge portada.pdf tesis.pdf anexos.pdf -o completo.pdf
python3 scripts/pdf.py extract tesis.pdf 1-3,10-z -o extracto.pdf
python3 scripts/pdf.py compress informe.pdf --quality screen     # para el correo
python3 scripts/pdf.py protect contrato.pdf --password "…" --no-copy
python3 scripts/pdf.py stamp informe.pdf --text BORRADOR
python3 scripts/pdf.py pdfa escaneado.pdf                          # PDF/A-2b
```

También rellena formularios que te envían, tengan campos o no: `fields` los
lista, `fill` escribe los valores (o coloca texto junto a una etiqueta impresa,
como "Fecha"), `--flatten` congela el resultado y `grid` dibuja una cuadrícula
de coordenadas para colocar texto en un formulario escaneado. Nunca firma por
ti.

```bash
python3 scripts/pdf.py fields solicitud.pdf
python3 scripts/pdf.py fill solicitud.pdf valores.json --flatten -o relleno.pdf
```

También `split`, `rotate`, `unprotect` e `info`. La salida nunca
sobrescribe la entrada, la compresión nunca devuelve un archivo mayor y las
contraseñas no aparecen en la lista de procesos.

## De escaneos y manuscritos a LaTeX

Para PDF escaneados, fotos o apuntes a mano, `scripts/transcribe.py` prepara
las páginas para que el asistente las lea y transcriba en lotes pequeños, con
perfiles para texto general, apuntes, matemáticas, documentos de empresa y
textos legales. Las lecturas dudosas se marcan (`\doubtful`, `\unreadable`) en
vez de adivinarse, se cuentan al final de la versión de trabajo y desaparecen
en la final.

```bash
python3 scripts/transcribe.py prepare apuntes.pdf --profile math --halves
python3 scripts/transcribe.py status apuntes-latex     # siguiente lote y sus imágenes
python3 scripts/compile.py apuntes-latex/main.tex --define clean --name final
```

## Resúmenes y chuletas de PDF largos

`scripts/source.py` permite al asistente trabajar con un libro de 500 páginas sin
leerlo entero: primero muestra el índice y el número de páginas, da la
extensión por defecto de cada tipo de documento (chuleta, resumen ejecutivo,
resumen de estudio, apuntes completos, diapositivas), extrae texto plano solo
de las páginas necesarias, señala las páginas que conviene ver como imagen y
divide los libros grandes en bloques por capítulo para subagentes. El texto
extraído queda en caché, así que los cambios posteriores no vuelven a leer
el PDF.

```bash
python3 scripts/source.py outline fisica.pdf                  # capítulos, páginas, coste
python3 scripts/source.py length --kind cheatsheet --pdf fisica.pdf
python3 scripts/source.py text fisica.pdf --pages 45-60
python3 scripts/source.py chunks fisica.pdf --kind study      # un bloque por subagente
```

## De Markdown o Word a LaTeX

`scripts/convert.py` convierte un `.md` o un `.docx` en un documento meowTeX
completo: títulos, listas, tablas con `booktabs`, imágenes, enlaces, notas al
pie, fórmulas, bloques de código (`code`, `terminal`, `codeoutput`) y avisos.
Las alertas de GitHub (`> [!NOTE]`, `> [!WARNING]`) y los bloques `::: note`
se convierten en los recuadros `note`, `warning` y `tip`.

```bash
python3 scripts/convert.py apuntes.md --compile           # apuntes.tex + PDF
python3 scripts/convert.py informe.docx -o salida/ --title-page  # imágenes en salida/img/
```

Usa pandoc si está instalado (lee también `.odt`, `.html`, `.rtf`, `.epub` y
las ecuaciones de Word con total fidelidad). Si no, recurre a un conversor
propio, solo con la biblioteca estándar de Python, que cubre lo habitual de
Markdown y Word, ecuaciones incluidas. El idioma se detecta del texto
(`--language` para fijarlo).

## Idiomas

Todas las plantillas aceptan `language=`: `es`, `es-mx` (México: punto decimal), `en`, `en-gb`, `pt`, `pt-br`,
`fr`, `de`, `it`, `ca`, `gl`, `eu`, `nl`, `pl`, `ru`, `uk`, `el`, `ar`, `he`, o
cualquier nombre de idioma de `babel`. meowTeX ajusta la separación silábica,
los nombres («Tabla», «Índice», «Referencias»…), las fechas, las comillas, la
**coma o el punto decimal** de `siunitx` y sus propios textos (recuadros,
palabras clave). Con `secondary=en/fr` puedes mezclar idiomas en un mismo
documento, por ejemplo para el *abstract* de una tesis.

<img src="docs/img/features/languages.webp" alt="El mismo informe en francés, ruso y árabe">

En [`examples/languages/`](skills/meowtex/examples/languages/) hay el mismo informe en ocho idiomas.
Para escrituras no latinas basta con elegir una fuente que las cubra
(`font={DejaVu Serif}`, `font={Noto Naskh Arabic}`…).

## Normas de citación y formato

```latex
\usepackage[language=es, citations=apa]{meowtex}     % citas y bibliografía
\addbibresource{references.bib}
...
\textcite{knuth1984} · \parencite{lamport1994}
\printbibliography
```

| `citations=` | Norma | Uso habitual |
|---|---|---|
| `apa` | APA 7.ª ed. | Psicología, educación, ciencias sociales |
| `ieee` | IEEE | Ingeniería, informática |
| `vancouver` | Vancouver / ICMJE | Medicina y ciencias de la salud |
| `chicago` | Chicago autor-fecha | Humanidades, historia |
| `iso690` | ISO 690 | Normas nacionales basadas en ISO |
| `harvard` | Autor-año genérico | Negocios, economía |
| `numeric` | Numérica compacta | Ciencias en general |

Además, `format=apa` aplica el **formato de página APA 7** (Times 12 pt, doble
espacio, márgenes de 2,54 cm, sangría, encabezados por niveles y portada de
estudiante), y la plantilla `ieee-article` usa la clase oficial del IEEE.

Los artículos para ACM, Springer LNCS, Elsevier y NeurIPS también tienen
plantillas con las clases oficiales. Si un congreso rechaza el artículo,
`scripts/venue.py` lo pasa al formato del siguiente. Reescribe autores,
afiliaciones, resumen, palabras clave, estilo de bibliografía y comandos de
cita para la nueva clase, y dice qué queda pendiente:

```bash
python3 scripts/venue.py articulo/main.tex --to lncs   # IEEE -> Springer LNCS
```

¿Ya tienes tu documento y solo quieres una tabla, una figura o una sección
para pegar? Pide "solo el cuerpo". `scripts/snippet.py` compila el fragmento
dentro de tu preámbulo y te dice qué paquetes añadir:

```bash
python3 scripts/snippet.py check tabla.tex --preamble tesis/main.tex
```

¿Tienes DOI? `scripts/doi.py` escribe las entradas a partir de los metadatos
oficiales (doi.org y Crossref), con acrónimos protegidos, `--` en las páginas
y claves legibles, y nunca añade dos veces el mismo DOI:

```bash
python3 scripts/doi.py 10.1038/nature14539 10.1109/CVPR.2016.90 --bib references.bib
```

¿Usas Zotero, Mendeley o EndNote? `scripts/bib.py` importa exportaciones
CSL-JSON, `.bib` y `.ris`, o lee directamente un Zotero abierto. Conserva tus
claves de cita y omite las obras que ya tienes. Después, `bib.py coverage`
revisa cómo cita el documento: entradas que faltan o sobran, la misma obra
con dos claves, secciones sin fuentes y la antigüedad de la bibliografía.

```bash
python3 scripts/bib.py zotero --collection "Tesis" --bib references.bib
python3 scripts/bib.py coverage main.tex
```

## Estilo

- **Tipografía:** Latin Modern, la clásica de LaTeX (por defecto, también en
  CV y diapositivas), TeX Gyre Termes (tipo Times), Pagella (tipo Palatino) o
  Heros (sin serifa), con matemáticas a juego. Con XeLaTeX o LuaLaTeX
  puedes usar cualquier fuente del sistema: `font={Source Serif 4}`.
- **Color:** trece paletas discretas que se eligen con `color=NOMBRE`. De dos
  tonos, con series variadas en los gráficos: `blue` (predeterminada), `ocean`
  (la de los CV), `gray` (blanco y negro), `green`, `burgundy`, `slate`,
  `teal`, `earth` y `navy-gold`. De un solo tono, con títulos, recuadros y
  gráficos a juego: `blues`, `greens`, `wine` (carmesí y vino) y `plum`.
  Puedes crear las tuyas con `\mtxdefinepalette`.

<table>
  <tr>
    <td align="center"><img src="docs/img/features/palettes.webp" width="400" alt="Paletas de dos tonos"></td>
    <td align="center" valign="top"><img src="docs/img/features/palettes-shades.webp" width="400" alt="Paletas de un solo tono"></td>
  </tr>
</table>

- **Opciones:** `compact` (márgenes de 2 cm), `sans` (texto sin serifa).

La referencia completa de opciones y comandos está en
[`docs/reference.md`](skills/meowtex/docs/reference.md) (en inglés).

## Por qué meowTeX

Una skill se paga en contexto, así que meowTeX carga poco (tokens
estimados como bytes ÷ 4):

| Qué se carga | Tokens |
|---|--:|
| Descripción, en todas las conversaciones | ~220 |
| `SKILL.md`, al activarse la skill | ~4.000 |
| Una guía media, solo cuando hace falta | ~870 |

- **Paquetes de LaTeX propios (19),** de modo que las 33 plantillas
  comparten aspecto y opciones.
- **Cualquier idioma** con `language=`, incluidas escrituras de derecha a
  izquierda y cirílicas.
- **Scripts de Python que solo usan la biblioteca estándar.** La mayoría
  responden con una línea de JSON en lugar de instrucciones largas.
- **Una CI que compila todas las plantillas** en cada cambio.
- **Una sola skill para todos los asistentes.** Sigue el formato abierto
  [Agent Skills](https://agentskills.io), y la misma carpeta se instala en
  Claude, Codex, Gemini CLI y los demás.

## Instalar como skill

meowTeX es una [Agent Skill](https://agentskills.io), la carpeta
[`skills/meowtex/`](skills/meowtex/), y todos los asistentes usan esa misma
carpeta:

| Asistente | Instalación |
|---|---|
| Claude Code | `/plugin marketplace add meoowly/meowtex` y luego `/plugin install meowtex@meowtex` |
| claude.ai, app de escritorio de Claude | sube [`meowtex.zip`](https://github.com/meoowly/meowtex/releases/latest/download/meowtex.zip) en **Customize → Skills** |
| Codex (CLI, extensión del IDE, app de escritorio de ChatGPT) | `codex plugin marketplace add meoowly/meowtex` y luego `codex plugin add meowtex@meowtex` |
| Gemini CLI | `gemini extensions install https://github.com/meoowly/meowtex` |
| Cursor, GitHub Copilot, OpenCode y otros | `npx skills add meoowly/meowtex` |
| Cualquier otro que lea Agent Skills | descomprime [`meowtex.zip`](https://github.com/meoowly/meowtex/releases/latest/download/meowtex.zip) en su carpeta de skills, normalmente `~/.agents/skills/` |

Las demás formas de instalarla en cada uno, cómo actualizarla y qué se ha
probado están en [docs/install.md](docs/install.md) (en inglés).

## Requisitos

TeX Live 2022 o posterior y Python 3.8+. En Debian/Ubuntu:

```bash
sudo apt install texlive-latex-recommended texlive-latex-extra texlive-fonts-recommended \
  texlive-science texlive-xetex texlive-luatex texlive-publishers texlive-bibtex-extra biber \
  texlive-lang-spanish texlive-lang-english texlive-lang-european texlive-lang-french \
  texlive-lang-german texlive-lang-italian texlive-lang-portuguese texlive-lang-cyrillic \
  lmodern tex-gyre fonts-texgyre fonts-texgyre-math poppler-utils pandoc latexdiff \
  qpdf ghostscript graphviz plantuml librsvg2-bin
npm install -g @mermaid-js/mermaid-cli   # diagramas Mermaid (opcional)
```

`pandoc` es opcional: solo lo usa `convert.py`, que funciona también sin él.
`latexdiff` solo hace falta para `diff.py`; `qpdf` y Ghostscript, para `pdf.py`;
y Graphviz, PlantUML y mermaid-cli, para los diagramas externos.

`scripts/doctor.py` comprueba lo que necesita cada flujo (`--for citations,venues`,
`--all`) y nombra el paquete que da lo que falta; `--install` lo instala con apt.

En macOS, [MacTeX](https://tug.org/mactex/); en Windows, [TeX Live](https://tug.org/texlive/) o [MiKTeX](https://miktex.org/).

## Qué ejecuta y qué envía

meowTeX ejecuta sus propios scripts de Python y shell, TeX y las herramientas
de PDF y diagramas de la lista anterior, en la máquina donde trabaja el
asistente. No tiene servidor, cuentas ni telemetría. Solo usa la red para:

- **Referencias por DOI:** `doi.py` envía el DOI a doi.org o, si falla, a
  api.crossref.org.
- **Imágenes de la web** enlazadas en un documento que conviertes:
  `convert.py` las descarga.
- **Gramática en el servidor público de LanguageTool:** solo con `grammar.py
  --public`, que envía el texto y necesita tu consentimiento. Por defecto usa
  un servidor en tu propia máquina.
- **Herramientas que faltan:** `doctor.py --install` instala paquetes del
  sistema, y `diagram.py` descarga de npm una versión fija de mermaid-cli si
  `mmdc` no está instalado.

El detalle está en [PRIVACY.md](PRIVACY.md) (en inglés).

## Como *skill*

[`SKILL.md`](skills/meowtex/SKILL.md) es un enrutador: según lo que pidas (un CV, una tesis,
un examen, convertir un Word, arreglar un `.tex` que no compila…) indica al
asistente qué flujo seguir, qué plantilla usar y qué guía de
[`guides/`](skills/meowtex/guides/) leer. Las guías (CV y ATS, normas de citación, documentos
largos, errores, tablas, diagramas, matemáticas, código, exámenes, pósteres,
presentaciones, idiomas, conversión, documentos dinámicos, PDF, escaneos,
corrección, congresos y revistas, fragmentos y Overleaf) solo se cargan cuando hacen falta, así
que la skill sigue siendo ligera.

Para instalarla, mira [Instalar como skill](#instalar-como-skill).

Ejemplos de peticiones: *«Hazme un CV en inglés a partir de este texto»*,
*«Convierte estas notas en un trabajo con normas APA»*, *«Prepara un artículo
IEEE con estos resultados»*.

## Estructura

```
meowtex/
├── skills/meowtex/              la skill: lo que instala cada asistente
│   ├── SKILL.md                 instrucciones para el asistente (enrutador de flujos)
│   ├── guides/                  guías por tema (en inglés) que el asistente lee bajo demanda
│   ├── scripts/
│   │   ├── compile.py           motor de compilación
│   │   ├── new.sh               crea un documento desde una plantilla
│   │   ├── check_ats.py         revisa si un CV en PDF es legible para un ATS
│   │   ├── matrices.py          pasos de Gauss, inversa y determinante en LaTeX
│   │   ├── convert.py           Markdown o Word → LaTeX (con pandoc o sin él)
│   │   ├── review.py            revisión del código, citas y estadísticas
│   │   ├── doi.py               entradas .bib a partir de DOI
│   │   ├── qa.py                revisión visual página a página (desbordes, solapes, imágenes)
│   │   ├── snippet.py           fragmentos para tu propio .tex: comprobación, paquetes, solo el cuerpo
│   │   ├── venue.py             pasar un artículo a otro congreso o revista
│   │   ├── bib.py               importar de Zotero / CSL-JSON / RIS, cobertura de citas
│   │   ├── table.py             CSV, Excel o JSON → tabla booktabs
│   │   ├── chart.py             CSV, Excel o JSON → gráfico pgfplots
│   │   ├── merge.py             correspondencia: un PDF por fila de datos
│   │   ├── diff.py              PDF con los cambios entre dos versiones
│   │   ├── pdf.py               merge, extract, compress, protect, stamp, PDF/A
│   │   ├── transcribe.py        escaneos y manuscritos: páginas, lotes y estado
│   │   ├── source.py            PDF fuente largos: índice, extensión, texto por páginas, bloques
│   │   ├── diagram.py           Mermaid, Graphviz y PlantUML → PDF
│   │   └── doctor.py            qué falta en este equipo y cómo instalarlo
│   ├── tex/                     paquetes: meowtex, meowtex-language, meowtex-citations,
│   │                            meowtex-cv, meowtex-diagrams, meowtex-math, meowtex-code,
│   │                            meowtex-exam, meowtex-letter, meowtex-poster,
│   │                            meowtex-charts, meowtex-cheatsheet, meowtex-invoice,
│   │                            meowtex-dynamic, meowtex-forms, meowtex-transcription,
│   │                            meowtex-base, meowtex-mlconf y el tema Beamer
│   ├── templates/               report, thesis, book, apa, ieee-article, acm-article,
│   │                            lncs-paper, elsevier-article, neurips-paper, article-2col,
│   │                            lab-report, cv, cv-ats*, cv-academic, cover-letter, letter,
│   │                            invoice, one-pager, presentation, poster, exam, homework,
│   │                            notes, cheatsheet, cheatsheet-exam, refcard, certificate,
│   │                            form
│   ├── examples/languages/      el mismo documento en ocho idiomas
│   ├── examples/diagrams/       galería de diagramas
│   ├── examples/external-diagrams/  Mermaid, Graphviz y PlantUML
│   ├── examples/math/           teoremas y matrices paso a paso
│   ├── examples/code/           listados de código y pseudocódigo
│   ├── examples/charts/         tablas y gráficos generados desde CSV, Excel y JSON
│   ├── examples/conversion/     Markdown y Word de prueba para convert.py
│   ├── docs/reference.md        todas las opciones y comandos de los paquetes
│   └── agents/openai.yaml       nombre y descripción para la lista de skills de Codex
├── scripts/                     para el repositorio, no forman parte de la skill
│   ├── test.sh                  batería de pruebas (la usa la CI)
│   ├── build.sh                 compila todas las plantillas en build/
│   ├── previews.sh              regenera las imágenes del README
│   ├── package.sh               meowtex.zip, la extensión de Gemini CLI y el zip para OpenAI
│   ├── assistants.sh            instala la skill con las herramientas de cada asistente y lo comprueba
│   └── release.py               prepara una versión nueva
├── tests/                       documentos rotos y datos de muestra para las pruebas
├── docs/                        guía de instalación, hoja de ruta y capturas
├── .claude-plugin/              plugin y marketplace de Claude Code (también lo lee Codex)
├── plugin.json                  manifiesto Agent Plugins (Codex y otros)
└── gemini-extension.json        extensión de Gemini CLI
```

## Contribuir

Los arreglos de errores pueden llegar directamente como pull request. Para
una función, plantilla o script nuevo, abre antes una propuesta (*feature
request*). Las reglas están en [CONTRIBUTING.md](CONTRIBUTING.md) (en
inglés): todo en inglés, solo la biblioteca estándar de Python y paquetes
de TeX Live, una prueba por cada cambio y un tope de 16 KB para
`SKILL.md`. Los problemas de seguridad se reportan como indica
[SECURITY.md](SECURITY.md), no en issues públicos.

Lo que viene está en la [hoja de ruta](docs/roadmap.md) (en inglés).

## Proyectos relacionados

meowTeX tomó ideas de estos proyectos. Gracias a sus autores.

- [ndpvt-web/latex-document-skill](https://github.com/ndpvt-web/latex-document-skill): la skill generalista de LaTeX que inspiró meowTeX.
- [koppor/koppor-skills](https://github.com/koppor/koppor-skills): revisión de la prosa con LanguageTool y chequeo final de artículos (`grammar.py`, `review.py --final`).
- [flonat/claude-research](https://github.com/flonat/claude-research): pulido visual y paso de un artículo a otra revista o congreso (`qa.py`, `venue.py`).
- [lingzhi227/agent-research-skills](https://github.com/lingzhi227/agent-research-skills): plantillas de congresos.
- [wenlzhang/beamer-skill](https://github.com/wenlzhang/beamer-skill): notas del orador y diagramas de Gantt en Beamer.
- [hameefy/claude-latex-skill](https://github.com/hameefy/claude-latex-skill): modo fragmento (`snippet.py`).

## Licencia

[MIT](LICENSE).
