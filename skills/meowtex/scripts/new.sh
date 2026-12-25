#!/usr/bin/env bash
# meowTeX · creates a new document from a template.
#
# Usage:    scripts/new.sh <template> <target-folder> [--defaults]
# Example:  scripts/new.sh report ~/documents/q4-report
#
# The copy follows your preferences (scripts/preferences.py): language,
# font, palette, paper and citation style. --defaults keeps the template
# exactly as it is.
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
  "$PY" "$ROOT/scripts/preferences.py" apply "$target/main.tex"
fi

echo "meowTeX: document created in $target"
echo "Compile it with:  python3 $ROOT/scripts/compile.py $target/main.tex"
