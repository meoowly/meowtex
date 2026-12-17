# Referencia de meowTeX

## Paquetes

| Paquete | Uso |
|---|---|
| `meowtex` | Estilo de documentos (`article`, `report`, `book`). Carga `meowtex-language` y, si se pide, `meowtex-citations`. |
| `meowtex-language` | Idioma, tipografía y formato numérico. Úsalo solo en Beamer, IEEE u otras clases con formato propio. |
| `meowtex-citations` | Normas de citación con biblatex + Biber. Lo carga `meowtex` con `citations=`. |
| `meowtex-cv` | Componentes de currículum. |
| `meowtex-diagrams` | Diagramas de flujo, grafos, árboles y autómatas. |
| `meowtex-math` | Teoremas traducidos y matrices paso a paso. |
| `meowtex-code` | Código y pseudocódigo. Lo carga `meowtex`. |
| `meowtex-exam` | Exámenes con la clase `exam` y solucionario. |
| `meowtex-letter` | Cartas formales. |
| `meowtex-poster` | Tema para pósteres con `tikzposter`. |
| `meowtex-charts` | Estilos `pgfplots` para gráficos de datos. |
| `meowtex-cheatsheet` | Chuletas, hojas de fórmulas y tarjetas de referencia. |
| `meowtex-invoice` | Facturas y presupuestos con los totales calculados. |
| `meowtex-dynamic` | Campos para correspondencia, texto condicional e interruptores de versión. |
| `meowtex-forms` | Formularios PDF rellenables (o su versión para imprimir). |
| `meowtex-transcription` | Marcas de lectura dudosa o ilegible para transcripciones. |
| `meowtex-base` | Paletas de color. |
| `beamerthememeowtex` | Tema Beamer: `\usetheme[color=blue]{meowtex}`. |

## Opciones de `meowtex`

```latex
\usepackage[language=es, secondary=en, citations=apa, format=standard,
            color=blue, font=pagella, compact]{meowtex}
```

