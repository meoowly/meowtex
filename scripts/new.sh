#!/usr/bin/env bash
# meowTeX · creates a new document from a template.
#
# Usage:    scripts/new.sh <template> <target-folder>
# Example:  scripts/new.sh report ~/documents/q4-report
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
template="${1:-}"; target="${2:-}"

if [[ -z "$template" || -z "$target" ]]; then
  echo "Uso: $0 <plantilla> <carpeta-destino>"
  echo "Plantillas disponibles:"
  for d in "$ROOT"/templates/*/; do echo "  - $(basename "$d")"; done
  exit 1
fi
if [[ ! -d "$ROOT/templates/$template" ]]; then
  echo "meowTeX: la plantilla '$template' no existe." >&2; exit 1
fi
if [[ -e "$target" ]]; then
  echo "meowTeX: '$target' ya existe; elige otra carpeta." >&2; exit 1
fi

mkdir -p "$target"
cp -R "$ROOT/templates/$template/." "$target/"
rm -rf "$target/.meowtex-aux"
echo "meowTeX: documento creado en $target"
echo "Compílalo con:  python3 $ROOT/scripts/compile.py $target/main.tex"
