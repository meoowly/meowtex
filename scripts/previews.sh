#!/usr/bin/env bash
# meowTeX · regenerates the template previews used by the README gallery.
#
# Usage:
#   scripts/previews.sh              # build every template, then render docs/img/<topic>/
#   scripts/previews.sh DIR          # reuse the PDFs already built in DIR
#
# Images are grouped by topic (academic, teaching, career, business,
# presentations) and rendered at a fixed width so the gallery stays even.
# Chart previews (docs/img/charts) are cut from examples/charts/generated,
# one image per chart, and the palette sheets and the feature images come
# from the other examples.
#
# The images are lossless WebP, so they weigh about as much as a PNG of a
# third of the width. Widths are 8 times the size the README shows (4 times
# for the features and palettes): they can be read when opened, and thin
# rules survive in the thumbnail because browsers halve images exactly.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SK="$ROOT/skills/meowtex"
IMG="$ROOT/docs/img"

for tool in "pdftoppm poppler-utils" "cwebp webp" "convert imagemagick"; do
  read -r cmd package <<<"$tool"
  if ! command -v "$cmd" >/dev/null; then
    echo "meowTeX: $cmd ($package) is required" >&2; exit 1
  fi
done

WORK="$(mktemp -d)"; mkdir -p "$WORK/img/features"; trap 'rm -rf "$WORK"' EXIT

# render PDF PAGE WIDTH IMAGE: one page of a PDF, as a PNG in $WORK/img;
# they all become docs/img/IMAGE.webp at the end
render() {
  mkdir -p "$(dirname "$WORK/img/$4")"
  pdftoppm -f "$2" -l "$2" -png -singlefile -scale-to-x "$3" -scale-to-y -1 \
    "$1" "$WORK/img/$4" 2>/dev/null
}

