# Design guide

The site keeps the shape of AI 2027 and AI 2040: a reading column with a second column of figures beside it, a serif for reading, and charts that sit inside the argument. It's typeset like a research paper rather than built like a product, in Lenz's own brand from lenz.wiki and Half-baked Theories. That means cream paper, Spectral, Inter for small text, and one blue for links and data. The blue and the figure encodings are taken from Lenz's demo-day poster, so the site and the poster read as one piece of work.

Most of what makes a site look generated is components, so this one has almost none. There are no boxes, cards, badges, stat tiles, eyebrow labels, colored lead-ins, status dots, or pull-quote bars. Questions are numbered headings, answers are plain sentences, the second column is a margin with no box, and quotes are block quotations followed by a citation.

The visual reference is in `mockups/`. These are the source files of the design canvas Lenz reviews on claude.ai, so they don't render on their own in a browser. Read their markup instead. Every size, color, and spacing is written inline. `Header.html` and `Footer.html` are shared by every page. `Main.html` is the overview, `RQ3.html` is a research question page, and `Components.html` lists the tokens, the components, and what is not used. `Poster.html` is Lenz's poster, the source for the story and the figure encodings. Its numbers may be older than the data, so never copy a number from it. They use real numbers from the dataset.

## Page frame

Every page has exactly the same header, spacing, and footer. Build them once and call them from every page, so they can't drift.

| Part | Spec |
|---|---|
| Header | 72px tall, a 1px Rule line under it. "AI Safety Institutes" in Spectral 22/600 on the left, linking to the overview. Inter 15px links on the right: Overview, Mandates, Staff, Access, Why, Records, Data. The current page is underlined in blue. |
| Space under the header | 56px |
| Page title | Spectral 44/600, at most 860px wide. It's the only thing above the columns. |
| Space under the title | 40px, then the reading column (640px) and the margin column (up to 420px), 64px apart |
| Space above the footer | 96px |
| Footer | A 1px Rule line on top, then 32px above and 40px below. On the left, in Inter 13px muted, "AI Safety Institutes, version 1. Data as of October 31, 2026." and "By Jan Llenzl A. Dagohoy for SPAR 2026." with the name linking to lenz.wiki. On the right, blue links to Download the data, Methods, and Codebook. |

In Streamlit, use `st.navigation(pages, position="hidden")` and draw the header yourself, so it looks the same everywhere.

```python
def site_header(current: str) -> None:
    with st.container(key="site-header"):
        left, right = st.columns([1, 2], vertical_alignment="center")
        left.html('<p class="site-title"><a href="/">AI Safety Institutes</a></p>')
        with right:
            cols = st.columns(len(NAV_PAGES))
            for col, page in zip(cols, NAV_PAGES):
                col.page_link(page)   # no icons; style.css underlines the current page

def site_footer() -> None:
    st.html("""<footer class="site-footer">
      <div><p>AI Safety Institutes, version 1. Data as of October 31, 2026.</p>
      <p>By <a href="https://lenz.wiki/">Jan Llenzl A. Dagohoy</a> for SPAR 2026.</p></div>
      <nav><a href="/about">Download the data</a><a href="/about">Methods</a><a href="/about">Codebook</a></nav>
    </footer>""")
```

Every page function starts with `site_header("...")`, then `st.html('<h1 class="page-title">...</h1>')`, and ends with `site_footer()`. Take the version and data date from `status.toml` rather than typing them.

## Files to apply

| File | What to do with it |
|---|---|
| `streamlit_config.toml` | Copy over `.streamlit/config.toml`. Sets the colors, Spectral, radii, chart colors, and a minimal toolbar. Checked against Streamlit 1.68. |
| `style.css` | Inject once near the top of `app.py`, right after `st.set_page_config`. It loads Inter, hides Streamlit's demo chrome, and styles block quotations, the margin column, tables, and the methods rows. |

```python
st.html("<style>" + (lib.ROOT / "design" / "style.css").read_text(encoding="utf-8") + "</style>")
```

## Tokens

| Token | Hex | Use |
|---|---|---|
| Paper | `#FFFDF2` | Page background |
| Ink | `#1C1B19` | Text, table header rule, "released models" marks |
| Body | `#3D3A34` | Secondary prose |
| Muted | `#5F5B52` | Small text (6.6:1 on paper) |
| Rule | `#E6E0CC` | The rule under the header |
| Row | `#EFE9D6` | Table row lines |
| Blue | `#4C5EAF` | Links, "before release" marks, and the 2026 step of the year ramp (5.8:1 on paper) |
| Blue 2 | `#7783C6` | Data only, the 2025 step of the year ramp. Never text. |
| Blue 3 | `#A9B2DC` | Data only, the 2024 step of the year ramp. Never text. |
| Quiet | `#E4DFD2` | "Other activity" marks |

Type. Spectral 600 for headings, Spectral 400 for body at 19px with line height 1.7, and italic for hypotheses. Block quotations are a size smaller and indented. Inter only for navigation, tables, figure notes, and data-source lines. Reading column about 640 to 660px.

## Story and figures (from the poster)

The site tells the same story as Lenz's poster, "Do New AI Safety Institutes (AISIs) Follow the UK Model?", in the same order and with the same figure encodings. Someone who saw the poster should recognize every figure. The site adds what a poster can't hold, i.e., every record, every quote, and the methods.

