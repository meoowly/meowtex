#!/usr/bin/env bash
# meowTeX · packages the skill for Claude.
#
# Usage:
#   scripts/package.sh            # dist/meowtex.zip, to upload in claude.ai (Customize > Skills)
#   scripts/package.sh DIR        # the same zip in DIR
#
# The zip holds one folder, meowtex/, with SKILL.md at its top, and only
# what the skill uses: scripts, tex, templates, guides, examples and
# docs/reference.md. Tests, README images and the developer scripts stay
# out. Only files tracked by git are packed, as they are in the working
# tree, so commit or stage new files first.
#
# Claude Code does not need the zip: the repository is itself a plugin
# marketplace (.claude-plugin/), see docs/install.md.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/dist}"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

cd "$ROOT"
git ls-files -z -- SKILL.md LICENSE scripts tex templates guides examples docs/reference.md \
  | grep -zv -e '^scripts/test\.sh$' -e '^scripts/previews\.sh$' -e '^scripts/package\.sh$' \
      -e '^scripts/release\.py$' \
  | while IFS= read -r -d '' f; do
      [[ -f "$f" ]] || continue
      mkdir -p "$STAGE/meowtex/$(dirname "$f")"
      cp -p "$f" "$STAGE/meowtex/$f"
    done

name="$(sed -n 's/^name: *//p' SKILL.md | head -1)"
if [[ "$name" != "meowtex" ]]; then
  echo "meowTeX: SKILL.md must be named meowtex (found \"$name\")" >&2; exit 1
fi
rm -f "$OUT/meowtex.zip"
(cd "$STAGE" && python3 - "$OUT/meowtex.zip" <<'PY'
import os, sys, zipfile
with zipfile.ZipFile(sys.argv[1], "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for base, dirs, files in os.walk("meowtex"):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(base, f)
            z.write(p, p)
PY
)
count="$(python3 -c 'import sys,zipfile; print(len(zipfile.ZipFile(sys.argv[1]).namelist()))' "$OUT/meowtex.zip")"
size="$(du -h "$OUT/meowtex.zip" | cut -f1)"
echo "meowTeX: $OUT/meowtex.zip ($count files, $size)"
