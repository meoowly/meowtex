<div align="center">

<img src="docs/img/logo.svg" width="110" alt="Logotipo de meowTeX: una cabeza de gato morada">

# meowTeX

**Documentos LaTeX bonitos, en español y sin pelearte con el preámbulo.**

Plantillas listas para usar, un tema Beamer propio, un script de compilación
de una línea y una *skill* para que Claude escriba tus documentos por ti.

[![Compilar plantillas](https://github.com/meoowly/meowtex/actions/workflows/build.yml/badge.svg?branch=Dev)](https://github.com/meoowly/meowtex/actions/workflows/build.yml)
![LaTeX](https://img.shields.io/badge/LaTeX-pdflatex%20%7C%20latexmk-6C4AB6)
![Idioma](https://img.shields.io/badge/idioma-espa%C3%B1ol-E8618C)
![Licencia](https://img.shields.io/badge/licencia-MIT-3BB7A0)

</div>

---

## ¿Qué incluye?

| Plantilla | Para qué sirve | Clase |
|---|---|---|
| [`cv`](templates/cv/main.tex) | Currículum de una página con cabecera oscura, experiencia, habilidades e idiomas con niveles. | `article` + `meowtex-cv` |
| [`informe`](templates/informe/main.tex) | Informes técnicos o de negocio: portada, índice, tablas con `siunitx`, gráficos TikZ y cajas destacadas. | `article` + `meowtex` |
| [`tesis`](templates/tesis/main.tex) | TFG, TFM o tesis: preliminares en romanos, resumen bilingüe, capítulos, bibliografía y apéndices. | `report` + `meowtex` |
| [`presentacion`](templates/presentacion/main.tex) | Diapositivas 16:9 con portada, separadores de sección automáticos y bloques de colores. | `beamer` + tema `meowtex` |

<table>
  <tr>
    <td align="center"><img src="docs/img/cv.png" width="190" alt="Vista previa del CV"><br><sub>cv</sub></td>
    <td align="center"><img src="docs/img/informe.png" width="190" alt="Portada del informe"><br><sub>informe</sub></td>
    <td align="center"><img src="docs/img/informe-interior.png" width="190" alt="Página interior del informe"><br><sub>informe (interior)</sub></td>
    <td align="center"><img src="docs/img/tesis.png" width="190" alt="Portada de la tesis"><br><sub>tesis</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="docs/img/presentacion.png" width="380" alt="Portada de la presentación"><br><sub>presentacion</sub></td>
    <td colspan="2" align="center"><img src="docs/img/presentacion-bloques.png" width="380" alt="Diapositiva con bloques"><br><sub>presentacion (bloques)</sub></td>
  </tr>
</table>

Los PDF de ejemplo se generan en cada *push* con GitHub Actions: abre la última
ejecución de **Compilar plantillas** y descarga el artefacto `meowtex-pdf`.

## Empezar en 30 segundos

```bash
git clone https://github.com/meoowly/meowtex.git
cd meowtex

# Crea tu documento a partir de una plantilla…
scripts/nuevo.sh informe ~/documentos/mi-informe

# …edítalo y compílalo (el PDF queda junto al .tex)
scripts/build.sh ~/documentos/mi-informe/main.tex
```

Para compilar todas las plantillas de ejemplo en `build/`:

```bash
scripts/build.sh              # todas
scripts/build.sh cv tesis     # solo algunas
```

### Requisitos

- **TeX Live** (2022 o posterior) con `latexmk`. En Debian/Ubuntu:

  ```bash
  sudo apt install latexmk texlive-latex-recommended texlive-latex-extra \
    texlive-lang-spanish texlive-fonts-recommended texlive-science lmodern tex-gyre
  ```

  En macOS basta con [MacTeX](https://tug.org/mactex/) y en Windows con
  [MiKTeX](https://miktex.org/) o TeX Live.
- **Alternativa ligera:** [Tectonic](https://tectonic-typesetting.github.io/).
  `scripts/build.sh` lo usa automáticamente si no encuentra `latexmk`, o
  puedes forzarlo con `MEOW_ENGINE=tectonic` (soporte experimental).

## Usar el estilo en tus propios documentos

Los paquetes viven en [`tex/`](tex/). `scripts/build.sh` ya los añade a la ruta
de búsqueda de TeX; si compilas por tu cuenta, copia la carpeta junto a tu
documento o añádela a `TEXINPUTS`.

```latex
\documentclass{article}
\usepackage{meowtex}          % opciones: ingles, sinlogo, compacto

\title{Mi documento}
\subtitulo{Con estilo gatuno}
\author{Nombre Apellido}
\institucion{Mi organización}

\begin{document}
\meowportada
\section{Hola}
\begin{nota}Esto es una caja destacada.\end{nota}
\end{document}
```

| Paquete | Qué aporta |
|---|---|
| `meowtex-base` | Paleta de colores (`meowNoche`, `meowLavanda`, `meowRosa`, `meowMenta`, `meowCrema`, `meowGris`), el logotipo `\meowlogo[tamaño][color]` y `\meowTeX`. |
| `meowtex` | Español con `babel` (`Tabla`, coma decimal en `siunitx`), márgenes, títulos de sección, cabeceras, `listings` con acentos, cajas `nota` / `aviso` / `idea` y `\meowportada`. |
| `meowtex-cv` | `\cvcabecera`, `\cvseccion`, `\cventrada`, `\cvhabilidad` y `\cvnivel`. |
| `beamerthememeowtex` | Tema Beamer: `\usetheme{meowtex}` (opción `sinlogo`). |

La referencia completa de comandos está en [`docs/referencia.md`](docs/referencia.md).

## Como *skill* de Claude

Este repositorio es también una *skill*: [`SKILL.md`](SKILL.md) explica a Claude
cómo elegir plantilla, rellenarla con tu contenido, compilarla, revisar el
resultado y entregarte el PDF.

- **Claude Code:** clona el repositorio dentro de `~/.claude/skills/meowtex`
  (o en `.claude/skills/meowtex` de tu proyecto).
- **Claude.ai:** comprime la carpeta en un `.zip` y súbela como *skill* personalizada desde la configuración de Claude.

Después basta con pedir, por ejemplo: *«Hazme un CV con meowTeX a partir de
este texto»* o *«Convierte estas notas en una presentación»*.

## Estructura

```
meowtex/
├── SKILL.md                 instrucciones para Claude
├── scripts/
│   ├── build.sh             compila plantillas o cualquier .tex
│   └── nuevo.sh             crea un documento desde una plantilla
├── tex/                     paquetes y tema Beamer compartidos
├── templates/
│   ├── cv/
│   ├── informe/
│   ├── presentacion/
│   └── tesis/               incluye referencias.bib
├── docs/                    referencia y capturas
└── .github/workflows/       compilación automática de los PDF
```

## Contribuir

1. Trabaja sobre la rama `Dev`.
2. Si añades una plantilla, crea `templates/<nombre>/main.tex`; el script y
   la integración continua la detectan solos.
3. Comprueba que `scripts/build.sh` termina sin errores antes de abrir un PR.

## Licencia

[MIT](LICENSE). Úsalo, modifícalo y compártelo; un ronroneo de agradecimiento
siempre se agradece. 🐈
