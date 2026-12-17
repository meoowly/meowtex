#!/usr/bin/env bash
# meowTeX · test suite: templates, multilingual examples and error diagnostics.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${PYTHON:-python3}"
C="$ROOT/scripts/compile.py"
OUT="${MEOW_OUT:-$ROOT/build}"
failures=0
# Tests never read the user's saved preferences
PREFS_DIR="$(mktemp -d)"; export MEOWTEX_PREFERENCES="$PREFS_DIR/preferences.json"
ok()   { echo "  ✓ $1"; }
fail() { echo "  ✗ $1"; failures=$((failures+1)); }

echo "== Templates"
for d in "$ROOT"/templates/*/; do
  n="$(basename "$d")"
  if "$PY" "$C" "$d/main.tex" --output "$OUT" --name "$n" --quiet; then ok "$n"; else fail "$n"; fi
done

echo "== Exam answer key (--define solutions)"
if "$PY" "$C" "$ROOT/templates/exam/main.tex" --output "$OUT" --name exam-solutions \
     --define solutions --quiet \
   && pdftotext "$OUT/exam-solutions.pdf" - | grep -q "SOLUCIONES" \
   && ! pdftotext "$OUT/exam.pdf" - | grep -q "SOLUCIONES"; then
  ok "exam-solutions"
else
  fail "exam-solutions"
fi

echo "== Invoice: amounts computed by LaTeX"
if pdftotext -layout "$OUT/invoice.pdf" - | grep -q "2 045,69" \
   && pdftotext -layout "$OUT/invoice.pdf" - | grep -q "289,49"; then ok "totals, VAT and withholding (commercial rounding)"; else fail "invoice totals"; fi
FX="$OUT/invoice-en"; mkdir -p "$FX"
sed 's/language=es, currency=EUR/language=en, currency=USD, quote/' "$ROOT/templates/invoice/main.tex" > "$FX/main.tex"
if "$PY" "$C" "$FX/main.tex" --quiet && pdftotext -layout "$FX/main.pdf" - | grep -q "QUOTE" \
   && pdftotext -layout "$FX/main.pdf" - | grep -q 'US\$ *2,045.69'; then ok "quote in English and dollars"; else fail "quote in English"; fi

echo "== Watermark and landscape pages"
MA="$OUT/marca"; mkdir -p "$MA"
cat > "$MA/main.tex" <<'TEXEOF'
\documentclass{article}
\usepackage[language=es, watermark=BORRADOR]{meowtex}
\begin{document}
Primera página.
\begin{landscapepage}
Página apaisada.
\end{landscapepage}
\watermark{}
Sin marca.
\end{document}
TEXEOF
if "$PY" "$C" "$MA/main.tex" --quiet \
   && pdfinfo -f 2 -l 2 "$MA/main.pdf" | grep -q "rot: *90" \
   && pdftotext -f 1 -l 1 "$MA/main.pdf" - | tr -d ' \n' | grep -q "BO" \
   && ! pdftotext -f 3 -l 3 "$MA/main.pdf" - | grep -q "BO"; then ok "watermark and landscapepage"; else fail "watermark and landscapepage"; fi

echo "== Examples by language"
for f in "$ROOT"/examples/languages/*.tex; do
  n="$(basename "$f" .tex)"
  if "$PY" "$C" "$f" --output "$OUT/languages" --quiet; then ok "$n"; else fail "$n"; fi
done

echo "== Example galleries"
for f in "$ROOT"/examples/*/main.tex "$ROOT"/examples/*/main.*.tex "$ROOT"/templates/*/main.*.tex; do
  [[ -f "$f" ]] || continue
  d="$(dirname "$f")"; n="$(basename "$d")"; v="$(basename "$f" .tex)"; v="${v#main}"; n="$n${v/./-}"
  kind="examples"; [[ "$d" == "$ROOT/templates/"* ]] && kind="."
  if "$PY" "$C" "$f" --output "$OUT/$kind" --name "$n" --quiet; then ok "$n"; else fail "$n"; fi
done