The overview opens with the poster's lead paragraph, its five-event timeline of the UK's access (November 2023, June 2024, June 2026, July 2026, September 2026, each with an inline author-year citation), and the benchmark sentence. Then it lists the poster's six findings as numbered headings with a plain answer and a link. `mockups/Main.html` has the exact text.

| Poster section | Site page (nav label) | Page heading | Figures, as on the poster |
|---|---|---|---|
| 1. Mandates | Mandates | 1. Later units share most of the UK's mandate, except testing before release | Unit by function grid. Columns in the poster's order (Evaluate, Research, Cooperate, Support gov., Standards, Monitor, Innovation, Oversight). Four states (mandated and activity found, mandated and none found, activity only, neither) and a ring on the UK's Evaluate cell for "mandated to test before release". |
| 5. Legal powers | Mandates, second section | 5. The UK and US test before release without legal powers of their own | Three groups, i.e., soft unit with no powers found, soft unit with powers in a parent body, hard unit. Each lists its units and says how many test before release. |
| 2. Staff | Staff | 2. The UK has the most staff per function among units that report staff | Table of unit, staff, staff per mandated function, functions acted on (e.g., 7 of 7), and models tested. Mark secondary-source figures with an asterisk and a note. Budgets follow as a table with the "not comparable" note. |
| 3. Access and agreements | Access | 3. Only the UK and US have documented access to models before release | (a) The access timeline, one lane per unit across 2024 to 2026, stepping between None, Shared methods, Public models, and Before release. (b) The unit by developer agreement grid, each filled cell shaded by the year of the first agreement (2024 Blue 3, 2025 Blue 2, 2026 Blue) with a ring where that developer's model was tested before release. Then the developer statements as block quotations. |
| 4. Why | Why | 4. Why don't units outside the UK and US test before release? | The test of three conditions (early founding, developer agreements, Five Eyes). Then two labeled hypotheses, incomplete transfer (with the summit timeline of announcements against summits and Network meetings) and other goals (the Seoul Statement). |
| 6. What it means | Why, last section | 6. Sharing the UK's mandate has not brought access before release | Two short parts, "What this prevents" and "What could change it", as plain headed paragraphs. |
| Methods and limitations | Data | Data and methods | The poster's four method steps and its limitations, plus downloads and the codebook. |

Each page keeps the research question it answers as an italic line under the heading (e.g., "Question 3. How successful are later units by the UK model's measures?"), so the paper's three questions are still visible.

Every number is computed from `data/`, never copied from the poster. If a number on the site differs from the poster, the data wins, and the difference should be reported to Lenz rather than matched.

Restyle the poster's figures into the site's look. Use Spectral and Inter rather than the poster's Newsreader and Manrope, the site's paper rather than the poster's beige panels, no numbered badges, and no arrow-shaped step labels.

## Data colors

| Meaning | Mark |
|---|---|
| Before release | Blue |
| Year of first agreement | Blue 3 (2024), Blue 2 (2025), Blue (2026) |
| Mandated to test before release, or tested before release | A 1.5px Ink ring around the mark |
| Public models | Ink |
| Methods only | Ink outline |
| Other activity | Quiet |
| No counted records | Rule-colored outline |

Color appears only in charts. Tables use words, not colored dots. Every chart has a legend and real axes or values. For the access figure, follow the poster's access timeline (one lane per unit), not the older unit by quarter grid still drawn in `RQ3.html`.

## Components

| Component | Look | Streamlit |
|---|---|---|
| Numbered question | The question as a numbered heading ("1. Did later governments copy the UK model?"), then one paragraph that answers it in plain words and ends with a specific link ("See the mandate evidence.") | `st.subheader`, then `st.markdown`. Each link's text names its evidence, so no two links read the same. |
| Margin column | A small Spectral heading, one sentence, then a plain table and a source line. No box, no uppercase label. | Two columns `[3, 2]`. The right one is `st.container(key="margin")` holding `st.markdown` and `st.table`. |
| Figure | A title stating the finding, an Inter line on the encoding, the chart with a legend, then "Data source" | `st.subheader`, `<p class="note">`, the Altair chart, `<p class="source">` |
| Block quotation | A lead-in sentence in the text, then the exact quote indented, a size smaller, with no quote marks or bar, ending with a citation link such as "(OpenAI, 2025b)" | A markdown `>` blockquote. The citation is a markdown link at its end. |
| More records | A plain text link that opens the rest | `st.expander` styled flat |
| Table | Ink rule under the header, light row lines | `st.table` |

## Remove from the current app

- The `icon=` on every `st.Page` and `st.page_link`, and the sidebar caption
- The yellow `st.warning` banner. Its content becomes one plain sentence in the intro.
- `st.metric` rows and every `help=`. Put the counts in the intro prose instead.
- `st.badge` and any colored verdict text. Answer each question in plain words.
- Every `st.container(border=True)`
- `st.segmented_control` filters on the research question pages. Keep filters only on the records page.
- Arrows ("→", "↗"), middle dots, and pipes in links and metadata
- Charts without axes, and pip grids. Use the small tables in `RQ3.html` instead.
- Any number shown twice on the same screen

## Rules

- No boxes, cards, badges, or tiles anywhere.
- No uppercase labels and no small lines above headings.
- Blue only for links and for one meaning in charts.
- Figure titles state an observation the data supports, never intent. Hypotheses are labeled as hypotheses.
- The site's own text uses no em dashes and no colons in prose.
