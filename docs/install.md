# Installing meowTeX

meowTeX is one [Agent Skill](https://agentskills.io): the folder
[`skills/meowtex/`](../skills/meowtex/), with `SKILL.md`, its guides, scripts,
LaTeX packages and templates. Claude, Codex, Gemini CLI and the other
assistants that read Agent Skills all take that same folder. Only where it
goes and how it gets there changes.

| Assistant | Shortest way |
|---|---|
| [Claude Code](#claude-code) | `/plugin marketplace add meoowly/meowtex`, then `/plugin install meowtex@meowtex` |
| [claude.ai and the Claude desktop app](#claudeai-and-the-desktop-app) | upload `meowtex.zip` under **Customize → Skills** |
| [Codex (CLI, IDE extension, ChatGPT desktop app)](#codex-and-chatgpt) | `codex plugin marketplace add meoowly/meowtex`, then `codex plugin add meowtex@meowtex` |
| [Gemini CLI](#gemini-cli) | `gemini extensions install https://github.com/meoowly/meowtex` |
| [Cursor, GitHub Copilot, OpenCode and others](#any-other-assistant) | `npx skills add meoowly/meowtex` |

Whatever the assistant, the machine where it runs the scripts needs Python 3
and a TeX distribution. The skill checks this itself with
`scripts/doctor.py`, which says what is missing and how to install it.
Without TeX it still writes the document and hands it over as a zip that
compiles on Overleaf.

Install it one way per assistant. Installed twice (as a plugin and as a
personal skill, say), the assistant lists two skills with the same
instructions.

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
- **A personal skill:** unzip `meowtex.zip` (see below) into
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
   `meowtex/`, which is `skills/meowtex/` as it is in the repository.
2. In claude.ai or the desktop app, upload the zip under **Customize →
   Skills** and turn the skill on.
3. Code execution must be on. The skill runs its Python scripts and TeX in
   Claude's sandbox.

The sandbox has no TeX Live by default. On the first document, Claude runs
`doctor.py --install`. The sandbox's network rules decide whether that
works.

Uploading the zip shares nothing. On Team and Enterprise plans, the skill
can be shared with people or with the organization from the same page.

## Codex and ChatGPT

Codex reads the same marketplace as Claude Code, and the plugin manifest
`plugin.json` at the top of the repository:

```bash
codex plugin marketplace add meoowly/meowtex
codex plugin add meowtex@meowtex
```

The skill appears as `meowtex:meowtex`. Codex uses it on its own when a
request fits, or when you pick it with `$` or `/skills`. Update it with
`codex plugin marketplace upgrade`.

As a personal skill, without the plugin: unzip
[`meowtex.zip`](https://github.com/meoowly/meowtex/releases/latest/download/meowtex.zip)
into `~/.agents/skills/`, so that the file is
`~/.agents/skills/meowtex/SKILL.md`, and restart Codex. Inside one
repository, the folder is `.agents/skills/` at its root. You can also ask
Codex itself: "`$skill-installer` install
https://github.com/meoowly/meowtex/tree/main/skills/meowtex".

The CLI, the IDE extension and the ChatGPT desktop app share those folders
and plugins. ChatGPT on the web and on the phone take skills only inside a
plugin, from OpenAI's plugin directory or shared in a workspace, and
meowTeX has not been submitted to that directory yet. Where the sandbox has
no TeX, the skill writes the sources and the Overleaf zip, not the PDF.

## Gemini CLI

As an extension, which `gemini extensions update meowtex` keeps up to date:

```bash
gemini extensions install https://github.com/meoowly/meowtex
```

Or the skill alone:

```bash
gemini skills install https://github.com/meoowly/meowtex --path skills/meowtex
```

Add `--scope workspace` to keep it inside one project. `gemini skills list`
shows it, and so does `/skills` inside a session. Gemini asks before it
uses a skill for the first time in a session.

The extension that Gemini downloads is the release asset named after your
platform (`linux.meowtex.tar.gz`, `darwin.meowtex.tar.gz`,
`win32.meowtex.zip`). The three hold the same files: `gemini-extension.json`
and the skill.

## Any other assistant

Most coding assistants read Agent Skills from `.agents/skills/` in a project
and `~/.agents/skills/` for every project: GitHub Copilot, Cursor, OpenCode,
Codex and Gemini CLI among them. Two ways cover them:

- **The `skills` installer**, which knows where each assistant keeps its
  skills and asks which ones to install for:

  ```bash
  npx skills add meoowly/meowtex          # this project
  npx skills add meoowly/meowtex -g       # every project
  ```

  A recent GitHub CLI does the same with `gh skill install meoowly/meowtex
  meowtex`.
- **By hand:** unzip
  [`meowtex.zip`](https://github.com/meoowly/meowtex/releases/latest/download/meowtex.zip)
  in the assistant's skills folder. Its documentation names the folder;
  `~/.agents/skills/` is the usual one.

An assistant with no skills at all can still use meowTeX from a clone: tell
it to read `skills/meowtex/SKILL.md` and follow it. It needs to run shell
commands; to check its own work it also needs to see images, and without
that `scripts/qa.py` checks the layout as text.

## What was tested

Checked on 24 December 2026, on Linux, with `scripts/assistants.sh`, which
installs the skill with each tool in a throwaway home and needs no account:

| Assistant | Version | What was checked |
|---|---|---|
| Claude Code | 2.1.358 | `claude plugin validate .` passes and lists the skill |
| Codex CLI | 0.180.0 | plugin install and `~/.agents/skills/`: the skill is in the list Codex gives the model |
| Gemini CLI | 0.74.1 | extension install and `skills install`: `gemini skills list` shows it enabled |
| `skills` installer | 1.12.2 | installs the 1.6 MB skill folder for Codex, Gemini CLI, Cursor, Copilot and Claude Code |

These checks cover installing and discovery. The documents themselves are
tested with Claude; [open an issue](https://github.com/meoowly/meowtex/issues)
if another assistant trips on an instruction.

## Before publishing

- `scripts/test.sh` passes.
- `claude plugin validate .` passes with no warnings.
- `SKILL.md` stays under the 16 KB budget, which `test.sh` checks.
- The plugin icon is `.claude-plugin/icon.png` (1024 × 1024 PNG, which
  `test.sh` checks). Anthropic's plugin directory takes the icon only the
  first time the plugin is submitted, so settle it before submitting.
- The three manifests agree, which `test.sh` checks:
  `.claude-plugin/plugin.json` (Claude Code), `plugin.json` (Codex and
  other [Agent Plugins](https://agent-plugins.org) clients; it keeps the
  1.0.0 schema because Codex 0.180 refuses 1.1.0) and
  `gemini-extension.json` (Gemini CLI).
- Nothing in `skills/meowtex/` names one assistant, which `test.sh` checks:
  the same folder is installed for all of them.
- `scripts/assistants.sh` passes. It installs the skill with the current
  Claude Code, Codex, Gemini CLI and `skills` tools, which change how they
  read skills more often than meowTeX changes. Update the table under
  "What was tested" with the versions it prints.

### Directories and galleries

Each one is a step for the maintainer, done once:

- **Anthropic's plugin directory:** submit the repository from the
  developer portal ([claude.ai/directory/manage](https://claude.ai/directory/manage)),
  as a **Plugin bundle** that follows `main`. It scans every commit that
  reaches `main` and refuses a package launcher (`npx`, `uvx`) without an
  exact version, and anything sent to a service that the README does not
  mention: keep "What it runs and what it sends" and `PRIVACY.md` up to
  date.
- **Gemini CLI's extension gallery:** add the topic `gemini-cli-extension`
  to the repository (**About → Topics**). The gallery finds public
  repositories with that topic, a `gemini-extension.json` at the top and a
  tagged release, and lists them within a day or two.
- **OpenAI's plugin directory** (ChatGPT and Codex): submit the plugin from
  OpenAI's submission portal (**Skills only**), uploading
  `openai.meowtex.zip` from the latest release. The name, description,
  prompts, links and icon it shows come from
  `extensions.com.openai.interface` in `plugin.json`; the directory allows 30
  characters for the short description. Each new version is a new upload
  and another review.
- **skills.sh:** it lists a repository once people install it with `npx
  skills add`; there is nothing to submit.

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
   version). It sets the version in the three manifests, which the
   assistants compare to offer updates, and drafts the notes in
   `.github/releases/v<version>.md` from the commits since the last version.
2. Rewrite the notes for the people who use meowTeX and delete the draft
   line. `test.sh` fails until that is done.
3. Merge the pull request into `main`.

Once "Build and test" passes on `main`, the Release workflow tags the merged
commit, builds the archives (`meowtex.zip`, the three for Gemini CLI and
`openai.meowtex.zip`) and publishes the release. A merge that leaves
the version as it is publishes nothing.