echo "== Error diagnostics"
# file | text expected in the explanation | forced engine (optional)
cases=(
  "unknown-command|Comando desconocido|"
  "math-symbol|fuera de modo matemático|"
  "missing-package|inexistente.sty|"
  "unclosed-brace|Falta una llave de cierre|"
  "unicode-cjk|no sabe imprimir el carácter|pdflatex"
)
for case_ in "${cases[@]}"; do
  IFS='|' read -r n expected engine <<<"$case_"
  extra=(); [[ -n "$engine" ]] && extra=(--engine "$engine")
  out="$("$PY" "$C" "$ROOT/tests/errors/$n.tex" --json --messages es "${extra[@]}" 2>/dev/null)"
  if [[ "$out" == *"\"ok\": false"* && "$out" == *"$expected"* ]]; then ok "$n"; else fail "$n"; echo "$out" | head -30; fi
done

echo "== ATS check"
for n in cv-ats cv-ats-junior cv-ats-en; do
  if "$PY" "$ROOT/scripts/check_ats.py" "$OUT/$n.pdf" --minimum 90 >/dev/null; then ok "$n >= 90"; else fail "$n >= 90"; fi
done
# A report is not a CV: the checker must flag it.
if "$PY" "$ROOT/scripts/check_ats.py" "$OUT/report.pdf" --minimum 70 >/dev/null; then fail "report < 70"; else ok "report < 70"; fi

echo "== Matrix workings (scripts/matrices.py)"
M="$ROOT/scripts/matrices.py"
[[ "$("$PY" "$M" determinant "0 2 3; 4 5 6; 7 8 10")" == *"= -5"* ]] && ok "determinant = -5" || fail "determinant"
[[ "$("$PY" "$M" inverse "1 2; 3 4")" == *'A^{-1} = \mat{-2 & 1 \\ \frac{3}{2} & -\frac{1}{2}}'* ]] && ok "inverse 2x2" || fail "inverse 2x2"
[[ "$("$PY" "$M" gauss-jordan "2 1 -1 8; -3 -1 2 -11; -2 1 2 -3" --augmented 1)" == *"0 & 0 & 1 & -1}"* ]] && ok "Gauss-Jordan" || fail "Gauss-Jordan"

echo "== Markdown/Word -> LaTeX conversion (scripts/convert.py)"
CV="$ROOT/scripts/convert.py"
EX="$ROOT/examples/conversion"
engines=(builtin)
command -v pandoc >/dev/null && engines+=(pandoc)
for m in "${engines[@]}"; do
  for f in sample.md sample.docx; do
    dest="$OUT/conversion/$m"
    mkdir -p "$dest"; cp "$EX/logo.png" "$dest/"
    if "$PY" "$CV" "$EX/$f" -o "$dest/${f/./-}.tex" --engine "$m" --json >/dev/null \
       && "$PY" "$C" "$dest/${f/./-}.tex" --quiet \
       && grep -q "begin{code}\|tabular\|longtable" "$dest/${f/./-}.tex"; then
      ok "$f ($m)"
    else
      fail "$f ($m)"
    fi
  done
done

echo "== Tables and charts from data (scripts/table.py, scripts/chart.py)"
DT="$ROOT/examples/charts/data"
GR="$OUT/charts"; mkdir -p "$GR"
# Number parsing: both decimal conventions, currency, percentages, accounting negatives
if "$PY" - "$ROOT/scripts" <<'PYEOF'
import sys; sys.path.insert(0, sys.argv[1])
from data import number, column_comma
assert number("1.234,5") == 1234.5 and number("1,234.5") == 1234.5
assert number("12,5 %") == 12.5 and number("€ 1 200") == 1200 and number("(3)") == -3
assert number("1,234") == 1234 and number("1.234", comma_decimal=True) == 1234
assert column_comma(["1.240,5", "980,0"]) is True and column_comma(["410.5"]) is False
assert number("abc") is None
PYEOF
then ok "numbers 1.234,5 / 1,234.5"; else fail "numbers"; fi
out="$("$PY" "$ROOT/scripts/table.py" "$DT/sales.csv" --total)"
if [[ "$out" == *"S[table-format=4.1]"* && "$out" == *"4198.3"* && "$out" == *"Islas \& Ceuta"* ]]; then
  ok "CSV table with decimal comma and total"; else fail "CSV table"; echo "$out"; fi
