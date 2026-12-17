#!/usr/bin/env bash
# meowTeX · test suite: templates, multilingual examples and error diagnostics.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${PYTHON:-python3}"
C="$ROOT/scripts/compilar.py"
OUT="${MEOW_OUT:-$ROOT/build}"
fallos=0
ok()   { echo "  ✓ $1"; }
mal()  { echo "  ✗ $1"; fallos=$((fallos+1)); }

echo "== Plantillas"
for d in "$ROOT"/templates/*/; do
  n="$(basename "$d")"
  if "$PY" "$C" "$d/main.tex" --salida "$OUT" --nombre "$n" --silencioso; then ok "$n"; else mal "$n"; fi
done

echo "== Solucionario del examen (--definir soluciones)"
if "$PY" "$C" "$ROOT/templates/examen/main.tex" --salida "$OUT" --nombre examen-soluciones \
     --definir soluciones --silencioso \
   && pdftotext "$OUT/examen-soluciones.pdf" - | grep -q "SOLUCIONES" \
   && ! pdftotext "$OUT/examen.pdf" - | grep -q "SOLUCIONES"; then
  ok "examen-soluciones"
else
  mal "examen-soluciones"
fi

echo "== Ejemplos por idioma"
for f in "$ROOT"/ejemplos/idiomas/*.tex; do
  n="$(basename "$f" .tex)"
  if "$PY" "$C" "$f" --salida "$OUT/idiomas" --silencioso; then ok "$n"; else mal "$n"; fi
done

echo "== Galerías de ejemplos"
for d in "$ROOT"/ejemplos/*/; do
  [[ -f "$d/main.tex" ]] || continue
  n="$(basename "$d")"
  if "$PY" "$C" "$d/main.tex" --salida "$OUT/ejemplos" --nombre "$n" --silencioso; then ok "$n"; else mal "$n"; fi
done

echo "== Diagnóstico de errores"
# file | text expected in the explanation | forced engine (optional)
casos=(
  "comando-desconocido|Comando desconocido|"
  "simbolo-matematico|fuera de modo matemático|"
  "paquete-inexistente|inexistente.sty|"
  "llave-sin-cerrar|Falta una llave de cierre|"
  "unicode-cjk|no sabe imprimir el carácter|pdflatex"
)
for caso in "${casos[@]}"; do
  IFS='|' read -r n esperado motor <<<"$caso"
  extra=(); [[ -n "$motor" ]] && extra=(--motor "$motor")
  salida="$("$PY" "$C" "$ROOT/pruebas/errores/$n.tex" --json --mensajes es "${extra[@]}" 2>/dev/null)"
  if [[ "$salida" == *"\"ok\": false"* && "$salida" == *"$esperado"* ]]; then ok "$n"; else mal "$n"; echo "$salida" | head -30; fi
done

echo "== Revisión ATS"
for n in cv-ats cv-ats-junior cv-ats-en; do
  if "$PY" "$ROOT/scripts/revisar_ats.py" "$OUT/$n.pdf" --minimo 90 >/dev/null; then ok "$n >= 90"; else mal "$n >= 90"; fi
done
# A report is not a CV: the checker must flag it.
if "$PY" "$ROOT/scripts/revisar_ats.py" "$OUT/informe.pdf" --minimo 70 >/dev/null; then mal "informe < 70"; else ok "informe < 70"; fi

echo "== Pasos de matrices (scripts/matrices.py)"
M="$ROOT/scripts/matrices.py"
[[ "$("$PY" "$M" determinante "0 2 3; 4 5 6; 7 8 10")" == *"= -5"* ]] && ok "determinante = -5" || mal "determinante"
[[ "$("$PY" "$M" inversa "1 2; 3 4")" == *'A^{-1} = \matriz{-2 & 1 \\ \frac{3}{2} & -\frac{1}{2}}'* ]] && ok "inversa 2x2" || mal "inversa 2x2"
[[ "$("$PY" "$M" gauss-jordan "2 1 -1 8; -3 -1 2 -11; -2 1 2 -3" --aumentada 1)" == *"0 & 0 & 1 & -1}"* ]] && ok "Gauss-Jordan" || mal "Gauss-Jordan"

echo "== Conversión Markdown/Word -> LaTeX (scripts/convertir.py)"
CV="$ROOT/scripts/convertir.py"
EJ="$ROOT/ejemplos/conversion"
motores=(interno)
command -v pandoc >/dev/null && motores+=(pandoc)
for m in "${motores[@]}"; do
  for f in ejemplo.md ejemplo.docx; do
    dest="$OUT/conversion/$m"
    mkdir -p "$dest"; cp "$EJ/logo.png" "$dest/"
    if "$PY" "$CV" "$EJ/$f" -o "$dest/${f/./-}.tex" --motor "$m" --json >/dev/null \
       && "$PY" "$C" "$dest/${f/./-}.tex" --silencioso \
       && grep -q "begin{codigo}\|tabular\|longtable" "$dest/${f/./-}.tex"; then
      ok "$f ($m)"
    else
      mal "$f ($m)"
    fi
  done
done

echo "== Skill: las guías citadas en SKILL.md existen"
faltan=""
for g in $(grep -o "guias/[a-z0-9-]*\.md" "$ROOT/SKILL.md" | sort -u); do
  [[ -f "$ROOT/$g" ]] || faltan="$faltan $g"
done
if [[ -z "$faltan" ]]; then ok "guías"; else mal "faltan:$faltan"; fi

echo "== Detección automática de motor"
salida="$("$PY" "$C" "$ROOT/pruebas/errores/unicode-cjk.tex" --json 2>/dev/null)"
if [[ "$salida" == *"\"motor\": \"xelatex\""* ]]; then ok "CJK -> xelatex"; else mal "CJK -> xelatex"; fi

rm -rf "$ROOT"/pruebas/errores/.meowtex-aux "$ROOT"/pruebas/errores/*.pdf
echo
if [[ $fallos -eq 0 ]]; then echo "Todo correcto."; else echo "$fallos pruebas fallaron."; exit 1; fi
