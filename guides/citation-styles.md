# Guía: normas de citación y formato

## Qué opción usar

| La persona pide | Plantilla | Opciones |
|---|---|---|
| «Normas APA» (trabajo, ensayo, TFG en psicología o educación) | `apa` | `format=apa, citations=apa` |
| Artículo para IEEE | `ieee-article` | clase IEEEtran, `\bibliographystyle{IEEEtran}` |
| Vancouver (ciencias de la salud) | `report` o `thesis` | `citations=vancouver` |
| Chicago autor-fecha (humanidades, historia) | `report` o `thesis` | `citations=chicago` |
| ISO 690 (muchas universidades europeas) | `report` o `thesis` | `citations=iso690` |
| Harvard | `report` o `thesis` | `citations=harvard` |
| «Numeradas», sin norma concreta | `report` | `citations=numeric` |

`format=apa` cambia la página entera (Times 12, doble espacio, márgenes de
2,54 cm, encabezados APA, portada de estudiante). `citations=` solo cambia citas
y bibliografía. Se pueden combinar.

Si piden una guía de su universidad que no está en la lista, parte de la
norma más cercana, ajusta márgenes, interlineado y fuente, y di qué has supuesto.

## Citar

```latex
\addbibresource{references.bib}   % en el preámbulo
...
\textcite{garcia2024} demostró ...   % narrativa: García (2024) demostró
... como se ha visto \parencite{garcia2024}.   % (García, 2024)
... \parencite[p.~12]{garcia2024}             % con página
\printbibliography                 % donde vaya la bibliografía
```

En IEEE (BibTeX): `\cite{clave}` y al final
`\bibliographystyle{IEEEtran}\bibliography{references}`.

## El archivo .bib

| Tipo | Para | Campos mínimos |
|---|---|---|
| `@article` | artículo de revista | author, title, journal, year, volume, pages, doi |
| `@book` | libro | author, title, publisher, year |
| `@incollection` | capítulo de libro | author, title, booktitle, editor, publisher, year, pages |
| `@inproceedings` | ponencia de congreso | author, title, booktitle, year, pages |
| `@thesis` | tesis | author, title, institution, year, type |
| `@online` | página web | author o organization, title, url, urldate, year |
| `@report` | informe técnico | author, title, institution, year, number |

Reglas:

- Autores separados por `and`: `author = {García López, Ana and Smith, John}`.
- Organizaciones entre llaves dobles: `author = {{Organización Mundial de la Salud}}`.
- Mayúsculas que deben conservarse, entre llaves: `title = {Redes {LSTM} en {España}}`.
- Incluye el DOI cuando exista; APA e IEEE lo muestran.

## Referencias desde DOI

Si la persona da DOI (o enlaces `https://doi.org/…`), no escribas la entrada
a mano:

```bash
python3 scripts/doi.py 10.1038/nature14539 10.1109/CVPR.2016.90 --bib references.bib
```

Consulta los metadatos oficiales (doi.org y Crossref), protege acrónimos con
llaves, pone `--` en los rangos de páginas y genera claves como
`lecun2015deep`. No duplica un DOI que ya esté en el `.bib`. Con
`--format bibtex` usa los campos de BibTeX clásico (`journal`, `year`,
`month`) para `IEEEtran` o natbib. Necesita red; si no hay, dilo y pide los
datos de la referencia.

## Nunca inventes referencias

Usa solo las fuentes que te den. Si la persona pide «añade bibliografía» sin
dar fuentes, pídelas o propón buscarlas y que las confirme. Una referencia
inventada en un trabajo académico es un problema serio para quien lo entrega.

## Errores frecuentes

- **Citas como `[?]` o «clave en negrita»:** el `.bib` no tiene esa clave o
  no se compiló con Biber. `compile.py` ejecuta Biber solo; revisa la clave.
- **«Empty bibliography»:** falta `\addbibresource` o no hay ninguna cita.
- **Caracteres raros en la bibliografía:** guarda el `.bib` en UTF-8.
- `scripts/review.py` compara las citas con el `.bib`: claves que faltan,
  claves duplicadas, entradas sin citar y campos obligatorios ausentes.
