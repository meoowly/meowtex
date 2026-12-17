# Referencia de meowTeX

## Paquetes

| Paquete | Uso |
|---|---|
| `meowtex` | Estilo de documentos (`article`, `report`, `book`). Carga `meowtex-language` y, si se pide, `meowtex-citations`. |
| `meowtex-language` | Idioma, tipografía y formato numérico. Úsalo solo en Beamer, IEEE u otras clases con formato propio. |
| `meowtex-citations` | Normas de citación con biblatex + Biber. Lo carga `meowtex` con `citas=`. |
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
| `beamerthememeowtex` | Tema Beamer: `\usetheme[color=azul]{meowtex}`. |

## Opciones de `meowtex`

```latex
\usepackage[idioma=es, otros=en, citas=apa, formato=estandar,
            color=azul, fuente=pagella, compacto]{meowtex}
```

| Opción | Valores | Por defecto |
|---|---|---|
| `idioma` | `es` `en` `en-gb` `en-us` `pt` `pt-br` `fr` `de` `it` `ca` `gl` `eu` `nl` `pl` `ru` `uk` `el` `ar` `he` o un nombre de babel | `es` |
| `otros` | idiomas secundarios separados por `/` (`en/fr`) | — |
| `fuente` | `lmodern` (Latin Modern) `termes` (tipo Times) `pagella` `heros` o una familia del sistema (solo XeLaTeX/LuaLaTeX) | `lmodern` (en `formato=apa`, `termes`) |
| `sans` | texto principal sin serifa | no |
| `citas` | `apa` `ieee` `vancouver` `chicago` `iso690` `harvard` `numerica` | sin bibliografía |
| `formato` | `estandar`, `apa` | `estandar` |
| `color` | `azul` `oceano` `gris` `verde` `burdeos` | `azul` (`oceano` en los CV) |
| `compacto` | márgenes de 2 cm | no |
| `margen` | margen derecho ancho para `\notamargen` | no |
| `marcadeagua` | texto en diagonal en todas las páginas (`BORRADOR`, `CONFIDENCIAL`…) | — |

### `formato=apa`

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
| `\subtitulo{…}` | Subtítulo de la portada. |
| `\institucion{…}` | Institución o empresa. |
| `\datosportada{…}` | Líneas extra de portada (asignatura, director, versión…). Admite `\\`. |
| `\titulocorto{…}` | Título para el encabezado de página (en `article`). |
| `\cabecera` | Bloque de título compacto (título y `\subtitulo` a la izquierda; `\author` y `\date` a la derecha). Para tareas y apuntes. |
| `\notamargen{…}` | Nota al margen; con la opción `margen` hay sitio para ellas. |
| `\mtxportada` | Portada (en APA, portada de estudiante). |
| `\mtxtitulo` | Título centrado en negrita al inicio del texto (APA). |
| `\palabrasclave{…}` | «Palabras clave:» traducido al idioma activo. |
| `nota`, `aviso`, `idea` | Recuadros. Título opcional: `\begin{nota}[Título]`. |
| `\mtxtexto{clave}` | Textos traducidos: `nota`, `aviso`, `idea`, `clave`, `codigo`. |
| `\mtxdefinirtextos{idioma}{nota}{aviso}{idea}{palabras clave}{código}` | Añade o cambia traducciones. |
| `\mtxpaleta{nombre}` | Cambia la paleta en cualquier punto. |

Colores: `mtxTexto`, `mtxPrimario`, `mtxAcento`, `mtxGris`, `mtxLinea`, `mtxFondo`.

| Comando o entorno | Uso |
|---|---|
| `\marcadeagua{TEXTO}` | Pone (o, vacío, quita) la marca de agua desde la página actual. |
| `\begin{apaisada}` … `\end{apaisada}` | Páginas apaisadas para tablas o figuras anchas; el visor las muestra giradas. |

Con la clase `book` (o `twoside`), el número de página va al exterior, el
capítulo en la página par y la sección en la impar, y las páginas en blanco
antes de un capítulo no llevan cabecera. En `\frontmatter` y
`\backmatter` la cabecera muestra solo el título del capítulo.

Paquetes ya cargados: `amsmath` (+ `amssymb` o `unicode-math`), `graphicx`,
`booktabs`, `tabularx`, `enumitem`, `caption`, `siunitx`, `listings`, `tikz`,
`tcolorbox`, `titlesec`, `fancyhdr`, `setspace`, `microtype`, `csquotes`, `hyperref`.

## Normas de citación (`citas=`)

