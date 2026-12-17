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

echo "== Factura: importes calculados por LaTeX"
if pdftotext -layout "$OUT/invoice.pdf" - | grep -q "2 045,69" \
   && pdftotext -layout "$OUT/invoice.pdf" - | grep -q "289,49"; then ok "totales, IVA y retención (redondeo comercial)"; else mal "totales de la factura"; fi
FX="$OUT/invoice-en"; mkdir -p "$FX"
sed 's/idioma=es, moneda=EUR/idioma=en, moneda=USD, presupuesto/' "$ROOT/templates/invoice/main.tex" > "$FX/main.tex"
if "$PY" "$C" "$FX/main.tex" --silencioso && pdftotext -layout "$FX/main.pdf" - | grep -q "QUOTE" \
   && pdftotext -layout "$FX/main.pdf" - | grep -q 'US\$ *2,045.69'; then ok "presupuesto en inglés y dólares"; else mal "presupuesto en inglés"; fi

echo "== Marca de agua y páginas apaisadas"
MA="$OUT/marca"; mkdir -p "$MA"
cat > "$MA/main.tex" <<'TEXEOF'
\documentclass{article}
\usepackage[idioma=es, marcadeagua=BORRADOR]{meowtex}
\begin{document}
Primera página.
\begin{apaisada}
Página apaisada.
\end{apaisada}
\marcadeagua{}
Sin marca.
\end{document}
TEXEOF
if "$PY" "$C" "$MA/main.tex" --silencioso \
   && pdfinfo -f 2 -l 2 "$MA/main.pdf" | grep -q "rot: *90" \
   && pdftotext -f 1 -l 1 "$MA/main.pdf" - | tr -d ' \n' | grep -q "BO" \
   && ! pdftotext -f 3 -l 3 "$MA/main.pdf" - | grep -q "BO"; then ok "marcadeagua y apaisada"; else mal "marcadeagua y apaisada"; fi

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

echo "== Revisión de documentos (scripts/review.py)"
RV="$ROOT/scripts/review.py"
codigos="$("$PY" "$RV" "$ROOT/tests/review/problems.tex" --json --mensajes es | "$PY" -c \
  'import json,sys; print(" ".join(sorted({p["codigo"] for p in json.load(sys.stdin)["problemas"]})))')"
faltan=""
for c in porcentaje ampersand subrayado ref_indefinida cita_sin_entrada etiqueta_duplicada \
         clave_duplicada paquete_falta tilde comillas barras_parrafo fuente_antigua dolares_dobles \
         espacio_nota label_antes_caption flotante_sin_caption eqnarray bib_campo paquete_obsoleto \
         entrada_sin_citar palabra_repetida pendiente; do
  [[ " $codigos " == *" $c "* ]] || faltan="$faltan $c"
done
if [[ -z "$faltan" ]]; then ok "detecta los 22 problemas de prueba"; else mal "no detecta:$faltan"; fi
if "$PY" "$RV" "$ROOT/tests/review/problems.tex" --mensajes es >/dev/null; then mal "código de salida con errores"; else ok "sale con 1 si hay errores"; fi
# No false errors on our own templates and galleries
limpias=1
for d in "$ROOT"/templates/*/ "$ROOT"/examples/*/; do
  [[ -f "$d/main.tex" ]] || continue
  if ! "$PY" "$RV" "$d/main.tex" --nivel error >/dev/null; then
    limpias=0; mal "falso error en $(basename "$d")"; "$PY" "$RV" "$d/main.tex" --nivel error | head -5
  fi
done
[[ $limpias -eq 1 ]] && ok "plantillas y ejemplos sin errores"
palabras="$("$PY" "$RV" "$ROOT/templates/report/main.tex" --json | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["estadisticas"]["palabras"])')"
if [[ "$palabras" -gt 100 ]]; then ok "recuento de palabras ($palabras)"; else mal "recuento de palabras ($palabras)"; fi

echo "== Referencias desde DOI (scripts/doi.py, sin red)"
DO="$ROOT/scripts/doi.py"
salida="$("$PY" "$DO" --csl "$ROOT/tests/doi/article.csl.json" --csl "$ROOT/tests/doi/proceedings.crossref.json")"
if [[ "$salida" == *"@article{lecun2015deep,"* && "$salida" == *"pages        = {436--444}"* \
      && "$salida" == *"@inproceedings{he2016deep,"* && "$salida" == *"date      = {2016-06}"* ]]; then
  ok "CSL-JSON y Crossref -> biblatex"; else mal "CSL-JSON y Crossref"; echo "$salida"; fi
salida="$("$PY" "$DO" --csl "$ROOT/tests/doi/article.csl.json" --formato bibtex)"
if [[ "$salida" == *"journal = {Nature}"* && "$salida" == *"month   = may,"* ]]; then ok "formato bibtex"; else mal "formato bibtex"; echo "$salida"; fi
if "$PY" - "$ROOT/scripts" <<'PYEOF'
import sys; sys.path.insert(0, sys.argv[1])
from doi import normalizar_doi, proteger, marcado
assert normalizar_doi("https://doi.org/10.1000/xyz123") == "10.1000/xyz123"
assert normalizar_doi("doi:10.1000/ABC.") == "10.1000/ABC" and normalizar_doi("hola") is None
assert proteger("Sequencing DNA with LaTeX on an iPhone") == "Sequencing {DNA} with {LaTeX} on an {iPhone}"
assert marcado("The <i>E. coli</i> genome & H<sub>2</sub>O") == r"The \textit{E. coli} genome \& H\textsubscript{2}O"
PYEOF
then ok "DOI, acrónimos y marcado de títulos"; else mal "DOI, acrónimos y marcado"; fi
BD="$OUT/doi"; rm -rf "$BD"; mkdir -p "$BD"
"$PY" "$DO" --csl "$ROOT/tests/doi/article.csl.json" --bib "$BD/refs.bib" >/dev/null
"$PY" "$DO" --csl "$ROOT/tests/doi/article.csl.json" --csl "$ROOT/tests/doi/proceedings.crossref.json" \
  --bib "$BD/refs.bib" >/dev/null 2>&1
cat > "$BD/main.tex" <<'TEXEOF'
\documentclass{article}
\usepackage[idioma=es, citas=ieee]{meowtex}
\addbibresource{refs.bib}
\begin{document}
Redes profundas~\cite{lecun2015deep} y residuales~\cite{he2016deep}.
\printbibliography
\end{document}
TEXEOF
if [[ "$(grep -c '^@' "$BD/refs.bib")" -eq 2 ]] && "$PY" "$C" "$BD/main.tex" --silencioso \
   && pdftotext "$BD/main.pdf" - | grep -q "Deep residual learning\|Deep Residual Learning"; then
  ok "--bib sin duplicados y compila con biblatex"; else mal "--bib"; fi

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