cases=(
  "table|sales.csv|--total --caption Ventas"
  "table|products.xlsx|--decimals 2"
  "table|measurements.json|--long"
  "chart|sales.csv|--type bars --labels"
  "chart|sales.csv|--type stacked"
  "chart|sales.csv|--type bars-h --y T4"
  "chart|trend.csv|--type lines"
  "chart|trend.csv|--type area"
  "chart|share.csv|--type pie"
  "chart|measurements.json|--type scatter"
  "chart|products.xlsx|--sheet Visitas --type lines"
  "chart|monthly.csv|--type combo"
  "chart|rates.csv|--type steps"
  "chart|experiment.csv|--type lines --y Tratamiento --error Error"
  "chart|grades.csv|--type histogram"
  "chart|grades.csv|--type boxplot"
  "chart|models.csv|--type bubble"
  "chart|activity.csv|--type heatmap"
  "chart|share.csv|--type donut"
  "chart|skills.csv|--type radar"
)
i=0
for case_ in "${cases[@]}"; do
  IFS='|' read -r script data options <<<"$case_"
  i=$((i+1)); f="$GR/$script-$i.tex"
  # shellcheck disable=SC2086
  if "$PY" "$ROOT/scripts/$script.py" "$DT/$data" $options --document -o "$f" \
     && "$PY" "$C" "$f" --quiet; then ok "$script $data $options"; else fail "$script $data $options"; fi
done
if ! "$PY" "$ROOT/scripts/chart.py" "$DT/share.csv" --type scatter >/dev/null 2>&1; then
  ok "scatter without numeric x -> clear error"; else fail "scatter without numeric x"; fi
# Box plot statistics: quartiles by linear interpolation, 1.5 IQR outliers
out="$(printf 'v\n1\n2\n3\n4\n5\n6\n7\n8\n40\n' | "$PY" "$ROOT/scripts/chart.py" - --type boxplot)"
if [[ "$out" == *"lower quartile=3,"* && "$out" == *"median=5,"* && "$out" == *"upper quartile=7,"* \
      && "$out" == *"upper whisker=8"* && "$out" == *"{40"* ]]; then
  ok "box plot quartiles and outliers"; else fail "box plot statistics"; echo "$out"; fi
out="$("$PY" "$ROOT/scripts/chart.py" "$DT/grades.csv" --type histogram --bins 5 --y "Grupo A")"
if [[ "$out" == *"(4,10)"* && "$out" == *"(10,3)"* ]]; then ok "histogram bins"; else fail "histogram bins"; echo "$out"; fi

echo "== Preferences (scripts/preferences.py, scripts/new.sh)"
PF="$ROOT/scripts/preferences.py"
if [[ "$("$PY" "$PF" show --json | "$PY" -c 'import json,sys; d=json.load(sys.stdin); print(d["configured"], d["preferences"]["color"])')" == "False blue" ]]; then
  ok "defaults without a preferences file"; else fail "defaults"; fi
if "$PY" "$PF" set color=wine paper=letter citations=ieee font=termes >/dev/null \
   && ! "$PY" "$PF" set color=pink >/dev/null 2>&1 && ! "$PY" "$PF" set colour=wine >/dev/null 2>&1; then
  ok "set validates keys and palette names"; else fail "set"; fi
NP="$PREFS_DIR/new"; rm -rf "$NP"
"$ROOT/scripts/new.sh" report "$NP/report" >/dev/null && "$ROOT/scripts/new.sh" apa "$NP/apa" >/dev/null \
  && "$ROOT/scripts/new.sh" cv-ats-en "$NP/cv" >/dev/null
r="$(grep -h 'usepackage\[' "$NP/report/main.tex" | head -1)"
a="$(grep -h 'usepackage\[' "$NP/apa/main.tex" | head -1)"
c="$(grep -h 'usepackage\[' "$NP/cv/main.tex" | head -1)"
if [[ "$r" == *"color=wine"* && "$r" == *"paper=letter"* && "$r" == *"font=termes"* \
      && "$a" == *"citations=apa"* && "$a" != *"termes"* && "$c" == *"language=en-us"* ]]; then
  ok "new.sh applies preferences and respects fixed formats"; else fail "new.sh preferences"; echo "$r"; echo "$a"; echo "$c"; fi
if "$PY" "$C" "$NP/report/main.tex" --quiet && pdfinfo "$NP/report/main.pdf" | grep -q "612 x 792"; then
  ok "report with preferences compiles on letter paper"; else fail "report with preferences"; fi
"$PY" "$PF" set citations=vancouver --project "$NP" >/dev/null
if [[ "$("$PY" "$PF" show --json --dir "$NP/report" | "$PY" -c 'import json,sys; d=json.load(sys.stdin); print(d["preferences"]["citations"], d["sources"]["citations"])')" == "vancouver project" ]]; then
  ok "project meowtex.json overrides personal preferences"; else fail "project preferences"; fi
