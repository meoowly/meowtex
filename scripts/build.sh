#!/usr/bin/env bash
# meowTeX · builds the templates in templates/ with the meowTeX engine.
#
# Usage:
#   scripts/build.sh                 # every template -> build/
#   scripts/build.sh report apa     # only the given templates
#   scripts/build.sh --preview         # also PNG previews in build/previews/
#
# Any argument starting with -- is passed through to scripts/compile.py.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${MEOW_OUT:-$ROOT/build}"
PY="${PYTHON:-python3}"

options=(); templates=()
for a in "$@"; do
  if [[ "$a" == --* ]]; then options+=("$a"); else templates+=("$a"); fi
done
if [[ ${#templates[@]} -eq 0 ]]; then
  for d in "$ROOT"/templates/*/; do templates+=("$(basename "$d")"); done
fi

failures=()
for p in "${templates[@]}"; do
  tex="$ROOT/templates/$p/main.tex"
  if [[ ! -f "$tex" ]]; then
    echo "meowTeX: template '$p' does not exist" >&2; failures+=("$p"); continue
  fi
  "$PY" "$ROOT/scripts/compile.py" "$tex" --output "$OUT" --name "$p" "${options[@]}" \
    || failures+=("$p")
  # Exams: also build the answer key
  if grep -q "meowtex-exam" "$tex"; then
    "$PY" "$ROOT/scripts/compile.py" "$tex" --output "$OUT" --name "$p-solutions" \
      --define solutions "${options[@]}" || failures+=("$p-solutions")
  fi
  echo
done

if [[ ${#failures[@]} -gt 0 ]]; then
  echo "Fallaron: ${failures[*]}" >&2
  exit 1
fi
echo "Todas las plantillas compiladas en $OUT"
