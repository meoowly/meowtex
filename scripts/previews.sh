#!/usr/bin/env bash
# meowTeX · regenerates the template previews used by the README gallery.
#
# Usage:
#   scripts/previews.sh              # build every template, then render docs/img/<topic>/
#   scripts/previews.sh DIR          # reuse the PDFs already built in DIR
#
# Images are grouped by topic (academic, teaching, career, business,
# presentations) and rendered at a fixed width so the gallery stays even.
# Chart previews (docs/img/charts, English in docs/img/charts/en) are cut
# from examples/charts/generated, one image per chart, and the palette
# sheets and the feature images come from the other examples, in Spanish
# (name.png) and English (name-en.png). Only features/languages.png is
# made by hand.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMG="$ROOT/docs/img"

if ! command -v pdftoppm >/dev/null; then
  echo "meowTeX: pdftoppm (poppler-utils) is required" >&2; exit 1
fi

if [[ $# -ge 1 ]]; then
  PDF="$1"
else
  PDF="$(mktemp -d)"
  MEOW_OUT="$PDF" "$ROOT/scripts/build.sh" >/dev/null || exit 1
fi

# topic  image-name  pdf  page  width(px)
previews=(
  "academic report report 1 500"
  "academic report-inside report 3 500"
  "academic thesis thesis 1 500"
  "academic thesis-chapter thesis 9 500"
  "academic apa apa 1 500"
  "academic ieee-article ieee-article 1 500"
  "academic article-2col article-2col 1 500"
  "academic lab-report lab-report 1 500"
  "academic book book 1 500"
  "academic book-chapter book 11 500"
  "teaching exam exam 1 500"
  "teaching exam-solutions exam-solutions 1 500"
  "teaching homework homework 1 500"
  "teaching notes notes 1 500"
  "teaching cheatsheet cheatsheet 1 700"
  "teaching cheatsheet-exam cheatsheet-exam 1 500"
  "teaching refcard refcard 1 500"
  "career cv cv 1 500"
  "career cv-ats cv-ats 1 500"
  "career cv-ats-junior cv-ats-junior 1 500"
  "career cv-ats-en cv-ats-en 1 500"
  "career cv-academic cv-academic 1 500"
  "career cover-letter cover-letter 1 500"
  "business letter letter 1 500"
  "business invoice invoice 1 500"
  "business one-pager one-pager 1 500"
  "business form form 1 500"
  "business certificate certificate 1 700"
  "presentations presentation presentation 1 700"
  "presentations presentation-blocks presentation 5 700"
  "presentations poster poster 1 500"
)

failures=()
for entry in "${previews[@]}"; do
  read -r topic name pdf page width <<<"$entry"
  src="$PDF/$pdf.pdf"
  if [[ ! -f "$src" ]]; then failures+=("$name"); continue; fi
  mkdir -p "$IMG/$topic"
  pdftoppm -f "$page" -l "$page" -png -singlefile -scale-to-x "$width" -scale-to-y -1 \
    "$src" "$IMG/$topic/$name" 2>/dev/null || failures+=("$name")
done

# One page per chart: the preview package crops every tikzpicture.
# Spanish charts go to docs/img/charts, English ones to docs/img/charts/en.
charts=(bars stacked hbars combo lines area steps errors histogram boxplot
        scatter bubble heatmap pie donut radar)
for lang in es en; do
  src="$ROOT/examples/charts/generated"; dst="$IMG/charts"
  [[ "$lang" == en ]] && src="$src/en" && dst="$dst/en"
  CT="$(mktemp -d)"
  {
    echo '\documentclass[11pt]{article}'
    echo "\\usepackage[language=$lang]{meowtex}"
    echo '\usepackage{meowtex-charts}'
    echo '\usepackage[active,tightpage]{preview}'
    echo '\PreviewEnvironment{tikzpicture}'
    echo '\setlength\PreviewBorder{8pt}'
    echo '\begin{document}'
    for c in "${charts[@]}"; do echo "\\input{$src/$c}"; done
    echo '\end{document}'
  } >"$CT/charts.tex"
  if python3 "$ROOT/scripts/compile.py" "$CT/charts.tex" --output "$CT" --quiet; then
    mkdir -p "$dst"
    for k in "${!charts[@]}"; do
      pdftoppm -f $((k + 1)) -l $((k + 1)) -png -singlefile -scale-to-x 560 -scale-to-y -1 \
        "$CT/charts.pdf" "$dst/${charts[$k]}" || failures+=("$lang/${charts[$k]}")
    done
  else
    failures+=("charts-$lang")
  fi
done

# Feature images: one environment of an example, cropped with the preview
# package (a temporary copy of the example gets it before \begin{document}).
# image  example  environment  occurrence
features=(
  "diagrams diagrams flowchart 1"
  "math math example 1"
  "code code code 1"
  "pseudocode code algorithmic 1"
  "external-diagrams external-diagrams figure 2"
)
for lang in es en; do
  for entry in "${features[@]}"; do
    read -r name example env nth <<<"$entry"
    f="main.tex"; out="$name"; [[ "$lang" == en ]] && f="main.en.tex" && out="$name-en"
    dir="$ROOT/examples/$example"; tmp="$dir/preview-$lang.tex"
    sed "s/^\\\\begin{document}/\\\\usepackage[active,tightpage]{preview}\\\\PreviewEnvironment{$env}\\\\setlength\\\\PreviewBorder{6pt}\\n\\\\begin{document}/" \
      "$dir/$f" >"$tmp"
    FT="$(mktemp -d)"
    if python3 "$ROOT/scripts/compile.py" "$tmp" --output "$FT" --name feature --quiet; then
      pdftoppm -f "$nth" -l "$nth" -png -singlefile -scale-to-x 840 -scale-to-y -1 \
        "$FT/feature.pdf" "$IMG/features/$out" || failures+=("$out")
    else
      failures+=("$out")
    fi
    rm -f "$tmp"; rm -rf "$dir/.meowtex-aux"
  done
done

# Palette sheets (two pages per language), trimmed with ImageMagick if present
if command -v convert >/dev/null; then
  for lang in es en; do
    f="main.tex"; suffix=""; [[ "$lang" == en ]] && f="main.en.tex" && suffix="-en"
    PT="$(mktemp -d)"
    if python3 "$ROOT/scripts/compile.py" "$ROOT/examples/palettes/$f" --output "$PT" --name palettes --quiet; then
      for page in 1 2; do
        name="palettes$suffix"; [[ $page == 2 ]] && name="palettes-shades$suffix"
        pdftoppm -f $page -l $page -r 110 -png -singlefile "$PT/palettes.pdf" "$PT/p$page"
        convert "$PT/p$page.png" -trim -bordercolor white -border 20 -resize 900x "$IMG/features/$name.png" \
          || failures+=("$name")
      done
    else
      failures+=("palettes-$lang")
    fi
  done
fi

if [[ ${#failures[@]} -gt 0 ]]; then
  echo "meowTeX: previews not generated: ${failures[*]}" >&2
  exit 1
fi
echo "meowTeX: previews updated in $IMG"
