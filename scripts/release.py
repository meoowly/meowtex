#!/usr/bin/env python3
"""meowTeX · prepares a new version for publishing.

Usage:
  scripts/release.py patch            # 1.0.0 -> 1.0.1 (fixes)
  scripts/release.py minor            # 1.0.0 -> 1.1.0 (new features)
  scripts/release.py major            # 1.0.0 -> 2.0.0 (breaking changes)
  scripts/release.py 1.2.0            # that exact version
  scripts/release.py --check          # is the current version ready to publish?

It sets the version in the three manifests (.claude-plugin/plugin.json for
Claude Code, plugin.json for Codex and other Agent Plugins clients,
gemini-extension.json for Gemini CLI) and drafts
.github/releases/v<version>.md with the commits since the last version.
Rewrite the draft for the people who use meowTeX and delete its first line:
--check, which test.sh runs, fails while that line is there.

Nothing is published from here. The Release workflow publishes the version
when the change reaches main and its tests pass.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DRAFT = "<!-- DRAFT: rewrite these notes for users, then delete this line. -->"
OTHER_MANIFESTS = ("plugin.json", "gemini-extension.json")
VERSION = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")


def die(message):
    sys.exit(f"meowTeX: {message}")


def parse(version):
    match = VERSION.fullmatch(version)
    if not match:
        die(f'"{version}" is not a version such as 1.2.0')
    return tuple(int(n) for n in match.groups())


def next_version(current, step):
    major, minor, patch = parse(current)
    if step == "major":
        return f"{major + 1}.0.0"
    if step == "minor":
        return f"{major}.{minor + 1}.0"
    if step == "patch":
        return f"{major}.{minor}.{patch + 1}"
    if parse(step) <= (major, minor, patch):
        die(f"{step} is not newer than the current version, {current}")
    return step


def commits_since(root, tag):
    """Subjects of the commits after the tag, oldest first."""
    result = subprocess.run(
        ["git", "-C", str(root), "log", "--no-merges", "--reverse", "--format=%s", f"{tag}..HEAD"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    if result.returncode:
        die(f"cannot list the commits since {tag}; run: git fetch origin --tags")
    return result.stdout.splitlines()


def check(notes, version):
    if not notes.is_file():
        die(f"version {version} has no notes in {notes}")
    text = notes.read_text(encoding="utf-8")
    if DRAFT in text or not text.strip():
        die(f"the notes in {notes} are still a draft")
    print(f"meowTeX: {version} is ready to publish")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("step", nargs="?", metavar="patch|minor|major|X.Y.Z")
    what.add_argument("--check", action="store_true",
                      help="check that the current version has finished notes")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args()

    plugin = args.root / ".claude-plugin" / "plugin.json"
    releases = args.root / ".github" / "releases"
    text = plugin.read_text(encoding="utf-8")
    current = json.loads(text)["version"]
    if args.check:
        parse(current)
        return check(releases / f"v{current}.md", current)

    version = next_version(current, args.step)
    notes = releases / f"v{version}.md"
    if notes.exists():
        die(f"{notes} already exists")
    subjects = commits_since(args.root, f"v{current}")
    if not subjects:
        die(f"there are no commits since v{current}")

    # Only the version changes, so that each file keeps its layout. The
    # other manifests follow Claude Code's, which the Release workflow reads.
    for manifest in [plugin] + [args.root / name for name in OTHER_MANIFESTS]:
        if manifest.is_file():
            manifest.write_text(
                re.sub(r'("version"\s*:\s*")[^"]*', rf"\g<1>{version}",
                       manifest.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    releases.mkdir(parents=True, exist_ok=True)
    notes.write_text("\n".join([DRAFT, ""] + [f"- {s}" for s in subjects]) + "\n", encoding="utf-8")
    print(f"meowTeX: {current} -> {version}")
    print(f"Next: rewrite {notes}, then merge the change into main.")


if __name__ == "__main__":
    main()
