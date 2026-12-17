#!/usr/bin/env bash
# meowTeX · compila las plantillas de templates/ con el motor de meowTeX.
#
# Uso:
#   scripts/build.sh                 # todas las plantillas -> build/
#   scripts/build.sh informe apa     # solo las indicadas
#   scripts/build.sh --vista         # ademas, vistas previas PNG en build/vistas/
#
# Cualquier opcion que empiece por -- se pasa a scripts/compilar.py.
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
  echo
done

if [[ ${#fallos[@]} -gt 0 ]]; then
  echo "Fallaron: ${fallos[*]}" >&2
  exit 1
fi
echo "Todas las plantillas compiladas en $OUT"
