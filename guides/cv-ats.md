# Guide: ATS-friendly CVs

An ATS (*applicant tracking system*) turns the PDF into plain text and
splits it into fields: contact, experience, education, skills. If the text
comes out jumbled or with odd characters, the CV is discarded before a
person reads it. The `cv-ats*` templates already solve the technical side;
this guide is about the content.

## Steps

1. Choose the template with the table below, copy it with
   `<skill>/scripts/new.sh <template> <new-folder>` and fill it in with real data
   only. Ask for what is essential and missing: name, contact, experience.
2. Compile with `--preview --json` and run the checker:

   ```bash
   python3 <skill>/scripts/check_ats.py <folder>/main.pdf --json [--job posting.txt]
   ```
3. Fix what it marks as `error` or `warning`, go through
   [Before delivering](#before-delivering) and deliver.

## Choosing a template

| Situation | Template | Section order |
|---|---|---|
| Experienced professional | `cv-ats` | Profile → Experience → Education → Skills → Languages |
| Student or recent graduate | `cv-ats-junior` | Profile → Education → Projects → Experience → Skills |
| US or Canada, in English | `cv-ats-en` | Summary → Core Competencies → Experience → Education → Technical Skills |
| Director, executive, board member | `cv-executive` | Executive Summary → Selected Achievements → Competencies → Experience (with scope: team, budget, P&L) → Board Roles → Education |
| Software, data or other engineering role | `cv-technical` | Summary → Technical Skills → Selected Projects → Experience → Education → Certifications |
| To hand over in person | `cv` | Free, two-column layout (not ATS-friendly) |
| Teaching and research positions | `cv-academic` | No page limit (see [below](#academic-cv-and-cover-letter)) |
| Cover letter to go with the CV | `cover-letter` | Same header as the CV (see [below](#academic-cv-and-cover-letter)) |

The templates are in English; for a CV in another language, set
`language=` and write the content in that language. In the US and Canada: no photo, no date of birth, no
marital status, and letter paper (`paper=letter`). In Europe a photo is
optional; in an ATS CV, leave it out.

## Technical rules (already applied by `ats`)

- A single column, natural reading order.
- Extractable text: embedded fonts with a Unicode map, no ligatures.
- No icons, no layout tables, no text in images.
- Dates on every entry, in a consistent format (`01/2022 -- 03/2024` or
  `Jan 2022 -- Mar 2024`).

## Section titles

Use standard names; the ATS looks for them literally.

| es | en | pt | fr | de |
|---|---|---|---|---|
| Experiencia profesional | Experience | Experiência profissional | Expérience professionnelle | Berufserfahrung |
| Formación | Education | Formação | Formation | Ausbildung |
| Competencias | Skills | Competências | Compétences | Kenntnisse |
| Idiomas | Languages | Idiomas | Langues | Sprachen |
| Proyectos | Projects | Projetos | Projets | Projekte |
| Certificaciones | Certifications | Certificações | Certifications | Zertifikate |

Avoid creative titles ("My journey", "What I can do").

## Writing achievements

Each bullet: **action verb + what you did + measurable result**.

- Weak: "Responsible for the customer database".
- Good: "Migrated the customer database to PostgreSQL and cut query time by 40 %".

If the person gives no figures, do not invent them: ask about volume,
time frame, team or result, or leave the achievement without a figure.

## Keywords from a job posting

1. Compile and run `check_ats.py cv.pdf --job posting.txt --json`.
2. Look at `keywords.missing`.
3. Add **only those that are true** for that person, in the same form as in
   the posting (if it says "Power BI", write "Power BI").
4. Place them where they have context: in an achievement rather than a
   loose list.

Never add tools, degrees or experience the person does not have.

## Length

1 page up to about 5 years of experience; 2 at most after that. If it does
not fit: trim old bullets, merge short positions, remove obvious skills
("Microsoft Office", "teamwork").

## Before delivering

- [ ] `check_ats.py` without errors and a score ≥ 90.
- [ ] Full contact details: name, email, phone, city, LinkedIn if any.
- [ ] Every entry has dates.
- [ ] No sample text from the template left.
- [ ] Right page count in the preview.

## Academic CV and cover letter

- **`cv-academic`** is for teaching and research positions and calls: it
  has no page limit and the order is positions, education, publications,
  projects, teaching, talks and service. Put your name as it appears in
  publications with `\myname{Last, F.}` and it comes out in bold in each
  `\cvpub`. It is not for job portals with an ATS.
- **`cover-letter`** uses the same header and palette as the CV
  (`letterhead=cv`, `color=ocean`). One page, four paragraphs: the position
  and where you saw it, what you bring with one or two measurable results,
  why that company, and availability for an interview. Never invent
  achievements: use only those in the person's CV.
