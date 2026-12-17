# PDF: archivo, accesibilidad y operaciones

## Al compilar: PDF/A y PDF etiquetado

| Petición | Opción de `compile.py` |
|---|---|
| «para depositar la tesis», «para archivo», «PDF/A» | `--pdfa` (PDF/A-2b; también `--pdfa 1b`, `2u`, `3b`, `3u`) |
| «accesible», «para lectores de pantalla», «PDF etiquetado» | `--etiquetado` |

```bash
python3 <skill>/scripts/compile.py tesis/main.tex --pdfa
python3 <skill>/scripts/compile.py informe/main.tex --pdfa --etiquetado
```

- Funcionan con LaTeX moderno (`\DocumentMetadata`), sin cambiar el `.tex`.
  El idioma del PDF se toma de `idioma=`.
- Si el documento ya empieza con su propio `\DocumentMetadata`, se respeta.
- Con `--pdfa`, el resultado JSON trae `pdfa` y avisa si alguna fuente no está
  incrustada. Para un depósito oficial, recomienda validarlo con veraPDF.
- `--etiquetado` es **experimental** en LaTeX. En TeX Live 2023 funciona con
  `report`, `article-2col`, `book`, `one-pager`, `letter`, `cover-letter`,
  todos los CV, `certificate`, `poster` y `cheatsheet-exam`. Falla con las
  cajas de `tcolorbox` y con algunas clases (`exam`, `notes`, `homework`,
  `thesis`, `apa`, `ieee-article`, `invoice`, `lab-report`, Beamer): el
  compilador lo explica. Si la persona lo necesita sí o sí, quita las cajas o
  entrega sin etiquetar y dilo.
- Los formularios rellenables no admiten `--pdfa` ni `--etiquetado`.

## Después: `scripts/pdf.py`

| Petición | Orden |
|---|---|
| Unir varios PDF | `pdf.py unir a.pdf b.pdf c.pdf -o todo.pdf` |
| Sacar unas páginas | `pdf.py extraer tesis.pdf 1-3,7,10-z -o extracto.pdf` |
| Un PDF por página (o por bloques) | `pdf.py dividir libro.pdf [--cada 10] [-o carpeta]` |
| Girar páginas | `pdf.py rotar escaneo.pdf 90 [--paginas 2,4]` |
| Reducir el tamaño (para correo o subirlo) | `pdf.py comprimir informe.pdf [--calidad pantalla\|ebook\|imprenta\|alta] [--web]` |
| Poner contraseña | `pdf.py proteger contrato.pdf --clave X [--sin-imprimir] [--sin-copiar] [--sin-modificar]` |
| Quitar la contraseña (sabiéndola) | `pdf.py desproteger contrato.pdf --clave X` |
| «BORRADOR», «COPIA» sobre un PDF ya hecho | `pdf.py sellar informe.pdf --texto BORRADOR [--color rojo]` |
| Pasar a PDF/A un PDF que no viene de LaTeX | `pdf.py pdfa documento.pdf` |
| Páginas, tamaño, si está cifrado o etiquetado | `pdf.py info documento.pdf` |

- La salida nunca sobrescribe la entrada: por defecto es
  `<nombre>-<operación>.pdf` junto al original.
- Páginas: `1-3,7` · `5-z` (z es la última) · `r1` (la última), `r2` (la penúltima).
- `comprimir`: `ebook` (150 ppp) sirve casi siempre; `pantalla` (72 ppp) para
  enviar por correo; `imprenta` o `alta` si se va a imprimir. Si no consigue
  reducirlo, devuelve una copia optimizada sin pérdida y lo dice. `--web`
  hace que la primera página se vea antes al abrirlo desde internet.
- `proteger` usa AES-256. Con restricciones (`--sin-…`) genera una contraseña
  de propietario distinta y la muestra: pásasela a la persona, porque sin
  ella no se pueden quitar las restricciones. Las contraseñas no aparecen en
  la lista de procesos; también se pueden dar en `MEOW_PDF_CLAVE`.
- Para un documento LaTeX propio, es mejor la marca de agua al compilar
  (`marcadeagua=BORRADOR`) que `sellar`: queda debajo del texto y no se puede
  quitar como una capa. `sellar --debajo` la pone detrás del contenido.
- Nunca quites la contraseña de un PDF que la persona no diga que es suyo o
  que tiene derecho a abrir.

Necesita `qpdf` (todo salvo `comprimir` y `pdfa`) y Ghostscript (`comprimir`,
`pdfa`). Si falta alguno, el script dice cómo instalarlo. `unir`, `extraer`
y `dividir` funcionan también solo con poppler.
