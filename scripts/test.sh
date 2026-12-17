#!/usr/bin/env bash
# meowTeX · test suite: templates, multilingual examples and error diagnostics.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${PYTHON:-python3}"
C="$ROOT/scripts/compile.py"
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
if "$PY" "$C" "$ROOT/templates/exam/main.tex" --salida "$OUT" --nombre exam-solutions \
     --definir soluciones --silencioso \
   && pdftotext "$OUT/exam-solutions.pdf" - | grep -q "SOLUCIONES" \
   && ! pdftotext "$OUT/exam.pdf" - | grep -q "SOLUCIONES"; then
  ok "exam-solutions"
else
  mal "exam-solutions"
fi

echo "== Ejemplos por idioma"
for f in "$ROOT"/examples/languages/*.tex; do
  n="$(basename "$f" .tex)"
  if "$PY" "$C" "$f" --salida "$OUT/languages" --silencioso; then ok "$n"; else mal "$n"; fi
done

echo "== Galerías de ejemplos"
for d in "$ROOT"/examples/*/; do
  [[ -f "$d/main.tex" ]] || continue
  n="$(basename "$d")"
  if "$PY" "$C" "$d/main.tex" --salida "$OUT/examples" --nombre "$n" --silencioso; then ok "$n"; else mal "$n"; fi
done

echo "== Diagnóstico de errores"
# file | text expected in the explanation | forced engine (optional)
casos=(
  "unknown-command|Comando desconocido|"
  "math-symbol|fuera de modo matemático|"
  "missing-package|inexistente.sty|"
  "unclosed-brace|Falta una llave de cierre|"
  "unicode-cjk|no sabe imprimir el carácter|pdflatex"
)
for caso in "${casos[@]}"; do
  IFS='|' read -r n esperado motor <<<"$caso"
  extra=(); [[ -n "$motor" ]] && extra=(--motor "$motor")
  salida="$("$PY" "$C" "$ROOT/tests/errors/$n.tex" --json --mensajes es "${extra[@]}" 2>/dev/null)"
  if [[ "$salida" == *"\"ok\": false"* && "$salida" == *"$esperado"* ]]; then ok "$n"; else mal "$n"; echo "$salida" | head -30; fi
done

echo "== Revisión ATS"
for n in cv-ats cv-ats-junior cv-ats-en; do
  if "$PY" "$ROOT/scripts/check_ats.py" "$OUT/$n.pdf" --minimo 90 >/dev/null; then ok "$n >= 90"; else mal "$n >= 90"; fi
done
# A report is not a CV: the checker must flag it.
if "$PY" "$ROOT/scripts/check_ats.py" "$OUT/report.pdf" --minimo 70 >/dev/null; then mal "report < 70"; else ok "report < 70"; fi

echo "== Pasos de matrices (scripts/matrices.py)"
M="$ROOT/scripts/matrices.py"
[[ "$("$PY" "$M" determinante "0 2 3; 4 5 6; 7 8 10")" == *"= -5"* ]] && ok "determinante = -5" || mal "determinante"
[[ "$("$PY" "$M" inversa "1 2; 3 4")" == *'A^{-1} = \matriz{-2 & 1 \\ \frac{3}{2} & -\frac{1}{2}}'* ]] && ok "inversa 2x2" || mal "inversa 2x2"
[[ "$("$PY" "$M" gauss-jordan "2 1 -1 8; -3 -1 2 -11; -2 1 2 -3" --aumentada 1)" == *"0 & 0 & 1 & -1}"* ]] && ok "Gauss-Jordan" || mal "Gauss-Jordan"

echo "== Conversión Markdown/Word -> LaTeX (scripts/convert.py)"
CV="$ROOT/scripts/convert.py"
EJ="$ROOT/examples/conversion"
motores=(interno)
command -v pandoc >/dev/null && motores+=(pandoc)
for m in "${motores[@]}"; do
  for f in sample.md sample.docx; do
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

echo "== Tablas y gráficos desde datos (scripts/table.py, scripts/chart.py)"
DT="$ROOT/examples/charts/data"
GR="$OUT/charts"; mkdir -p "$GR"
# Number parsing: both decimal conventions, currency, percentages, accounting negatives
if "$PY" - "$ROOT/scripts" <<'PYEOF'
import sys; sys.path.insert(0, sys.argv[1])
from data import numero, columna_coma
assert numero("1.234,5") == 1234.5 and numero("1,234.5") == 1234.5
assert numero("12,5 %") == 12.5 and numero("€ 1 200") == 1200 and numero("(3)") == -3
assert numero("1,234") == 1234 and numero("1.234", coma_decimal=True) == 1234
assert columna_coma(["1.240,5", "980,0"]) is True and columna_coma(["410.5"]) is False
assert numero("abc") is None
PYEOF
then ok "números 1.234,5 / 1,234.5"; else mal "números"; fi
salida="$("$PY" "$ROOT/scripts/table.py" "$DT/sales.csv" --total)"
if [[ "$salida" == *"S[table-format=4.1]"* && "$salida" == *"4198.3"* && "$salida" == *"Islas \& Ceuta"* ]]; then
  ok "tabla CSV con coma decimal y total"; else mal "tabla CSV"; echo "$salida"; fi
casos=(
  "table|sales.csv|--total --leyenda Ventas"
  "table|products.xlsx|--decimales 2"
  "table|measurements.json|--larga"
  "chart|sales.csv|--tipo barras --etiquetas"
  "chart|sales.csv|--tipo apiladas"
  "chart|sales.csv|--tipo barras-h --y T4"
  "chart|trend.csv|--tipo lineas"
  "chart|trend.csv|--tipo area"
  "chart|share.csv|--tipo tarta"
  "chart|measurements.json|--tipo dispersion"
  "chart|products.xlsx|--hoja Visitas --tipo lineas"
)
i=0
for caso in "${casos[@]}"; do
  IFS='|' read -r script datos opciones <<<"$caso"
  i=$((i+1)); f="$GR/$script-$i.tex"
  # shellcheck disable=SC2086
  if "$PY" "$ROOT/scripts/$script.py" "$DT/$datos" $opciones --documento -o "$f" \
     && "$PY" "$C" "$f" --silencioso; then ok "$script $datos $opciones"; else mal "$script $datos $opciones"; fi
done
if ! "$PY" "$ROOT/scripts/chart.py" "$DT/share.csv" --tipo dispersion >/dev/null 2>&1; then
  ok "dispersión sin x numérica -> error claro"; else mal "dispersión sin x numérica"; fi

echo "== Skill: las guías citadas en SKILL.md existen"
faltan=""
for g in $(grep -o "guides/[a-z0-9-]*\.md" "$ROOT/SKILL.md" | sort -u); do
  [[ -f "$ROOT/$g" ]] || faltan="$faltan $g"
done
if [[ -z "$faltan" ]]; then ok "guías"; else mal "faltan:$faltan"; fi

echo "== Detección automática de motor"
salida="$("$PY" "$C" "$ROOT/tests/errors/unicode-cjk.tex" --json 2>/dev/null)"
if [[ "$salida" == *"\"motor\": \"xelatex\""* ]]; then ok "CJK -> xelatex"; else mal "CJK -> xelatex"; fi

rm -rf "$ROOT"/tests/errors/.meowtex-aux "$ROOT"/tests/errors/*.pdf
echo
if [[ $fallos -eq 0 ]]; then echo "Todo correcto."; else echo "$fallos pruebas fallaron."; exit 1; fi
