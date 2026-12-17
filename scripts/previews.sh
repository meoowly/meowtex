#!/usr/bin/env bash
# meowTeX · regenerates the template previews used by the README gallery.
#
# Usage:
#   scripts/previews.sh              # build every template, then render docs/img/<topic>/
#   scripts/previews.sh DIR          # reuse the PDFs already built in DIR
#
# Images are grouped by topic (academic, teaching, career, business,
# presentations) and rendered at a fixed width so the gallery stays even.
# Feature images (docs/img/features, docs/img/charts) are produced by their
# own examples and are not touched here.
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

if [[ ${#failures[@]} -gt 0 ]]; then
  echo "meowTeX: previews not generated: ${failures[*]}" >&2
  exit 1
fi
echo "meowTeX: ${#previews[@]} previews in $IMG"