| Valor | Estilo biblatex | Cita típica |
|---|---|---|
| `apa` | `apa` | (Knuth, 1984) |
| `ieee` | `ieee` | [1] |
| `vancouver` | `vancouver` | (1) |
| `chicago` | `biblatex-chicago`, autor-fecha | (Knuth 1984) |
| `iso690` | `iso-authoryear` | (KNUTH, 1984) |
| `harvard` | `authoryear` | (Knuth, 1984) |
| `numerica` | `numeric-comp` | [1–3] |

## `meowtex-cv`

```latex
\usepackage[idioma=es, color=azul, fuente=heros, ats, papel=carta]{meowtex-cv}
```

| Opción | Efecto |
|---|---|
| `ats` | Diseño para sistemas ATS: una columna, sin filas de dos columnas ni cuadros de nivel, separadores de texto, sin ligaduras ni guiones. |
| `papel` | `a4` (por defecto) o `letter`. |
| `color`, `idioma`, `fuente`… | Como en `meowtex`. |

El nombre y el puesto de `\cvcabecera` pasan a los metadatos del PDF (autor y título).

| Comando | Descripción |
|---|---|
| `\cvcabecera{Nombre}{Puesto}{Contacto}` | Cabecera; separa los datos con `\cvsep`. |
| `\cvseccion{Título}` | Sección. |
| `\cventrada{Fechas}{Puesto}{Organización}{Lugar}{Descripción}` | Experiencia o formación (admite `itemize`). |
| `\cvhabilidad{Categoría}{Elementos}` | Fila de competencias. |
| `\cvnivel{Idioma}{1-5}{Texto}` | Nivel de idioma. |
| `\cvcompetencias{A, B, C}` | Competencias clave en una línea, en negrita y separadas por «\|». |
| `\cvanchoetiqueta` | Ancho de la columna izquierda (2,9 cm). |
| `\cvdato{Etiqueta}{Texto}` | Fila simple (proyectos, ponencias, premios, docencia). |
| `\yo{Apellido, N.}` | Tu nombre tal como aparece en las listas de autores. |
| `\begin{cvpublicaciones}` `\cvpub{Autores}{Título}{Revista, vol., págs.}{Año}{DOI}` | Publicaciones numeradas; tu nombre sale en negrita y el DOI, enlazado. |

## `scripts/check_ats.py`

```
check_ats.py CV.pdf [--oferta OFERTA.txt] [--mensajes es|en|pt] [--json] [--minimo N]
```

Comprueba: texto extraíble, fuentes incrustadas con mapa Unicode, ligaduras o
glifos ilegibles, correo y teléfono, secciones estándar (experiencia,
formación, competencias en varios idiomas), títulos que comparten línea
(indicio de columnas), imágenes, número de páginas y fechas. Con `--oferta`,
compara las palabras clave más frecuentes de la oferta con el CV. `--minimo`
hace que salga con código 1 si la puntuación es menor.

## `meowtex-diagrams`

```latex
\usepackage{meowtex-diagrams}
```

### Diagramas de flujo

```latex
\begin{flujo}
  \inicio{ini}{Inicio}
  \proceso{p}{$i \gets 0$}
  \decision{d}{$i < n$}
  \proceso{q}{Procesar $a_i$}           % tras una decisión no se une solo
  \fin{fin}{Fin}
  \conectasi{d}{q}
  \conectano{d}{fin}
\end{flujo}
```

| Comando | Forma |
|---|---|
| `\inicio`, `\fin` | Terminal (rectángulo redondeado) |
| `\proceso` | Rectángulo |
| `\subrutina` | Rectángulo con doble borde |
| `\decision` | Rombo |
| `\es` | Entrada/salida (paralelogramo) |

Todos aceptan `[posición]` (`right=of d`, `left=of d`…) como primer argumento
opcional; sin posición, el nodo va debajo del anterior y se une con una
flecha (salvo después de una decisión). Conexiones: `\conecta[etiqueta]{a}{b}`,
`\conectasi`, `\conectano`, `\conectacodo` (horizontal y luego vertical) y
`\conectaretorno` (vuelve por la izquierda). Para casos especiales vale
cualquier `\draw[mtx/flecha] …` de TikZ.

### Grafos, árboles y autómatas

| Comando | Descripción |
|---|---|
| `\begin{grafo}…\end{grafo}` | Lienzo para grafos. |
| `\vertice[opc]{id}{(x,y)}{etiqueta}` | Vértice. |
| `\arista[peso][opc]{a}{b}` / `\arco[peso][opc]{a}{b}` | Arista / arista dirigida (`opc`: `bend left`…). |
| `\buclegrafo[peso]{a}` | Lazo sobre un vértice. |
| `\grafocircular[dirigido, radio=2cm]{A,B,C}{A-B/3, B-C}` | Grafo con vértices en círculo; el peso va tras `/`. |
| `\arbol{[A [B] [C]]}` | Árbol jerárquico (sintaxis de `forest`). |
| `\arbolbinario{[8 [3] [10]]}` | Árbol con nodos circulares; `[,phantom]` deja un hueco. |
| `\begin{automata}…\end{automata}` | Lienzo para autómatas. |
| `\estado[inicial, final, right=of q0]{id}{etiqueta}` | Estado. |
| `\transicion[bend left]{a}{b}{símbolos}` | Transición. |
| `\bucle[above]{a}{símbolos}` | Transición a sí mismo. |

