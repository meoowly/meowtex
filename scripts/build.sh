#!/usr/bin/env bash
# meowTeX · builds the templates in templates/ with the meowTeX engine.
#
# Usage:
#   scripts/build.sh                 # every template -> build/
#   scripts/build.sh informe apa     # only the given templates
#   scripts/build.sh --vista         # also PNG previews in build/vistas/
#
# Any argument starting with -- is passed through to scripts/compilar.py.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${MEOW_OUT:-$ROOT/build}"
PY="${PYTHON:-python3}"

opciones=(); plantillas=()
for a in "$@"; do
  if [[ "$a" == --* ]]; then opciones+=("$a"); else plantillas+=("$a"); fi
done
if [[ ${#plantillas[@]} -eq 0 ]]; then
  for d in "$ROOT"/templates/*/; do plantillas+=("$(basename "$d")"); done
fi

fallos=()
for p in "${plantillas[@]}"; do
  tex="$ROOT/templates/$p/main.tex"
  if [[ ! -f "$tex" ]]; then
    echo "meowTeX: no existe la plantilla '$p'" >&2; fallos+=("$p"); continue
  fi
  "$PY" "$ROOT/scripts/compilar.py" "$tex" --salida "$OUT" --nombre "$p" "${opciones[@]}" \
    || fallos+=("$p")
  # Exams: also build the answer key
  if grep -q "meowtex-examen" "$tex"; then
    "$PY" "$ROOT/scripts/compilar.py" "$tex" --salida "$OUT" --nombre "$p-soluciones" \
      --definir soluciones "${opciones[@]}" || fallos+=("$p-soluciones")
  fi
  echo
done

if [[ ${#fallos[@]} -gt 0 ]]; then
  echo "Fallaron: ${fallos[*]}" >&2
  exit 1
fi
echo "Todas las plantillas compiladas en $OUT"
