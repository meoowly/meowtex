# Referencia de meowTeX

## `meowtex-base` (lo cargan todos los demás)

| Comando | Descripción |
|---|---|
| `\meowlogo[tamaño][color]` | Cabeza de gato en TikZ. Por defecto `1em` y `meowPrincipal`. |
| `\meowTeX` | Nombre del proyecto con estilo. |

Colores: `meowNoche` `#1F1B2E`, `meowLavanda` `#6C4AB6`, `meowRosa` `#E8618C`,
`meowMenta` `#3BB7A0`, `meowCrema` `#FBF7F0`, `meowGris` `#6B6779`.
Alias: `meowPrincipal` = lavanda, `meowAcento` = rosa.

## `meowtex` (informes, artículos, tesis)

```latex
\usepackage[ingles, sinlogo, compacto]{meowtex}
```

| Opción | Efecto |
|---|---|
| `ingles` | Compone en inglés (por defecto, español). |
| `sinlogo` | Quita el gato de la cabecera y de la portada. |
| `compacto` | Márgenes de 2 cm. |

| Comando / entorno | Descripción |
|---|---|
| `\subtitulo{…}` | Subtítulo para la portada. |
| `\institucion{…}` | Institución o empresa (admite `\\`). |
| `\meowportada` | Portada con banda oscura. Usa `\title`, `\author` y `\date`. |
| `\begin{nota}[Título]…\end{nota}` | Caja lavanda. El título es opcional. |
| `\begin{aviso}[Título]…\end{aviso}` | Caja rosa para advertencias. |
| `\begin{idea}[Título]…\end{idea}` | Caja menta para consejos. |

Paquetes ya cargados: `amsmath`, `amssymb`, `graphicx`, `booktabs`,
`tabularx`, `enumitem`, `caption`, `siunitx`, `listings`, `tikz`,
`tcolorbox`, `titlesec`, `fancyhdr`, `microtype`, `csquotes`, `hyperref`.

## `meowtex-cv`

```latex
\documentclass[10pt]{article}
\usepackage{meowtex-cv}            % o [ingles]
```

| Comando | Descripción |
|---|---|
| `\cvcabecera{Nombre}{Puesto}{Contacto}` | Cabecera oscura. Separa los datos de contacto con `\cvsep`. |
| `\cvseccion{Título}` | Título de sección con línea. |
| `\cventrada{Fechas}{Puesto}{Organización}{Lugar}{Descripción}` | Experiencia o formación. La descripción admite `itemize`. |
| `\cvhabilidad{Categoría}{Elementos}` | Fila de habilidades. |
| `\cvnivel{Idioma}{1-5}{Texto}` | Nivel con puntos. |
| `\cvanchoetiqueta` | Longitud de la columna izquierda (por defecto `2.8cm`). |

## Tema Beamer `meowtex`

```latex
\documentclass[aspectratio=169]{beamer}
\usetheme{meowtex}                 % o [sinlogo]
```

- La portada usa `\title`, `\subtitle`, `\author`, `\institute` y `\date`;
  colócala en un `frame` con la opción `plain`.
- Cada `\section` genera automáticamente una diapositiva separadora.
- Bloques: `block`, `alertblock`, `exampleblock`.

## Scripts

| Comando | Descripción |
|---|---|
| `scripts/build.sh` | Compila todas las plantillas en `build/`. |
| `scripts/build.sh cv tesis` | Compila solo esas plantillas. |
| `scripts/build.sh ruta/doc.tex` | Compila cualquier documento; el PDF queda junto al `.tex`. |
| `scripts/nuevo.sh <plantilla> <carpeta>` | Crea un documento nuevo. |

Variables: `MEOW_ENGINE` (`latexmk` o `tectonic`), `MEOW_OUT` (carpeta de
salida) y `MEOW_CLEAN=1` (borra los auxiliares).

Para usar XeLaTeX o LuaLaTeX, pon en las primeras líneas del documento
`% !TEX program = xelatex` (o `lualatex`).
