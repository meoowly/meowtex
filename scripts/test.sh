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

echo "== Documentos dinámicos: campos y condicionales (meowtex-dynamic)"
DY="$OUT/dynamic"; mkdir -p "$DY"
if "$PY" "$C" "$ROOT/tests/dynamic/fields.tex" --salida "$DY" --silencioso; then
  t="$(pdftotext "$DY/fields.pdf" - | tr '\n' ' ')"
  bien=1
  for x in "Sra. Ana García" "[IGUAL]" "[NOHAY]" "[VACIO-VACIO]" "[PROF]" "[NOAL]" "[VAR-NOEXTRA]" "Texto: Ana García"; do
    [[ "$t" == *"$x"* ]] || { bien=0; echo "    falta: $x"; }
  done
  for x in "[NOPROF]" "[NEG]" "[EXTRA]" "[VAR-EXTRA]" "[PROF2]"; do
    [[ "$t" != *"$x"* ]] || { bien=0; echo "    sobra: $x"; }
  done
  if [[ $bien -eq 1 ]]; then ok "campos, comparaciones e interruptores"; else mal "campos e interruptores"; fi
else mal "fields.tex no compila"; fi
if "$PY" "$C" "$ROOT/tests/dynamic/fields.tex" --salida "$DY" --nombre fields-extra --definir extra --silencioso \
   && pdftotext "$DY/fields-extra.pdf" - | grep -q "VAR-EXTRA" \
   && pdftotext "$DY/fields-extra.pdf" - | grep -q "Párrafo dos"; then
  ok "--definir activa variantes"; else mal "--definir extra"; fi
if ! "$PY" "$C" "$ROOT/tests/dynamic/strict.tex" --salida "$DY" --silencioso >/dev/null 2>&1; then
  ok "estricto: un campo vacío detiene la compilación"; else mal "estricto"; fi

echo "== Combinación de correspondencia (scripts/merge.py)"
M="$ROOT/scripts/merge.py"; CE="$ROOT/templates/certificate"
rm -rf "$DY/merge"
if "$PY" "$M" "$CE/main.tex" "$CE/participants.csv" -o "$DY/merge" --nombre "cert-{codigo}" >/dev/null \
   && [[ "$(ls "$DY"/merge/cert-*.pdf | wc -l)" -eq 4 ]] \
   && pdftotext "$DY/merge/cert-AD-2026-004.pdf" - | grep -q "Joan Puig i Serra" \
   && pdftotext "$DY/merge/cert-AD-2026-002.pdf" - | grep -q "campus virtual" \
   && ! pdftotext "$DY/merge/cert-AD-2026-003.pdf" - | grep -q "calificación"; then
  ok "un PDF por fila, con nombres y texto condicional"; else mal "merge por filas"; fi
if "$PY" "$M" "$CE/main.tex" "$CE/participants.csv" -o "$DY/merge" --unir --filas 2-3 --nombre todos >/dev/null \
   && [[ "$(pdfinfo "$DY/merge/todos.pdf" | awk '/^Pages/{print $2}')" -eq 2 ]] \
   && pdftotext "$DY/merge/todos.pdf" - | grep -q "María José Ruiz Ortega"; then
  ok "--unir y --filas"; else mal "merge --unir"; fi
[[ ! -e "$CE/main-merge.tex" ]] && ok "sin archivos temporales en la plantilla" || mal "main-merge.tex se quedó"
if ! "$PY" "$M" "$CE/main.tex" "$CE/participants.csv" -o "$DY/merge" --nombre "x-{noexiste}" >/dev/null 2>&1; then
  ok "columna inexistente en --nombre"; else mal "--nombre con columna inexistente"; fi

echo "== Formularios PDF (meowtex-forms)"
campos() {  # count AcroForm field types in a PDF, also inside compressed object streams
  "$PY" - "$1" <<'PYEOF'
import re, sys, zlib
d = open(sys.argv[1], "rb").read()
partes = [d]
for m in re.finditer(rb"stream\r?\n", d):
    try:
        partes.append(zlib.decompress(d[m.end():d.find(b"endstream", m.end())]))
    except zlib.error:
        pass
t = b"".join(partes)
print(int(b"/AcroForm" in t), *(len(re.findall(k, t)) for k in (rb"/FT/Tx", rb"/FT/Btn", rb"/FT/Ch")))
PYEOF
}
if [[ "$(campos "$OUT/form.pdf")" == "1 9 7 1" ]]; then ok "campos de texto, casillas, opciones y desplegable"
else mal "campos del formulario: $(campos "$OUT/form.pdf")"; fi
if "$PY" "$C" "$ROOT/templates/form/main.tex" --salida "$OUT" --nombre form-paper --definir imprimir --silencioso \
   && [[ "$(campos "$OUT/form-paper.pdf")" == "0 0 0 0" ]]; then ok "versión para imprimir sin campos"