"$PY" "$PF" reset >/dev/null

echo "== Document review (scripts/review.py)"
RV="$ROOT/scripts/review.py"
codes="$("$PY" "$RV" "$ROOT/tests/review/problems.tex" --json --messages es | "$PY" -c \
  'import json,sys; print(" ".join(sorted({p["code"] for p in json.load(sys.stdin)["problems"]})))')"
missing=""
for c in percent ampersand underscore undefined_ref citation_without_entry duplicate_label \
         duplicate_key missing_package tilde quotes backslash_paragraph old_font double_dollars \
         space_before_footnote label_before_caption float_without_caption eqnarray bib_field \
         obsolete_package uncited_entry repeated_word pending; do
  [[ " $codes " == *" $c "* ]] || missing="$missing $c"
done
if [[ -z "$missing" ]]; then ok "finds the 22 test problems"; else fail "not found:$missing"; fi
if "$PY" "$RV" "$ROOT/tests/review/problems.tex" --messages es >/dev/null; then fail "exit code with errors"; else ok "exits with 1 on errors"; fi
# No false errors on our own templates and galleries
clean=1
for f in "$ROOT"/templates/*/main*.tex "$ROOT"/examples/*/main*.tex; do
  [[ -f "$f" ]] || continue
  if ! "$PY" "$RV" "$f" --level error >/dev/null; then
    clean=0; fail "false error in ${f#$ROOT/}"; "$PY" "$RV" "$f" --level error | head -5
  fi
done
[[ $clean -eq 1 ]] && ok "templates and examples without errors"
words="$("$PY" "$RV" "$ROOT/templates/report/main.tex" --json | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["statistics"]["words"])')"
if [[ "$words" -gt 100 ]]; then ok "word count ($words)"; else fail "word count ($words)"; fi

echo "== References from DOIs (scripts/doi.py, offline)"
DO="$ROOT/scripts/doi.py"
out="$("$PY" "$DO" --csl "$ROOT/tests/doi/article.csl.json" --csl "$ROOT/tests/doi/proceedings.crossref.json")"
if [[ "$out" == *"@article{lecun2015deep,"* && "$out" == *"pages        = {436--444}"* \
      && "$out" == *"@inproceedings{he2016deep,"* && "$out" == *"date      = {2016-06}"* ]]; then
  ok "CSL-JSON and Crossref -> biblatex"; else fail "CSL-JSON and Crossref"; echo "$out"; fi
out="$("$PY" "$DO" --csl "$ROOT/tests/doi/article.csl.json" --format bibtex)"
if [[ "$out" == *"journal = {Nature}"* && "$out" == *"month   = may,"* ]]; then ok "bibtex format"; else fail "bibtex format"; echo "$out"; fi
if "$PY" - "$ROOT/scripts" <<'PYEOF'
import sys; sys.path.insert(0, sys.argv[1])
from doi import normalize_doi, protect, markup
assert normalize_doi("https://doi.org/10.1000/xyz123") == "10.1000/xyz123"
assert normalize_doi("doi:10.1000/ABC.") == "10.1000/ABC" and normalize_doi("hola") is None
assert protect("Sequencing DNA with LaTeX on an iPhone") == "Sequencing {DNA} with {LaTeX} on an {iPhone}"
assert markup("The <i>E. coli</i> genome & H<sub>2</sub>O") == r"The \textit{E. coli} genome \& H\textsubscript{2}O"
PYEOF
then ok "DOI, acronyms and title markup"; else fail "DOI, acronyms and markup"; fi
BD="$OUT/doi"; rm -rf "$BD"; mkdir -p "$BD"
"$PY" "$DO" --csl "$ROOT/tests/doi/article.csl.json" --bib "$BD/refs.bib" >/dev/null
"$PY" "$DO" --csl "$ROOT/tests/doi/article.csl.json" --csl "$ROOT/tests/doi/proceedings.crossref.json" \
  --bib "$BD/refs.bib" >/dev/null 2>&1
cat > "$BD/main.tex" <<'TEXEOF'
\documentclass{article}
\usepackage[language=es, citations=ieee]{meowtex}
\addbibresource{refs.bib}
\begin{document}
Redes profundas~\cite{lecun2015deep} y residuales~\cite{he2016deep}.
\printbibliography
\end{document}
TEXEOF
if [[ "$(grep -c '^@' "$BD/refs.bib")" -eq 2 ]] && "$PY" "$C" "$BD/main.tex" --quiet \
   && pdftotext "$BD/main.pdf" - | grep -q "Deep residual learning\|Deep Residual Learning"; then
  ok "--bib without duplicates, compiles with biblatex"; else fail "--bib"; fi

