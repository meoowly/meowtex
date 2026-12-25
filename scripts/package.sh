#!/usr/bin/env bash
# meowTeX · packages the skill for the assistants that take an archive.
#
# Usage:
#   scripts/package.sh            # archives in dist/
#   scripts/package.sh DIR        # the same archives in DIR
#
# It writes:
#   meowtex.zip             the skill: one folder, meowtex/, with SKILL.md at
#                           its top. claude.ai takes it under Customize >
#                           Skills; any assistant that reads Agent Skills
#                           takes it unzipped in its skills folder
#                           (~/.agents/skills/, ~/.claude/skills/...).
#   linux.meowtex.tar.gz    the Gemini CLI extension: gemini-extension.json,
#   darwin.meowtex.tar.gz   LICENSE and skills/meowtex/. `gemini extensions
#   win32.meowtex.zip       install` picks the release asset named after the
#                           platform; the three hold the same files.
#   openai.meowtex.zip      the plugin for OpenAI's directory (ChatGPT and
#                           Codex), uploaded by hand in its portal:
#                           plugin.json, its icon, LICENSE and skills/meowtex/.
#
# Only the tracked files of skills/meowtex/ are packed, as they are in the
# working tree, so commit or stage new files first.
#
# Assistants that install from the repository (Claude Code and Codex
# plugins, `npx skills add`, `gemini skills install`) need no archive: see
# docs/install.md.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/dist}"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

cd "$ROOT"
name="$(sed -n 's/^name: *//p' skills/meowtex/SKILL.md | head -1)"
if [[ "$name" != "meowtex" ]]; then
  echo "meowTeX: SKILL.md must be named meowtex (found \"$name\")" >&2; exit 1
fi

# skill/meowtex/...: the skill alone. extension/...: the same skill inside
# a Gemini CLI extension.
mkdir -p "$STAGE/skill" "$STAGE/extension/skills" "$STAGE/openai/.claude-plugin"
git ls-files -z -- skills/meowtex \
  | while IFS= read -r -d '' f; do
      [[ -f "$f" ]] || continue
      mkdir -p "$STAGE/extension/$(dirname "$f")"
      cp -p "$f" "$STAGE/extension/$f"
    done
cp -Rp "$STAGE/extension/skills/meowtex" "$STAGE/skill/meowtex"
cp -p gemini-extension.json LICENSE "$STAGE/extension/"
cp -Rp "$STAGE/extension/skills" "$STAGE/openai/skills"
cp -p plugin.json LICENSE "$STAGE/openai/"
cp -p .claude-plugin/icon.png "$STAGE/openai/.claude-plugin/"   # where plugin.json points

rm -f "$OUT"/meowtex.zip "$OUT"/{linux,darwin}.meowtex.tar.gz "$OUT"/{win32,openai}.meowtex.zip
python3 - "$STAGE" "$OUT" <<'PY'
import os, sys, tarfile, zipfile

stage, out = sys.argv[1:3]

def files(top):
    for base, dirs, names in os.walk(top):
        dirs.sort()
        for n in sorted(names):
            path = os.path.join(base, n)
            yield path, os.path.relpath(path, top).replace(os.sep, "/")

def zipped(top, target):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path, name in files(top):
            z.write(path, name)

def tarred(top, target):
    with tarfile.open(target, "w:gz") as t:
        for path, name in files(top):
            t.add(path, name)

zipped(os.path.join(stage, "skill"), os.path.join(out, "meowtex.zip"))
zipped(os.path.join(stage, "openai"), os.path.join(out, "openai.meowtex.zip"))
extension = os.path.join(stage, "extension")
zipped(extension, os.path.join(out, "win32.meowtex.zip"))
for platform in ("linux", "darwin"):
    tarred(extension, os.path.join(out, f"{platform}.meowtex.tar.gz"))
PY
count="$(python3 -c 'import sys,zipfile; print(len(zipfile.ZipFile(sys.argv[1]).namelist()))' "$OUT/meowtex.zip")"
size="$(du -h "$OUT/meowtex.zip" | cut -f1)"
echo "meowTeX: $OUT/meowtex.zip ($count files, $size)"
echo "meowTeX: Gemini CLI extension in $OUT/{linux,darwin}.meowtex.tar.gz and win32.meowtex.zip"
echo "meowTeX: plugin for the OpenAI directory in $OUT/openai.meowtex.zip"