else mal "form-paper"; fi

echo "== PDF de diferencias (scripts/diff.py)"
if command -v latexdiff >/dev/null; then
  if "$PY" "$ROOT/scripts/diff.py" "$ROOT/tests/diff/v1.tex" "$ROOT/tests/diff/v2.tex" \
       -o "$DY/diff.pdf" --json > "$DY/diff.json" \
     && grep -q '"anadidos": [1-9]' "$DY/diff.json" && grep -q '"borrados": [1-9]' "$DY/diff.json" \
     && [[ ! -e "$ROOT/tests/diff/v2-diff.tex" ]]; then ok "cambios marcados"; else mal "diff.py"; fi
else
  echo "  - latexdiff no está instalado; se omite"
fi

echo "== PDF/A y PDF etiquetado (compile.py --pdfa --etiquetado)"
PA="$OUT/pdf"; mkdir -p "$PA"
xmp() { qpdf --qdf --object-streams=disable "$1" - 2>/dev/null | grep -a -c "pdfaid:part>2<\|pdfaid:part=.2." ; }
if command -v qpdf >/dev/null; then
  if "$PY" "$C" "$ROOT/templates/report/main.tex" --salida "$PA" --nombre report-pdfa --pdfa --json > "$PA/pdfa.json" \
     && grep -q '"pdfa": "2b"' "$PA/pdfa.json" && grep -q '"avisos": \[\]' "$PA/pdfa.json" \
     && [[ "$(xmp "$PA/report-pdfa.pdf")" -ge 1 ]]; then ok "PDF/A-2b desde LaTeX"; else mal "--pdfa"; fi
else echo "  - qpdf no está instalado; se omite la comprobación de PDF/A"; fi
if "$PY" "$C" "$ROOT/templates/cv/main.tex" --salida "$PA" --nombre cv-tagged --etiquetado --silencioso \
   && pdfinfo "$PA/cv-tagged.pdf" | grep -q "^Tagged: *yes"; then ok "PDF etiquetado"; else mal "--etiquetado"; fi
salida="$("$PY" "$C" "$ROOT/templates/exam/main.tex" --salida "$PA" --nombre exam-tagged --etiquetado 2>&1)"
if [[ "$salida" == *"--etiquetado"*"tcolorbox"* ]] || pdfinfo "$PA/exam-tagged.pdf" 2>/dev/null | grep -q "^Tagged: *yes"; then
  ok "etiquetado no compatible: explicado"; else mal "error de etiquetado sin explicar"; fi