`\mtxsi` y `\mtxno` dan «Sí» y «No» en el idioma activo. Los estilos TikZ
(`mtx/proceso`, `mtx/flecha`, `mtx/vertice`…) se pueden usar directamente.

### Diagramas externos

`\diagramaexterno[opciones de includegraphics]{archivo.mmd|.dot|.gv|.puml}`
incluye `archivo.pdf`. Sin opciones, a tamaño natural, reducido al ancho de
línea y al 45 % del alto del texto si es mayor. Si el PDF no existe, muestra
un recuadro con el nombre. `compile.py` genera los PDF que faltan o que son
más antiguos que su fuente, con el color de la opción `color=` del documento.

```
diagram.py FUENTE... [-o SALIDA] [--formato pdf|png|svg] [--color azul|oceano|gris|verde|burdeos|#RRGGBB]
           [--sin-estilo] [--json] [--mensajes es|en|pt]
```

Mermaid con `mmdc` (o `npx @mermaid-js/mermaid-cli`) y Chrome/Chromium
(`PUPPETEER_EXECUTABLE_PATH` si no lo encuentra); Graphviz con `dot` (respeta
`layout=`); PlantUML con `plantuml` y `rsvg-convert` para el PDF. Los
atributos escritos en la fuente prevalecen sobre el estilo de meowTeX.

## `meowtex-math`

```latex
\usepackage[recuadros, porcapitulo]{meowtex-math}
```

| Opción | Efecto |
|---|---|
| `recuadros` | Teoremas y definiciones en recuadros suaves (por defecto, línea de color a la izquierda). |
| `porcapitulo` | Numeración por capítulo en lugar de por sección. |
| `continua` | Numeración simple 1, 2, 3 (tareas, exámenes). |

Entornos (nombre según el idioma; título opcional entre corchetes):
`teorema`, `lema`, `proposicion`, `corolario` (cursiva); `definicion`,
`ejemplo`, `ejercicio` (normal); `observacion` (sin número); `demostracion` y
`solucion` (terminan en □). Comparten numeración. Para otro idioma:
`\mtxdefinirnombres{idioma}{Teorema}{Lema}…{Demostración}{Solución}`.

| Comando | Resultado |
|---|---|
| `\matriz{1 & 2 \\ 3 & 4}` | Matriz entre corchetes. |
| `\determinante{…}` | Determinante (barras). |
| `\aumentada{k}{…}` | Matriz aumentada con la barra antes de las últimas `k` columnas. |
| `\opfilas{F_2 \to F_2 - 3F_1, F_3 \to F_3 + F_1}` | Flecha con las operaciones de fila. |
| `\pivote{x}` | Resalta un pivote. |

### `scripts/matrices.py`

```
matrices.py gauss|gauss-jordan|inversa|determinante MATRIZ [--aumentada K] [--idioma es|en|pt] [--por-linea N]
```

`MATRIZ`: filas separadas por `;` (admite fracciones como `1/2`) o JSON
(`[[1,2],[3,4]]`). Devuelve un `align*` listo para pegar. Las filas se
llaman F (es), R (en) o L (pt).

## `meowtex-code`

```latex
\usepackage[sinnumeros, sinfin, sinpseudo]{meowtex-code}   % meowtex ya lo carga
```

| Opción | Efecto |
|---|---|
| `sinnumeros` | Sin números de línea por defecto. |
| `sinfin` | Pseudocódigo sin líneas «fin si», «fin para» (estilo Cormen). |
| `sinpseudo` | No carga `algorithm` ni `algpseudocode`. |

| Entorno o comando | Uso |
|---|---|
| `\begin{codigo}[claves]{lenguaje}` | Código en recuadro. |
| `\begin{codigotexto}[claves]` | Igual, sin resaltado. |
| `\codigoarchivo[claves]{lenguaje}{ruta}` | Código leído de un archivo. |
| `\begin{terminal}` | Sesión de consola (fondo oscuro). |
| `\begin{salida}` | Salida de un programa. |
| `\cod{...}` o `\cod\|...\|` | Código en línea (no dentro de títulos ni pies). |
| `\llamada{n}` | Marca numerada; dentro del código, `(*@\llamada{1}@*)`. |

