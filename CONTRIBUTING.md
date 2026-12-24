# Contributing to meowTeX

Thanks for helping. meowTeX is a LaTeX toolkit and a skill for AI
assistants (Claude, Codex, Gemini CLI and others), so a change has to work
for two readers: the person compiling a document and the model reading
`SKILL.md`. These rules keep both working.

The skill is the folder `skills/meowtex/`: `SKILL.md`, `guides/`,
`scripts/`, `tex/`, `templates/`, `examples/` and `docs/reference.md`. Every
assistant installs that folder and nothing else, so what a document needs
goes there. The paths below are inside it unless they start with
`scripts/test.sh` or another file of the repository: `tests/`, `docs/`, and
the top-level `scripts/` (test, build, previews, package, assistants,
release) stay outside.

## Before you write code

- **Bug fixes:** open a pull request directly. Include the smallest `.tex`
  file or command that shows the bug.
- **New features, templates or scripts:** open a feature request first and
  wait for a reply. A large pull request with no prior issue may be closed,
  however good it is, if it does not fit the project.

## How to send a change

1. Fork the repository and create a branch in your fork from `main`.
2. Make the change, with a test (see below).
3. Run `scripts/test.sh` until it ends with "All tests passed."
   `skills/meowtex/scripts/doctor.py` lists what your machine needs to run it.
4. Open a pull request against `main` and fill in the template.

CI runs the same suite on every pull request. A maintainer has to approve
the first CI run of a new contributor. Every pull request needs a
maintainer's review before it is merged. Leave the version in
`.claude-plugin/plugin.json`, `plugin.json` and `gemini-extension.json`
alone: maintainers change it when they publish.

## Rules

**Language.** Everything in the repository is in English: code,
comments, script messages, templates, examples, commits and pull requests.
Documents themselves can be in any language. Per-language strings go in
`tex/meowtex-language.sty` and the matching tables in the other packages.

**Dependencies.**
- Scripts use the Python standard library only, and must run on Python 3.8.
- LaTeX packages must be in TeX Live.
- External tools (qpdf, poppler, Graphviz...) must be optional. The script
  should say what is missing, and `scripts/doctor.py` should know about it.

**Context budget.**
- `SKILL.md` is loaded into the assistant's context, and the suite fails if
  it goes over 16,000 bytes.
- A new feature gets at most one or two lines there. Put the detail in a
  guide under `guides/`, which the assistant reads only when it needs it.
- Script output for agents (`--json`) is one line without empty fields.
- Design each new workflow with the "Resource economy" rules in
  `guides/source-documents.md`.

**Any assistant.**
- Write `SKILL.md` and the guides for whatever model reads them: say what
  to do, not which tool of one product does it ("ask with a
  multiple-choice question if the interface has one"). The suite fails if a
  file of the skill names one assistant.
- `SKILL.md` keeps to the [Agent Skills](https://agentskills.io) format:
  only `name`, `description` and `license` in its front matter, and a
  description of at most 1024 characters.

**Tests.**
- Every new template is compiled by CI automatically: add a folder
  `skills/meowtex/templates/<name>/main.tex`.
- Every new script or option needs a check in `scripts/test.sh`, with any
  sample data under `tests/`.
- Do not skip or weaken a test to make the suite pass.

**Look.**
- Templates follow the house style: Latin Modern by default, the meowTeX
  palettes, and no logos or decoration.
- If you change something visible, run `scripts/previews.sh` and include
  the updated images.

**Privacy and safety.**
- Nothing may send a document or personal data to an outside service
  unless the person opts in, as with `grammar.py --public`.
- No feature may sign a document on the person's behalf, or remove a PDF
  password from a file that is not theirs.

**Originality.** Do not copy templates, guides or code from other LaTeX
skills or projects unless their license allows it and you say so in the
pull request.

**AI-assisted contributions** are welcome. You are responsible for every
line: read it, run the tests, and say in the pull request which tool you
used.

## Reporting security issues

See [SECURITY.md](SECURITY.md). Do not open a public issue for them.

## License

By contributing, you agree that your contribution is licensed under the
[MIT License](LICENSE).
