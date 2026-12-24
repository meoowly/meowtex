#!/usr/bin/env bash
# meowTeX · builds the templates in templates/ with the meowTeX engine.
#
# Usage:
#   scripts/build.sh                 # every template -> build/
#   scripts/build.sh report apa     # only the given templates
#   scripts/build.sh --preview         # also PNG previews in build/previews/
#
# Any argument starting with -- is passed through to scripts/compile.py.
# Templates are built in parallel, one per CPU (MEOW_JOBS to change it);
# unchanged templates are not rebuilt (compile.py reuses their PDF).
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SK="$ROOT/skills/meowtex"
OUT="${MEOW_OUT:-$ROOT/build}"
PY="${PYTHON:-python3}"

options=(); templates=()
for a in "$@"; do
  if [[ "$a" == --* ]]; then options+=("$a"); else templates+=("$a"); fi
done
if [[ ${#templates[@]} -eq 0 ]]; then
  for d in "$SK"/templates/*/; do templates+=("$(basename "$d")"); done
fi

JOBS="${MEOW_JOBS:-$(nproc 2>/dev/null || echo 2)}"
LOGS="$(mktemp -d)"; trap 'rm -rf "$LOGS"' EXIT
names=()
build() {  # build NAME COMPILE-ARGS...: in the background, output to $LOGS/NAME
  local name="$1"; shift
  names+=("$name")
  ( "$PY" "$SK/scripts/compile.py" "$@" >"$LOGS/$name.log" 2>&1; echo $? >"$LOGS/$name.rc" ) &
  while (( $(jobs -rp | wc -l) >= JOBS )); do wait -n; done
}

failures=()
for p in "${templates[@]}"; do
  tex="$SK/templates/$p/main.tex"
  if [[ ! -f "$tex" ]]; then
    echo "meowTeX: template '$p' does not exist" >&2; failures+=("$p"); continue
  fi
  build "$p" "$tex" --output "$OUT" --name "$p" "${options[@]}"
  # Exams: also build the answer key
  if grep -q "meowtex-exam" "$tex"; then
    build "$p-solutions" "$tex" --output "$OUT" --name "$p-solutions" --define solutions "${options[@]}"
  fi
done
wait
for n in "${names[@]}"; do
  cat "$LOGS/$n.log"; echo
  [[ "$(cat "$LOGS/$n.rc")" == 0 ]] || failures+=("$n")
done

if [[ ${#failures[@]} -gt 0 ]]; then
  echo "Failed: ${failures[*]}" >&2
  exit 1
fi
echo "All templates built in $OUT"