echo "== Dynamic documents: fields and conditionals (meowtex-dynamic)"
DY="$OUT/dynamic"; mkdir -p "$DY"
if "$PY" "$C" "$ROOT/tests/dynamic/fields.tex" --output "$DY" --quiet; then
  t="$(pdftotext "$DY/fields.pdf" - | tr '\n' ' ')"
  good=1
  for x in "Sra. Ana García" "[IGUAL]" "[NOHAY]" "[VACIO-VACIO]" "[PROF]" "[NOAL]" "[VAR-NOEXTRA]" "Texto: Ana García"; do
    [[ "$t" == *"$x"* ]] || { good=0; echo "    missing: $x"; }
  done
  for x in "[NOPROF]" "[NEG]" "[EXTRA]" "[VAR-EXTRA]" "[PROF2]"; do
    [[ "$t" != *"$x"* ]] || { good=0; echo "    unexpected: $x"; }
  done
  if [[ $good -eq 1 ]]; then ok "fields, comparisons and switches"; else fail "fields and switches"; fi
else fail "fields.tex does not compile"; fi
if "$PY" "$C" "$ROOT/tests/dynamic/fields.tex" --output "$DY" --name fields-extra --define extra --quiet \
   && pdftotext "$DY/fields-extra.pdf" - | grep -q "VAR-EXTRA" \
   && pdftotext "$DY/fields-extra.pdf" - | grep -q "Párrafo dos"; then
  ok "--define turns variants on"; else fail "--define extra"; fi
if ! "$PY" "$C" "$ROOT/tests/dynamic/strict.tex" --output "$DY" --quiet >/dev/null 2>&1; then
  ok "strict: an empty field stops the build"; else fail "strict"; fi

echo "== Mail merge (scripts/merge.py)"
M="$ROOT/scripts/merge.py"; CE="$ROOT/templates/certificate"
rm -rf "$DY/merge"
if "$PY" "$M" "$CE/main.tex" "$CE/participants.csv" -o "$DY/merge" --name "cert-{codigo}" >/dev/null \
   && [[ "$(ls "$DY"/merge/cert-*.pdf | wc -l)" -eq 4 ]] \
   && pdftotext "$DY/merge/cert-AD-2026-004.pdf" - | grep -q "Joan Puig i Serra" \
   && pdftotext "$DY/merge/cert-AD-2026-002.pdf" - | grep -q "campus virtual" \
   && ! pdftotext "$DY/merge/cert-AD-2026-003.pdf" - | grep -q "calificación"; then
  ok "one PDF per row, with names and conditional text"; else fail "merge by rows"; fi
if "$PY" "$M" "$CE/main.tex" "$CE/participants.csv" -o "$DY/merge" --merge --rows 2-3 --name all >/dev/null \
   && [[ "$(pdfinfo "$DY/merge/all.pdf" | awk '/^Pages/{print $2}')" -eq 2 ]] \
   && pdftotext "$DY/merge/all.pdf" - | grep -q "María José Ruiz Ortega"; then
  ok "--merge y --rows"; else fail "merge --merge"; fi
[[ ! -e "$CE/main-merge.tex" ]] && ok "no temporary files left in the template" || fail "main-merge.tex left behind"
if ! "$PY" "$M" "$CE/main.tex" "$CE/participants.csv" -o "$DY/merge" --name "x-{noexiste}" >/dev/null 2>&1; then
  ok "unknown column in --name"; else fail "--name with unknown column"; fi

echo "== PDF forms (meowtex-forms)"
form_fields() {  # count AcroForm field types in a PDF, also inside compressed object streams
  "$PY" - "$1" <<'PYEOF'
import re, sys, zlib
d = open(sys.argv[1], "rb").read()
parts = [d]
for m in re.finditer(rb"stream\r?\n", d):
    try:
        parts.append(zlib.decompress(d[m.end():d.find(b"endstream", m.end())]))
    except zlib.error:
        pass
t = b"".join(parts)
print(int(b"/AcroForm" in t), *(len(re.findall(k, t)) for k in (rb"/FT/Tx", rb"/FT/Btn", rb"/FT/Ch")))
PYEOF
}
if [[ "$(form_fields "$OUT/form.pdf")" == "1 9 7 1" ]]; then ok "text fields, check boxes, radio buttons and drop-down"
else fail "form fields: $(form_fields "$OUT/form.pdf")"; fi
if "$PY" "$C" "$ROOT/templates/form/main.tex" --output "$OUT" --name form-paper --define printable --quiet \
   && [[ "$(form_fields "$OUT/form-paper.pdf")" == "0 0 0 0" ]]; then ok "printable version without fields"
