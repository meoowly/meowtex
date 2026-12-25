#!/usr/bin/env bash
# meowTeX · test suite: templates, examples, languages and error diagnostics.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SK="$ROOT/skills/meowtex"   # the skill itself; everything else is the repository around it
PY="${PYTHON:-python3}"
C="$SK/scripts/compile.py"
OUT="${MEOW_OUT:-$ROOT/build}"
failures=0
# Tests never read the user's saved preferences
PREFS_DIR="$(mktemp -d)"; export MEOWTEX_PREFERENCES="$PREFS_DIR/preferences.json"
ok()   { echo "  ✓ $1"; }
fail() { echo "  ✗ $1"; failures=$((failures+1)); }

# Independent compilations run in parallel (MEOW_JOBS, default: one per CPU)
# and are reported in order once the batch ends.
JOBS="${MEOW_JOBS:-$(nproc 2>/dev/null || echo 2)}"
JOBDIR="$(mktemp -d)"; queued=()
job() {  # job NAME COMMAND...
  local key="${#queued[@]}"; queued+=("$1"); shift
  ( "$@" >"$JOBDIR/$key.out" 2>&1; echo $? >"$JOBDIR/$key.rc" ) &
  while (( $(jobs -rp | wc -l) >= JOBS )); do wait -n; done
}
batch_end() {
  wait
  local i
  for i in "${!queued[@]}"; do
    if [[ "$(cat "$JOBDIR/$i.rc")" == 0 ]]; then ok "${queued[$i]}"; else fail "${queued[$i]}"; fi
  done
  queued=(); rm -f "$JOBDIR"/*
}

echo "== Templates"
for d in "$SK"/templates/*/; do
  n="$(basename "$d")"
  job "$n" "$PY" "$C" "$d/main.tex" --output "$OUT" --name "$n" --quiet
done
batch_end

echo "== build.sh: parallel, answer keys, unchanged templates reused"
if MEOW_OUT="$OUT/build-sh" "$ROOT/scripts/build.sh" letter exam --quiet >/dev/null \
   && [[ "$(ls "$OUT"/build-sh/{letter,exam,exam-solutions}.pdf 2>/dev/null | wc -l)" -eq 3 ]] \
   && ! "$ROOT/scripts/build.sh" nosuch >/dev/null 2>&1; then ok "build.sh"; else fail "build.sh"; fi

echo "== Beamer speaker notes (--define notes / notesonly)"
if "$PY" "$C" "$SK/templates/presentation/main.tex" --output "$OUT" --name talk-notes \
     --define notes --quiet \
   && "$PY" "$C" "$SK/templates/presentation/main.tex" --output "$OUT" --name talk-notesonly \
     --define notesonly --quiet \
   && "$PY" - "$OUT" <<'PY'
import subprocess, sys
def info(name):
    out = subprocess.run(["pdfinfo", f"{sys.argv[1]}/{name}.pdf"], capture_output=True, text=True).stdout
    width = float(out.split("Page size:")[1].split()[0])
    pages = int(out.split("Pages:")[1].split()[0])
    return width, pages
w1, p1 = info("talk-notes"); w2, p2 = info("talk-notesonly")
notes = subprocess.run(["pdftotext", f"{sys.argv[1]}/talk-notesonly.pdf", "-"], capture_output=True, text=True).stdout
assert w1 > 1.9 * w2 and p1 > p2 >= 1 and "growth figure" in notes, (w1, w2, p1, p2)
PY
then ok "speaker notes side by side and alone"; else fail "speaker notes"; fi

echo "== Exam answer key (--define solutions)"
if "$PY" "$C" "$SK/templates/exam/main.tex" --output "$OUT" --name exam-solutions \
     --define solutions --quiet \
   && pdftotext "$OUT/exam-solutions.pdf" - | grep -q "ANSWER KEY" \
   && ! pdftotext "$OUT/exam.pdf" - | grep -q "ANSWER KEY"; then
  ok "exam-solutions"
else
  fail "exam-solutions"
fi

echo "== Exams: half points, bonus question, long score table, field labels"
EP="$OUT/exam-points"; mkdir -p "$EP"
sed 's/language=en\]/language=es]/' "$ROOT/tests/exam/points.tex" > "$EP/points-es.tex"
sed 's/language=en\]/language=es-mx]/' "$ROOT/tests/exam/points.tex" > "$EP/points-mx.tex"
if "$PY" "$C" "$ROOT/tests/exam/points.tex" --output "$EP" --quiet \
   && "$PY" "$C" "$EP/points-es.tex" --quiet && "$PY" "$C" "$EP/points-mx.tex" --quiet \
   && "$PY" - "$EP" <<'PY'
import subprocess, sys
def text(name):
    return subprocess.run(["pdftotext", "-layout", f"{sys.argv[1]}/{name}.pdf", "-"],
                          capture_output=True, text=True).stdout
t = text("points")
assert "Total: 50 points" in t and "(1.5 points)" in t and t.count("(0.5 points)") == 3, t[:500]
assert "Student number:" in t and "Group:" in t and "(1 point, bonus)" in t
assert t.count("Question:") == 3 and "Bonus:" in t, "the score table must wrap and show the bonus row"
assert "(1,5 puntos)" in text("points-es")                      # Spain: decimal comma
mx = text("points-mx")
assert "(1.5 puntos)" in mx and "Nombre:" in mx, mx[:500]       # Mexico: decimal point
PY
then ok "points, labels and score table (en, es, es-mx)"; else fail "exam points"; fi

echo "== Invoice: amounts computed by LaTeX"
if pdftotext -layout "$OUT/invoice.pdf" - | grep -q "£2,315.88" \
   && pdftotext -layout "$OUT/invoice.pdf" - | grep -q "£385.98"; then ok "totals and VAT"; else fail "invoice totals"; fi
# Localisation: another language and currency change the words and the number format.
FX="$OUT/invoice-es"; mkdir -p "$FX"
sed 's/language=en-gb, currency=GBP/language=es, currency=EUR, quote/' "$SK/templates/invoice/main.tex" > "$FX/main.tex"
if "$PY" "$C" "$FX/main.tex" --quiet && pdftotext -layout "$FX/main.pdf" - | grep -q "PRESUPUESTO" \
   && pdftotext -layout "$FX/main.pdf" - | grep -q '2 315,88 €'; then ok "quote in Spanish and euros"; else fail "quote in Spanish"; fi

sed 's/language=en-gb, currency=GBP/language=es-mx, currency=MXN/' "$SK/templates/invoice/main.tex" > "$FX/mx.tex"
if "$PY" "$C" "$FX/mx.tex" --quiet && pdftotext -layout "$FX/mx.pdf" - | grep -q 'Folio' \
   && pdftotext -layout "$FX/mx.pdf" - | grep -q '\$2,315.88'; then ok "Mexican format: \$ first, decimal point"; else fail "invoice es-mx"; fi

echo "== Watermark and landscape pages"
MA="$OUT/watermark"; mkdir -p "$MA"
cat > "$MA/main.tex" <<'TEXEOF'
\documentclass{article}
\usepackage[language=en, watermark=DRAFT]{meowtex}
\begin{document}
First page.
\begin{landscapepage}
Landscape page.
\end{landscapepage}
\watermark{}
No watermark.
\end{document}
TEXEOF
if "$PY" "$C" "$MA/main.tex" --quiet \
   && pdfinfo -f 2 -l 2 "$MA/main.pdf" | grep -q "rot: *90" \
   && pdftotext -f 1 -l 1 "$MA/main.pdf" - | tr -d ' \n' | grep -q "DR" \
   && ! pdftotext -f 3 -l 3 "$MA/main.pdf" - | grep -q "DR"; then ok "watermark and landscapepage"; else fail "watermark and landscapepage"; fi

echo "== Incremental builds and previews (compile.py)"
IB="$OUT/incremental"; rm -rf "$IB"; mkdir -p "$IB"
cat > "$IB/main.tex" <<'TEXEOF'
\documentclass{article}
\usepackage[language=en]{meowtex}
\usepackage[backend=biber]{biblatex}
\addbibresource{refs.bib}
\begin{document}
\section{Intro}\label{s:intro}
See Section~\ref{s:intro} and \cite{knuth}.
\input{part}
\printbibliography
\end{document}
TEXEOF
echo 'First version of the part.' > "$IB/part.tex"
printf '@book{knuth, author={Knuth, Donald}, title={The TeXbook}, year={1984}, publisher={AW}}\n' > "$IB/refs.bib"
cj() { "$PY" "$C" "$IB/main.tex" --json "$@"; }
cj > "$IB/1.json"; cj > "$IB/2.json"
if grep -q '"biber"' "$IB/1.json" && grep -q '"cached": true' "$IB/2.json" \
   && [[ "$(wc -l < "$IB/2.json")" -eq 1 ]] && ! grep -q '"errors"\|"previews"\|"retries"' "$IB/2.json"; then
  ok "nothing changed: cached, compact JSON"; else fail "cached build"; fi
echo 'Second version of the part.' > "$IB/part.tex"; cj > "$IB/3.json"
if ! grep -q '"cached"' "$IB/3.json" && grep -q '"passes": 1,' "$IB/3.json" && ! grep -q '"biber"' "$IB/3.json" \
   && pdftotext "$IB/main.pdf" - | grep -q "Second version"; then
  ok "edited \\input file: one pass, Biber skipped"; else fail "incremental pass"; fi
sed -i 's/The TeXbook/The METAFONTbook/' "$IB/refs.bib"; cj > "$IB/4.json"
if grep -q '"biber"' "$IB/4.json" && pdftotext "$IB/main.pdf" - | grep -q "METAFONTbook"; then
  ok "edited .bib: Biber runs again"; else fail "bib change"; fi
if cj --force | grep -q '"passes": [1-9]'; then ok "--force rebuilds"; else fail "--force"; fi
# Previews: short documents page by page; long ones page 1 and one overview sheet.
cj --preview > "$IB/p.json"
if [[ "$(ls "$IB/previews" | wc -l)" -eq 1 ]] && grep -q 'main-page-1.png' "$IB/p.json" && ! grep -q '"sheet"' "$IB/p.json"; then
  ok "short document: one image per page"; else fail "short previews"; fi
LP="$IB/long"; mkdir -p "$LP"
printf '\\documentclass{article}\n\\begin{document}\nA\\newpage B\\newpage C\\newpage D\\newpage E\\newpage F\n\\end{document}\n' > "$LP/main.tex"
"$PY" "$C" "$LP/main.tex" --preview --json > "$LP/p.json"
if grep -q '"sheet": ".*main-sheet.png"' "$LP/p.json" && [[ "$(ls "$LP"/previews/main-page-*.png | wc -l)" -eq 1 ]] \
   && file "$LP/previews/main-sheet.png" | grep -q "PNG image data, 1568 x"; then
  ok "long document: page 1 and overview sheet"; else fail "overview sheet"; fi
if "$PY" "$C" "$LP/main.tex" --preview --preview-pages all --json | grep -q 'main-page-6.png'; then
  ok "--preview-pages all"; else fail "--preview-pages all"; fi

echo "== Examples by language"
for f in "$SK"/examples/languages/*.tex; do
  job "$(basename "$f" .tex)" "$PY" "$C" "$f" --output "$OUT/languages" --quiet
done
batch_end

echo "== Example galleries"
for f in "$SK"/examples/*/main.tex; do
  n="$(basename "$(dirname "$f")")"
  job "$n" "$PY" "$C" "$f" --output "$OUT/examples" --name "$n" --quiet
done
batch_end

echo "== Error diagnostics"
# file | text expected in the explanation | forced engine (optional)
cases=(
  "unknown-command|Unknown command|"
  "math-symbol|outside math mode|"
  "missing-package|nonexistent.sty|"
  "unclosed-brace|closing brace } is missing|"
  "unicode-cjk|cannot typeset character|pdflatex"
  "exam-points|whole and half points|"
  "missing-image|Image 'missing-figure.png' not found|"
  "plain-frame|is not fragile|"
  "missing-booktabs|usepackage{booktabs}|"
)
for case_ in "${cases[@]}"; do
  IFS='|' read -r n expected engine <<<"$case_"
  extra=(); [[ -n "$engine" ]] && extra=(--engine "$engine")
  out="$("$PY" "$C" "$ROOT/tests/errors/$n.tex" --json "${extra[@]}" 2>/dev/null)"
  if [[ "$out" == *"\"ok\": false"* && "$out" == *"$expected"* ]]; then ok "$n"; else fail "$n"; echo "$out" | head -30; fi
done

echo "== ATS check"
for n in cv-ats cv-ats-junior cv-ats-en; do
  if "$PY" "$SK/scripts/check_ats.py" "$OUT/$n.pdf" --minimum 90 >/dev/null; then ok "$n >= 90"; else fail "$n >= 90"; fi
done
# A report is not a CV: the checker must flag it.
if "$PY" "$SK/scripts/check_ats.py" "$OUT/report.pdf" --minimum 70 >/dev/null; then fail "report < 70"; else ok "report < 70"; fi
# JSON lists only problems; passed checks are counted (--all lists them).
if "$PY" "$SK/scripts/check_ats.py" "$OUT/cv-ats.pdf" --json | grep -q '"results": \[\], "passed": [1-9]' \
   && "$PY" "$SK/scripts/check_ats.py" "$OUT/cv-ats.pdf" --json --all | grep -q '"level": "ok"'; then
  ok "JSON: problems only"; else fail "check_ats JSON"; fi

echo "== Matrix workings (scripts/matrices.py)"
M="$SK/scripts/matrices.py"
[[ "$("$PY" "$M" determinant "0 2 3; 4 5 6; 7 8 10")" == *"= -5"* ]] && ok "determinant = -5" || fail "determinant"
[[ "$("$PY" "$M" inverse "1 2; 3 4")" == *'A^{-1} = \mat{-2 & 1 \\ \frac{3}{2} & -\frac{1}{2}}'* ]] && ok "inverse 2x2" || fail "inverse 2x2"
[[ "$("$PY" "$M" gauss-jordan "2 1 -1 8; -3 -1 2 -11; -2 1 2 -3" --augmented 1)" == *"0 & 0 & 1 & -1}"* ]] && ok "Gauss-Jordan" || fail "Gauss-Jordan"

echo "== Markdown/Word -> LaTeX conversion (scripts/convert.py)"
CV="$SK/scripts/convert.py"
EX="$SK/examples/conversion"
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

# Real-world input: metadata, typed numbers and captions, images that are
# missing, lists with code, a Word file with merged cells and nested lists.
TC="$ROOT/tests/convert"
for m in "${engines[@]}"; do
  dest="$OUT/conversion/$m-real"; rm -rf "$dest"; mkdir -p "$dest"
  if "$PY" "$CV" "$TC/report.md" -o "$dest/report.tex" --engine "$m" --json >"$dest/report.json" \
     && "$PY" "$CV" "$TC/proposal.docx" -o "$dest/proposal.tex" --engine "$m" --json >"$dest/proposal.json" \
     && "$PY" "$C" "$dest/report.tex" --quiet && "$PY" "$C" "$dest/proposal.tex" --quiet \
     && "$PY" - "$dest" <<'PY'
import json, re, sys
d = sys.argv[1]
r = open(f"{d}/report.tex", encoding="utf-8").read()
assert "\\title{Quarterly report: cloud migration (Q4 2026)}" in r and "\\author{Ana Smith \\and Joseph Miller}" in r
assert "\\year=2026 \\month=12 \\day=15" in r, "ISO date"
assert "\\section{Summary}" in r and "\\subsection{Scope}" in r and "\\section{Results by service}" in r, "headings"
assert "\\caption{Latency before and after the migration.}" in r and "\\caption{The logo of the migration project.}" in r
assert "Table 1:" not in r and "Figure 1:" not in r, "typed captions must not stay as text"
assert "\\mtxmissingimage{" in r and "img/logo.png" in r and "Users" in r and "\\begin{description}" in r
assert re.search(r"\\begin\{code\}\{SQL\}", r) and "Payroll moves next year." in r
w = json.load(open(f"{d}/report.json"))["warnings"]
assert len(w) == 1 and "architecture.png" in w[0], w
p = open(f"{d}/proposal.tex", encoding="utf-8").read()
assert "\\title{Proposal: reading programme}" in p and "\\author{Ana Smith}" in p and "\\section{Goals}" in p
assert "\\caption{Budget by year}" in p and "\\caption{Logo of the programme}" in p and "\\multicolumn{2}" in p
assert p.count("\\begin{itemize}") >= 2 and "\\begin{enumerate}" in p
PY
  then ok "report.md and proposal.docx ($m)"; else fail "real-world conversion ($m)"; fi
done
if command -v pandoc >/dev/null; then
  dest="$OUT/conversion/page"; rm -rf "$dest"; mkdir -p "$dest"
  if "$PY" "$CV" "$TC/page.html" -o "$dest/page.tex" --json >"$dest/page.json" \
     && grep -q '"kept": "<article>' "$dest/page.json" \
     && "$PY" "$CV" "$TC/page.html" -o "$dest/whole.tex" --whole-page --json >/dev/null \
     && grep -q '\\title{Opening hours change in January}' "$dest/page.tex" \
     && grep -q 'section{Why the change}' "$dest/page.tex" \
     && ! grep -q 'Subscribe\|Cookie\|Most read\|Catalogue' "$dest/page.tex" \
     && grep -q 'Cookie' "$dest/whole.tex" && "$PY" "$C" "$dest/page.tex" --quiet; then
    ok "web page: only the article is kept"; else fail "web page conversion"; fi
fi

echo "== Tables and charts from data (scripts/table.py, scripts/chart.py)"
DT="$SK/examples/charts/data"
GR="$OUT/charts"; mkdir -p "$GR"
# --info describes any size of file in a few hundred bytes.
BIG="$GR/big.csv"; { echo "region;sales"; for i in $(seq 1 3000); do echo "R$((i % 5));$i,5"; done; } > "$BIG"
info="$("$PY" "$SK/scripts/table.py" "$BIG" --info)"
if [[ ${#info} -lt 800 ]] && [[ "$info" == *'"rows": 3000'* ]] && [[ "$info" == *'"distinct": 5'* ]] \
   && [[ "$info" == *'"max": "3000.5", "decimal_comma": true'* ]]; then ok "table.py --info (${#info} bytes for 3000 rows)"; else fail "table.py --info"; fi
# Number parsing: both decimal conventions, currency, percentages, accounting negatives
if "$PY" - "$SK/scripts" <<'PYEOF'
import sys; sys.path.insert(0, sys.argv[1])
from data import number, column_comma
assert number("1.234,5") == 1234.5 and number("1,234.5") == 1234.5
assert number("12,5 %") == 12.5 and number("€ 1 200") == 1200 and number("(3)") == -3
assert number("1,234") == 1234 and number("1.234", comma_decimal=True) == 1234
assert column_comma(["1.240,5", "980,0"]) is True and column_comma(["410.5"]) is False
assert number("abc") is None
PYEOF
then ok "numbers 1.234,5 / 1,234.5"; else fail "numbers"; fi
out="$("$PY" "$SK/scripts/table.py" "$DT/sales.csv" --total)"
if [[ "$out" == *"S[table-format=4.1]"* && "$out" == *"4198.3"* && "$out" == *"Islands \& Coast"* ]]; then
  ok "CSV table with thousands separators and total"; else fail "CSV table"; echo "$out"; fi
cases=(
  "table|sales.csv|--total --caption Sales"
  "table|products.xlsx|--decimals 2"
  "table|measurements.json|--long"
  "chart|sales.csv|--type bars --labels"
  "chart|sales.csv|--type stacked"
  "chart|sales.csv|--type bars-h --y Q4"
  "chart|trend.csv|--type lines"
  "chart|trend.csv|--type area"
  "chart|share.csv|--type pie"
  "chart|measurements.json|--type scatter"
  "chart|products.xlsx|--sheet Visits --type lines"
  "chart|monthly.csv|--type combo"
  "chart|rates.csv|--type steps"
  "chart|experiment.csv|--type lines --y Treatment --error Error"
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
  if "$PY" "$SK/scripts/$script.py" "$DT/$data" $options --document -o "$f" \
     && "$PY" "$C" "$f" --quiet; then ok "$script $data $options"; else fail "$script $data $options"; fi
done
if ! "$PY" "$SK/scripts/chart.py" "$DT/share.csv" --type scatter >/dev/null 2>&1; then
  ok "scatter without numeric x -> clear error"; else fail "scatter without numeric x"; fi
# Box plot statistics: quartiles by linear interpolation, 1.5 IQR outliers
out="$(printf 'v\n1\n2\n3\n4\n5\n6\n7\n8\n40\n' | "$PY" "$SK/scripts/chart.py" - --type boxplot)"
if [[ "$out" == *"lower quartile=3,"* && "$out" == *"median=5,"* && "$out" == *"upper quartile=7,"* \
      && "$out" == *"upper whisker=8"* && "$out" == *"{40"* ]]; then
  ok "box plot quartiles and outliers"; else fail "box plot statistics"; echo "$out"; fi
out="$("$PY" "$SK/scripts/chart.py" "$DT/grades.csv" --type histogram --bins 5 --y "Group A")"
if [[ "$out" == *"(4,10)"* && "$out" == *"(10,3)"* ]]; then ok "histogram bins"; else fail "histogram bins"; echo "$out"; fi

# Long category names stay inside the margin (pgfplots does not count them in width=)
printf 'Stage,Ours,Theirs\nDescription loaded in every conversation,0.2,0.9\nSkill file when it starts,3.6,8.5\nAverage guide read on demand,0.8,5\n' > "$GR/long.csv"
for t in "bars-h --labels" heatmap; do
  # shellcheck disable=SC2086
  "$PY" "$SK/scripts/chart.py" "$GR/long.csv" --type $t --document -o "$GR/long-${t%% *}.tex"
  if r="$("$PY" "$C" "$GR/long-${t%% *}.tex" --json)" && [[ "$r" == *'"ok": true'* && "$r" != *overfull* ]]; then
    ok "$t with long names fits the margin"; else fail "$t with long names: $r"; fi
done
out="$("$PY" "$SK/scripts/chart.py" "$DT/skills.csv" --type radar --max 5)"
if [[ "$out" == *"{1}};"* && "$out" == *"{4}};"* && "$out" != *"1.25"* ]]; then
  ok "radar 0-5 scale rings at whole numbers"; else fail "radar rings"; fi
# Bubbles on the same spot: the names go to different sides
out="$(printf 'Name,x,y,s\nAlpha,2,3,4\nBeta,2,3,3\nGamma,2.2,3,3\n' | "$PY" "$SK/scripts/chart.py" - --type bubble --size s)"
if [[ "$(grep -o 'anchor=[a-z]*' <<<"$out" | sort -u | wc -l)" -ge 2 ]]; then
  ok "bubble names do not pile up"; else fail "bubble names"; echo "$out"; fi

# Few categories: the outer bars must not be cut at the edges
for t in bars bars-h stacked combo; do
  axis=x; [[ $t == bars-h ]] && axis=y
  out="$(printf 'r,a,b,c\nN,1,2,3\nS,2,3,4\n' | "$PY" "$SK/scripts/chart.py" - --type $t)"
  if [[ "$out" == *"enlarge $axis limits={abs=0.5}"* ]]; then ok "$t: whole outer bars"; else fail "$t: outer bars cut"; fi
done

echo "== Preferences (scripts/preferences.py, scripts/new.sh)"
PF="$SK/scripts/preferences.py"
if [[ "$("$PY" "$PF" show --json | "$PY" -c 'import json,sys; d=json.load(sys.stdin); print(d["configured"], d["preferences"]["color"])')" == "False blue" ]]; then
  ok "defaults without a preferences file"; else fail "defaults"; fi
if "$PY" "$PF" set color=wine paper=letter citations=ieee font=termes >/dev/null \
   && ! "$PY" "$PF" set color=pink >/dev/null 2>&1 && ! "$PY" "$PF" set colour=wine >/dev/null 2>&1; then
  ok "set validates keys and palette names"; else fail "set"; fi
NP="$PREFS_DIR/new"; rm -rf "$NP"
"$SK/scripts/new.sh" report "$NP/report" >/dev/null && "$SK/scripts/new.sh" apa "$NP/apa" >/dev/null \
  && "$SK/scripts/new.sh" cv-ats-en "$NP/cv" >/dev/null
r="$(grep -h 'usepackage\[' "$NP/report/main.tex" | head -1)"
a="$(grep -h 'usepackage\[' "$NP/apa/main.tex" | head -1)"
c="$(grep -h 'usepackage\[' "$NP/cv/main.tex" | head -1)"
if [[ "$r" == *"color=wine"* && "$r" == *"paper=letter"* && "$r" == *"font=termes"* \
      && "$a" == *"citations=apa"* && "$a" != *"termes"* && "$c" == *"language=en-us"* ]]; then
  ok "new.sh applies preferences and respects fixed formats"; else fail "new.sh preferences"; echo "$r"; echo "$a"; echo "$c"; fi
if "$PY" "$C" "$NP/report/main.tex" --quiet && pdfinfo "$NP/report/main.pdf" | grep -q "612 x 792"; then
  ok "report with preferences compiles on letter paper"; else fail "report with preferences"; fi
for d in certificate exam; do  # their class sets the paper
  "$SK/scripts/new.sh" $d "$NP/$d" >/dev/null
  if "$PY" "$C" "$NP/$d/main.tex" --quiet && pdfinfo "$NP/$d/main.pdf" | grep -Eq "612 x 792|792 x 612"; then
    ok "$d follows the paper preference"; else fail "$d ignores the paper preference"; fi
done
"$PY" "$PF" set citations=vancouver --project "$NP" >/dev/null
if [[ "$("$PY" "$PF" show --json --dir "$NP/report" | "$PY" -c 'import json,sys; d=json.load(sys.stdin); print(d["preferences"]["citations"], d["sources"]["citations"])')" == "vancouver project" ]]; then
  ok "project meowtex.json overrides personal preferences"; else fail "project preferences"; fi
"$PY" "$PF" reset >/dev/null

echo "== Document review (scripts/review.py)"
RV="$SK/scripts/review.py"
codes="$("$PY" "$RV" "$ROOT/tests/review/problems.tex" --json | "$PY" -c \
  'import json,sys; print(" ".join(sorted({p["code"] for p in json.load(sys.stdin)["problems"]})))')"
missing=""
for c in percent ampersand underscore undefined_ref citation_without_entry duplicate_label \
         duplicate_key missing_package tilde quotes backslash_paragraph old_font double_dollars \
         space_before_footnote label_before_caption float_without_caption eqnarray bib_field \
         obsolete_package uncited_entry repeated_word pending; do
  [[ " $codes " == *" $c "* ]] || missing="$missing $c"
done
if [[ -z "$missing" ]]; then ok "finds the 22 test problems"; else fail "not found:$missing"; fi
if "$PY" "$RV" "$ROOT/tests/review/problems.tex" >/dev/null; then fail "exit code with errors"; else ok "exits with 1 on errors"; fi
# Exams (points counted twice, no right answer, % that eats a brace) and slides with code
if [[ "$("$PY" "$RV" "$ROOT/tests/review/exam.tex" --json | "$PY" -c \
  'import json,sys; print(sorted((p["code"], p["line"]) for p in json.load(sys.stdin)["problems"]))')" \
     == "[('exam_no_correct', 12), ('exam_points_twice', 6), ('percent', 16), ('percent', 17)]" \
   && "$("$PY" "$RV" "$ROOT/tests/review/slides.tex" --json | "$PY" -c \
  'import json,sys; print([(p["code"], p["line"]) for p in json.load(sys.stdin)["problems"]])')" \
     == "[('frame_not_fragile', 5)]" ]]; then ok "exam and Beamer checks"; else fail "exam and Beamer checks"; fi
# No false errors on our own templates and galleries
clean=1
for f in "$SK"/templates/*/main.tex "$SK"/examples/*/main.tex; do
  if ! "$PY" "$RV" "$f" --level error >/dev/null; then
    clean=0; fail "false error in ${f#$ROOT/}"; "$PY" "$RV" "$f" --level error | head -5
  fi
done
[[ $clean -eq 1 ]] && ok "templates and examples without errors"
words="$("$PY" "$RV" "$SK/templates/report/main.tex" --json | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["statistics"]["words"])')"
if [[ "$words" -gt 100 ]]; then ok "word count ($words)"; else fail "word count ($words)"; fi
# Short JSON for agents: one line, relative paths, --level, sections only with --statistics.
if "$PY" - "$RV" "$ROOT/tests/review/problems.tex" <<'PYEOF'
import json, subprocess, sys
run = lambda *a: subprocess.run([sys.executable, sys.argv[1], sys.argv[2], "--json", *a],
                                capture_output=True, text=True).stdout
full, warn, stats = run(), run("--level", "warning"), run("--statistics")
assert full.count("\n") == 1
d, w, s = json.loads(full), json.loads(warn), json.loads(stats)
assert all(p["file"] in ("problems.tex", "problems.bib") or not p["file"].startswith("/") for p in d["problems"])
assert any(p["type"] == "note" for p in d["problems"]) and not any(p["type"] == "note" for p in w["problems"])
assert "sections" not in d["statistics"] and "sections" in s["statistics"] and "problems" not in s
PYEOF
then ok "compact JSON: relative paths, --level, --statistics"; else fail "review JSON"; fi

# --final: what must not leave the authors (compiles a copy, so tests/ stays clean)
FN="$OUT/final"; rm -rf "$FN"; mkdir -p "$FN"; cp "$ROOT/tests/review/final.tex" "$FN/"
if "$PY" - "$RV" "$FN/final.tex" <<'PYEOF'
import json, subprocess, sys
out = subprocess.run([sys.executable, sys.argv[1], sys.argv[2], "--final", "--anonymous", "--words", "20",
                      "--json"], capture_output=True, text=True)
d = json.loads(out.stdout)
codes = {p["code"]: p["type"] for p in d["problems"]}
want = {"draft_left": "error", "anonymous": "error", "pending": "error", "final_undefined": "error",
        "final_words": "error", "acronym_late": "warning", "float_unmentioned": "warning"}
assert out.returncode == 1 and d["ready"] is False, d
assert all(codes.get(c) == t for c, t in want.items()), codes
acr = " ".join(p["message"] for p in d["problems"] if p["code"].startswith("acronym"))
assert "LLM" not in acr and "PDF" not in acr and "“II”" not in acr, acr  # spelt out, known, roman
PYEOF
then ok "--final: draft, anonymity, TODO, ??, limits, acronyms, unmentioned figures"; else fail "review --final"; fi
"$SK/scripts/new.sh" thesis "$FN/thesis" --defaults >/dev/null
if "$PY" "$RV" "$FN/thesis/main.tex" --final --level warning --json | grep -q '"ready": true'; then
  ok "--final: the thesis template is ready"; else fail "--final on the thesis template"; fi

echo "== Spelling and grammar (scripts/grammar.py, with a stand-in LanguageTool server)"
if "$PY" - "$SK/scripts/grammar.py" "$ROOT/tests/grammar/sample.tex" <<'PYEOF'
import json, re, subprocess, sys, threading, urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
seen = []
class LanguageTool(BaseHTTPRequestHandler):  # flags "teh" and "Acme" in the prose it receives
    def log_message(self, *a): pass
    def do_POST(self):
        body = urllib.parse.parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        items = json.loads(body["data"][0])["annotation"]
        seen.append((body["language"][0], items))
        matches, pos = [], 0
        for it in items:
            s = it.get("text", it.get("markup"))
            if "text" in it:
                matches += [{"offset": pos + m.start(), "length": len(m.group(1)), "message": "Spelling.",
                             "replacements": [{"value": "the"}], "rule": {"id": "MORFOLOGIK_RULE_EN_US"}}
                            for m in re.finditer(r"\b(teh|Acme)\b", s)]
            pos += len(s)
        out = json.dumps({"matches": matches}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(out)
srv = HTTPServer(("127.0.0.1", 0), LanguageTool)
threading.Thread(target=srv.serve_forever, daemon=True).start()
r = subprocess.run([sys.executable, sys.argv[1], sys.argv[2], "--json", "--server",
                    f"http://127.0.0.1:{srv.server_port}"], capture_output=True, text=True)
d = json.loads(r.stdout)
# one finding: the "teh" of line 9 (maths, \ref and \cite keys, comments, verbatim and the
# word list are not prose), with LaTeX sent as markup
assert r.returncode == 1 and d["count"] == 1 and d["findings"][0]["line"] == 9, d
lang, items = seen[0]
text = "".join(it.get("text", "") for it in items)
assert lang == "en-US" and "\\" not in text and "teh2020" not in text and "comment" not in text, text
assert any(it.get("interpretAs") == "%" for it in items) and any(it.get("interpretAs") == "1" for it in items)
PYEOF
then ok "only the prose is checked, findings point to the right line"; else fail "grammar.py"; fi
if "$PY" "$SK/scripts/grammar.py" "$ROOT/tests/grammar/sample.tex" --server http://127.0.0.1:9 >/dev/null 2>&1; [[ $? -eq 3 ]]; then
  ok "no server: exit 3 with instructions"; else fail "grammar.py without a server"; fi

echo "== References from DOIs (scripts/doi.py, offline)"
DO="$SK/scripts/doi.py"
out="$("$PY" "$DO" --csl "$ROOT/tests/doi/article.csl.json" --csl "$ROOT/tests/doi/proceedings.crossref.json")"
if [[ "$out" == *"@article{lecun2015deep,"* && "$out" == *"pages        = {436--444}"* \
      && "$out" == *"@inproceedings{he2016deep,"* && "$out" == *"date      = {2016-06}"* ]]; then
  ok "CSL-JSON and Crossref -> biblatex"; else fail "CSL-JSON and Crossref"; echo "$out"; fi
out="$("$PY" "$DO" --csl "$ROOT/tests/doi/article.csl.json" --format bibtex)"
if [[ "$out" == *"journal = {Nature}"* && "$out" == *"month   = may,"* ]]; then ok "bibtex format"; else fail "bibtex format"; echo "$out"; fi
if "$PY" - "$SK/scripts" <<'PYEOF'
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
\usepackage[language=en, citations=ieee]{meowtex}
\addbibresource{refs.bib}
\begin{document}
Deep~\cite{lecun2015deep} and residual~\cite{he2016deep} networks.
\printbibliography
\end{document}
TEXEOF
if [[ "$(grep -c '^@' "$BD/refs.bib")" -eq 2 ]] && "$PY" "$C" "$BD/main.tex" --quiet \
   && pdftotext "$BD/main.pdf" - | grep -q "Deep residual learning\|Deep Residual Learning"; then
  ok "--bib without duplicates, compiles with biblatex"; else fail "--bib"; fi

# Looked-up DOIs are cached: a cached DOI needs no network (none in the tests).
DC="$(mktemp -d)"
MEOWTEX_CACHE="$DC" "$PY" - "$SK/scripts" "$ROOT/tests/doi/article.csl.json" <<'PYEOF'
import sys; sys.path.insert(0, sys.argv[1]); import doi
f = doi.cache_file("10.9999/meowtex.cache"); f.parent.mkdir(parents=True)
f.write_text(open(sys.argv[2]).read())
PYEOF
if MEOWTEX_CACHE="$DC" "$PY" "$DO" 10.9999/MEOWTEX.cache --json 2>/dev/null | grep -q '"key": "lecun2015deep", "new": true'; then
  ok "DOI answered from the cache"; else fail "DOI cache"; fi
rm -rf "$DC"

echo "== Reference managers and citation coverage (scripts/bib.py)"
BB="$SK/scripts/bib.py"; BI="$OUT/bib"; rm -rf "$BI"; mkdir -p "$BI"
cp "$ROOT/tests/bib/existing.bib" "$BI/references.bib"
if "$PY" "$BB" import "$ROOT"/tests/bib/{zotero.json,library.bib,refs.ris} --bib "$BI/references.bib" --json >"$BI/import.json" \
   && "$PY" - "$BI" <<'PY'
import json, re, sys
d = json.load(open(f"{sys.argv[1]}/import.json"))
bib = open(f"{sys.argv[1]}/references.bib").read()
# CSL-JSON (citation keys kept, raw dates, web pages), Better BibTeX and RIS;
# the same work found by DOI (any case) or by title and year is left out
assert d["added"] == ["he2016resneta", "zoterodocs", "hyndman2021forecasting", "vaswani2017attention",
                      "box1968some", "taylor2018forecasting"], d
assert {s["key"]: s["same_as"] for s in d["skipped"]} == {"lecun2015deep": "lecun2015",
                                                          "hyndman2021fpp": "hyndman2021forecasting"}, d
assert d["renamed"] == [{"from": "he2016resnet", "to": "he2016resneta"}]
assert "date      = {2016-06}" in bib and "pages     = {770--778}" in bib and "@online{zoterodocs," in bib
assert "editor    = {Doe, Jane}" in bib and "pages        = {91--109}" in bib
PY
then ok "import: CSL-JSON, .bib and RIS merged without duplicates"; else fail "bib.py import"; cat "$BI/import.json"; fi
printf '%s\n' '\documentclass{article}' '\usepackage[citations=apa]{meowtex}' '\addbibresource{references.bib}' \
  '\begin{document}' '\nocite{*}' '\printbibliography' '\end{document}' >"$BI/all.tex"
if "$PY" "$C" "$BI/all.tex" --quiet && pdftotext "$BI/all.pdf" - | tr '\n' ' ' | grep -q "In J. Doe (Ed.), Collected papers.*Zotero. (2024)" \
   && ! grep -qi "biber.*error\|ERROR -" "$BI/.meowtex-aux/all.blg" 2>/dev/null; then
  ok "imported entries compile with Biber"; else fail "imported entries with Biber"; fi
if "$PY" - "$BB" "$ROOT/tests/bib/zotero.json" "$BI" <<'PY'
import json, subprocess, sys, threading, urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
items = json.load(open(sys.argv[2]))
asked = []
class Zotero(BaseHTTPRequestHandler):  # the Zotero 7 local API, one collection
    def log_message(self, *a): pass
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); asked.append(u.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/api/users/0/collections":
            out = [{"key": "K1", "data": {"name": "Thesis"}, "meta": {"numItems": 4}}]
        elif u.path == "/api/users/0/collections/K1/items/top" and q.get("format") == ["csljson"]:
            out = {"items": items[int(q["start"][0]):int(q["start"][0]) + int(q["limit"][0])]}
        else:
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(out).encode())
srv = HTTPServer(("127.0.0.1", 0), Zotero)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{srv.server_port}/api"
r = subprocess.run([sys.executable, sys.argv[1], "zotero", "--list", "--url", url, "--json"], capture_output=True, text=True)
assert json.loads(r.stdout)["collections"][0]["name"] == "Thesis", r
r = subprocess.run([sys.executable, sys.argv[1], "zotero", "--collection", "thesis", "--url", url,
                    "--bib", f"{sys.argv[3]}/zotero.bib", "--json"], capture_output=True, text=True)
d = json.loads(r.stdout)
assert r.returncode == 0 and d["added"] == ["lecun2015deep", "he2016resnet", "zoterodocs", "hyndman2021forecasting"], r
r = subprocess.run([sys.executable, sys.argv[1], "zotero", "--collection", "Nope", "--url", url], capture_output=True, text=True)
assert r.returncode == 2 and "Thesis" in r.stderr
r = subprocess.run([sys.executable, sys.argv[1], "zotero", "--url", "https://api.zotero.org"], capture_output=True, text=True)
assert r.returncode == 2   # only localhost
PY
then ok "zotero: collections from the local API, localhost only"; else fail "bib.py zotero"; fi
if "$PY" "$BB" zotero --url http://127.0.0.1:9/api >/dev/null 2>&1; [[ $? -eq 3 ]]; then
  ok "zotero closed: exit 3 with instructions"; else fail "bib.py zotero closed"; fi
"$PY" "$BB" coverage "$ROOT/tests/bib/coverage.tex" --json >"$BI/coverage.json"; rc=$?
if [[ $rc -eq 1 ]] && "$PY" - "$BI/coverage.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
assert d["citations"] == 9 and d["cited"] == 5 and d["missing"] == ["ghost2020"], d
assert d["uncited"] == ["unused2024"] and d["duplicates"] == [["box1970", "boxjenkins1970"]]
assert d["incomplete"] == {"noyear": ["date"]} and d["undated"] == ["noyear"]
assert d["concentrated"]["key"] == "taylor2018" and d["years"]["oldest"] == 1970
# Background has prose and no citation; Conclusions is expected to have none
assert [s["section"] for s in d["sections_without_citations"]] == ["Background"]
PY
then ok "coverage: missing, unused, same work twice, fields, sections, concentration, age"; else fail "bib.py coverage"; cat "$BI/coverage.json"; fi
if "$PY" "$BB" coverage "$SK/templates/thesis/main.tex" >/dev/null; then
  ok "coverage: the thesis template is clean"; else fail "coverage on the thesis template"; fi

echo "== Visual check page by page (scripts/qa.py)"
QA="$SK/scripts/qa.py"; QD="$OUT/qa"; rm -rf "$QD"; mkdir -p "$QD"
cp "$ROOT"/tests/qa/{sample.tex,small.png} "$QD/"
"$PY" "$QA" "$QD/sample.tex" --render "$QD/img" --json >"$QD/qa.json"; rc=$?
if [[ $rc -eq 1 ]] && "$PY" - "$QD/qa.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
found = {(i["page"], i["code"]) for i in d["issues"]}
want = {(1, "off_page"), (1, "overlap"), (1, "overfull"), (1, "low_resolution"),
        (2, "half_empty"), (3, "heading_at_bottom")}
assert found == want, sorted(found ^ want)
over = next(i for i in d["issues"] if i["code"] == "overfull")
assert over["lines"].startswith("6") and "anywhere/at/all" in over["message"]
assert d["flagged_pages"] == [1, 3] and len(d["images"]) == 2 and d["score"] < 80
PY
then ok "off the page, overlaps, overfull with page and lines, low-res image, gaps, stranded heading"
else fail "qa.py fixture"; cat "$QD/qa.json"; fi
qa_dirty=""
for f in "$SK"/templates/*/main.tex; do
  n="$(basename "$(dirname "$f")")"
  [[ -f "$OUT/$n.pdf" ]] || continue
  "$PY" "$QA" "$OUT/$n.pdf" >/dev/null || qa_dirty+=" $n"
done
for n in charts diagrams math code; do
  "$PY" "$QA" "$OUT/examples/$n.pdf" >/dev/null || qa_dirty+=" examples/$n"
done
if [[ -z "$qa_dirty" ]]; then ok "templates and galleries: no errors or warnings"; else fail "qa.py flags:$qa_dirty"; fi

echo "== Venue templates and moving a paper between venues (scripts/venue.py)"
VN="$SK/scripts/venue.py"; VD="$OUT/venue"; rm -rf "$VD"; mkdir -p "$VD"
for s in ieee-article acm-article lncs-paper elsevier-article neurips-paper article-2col; do
  cp -r "$SK/templates/$s" "$VD/$s"; rm -rf "$VD/$s/.meowtex-aux" "$VD/$s"/*.pdf
done
venue_bad=""
for pair in ieee-article:lncs lncs-paper:acm acm-article:neurips neurips-paper:elsevier \
            elsevier-article:ieee neurips-paper:article ieee-article:article article-2col:lncs; do
  s="${pair%%:*}"; t="${pair##*:}"
  if "$PY" "$VN" "$VD/$s/main.tex" --to "$t" -o "$VD/$s-$t" --json >"$VD/$s-$t.json" \
     && r="$("$PY" "$C" "$VD/$s-$t/main.tex" --json)" && [[ "$r" == *'"ok": true'* && "$r" != *'"type": "citation"'* \
          && "$r" != *'"type": "ref"'* ]]; then :; else venue_bad+=" $s->$t"; fi
done
if [[ -z "$venue_bad" ]]; then ok "8 conversions between IEEE, ACM, LNCS, Elsevier, NeurIPS and plain article compile"
else fail "venue.py:$venue_bad"; fi
if "$PY" - "$VD" <<'PY'
import json, re, subprocess, sys
d = sys.argv[1]
def text(name):
    return " ".join(subprocess.run(["pdftotext", f"{d}/{name}/main.pdf", "-"], capture_output=True, text=True).stdout.split())
t = text("ieee-article-lncs")   # authors, e-mails, keywords and the citation survive
assert "Second Author" in t and "second.author@example.org" in t and "Keywords: sensor networks" in t, t[:400]
src = open(f"{d}/ieee-article-lncs/main.tex").read()
assert "\\institute{Department of Engineering, University of Example, City, Country" in src
src = open(f"{d}/lncs-paper-acm/main.tex").read()   # LNCS institutes -> ACM affiliation fields
assert "\\institution{University of Example}\n  \\city{City}\n  \\country{Country}" in src, src[:900]
j = json.load(open(f"{d}/neurips-paper-article.json"))   # natbib -> biblatex
assert any("\\citet → \\textcite" in c for c in j["changes"]) and j["authors"] == ["First Last", "Second Author"]
j = json.load(open(f"{d}/article-2col-lncs.json"))   # hand-made title block, meowtex commands
assert any("siunitx" in c for c in j["changes"]) and any("title block" in x for x in j["todo"])
assert len(j["authors"]) == 2
PY
then ok "front matter, citations and meowTeX commands carried over"; else fail "venue.py content"; fi
if { "$PY" "$RV" "$VD/neurips-paper/main.tex" --final --json || true; } | grep -q '"code": "venue_standin"'; then
  ok "--final refuses the NeurIPS stand-in style"; else fail "--final and the stand-in style"; fi

echo "== Fragments for someone else's document (scripts/snippet.py)"
SN="$SK/scripts/snippet.py"; SD="$OUT/snippet"; rm -rf "$SD"; mkdir -p "$SD"
cp -r "$ROOT/tests/snippet/." "$SD/"
if "$PY" "$SN" check "$SD/table.tex" --render "$SD/table.png" --json >"$SD/alone.json" \
   && grep -q '"needs": \["booktabs", "siunitx"\], "ok": true' "$SD/alone.json" && [[ -s "$SD/table.png" ]]; then
  ok "check: compiles alone and names the packages it needs"; else fail "snippet check alone"; cat "$SD/alone.json"; fi
"$PY" "$SN" check "$SD/table.tex" --preamble "$SD/theirs/main.tex" --json >"$SD/theirs.json"; rc=$?
if [[ $rc -eq 1 ]] && grep -q '"missing": \["siunitx"\]' "$SD/theirs.json" \
   && [[ ! -e "$SD/theirs/meowtex-snippet-check.tex" && ! -e "$SD/theirs/.meowtex-aux" ]]; then
  ok "check: in the person's preamble, says what it lacks and leaves nothing behind"; else fail "snippet check with a preamble"; cat "$SD/theirs.json"; fi
"$PY" "$SN" check "$SD/broken.tex" --json >"$SD/broken.json"; rc1=$?
"$PY" "$SN" check "$SD/meowtex.tex" --json >"$SD/meowtex.json"; rc2=$?
if [[ $rc1 -eq 1 && $rc2 -eq 1 ]] && grep -q '"file": "broken.tex", "line": 5' "$SD/broken.json" \
   && grep -q 'keyresult' "$SD/meowtex.json" && grep -q '"environment flowchart", "package": "meowtex-diagrams"' "$SD/meowtex.json"; then
  ok "check: errors at the fragment's lines, meowTeX-only commands named"; else fail "snippet errors"; cat "$SD/broken.json" "$SD/meowtex.json"; fi
if "$PY" "$SN" extract "$SK/templates/report/main.tex" -o "$SD/body.tex" >/dev/null \
   && head -1 "$SD/body.tex" | grep -q '^\\section{' && ! grep -q 'mtxtitlepage\|\\maketitle\|documentclass' "$SD/body.tex"; then
  ok "extract: the body of a document, without title page or preamble"; else fail "snippet extract"; head -3 "$SD/body.tex"; fi

echo "== Packaging for every assistant (scripts/package.sh and the manifests)"
PK="$OUT/package"; rm -rf "$PK"; mkdir -p "$PK"
if "$ROOT/scripts/package.sh" "$PK" >/dev/null && "$PY" - "$PK" "$ROOT" <<'PY'
import subprocess, sys, tarfile, zipfile
out, root = sys.argv[1:3]
tracked = subprocess.run(["git", "-C", root, "ls-files", "--", "skills/meowtex"],
                         capture_output=True, text=True, check=True).stdout.split("\n")
tracked = sorted(t[len("skills/"):] for t in tracked if t)
# The skill zip is the skill folder and nothing else.
names = sorted(zipfile.ZipFile(f"{out}/meowtex.zip").namelist())
assert names == tracked, sorted(set(names) ^ set(tracked))[:5]
for need in ("SKILL.md", "LICENSE", "scripts/compile.py", "tex/meowtex.sty", "templates/report/main.tex",
             "guides/venues.md", "docs/reference.md", "agents/openai.yaml"):
    assert "meowtex/" + need in names, need
assert not any(n.endswith(("/test.sh", "/release.py", "/package.sh")) for n in names)
# The Gemini CLI extension: manifest at the top, the skill under skills/,
# and the same files for the three platforms.
extension = sorted(["LICENSE", "gemini-extension.json"] + ["skills/" + t for t in tracked])
assert sorted(zipfile.ZipFile(f"{out}/win32.meowtex.zip").namelist()) == extension
for platform in ("linux", "darwin"):
    with tarfile.open(f"{out}/{platform}.meowtex.tar.gz") as t:
        assert sorted(t.getnames()) == extension, platform
# The plugin for OpenAI's directory: plugin.json at the top, and its icon.
plugin = sorted(["LICENSE", "plugin.json", ".claude-plugin/icon.png"] + ["skills/" + t for t in tracked])
assert sorted(zipfile.ZipFile(f"{out}/openai.meowtex.zip").namelist()) == plugin
PY
then ok "skill zip, Gemini CLI extension and OpenAI plugin hold the skill folder"; else fail "packaging"; fi
if "$PY" - "$ROOT" <<'PY'
import json, os, re, struct, sys
root = sys.argv[1]
skill = open(f"{root}/skills/meowtex/SKILL.md", encoding="utf-8").read()
front = re.match(r"---\n(.*?)\n---\n", skill, re.S).group(1)
keys = re.findall(r"^([A-Za-z-]+):", front, re.M)
name = re.search(r"^name: *(\S+)", front, re.M).group(1)
desc = re.search(r"^description: *(.+)", front, re.M).group(1)
# Agent Skills: the name is the folder's, the description has a limit, and
# Codex's validator takes these keys only and no angle brackets.
assert name == "meowtex" and os.path.isdir(f"{root}/skills/{name}")
assert len(desc) <= 1024 and "<" not in desc and ">" not in desc, "description"
assert set(keys) <= {"name", "description", "license", "allowed-tools", "metadata"}, keys
assert open(f"{root}/LICENSE").read() == open(f"{root}/skills/meowtex/LICENSE").read(), "LICENSE copy"

claude = json.load(open(f"{root}/.claude-plugin/plugin.json"))
market = json.load(open(f"{root}/.claude-plugin/marketplace.json"))
portable = json.load(open(f"{root}/plugin.json"))
gemini = json.load(open(f"{root}/gemini-extension.json"))
assert claude["name"] == portable["name"] == gemini["name"] == market["plugins"][0]["name"] == name
assert claude["version"] == portable["version"] == gemini["version"], "versions differ"
assert claude["description"] == portable["description"] == gemini["description"], "descriptions differ"
assert market["plugins"][0]["source"] == "./" and market["owner"]["name"]
# Codex 0.180 refuses a manifest whose $schema it does not know (1.1.0).
assert portable["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
interface = portable["extensions"]["com.openai"]["interface"]
prompts = interface["defaultPrompt"]
assert 1 <= len(prompts) <= 3 and all(len(p) <= 128 for p in prompts), "defaultPrompt"
for key in ("composerIcon", "logo"):
    assert interface[key].startswith("./") and os.path.isfile(f"{root}/{interface[key]}"), key
# OpenAI's directory: at most 30 characters each, and public links.
assert len(interface["displayName"]) <= 30 and len(interface["shortDescription"]) <= 30, "30 characters"
for key in ("websiteURL", "supportURL", "privacyPolicyURL"):
    assert interface[key].startswith("https://"), key

meta = open(f"{root}/skills/meowtex/agents/openai.yaml", encoding="utf-8").read()
short = re.search(r'^  short_description: "(.*)"$', meta, re.M).group(1)
prompt = re.search(r'^  default_prompt: "(.*)"$', meta, re.M).group(1)
assert 25 <= len(short) <= 64 and "$meowtex" in prompt, "agents/openai.yaml"
assert short == interface["shortDescription"]

icon = f"{root}/.claude-plugin/icon.png"
head = open(icon, "rb").read(24)
w, h = struct.unpack(">II", head[16:24])
assert head[:8] == b"\x89PNG\r\n\x1a\n" and w == h and 512 <= w <= 2048, "icon"
assert os.path.getsize(icon) < 2 * 1024 * 1024, "icon size"
PY
then ok "SKILL.md, Claude, Codex and Gemini manifests and the icon agree"; else fail "manifests"; fi
# assistants.sh installs with the real tools and needs the network, so it is
# run by hand; here only that it still parses.
# Anthropic's directory refuses a package launcher without an exact version.
if grep -qE '^MERMAID = "@mermaid-js/mermaid-cli@[0-9]+\.[0-9]+\.[0-9]+"' "$SK/scripts/diagram.py" \
   && ! grep -rnE '"(npx|uvx|bunx)"' "$SK/scripts" | grep -v 'which(\|MERMAID'; then
  ok "npx runs an exact version"; else fail "unpinned package launcher"; fi
if bash -n "$ROOT/scripts/assistants.sh"; then ok "assistants.sh parses"; else fail "assistants.sh"; fi
# One assistant's name in the skill makes the others doubt that it is for
# them: only the line of SKILL.md that names Claude Code's folder variable may.
named="$({ grep -rIil "claude\|codex\|gemini\|chatgpt" "$SK" || true; } | sed "s|^$SK/||" | tr '\n' ' ')"
if [[ "$named" == "SKILL.md " && "$(grep -ci "claude\|codex\|gemini\|chatgpt" "$SK/SKILL.md")" -eq 1 ]]; then
  ok "the skill is written for any assistant"; else fail "an assistant is named in: $named"; fi
if "$PY" - "$ROOT" <<'PY'
import os, re, sys
root = sys.argv[1]
found = {os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/")
         for d, _, files in os.walk(f"{root}/docs/img") for f in files}
for readme in ("README.md", "README.es.md"):
    used = set(re.findall(r'src="(docs/img/[^"]+)"', open(f"{root}/{readme}", encoding="utf-8").read()))
    assert used == found, (readme, sorted(used ^ found))
PY
then ok "every README image exists and none is left over"; else fail "README images"; fi

echo "== Publishing a version (scripts/release.py)"
RL="$ROOT/scripts/release.py"; RT="$OUT/release"; rm -rf "$RT"; mkdir -p "$RT/.claude-plugin"
if "$PY" "$RL" --check >/dev/null; then ok "the current version has its notes"; else fail "release notes of the current version"; fi
printf '{\n  "name": "x",\n  "version": "1.2.3"\n}\n' >"$RT/.claude-plugin/plugin.json"
printf '{\n  "$schema": "https://example.org/1.0.0/x.json",\n  "name": "x",\n  "version": "1.2.3"\n}\n' >"$RT/plugin.json"
cp "$RT/.claude-plugin/plugin.json" "$RT/gemini-extension.json"
rgit() { git -C "$RT" -c user.name=t -c user.email=t@example.com -c commit.gpgsign=false -c tag.gpgsign=false "$@"; }
rgit init -q && rgit add -A && rgit commit -qm "First" && rgit tag v1.2.3
"$PY" "$RL" patch --root "$RT" >/dev/null 2>&1; rc1=$?   # nothing new to publish
rgit commit -q --allow-empty -m "Add a thing"
"$PY" "$RL" 1.2.3 --root "$RT" >/dev/null 2>&1; rc2=$?   # not newer
if [[ $rc1 -eq 1 && $rc2 -eq 1 ]] && "$PY" "$RL" minor --root "$RT" >/dev/null \
   && [[ "$(cat "$RT/.claude-plugin/plugin.json")" == $'{\n  "name": "x",\n  "version": "1.3.0"\n}' ]] \
   && grep -q '"version": "1.3.0"' "$RT/plugin.json" && grep -q '1.0.0/x.json' "$RT/plugin.json" \
   && grep -q '"version": "1.3.0"' "$RT/gemini-extension.json" \
   && grep -qx -- '- Add a thing' "$RT/.github/releases/v1.3.0.md" \
   && ! "$PY" "$RL" --check --root "$RT" >/dev/null 2>&1 \
   && sed -i.bak 1d "$RT/.github/releases/v1.3.0.md" \
   && "$PY" "$RL" --check --root "$RT" >/dev/null; then
  ok "sets the version in the three manifests, drafts the notes and refuses a draft"; else fail "release.py"; fi

echo "== Dynamic documents: fields and conditionals (meowtex-dynamic)"
DY="$OUT/dynamic"; mkdir -p "$DY"
if "$PY" "$C" "$ROOT/tests/dynamic/fields.tex" --output "$DY" --quiet; then
  t="$(pdftotext "$DY/fields.pdf" - | tr '\n' ' ')"
  good=1
  for x in "Ms. Anna Garcia" "[EQUAL]" "[NONE]" "[EMPTY-EMPTY]" "[TEACHER]" "[NOST]" "[VAR-NOEXTRA]" "Text: Anna Garcia"; do
    [[ "$t" == *"$x"* ]] || { good=0; echo "    missing: $x"; }
  done
  for x in "[NOTEACHER]" "[NEG]" "[EXTRA]" "[VAR-EXTRA]" "[TEACHER2]"; do
    [[ "$t" != *"$x"* ]] || { good=0; echo "    unexpected: $x"; }
  done
  if [[ $good -eq 1 ]]; then ok "fields, comparisons and switches"; else fail "fields and switches"; fi
else fail "fields.tex does not compile"; fi
if "$PY" "$C" "$ROOT/tests/dynamic/fields.tex" --output "$DY" --name fields-extra --define extra --quiet \
   && pdftotext "$DY/fields-extra.pdf" - | grep -q "VAR-EXTRA" \
   && pdftotext "$DY/fields-extra.pdf" - | grep -q "Paragraph two"; then
  ok "--define turns variants on"; else fail "--define extra"; fi
if ! "$PY" "$C" "$ROOT/tests/dynamic/strict.tex" --output "$DY" --quiet >/dev/null 2>&1; then
  ok "strict: an empty field stops the build"; else fail "strict"; fi

echo "== Mail merge (scripts/merge.py)"
M="$SK/scripts/merge.py"; CE="$SK/templates/certificate"
rm -rf "$DY/merge"
if "$PY" "$M" "$CE/main.tex" "$CE/participants.csv" -o "$DY/merge" --name "cert-{code}" >/dev/null \
   && [[ "$(ls "$DY"/merge/cert-*.pdf | wc -l)" -eq 4 ]] \
   && pdftotext "$DY/merge/cert-AD-2026-004.pdf" - | grep -q "John Smith" \
   && pdftotext "$DY/merge/cert-AD-2026-002.pdf" - | grep -q "virtual campus" \
   && ! pdftotext "$DY/merge/cert-AD-2026-003.pdf" - | grep -q "final grade"; then
  ok "one PDF per row, with names and conditional text"; else fail "merge by rows"; fi
if "$PY" "$M" "$CE/main.tex" "$CE/participants.csv" -o "$DY/merge" --merge --rows 2-3 --name all >/dev/null \
   && [[ "$(pdfinfo "$DY/merge/all.pdf" | awk '/^Pages/{print $2}')" -eq 2 ]] \
   && pdftotext "$DY/merge/all.pdf" - | grep -q "Mary Johnson"; then
  ok "--merge and --rows"; else fail "merge --merge"; fi
[[ ! -e "$CE/main-merge.tex" ]] && ok "no temporary files left in the template" || fail "main-merge.tex left behind"
# One PDF per row from a single LaTeX run, split by row; same pages as separate runs.
if "$PY" "$M" "$CE/main.tex" "$CE/participants.csv" -o "$DY/merge1" --name "c{n}" --json > "$DY/m1.json" \
   && grep -q '"mode": "single-run"' "$DY/m1.json" && [[ "$(ls "$DY"/merge1/c*.pdf | wc -l)" -eq 4 ]] \
   && [[ "$(pdfinfo "$DY/merge1/c03.pdf" | awk '/^Pages/{print $2}')" -eq 1 ]] \
   && pdftotext "$DY/merge1/c03.pdf" - | grep -q "Mary Johnson" \
   && ! pdftotext "$DY/merge1/c03.pdf" - | grep -q "John Smith"; then
  ok "single run split by row"; else fail "merge single run"; fi
# A field in the preamble (title, PDF metadata) needs one run per row.
MP="$DY/merge-preamble"; rm -rf "$MP"; mkdir -p "$MP"
sed 's/^\\begin{document}/\\hypersetup{pdftitle={\\fieldtext{name}}}\n\\begin{document}/' "$CE/main.tex" > "$MP/main.tex"
if "$PY" "$M" "$MP/main.tex" "$CE/participants.csv" -o "$MP/out" --rows 1-2 --json | grep -q '"mode": "per-row"' \
   && [[ "$(ls "$MP"/out/*.pdf | wc -l)" -eq 2 ]]; then
  ok "fields in the preamble: one run per row"; else fail "merge per row"; fi
if ! "$PY" "$M" "$CE/main.tex" "$CE/participants.csv" -o "$DY/merge" --name "x-{missing}" >/dev/null 2>&1; then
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
if "$PY" "$C" "$SK/templates/form/main.tex" --output "$OUT" --name form-paper --define printable --quiet \
   && [[ "$(form_fields "$OUT/form-paper.pdf")" == "0 0 0 0" ]]; then ok "printable version without fields"
else fail "form-paper"; fi

echo "== Diff PDF (scripts/diff.py)"
if command -v latexdiff >/dev/null; then
  if "$PY" "$SK/scripts/diff.py" "$ROOT/tests/diff/v1.tex" "$ROOT/tests/diff/v2.tex" \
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
  if "$PY" "$C" "$SK/templates/report/main.tex" --output "$PA" --name report-pdfa --pdfa --json > "$PA/pdfa.json" \
     && grep -q '"pdfa": "2b"' "$PA/pdfa.json" && ! grep -q '"warnings"' "$PA/pdfa.json" \
     && [[ "$(xmp "$PA/report-pdfa.pdf")" -ge 1 ]]; then ok "PDF/A-2b from LaTeX"; else fail "--pdfa"; fi
else echo "  - qpdf is not installed; PDF/A check skipped"; fi
if "$PY" "$C" "$SK/templates/cv/main.tex" --output "$PA" --name cv-tagged --tagged --quiet \
   && pdfinfo "$PA/cv-tagged.pdf" | grep -q "^Tagged: *yes"; then ok "tagged PDF"; else fail "--tagged"; fi
out="$("$PY" "$C" "$SK/templates/exam/main.tex" --output "$PA" --name exam-tagged --tagged 2>&1)"
if [[ "$out" == *"--tagged"*"tcolorbox"* ]] || pdfinfo "$PA/exam-tagged.pdf" 2>/dev/null | grep -q "^Tagged: *yes"; then
  ok "unsupported tagging: explained"; else fail "tagging error not explained"; fi

echo "== PDF operations (scripts/pdf.py)"
PD="$SK/scripts/pdf.py"
pages() { pdfinfo "$1" 2>/dev/null | awk '/^Pages/{print $2}'; }
if "$PY" "$PD" info "$OUT/thesis.pdf" --json | grep -q '"pages": [1-9]' \
   && ! "$PY" "$PD" info "$OUT/thesis.pdf" --json | grep -q '"message"'; then ok "info: JSON without repeated text"; else fail "info JSON"; fi
if command -v qpdf >/dev/null && command -v gs >/dev/null; then
  "$PY" "$PD" merge "$OUT/report.pdf" "$OUT/cv.pdf" "$OUT/letter.pdf" -o "$PA/merged.pdf" >/dev/null \
    && [[ "$(pages "$PA/merged.pdf")" -eq $(( $(pages "$OUT/report.pdf") + 2 )) ]] && ok "merge" || fail "merge"
  "$PY" "$PD" extract "$PA/merged.pdf" 1-2,z -o "$PA/extract.pdf" >/dev/null \
    && [[ "$(pages "$PA/extract.pdf")" -eq 3 ]] && ok "extract 1-2,z" || fail "extract"
  rm -rf "$PA/parts"
  "$PY" "$PD" split "$PA/extract.pdf" -o "$PA/parts" >/dev/null \
    && [[ "$(ls "$PA"/parts/*.pdf | wc -l)" -eq 3 ]] && ok "split" || fail "split"
  "$PY" "$PD" rotate "$PA/extract.pdf" 90 --pages 2 -o "$PA/rotated.pdf" >/dev/null \
    && pdfinfo -f 2 -l 2 "$PA/rotated.pdf" | grep -q "rot: *90" && ok "rotate" || fail "rotate"
  if "$PY" "$PD" compress "$OUT/thesis.pdf" -o "$PA/compressed.pdf" --json > "$PA/c.json" \
     && [[ "$(stat -c %s "$PA/compressed.pdf")" -le "$(stat -c %s "$OUT/thesis.pdf")" ]] \
     && pdftotext "$PA/compressed.pdf" - | grep -q "Introduction"; then ok "compress (text kept)"; else fail "compress"; fi
  "$PY" "$PD" protect "$OUT/invoice.pdf" --password test123 --no-copy -o "$PA/protected.pdf" >/dev/null
  if qpdf --requires-password "$PA/protected.pdf"; then ok "protect"; else fail "protect"; fi
  if ! "$PY" "$PD" unprotect "$PA/protected.pdf" --password wrong -o "$PA/x.pdf" >/dev/null 2>&1 \
     && MEOW_PDF_PASSWORD=test123 "$PY" "$PD" unprotect "$PA/protected.pdf" -o "$PA/opened.pdf" >/dev/null \
     && pdftotext "$PA/opened.pdf" - | grep -q "2,315.88"; then ok "unprotect (wrong password rejected)"; else fail "unprotect"; fi
  if ! "$PY" "$PD" compress "$PA/protected.pdf" -o "$PA/x.pdf" >/dev/null 2>&1; then ok "password-protected PDF rejected"; else fail "password-protected PDF accepted"; fi
  # qpdf reads a password that starts with "-" as an option: one generated
  # owner password in 64 did, and the build failed at random.
  if MEOW_PDF_PASSWORD=-dash1 "$PY" "$PD" protect "$OUT/invoice.pdf" --owner-password=-own2 --no-copy -o "$PA/dash.pdf" >/dev/null \
     && MEOW_PDF_PASSWORD=-dash1 "$PY" "$PD" unprotect "$PA/dash.pdf" -o "$PA/dash-opened.pdf" >/dev/null \
     && "$PY" - "$SK/scripts" <<'PYEOF'
import sys
sys.path.insert(0, sys.argv[1])
from pdf import generated_password
assert not any(generated_password().startswith("-") for _ in range(5000))
PYEOF
  then ok "passwords that start with a dash"; else fail "passwords that start with a dash"; fi
  # pdftotext skips diagonal text, so the check uses a horizontal stamp.
  "$PY" "$PD" stamp "$OUT/report.pdf" --text "DRAFT" --angle 0 -o "$PA/stamped.pdf" >/dev/null \
    && pdftotext -f 2 -l 2 "$PA/stamped.pdf" - | grep -q "DRAFT" && ok "stamp" || fail "stamp"
  "$PY" "$PD" pdfa "$OUT/letter.pdf" -o "$PA/letter-pdfa.pdf" >/dev/null \
    && [[ "$(xmp "$PA/letter-pdfa.pdf")" -ge 1 ]] && ok "convert to PDF/A-2b" || fail "pdfa"
  # Someone else's form: fields of a fillable PDF (the form template stands in for it)
  fl="$("$PY" "$PD" fields "$OUT/form.pdf" --json)"
  if [[ "$fl" == *'"name": "mode", "kind": "radio"'* && "$fl" == *'"On site", "Online", "Blended"'* \
        && "$fl" == *'"name": "privacy", "kind": "checkbox"'* && "$fl" != *mtxPrint* ]]; then
    ok "fields: text, choice, radio and checkbox (buttons left out)"; else fail "fields: $fl"; fi
  printf '%s' '{"fields": {"firstname": "José", "lastname": "Peña", "course": "Applied statistics",
    "mode": "Online", "privacy": true}, "text": [{"page": 1, "after": "Place and date", "value": "Mérida"}]}' > "$PA/values.json"
  if "$PY" "$PD" fill "$OUT/form.pdf" "$PA/values.json" -o "$PA/filled.pdf" >/dev/null \
     && "$PY" "$PD" fields "$PA/filled.pdf" --json | grep -q '"name": "mode", "kind": "radio", "page": 1, "value": "Online"' \
     && "$PY" "$PD" fill "$OUT/form.pdf" "$PA/values.json" --flatten -o "$PA/flat.pdf" >/dev/null \
     && pdftotext "$PA/flat.pdf" - | grep -q "José" && pdftotext "$PA/flat.pdf" - | grep -q "Peña" \
     && pdftotext "$PA/flat.pdf" - | grep -q "Mérida" \
     && ! "$PY" "$PD" fields "$PA/flat.pdf" >/dev/null 2>&1; then
    ok "fill: fields with accents, a choice, a radio button, text after a label, --flatten"; else fail "fill"; fi
  printf '{"nosuch": "x"}' > "$PA/bad.json"; printf '{"course": "Cooking"}' > "$PA/bad2.json"
  if ! "$PY" "$PD" fill "$OUT/form.pdf" "$PA/bad.json" -o "$PA/x.pdf" >/dev/null 2>&1 \
     && { "$PY" "$PD" fill "$OUT/form.pdf" "$PA/bad2.json" -o "$PA/x.pdf" --json || true; } | grep -q "Applied statistics"; then
    ok "fill: unknown field and impossible option explained"; else fail "fill errors"; fi
  # A PDF without fields: lines with positions, a grid image, text at a label
  if "$PY" "$PD" words "$OUT/letter.pdf" --json | grep -q '"lines": \[{"text"' \
     && "$PY" "$PD" grid "$OUT/letter.pdf" -o "$PA/grid.png" >/dev/null && [[ -s "$PA/grid.png" ]]; then
    ok "words and grid"; else fail "words/grid"; fi
else
  echo "  - qpdf or Ghostscript is not installed; skipped"
fi

echo "== Scans and handwriting to LaTeX (scripts/transcribe.py)"
TR="$SK/scripts/transcribe.py"; TD="$OUT/transcribe"; rm -rf "$TD"; mkdir -p "$TD"
pdftoppm -r 80 -f 1 -l 1 -png -singlefile "$OUT/homework.pdf" "$TD/photo"
if "$PY" "$TR" prepare "$TD/photo.png" --profile notes -o "$TD/photo" --json > "$TD/f.json" \
   && grep -q '"batches": 1' "$TD/f.json" && grep -q '"with_text": 0' "$TD/f.json" \
   && [[ -f "$TD/photo/pages/p001.png" && -f "$TD/photo/main.tex" ]]; then ok "prepare from a photo"; else fail "prepare photo"; fi
np="$(pdfinfo "$OUT/report.pdf" | awk '/^Pages/{print $2}')"
if "$PY" "$TR" prepare "$OUT/report.pdf" --profile business --batch 2 --halves -o "$TD/rep" --json > "$TD/r.json" \
   && grep -q "\"batches\": $(( (np + 1) / 2 ))" "$TD/r.json" && grep -q "\"with_text\": $np" "$TD/r.json" \
   && [[ -f "$TD/rep/pages/p001a.png" && -f "$TD/rep/pages/p001b.png" && -f "$TD/rep/pages/p001.txt" ]]; then
  ok "prepare from a PDF: batches, halves and digital text"; else fail "prepare PDF"; fi
# Simulate the transcription of the first batch
cat > "$TD/rep/parts/batch-01.tex" <<'TEXEOF'
\originalpage{1}
\section{Summary}
The service handled \num{12400} requests in \doubtful{2025}, with an average
response time of \unreadable[4] hours.\transcribernote{Margin note.}
TEXEOF
"$PY" "$TR" status "$TD/rep" --json > "$TD/e.json"
if grep -q '"done": \[' "$TD/e.json" && grep -q '"batch-01"' "$TD/e.json" \
   && grep -q '"doubtful": 1' "$TD/e.json" && grep -q '"unreadable": 1' "$TD/e.json" \
   && grep -q '"batch": "batch-02"' "$TD/e.json"; then ok "status: done, pending and marks"; else fail "status"; fi
if "$PY" "$C" "$TD/rep/main.tex" --quiet \
   && pdftotext "$TD/rep/main.pdf" - | grep -q "Still to check: 1 doubtful readings" \
   && "$PY" "$C" "$TD/rep/main.tex" --define clean --name final --quiet \
   && ! pdftotext "$TD/rep/final.pdf" - | grep -q "Still to check\|Margin note"; then
  ok "working version with summary, and clean version"; else fail "build the transcription"; fi
if "$PY" "$SK/scripts/review.py" "$TD/rep/main.tex" --json | grep -q '"transcription_mark"'; then
  ok "review.py reports unresolved marks"; else fail "review.py marks"; fi

echo "== Mermaid, Graphviz and PlantUML diagrams (scripts/diagram.py)"
DG="$SK/scripts/diagram.py"; DX="$SK/examples/external-diagrams"; DD="$OUT/diagrams"; rm -rf "$DD"; mkdir -p "$DD"
if command -v dot >/dev/null; then
  "$PY" "$DG" "$DX/modules.dot" -o "$DD/modules.pdf" >/dev/null \
    && pdffonts "$DD/modules.pdf" | grep -q "LMRoman" && pdftotext "$DD/modules.pdf" - | grep -q "REST API" \
    && ok "Graphviz in Latin Modern" || fail "Graphviz"
else echo "  - graphviz is not installed; skipped"; fi
if command -v plantuml >/dev/null && command -v rsvg-convert >/dev/null; then
  "$PY" "$DG" "$DX/classes.puml" -o "$DD/classes.pdf" >/dev/null \
    && pdftotext "$DD/classes.pdf" - | grep -q "Invoice" && ok "PlantUML" || fail "PlantUML"
else echo "  - plantuml or rsvg-convert is not installed; skipped"; fi
if command -v mmdc >/dev/null; then
  "$PY" "$DG" "$DX/flow.mmd" -o "$DD/flow.pdf" >/dev/null \
    && pdftotext "$DD/flow.pdf" - | grep -q "Complete" && ok "Mermaid" || fail "Mermaid"
else echo "  - mermaid-cli (mmdc) is not installed; skipped"; fi
if ! "$PY" "$DG" "$ROOT/README.md" >/dev/null 2>&1; then ok "unknown extension rejected"; else fail "unknown extension"; fi
# \externaldiagram: compile.py builds missing PDFs, skips up-to-date ones,
# and a missing tool or file is a warning with a placeholder, not a failure.
mkdir -p "$DD/doc"; cp "$DX/modules.dot" "$DD/doc/"
cat > "$DD/doc/main.tex" <<'TEXEOF'
\documentclass{article}
\usepackage[language=en, color=green]{meowtex}
\usepackage{meowtex-diagrams}
\begin{document}
\externaldiagram{modules.dot}

\externaldiagram{missing.mmd}
\end{document}
TEXEOF
if command -v dot >/dev/null; then
  "$PY" "$C" "$DD/doc/main.tex" --json > "$DD/1.json"; "$PY" "$C" "$DD/doc/main.tex" --json > "$DD/2.json"
  if grep -q '"ok": true' "$DD/1.json" && grep -q 'modules.pdf' "$DD/1.json" \
     && grep -q '"type": "diagram"' "$DD/1.json" && ! grep -q '"diagrams"' "$DD/2.json" \
     && pdftotext "$DD/doc/main.pdf" - | grep -q "missing.mmd"; then
    ok "\\externaldiagram: builds, reuses and warns"; else fail "\\externaldiagram"; fi
fi

echo "== Reading long source PDFs (scripts/source.py)"
SO="$SK/scripts/source.py"; SD="$OUT/source"; rm -rf "$SD"; mkdir -p "$SD"
export MEOWTEX_CACHE="$SD/cache"
# Bookmarks: parts and chapters of the book template, with page ranges and cost.
if "$PY" "$SO" outline "$OUT/book.pdf" --json > "$SD/o.json" \
   && grep -q '"outline_source": "bookmarks"' "$SD/o.json" \
   && grep -q '"title": "Data and variables"' "$SD/o.json" && grep -q '"text_tokens"' "$SD/o.json" \
   && [[ "$(ls "$SD"/cache/sources/*/text.json | wc -l)" -eq 1 ]]; then ok "outline from bookmarks, text cached"; else fail "outline bookmarks"; fi
# The cache is used: a second call does not extract again.
stamp="$(stat -c %Y "$SD"/cache/sources/*/text.json)"; sleep 1
"$PY" "$SO" text "$OUT/book.pdf" --pages 11-12 -o "$SD/part.txt" >/dev/null
if [[ "$(stat -c %Y "$SD"/cache/sources/*/text.json)" == "$stamp" ]] && grep -q "=== page 11 ===" "$SD/part.txt" \
   && grep -q "=== page 12 ===" "$SD/part.txt" && ! grep -q "=== page 13 ===" "$SD/part.txt"; then
  ok "text by page range from the cache"; else fail "text by range"; fi
if "$PY" "$SO" find "$OUT/book.pdf" "STANDARD deviation" --json | grep -q '"page": 13'; then
  ok "find (case-insensitive)"; else fail "find"; fi
# Chunks follow chapters, split big parts into their chapters and never overlap.
"$PY" "$SO" chunks "$OUT/book.pdf" --max-tokens 120 --kind study --json > "$SD/c.json"
if "$PY" - "$SD/c.json" <<'PYEOF'
import json, sys
d = json.load(open(sys.argv[1]))
seen = []
for c in d["chunks"]:
    a, b = map(int, c["pages"].split("-"))
    seen += range(a, b + 1)
    assert c["notes_words"] > 0
assert seen == sorted(set(seen)) == list(range(1, seen[-1] + 1)), seen
assert len(d["chunks"]) > 1 and any("Data and variables" in c["title"] or "Types of variables" in c["title"] for c in d["chunks"])
PYEOF
then ok "chunks by chapter, contiguous"; else fail "chunks"; fi
if "$PY" "$SO" chunks "$OUT/book.pdf" | grep -q "no subagents needed"; then ok "small PDF: one chunk"; else fail "one chunk"; fi
# Without bookmarks: "Chapter N" headings, ignoring running heads; maths page found.
cat > "$SD/plain.tex" <<'TEXEOF'
\documentclass{book}
\usepackage{graphicx}
\newcommand\para{Heat flows from the hot body to the cold one; the entropy of an isolated system never decreases. }
\newcommand\page{\para\para\para\para\para\para\para\para\para\para\par}
\begin{document}
\chapter{Temperature}
\page\page\newpage\page
\chapter{Entropy}
\page\newpage\page
\[ \sum_{i=1}^{n} \alpha_i \le \int_0^\infty \beta(x)\,dx \pm \sqrt{\gamma} \neq \Delta \approx \Omega \]
\[ \alpha\beta\gamma\delta\leq\geq\infty\pm\times\in\forall\exists \]
\chapter{Engines}
Carnot engine efficiency.
\newpage
\includegraphics[width=\textwidth]{scan.png}
\end{document}
TEXEOF
pdftoppm -r 40 -f 1 -l 1 -png -singlefile "$OUT/report.pdf" "$SD/scan"
if (cd "$SD" && pdflatex -interaction=batchmode plain.tex >/dev/null 2>&1) \
   && "$PY" "$SO" outline "$SD/plain.pdf" --json > "$SD/p.json" \
   && grep -q '"outline_source": "headings"' "$SD/p.json" \
   && [[ "$(grep -o '"title": "Chapter' "$SD/p.json" | wc -l)" -eq 3 ]]; then ok "outline from headings"; else fail "outline headings"; fi
"$PY" "$SO" visual "$SD/plain.pdf" --json > "$SD/v.json"
last="$(pdfinfo "$SD/plain.pdf" | awk '/^Pages/{print $2}')"
if grep -q 'maths' "$SD/v.json" && grep -q "\"page\": $last" "$SD/v.json" && grep -q 'scanned' "$SD/v.json" \
   && ! grep -q '"page": 1,' "$SD/v.json"; then ok "visual: maths and image pages only"; else fail "visual"; fi
if "$PY" "$SO" render "$SD/plain.pdf" --pages "$last" --dpi 50 --json | grep -q "p$(printf %04d "$last").png"; then
  ok "render selected pages"; else fail "render"; fi
# Default lengths.
lj() { "$PY" "$SO" length --json "$@"; }
if lj --kind cheatsheet --pages 500 | grep -q '"max": 2' \
   && lj --kind executive --pages 30 | grep -q '"max": 1' \
   && lj --kind notes --pages 500 | grep -q '"min": 25' \
   && lj --kind study --pages 500 --chapters 20 | grep -q '"ask_if_unspecified": true' \
   && lj --kind cheatsheet --pages 500 | grep -q '"ask_if_unspecified": false' \
   && ! "$PY" "$SO" length --kind poem --pages 3 >/dev/null 2>&1; then ok "default lengths"; else fail "length"; fi
if "$PY" "$SO" cache --clear | grep -q "Cache cleared" && [[ -z "$(ls "$SD/cache/sources")" ]]; then
  ok "cache --clear"; else fail "cache --clear"; fi
unset MEOWTEX_CACHE

echo "== Export for Overleaf (scripts/export.py)"
EX="$OUT/export"; rm -rf "$EX"; mkdir -p "$EX"
"$SK/scripts/new.sh" thesis "$EX/thesis" --defaults >/dev/null
out="$("$PY" "$SK/scripts/export.py" "$EX/thesis/main.tex" --json)"
if [[ "$out" == *'"overleaf_compiler": "pdfLaTeX"'* ]] && unzip -q "$EX/thesis/main-overleaf.zip" -d "$EX/unzipped" \
   && [[ -f "$EX/unzipped/meowtex.sty" && -f "$EX/unzipped/references.bib" && ! -e "$EX/unzipped/.meowtex-aux" ]] \
   && [[ ! -f "$EX/unzipped/meowtex-cv.sty" ]]; then ok "zip with the packages used and the .bib only"; else fail "export zip: $out"; fi
# The zip compiles with a plain TeX installation that has never seen meowTeX
if ( cd "$EX/unzipped" && env -u TEXINPUTS pdflatex -interaction=nonstopmode main.tex >/dev/null \
     && biber main >/dev/null && env -u TEXINPUTS pdflatex -interaction=nonstopmode main.tex >/dev/null ) \
   && [[ -s "$EX/unzipped/main.pdf" ]]; then ok "exported thesis compiles on its own"; else fail "exported thesis compile"; fi
"$SK/scripts/new.sh" cv-ats "$EX/cv" --defaults >/dev/null
if "$PY" "$SK/scripts/export.py" "$EX/cv/main.tex" --dir "$EX/cv-dir" --json | grep -q '"dir"' \
   && [[ -f "$EX/cv-dir/meowtex-cv.sty" ]] && ! "$PY" "$SK/scripts/export.py" "$EX/cv/main.tex" --dir "$EX/cv-dir" >/dev/null 2>&1; then
  ok "--dir, and it refuses a folder that is not empty"; else fail "export --dir"; fi
"$SK/scripts/new.sh" exam "$EX/exam" --defaults >/dev/null
if "$PY" "$SK/scripts/export.py" "$EX/exam/main.tex" --define solutions >/dev/null \
   && unzip -p "$EX/exam/main-solutions-overleaf.zip" main.tex | head -1 | grep -q 'def\\solutions{}'; then
  ok "--define variant written into the main file"; else fail "export --define"; fi

echo "== Dependencies (scripts/doctor.py)"
DR="$SK/scripts/doctor.py"
if "$PY" "$DR" --json | grep -q '"ok": true'; then ok "core and citations installed"; else fail "doctor: $("$PY" "$DR")"; fi
NOTEX="$(mktemp -d)"; ln -s "$(command -v "$PY")" "$NOTEX/python3"
out="$(PATH="$NOTEX" python3 "$DR" --json)"
if [[ "$out" == *'"pdflatex": {"for": ["core"]'* && "$out" == *without_tex* && "$out" == *'"ok": false'* ]]; then
  ok "without TeX: what is missing, and the Overleaf way out"; else fail "doctor without TeX: $out"; fi
rm -rf "$NOTEX"
if "$PY" "$DR" --for nope >/dev/null 2>&1; [[ $? -eq 2 ]]; then ok "unknown workflow rejected"; else fail "doctor --for"; fi

echo "== Skill: the guides cited in SKILL.md exist"
missing=""
for g in $(grep -o "guides/[a-z0-9-]*\.md" "$SK/SKILL.md" | sort -u); do
  [[ -f "$SK/$g" ]] || missing="$missing $g"
done
if [[ -z "$missing" ]]; then ok "guides"; else fail "missing:$missing"; fi
# The person's folder is the working directory, so a bare scripts/ path fails.
if grep -n "python3 scripts/" "$SK/SKILL.md" "$SK"/guides/*.md; then
  fail "commands without <skill>/"; else ok "commands start with <skill>/"; fi
# The skill is read on every use: keep it short (details live in the guides).
size="$(wc -c < "$SK/SKILL.md")"
if [[ "$size" -le 16000 ]]; then ok "SKILL.md within budget ($size bytes)"; else fail "SKILL.md too long ($size > 16000 bytes)"; fi

echo "== Characters typed directly, code in slides"
UD="$OUT/unicode"; rm -rf "$UD"; mkdir -p "$UD"
if "$PY" "$C" "$ROOT/tests/unicode/symbols.tex" --output "$UD" --json >"$UD/symbols.json" \
   && "$PY" - "$UD" <<'PY'
import json, subprocess, sys
d = json.load(open(f"{sys.argv[1]}/symbols.json"))
assert d["ok"] and d["engine"] == "pdflatex", d
w = [x["text"] for x in d.get("warnings", []) if x["type"] == "glyph"]
assert len(w) == 1 and "1 characters" in w[0], d.get("warnings")      # only the emoji is missing
t = subprocess.run(["pdftotext", f"{sys.argv[1]}/symbols.pdf", "-"], capture_output=True, text=True).stdout
for x in ("≤", "≥", "→", "×", "°", "α", "✓", "✗", "Ana Smith, Joseph Miller", "100% safe"):
    assert x in t, (x, t)
PY
then ok "symbols with pdfLaTeX; a missing glyph is a warning"; else fail "unicode symbols"; fi
sed 's/{frame}{Plain frame}/{frame}[fragile]{Plain frame}/' "$ROOT/tests/review/slides.tex" > "$UD/slides.tex"
if "$PY" "$C" "$UD/slides.tex" --quiet; then ok "listings in fragile frames"; else fail "listings in Beamer"; fi

echo "== Automatic engine detection"
out="$("$PY" "$C" "$ROOT/tests/errors/unicode-cjk.tex" --json 2>/dev/null)"
if [[ "$out" == *"\"engine\": \"xelatex\""* ]]; then ok "CJK -> xelatex"; else fail "CJK -> xelatex"; fi

rm -rf "$ROOT"/tests/{errors,exam,unicode}/.meowtex-aux "$ROOT"/tests/errors/*.pdf
echo
if [[ $failures -eq 0 ]]; then echo "All tests passed."; else echo "$failures tests failed."; exit 1; fi
