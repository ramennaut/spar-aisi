# Context for Claude Code

## What this is

A static website (plain HTML, CSS, and JavaScript, built by a Python script) for the AI Safety Institute Mandates and Activities Dataset, version 1. It is part of Lenz Dagohoy's SPAR (Supervised Program for Alignment Research) project, mentored by Chris Schmitz. The paper is "Should Governments Keep Building AI Safety Institutes?"

The dataset compares what ten government AI units are mandated to do with what they have publicly documented doing, up to October 31, 2026. The units are the UK, US, EU AI Office, Japan, Singapore, Canada, Korea, France, Australia, and Germany. Kenya is in the data with `in_scope = false`.

## Why the site exists and what it must not become

Chris is not a fan of "slop websites." A site is worth building only if its structure adds value for the reader. For this project that structure is the demo-day poster's story, which answers the three research questions. The home page is the poster as one scrolling story, and every figure on it opens the evidence behind it.

- RQ1. Did later governments copy the UK model?
- RQ2. How much are governments investing in their units?
- RQ3. How successful are later units by the measures of the UK model?

Keep it the poster's story plus lookup tools (Records, Data). Do not add headline findings, generic dashboards, or charts that a static PDF figure would show just as well. Every chart or table should let the reader reach the verbatim quote and source behind it.

Chris said AI-made codes and translations are fine as long as they are disclosed. The disclosure lives in `status.toml` and must stay specific (which model, what a human checked).

## How the code is organized

- `data/` holds the 15 dataset tables, unchanged from `aisi_dataset_v1/data/`. Updating the site means replacing these files with ones that have the same columns.
- `status.toml` holds the site's text, including the poster's findings, the story's scrolling steps (`[story]`), the methods, and the AI disclosure. Words in `{braces}` are filled from `metrics()` in `lib.py`.
- `lib.py` loads the data and computes every derived table and number. Put new computations here, not in `build.py`.
- `build.py` writes the pages into `_site/` as HTML, with the figures drawn as SVG. The home page is the poster story. The other pages are records, data, and codebook. The quotes behind each figure go into the page as JSON.
- `web/` holds the one stylesheet and two scripts. `site.js` runs the scrolling steps (each step's focus highlights marks), opens the quotes behind a clicked mark in a drawer, and keeps the open mark in the URL. `records.js` filters the records page.
- `_site/` is the built site. It is not in git. `.github/workflows/pages.yml` builds and publishes it to GitHub Pages on every push to `main`.
- `docs/codebook.md` is the dataset codebook.

Build with `python build.py`, then preview with `python -m http.server -d _site 8000` or open `_site/index.html`. Rebuild after any change to `data/`, `status.toml`, `lib.py`, `build.py`, or `web/`. The site uses no framework and no chart library. Keep it that way.

## Design

The visual design is in `design/`. Read `design/DESIGN.md` first. It explains the tokens, components, and page layouts. `design/mockups/` has the visual reference as HTML. `web/style.css` applies the design. The site is a website version of Lenz's demo-day poster, in its look (Newsreader and Manrope, beige numbered panels, blue arrow method steps), story, and figure encodings. Follow the design's rules when changing the look, and don't add colors, gradients, or decoration beyond the poster's. The "Story and figures (from the poster)" section of `design/DESIGN.md` maps each poster section to a part of the story page.

## Numbers that should match the paper

372 counted mandate passages of 484. 314 counted activity records of 347. 26 counted records of testing unreleased models (UK 18, US 7, Australia 1 from a secondary source). Activity matches 57 of 62 mandated unit and function pairs. 21 bilateral unit and developer agreement pairs, 13 new in 2026. If a change moves these numbers, say so.

## Data rules

- Every value is an ID, a fixed category, a number, a date, a URL, a name as written in the source, or exact text from the source. No researcher notes.
- Quotes are shown exactly as in the source. Never paraphrase or shorten a quote on the site.
- Do not invent or infer values that are not in the data.

## Writing style for anything on the site or in docs

- No em dashes. Avoid colons in prose.
- US spelling. Dates as Month D, YYYY (e.g., October 31, 2026).
- Short, direct sentences. Lay out the logic explicitly.
- Do not attribute what governments or companies intended, learned, or felt. State observations and leave them as observations.
- Do not overclaim. Label hypotheses as hypotheses and judgments as judgments.

## Plan and dates

- Tuesday, December 8. Show Chris the browser and disclosure. Confirm that the dataset, the browser, and the demo talk count as the SPAR output, with the paper later.
- Tuesday, December 15. Review with Chris.
- December 16 to 18. Publish the dataset to Zenodo (DOI), deploy the browser, finish slides.
- Saturday, December 19. SPAR demo day.

## Still to do before going public

- Check the disclosure wording in `status.toml`, including the model name.
- Add a data license (for example CC BY 4.0) to the Data page and the repository.
- Add the Zenodo DOI to the Data page once published.
- Turn on GitHub Pages (Settings, Pages, Source "GitHub Actions"). A Pages site is public even from a private repository, so share the built `_site/` folder privately first if needed.

## Later, not now

A narrative site in the style of AI 2027 or AI 2040 (a UK timeline told by date, and a page where readers filter unit designs by the conditions their government has) waits until the paper's discussion sections are settled.