else fail "form-paper"; fi

echo "== Diff PDF (scripts/diff.py)"
if command -v latexdiff >/dev/null; then
  if "$PY" "$ROOT/scripts/diff.py" "$ROOT/tests/diff/v1.tex" "$ROOT/tests/diff/v2.tex" \
       -o "$DY/diff.pdf" --json > "$DY/diff.json" \
     && grep -q '"added": [1-9]' "$DY/diff.json" && grep -q '"deleted": [1-9]' "$DY/diff.json" \
     && [[ ! -e "$ROOT/tests/diff/v2-diff.tex" ]]; then ok "changes marked"; else fail "diff.py"; fi
else
  echo "  - latexdiff is not installed; skipped"
fi

echo "== PDF/A and tagged PDF (compile.py --pdfa --tagged)"
PA="$OUT/pdf"; mkdir -p "$PA"
xmp() { qpdf --qdf --object-streams=disable "$1" - 2>/dev/null | grep -a -c "pdfaid:part>2<\|pdfaid:part=.2." ; }
if command -v qpdf >/dev/null; then
  if "$PY" "$C" "$ROOT/templates/report/main.tex" --output "$PA" --name report-pdfa --pdfa --json > "$PA/pdfa.json" \
     && grep -q '"pdfa": "2b"' "$PA/pdfa.json" && grep -q '"warnings": \[\]' "$PA/pdfa.json" \
     && [[ "$(xmp "$PA/report-pdfa.pdf")" -ge 1 ]]; then ok "PDF/A-2b from LaTeX"; else fail "--pdfa"; fi
else echo "  - qpdf is not installed; PDF/A check skipped"; fi
if "$PY" "$C" "$ROOT/templates/cv/main.tex" --output "$PA" --name cv-tagged --tagged --quiet \
   && pdfinfo "$PA/cv-tagged.pdf" | grep -q "^Tagged: *yes"; then ok "tagged PDF"; else fail "--tagged"; fi
out="$("$PY" "$C" "$ROOT/templates/exam/main.tex" --output "$PA" --name exam-tagged --tagged 2>&1)"
if [[ "$out" == *"--tagged"*"tcolorbox"* ]] || pdfinfo "$PA/exam-tagged.pdf" 2>/dev/null | grep -q "^Tagged: *yes"; then
  ok "unsupported tagging: explained"; else fail "tagging error not explained"; fi