if [[ $# -ge 1 ]]; then
  PDF="$1"
else
  PDF="$WORK/pdf"
  MEOW_OUT="$PDF" "$ROOT/scripts/build.sh" >/dev/null || exit 1
fi

# topic  image-name  pdf  page  width(px)
previews=(
  "academic report report 1 1360"
  "academic report-inside report 3 1360"
  "academic thesis thesis 1 1360"
  "academic thesis-chapter thesis 9 1360"
  "academic apa apa 1 1360"
  "academic ieee-article ieee-article 1 1360"
  "academic acm-article acm-article 1 1360"
  "academic lncs-paper lncs-paper 1 1360"
  "academic elsevier-article elsevier-article 1 1360"
  "academic neurips-paper neurips-paper 1 1360"
  "academic article-2col article-2col 1 1360"
  "academic lab-report lab-report 1 1360"
  "academic book book 1 1360"
  "academic book-chapter book 11 1360"
  "teaching exam exam 1 1360"
  "teaching exam-solutions exam-solutions 1 1360"
  "teaching homework homework 1 1360"
  "teaching notes notes 1 1360"
  "teaching cheatsheet cheatsheet 1 2720"
  "teaching cheatsheet-exam cheatsheet-exam 1 1360"
  "teaching refcard refcard 1 1360"
  "career cv cv 1 1360"
  "career cv-ats cv-ats 1 1360"
  "career cv-ats-junior cv-ats-junior 1 1360"
  "career cv-ats-en cv-ats-en 1 1360"
  "career cv-academic cv-academic 1 1360"
  "career cv-executive cv-executive 1 1360"
  "career cv-technical cv-technical 1 1360"
  "career cover-letter cover-letter 1 1360"
  "business letter letter 1 1360"
  "business invoice invoice 1 1360"
  "business one-pager one-pager 1 1360"
  "business form form 1 1360"
  "business certificate certificate 1 2720"
  "presentations presentation presentation 1 2720"
  "presentations presentation-blocks presentation 5 2720"
  "presentations poster poster 1 1360"
  "presentations poster-landscape poster-landscape 1 2720"
)

failures=()
for entry in "${previews[@]}"; do
  read -r topic name pdf page width <<<"$entry"
  src="$PDF/$pdf.pdf"
  if [[ ! -f "$src" ]]; then failures+=("$name"); continue; fi
  render "$src" "$page" "$width" "$topic/$name" || failures+=("$name")
done

# One page per chart: the preview package crops every tikzpicture.
charts=(bars stacked hbars combo lines area steps errors histogram boxplot
        scatter bubble heatmap pie donut radar)
src="$SK/examples/charts/generated"
CT="$WORK/charts"; mkdir -p "$CT"
{
  echo '\documentclass[11pt]{article}'
  echo '\usepackage[language=en]{meowtex}'
  echo '\usepackage{meowtex-charts}'
  echo '\usepackage[active,tightpage]{preview}'
  echo '\PreviewEnvironment{tikzpicture}'
  echo '\setlength\PreviewBorder{8pt}'
  echo '\begin{document}'
  for c in "${charts[@]}"; do echo "\\input{$src/$c}"; done
  echo '\end{document}'
} >"$CT/charts.tex"
if python3 "$SK/scripts/compile.py" "$CT/charts.tex" --output "$CT" --quiet; then
  for k in "${!charts[@]}"; do
    render "$CT/charts.pdf" $((k + 1)) 1600 "charts/${charts[$k]}" || failures+=("${charts[$k]}")
  done
else
  failures+=("charts")
fi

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
for entry in "${features[@]}"; do
  read -r name example env nth <<<"$entry"
  dir="$SK/examples/$example"; tmp="$dir/preview.tex"
  sed "s/^\\\\begin{document}/\\\\usepackage[active,tightpage]{preview}\\\\PreviewEnvironment{$env}\\\\setlength\\\\PreviewBorder{6pt}\\n\\\\begin{document}/" \
    "$dir/main.tex" >"$tmp"
  FT="$WORK/$name"
  if python3 "$SK/scripts/compile.py" "$tmp" --output "$FT" --name feature --quiet; then
    render "$FT/feature.pdf" "$nth" 1680 "features/$name" || failures+=("$name")
  else
    failures+=("$name")
  fi
  rm -f "$tmp"; rm -rf "$dir/.meowtex-aux"
done

# Palette sheets (two pages), trimmed
PT="$WORK/palettes"
if python3 "$SK/scripts/compile.py" "$SK/examples/palettes/main.tex" --output "$PT" --name palettes --quiet; then
  for page in 1 2; do
    name="palettes"; [[ $page == 2 ]] && name="palettes-shades"
    { pdftoppm -f $page -l $page -r 250 -png -singlefile "$PT/palettes.pdf" "$PT/p$page" &&
      convert "$PT/p$page.png" -trim -bordercolor white -border 40 -resize 1600x \
        "$WORK/img/features/$name.png"; } || failures+=("$name")
  done
else
  failures+=("palettes")
fi

# The same report in three languages: the top of each first page, side by side
LT="$WORK/languages"; strips=()
for lang in fr ru ar; do
  if python3 "$SK/scripts/compile.py" "$SK/examples/languages/$lang.tex" --output "$LT" --quiet &&
     pdftoppm -f 1 -l 1 -png -singlefile -scale-to-x 1000 -scale-to-y -1 "$LT/$lang.pdf" "$LT/$lang"; then
    strips+=("$LT/$lang.png")
  fi
done
{ [[ ${#strips[@]} -eq 3 ]] &&
  convert "${strips[@]}" -crop x726+0+0 +repage \
    \( -clone 0 \) \( -size 24x726 xc:'#C8C8C8' \) \( -clone 1 \) \( -clone 4 \) \( -clone 2 \) \
    -delete 0-2 +append "$WORK/img/features/languages.png"; } || failures+=("languages")

# Every image to lossless WebP, one process per CPU
export WORK IMG
(cd "$WORK/img" && find . -name '*.png' -print0) |
  xargs -0 -P "${MEOW_JOBS:-$(nproc 2>/dev/null || echo 2)}" -I{} bash -c '
    image="${1#./}"; image="${image%.png}"; mkdir -p "$(dirname "$IMG/$image")"
    cwebp -quiet -lossless -m 6 -q 100 "$WORK/img/$image.png" -o "$IMG/$image.webp"' _ {} ||
  failures+=("WebP conversion")

if [[ ${#failures[@]} -gt 0 ]]; then
  echo "meowTeX: previews not generated: ${failures[*]}" >&2
  exit 1
fi
echo "meowTeX: previews updated in $IMG"
