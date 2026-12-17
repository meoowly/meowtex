# Hoja de ruta de meowTeX

Revisión de las guías de [ndpvt-web/latex-document-skill](https://github.com/ndpvt-web/latex-document-skill)
(carpeta `references/`, 27 guías y 4 perfiles de conversión) frente a lo que
ya tiene meowTeX. El objetivo no es copiarlas, sino cubrir las mismas
necesidades con un diseño propio, multilingüe y con el estilo sobrio de
meowTeX.

## Lo que meowTeX ya hace mejor

- Motor de compilación con errores **explicados en es/en/pt** y detección de
  motor por idioma y escritura (el original solo detecta CJK).
- Normas de citación y formato (`formato=apa`, siete normas de citas) al crear el documento.
- Revisor ATS con puntuación y cobertura de palabras clave de una oferta.
- Pasos de matrices con aritmética exacta, pseudocódigo traducido,
  examen con solucionario del mismo archivo, conversor de Word sin pandoc.

## Lo que nos falta

| # | Bloque | Qué incluye | Dependencias |
|---|---|---|---|
| A ✓ | **Estructura de la skill** | `SKILL.md` como enrutador de flujos por tarea (crear, convertir, revisar, depurar…) y guías en `guides/` que Claude lee solo cuando las necesita. README bilingüe EN/ES. | — |
| B ✓ | **Datos y gráficos** | `table.py`: CSV → tabla `booktabs` con números alineados según el idioma. `chart.py`: CSV, Excel o JSON → gráfico `pgfplots` nativo (barras, apiladas, horizontales, líneas, áreas, dispersión, tarta) en Latin Modern y con la paleta. | — |
| C ✓ | **Calidad** | `review.py`: errores frecuentes (caracteres sin escapar, comillas rectas, `~` antes de `\ref`/`\cite`, `\\` para separar párrafos…), recuento de palabras y estadísticas, citas sin entrada en el `.bib` y entradas sin citar, paquetes no instalados. `doi.py`: entradas biblatex o BibTeX a partir de DOI. | red (DOI) |
| D ✓ | **Documentos dinámicos** | `merge.py`: correspondencia desde CSV (cartas, diplomas, certificados). Contenido condicional con interruptores. Formularios PDF rellenables. `diff.py`: PDF con cambios marcados (latexdiff). | latexdiff |
| E ✓ | **PDF** | Unir, extraer páginas, comprimir y proteger con contraseña; salida PDF/A y PDF etiquetado (accesible) desde `compile.py`. | qpdf |
| F ✓ | **Más plantillas** | Chuleta o tarjeta de referencia (3 variantes), libro, informe de laboratorio, factura, carta de presentación para empleo, CV académico, artículo genérico a dos columnas, ficha de una página; marcas de agua y páginas apaisadas. | — |
| G ✓ | **Diagramas externos** | Mermaid, Graphviz y PlantUML a PDF para incluirlos. | mmdc, graphviz, plantuml |
| H ✓ | **PDF o manuscrito a LaTeX** | Flujo para pasar apuntes escaneados o a mano a LaTeX con la visión de Claude, por lotes de páginas, con perfiles (matemáticas, empresa, legal, general). | poppler |

Orden propuesto: A → B → C → F → D → E → H → G (de más útil y sin
dependencias a más especializado). Cada bloque se entrega con pruebas en
`test.sh`, documentación y un avance.

## Nueva estructura de la skill

```
SKILL.md            enrutador: qué flujo seguir según la petición
guides/              una guía por tema, en español, cargada bajo demanda
  cv-ats.md  citation-styles.md  long-documents.md  errors.md
  tables-images.md  diagrams.md  math.md  code.md
  exams.md  poster.md  presentations.md  languages-fonts.md  conversion.md
  dynamic-documents.md  pdf.md  scanned-documents.md
scripts/            herramientas (compile, review, convert, table, chart, doi…)
templates/          plantillas
```

`SKILL.md` queda corto: tabla de decisión, el flujo común (elegir plantilla
→ redactar → compilar → revisar la vista previa → entregar) y, para cada tipo
de tarea, qué guía leer y qué script usar.
