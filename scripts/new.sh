#!/usr/bin/env bash
# meowTeX · creates a new document from a template.
#
# Usage:    scripts/new.sh <template> <target-folder> [--defaults]
# Example:  scripts/new.sh report ~/documents/q4-report
#
# The copy follows your preferences (scripts/preferences.py): language,
# font, palette, paper and citation style. When the template has a version
# in your language (main.en.tex...), that one is used. --defaults keeps the
# template exactly as it is.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${PYTHON:-python3}"
template="${1:-}"; target="${2:-}"; mode="${3:-}"

if [[ -z "$template" || -z "$target" ]]; then
  echo "Usage: $0 <template> <target-folder> [--defaults]"
  echo "Available templates:"
  for d in "$ROOT"/templates/*/; do echo "  - $(basename "$d")"; done
  exit 1
fi
if [[ ! -d "$ROOT/templates/$template" ]]; then
  echo "meowTeX: template '$template' does not exist." >&2; exit 1
fi
if [[ -e "$target" ]]; then
  echo "meowTeX: '$target' already exists; choose another folder." >&2; exit 1
fi

mkdir -p "$target"
cp -R "$ROOT/templates/$template/." "$target/"
rm -rf "$target/.meowtex-aux"

if [[ "$mode" != "--defaults" ]]; then
  # Version of the template in the preferred language, if there is one
  language="$("$PY" -c 'import sys; sys.path.insert(0, sys.argv[1]); import preferences as p; print(p.get("language", start=__import__("pathlib").Path(sys.argv[2])))' "$ROOT/scripts" "$target")"
  if [[ -f "$target/main.$language.tex" ]]; then
    mv "$target/main.$language.tex" "$target/main.tex"
  fi
  rm -f "$target"/main.??.tex "$target"/main.??-??.tex
  "$PY" "$ROOT/scripts/preferences.py" apply "$target/main.tex"
else
  rm -f "$target"/main.??.tex "$target"/main.??-??.tex
fi

echo "meowTeX: document created in $target"
echo "Compile it with:  python3 $ROOT/scripts/compile.py $target/main.tex"
