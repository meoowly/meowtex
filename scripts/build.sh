#!/usr/bin/env bash
# meowTeX · compila plantillas o documentos a PDF.
#
# Uso:
#   scripts/build.sh                 # compila todas las plantillas de templates/
#   scripts/build.sh informe tesis   # compila solo las plantillas indicadas
#   scripts/build.sh ruta/doc.tex    # compila cualquier .tex (el PDF queda junto a él)
#
# Variables de entorno:
#   MEOW_ENGINE=latexmk|tectonic   motor (por defecto: latexmk si existe, si no tectonic)
#   MEOW_OUT=dir                   carpeta de salida de los PDF (plantillas: build/;
#                                  archivos sueltos: la carpeta del .tex)
#   MEOW_CLEAN=1                   borra los archivos auxiliares al terminar
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEFAULT_OUT="${MEOW_OUT:-$ROOT/build}"

if [[ -z "${MEOW_ENGINE:-}" ]]; then
  if command -v latexmk >/dev/null 2>&1; then MEOW_ENGINE=latexmk
  elif command -v tectonic >/dev/null 2>&1; then MEOW_ENGINE=tectonic
  else
    echo "meowTeX: no encuentro latexmk ni tectonic. Instala TeX Live o Tectonic." >&2
    exit 1
  fi
fi

# Los paquetes compartidos (meowtex.sty, tema Beamer) viven en tex/.
export TEXINPUTS="$ROOT/tex//:${TEXINPUTS:-}"

compile() {
  local tex="$1" dir name
  dir="$(cd "$(dirname "$tex")" && pwd)"
  name="$(basename "$tex" .tex)"
  local label="${2:-$name}"
  local OUT="${3:-${MEOW_OUT:-$dir}}"
  mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
  echo "=^.^= compilando $label ($MEOW_ENGINE)"

  case "$MEOW_ENGINE" in
    latexmk)
      local aux="$dir/.meowtex-aux"
      # Las plantillas indican su motor en la primera linea: "% !TEX program = xelatex"
      local mode="-pdf"
      if head -n 5 "$tex" | grep -qi '!TEX program *= *xelatex'; then mode="-xelatex"; fi
      if head -n 5 "$tex" | grep -qi '!TEX program *= *lualatex'; then mode="-lualatex"; fi
      ( cd "$dir" && latexmk "$mode" -interaction=nonstopmode -halt-on-error \
          -file-line-error -outdir="$aux" "$name.tex" >/dev/null 2>&1 ) || {
        echo "  ✗ error al compilar $label. Últimas líneas del log:" >&2
        tail -n 30 "$aux/$name.log" >&2 || true
        return 1
      }
      cp "$aux/$name.pdf" "$OUT/$label.pdf"
      if [[ "${MEOW_CLEAN:-0}" == "1" ]]; then rm -rf "$aux"; fi
      ;;
    tectonic)
      tectonic -Z search-path="$ROOT/tex" --keep-logs --outdir "$OUT" "$tex" >/dev/null
      if [[ "$name" != "$label" ]]; then mv "$OUT/$name.pdf" "$OUT/$label.pdf"; fi
      ;;
    *)
      echo "meowTeX: motor desconocido '$MEOW_ENGINE'" >&2; return 1 ;;
  esac
  echo "  ✓ $OUT/$label.pdf"
}

targets=("$@")
if [[ ${#targets[@]} -eq 0 ]]; then
  for d in "$ROOT"/templates/*/; do targets+=("$(basename "$d")"); done
fi

fail=0
for t in "${targets[@]}"; do
  if [[ -f "$t" ]]; then
    compile "$t" || fail=1
  elif [[ -f "$ROOT/templates/$t/main.tex" ]]; then
    compile "$ROOT/templates/$t/main.tex" "$t" "$DEFAULT_OUT" || fail=1
  else
    echo "meowTeX: no existe la plantilla o archivo '$t'" >&2; fail=1
  fi
done
exit $fail
