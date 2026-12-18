# AISI mandates and activities browser

A static website for the AI Safety Institute Mandates and Activities Dataset. The home page is the demo-day poster as one scrolling story, where each figure stays in place while short steps highlight parts of it and every mark opens the quotes behind it. The Records and Data pages are lookup tools. The pages are plain HTML, CSS, and JavaScript. A short Python script builds them from the data.

## Build it and look at it

```bash
pip install -r requirements.txt
python build.py
python -m http.server -d _site 8000
```

Then open http://localhost:8000. You can also open `_site/index.html` directly in a browser, since every page works from disk.

## What lives where

| Path | What it is | When to edit it |
|---|---|---|
| `data/` | The 15 tables from `aisi_dataset_v1/data/`, unchanged | Replace the files when the dataset changes. Keep the same column names. |
| `status.toml` | The poster's text, its findings, the story's scrolling steps under `[story]`, the methods, and the AI disclosure | When the analysis moves. Words in `{braces}` are filled in from the data. |
| `docs/codebook.md` | The dataset codebook, shown on the codebook page and included in the download | When the codebook changes |
| `lib.py` | Loading and every derived table and number | Only to change what is computed |
| `build.py` | The pages, tables, and figures, written as HTML and SVG into `_site/` | Only to change what a page shows |
| `web/` | The stylesheet and the two scripts every page loads | Only to change the look, the scrolling steps, or how clicks behave |
| `_site/` | The built site. Not kept in git, since the build makes it. | Never by hand |

## Update the data

1. Copy the new CSVs over the ones in `data/`.
2. Edit `status.toml` if a finding or step changed, and update `version` and `data_as_of` under `[site]`.
3. Run `python build.py`. Every chart, table, and number in braces recomputes.

## Put it online (GitHub Pages, free)

1. Push this folder to GitHub.
2. In the repository's Settings, under Pages, set "Source" to "GitHub Actions". This is needed once.
3. Every push to `main` runs `.github/workflows/pages.yml`, which builds the site and publishes it at `https://<user>.github.io/<repository>/`.

A GitHub Pages site is public, even when the repository is private, unless the account is on GitHub Enterprise. To show the site to a few people first, send them the built `_site/` folder as a zip, or keep the repository's Pages setting off until the site is ready.

## Before making it public

- Check the disclosure wording in `status.toml`, especially which model made which codes.
- Add a license for the data (for example CC BY 4.0) to the data page and the repository.
- Add the Zenodo DOI to the data page once the dataset is published.
