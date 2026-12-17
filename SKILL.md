---
name: meowtex
description: Crea documentos LaTeX profesionales en cualquier idioma (CV, informe, tesis/TFG/TFM, trabajo APA, artículo IEEE, presentación Beamer) con normas de citación APA, IEEE, Vancouver, Chicago o ISO 690, y los compila a PDF con diagnóstico de errores. Úsala cuando pidan un PDF, CV, resume, report, thesis, paper, slides o "un documento en LaTeX".
---

# meowTeX

Genera documentos LaTeX sobrios y profesionales y los compila a PDF con el
motor propio de meowTeX. Escribe el documento en el idioma que pida la
persona (o en el que te escriba, si no dice nada).

## Archivos

- `templates/<nombre>/main.tex`: plantillas de partida.
- `tex/`: paquetes compartidos (los encuentra el compilador automáticamente).
- `scripts/nuevo.sh <plantilla> <carpeta>`: copia una plantilla.
- `scripts/compilar.py <doc.tex|carpeta>`: compila, explica errores y genera vistas previas.
- `docs/referencia.md`: todas las opciones y comandos. Léelo antes de usar algo que no esté en la plantilla.
- `ejemplos/idiomas/`: el mismo documento en varios idiomas, útil como modelo.
- `ejemplos/diagramas/`, `ejemplos/matematicas/`, `ejemplos/codigo/`: galerías de modelo.

## 0. Si te dan un Markdown o un Word

Para pasar un `.md` o `.docx` a LaTeX **no lo reescribas a mano**:

```bash
python3 <skill>/scripts/convertir.py entrada.docx -o <carpeta-de-trabajo>/ --json
```

Luego revisa el `.tex` generado: pon el título si falta, ajusta tamaños de
imagen y tablas anchas, cambia `article` por otra plantilla si la persona lo
pide, y compila con `compilar.py`. Si pide además una norma (APA, IEEE), añade
`--citas apa` o aplica `formato=apa` después.

## 1. Elegir plantilla

| Petición | Plantilla |
|---|---|
| CV para enviar a empresas o portales de empleo (por defecto) | `cv-ats` |
| CV de estudiante o recién titulado | `cv-ats-junior` |
| *résumé* para EE. UU. o Canadá, o en inglés | `cv-ats-en` |
| CV para entregar en mano o con diseño más visual | `cv` |
| informe, reporte, memoria, documentación | `informe` |
| apuntes de clase, notas de una asignatura | `apuntes` |
| examen, prueba, control, test (con o sin soluciones) | `examen` |
| tarea, deberes, boletín o hoja de ejercicios resueltos | `tarea` |
| carta formal, carta de presentación, solicitud | `carta` |
| póster científico o de congreso | `poster` |
| tesis, TFG, TFM, trabajo largo con capítulos | `tesis` |
| trabajo, ensayo o artículo «con normas APA» | `apa` |
| artículo o *paper* para un congreso o revista IEEE | `articulo-ieee` |
| presentación, diapositivas, charla | `presentacion` |

Si nada encaja, parte de `informe`.

## 2. Aplicar normas e idioma

Todo se controla con opciones de `\usepackage[...]{meowtex}` (o `meowtex-cv`,
`meowtex-idioma` en Beamer e IEEE):

- **Idioma:** `idioma=es|en|en-gb|pt|pt-br|fr|de|it|ca|gl|eu|nl|pl|ru|uk|el|ar|he`
  (o cualquier nombre de babel). Idiomas secundarios: `otros=en/fr`, y en el
  texto `\begin{otherlanguage}{english}…\end{otherlanguage}`.
- **Normas de citación:** `citas=apa|ieee|vancouver|chicago|iso690|harvard|numerica`.
  Requiere `\addbibresource{referencias.bib}` y `\printbibliography`. Cita con
  `\textcite{}` (narrativa) o `\parencite{}` (entre paréntesis); `\cite{}` también vale.
- **Formato APA 7 completo:** `formato=apa` (junto con `citas=apa`). Usa
  `\mtxportada` (portada de estudiante) y `\mtxtitulo` al empezar el texto.
  Encabezados: `\section` = nivel 1, `\subsection` = nivel 2, `\subsubsection` = nivel 3.
- **IEEE:** usa la plantilla `articulo-ieee` (clase IEEEtran, `\bibliographystyle{IEEEtran}`).
  No le apliques `meowtex.sty`: la clase ya fija el formato.
- **Otras normas** (Vancouver, Chicago, ISO 690…): `informe` o `tesis` con la opción `citas=` que corresponda.
- Si piden una norma que no está en la lista (p. ej. una guía de su
  universidad), parte de la más cercana y ajusta márgenes, interlineado y
  fuente con `geometry`, `setspace` y `fuente=`; di qué has supuesto.

Fuentes: `fuente=lmodern` (Latin Modern, por defecto y preferida: úsala
salvo que la norma pida otra), `termes` (tipo Times, la usan APA e IEEE),
`pagella`, `heros` (sin serifa). Con escrituras no latinas usa una fuente del sistema
que las cubra, p. ej. `fuente={DejaVu Serif}` o `fuente={Noto Naskh Arabic}`.
Paletas: `color=azul|gris|verde|burdeos`.