echo "== Operaciones con PDF (scripts/pdf.py)"
PD="$ROOT/scripts/pdf.py"
paginas() { pdfinfo "$1" 2>/dev/null | awk '/^Pages/{print $2}'; }
if command -v qpdf >/dev/null && command -v gs >/dev/null; then
  "$PY" "$PD" unir "$OUT/report.pdf" "$OUT/cv.pdf" "$OUT/letter.pdf" -o "$PA/unido.pdf" >/dev/null \
    && [[ "$(paginas "$PA/unido.pdf")" -eq $(( $(paginas "$OUT/report.pdf") + 2 )) ]] && ok "unir" || mal "unir"
  "$PY" "$PD" extraer "$PA/unido.pdf" 1-2,z -o "$PA/extracto.pdf" >/dev/null \
    && [[ "$(paginas "$PA/extracto.pdf")" -eq 3 ]] && ok "extraer 1-2,z" || mal "extraer"
  rm -rf "$PA/partes"
  "$PY" "$PD" dividir "$PA/extracto.pdf" -o "$PA/partes" >/dev/null \
    && [[ "$(ls "$PA"/partes/*.pdf | wc -l)" -eq 3 ]] && ok "dividir" || mal "dividir"
  "$PY" "$PD" rotar "$PA/extracto.pdf" 90 --paginas 2 -o "$PA/girado.pdf" >/dev/null \
    && pdfinfo -f 2 -l 2 "$PA/girado.pdf" | grep -q "rot: *90" && ok "rotar" || mal "rotar"
  if "$PY" "$PD" comprimir "$OUT/thesis.pdf" -o "$PA/comprimido.pdf" --json > "$PA/c.json" \
     && [[ "$(stat -c %s "$PA/comprimido.pdf")" -le "$(stat -c %s "$OUT/thesis.pdf")" ]] \
     && pdftotext "$PA/comprimido.pdf" - | grep -q "Introducción"; then ok "comprimir (sin perder el texto)"; else mal "comprimir"; fi
  "$PY" "$PD" proteger "$OUT/invoice.pdf" --clave prueba123 --sin-copiar -o "$PA/protegido.pdf" >/dev/null
  if qpdf --requires-password "$PA/protegido.pdf"; then ok "proteger"; else mal "proteger"; fi
  if ! "$PY" "$PD" desproteger "$PA/protegido.pdf" --clave otra -o "$PA/x.pdf" >/dev/null 2>&1 \
     && MEOW_PDF_CLAVE=prueba123 "$PY" "$PD" desproteger "$PA/protegido.pdf" -o "$PA/abierto.pdf" >/dev/null \
     && pdftotext "$PA/abierto.pdf" - | grep -q "2 045,69"; then ok "desproteger (clave mala rechazada)"; else mal "desproteger"; fi
  if ! "$PY" "$PD" comprimir "$PA/protegido.pdf" -o "$PA/x.pdf" >/dev/null 2>&1; then ok "rechaza PDF con contraseña"; else mal "PDF con contraseña aceptado"; fi
  # pdftotext skips diagonal text, so the check uses a horizontal stamp.
  "$PY" "$PD" sellar "$OUT/report.pdf" --texto "BORRADOR" --angulo 0 -o "$PA/sellado.pdf" >/dev/null \
    && pdftotext -f 2 -l 2 "$PA/sellado.pdf" - | grep -q "BORRADOR" && ok "sellar" || mal "sellar"
  "$PY" "$PD" pdfa "$OUT/letter.pdf" -o "$PA/carta-pdfa.pdf" >/dev/null \
    && [[ "$(xmp "$PA/carta-pdfa.pdf")" -ge 1 ]] && ok "convertir a PDF/A-2b" || mal "pdfa"
else
  echo "  - qpdf o Ghostscript no están instalados; se omite"
fi

echo "== Escaneos y manuscritos a LaTeX (scripts/transcribe.py)"
TR="$ROOT/scripts/transcribe.py"; TD="$OUT/transcribe"; rm -rf "$TD"; mkdir -p "$TD"
pdftoppm -r 80 -f 1 -l 1 -png -singlefile "$OUT/homework.pdf" "$TD/foto"
if "$PY" "$TR" preparar "$TD/foto.png" --perfil apuntes -o "$TD/foto" --json > "$TD/f.json" \
   && grep -q '"lotes": 1' "$TD/f.json" && grep -q '"con_texto": 0' "$TD/f.json" \
   && [[ -f "$TD/foto/pages/p001.png" && -f "$TD/foto/main.tex" ]]; then ok "preparar desde una foto"; else mal "preparar foto"; fi
np="$(pdfinfo "$OUT/report.pdf" | awk '/^Pages/{print $2}')"
if "$PY" "$TR" preparar "$OUT/report.pdf" --perfil empresa --lote 2 --mitades -o "$TD/rep" --json > "$TD/r.json" \
   && grep -q "\"lotes\": $(( (np + 1) / 2 ))" "$TD/r.json" && grep -q "\"con_texto\": $np" "$TD/r.json" \
   && [[ -f "$TD/rep/pages/p001a.png" && -f "$TD/rep/pages/p001b.png" && -f "$TD/rep/pages/p001.txt" ]]; then
  ok "preparar desde un PDF: lotes, mitades y texto digital"; else mal "preparar PDF"; fi
