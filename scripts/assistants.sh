#!/usr/bin/env bash
# meowTeX · installs the skill with each assistant's own tools and checks
# that the assistant finds it.
#
# Usage:
#   scripts/assistants.sh                  # every assistant
#   scripts/assistants.sh codex gemini     # only these (codex, gemini, claude, skills)
#
# Everything is installed in a throwaway home under build/assistants, so your
# own configuration is not touched, and no model is called: no account or
# API key is needed. A tool that is not on the PATH is run with npx, which
# downloads its latest version; that is why this is not part of test.sh.
# Run it before a release and when one of these tools changes how it reads
# skills, and update "What was tested" in docs/install.md.
#
# Only committed or staged files are installed, as with package.sh.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${MEOW_OUT:-$ROOT/build}/assistants"
failures=0
ok()   { echo "  ✓ $1"; }
fail() { echo "  ✗ $1"; failures=$((failures+1)); }

wanted=("$@"); [[ ${#wanted[@]} -eq 0 ]] && wanted=(claude codex gemini skills)
want() { local w; for w in "${wanted[@]}"; do [[ "$w" == "$1" ]] && return 0; done; return 1; }

# run COMMAND PACKAGE ARGS...: the installed tool, or the package with npx
run() {
  local cmd="$1" pkg="$2"; shift 2
  if type -P "$cmd" >/dev/null 2>&1; then command "$cmd" "$@"; else npx -y "$pkg" "$@"; fi
}
# A home of its own for each assistant, so that one install cannot hide
# another's failure.
home() { local h="$WORK/home-$1"; mkdir -p "$h/project"; echo "$h"; }

chmod -R u+w "$WORK" 2>/dev/null; rm -rf "$WORK"; mkdir -p "$WORK/repo"
# The repository as GitHub would serve it: tracked files only.
(cd "$ROOT" && git ls-files -z | while IFS= read -r -d '' f; do
   [[ -f "$f" ]] || continue
   mkdir -p "$WORK/repo/$(dirname "$f")"; cp -p "$f" "$WORK/repo/$f"
 done)
REPO="$WORK/repo"
SKILL="$REPO/skills/meowtex"
"$ROOT/scripts/package.sh" "$WORK/dist" >/dev/null || { echo "package.sh failed" >&2; exit 1; }

if want claude; then
  echo "== Claude Code: $(HOME="$(home claude)" run claude @anthropic-ai/claude-code --version 2>/dev/null | tail -1)"
  H="$(home claude)"
  out="$(cd "$REPO" && HOME="$H" run claude @anthropic-ai/claude-code plugin validate . 2>&1)"
  if [[ "$out" == *"Validation passed"* && "$out" == *"meowtex:meowtex"* ]]; then
    ok "plugin validate passes and lists the skill"; else fail "claude plugin validate"; echo "$out" | tail -8; fi
fi

if want codex; then
  echo "== Codex: $(HOME="$(home codex)" run codex @openai/codex --version 2>/dev/null | tail -1)"
  H="$(home codex)"; (cd "$H/project" && git init -q .)
  cdx() { (cd "$H/project" && HOME="$H" run codex @openai/codex "$@" 2>/dev/null); }
  # What Codex would send the model, without sending it: the skill list is in it.
  if cdx plugin marketplace add "$REPO" >/dev/null && cdx plugin add meowtex@meowtex >/dev/null \
     && cdx debug prompt-input hi | grep -q 'meowtex:meowtex: .*skills/meowtex/SKILL.md'; then
    ok "plugin: the model is told about meowtex:meowtex"; else fail "codex plugin"; fi
  cdx plugin remove meowtex@meowtex >/dev/null
  mkdir -p "$H/.agents/skills" && cp -R "$SKILL" "$H/.agents/skills/meowtex"
  # Codex adds the plugin's name because this home is inside the repository.
  if cdx debug prompt-input hi | grep -qE -- '- (meowtex:)?meowtex: .*meowtex/SKILL.md'; then
    ok "~/.agents/skills: the model is told about meowtex"; else fail "codex personal skill"; fi
fi

if want gemini; then
  echo "== Gemini CLI: $(HOME="$(home gemini)" run gemini @google/gemini-cli --version 2>/dev/null | tail -1)"
  H="$(home gemini)"
  gmn() { (cd "$H/project" && HOME="$H" run gemini @google/gemini-cli "$@" 2>&1); }
  # The extension as a release serves it: the archive named after a platform.
  mkdir -p "$WORK/extension" && tar xzf "$WORK/dist/linux.meowtex.tar.gz" -C "$WORK/extension"
  echo y | gmn extensions install "$WORK/extension" --consent >/dev/null
  if gmn skills list | grep -A2 '^meowtex \[Enabled\]' | grep -q 'extensions/meowtex/skills/meowtex/SKILL.md'; then
    ok "extension: the skill is listed and enabled"; else fail "gemini extension"; fi
  gmn extensions uninstall meowtex >/dev/null
  gmn skills install "$SKILL" --consent >/dev/null
  if gmn skills list | grep -A2 '^meowtex \[Enabled\]' | grep -q '\.gemini/skills/meowtex/SKILL.md'; then
    ok "skills install: the skill is listed and enabled"; else fail "gemini skills install"; fi
fi

if want skills; then
  echo "== skills installer: $(HOME="$(home skills)" run skills skills --version 2>/dev/null | tail -1)"
  H="$(home skills)"
  (cd "$H/project" && HOME="$H" run skills skills add "$REPO" -g -y --copy \
     -a codex -a gemini-cli -a cursor -a github-copilot -a claude-code >/dev/null 2>&1)
  good=1
  for d in "$H/.agents/skills/meowtex" "$H/.claude/skills/meowtex"; do
    [[ -f "$d/SKILL.md" && -f "$d/scripts/compile.py" && ! -e "$d/tests" && ! -e "$d/README.md" ]] || good=0
  done
  if [[ $good -eq 1 ]]; then ok "installs the skill folder, and only it, for five assistants"; else fail "skills add"; fi
fi

echo
if [[ $failures -eq 0 ]]; then echo "Every assistant finds the skill."; else echo "$failures check(s) failed."; exit 1; fi