Claves: `archivo=` (título del recuadro), `leyenda=` (leyenda numerada,
entra en `\lstlistoflistings`), `desde=` (primer número de línea),
`lineas=3-8` (solo esas líneas), `sinnumeros`, y cualquier clave de tcolorbox.
`(*@\label{lin:x}@*)` en una línea permite citarla con `\ref{lin:x}`.

Lenguajes añadidos a los de `listings`: JavaScript, TypeScript, Go, Rust,
Kotlin, Swift, JSON, YAML.

### Pseudocódigo

`\begin{algoritmo}[Título][etiqueta][posición]` crea un flotante «Algoritmo
n» con estilo de reglas y líneas numeradas; `pseudocodigo` es la versión sin
flotante. Dentro, los comandos de `algpseudocode`: `\Require`/`\Entrada`,
`\Ensure`/`\Salida`, `\State`, `\If`/`\ElsIf`/`\Else`/`\EndIf`,
`\For`/`\ForAll`/`\EndFor`, `\While`/`\EndWhile`, `\Repeat`/`\Until`,
`\Loop`/`\EndLoop`, `\Function`/`\EndFunction`, `\Procedure`/`\EndProcedure`,
`\Call`, `\Return`, `\Comment`. `\kw{a}` da a otra palabra el mismo estilo.
`\listofalgorithms` genera el índice.

Las palabras clave siguen al idioma activo (es, en, pt, fr, de, it, ca, gl).
Para otro: `\mtxdefinirpseudocodigo{idioma}{if, then, else, end, for, for all,
do, while, repeat, until, loop, procedure, function, return, Input, Output}`.

## `meowtex-exam`

```latex
\documentclass[11pt,a4paper]{exam}
\usepackage[idioma=es, color=azul, soluciones]{meowtex-exam}
```

`soluciones` (o `compile.py --definir soluciones`) imprime el solucionario:
soluciones, opciones correctas y huecos rellenos, con «SOLUCIONES» en la
cabecera.

| Comando | Uso |
|---|---|
| `\institucion`, `\asignatura`, `\title`, `\date`, `\duracion` | Datos de la cabecera. |
| `\cabeceraexamen` | Bloque de título con duración y puntos totales. |
| `\camposalumno[nombre,documento,grupo]` | Línea para nombre, DNI y grupo. |
| `instrucciones` | Recuadro con lista de instrucciones (`\item`). |
| `\tablanotas` | Tabla de puntos por pregunta. |

Todo lo de la clase `exam` sigue igual: `\question[2]`, `parts`/`\part`,
`choices`/`checkboxes` con `\CorrectChoice`, `\fillin[respuesta]`,
`solution`, `solutionorlines`, `solutionorbox`, `\bonusquestion`.
Textos traducidos para es, en, en-gb, pt, pt-br, fr, de, it, ca, gl;
otros con `\mtxdefinirexamen{idioma}{...}` (ver el paquete).

## `meowtex-letter`

```latex
\documentclass[11pt]{article}
\usepackage[idioma=es, papel=a4, color=azul]{meowtex-letter}
```

`membrete=cv` cambia el membrete por la cabecera de los CV (nombre centrado
y datos de contacto en una línea): úsalo con `color=oceano` para que carta
y CV formen un conjunto. `sinmembrete` lo quita (papel ya impreso).

| Comando | Uso |
|---|---|
| `\remitente{Nombre}{Dirección \\ con saltos}` | Membrete (opción `sinmembrete` para papel ya impreso). |
| `\contacto{tel \| correo}` | Línea de contacto; `\|` separa los datos. |
| `\destinatario{…}` | Bloque del destinatario. |
| `\lugar{Madrid}`, `\fecha{…}` | Lugar y fecha (por defecto, hoy en el idioma de la carta). |
| `\referencia{…}`, `\asunto{…}` | Referencia y asunto. |
| `\despedida{…}`, `\firma{Nombre}{Cargo}` | Cierre y firma. |
| `\anexos{…}`, `\copia{…}` | Anexos y copias. |
| `\begin{carta}{Saludo}` … `\end{carta}` | Cuerpo de la carta. |

## `meowtex-poster`

```latex
\documentclass[25pt, a0paper, portrait, margin=0mm, innermargin=20mm]{tikzposter}
\usepackage[idioma=es, color=azul]{meowtex-poster}
```

