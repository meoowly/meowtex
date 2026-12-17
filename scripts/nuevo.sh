#!/usr/bin/env bash
# meowTeX · crea un documento nuevo a partir de una plantilla.
#
# Uso:  scripts/nuevo.sh <plantilla> <carpeta-destino>
# Ej.:  scripts/nuevo.sh informe ~/documentos/informe-q4
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
plantilla="${1:-}"; destino="${2:-}"

if [[ -z "$plantilla" || -z "$destino" ]]; then
  echo "Uso: $0 <plantilla> <carpeta-destino>"
  echo "Plantillas disponibles:"
  for d in "$ROOT"/templates/*/; do echo "  - $(basename "$d")"; done
  exit 1
fi
if [[ ! -d "$ROOT/templates/$plantilla" ]]; then
  echo "meowTeX: la plantilla '$plantilla' no existe." >&2; exit 1
fi
if [[ -e "$destino" ]]; then
  echo "meowTeX: '$destino' ya existe; elige otra carpeta." >&2; exit 1
fi

mkdir -p "$destino"
cp -R "$ROOT/templates/$plantilla/." "$destino/"
rm -rf "$destino/.meowtex-aux"
echo "meowTeX: documento creado en $destino"
echo "Compílalo con:  python3 $ROOT/scripts/compilar.py $destino/main.tex"
