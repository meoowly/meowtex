# Installing meowTeX as a Claude skill

meowTeX is one skill: `SKILL.md` and the folders it uses. It needs Python 3
and a TeX distribution on the machine where Claude runs the scripts.
`scripts/doctor.py` says what is missing and how to install it.

## Claude Code

The repository is a plugin marketplace with one plugin (`.claude-plugin/`).
While the repository is private, anyone with read access to it on GitHub
can install it:

```bash
claude plugin marketplace add meoowly/meowtex
claude plugin install meowtex@meowtex
```

The same thing from inside a session is `/plugin marketplace add
meoowly/meowtex`, then `/plugin install meowtex@meowtex`.

For a private repository, Claude Code clones it with your git credentials,
for example `gh auth login` or an SSH key. To receive updates, run
`claude plugin marketplace update meowtex`.

Two other ways need no marketplace:

- **A local copy:** clone the repository and run `claude --plugin-dir
  /path/to/meowtex`.
- **A personal skill:** unzip `dist/meowtex.zip` (see below) into
  `~/.claude/skills/`, so that the file is `~/.claude/skills/meowtex/SKILL.md`.

Check that the skill loaded with `claude plugin details meowtex`, or ask for
"a CV in LaTeX".

## claude.ai and the desktop app

1. Build the zip:

   ```bash
   scripts/package.sh
   ```

   This writes `dist/meowtex.zip`, about 0.4 MB. It holds one folder,
   `meowtex/`, with only what the skill uses.
2. In claude.ai or the desktop app, upload the zip under **Customize →
   Skills** and turn the skill on.
3. Code execution must be on. The skill runs its Python scripts and TeX in
   Claude's sandbox.

The sandbox has no TeX Live by default. On the first document, Claude runs
`doctor.py --install`. The sandbox's network rules decide whether that
works.

Uploading the zip shares nothing. On Team and Enterprise plans, the skill
can be shared with people or with the organization from the same page.
Only do that once meowTeX is ready to be public.

## Before publishing

- `scripts/test.sh` passes.
- `claude plugin validate .` passes. It currently warns only that there is
  no icon, which matters only for Anthropic's plugin directory.
- `SKILL.md` stays under the 16 KB budget, which `test.sh` checks.
- Choose an icon if meowTeX goes to the plugin directory.
- Other assistants (Codex, Gemini…) read skills differently. That is a
  separate step.

### GitHub settings when the repository goes public

- Create `main` from `Dev`, make it the default branch, and point the README
  build badges at `branch=main`.
- Protect `main` with a ruleset: pull requests only, one approving review,
  review from code owners (`.github/CODEOWNERS`), and the "Build and test"
  check required. GitHub does not let authors approve their own pull
  requests, so the maintainer merges their own work with the ruleset's
  bypass for repository admins.
- Under **Settings → Actions → General**, require approval to run
  workflows for all outside collaborators.
- Under **Settings → Code security**, turn on private vulnerability
  reporting (used by `SECURITY.md`).
- Contributors work from forks, so nobody else needs write access.