# Simulate the transcription of the first batch
cat > "$TD/rep/parts/batch-01.tex" <<'TEXEOF'
\paginaoriginal{1}
\section{Resumen}
El servicio atendió \num{12400} consultas en \dudoso{2025}, con un tiempo
medio de respuesta de \ilegible[4] horas.\notatranscripcion{Nota al margen.}
TEXEOF
"$PY" "$TR" estado "$TD/rep" --json > "$TD/e.json"
if grep -q '"hechos": \[' "$TD/e.json" && grep -q '"batch-01"' "$TD/e.json" \
   && grep -q '"dudosos": 1' "$TD/e.json" && grep -q '"ilegibles": 1' "$TD/e.json" \
   && grep -q '"lote": "batch-02"' "$TD/e.json"; then ok "estado: hechos, pendientes y marcas"; else mal "estado"; fi
if "$PY" "$C" "$TD/rep/main.tex" --silencioso \
   && pdftotext "$TD/rep/main.pdf" - | grep -q "Revisión pendiente: 1 lecturas dudosas" \
   && "$PY" "$C" "$TD/rep/main.tex" --definir limpio --nombre final --silencioso \
   && ! pdftotext "$TD/rep/final.pdf" - | grep -q "Revisión pendiente\|Nota al margen"; then
  ok "versión de trabajo con resumen y versión limpia"; else mal "compilar la transcripción"; fi
if "$PY" "$ROOT/scripts/review.py" "$TD/rep/main.tex" --json | grep -q '"marca_transcripcion"'; then
  ok "review.py avisa de las marcas sin resolver"; else mal "review.py marcas"; fi

echo "== Diagramas Mermaid, Graphviz y PlantUML (scripts/diagram.py)"
DG="$ROOT/scripts/diagram.py"; DX="$ROOT/examples/external-diagrams"; DD="$OUT/diagrams"; rm -rf "$DD"; mkdir -p "$DD"
if command -v dot >/dev/null; then
  "$PY" "$DG" "$DX/modules.dot" -o "$DD/modules.pdf" >/dev/null \
    && pdffonts "$DD/modules.pdf" | grep -q "LMRoman" && pdftotext "$DD/modules.pdf" - | grep -q "API REST" \
    && ok "Graphviz en Latin Modern" || mal "Graphviz"
else echo "  - graphviz no está instalado; se omite"; fi
if command -v plantuml >/dev/null && command -v rsvg-convert >/dev/null; then
  "$PY" "$DG" "$DX/classes.puml" -o "$DD/classes.pdf" >/dev/null \
    && pdftotext "$DD/classes.pdf" - | grep -q "Factura" && ok "PlantUML" || mal "PlantUML"
else echo "  - plantuml o rsvg-convert no están instalados; se omite"; fi
if command -v mmdc >/dev/null; then
  "$PY" "$DG" "$DX/flow.mmd" -o "$DD/flow.pdf" >/dev/null \
    && pdftotext "$DD/flow.pdf" - | grep -q "Completa" && ok "Mermaid" || mal "Mermaid"
else echo "  - mermaid-cli (mmdc) no está instalado; se omite"; fi
if ! "$PY" "$DG" "$ROOT/README.md" >/dev/null 2>&1; then ok "extensión desconocida rechazada"; else mal "extensión desconocida"; fi
# \diagramaexterno: compile.py builds missing PDFs, skips up-to-date ones,
# and a missing tool or file is a warning with a placeholder, not a failure.
mkdir -p "$DD/doc"; cp "$DX/modules.dot" "$DD/doc/"
cat > "$DD/doc/main.tex" <<'TEXEOF'
\documentclass{article}
\usepackage[idioma=es, color=verde]{meowtex}
\usepackage{meowtex-diagrams}
\begin{document}
\diagramaexterno{modules.dot}

\diagramaexterno{noexiste.mmd}
\end{document}
TEXEOF
if command -v dot >/dev/null; then
  "$PY" "$C" "$DD/doc/main.tex" --json > "$DD/1.json"; "$PY" "$C" "$DD/doc/main.tex" --json > "$DD/2.json"
  if grep -q '"ok": true' "$DD/1.json" && grep -q 'modules.pdf' "$DD/1.json" \
     && grep -q '"tipo": "diagrama"' "$DD/1.json" && grep -q '"diagramas": \[\]' "$DD/2.json" \
     && pdftotext "$DD/doc/main.pdf" - | grep -q "noexiste.mmd"; then
    ok "\\diagramaexterno: genera, reutiliza y avisa"; else mal "\\diagramaexterno"; fi
fi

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