Opción `serif` para Latin Modern Roman (por defecto, Latin Modern Sans).
`\title`, `\author`, `\institute`, `\datosposter{congreso · lugar · fecha}`,
`\maketitle`; bloques con `\block{Título}{Texto}` dentro de
`\begin{columns}\column{0.5}…\end{columns}`. `\destacado{…}` resalta un
resultado. `\begin{escalado}[2.5]…\end{escalado}` dibuja su contenido a 10 pt
y lo amplía: úsalo para diagramas y figuras pensados para un artículo.

## `meowtex-cheatsheet`

```latex
\documentclass{article}
\usepackage[idioma=es, columnas=3, apaisado]{meowtex-cheatsheet}
```

| Opción | Efecto |
|---|---|
| `columnas=N` | Número de columnas (3). |
| `apaisado` | Página horizontal. |
| `denso` | Letra de 7 pt, márgenes de 0,7 cm, bloques sin fondo y líneas entre columnas. |
| `equilibrado` | Equilibra las columnas (para contenido de menos de una página; los bloques no se parten). |
| `color`, `papel` | Paleta y `a4`/`carta`. |

| Comando | Uso |
|---|---|
| `\cabecerachuleta{Título}{Subtítulo}` | Título a todo el ancho. |
| `\begin{bloque}{Título}` | Bloque con título; se parte entre columnas salvo con `equilibrado`. |
| `\begin{claves}[ancho]` `\clave{orden}{descripción}` | Tabla de órdenes, atajos o términos. |
| `\formula{Nombre}{\(…\)}` | Fórmula con su nombre a la izquierda. |
| `\pie{Texto}` | Línea final pequeña. |

## `meowtex-invoice`

```latex
\documentclass[11pt]{article}
\usepackage[idioma=es, moneda=EUR]{meowtex-invoice}
```

Opciones: `moneda=EUR|USD|GBP|CHF|MXN|ARS|COP|CLP|BRL|JPY` (otro código se
escribe tal cual), `simbolo=…`, `presupuesto` (presupuesto en lugar de
factura), `color`, `papel`.

| Comando | Uso |
|---|---|
| `\emisor{Nombre}{Dirección\\NIF}`, `\contactoemisor{…}` | Quien factura. |
| `\cliente{Nombre}{Dirección\\NIF}` | A quien se factura. |
| `\numero{…}`, `\fecha{…}`, `\vencimiento{…}` | Datos de la factura (en un presupuesto, `\vencimiento` es la validez). |
| `\impuesto{IVA}{21}` | Impuesto sobre la base. |
| `\retencion{IRPF}{15}` | Retención que se resta. |
| `\begin{conceptos}` `\concepto[unidad]{Descripción}{cantidad}{precio}` | Líneas; al cerrar imprime base, impuesto, retención y total. |
| `\pago{…}`, `\notas{…}` | Texto al final. |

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
| `mtx/barras`, `mtx/apiladas`, `mtx/barras-h` | Barras agrupadas, apiladas y horizontales. Leyenda debajo. |
| `mtx/lineas` | Líneas con marcadores distintos (legibles en blanco y negro). |
| `mtx/dispersion` | Solo puntos, rejilla en los dos ejes. |
| `mtx/area` | Áreas apiladas (`\addplot … \closedcycle;`). |

Colores de las series: `mtxPrimario`, `mtxAcento`, `mtxSerie3`…`mtxSerie6`.
Listas de ciclo: `mtx-lineas`, `mtx-relleno`, `mtx-puntos`, `mtx-area`. Con un
idioma de coma decimal (`es`, `fr`, `de`, `pt`…) los números de los ejes usan
coma y espacio fino como separador de miles a partir de 10 000.

## `scripts/table.py` y `scripts/chart.py`

```
table.py DATOS [--hoja H] [--columnas A,B] [--decimales N] [--total]
         [--leyenda T] [--etiqueta K] [--posicion P] [--larga] [--ancho]
         [--idioma L] [--documento] [-o SALIDA]
chart.py DATOS --tipo barras|barras-h|apiladas|lineas|dispersion|area|tarta
         [--x COL] [--y A,B] [--titulo T] [--xlabel T] [--ylabel T]
         [--ancho L] [--alto L] [--etiquetas] [--sin-leyenda]
         [--leyenda T] [--etiqueta K] [--posicion P] [--documento] [-o SALIDA]
```

`DATOS` puede ser `.csv`/`.tsv` (separador `,` `;` `|` o tabulador), `.xlsx`
(primera hoja o `--hoja nombre|número`), `.json` (lista de objetos, objeto de
columnas o `{"x": […], "series": {…}}`) o `-` para leer de la entrada
estándar. Los números se aceptan como `1.234,5` o `1,234.5`, con `%`, símbolos
de moneda, espacios de miles o negativos contables `(3)`; el código generado
los lleva con punto y LaTeX los muestra según el idioma. `--documento` escribe
un documento completo que compila solo, útil para revisar el resultado.

