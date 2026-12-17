---
name: meowtex
description: Crea documentos LaTeX profesionales en español (o inglés) y los compila a PDF con las plantillas de meowTeX — currículum/CV, informe, tesis/TFG/TFM y presentaciones Beamer. Úsala cuando pidan un PDF, CV, resume, report, thesis, slides o "un documento en LaTeX".
---

# meowTeX

Genera documentos LaTeX con un estilo coherente y los compila a PDF. El
idioma por defecto es el español; cambia a inglés solo si la persona lo pide
o escribe en inglés.

## Archivos de esta skill

- `templates/<nombre>/main.tex`: plantillas de partida (`cv`, `informe`, `tesis`, `presentacion`).
- `tex/`: paquetes compartidos (`meowtex.sty`, `meowtex-cv.sty`, `meowtex-base.sty`, `beamerthememeowtex.sty`).
- `scripts/nuevo.sh`: copia una plantilla a una carpeta nueva.
- `scripts/build.sh`: compila con `latexmk` (o Tectonic) y deja el PDF junto al `.tex`.
- `docs/referencia.md`: todos los comandos y entornos disponibles. Léelo antes de usar un comando que no veas en la plantilla.

## Flujo de trabajo

1. **Elige la plantilla** según lo que se pida:

   | Petición | Plantilla |
   |---|---|
   | CV, currículum, resume, perfil profesional | `cv` |
   | informe, reporte, memoria, documentación, artículo corto, apuntes | `informe` |
   | tesis, TFG, TFM, trabajo académico largo con capítulos | `tesis` |
   | presentación, diapositivas, slides, charla | `presentacion` |

   Si nada encaja, parte de `informe` (es la más general).

2. **Crea el documento** fuera del repositorio de la skill:

   ```bash
   <skill>/scripts/nuevo.sh <plantilla> <carpeta-de-trabajo>
   ```

3. **Rellena el contenido** editando `main.tex`:
   - Sustituye todo el texto de ejemplo; no dejes «Nombre Apellido», cifras
     ficticias ni el gato de relleno en figuras si hay contenido real.
   - Usa solo datos que la persona haya dado. Si falta algo imprescindible
     (por ejemplo, el nombre en un CV), pregunta; si es secundario, omite la
     sección en lugar de inventar.
   - Conserva el preámbulo de la plantilla. Añade paquetes solo si hacen falta.
   - Escapa los caracteres especiales del contenido: `& % $ # _ { } ~ ^ \`.
   - Para inglés: `\usepackage[ingles]{meowtex}` (o `[ingles]{meowtex-cv}`;
     en Beamer cambia la opción de `babel`).
   - Bibliografía: edita `referencias.bib` y cita con `\cite{clave}`.

4. **Compila**:

   ```bash
   <skill>/scripts/build.sh <carpeta-de-trabajo>/main.tex
   ```

   Si falla, el script muestra el final del log. Corrige y vuelve a compilar.
   Errores habituales: caracteres sin escapar, `}` desequilibradas, un
   paquete que no está instalado (busca una alternativa en lugar de
   instalar TeX Live completo).

5. **Revisa el resultado** antes de entregarlo. Si tienes `pdftoppm`,
   convierte las páginas a imagen y míralas:

   ```bash
   pdftoppm -r 60 -png main.pdf /tmp/vista
   ```

   Comprueba que nada se sale de los márgenes, que la portada no se solapa,
   que el CV cabe en las páginas previstas y que no quedan textos de ejemplo.
   Revisa también el log en `.meowtex-aux/main.log` en busca de
   `Overfull \hbox` grandes o referencias `??`.

6. **Entrega** el PDF y, si la persona lo quiere editar, también el `.tex`.

## Instalación de dependencias

Si no hay TeX instalado y puedes instalar paquetes (Debian/Ubuntu):

```bash
sudo apt-get install -y --no-install-recommends latexmk texlive-latex-recommended \
  texlive-latex-extra texlive-lang-spanish texlive-fonts-recommended \
  texlive-science lmodern tex-gyre
```

Si no es posible, prueba con Tectonic (`MEOW_ENGINE=tectonic`) o entrega el
`.tex` explicando cómo compilarlo.

## Estilo

- Paleta: `meowNoche` (texto oscuro), `meowLavanda`/`meowPrincipal`
  (principal), `meowRosa`/`meowAcento` (acento), `meowMenta`, `meowCrema`,
  `meowGris`. Úsala en gráficos TikZ para que todo combine.
- Tablas con `booktabs` (`\toprule`, `\midrule`, `\bottomrule`), nunca
  líneas verticales.
- Números y unidades con `siunitx` (`\num{1234.5}`, `\SI{3}{\percent}`): en
  español salen con coma decimal.
- Cajas destacadas con moderación: `nota`, `aviso`, `idea`.
