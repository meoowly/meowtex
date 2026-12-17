# Guía: convertir Markdown y Word a LaTeX

```bash
python3 <skill>/scripts/convert.py entrada.(md|docx|odt|html) -o <carpeta>/ --json
```

Usa pandoc si está instalado; si no, su conversor interno (Markdown y
`.docx`). Opciones útiles: `--language es`, `--doc-class report` (capítulos),
`--title-page` (portada e índice), `--citations apa`, `--compile`.

## Qué convierte

- Títulos (un único `#` al principio pasa a ser el título del documento).
- Metadatos YAML (`title`, `author`, `date`, `lang`) o propiedades del `.docx`.
- Listas, casillas, tablas (con `booktabs`), imágenes (las de Word van a `img/`),
  enlaces, notas al pie, fórmulas y ecuaciones de Word.
- Bloques de código con lenguaje → `code`; `console` → `terminal`;
  `output` → `codeoutput`.
- `> [!NOTE]`, `> [!TIP]`, `> [!WARNING]` → recuadros `note`, `tip`, `warning`.
- `::: theorem` y similares → entornos de `meowtex-math`.

## Después de convertir, repasa

1. **Título, autor y fecha** en el preámbulo; si faltan, pregúntalos o
   déjalos vacíos.
2. **Plantilla:** si la persona quiere una tesis, un trabajo APA o un
   informe con portada, copia el cuerpo a esa plantilla en lugar de
   entregar el documento genérico.
3. **Tablas anchas:** cambia a `tabularx` o reduce con `\small`.
4. **Imágenes:** ajusta anchos (`width=0.7\linewidth`) si alguna domina la página.
5. **Diagramas Mermaid:** quedan como texto; rehazlos con
   `meowtex-diagrams` (ver `guides/diagrams.md`).
6. **Avisos de `convert.py`:** imágenes que faltan, HTML ignorado.
7. Compila con `compile.py --preview` y revisa como cualquier documento.

No resumas ni reescribas el contenido salvo que lo pidan: la conversión debe
conservar el texto original.