## `scripts/review.py`

```
review.py DOCUMENTO [--json] [--estadisticas] [--nivel error|aviso|nota]
          [--estricto] [--sin-paquetes] [--mensajes es|en|pt]
```

Sigue `\input` e `\include`. Sale con 1 si hay errores (o avisos, con
`--estricto`). Una línea que termina en `% review: ignore` no se revisa.

| Nivel | Comprobaciones |
|---|---|
| `error` | `25%` (empieza un comentario), `&` fuera de tablas y alineaciones, `_`/`^`/`#` en texto, `\ref` a etiquetas inexistentes, etiquetas duplicadas, citas sin entrada en el `.bib`, claves duplicadas en el `.bib`, `.bib` o `\input` inexistentes, paquetes o clase no instalados. |
| `aviso` | Falta `~` antes de `\ref`/`\cite`, comillas rectas, `\\` para separar párrafos, `$$…$$`, `eqnarray`, `\bf`/`\it`…, espacio antes de `\footnote`, `\label` antes de `\caption`, flotantes sin `\caption`, entradas del `.bib` sin campos obligatorios, paquetes obsoletos (`subfigure`, `times`, `a4wide`…). |
| `nota` | Etiquetas sin citar, entradas del `.bib` sin citar, palabras repetidas, `TODO`/`FIXME`, frases de más de 45 palabras, flotantes sin `\label`. |

Estadísticas (`estadisticas` en el JSON): palabras del cuerpo (sin comandos,
matemáticas ni números), palabras por sección, frases, media por frase,
párrafos, tiempo de lectura, legibilidad (Fernández Huerta en español, Flesch
en inglés y su adaptación en portugués; 0 = muy difícil, 100 = muy fácil),
figuras, tablas, ecuaciones numeradas, notas al pie, obras citadas y entradas
del `.bib`.

## `scripts/doi.py`

```
doi.py [DOI ...] [--archivo LISTA] [--bib ARCHIVO.bib] [--formato biblatex|bibtex]
       [--csl JSON] [--correo DIRECCIÓN] [--json] [--mensajes es|en|pt]
```

Acepta `10.xxxx/…`, `doi:10.xxxx/…` o `https://doi.org/…`. Consulta doi.org
(CSL-JSON, válido para Crossref, DataCite y otras agencias) y, si falla, la
API de Crossref. Tipos: artículo, ponencia, capítulo, libro, informe, tesis,
conjunto de datos y preprint. Con `--bib` añade al final del archivo y salta
los DOI que ya están. `--csl` usa metadatos ya descargados (sin red).

## `meowtex-dynamic`

```latex
\usepackage{meowtex-dynamic}             % marcas grises en los campos vacíos
\usepackage[estricto]{meowtex-dynamic}   % un campo vacío es un error
\usepackage[marcas=false]{meowtex-dynamic}   % un campo vacío no imprime nada
```

| Comando | Uso |
|---|---|
| `\ponerdato{campo}{valor}`, `\datos{a=1, b=2}` | Dar valor a campos (también en el preámbulo). |
| `\dato{campo}` | Imprime el valor. |
| `\datotexto{campo}` | Valor expandible, para metadatos (`pdftitle`) o nombres. |
| `\sidato{campo}{con valor}{vacío}` | Según la celda tenga algo o no. |
| `\siigual{campo}{valor}{sí}{no}` | Compara el valor (sin espacios en los extremos). |
| `\registro`, `\totalregistros` | Número de fila y total durante `merge.py`. |
| `\activar{a, b}`, `\desactivar{a}` | Interruptores. |
| `\siactivo{a}{sí}{no}`, `\cuando{a}{texto}`, `\cuandono{a}{texto}` | Texto según el interruptor; `!a` niega. |
| `\begin{variante}{a} … \end{variante}` | Bloque que solo aparece si `a` está activo (`{!a}`: si no lo está). No admite `\verb`. |

`compile.py --definir a` activa el interruptor `a` sin editar el archivo.

## `scripts/merge.py`

```
merge.py PLANTILLA DATOS [-o CARPETA] [--nombre PATRÓN] [--unir] [--filas 1-3,7]
         [--hoja H] [--latex] [--conservar] [--json] [--mensajes es|en|pt]
```

`DATOS` como en `table.py` (CSV, Excel, JSON). Cada columna es un campo con el
nombre de su cabecera. Por defecto, un PDF por fila en `<carpeta de la
plantilla>/merge/`, llamado `<plantilla>-{n}`; `--nombre` admite `{columna}` y
`{n}` (los valores se convierten a nombres de archivo seguros, y dos filas con
el mismo nombre reciben `-2`, `-3`…). `--unir` hace un solo PDF con la
numeración de páginas reiniciada en cada registro. Los valores se escapan
salvo con `--latex`. Las filas totalmente vacías se saltan.

