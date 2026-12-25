# Privacy

meowTeX is a set of instructions, scripts and LaTeX files that an AI
assistant runs on your computer or in its own sandbox. It has no server, no
account, no analytics and no telemetry. The maintainers receive nothing
about you, your documents or how you use it.

## What leaves the machine

Only these actions use the network, and only when a request needs them:

| Action | Sent to | What is sent |
|---|---|---|
| Looking up a reference by its DOI (`doi.py`) | doi.org and, if that fails, api.crossref.org | The DOI. An email address only if you set one (`--email` or `MEOW_MAILTO`), and only to Crossref |
| Converting a document that links to pictures on the web (`convert.py`) | The sites that host those pictures | A normal download request for each picture |
| Checking spelling and grammar on the public server (`grammar.py --public`) | api.languagetool.org | The text of the document. Never by default: the assistant is told to use it only if you agree and the document is not confidential |
| Drawing a Mermaid diagram without `mmdc` installed (`diagram.py`) | The npm registry | A download request for a fixed version of mermaid-cli. The diagram is drawn locally |
| Getting a venue's official LaTeX style that TeX Live lacks (NeurIPS) | The venue's site | A download request for the style file |
| Installing what is missing (`doctor.py --install`) | Your system's package servers | A download request for TeX and PDF tools |

Without `--public`, `grammar.py` talks to a LanguageTool server on your own
machine, or to the one you set with `--server` or `LANGUAGETOOL_URL`.
Importing from Zotero (`bib.py`) reads the Zotero program on your own
machine.

Those services have their own privacy policies. So does the assistant that
runs meowTeX: what you write to it and the files you give it are handled
under its terms, not these.

## What is stored

- Your documents stay in the folder where they are created.
- A cache on the same machine, in `~/.cache/meowtex` (or the folder set in
  `MEOWTEX_CACHE`), keeps the metadata of the DOIs you look up and the text
  and page images of the PDFs you ask to summarise, so that they are not
  fetched or read twice. `source.py cache --clear` empties the PDF part, and
  you can delete the whole folder at any time.
- If you save default preferences (language, font, colour, paper…), they
  are kept in `~/.config/meowtex/preferences.json`.

## Questions

Open an [issue](https://github.com/meoowly/meowtex/issues), or use the
private channel in [SECURITY.md](SECURITY.md) for anything sensitive.