### Diagramas

Para diagramas de flujo (explicar código o procesos), grafos, árboles y
autómatas, añade `\usepackage{meowtex-diagramas}` y usa sus comandos en lugar
de escribir TikZ a mano: son más cortos y mantienen el estilo. Modelo en
`ejemplos/diagramas/main.tex`; referencia en `docs/referencia.md`. En un
diagrama de flujo, coloca el camino principal en vertical y las ramas a los
lados con `[left=of …]` o `[right=of …]`; revisa la vista previa para evitar
cruces de flechas.

### Matemáticas

Con `\usepackage{meowtex-mate}` tienes `teorema`, `definicion`,
`demostracion`, `ejercicio`, `solucion`… ya traducidos. Para matrices paso a
paso **no hagas las cuentas tú**: ejecuta

```bash
python3 <skill>/scripts/matrices.py gauss|gauss-jordan|inversa|determinante "1 2; 3 4" [--aumentada k] [--idioma es|en|pt]
```

y pega su salida en el documento. Modelo en `ejemplos/matematicas/main.tex`.

### Código y pseudocódigo

`meowtex` ya trae `meowtex-codigo` (en Beamer o IEEE: `\usepackage{meowtex-codigo}`).
Usa `\begin{codigo}[archivo=x.py]{python}` para código, `terminal` para
comandos, `salida` para resultados y `\cod{...}` en línea. Para explicar
código, marca líneas con `(*@\llamada{1}@*)` y explícalas después en una lista
`\begin{enumerate}[label=\protect\llamada{\arabic*}]`. Para pseudocódigo usa
`\begin{algoritmo}[Título][alg:etiqueta]` con los comandos de `algpseudocode`
(`\State`, `\If`, `\For`, `\While`, `\Function`, `\Return`, `\Comment`);
las palabras clave se traducen solas, no las escribas a mano. Modelo en
`ejemplos/codigo/main.tex`.

### Examen

Escribe la solución de cada pregunta en `solution`/`solutionorlines` y marca
las correctas con `\CorrectChoice`. Entrega **dos PDF**: el del alumno
(`compilar.py examen.tex`) y el solucionario
(`compilar.py examen.tex --definir soluciones --nombre examen-soluciones`).
Comprueba que la suma de puntos es la que pidió la persona (aparece en la
cabecera como «Total»).

### Póster

Los bloques van en `\begin{columns}\column{0.5} \block{Título}{Texto} ...`.
Envuelve diagramas de `meowtex-diagramas` en `\begin{escalado}...\end{escalado}`.
Revisa la vista previa: si sobra mucho espacio abajo, agranda figuras; si no
cabe, recorta texto (un póster se lee de pie, a dos metros).

## 3. Redactar

```bash
<skill>/scripts/nuevo.sh <plantilla> <carpeta-de-trabajo>
```

- Sustituye todo el contenido de ejemplo. No dejes nombres, cifras ni citas ficticias.
- Usa solo datos que te den. Si falta algo imprescindible (el nombre en un
  CV), pregunta; si es secundario, omite la sección.
- No inventes referencias bibliográficas: usa las que te den o pide la fuente.
- Escapa los caracteres especiales del texto: `& % $ # _ { } ~ ^ \`.
- Números con `\num{}` y `\SI{}{}`: el separador decimal se adapta al idioma.
- Tablas con `booktabs` (`\toprule`, `\midrule`, `\bottomrule`), sin líneas verticales.

## 4. Compilar y revisar

```bash
python3 <skill>/scripts/compilar.py <carpeta-de-trabajo>/main.tex --vista --json
```

- El compilador elige el motor y ejecuta Biber/BibTeX y las pasadas necesarias.
  No llames a `pdflatex` a mano.
- Si `ok` es `false`, lee `errores[].explicacion` y `errores[].solucion`,
  corrige la línea indicada y vuelve a compilar.
- Revisa `avisos`: citas o referencias sin definir, líneas fuera del margen
  y caracteres que la fuente no tiene. Corrígelos antes de entregar.
- Mira las imágenes de `vistas` (en `<carpeta>/vistas/`): portada, márgenes,
  tablas, que el CV quepa en las páginas previstas y que no quede texto de ejemplo.

Para CV con la opción `ats`, revisa además:

```bash
python3 <skill>/scripts/revisar_ats.py <carpeta>/main.pdf --json [--oferta oferta.txt]
```

Corrige todo lo marcado como `error` o `aviso` (salvo que la persona no quiera
dar un dato, como el teléfono). Si hay oferta, incorpora las palabras clave
que falten **solo si son ciertas para esa persona**; nunca añadas
experiencia o herramientas que no tenga. En un CV ATS: secciones con nombres
estándar, fechas en cada entrada (MM/AAAA), sin foto ni iconos, y logros con
cifras.

## 5. Entregar

Entrega el PDF y, si la persona va a seguir editando, también el `.tex` y el
`.bib`. Indica la norma y el idioma aplicados.

## Dependencias

Si falta TeX y puedes instalar paquetes (Debian/Ubuntu), instala lo que
aparece en la sección «Requisitos» del README. Si el error es un paquete que
falta, el compilador lo dirá: instala solo ese paquete o busca una
alternativa.
