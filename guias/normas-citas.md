# Guía: normas de citación y formato

## Qué opción usar

| La persona pide | Plantilla | Opciones |
|---|---|---|
| «Normas APA» (trabajo, ensayo, TFG en psicología o educación) | `apa` | `formato=apa, citas=apa` |
| Artículo para IEEE | `articulo-ieee` | clase IEEEtran, `\bibliographystyle{IEEEtran}` |
| Vancouver (ciencias de la salud) | `informe` o `tesis` | `citas=vancouver` |
| Chicago autor-fecha (humanidades, historia) | `informe` o `tesis` | `citas=chicago` |
| ISO 690 (muchas universidades europeas) | `informe` o `tesis` | `citas=iso690` |
| Harvard | `informe` o `tesis` | `citas=harvard` |
| «Numeradas», sin norma concreta | `informe` | `citas=numerica` |

`formato=apa` cambia la página entera (Times 12, doble espacio, márgenes de
2,54 cm, encabezados APA, portada de estudiante). `citas=` solo cambia citas
y bibliografía. Se pueden combinar.

Si piden una guía de su universidad que no está en la lista, parte de la
norma más cercana, ajusta márgenes, interlineado y fuente, y di qué has supuesto.

## Citar

```latex
\addbibresource{referencias.bib}   % en el preámbulo
...
\textcite{garcia2024} demostró ...   % narrativa: García (2024) demostró
... como se ha visto \parencite{garcia2024}.   % (García, 2024)
... \parencite[p.~12]{garcia2024}             % con página
\printbibliography                 % donde vaya la bibliografía
```

En IEEE (BibTeX): `\cite{clave}` y al final
`\bibliographystyle{IEEEtran}\bibliography{referencias}`.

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

## Nunca inventes referencias

Usa solo las fuentes que te den. Si la persona pide «añade bibliografía» sin
dar fuentes, pídelas o propón buscarlas y que las confirme. Una referencia
inventada en un trabajo académico es un problema serio para quien lo entrega.

## Errores frecuentes

- **Citas como `[?]` o «clave en negrita»:** el `.bib` no tiene esa clave o
  no se compiló con Biber. `compilar.py` ejecuta Biber solo; revisa la clave.
- **«Empty bibliography»:** falta `\addbibresource` o no hay ninguna cita.
- **Caracteres raros en la bibliografía:** guarda el `.bib` en UTF-8.
