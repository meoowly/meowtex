# Guide: preferences

Read this the first time the skill is used (no saved preferences) or when
the person asks to change their settings.

Check whether there are preferences:

```bash
python3 <skill>/scripts/preferences.py show --json
```

If `configured` is `false`, **before creating the first document** ask them
in a single round, with options to choose from (use a multiple-choice
question if the interface has one) and the recommendation marked. Ask in
the person's language:

| Key | Question | Options (recommended first) |
|---|---|---|
| `language` | Language of the documents | the language they write to you in; `en`, `es`, `es-mx` (Mexico and Latin America: decimal point), `pt`, `fr`, `de`… |
| `color` | Colour palette | `blue`; two-tone: `ocean`, `slate`, `teal`, `green`, `burgundy`, `earth`, `navy-gold`, `gray`; single hue: `blues`, `greens`, `wine` (crimson and wine), `plum` |
| `font` | Font | `lmodern` (Latin Modern), `termes` (Times-like), `pagella` (Palatino-like), `heros` (sans serif) |
| `paper` | Paper | `a4`; `letter` in the US, Canada, Mexico and the Philippines |
| `citations` | Default citation style | `apa`, `ieee`, `vancouver`, `chicago`, `iso690`, `harvard`, `numeric` |
| `cv_color` | CV palette | `ocean` or another one from the list |

They can answer "the usual" or skip questions: leave those keys unsaved.
Save what they answer and confirm it in one line:

```bash
python3 <skill>/scripts/preferences.py set language=es color=wine paper=a4 citations=apa
```

Then:

- `new.sh` writes the preferences into the template it copies (language,
  font, palette, paper and citation style). The templates are written in
  English: when the document is in another language, replace their sample
  text with the person's content in that language. Templates with a fixed
  format keep it: `apa` keeps Times and letter paper, `cv-ats-en` keeps US English and
  letter paper.
- If you write a document without a template, take from the preferences
  the `\usepackage[...]{meowtex}` options the request does not set.
- `chart.py` and `table.py` use their language; `compile.py` uses `engine`
  if it is saved.
- What the person asks for in a message ("in English this time", "in
  green") applies only to that document. If they say they **always** want
  it that way, update it with `preferences.py set key=value`.
- Project preferences (for example, a team that always uses IEEE):
  `preferences.py set citations=ieee --project <folder>` creates
  `<folder>/meowtex.json`, which overrides the personal ones in that folder.
- If the environment does not keep files between conversations, the
  preferences are not kept from one time to the next: tell the person and,
  if you have memory across conversations, remember them there and pass
  them with `set` at the start.