| Opción | Valores | Por defecto |
|---|---|---|
| `language` | `es` `en` `en-gb` `en-us` `pt` `pt-br` `fr` `de` `it` `ca` `gl` `eu` `nl` `pl` `ru` `uk` `el` `ar` `he` o un nombre de babel | `es` |
| `secondary` | idiomas secundarios separados por `/` (`en/fr`) | — |
| `font` | `lmodern` (Latin Modern) `termes` (tipo Times) `pagella` `heros` o una familia del sistema (solo XeLaTeX/LuaLaTeX) | `lmodern` (en `format=apa`, `termes`) |
| `sans` | texto principal sin serifa | no |
| `citations` | `apa` `ieee` `vancouver` `chicago` `iso690` `harvard` `numeric` | sin bibliografía |
| `format` | `standard`, `apa` | `standard` |
| `color` | `blue` `ocean` `gray` `green` `burgundy` `slate` `teal` `earth` `navy-gold` `blues` `greens` `wine` `plum` (ver [paletas](#paletas)) | `blue` (`ocean` en los CV) |
| `paper` | `a4` `letter` `a5` `legal` | `a4` (`letter` con `format=apa`) |
| `compact` | márgenes de 2 cm | no |
| `marginnotes` | margen derecho ancho para `\margintext` | no |
| `watermark` | texto en diagonal en todas las páginas (`BORRADOR`, `CONFIDENCIAL`…) | — |

### `format=apa`

Papel carta, márgenes de 2,54 cm, Times (TeX Gyre Termes) 12 pt, doble
espacio, sangría de 1,27 cm, número de página arriba a la derecha, títulos de
tablas y figuras en formato APA y los cinco niveles de encabezado:

| Comando | Nivel APA |
|---|---|
| `\section` | 1: centrado, negrita |
| `\subsection` | 2: alineado a la izquierda, negrita |
| `\subsubsection` | 3: izquierda, negrita cursiva |
| `\paragraph` | 4: sangrado, negrita, termina en punto |
| `\subparagraph` | 5: sangrado, negrita cursiva, termina en punto |

## Comandos de `meowtex`

| Comando / entorno | Descripción |
|---|---|
| `\subtitle{…}` | Subtítulo de la portada. |
| `\institution{…}` | Institución o empresa. |
| `\titlepageinfo{…}` | Líneas extra de portada (asignatura, director, versión…). Admite `\\`. |
| `\shorttitle{…}` | Título para el encabezado de página (en `article`). |
| `\compactheader` | Bloque de título compacto (título y `\subtitle` a la izquierda; `\author` y `\date` a la derecha). Para tareas y apuntes. |
| `\margintext{…}` | Nota al margen; con la opción `marginnotes` hay sitio para ellas. |
| `\mtxtitlepage` | Portada (en APA, portada de estudiante). |
| `\mtxtitle` | Título centrado en negrita al inicio del texto (APA). |
| `\keywords{…}` | «Palabras clave:» traducido al idioma activo. |
| `note`, `warning`, `tip` | Recuadros. Título opcional: `\begin{note}[Título]`. |
| `\mtxstring{keywords}` | Textos traducidos: `note`, `warning`, `tip`, `keywords`, `listing`. |
| `\mtxdefinestrings{idioma}{nota}{aviso}{sugerencia}{palabras clave}{código}` | Añade o cambia traducciones. |
| `\mtxpalette{nombre}` | Cambia la paleta en cualquier punto. |
| `\mtxdefinepalette{nombre}{principal}{acento}{s3}{s4}{s5}{s6}` | Crea una paleta (colores HTML sin `#`); luego `color=nombre`. |

Colores: `mtxText`, `mtxPrimary`, `mtxAccent`, `mtxGray`, `mtxRule`,
`mtxBackground`, las series `mtxSeries3`…`mtxSeries6` y, para escribir
encima de cada relleno, `mtxOnPrimary`, `mtxOnAccent`,
`mtxOnSeries3`…`mtxOnSeries6` (blanco o `mtxText` según lo oscuro que sea).

### Paletas

| Paleta | Principal | Acento | Carácter |
|---|---|---|---|
| `blue` | `#1F3A5F` | `#2E6DA4` | Predeterminada, azul marino con series variadas. |
| `ocean` | `#14628F` | `#14628F` | Un solo azul; la de los CV. |
| `gray` | `#2B2B2B` | `#6B6B6B` | Grises: para imprimir en blanco y negro. |
| `green` | `#1E4D3B` | `#3C7A5E` | Verde oscuro. |
| `burgundy` | `#5C1A1B` | `#8C2F2F` | Borgoña. |
| `slate` | `#2F3E4E` | `#5C7A99` | Pizarra con cobre en las series. |
| `teal` | `#0F4C5C` | `#2A8C82` | Verde azulado con ocre. |
| `earth` | `#4E3426` | `#A0522D` | Marrón y siena, tonos cálidos. |
| `navy-gold` | `#1B2A4A` | `#B08D2E` | Marino y dorado: certificados, portadas formales. |
| `blues` | `#0B2545` | `#1F5F8B` | Gama de azules: todo en un tono. |
| `greens` | `#1B4332` | `#2D6A4F` | Gama de verdes. |
| `wine` | `#5E1224` | `#A4161A` | Carmesí y vino. |
| `plum` | `#3C1E4F` | `#6F4A8E` | Ciruela y lavanda. |

Las de un solo tono (`blues`, `greens`, `wine`, `plum`) dan gráficos con
todas las series en la misma familia: quedan muy unificados, pero con más de
cuatro series cuesta distinguirlas; en ese caso usa una de dos tonos.
Muestras de todas en [`examples/palettes`](../examples/palettes/main.tex).

| Comando o entorno | Uso |
|---|---|
| `\watermark{TEXTO}` | Pone (o, vacío, quita) la marca de agua desde la página actual. |
| `\begin{landscapepage}` … `\end{landscapepage}` | Páginas apaisadas para tablas o figuras anchas; el visor las muestra giradas. |

Con la clase `book` (o `twoside`), el número de página va al exterior, el
capítulo en la página par y la sección en la impar, y las páginas en blanco
antes de un capítulo no llevan cabecera. En `\frontmatter` y
`\backmatter` la cabecera muestra solo el título del capítulo.

Paquetes ya cargados: `amsmath` (+ `amssymb` o `unicode-math`), `graphicx`,
`booktabs`, `tabularx`, `enumitem`, `caption`, `siunitx`, `listings`, `tikz`,
`tcolorbox`, `titlesec`, `fancyhdr`, `setspace`, `microtype`, `csquotes`, `hyperref`.

## Normas de citación (`citations=`)

| Valor | Estilo biblatex | Cita típica |
|---|---|---|
| `apa` | `apa` | (Knuth, 1984) |
| `ieee` | `ieee` | [1] |
| `vancouver` | `vancouver` | (1) |
| `chicago` | `biblatex-chicago`, autor-fecha | (Knuth 1984) |
| `iso690` | `iso-authoryear` | (KNUTH, 1984) |
| `harvard` | `authoryear` | (Knuth, 1984) |
| `numeric` | `numeric-comp` | [1–3] |

## `meowtex-cv`

```latex
\usepackage[language=es, color=blue, font=heros, ats, paper=letter]{meowtex-cv}
```

| Opción | Efecto |
|---|---|
| `ats` | Diseño para sistemas ATS: una columna, sin filas de dos columnas ni cuadros de nivel, separadores de texto, sin ligaduras ni guiones. |
| `paper` | `a4` (por defecto) o `letter`. |
| `color`, `language`, `font`… | Como en `meowtex`. |

El nombre y el puesto de `\cvheader` pasan a los metadatos del PDF (autor y título).

| Comando | Descripción |
|---|---|
| `\cvheader{Nombre}{Puesto}{Contacto}` | Cabecera; separa los datos con `\cvsep`. |
| `\cvsection{Título}` | Sección. |
| `\cventry{Fechas}{Puesto}{Organización}{Lugar}{Descripción}` | Experiencia o formación (admite `itemize`). |
| `\cvskill{Categoría}{Elementos}` | Fila de competencias. |
| `\cvlevel{Idioma}{1-5}{Texto}` | Nivel de idioma. |
| `\cvcompetencies{A, B, C}` | Competencias clave en una línea, en negrita y separadas por «\|». |
| `\cvlabelwidth` | Ancho de la columna izquierda (2,9 cm). |
| `\cvitem{Etiqueta}{Texto}` | Fila simple (proyectos, ponencias, premios, docencia). |
| `\myname{Apellido, N.}` | Tu nombre tal como aparece en las listas de autores. |
| `\begin{cvpublications}` `\cvpub{Autores}{Título}{Revista, vol., págs.}{Año}{DOI}` | Publicaciones numeradas; tu nombre sale en negrita y el DOI, enlazado. |

## `scripts/check_ats.py`

```
check_ats.py CV.pdf [--job OFERTA.txt] [--messages es|en|pt] [--json] [--minimum N]
```

Comprueba: texto extraíble, fuentes incrustadas con mapa Unicode, ligaduras o
glifos ilegibles, correo y teléfono, secciones estándar (experiencia,
formación, competencias en varios idiomas), títulos que comparten línea
(indicio de columnas), imágenes, número de páginas y fechas. Con `--job`,
compara las palabras clave más frecuentes de la oferta con el CV. `--minimum`
hace que salga con código 1 si la puntuación es menor.

## `meowtex-diagrams`

```latex
\usepackage{meowtex-diagrams}
```

### Diagramas de flujo

```latex
\begin{flowchart}
  \startnode{ini}{Inicio}
  \processnode{p}{$i \gets 0$}
  \decisionnode{d}{$i < n$}
  \processnode{q}{Procesar $a_i$}           % tras una decisión no se une solo
  \endnode{fin}{Fin}
  \connectyes{d}{q}
  \connectno{d}{fin}
\end{flowchart}
```

| Comando | Forma |
|---|---|
| `\startnode`, `\endnode` | Terminal (rectángulo redondeado) |
| `\processnode` | Rectángulo |
| `\subroutinenode` | Rectángulo con doble borde |
| `\decisionnode` | Rombo |
| `\ionode` | Entrada/salida (paralelogramo) |

Todos aceptan `[posición]` (`right=of d`, `left=of d`…) como primer argumento
opcional; sin posición, el nodo va debajo del anterior y se une con una
flecha (salvo después de una decisión). Conexiones: `\connect[etiqueta]{a}{b}`,
`\connectyes`, `\connectno`, `\connectelbow` (horizontal y luego vertical) y
`\connectback` (vuelve por la izquierda). Para casos especiales vale
cualquier `\draw[mtx/arrow] …` de TikZ.

### Grafos, árboles y autómatas

| Comando | Descripción |
|---|---|
| `\begin{graphdiagram}…\end{graphdiagram}` | Lienzo para grafos. |
| `\vertex[opc]{id}{(x,y)}{etiqueta}` | Vértice. |
| `\edge[peso][opc]{a}{b}` / `\arc[peso][opc]{a}{b}` | Arista / arista dirigida (`opc`: `bend left`…). |
| `\graphloop[peso]{a}` | Lazo sobre un vértice. |
| `\circulargraph[directed, radius=2cm]{A,B,C}{A-B/3, B-C}` | Grafo con vértices en círculo; el peso va tras `/`. |
| `\tree{[A [B] [C]]}` | Árbol jerárquico (sintaxis de `forest`). |
| `\binarytree{[8 [3] [10]]}` | Árbol con nodos circulares; `[,phantom]` deja un hueco. |
| `\begin{automaton}…\end{automaton}` | Lienzo para autómatas. |
| `\state[initial, final, right=of q0]{id}{etiqueta}` | Estado. |
| `\transition[bend left]{a}{b}{símbolos}` | Transición. |
| `\stateloop[above]{a}{símbolos}` | Transición a sí mismo. |

`\mtxyes` y `\mtxno` dan «Sí» y «No» en el idioma activo. Los estilos TikZ
(`mtx/process`, `mtx/arrow`, `mtx/vertex`…) se pueden usar directamente.

### Diagramas externos

`\externaldiagram[opciones de includegraphics]{archivo.mmd|.dot|.gv|.puml}`
incluye `archivo.pdf`. Sin opciones, a tamaño natural, reducido al ancho de
línea y al 45 % del alto del texto si es mayor. Si el PDF no existe, muestra
un recuadro con el nombre. `compile.py` genera los PDF que faltan o que son
más antiguos que su fuente, con el color de la opción `color=` del documento.

```
diagram.py FUENTE... [-o SALIDA] [--format pdf|png|svg] [--color PALETA|#RRGGBB]
           [--no-style] [--json] [--messages es|en|pt]
```

Mermaid con `mmdc` (o `npx @mermaid-js/mermaid-cli`) y Chrome/Chromium
(`PUPPETEER_EXECUTABLE_PATH` si no lo encuentra); Graphviz con `dot` (respeta
`layout=`); PlantUML con `plantuml` y `rsvg-convert` para el PDF. Los
atributos escritos en la fuente prevalecen sobre el estilo de meowTeX.

## `meowtex-math`

```latex
\usepackage[boxed, bychapter]{meowtex-math}
```

| Opción | Efecto |
|---|---|
| `boxed` | Teoremas y definiciones en recuadros suaves (por defecto, línea de color a la izquierda). |
| `bychapter` | Numeración por capítulo en lugar de por sección. |
| `continuous` | Numeración simple 1, 2, 3 (tareas, exámenes). |

Entornos (nombre según el idioma; título opcional entre corchetes):
`theorem`, `lemma`, `proposition`, `corollary` (cursiva); `definition`,
`example`, `exercise` (normal); `remark` (sin número); `proof` y
`solution` (terminan en □). Comparten numeración. Para otro idioma:
`\mtxdefinenames{idioma}{Teorema}{Lema}…{Demostración}{Solución}`.

| Comando | Resultado |
|---|---|
| `\mat{1 & 2 \\ 3 & 4}` | Matriz entre corchetes. |
| `\determinant{…}` | Determinante (barras). |
| `\augmented{k}{…}` | Matriz aumentada con la barra antes de las últimas `k` columnas. |
| `\rowops{F_2 \to F_2 - 3F_1, F_3 \to F_3 + F_1}` | Flecha con las operaciones de fila. |
| `\pivot{x}` | Resalta un pivote. |

### `scripts/matrices.py`

```
matrices.py gauss|gauss-jordan|inversa|determinante MATRIZ [--augmented K] [--language es|en|pt] [--by-line N]
```

`MATRIZ`: filas separadas por `;` (admite fracciones como `1/2`) o JSON
(`[[1,2],[3,4]]`). Devuelve un `align*` listo para pegar. Las filas se
llaman F (es), R (en) o L (pt).

## `meowtex-code`

```latex
\usepackage[nonumbers, noend, nopseudocode]{meowtex-code}   % meowtex ya lo carga
```

| Opción | Efecto |
|---|---|
| `nonumbers` | Sin números de línea por defecto. |
| `noend` | Pseudocódigo sin líneas «fin si», «fin para» (estilo Cormen). |
| `nopseudocode` | No carga `algorithm` ni `algpseudocode`. |

| Entorno o comando | Uso |
|---|---|
| `\begin{code}[claves]{lenguaje}` | Código en recuadro. |
| `\begin{codetext}[claves]` | Igual, sin resaltado. |
| `\codefile[claves]{lenguaje}{ruta}` | Código leído de un archivo. |
| `\begin{terminal}` | Sesión de consola (fondo oscuro). |
| `\begin{codeoutput}` | Salida de un programa. |
| `\inlinecode{...}` o `\inlinecode\|...\|` | Código en línea (no dentro de títulos ni pies). |
| `\callout{n}` | Marca numerada; dentro del código, `(*@\callout{1}@*)`. |

Claves: `file=` (título del recuadro), `caption=` (leyenda numerada,
entra en `\lstlistoflistings`), `from=` (primer número de línea),
`lines=3-8` (solo esas líneas), `nonumbers`, y cualquier clave de tcolorbox.
`(*@\label{lin:x}@*)` en una línea permite citarla con `\ref{lin:x}`.

Lenguajes añadidos a los de `listings`: JavaScript, TypeScript, Go, Rust,
Kotlin, Swift, JSON, YAML.

### Pseudocódigo

`\begin{algo}[Título][etiqueta][posición]` crea un flotante «Algoritmo
n» con estilo de reglas y líneas numeradas; `pseudocode` es la versión sin
flotante. Dentro, los comandos de `algpseudocode`: `\Require`/`\Input`,
`\Ensure`/`\Output`, `\State`, `\If`/`\ElsIf`/`\Else`/`\EndIf`,
`\For`/`\ForAll`/`\EndFor`, `\While`/`\EndWhile`, `\Repeat`/`\Until`,
`\Loop`/`\EndLoop`, `\Function`/`\EndFunction`, `\Procedure`/`\EndProcedure`,
`\Call`, `\Return`, `\Comment`. `\kw{a}` da a otra palabra el mismo estilo.
`\listofalgorithms` genera el índice.

Las palabras clave siguen al idioma activo (es, en, pt, fr, de, it, ca, gl).
Para otro: `\mtxdefinepseudocode{idioma}{if, then, else, end, for, for all,
do, while, repeat, until, loop, procedure, function, return, Input, Output}`.

## `meowtex-exam`

```latex
\documentclass[11pt,a4paper]{exam}
\usepackage[language=es, color=blue, solutions]{meowtex-exam}
```

`solutions` (o `compile.py --define solutions`) imprime el solucionario:
soluciones, opciones correctas y huecos rellenos, con «SOLUCIONES» en la
cabecera.

| Comando | Uso |
|---|---|
| `\institution`, `\course`, `\title`, `\date`, `\duration` | Datos de la cabecera. |
| `\examheader` | Bloque de título con duración y puntos totales. |
| `\studentfields[name,id,group]` | Línea para nombre, DNI y grupo. |
| `instructions` | Recuadro con lista de instrucciones (`\item`). |
| `\scoretable` | Tabla de puntos por pregunta. |

Todo lo de la clase `exam` sigue igual: `\question[2]`, `parts`/`\part`,
`choices`/`checkboxes` con `\CorrectChoice`, `\fillin[respuesta]`,
`solution`, `solutionorlines`, `solutionorbox`, `\bonusquestion`.
Textos traducidos para es, en, en-gb, pt, pt-br, fr, de, it, ca, gl;
otros con `\mtxdefineexam{idioma}{...}` (ver el paquete).

## `meowtex-letter`

```latex
\documentclass[11pt]{article}
\usepackage[language=es, paper=a4, color=blue]{meowtex-letter}
```

`letterhead=cv` cambia el membrete por la cabecera de los CV (nombre centrado
y datos de contacto en una línea): úsalo con `color=ocean` para que carta
y CV formen un conjunto. `noletterhead` lo quita (papel ya impreso).

| Comando | Uso |
|---|---|
| `\sender{Nombre}{Dirección \\ con saltos}` | Membrete (opción `noletterhead` para papel ya impreso). |
| `\contact{tel \| correo}` | Línea de contacto; `\|` separa los datos. |
| `\recipient{…}` | Bloque del destinatario. |
| `\place{Madrid}`, `\letterdate{…}` | Lugar y fecha (por defecto, hoy en el idioma de la carta). |
| `\reference{…}`, `\subject{…}` | Referencia y asunto. |
| `\closing{…}`, `\signature{Nombre}{Cargo}` | Cierre y firma. |
| `\enclosures{…}`, `\copyto{…}` | Anexos y copias. |
| `\begin{letter}{Saludo}` … `\end{letter}` | Cuerpo de la carta. |

## `meowtex-poster`

```latex
\documentclass[25pt, a0paper, portrait, margin=0mm, innermargin=20mm]{tikzposter}
\usepackage[language=es, color=blue]{meowtex-poster}
```

Opción `serif` para Latin Modern Roman (por defecto, Latin Modern Sans).
`\title`, `\author`, `\institute`, `\posterinfo{congreso · lugar · fecha}`,
`\maketitle`; bloques con `\block{Título}{Texto}` dentro de
`\begin{columns}\column{0.5}…\end{columns}`. `\keyresult{…}` resalta un
resultado. `\begin{scaled}[2.5]…\end{scaled}` dibuja su contenido a 10 pt
y lo amplía: úsalo para diagramas y figuras pensados para un artículo.

## `meowtex-cheatsheet`

```latex
\documentclass{article}
\usepackage[language=es, columns=3, landscape]{meowtex-cheatsheet}
```

| Opción | Efecto |
|---|---|
| `columns=N` | Número de columnas (3). |
| `landscape` | Página horizontal. |
| `dense` | Letra de 7 pt, márgenes de 0,7 cm, bloques sin fondo y líneas entre columnas. |
| `balanced` | Equilibra las columnas (para contenido de menos de una página; los bloques no se parten). |
| `color`, `paper` | Paleta y `a4`/`letter`. |

| Comando | Uso |
|---|---|
| `\sheetheader{Título}{Subtítulo}` | Título a todo el ancho. |
| `\begin{block}{Título}` | Bloque con título; se parte entre columnas salvo con `balanced`. |
| `\begin{keylist}[ancho]` `\keyitem{orden}{descripción}` | Tabla de órdenes, atajos o términos. |
| `\formula{Nombre}{\(…\)}` | Fórmula con su nombre a la izquierda. |
| `\sheetfooter{Texto}` | Línea final pequeña. |

## `meowtex-invoice`

```latex
\documentclass[11pt]{article}
\usepackage[language=es, currency=EUR]{meowtex-invoice}
```

Opciones: `currency=EUR|USD|GBP|CHF|MXN|ARS|COP|CLP|BRL|JPY` (otro código se
escribe tal cual), `symbol=…`, `quote` (presupuesto en lugar de
factura), `color`, `paper`.

| Comando | Uso |
|---|---|
| `\issuer{Nombre}{Dirección\\NIF}`, `\issuercontact{…}` | Quien factura. |
| `\client{Nombre}{Dirección\\NIF}` | A quien se factura. |
| `\invoicenumber{…}`, `\letterdate{…}`, `\duedate{…}` | Datos de la factura (en un presupuesto, `\duedate` es la validez). |
| `\tax{IVA}{21}` | Impuesto sobre la base. |
| `\withholding{IRPF}{15}` | Retención que se resta. |
| `\begin{lineitems}` `\lineitem[unidad]{Descripción}{cantidad}{precio}` | Líneas; al cerrar imprime base, impuesto, retención y total. |
| `\payment{…}`, `\notes{…}` | Texto al final. |

Los importes se calculan con `l3fp` y se redondean al céntimo (mitades
hacia arriba). Escribe los números con punto decimal; se imprimen con el
formato del idioma (`1 929,90 €`, `€1,929.90`). Revisa los requisitos
legales de tu país.

## `meowtex-charts`

```latex
\usepackage{meowtex-charts}   % después de meowtex
```

Carga `pgfplots` (`compat=1.18`) y define estilos de eje que se combinan con
cualquier opción de `pgfplots`:

| Estilo | Gráfico |
|---|---|
| `mtx` | Base: ejes a la izquierda, rejilla horizontal suave, leyenda sin marco. |
| `mtx/bars`, `mtx/stacked`, `mtx/bars-h` | Barras agrupadas, apiladas y horizontales. Leyenda debajo. |
| `mtx/lines` | Líneas con marcadores distintos (legibles en blanco y negro). |
| `mtx/combo` | Barras y líneas en el mismo eje: la serie en barras lleva `\addplot[mtx/bar]`. |
| `mtx/steps` | Líneas en escalón, sin marcadores. |
| `mtx/scatter` | Solo puntos, rejilla en los dos ejes. |
| `mtx/bubble` | Burbujas: cada punto con su propio `mark size`. |
| `mtx/area` | Áreas apiladas (`\addplot … \closedcycle;`). |
| `mtx/histogram` | Histograma con `ybar interval`: puntos `(borde,frecuencia)`, el último repetido. |
| `mtx/boxplot` | Diagramas de caja verticales; cada caja con `\addplot[mtx/box=color, boxplot prepared={…}]`. |
| `mtx/heatmap` | Mapa de calor con `matrix plot*`, mapa de color de la paleta y barra de color. |
| `mtx/errors` | Añade barras de error: `\addplot+[mtx/errors] coordinates {(x,y) +- (0,e)};` |
| `mtx/legend below` | Leyenda centrada bajo el eje, en una fila. |

Colores de las series: `mtxPrimary`, `mtxAccent`, `mtxSeries3`…`mtxSeries6`.
Listas de ciclo: `mtx-lines`, `mtx-fill`, `mtx-points`, `mtx-area`. Con un
idioma de coma decimal (`es`, `fr`, `de`, `pt`…) los números de los ejes usan
coma y espacio fino como separador de miles a partir de 10 000.

## `scripts/table.py` y `scripts/chart.py`

```
table.py DATOS [--sheet H] [--columns A,B] [--decimals N] [--total]
         [--caption T] [--label K] [--position P] [--long] [--width]
         [--language L] [--document] [-o SALIDA]
chart.py DATOS --type bars|bars-h|stacked|combo|lines|steps|area|scatter|
                bubble|heatmap|histogram|boxplot|pie|donut|radar
         [--x COL] [--y A,B] [--error A,B] [--size COL] [--bins N]
         [--max N] [--center T] [--title T] [--xlabel T] [--ylabel T]
         [--width L] [--height L] [--labels] [--no-legend]
         [--caption T] [--label K] [--position P] [--document] [-o SALIDA]
```

`DATOS` puede ser `.csv`/`.tsv` (separador `,` `;` `|` o tabulador), `.xlsx`
(primera hoja o `--sheet nombre|número`), `.json` (lista de objetos, objeto de
columnas o `{"x": […], "series": {…}}`) o `-` para leer de la entrada
estándar. Los números se aceptan como `1.234,5` o `1,234.5`, con `%`, símbolos
de moneda, espacios de miles o negativos contables `(3)`; el código generado
los lleva con punto y LaTeX los muestra según el idioma. `--document` escribe
un documento completo que compila solo, útil para revisar el resultado.

`histogram` y `boxplot` usan todas las columnas numéricas (también la
primera) salvo que indiques `--x`; `bubble` toma x, y y tamaño de las tres
primeras columnas numéricas y rotula cada burbuja con la primera columna de
texto; `heatmap` usa la primera columna como filas y el resto como columnas;
`radar` dibuja un eje por fila y un polígono por serie. Tarta, rosquilla y
radar se dibujan en TikZ, sin `pgfplots`.

## `scripts/review.py`

```
review.py DOCUMENTO [--json] [--statistics] [--level error|warning|note]
          [--strict] [--no-packages] [--messages es|en|pt]
```

Sigue `\input` e `\include`. Sale con 1 si hay errores (o avisos, con
`--strict`). Una línea que termina en `% review: ignore` no se revisa.

| Nivel | Comprobaciones |
|---|---|
| `error` | `25%` (empieza un comentario), `&` fuera de tablas y alineaciones, `_`/`^`/`#` en texto, `\ref` a etiquetas inexistentes, etiquetas duplicadas, citas sin entrada en el `.bib`, claves duplicadas en el `.bib`, `.bib` o `\input` inexistentes, paquetes o clase no instalados. |
| `warning` | Falta `~` antes de `\ref`/`\cite`, comillas rectas, `\\` para separar párrafos, `$$…$$`, `eqnarray`, `\bf`/`\it`…, espacio antes de `\footnote`, `\label` antes de `\caption`, flotantes sin `\caption`, entradas del `.bib` sin campos obligatorios, paquetes obsoletos (`subfigure`, `times`, `a4wide`…). |
| `note` | Etiquetas sin citar, entradas del `.bib` sin citar, palabras repetidas, `TODO`/`FIXME`, frases de más de 45 palabras, flotantes sin `\label`. |

Estadísticas (`estadisticas` en el JSON): palabras del cuerpo (sin comandos,
matemáticas ni números), palabras por sección, frases, media por frase,
párrafos, tiempo de lectura, legibilidad (Fernández Huerta en español, Flesch
en inglés y su adaptación en portugués; 0 = muy difícil, 100 = muy fácil),
figuras, tablas, ecuaciones numeradas, notas al pie, obras citadas y entradas
del `.bib`.

## `scripts/doi.py`

```
doi.py [DOI ...] [--file LISTA] [--bib ARCHIVO.bib] [--format biblatex|bibtex]
       [--csl JSON] [--email DIRECCIÓN] [--json] [--messages es|en|pt]
```

Acepta `10.xxxx/…`, `doi:10.xxxx/…` o `https://doi.org/…`. Consulta doi.org
(CSL-JSON, válido para Crossref, DataCite y otras agencias) y, si falla, la
API de Crossref. Tipos: artículo, ponencia, capítulo, libro, informe, tesis,
conjunto de datos y preprint. Con `--bib` añade al final del archivo y salta
los DOI que ya están. `--csl` usa metadatos ya descargados (sin red).

## `meowtex-dynamic`

```latex
\usepackage{meowtex-dynamic}             % marcas grises en los campos vacíos
\usepackage[strict]{meowtex-dynamic}   % un campo vacío es un error
\usepackage[marks=false]{meowtex-dynamic}   % un campo vacío no imprime nada
```

| Comando | Uso |
|---|---|
| `\setfield{campo}{valor}`, `\fields{a=1, b=2}` | Dar valor a campos (también en el preámbulo). |
| `\field{campo}` | Imprime el valor. |
| `\fieldtext{campo}` | Valor expandible, para metadatos (`pdftitle`) o nombres. |
| `\iffield{campo}{con valor}{vacío}` | Según la celda tenga algo o no. |
| `\iffieldis{campo}{valor}{sí}{no}` | Compara el valor (sin espacios en los extremos). |
| `\recordnumber`, `\recordcount` | Número de fila y total durante `merge.py`. |
| `\switchon{a, b}`, `\switchoff{a}` | Interruptores. |
| `\ifswitch{a}{sí}{no}`, `\when{a}{texto}`, `\whennot{a}{texto}` | Texto según el interruptor; `!a` niega. |
| `\begin{variant}{a} … \end{variant}` | Bloque que solo aparece si `a` está activo (`{!a}`: si no lo está). No admite `\verb`. |

`compile.py --define a` activa el interruptor `a` sin editar el archivo.

## `scripts/merge.py`

```
merge.py PLANTILLA DATOS [-o CARPETA] [--name PATRÓN] [--merge] [--rows 1-3,7]
         [--sheet H] [--latex] [--keep] [--json] [--messages es|en|pt]
```

`DATOS` como en `table.py` (CSV, Excel, JSON). Cada columna es un campo con el
nombre de su cabecera. Por defecto, un PDF por fila en `<carpeta de la
plantilla>/merge/`, llamado `<plantilla>-{n}`; `--name` admite `{columna}` y
`{n}` (los valores se convierten a nombres de archivo seguros, y dos filas con
el mismo nombre reciben `-2`, `-3`…). `--merge` hace un solo PDF con la
numeración de páginas reiniciada en cada registro. Los valores se escapan
salvo con `--latex`. Las filas totalmente vacías se saltan.

## `meowtex-forms`

```latex
\usepackage{meowtex-forms}              % campos interactivos (AcroForm)
\usepackage[printable]{meowtex-forms}    % solo recuadros, para rellenar a mano
```

| Comando | Campo |
|---|---|
| `\textfield[claves]{nombre}{Etiqueta}` | Texto de una línea. |
| `\areafield[claves]{nombre}{Etiqueta}` | Texto de varias líneas (`lines=4`). |
| `\checkfield[claves]{nombre}{Texto}` | Casilla de verificación (`value=x` la marca). |
| `\radiofield[claves]{nombre}{Etiqueta}{A, B, C}` | Botones de opción; `value=A` la preselecciona. |
| `\menufield[claves]{nombre}{Etiqueta}{A, B, C}` | Lista desplegable. |
| `\formsection{Título}` | Título de sección con filete. |
| `\formbuttons` | Botones «Borrar» e «Imprimir» (traducidos). |

Claves: `width=` (por defecto `\linewidth`), `lines=`, `value=`,
`required` (asterisco y campo obligatorio), `max=` (caracteres), `help=`
(texto gris bajo el campo). Todo va dentro de `\begin{form}`.
`compile.py --define printable` da la versión en papel.

## `scripts/diff.py`

```
diff.py ANTERIOR.tex NUEVO.tex [-o SALIDA.pdf] [--keep] [--json]
diff.py DOCUMENTO.tex --git REVISIÓN [-o SALIDA.pdf]
```

Usa `latexdiff` con `\input`/`\include` expandidos. Lo añadido se subraya en
el color primario y lo borrado se tacha en rojo, palabra a palabra (sin
`ulem`). Con `--git`, compara con el archivo en esa revisión (commit, etiqueta
o rama). El JSON trae `anadidos` y `borrados` (número de cambios).

## `scripts/convert.py`

```
convert.py ENTRADA [-o SALIDA] [--language auto|es|en|...] [--doc-class article|report]
             [--title-page] [--citations NORMA] [--engine auto|pandoc|builtin]
             [--compile] [--messages es|en|pt] [--json]
```

| Origen | Resultado |
|---|---|
| `#`, `##`… (o estilos «Título 1»… de Word) | `\section`, `\subsection`… Un único `#` al principio pasa a ser el título. |
| Metadatos YAML (`title`, `author`, `date`, `lang`) o propiedades del .docx | `\title`, `\author`, `\date`, idioma. |
| Listas, casillas `- [x]` | `itemize` / `enumerate`, ☒ / ☐. |
| Tablas | `booktabs`; columnas `X` si el texto es largo. |
| `` ```python `` | `\begin{code}{Python}`; `console` → `terminal`; `output` → `codeoutput`. |
| `> [!NOTE]`, `> [!TIP]`, `> [!WARNING]` | `note`, `tip`, `warning`. |
| `::: note`, `::: {.theorem title="…"}` | Recuadros o entornos de `meowtex-math`. |
| `$…$`, `$$…$$`, ecuaciones de Word | `\(…\)`, `\[…\]`. |
| Imágenes | Tamaño natural, reducidas al ancho del texto si no caben. Las de Word se extraen en `img/`. |

`--engine auto` usa pandoc si está instalado y el conversor interno si no.
El interno no admite HTML incrustado (lo quita y avisa) ni `.odt`/`.html`.

## Tema Beamer

```latex
\documentclass[aspectratio=169]{beamer}
\usepackage[language=es, font=heros]{meowtex-language}
\usetheme[color=blue]{meowtex}     % opción: nodividers
```

## `scripts/preferences.py`

```
preferences.py ask                      preguntas en la terminal
preferences.py set CLAVE=VALOR... [--project DIR]
preferences.py unset CLAVE... | reset [--project DIR]
preferences.py show [--json] [--dir DIR]
preferences.py apply ARCHIVO.tex [--dry-run]
preferences.py path
```

| Clave | Valores | Por defecto | Dónde se usa |
|---|---|---|---|
| `language` | `es`, `en`, `pt`, `fr`, `de`… | `es` | `new.sh`, `chart.py`, `table.py`, `matrices.py`, `transcribe.py` |
| `font` | `lmodern`, `termes`, `pagella`, `heros` o una fuente del sistema | `lmodern` | `new.sh` (salvo `format=apa`) |
| `color` | cualquier [paleta](#paletas) | `blue` | `new.sh`: documentos, exámenes, cartas, pósteres, diapositivas |
| `cv_color` | cualquier paleta | `ocean` | `new.sh`: CV y `letterhead=cv` |
| `paper` | `a4`, `letter`, `a5`, `legal` | `a4` | `new.sh` (paquetes con `paper=`) |
| `citations` | `apa`, `ieee`, `vancouver`, `chicago`, `iso690`, `harvard`, `numeric` | `apa` | `new.sh` en plantillas con bibliografía |
| `messages` | `es`, `en`, `pt` | `es` | idioma de los avisos de todos los scripts |
| `engine` | `auto`, `pdflatex`, `xelatex`, `lualatex` | `auto` | `compile.py` sin `--engine` |

Orden de búsqueda: `meowtex.json` en la carpeta del documento o en una
superior (proyecto), `$MEOWTEX_PREFERENCES` y
`$XDG_CONFIG_HOME/meowtex/preferences.json` (`~/.config/…`). `new.sh`
escribe las preferencias en la copia de la plantilla (con `--defaults` la
deja tal cual) y, si existe `main.<idioma>.tex`, usa esa versión. Una
plantilla conserva opciones con un comentario `% meowtex: keep language, paper`.
`MEOW_LANG` y `--messages` mandan sobre `messages`.

## `scripts/compile.py`

```
compile.py DOCUMENTO [--engine auto|pdflatex|xelatex|lualatex] [--output DIR]
            [--name NOMBRE] [--define MACRO]... [--pdfa [1b|2b|2u|3b|3u]] [--tagged]
            [--preview] [--preview-dpi N] [--preview-pages A-B]
            [--max-passes N] [--threshold-overfull PT] [--clean]
            [--messages es|en|pt] [--json] [--quiet]
```

- `DOCUMENTO` puede ser un `.tex` o una carpeta con `main.tex`.
- Los auxiliares quedan en `.meowtex-aux/` junto al documento; el PDF, junto
  al `.tex` (o en `--output`).
- Idioma de los mensajes: `--messages`, la variable `MEOW_LANG` o el `LANG` del sistema.
- `--pdfa` (por defecto 2b) y `--tagged` añaden `\DocumentMetadata` antes
  del documento (salvo que ya lo tenga), con el idioma de `language=`. Tras
  compilar se comprueba que el PDF declara PDF/A y que todas las fuentes están
  incrustadas. `--tagged` es experimental: ver `guides/pdf.md`.
- Código de salida: 0 si se generó el PDF, 1 si falló la compilación, 2 si
  falta el archivo o el motor.

Orden de decisión del motor: comentario `% !TEX program = …` → paquetes
(`luacode`, `luatexja` → LuaLaTeX; `fontspec`, `polyglossia`, `xeCJK`… →
XeLaTeX) → opciones de meowTeX (`language=ar|he` → LuaLaTeX; otros idiomas no
latinos o `font=` de sistema → XeLaTeX) → escritura del texto → pdfLaTeX.

## `meowtex-transcription`

```latex
\usepackage{meowtex-transcription}           % versión de trabajo
\usepackage[clean]{meowtex-transcription}   % versión final (o --define clean)
```

| Comando | Versión de trabajo | Con `clean` |
|---|---|---|
| `\doubtful{texto}` | Texto resaltado en amarillo | Texto normal |
| `\unreadable`, `\unreadable[conjetura]` | `[?]`, `[conjetura?]` en rojo | `[…]` |
| `\originalpage{n}` | «Pág. n» en el margen | Nada |
| `\transcribernote{texto}` | Nota al margen en cursiva | Nada |
| `\struckout{texto}` | `[tachado: texto]` en gris | Nada |

La versión de trabajo termina con un recuadro que cuenta las lecturas dudosas
y los pasajes ilegibles. `review.py` los lista como `transcription_mark`.

## `scripts/transcribe.py`

```
transcribe.py prepare ORIGINAL... [-o CARPETA] [--profile general|notes|math|business|legal]
              [--language es] [--batch N] [--dpi 150] [--halves] [--gray] [--title T] [--json]
transcribe.py status CARPETA [--json]
```

`ORIGINAL` puede ser uno o varios PDF, imágenes o una carpeta de imágenes.
`prepare` crea `pages/pNNN.png` (y `pNNNa/b.png` con `--halves`; `pNNN.txt`
si el PDF tiene texto digital), `parts/batch-NN.tex` por lote con las reglas
del perfil, `main.tex` y `manifest.json`. Un lote está hecho cuando su archivo
ya no tiene la línea `% meowtex: pending`. `status` da los lotes hechos y
pendientes, el siguiente con sus imágenes y el número de marcas.

## `scripts/pdf.py`

```
pdf.py info PDF
pdf.py merge PDF PDF... [-o SALIDA]
pdf.py extract PDF PÁGINAS [-o SALIDA]          # 1-3,7,10-z · r1 = última
pdf.py split PDF [--every N] [-o CARPETA]
pdf.py rotate PDF 90|180|270|-90 [--pages P]
pdf.py compress PDF [--quality screen|ebook|printer|high] [--web]
pdf.py protect PDF --password X [--owner-password Y] [--no-print] [--no-copy] [--no-modify]
pdf.py unprotect PDF --password X
pdf.py stamp PDF --text T [--color gray|red|blue|<xcolor>] [--opacity 0.15] [--angle G] [--below]
pdf.py pdfa PDF [--level 1b|2b|3b]
```

Todas aceptan `-o`, `--json` y `--messages es|en|pt`. La salida por defecto es
`<nombre>-<operación>.pdf` y nunca la propia entrada. Los PDF que piden
contraseña para abrirse se rechazan salvo en `info` y `unprotect`. La
contraseña puede ir en `MEOW_PDF_PASSWORD` y se pasa a qpdf por un archivo
temporal privado. `compress` usa Ghostscript y después una pasada sin
pérdida con qpdf; nunca devuelve un archivo mayor que el original. `pdfa`
convierte con Ghostscript y el perfil sRGB.

## Limitaciones conocidas

- En árabe y hebreo, los recuadros `note`/`warning`/`tip` y las columnas `S`
  de `siunitx` aún no se alinean bien; usa texto y columnas normales.
- `--tagged` falla con `tcolorbox` y con algunas clases en TeX Live 2023
  (ver `guides/pdf.md`); los formularios rellenables no admiten `--pdfa`.
- Con pdfLaTeX, el ruso necesita fuentes escalables (`cm-super`); es más
  sencillo usar XeLaTeX con una fuente OpenType.
