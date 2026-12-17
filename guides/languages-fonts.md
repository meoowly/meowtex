# Guía: idiomas, escrituras y fuentes

## Idioma

`language=` en `meowtex`, `meowtex-cv`, `meowtex-language`, `meowtex-exam`,
`meowtex-letter` o `meowtex-poster`:

`es, en, en-gb, en-us, pt, pt-br, fr, de, it, ca, gl, eu, nl, pl, ru, uk, el, ar, he`
(o cualquier nombre de babel).

Cambia: guionado, fechas (`\today`), «Figura/Tabla/Índice», nombres de
teoremas, pseudocódigo, etiquetas de examen y carta, separador decimal de
`\num` y comillas de `\enquote`.

Varios idiomas: `secondary=en/fr` y en el texto
`\begin{otherlanguage}{english} … \end{otherlanguage}` (frases sueltas:
`\foreignlanguage{english}{…}`).

## Motor

`compile.py` lo elige solo:

| Caso | Motor |
|---|---|
| Alfabeto latino con fuentes TeX | pdfLaTeX |
| Cirílico, griego con fuente del sistema, CJK | XeLaTeX |
| Árabe, hebreo (derecha a izquierda) | LuaLaTeX |
| `% !TEX program = xelatex` en la primera línea | el indicado |

## Fuentes

| `font=` | Estilo | Cuándo |
|---|---|---|
| `lmodern` (por defecto) | Latin Modern, el clásico de LaTeX | Siempre que no haya otra exigencia |
| `termes` | Tipo Times | APA, IEEE, normas que pidan Times |
| `pagella` | Tipo Palatino | Libros, humanidades |
| `heros` | Tipo Helvetica | Si piden sin serifa |
| Nombre del sistema, p. ej. `{Noto Serif}` | La que sea | Escrituras que Latin Modern no cubre |

Escrituras y fuentes que funcionan: cirílico y griego con `{DejaVu Serif}`;
árabe con `{Noto Naskh Arabic}` o `{DejaVu Sans}`; hebreo con
`{Noto Serif Hebrew}`; chino, japonés y coreano con `{Noto Serif CJK SC}`
(o JP/KR). Si salen cuadros vacíos, el aviso `glifo` de `compile.py` lo
dice: cambia de fuente.

## Derecha a izquierda

En árabe y hebreo evita recuadros `tcolorbox` y columnas `S` de siunitx: se
descolocan. Usa tablas simples y texto. Revisa la vista previa con cuidado.
