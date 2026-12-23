# Installing meowTeX as a Claude skill

meowTeX is one skill: `SKILL.md` and the folders it uses. It needs Python 3
and a TeX distribution on the machine where Claude runs the scripts.
`scripts/doctor.py` says what is missing and how to install it.

## Claude Code

The repository is a plugin marketplace with one plugin (`.claude-plugin/`).
Install it with:

```bash
claude plugin marketplace add meoowly/meowtex
claude plugin install meowtex@meowtex
```

The same thing from inside a session is `/plugin marketplace add
meoowly/meowtex`, then `/plugin install meowtex@meowtex`.

To receive updates, run
`claude plugin marketplace update meowtex`.

Two other ways need no marketplace:

- **A local copy:** clone the repository and run `claude --plugin-dir
  /path/to/meowtex`.
- **A personal skill:** unzip `dist/meowtex.zip` (see below) into
  `~/.claude/skills/`, so that the file is `~/.claude/skills/meowtex/SKILL.md`.

Check that the skill loaded with `claude plugin details meowtex`, or ask for
"a CV in LaTeX".

## claude.ai and the desktop app

1. Download [`meowtex.zip`](https://github.com/meoowly/meowtex/releases/latest/download/meowtex.zip) from the latest release, or build it
   from a clone:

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

## Before publishing

- `scripts/test.sh` passes.
- `claude plugin validate .` passes with no warnings.
- `SKILL.md` stays under the 16 KB budget, which `test.sh` checks.
- The plugin icon is `.claude-plugin/icon.png` (1024 × 1024 PNG, which
  `test.sh` checks). Anthropic's plugin directory takes the icon only the
  first time the plugin is submitted, so settle it before submitting.
- Other assistants (Codex, Gemini…) read skills differently. That is a
  separate step.

### Going public

Making the repository public publishes its whole history, not only the
latest commit. Do these in order.

1. **Check the history.** Every commit should use the GitHub noreply
   address, and no file in any commit should hold a secret:

   ```bash
   git log --all --format='%an <%ae>' | sort -u
   git log --all -p | grep -nIiE '(api[_-]?key|secret|token|password) *[:=]'
   ```

2. **Version.** Set `version` in `.claude-plugin/plugin.json` to `1.0.0`.
   Claude Code compares it to offer updates.
3. **Branches.** Create `main` from `Dev` and make it the default branch
   (**Settings → General → Default branch**). Point the build badges of
   `README.md` and `README.es.md` at `branch=main`. Work goes on in `Dev`
   and reaches `main` through pull requests.
4. **Protect `main`** with a ruleset (**Settings → Rules → Rulesets**):
   pull requests only, one approving review, review from code owners
   (`.github/CODEOWNERS`), the "Build and test" check required, and no
   force pushes or deletion. GitHub does not let authors approve their own
   pull requests, so the maintainer merges their own work with the
   ruleset's bypass for repository admins.
5. **Actions** (**Settings → Actions → General**): keep GitHub's default
   of approving workflow runs for first-time contributors, and the default
   workflow permissions at "Read repository contents". The workflow uses
   no secrets, so runs from forks cannot leak anything. `build.yml` also asks for
   read-only access on its own.
6. **Security** (**Settings → Code security**): turn on private
   vulnerability reporting (used by `SECURITY.md`) and check that secret
   scanning, push protection and Dependabot alerts are on. GitHub turns
   the first two on for new public repositories, but a repository that
   was private may need them turned on by hand.
7. **Repository page:** a one-line description and topics (`latex`,
   `claude-skill`, `claude-code-plugin`, `pdf`, `cv`, `thesis`) under
   **About**; a social preview image (1280 × 640) under **Settings →
   General**; Wiki and Projects off if they are not used.
8. **Release:** the Release workflow publishes `meowtex.zip`, so that
   claude.ai users can download the skill instead of building it. See
   "Publishing a version" below.
9. **Visibility:** **Settings → General → Danger Zone → Change
   visibility → Public**.

Contributors work from forks, so nobody else needs write access.

After the change, check that the build badge shows and that the run on
`main` is green, and install the plugin from an account without access to
the private repository:
`claude plugin marketplace add meoowly/meowtex`.

### Publishing a version

Nobody tags or uploads anything by hand:

1. On `Dev`, run `scripts/release.py patch` (or `minor`, `major`, or an exact
   version). It sets the version in `.claude-plugin/plugin.json`, which Claude
   Code compares to offer updates, and drafts the notes in
   `.github/releases/v<version>.md` from the commits since the last version.
2. Rewrite the notes for the people who use meowTeX and delete the draft
   line. `test.sh` fails until that is done.
3. Merge the pull request into `main`.

Once "Build and test" passes on `main`, the Release workflow tags the merged
commit, builds `meowtex.zip` and publishes the release. A merge that leaves
the version as it is publishes nothing.