## `meowtex-forms`

```latex
\usepackage{meowtex-forms}              % campos interactivos (AcroForm)
\usepackage[imprimir]{meowtex-forms}    % solo recuadros, para rellenar a mano
```

| Comando | Campo |
|---|---|
| `\campotexto[claves]{nombre}{Etiqueta}` | Texto de una línea. |
| `\campoarea[claves]{nombre}{Etiqueta}` | Texto de varias líneas (`lineas=4`). |
| `\casilla[claves]{nombre}{Texto}` | Casilla de verificación (`valor=x` la marca). |
| `\opciones[claves]{nombre}{Etiqueta}{A, B, C}` | Botones de opción; `valor=A` la preselecciona. |
| `\desplegable[claves]{nombre}{Etiqueta}{A, B, C}` | Lista desplegable. |
| `\seccionformulario{Título}` | Título de sección con filete. |
| `\botonesformulario` | Botones «Borrar» e «Imprimir» (traducidos). |

Claves: `ancho=` (por defecto `\linewidth`), `lineas=`, `valor=`,
`obligatorio` (asterisco y campo obligatorio), `max=` (caracteres), `ayuda=`
(texto gris bajo el campo). Todo va dentro de `\begin{formulario}`.
`compile.py --definir imprimir` da la versión en papel.

## `scripts/diff.py`

```
diff.py ANTERIOR.tex NUEVO.tex [-o SALIDA.pdf] [--conservar] [--json]
diff.py DOCUMENTO.tex --git REVISIÓN [-o SALIDA.pdf]
```

Usa `latexdiff` con `\input`/`\include` expandidos. Lo añadido se subraya en
el color primario y lo borrado se tacha en rojo, palabra a palabra (sin
`ulem`). Con `--git`, compara con el archivo en esa revisión (commit, etiqueta
o rama). El JSON trae `anadidos` y `borrados` (número de cambios).

## `scripts/convert.py`

```
convert.py ENTRADA [-o SALIDA] [--idioma auto|es|en|...] [--clase article|report]
             [--portada] [--citas NORMA] [--motor auto|pandoc|interno]
             [--compilar] [--mensajes es|en|pt] [--json]
```

| Origen | Resultado |
|---|---|
| `#`, `##`… (o estilos «Título 1»… de Word) | `\section`, `\subsection`… Un único `#` al principio pasa a ser el título. |
| Metadatos YAML (`title`, `author`, `date`, `lang`) o propiedades del .docx | `\title`, `\author`, `\date`, idioma. |
| Listas, casillas `- [x]` | `itemize` / `enumerate`, ☒ / ☐. |
| Tablas | `booktabs`; columnas `X` si el texto es largo. |
| `` ```python `` | `\begin{codigo}{Python}`; `console` → `terminal`; `output` → `salida`. |
| `> [!NOTE]`, `> [!TIP]`, `> [!WARNING]` | `nota`, `idea`, `aviso`. |
| `::: nota`, `::: {.teorema title="…"}` | Recuadros o entornos de `meowtex-math`. |
| `$…$`, `$$…$$`, ecuaciones de Word | `\(…\)`, `\[…\]`. |
| Imágenes | Tamaño natural, reducidas al ancho del texto si no caben. Las de Word se extraen en `img/`. |

`--motor auto` usa pandoc si está instalado y el conversor interno si no.
El interno no admite HTML incrustado (lo quita y avisa) ni `.odt`/`.html`.

## Tema Beamer

```latex
\documentclass[aspectratio=169]{beamer}
\usepackage[idioma=es, fuente=heros]{meowtex-language}
\usetheme[color=azul]{meowtex}     % opción: sinseparadores
```

## `scripts/compile.py`

```
compile.py DOCUMENTO [--motor auto|pdflatex|xelatex|lualatex] [--salida DIR]
            [--nombre NOMBRE] [--definir MACRO]... [--pdfa [1b|2b|2u|3b|3u]] [--etiquetado]
            [--vista] [--vista-dpi N] [--vista-paginas A-B]
            [--max-pasadas N] [--umbral-overfull PT] [--limpiar]
            [--mensajes es|en|pt] [--json] [--silencioso]