echo "== PDF operations (scripts/pdf.py)"
PD="$ROOT/scripts/pdf.py"
pages() { pdfinfo "$1" 2>/dev/null | awk '/^Pages/{print $2}'; }
if command -v qpdf >/dev/null && command -v gs >/dev/null; then
  "$PY" "$PD" merge "$OUT/report.pdf" "$OUT/cv.pdf" "$OUT/letter.pdf" -o "$PA/unido.pdf" >/dev/null \
    && [[ "$(pages "$PA/unido.pdf")" -eq $(( $(pages "$OUT/report.pdf") + 2 )) ]] && ok "merge" || fail "merge"
  "$PY" "$PD" extract "$PA/unido.pdf" 1-2,z -o "$PA/extracto.pdf" >/dev/null \
    && [[ "$(pages "$PA/extracto.pdf")" -eq 3 ]] && ok "extract 1-2,z" || fail "extract"
  rm -rf "$PA/partes"
  "$PY" "$PD" split "$PA/extracto.pdf" -o "$PA/partes" >/dev/null \
    && [[ "$(ls "$PA"/partes/*.pdf | wc -l)" -eq 3 ]] && ok "split" || fail "split"
  "$PY" "$PD" rotate "$PA/extracto.pdf" 90 --pages 2 -o "$PA/girado.pdf" >/dev/null \
    && pdfinfo -f 2 -l 2 "$PA/girado.pdf" | grep -q "rot: *90" && ok "rotate" || fail "rotate"
  if "$PY" "$PD" compress "$OUT/thesis.pdf" -o "$PA/comprimido.pdf" --json > "$PA/c.json" \
     && [[ "$(stat -c %s "$PA/comprimido.pdf")" -le "$(stat -c %s "$OUT/thesis.pdf")" ]] \
     && pdftotext "$PA/comprimido.pdf" - | grep -q "Introducción"; then ok "compress (text kept)"; else fail "compress"; fi
  "$PY" "$PD" protect "$OUT/invoice.pdf" --password prueba123 --no-copy -o "$PA/protegido.pdf" >/dev/null
  if qpdf --requires-password "$PA/protegido.pdf"; then ok "protect"; else fail "protect"; fi
  if ! "$PY" "$PD" unprotect "$PA/protegido.pdf" --password otra -o "$PA/x.pdf" >/dev/null 2>&1 \
     && MEOW_PDF_PASSWORD=prueba123 "$PY" "$PD" unprotect "$PA/protegido.pdf" -o "$PA/abierto.pdf" >/dev/null \
     && pdftotext "$PA/abierto.pdf" - | grep -q "2 045,69"; then ok "unprotect (wrong password rejected)"; else fail "unprotect"; fi
  if ! "$PY" "$PD" compress "$PA/protegido.pdf" -o "$PA/x.pdf" >/dev/null 2>&1; then ok "password-protected PDF rejected"; else fail "password-protected PDF accepted"; fi
  # pdftotext skips diagonal text, so the check uses a horizontal stamp.
  "$PY" "$PD" stamp "$OUT/report.pdf" --text "BORRADOR" --angle 0 -o "$PA/sellado.pdf" >/dev/null \
    && pdftotext -f 2 -l 2 "$PA/sellado.pdf" - | grep -q "BORRADOR" && ok "stamp" || fail "stamp"
  "$PY" "$PD" pdfa "$OUT/letter.pdf" -o "$PA/carta-pdfa.pdf" >/dev/null \
    && [[ "$(xmp "$PA/carta-pdfa.pdf")" -ge 1 ]] && ok "convert to PDF/A-2b" || fail "pdfa"
else
  echo "  - qpdf or Ghostscript is not installed; skipped"
fi

echo "== Scans and handwriting to LaTeX (scripts/transcribe.py)"
TR="$ROOT/scripts/transcribe.py"; TD="$OUT/transcribe"; rm -rf "$TD"; mkdir -p "$TD"
pdftoppm -r 80 -f 1 -l 1 -png -singlefile "$OUT/homework.pdf" "$TD/foto"
if "$PY" "$TR" prepare "$TD/foto.png" --profile notes -o "$TD/foto" --json > "$TD/f.json" \
   && grep -q '"batches": 1' "$TD/f.json" && grep -q '"with_text": 0' "$TD/f.json" \
   && [[ -f "$TD/foto/pages/p001.png" && -f "$TD/foto/main.tex" ]]; then ok "prepare from a photo"; else fail "prepare photo"; fi
np="$(pdfinfo "$OUT/report.pdf" | awk '/^Pages/{print $2}')"
if "$PY" "$TR" prepare "$OUT/report.pdf" --profile business --batch 2 --halves -o "$TD/rep" --json > "$TD/r.json" \
   && grep -q "\"batches\": $(( (np + 1) / 2 ))" "$TD/r.json" && grep -q "\"with_text\": $np" "$TD/r.json" \
   && [[ -f "$TD/rep/pages/p001a.png" && -f "$TD/rep/pages/p001b.png" && -f "$TD/rep/pages/p001.txt" ]]; then
  ok "prepare from a PDF: batches, halves and digital text"; else fail "prepare PDF"; fi
# Simulate the transcription of the first batch
cat > "$TD/rep/parts/batch-01.tex" <<'TEXEOF'
\originalpage{1}
\section{Resumen}
El servicio atendió \num{12400} consultas en \doubtful{2025}, con un tiempo
medio de respuesta de \unreadable[4] horas.\transcribernote{Nota al margen.}
TEXEOF
"$PY" "$TR" status "$TD/rep" --json > "$TD/e.json"
if grep -q '"done": \[' "$TD/e.json" && grep -q '"batch-01"' "$TD/e.json" \
   && grep -q '"doubtful": 1' "$TD/e.json" && grep -q '"unreadable": 1' "$TD/e.json" \
   && grep -q '"batch": "batch-02"' "$TD/e.json"; then ok "status: done, pending and marks"; else fail "status"; fi