```

- `DOCUMENTO` puede ser un `.tex` o una carpeta con `main.tex`.
- Los auxiliares quedan en `.meowtex-aux/` junto al documento; el PDF, junto
  al `.tex` (o en `--salida`).
- Idioma de los mensajes: `--mensajes`, la variable `MEOW_LANG` o el `LANG` del sistema.
- `--pdfa` (por defecto 2b) y `--etiquetado` añaden `\DocumentMetadata` antes
  del documento (salvo que ya lo tenga), con el idioma de `idioma=`. Tras
  compilar se comprueba que el PDF declara PDF/A y que todas las fuentes están
  incrustadas. `--etiquetado` es experimental: ver `guides/pdf.md`.
- Código de salida: 0 si se generó el PDF, 1 si falló la compilación, 2 si
  falta el archivo o el motor.

Orden de decisión del motor: comentario `% !TEX program = …` → paquetes
(`luacode`, `luatexja` → LuaLaTeX; `fontspec`, `polyglossia`, `xeCJK`… →
XeLaTeX) → opciones de meowTeX (`idioma=ar|he` → LuaLaTeX; otros idiomas no
latinos o `fuente=` de sistema → XeLaTeX) → escritura del texto → pdfLaTeX.

## `meowtex-transcription`

```latex
\usepackage{meowtex-transcription}           % versión de trabajo
\usepackage[limpio]{meowtex-transcription}   % versión final (o --definir limpio)
```

| Comando | Versión de trabajo | Con `limpio` |
|---|---|---|
| `\dudoso{texto}` | Texto resaltado en amarillo | Texto normal |
| `\ilegible`, `\ilegible[conjetura]` | `[?]`, `[conjetura?]` en rojo | `[…]` |
| `\paginaoriginal{n}` | «Pág. n» en el margen | Nada |
| `\notatranscripcion{texto}` | Nota al margen en cursiva | Nada |
| `\tachado{texto}` | `[tachado: texto]` en gris | Nada |

La versión de trabajo termina con un recuadro que cuenta las lecturas dudosas
y los pasajes ilegibles. `review.py` los lista como `marca_transcripcion`.

## `scripts/transcribe.py`

```
transcribe.py preparar ORIGINAL... [-o CARPETA] [--perfil general|apuntes|matematicas|empresa|legal]
              [--idioma es] [--lote N] [--dpi 150] [--mitades] [--gris] [--titulo T] [--json]
transcribe.py estado CARPETA [--json]
```

`ORIGINAL` puede ser uno o varios PDF, imágenes o una carpeta de imágenes.
`preparar` crea `pages/pNNN.png` (y `pNNNa/b.png` con `--mitades`; `pNNN.txt`
si el PDF tiene texto digital), `parts/batch-NN.tex` por lote con las reglas
del perfil, `main.tex` y `manifest.json`. Un lote está hecho cuando su archivo
ya no tiene la línea `% meowtex: pendiente`. `estado` da los lotes hechos y
pendientes, el siguiente con sus imágenes y el número de marcas.

## `scripts/pdf.py`

```
pdf.py info PDF
pdf.py unir PDF PDF... [-o SALIDA]
pdf.py extraer PDF PÁGINAS [-o SALIDA]          # 1-3,7,10-z · r1 = última
pdf.py dividir PDF [--cada N] [-o CARPETA]
pdf.py rotar PDF 90|180|270|-90 [--paginas P]
pdf.py comprimir PDF [--calidad pantalla|ebook|imprenta|alta] [--web]
pdf.py proteger PDF --clave X [--clave-propietario Y] [--sin-imprimir] [--sin-copiar] [--sin-modificar]
pdf.py desproteger PDF --clave X
pdf.py sellar PDF --texto T [--color gris|rojo|azul|<xcolor>] [--opacidad 0.15] [--angulo G] [--debajo]
pdf.py pdfa PDF [--nivel 1b|2b|3b]
```

Todas aceptan `-o`, `--json` y `--mensajes es|en|pt`. La salida por defecto es
`<nombre>-<operación>.pdf` y nunca la propia entrada. Los PDF que piden
contraseña para abrirse se rechazan salvo en `info` y `desproteger`. La
contraseña puede ir en `MEOW_PDF_CLAVE` y se pasa a qpdf por un archivo
temporal privado. `comprimir` usa Ghostscript y después una pasada sin
pérdida con qpdf; nunca devuelve un archivo mayor que el original. `pdfa`
convierte con Ghostscript y el perfil sRGB.

## Limitaciones conocidas

- En árabe y hebreo, los recuadros `nota`/`aviso`/`idea` y las columnas `S`
  de `siunitx` aún no se alinean bien; usa texto y columnas normales.
- `--etiquetado` falla con `tcolorbox` y con algunas clases en TeX Live 2023
  (ver `guides/pdf.md`); los formularios rellenables no admiten `--pdfa`.
- Con pdfLaTeX, el ruso necesita fuentes escalables (`cm-super`); es más
  sencillo usar XeLaTeX con una fuente OpenType.