if "$PY" "$C" "$TD/rep/main.tex" --quiet \
   && pdftotext "$TD/rep/main.pdf" - | grep -q "Revisión pendiente: 1 lecturas dudosas" \
   && "$PY" "$C" "$TD/rep/main.tex" --define clean --name final --quiet \
   && ! pdftotext "$TD/rep/final.pdf" - | grep -q "Revisión pendiente\|Nota al margen"; then
  ok "working version with summary, and clean version"; else fail "build the transcription"; fi
if "$PY" "$ROOT/scripts/review.py" "$TD/rep/main.tex" --json | grep -q '"transcription_mark"'; then
  ok "review.py reports unresolved marks"; else fail "review.py marks"; fi

echo "== Mermaid, Graphviz and PlantUML diagrams (scripts/diagram.py)"
DG="$ROOT/scripts/diagram.py"; DX="$ROOT/examples/external-diagrams"; DD="$OUT/diagrams"; rm -rf "$DD"; mkdir -p "$DD"
if command -v dot >/dev/null; then
  "$PY" "$DG" "$DX/modules.dot" -o "$DD/modules.pdf" >/dev/null \
    && pdffonts "$DD/modules.pdf" | grep -q "LMRoman" && pdftotext "$DD/modules.pdf" - | grep -q "API REST" \
    && ok "Graphviz in Latin Modern" || fail "Graphviz"
else echo "  - graphviz is not installed; skipped"; fi
if command -v plantuml >/dev/null && command -v rsvg-convert >/dev/null; then
  "$PY" "$DG" "$DX/classes.puml" -o "$DD/classes.pdf" >/dev/null \
    && pdftotext "$DD/classes.pdf" - | grep -q "Factura" && ok "PlantUML" || fail "PlantUML"
else echo "  - plantuml or rsvg-convert is not installed; skipped"; fi
if command -v mmdc >/dev/null; then
  "$PY" "$DG" "$DX/flow.mmd" -o "$DD/flow.pdf" >/dev/null \
    && pdftotext "$DD/flow.pdf" - | grep -q "Completa" && ok "Mermaid" || fail "Mermaid"
else echo "  - mermaid-cli (mmdc) is not installed; skipped"; fi
if ! "$PY" "$DG" "$ROOT/README.md" >/dev/null 2>&1; then ok "unknown extension rejected"; else fail "unknown extension"; fi
# \externaldiagram: compile.py builds missing PDFs, skips up-to-date ones,
# and a missing tool or file is a warning with a placeholder, not a failure.
mkdir -p "$DD/doc"; cp "$DX/modules.dot" "$DD/doc/"
cat > "$DD/doc/main.tex" <<'TEXEOF'
\documentclass{article}
\usepackage[language=es, color=green]{meowtex}
\usepackage{meowtex-diagrams}
\begin{document}
\externaldiagram{modules.dot}

\externaldiagram{noexiste.mmd}
\end{document}
TEXEOF
if command -v dot >/dev/null; then
  "$PY" "$C" "$DD/doc/main.tex" --json > "$DD/1.json"; "$PY" "$C" "$DD/doc/main.tex" --json > "$DD/2.json"
  if grep -q '"ok": true' "$DD/1.json" && grep -q 'modules.pdf' "$DD/1.json" \
     && grep -q '"type": "diagram"' "$DD/1.json" && grep -q '"diagrams": \[\]' "$DD/2.json" \
     && pdftotext "$DD/doc/main.pdf" - | grep -q "noexiste.mmd"; then
    ok "\\externaldiagram: builds, reuses and warns"; else fail "\\externaldiagram"; fi
fi

echo "== Skill: the guides cited in SKILL.md exist"
missing=""
for g in $(grep -o "guides/[a-z0-9-]*\.md" "$ROOT/SKILL.md" | sort -u); do
  [[ -f "$ROOT/$g" ]] || missing="$missing $g"
done
if [[ -z "$missing" ]]; then ok "guides"; else fail "missing:$missing"; fi

echo "== Automatic engine detection"
out="$("$PY" "$C" "$ROOT/tests/errors/unicode-cjk.tex" --json 2>/dev/null)"
if [[ "$out" == *"\"engine\": \"xelatex\""* ]]; then ok "CJK -> xelatex"; else fail "CJK -> xelatex"; fi

rm -rf "$ROOT"/tests/errors/.meowtex-aux "$ROOT"/tests/errors/*.pdf
echo
if [[ $failures -eq 0 ]]; then echo "All tests passed."; else echo "$failures tests failed."; exit 1; fi
