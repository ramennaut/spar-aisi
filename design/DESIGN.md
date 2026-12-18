# Design guide

The site is a website version of Lenz's demo-day poster, "Do New AI Safety Institutes (AISIs) Follow the UK Model?" It has the poster's story, order, look, and figure encodings. Someone who saw the poster should recognize every part. The site adds what a poster can't hold, i.e., the quotes behind every mark, every record, and the methods.

The home page is the poster as one scrolling story. Each figure sits in a poster panel whose heading and figure pin to the screen while the reader scrolls. One white box beside the figure holds the text and morphs from step to step, and each step highlights the part of the figure it describes. Clicking any mark opens the exact quotes behind it. The Records and Data pages are lookup tools in the same look.

`mockups/Poster.html` is the visual reference. The other mockups date from an earlier design with Spectral and cream paper and are kept only for their text.

## Pages

| Page | Nav label | What it holds |
|---|---|---|
| `/` | Home | The poster as one story, sections 1 to 6, then the closing, the limitations, and the references with links to the other pages |
| `/records/` | Records | Every mandate passage and activity record, with filters kept in the URL |
| `/data/` | Data | Methods, how AI was used, what counts, the download, and a link to the codebook |
| `/codebook/` | (under Data) | `docs/codebook.md` |

## Page frame

| Part | Spec |
|---|---|
| Header | 52px tall, a 1px Ink line under it. The site's name, "Do New AISIs Follow the UK Model?" (`name` under `[site]` in `status.toml`), in Newsreader 19/600 on the left. Manrope 14px links on the right (Home, Records, Data). The site is not called a poster anywhere a reader sees. The current page is bold and underlined. The header stays at the top as the page scrolls. On phones it is two short lines. |
| Footer | A 1px Ink line on top. In Manrope 13px muted, "Do New AISIs Follow the UK Model? Version 1. Data as of October 31, 2026." and "By Jan Llenzl A. Dagohoy for SPAR Fall 2026." with the name linking to lenz.wiki. Links to Download the data, Methods, and Codebook on the right. |
| Width | Content at most 1240px wide, with 32px side padding (18px on phones) |

## Tokens

| Token | Hex | Use |
|---|---|---|
| Background | `#FAF9F7` | Page background |
| Panel | `#F1EEE8` | Numbered section panels, the margin on other pages, the filters, the drawer's head, the gap in rings |
| Box | `#FFFFFF` | Groups, the drawer |
| Ink | `#333333` | Text, borders, badges, start dots |
| Muted | `#6B6B6B` | Small text, notes, source lines |
| Body | `#555555` | Translations, secondary text |
| Row | `#DCD6CC` | Table row lines, legend rule, chip borders |
| Track | `#D6D0C4` | "None" lanes, the empty part of staff bars |
| Gray | `#A39C8F` | "Shared methods" lanes, "neither" dots |
| Blue | `#4C5EAF` | Before release, mandated with activity, the 2026 step of the year ramp, method steps, staff bars |
| Blue 2 | `#7783C6` | Data only, the 2025 step of the year ramp |
| Blue 3 | `#A9B2DC` | Data only, the 2024 step of the year ramp |
| Public blue | `#95A0D6` | Data only, "Public models" lanes |
| Brown | `#AF6D4C` | Data only, "mandated, no activity found" crosses and summit or meeting squares |

Type. Newsreader 600 for headings, the lead, and badges. Newsreader 400 for quotes, so the sources' words read apart from the site's. Manrope for everything else, with body text at 16px and step text at 16px in weight 600. Section headings are Newsreader 600 at 21 to 25px, as small as the poster's. Subheadings (the agreements heading, Hypothesis 1 and 2, What this prevents) are Manrope 700 at 15px.

## Components

| Component | Look |
|---|---|
| Poster head | The title in Newsreader up to 48px, the author's name and mentor line on the right, a 2px Ink rule under it |
| Timeline entrance | The UK timeline's panel stays blank while it scrolls up, so the screen empties after the intro, and its content fades in once the panel fills the screen. |
| Methods | The poster's blue arrow steps (clip-path chevrons), each numbered in Newsreader. They get a screen of their own. Every arrow has the same box (equal widths, the same padding and overlap, and on phones equal heights). Only the first one's tail is flat. Scrolling lights one arrow at a time in Blue with white text and grows it a little (12%, or 5% on phones), and the others are Blue 3 with Ink text. Below 1000px they stack and point down, each notched into the next. |
| Section panel | Panel background, a 30px Ink square badge with the white Newsreader number at the top left corner, the finding as a Newsreader heading |
| Pinned panel | The heading, figure, and legend, pinned under the header and as tall as the screen, with the step box in a column to the right. The figure shrinks to fit if the screen is short. Each step gets 60% of the screen's height of scrolling. Without scripts nothing pins and every step shows in the box. |
| Step box | One white box with an Ink border, held still at the middle of the screen beside the figure. Its text is Manrope 600 at 16px in Ink, so it reads apart from the figure's regular-weight labels. Scrolling crossfades the text to the next step while the box eases to the new height. On a phone the box sits under the pinned figure and the heading scrolls off. |
| Step dots | A row of 7px dots at the bottom of the step box (under the methods arrows in the methods panel), Ink for the active step and Track for the rest. Each dot is a button that scrolls to its step. |
| Figure | The SVG straight on the panel, as on the poster, with no frame, and the legend in one line under it. Unit rows read UK and US first in bold, the units with a primary record of a test before release, then the rest in the order they were established. Short names sit left-aligned under a "Unit" header. How to click and the files behind each figure are said once, in the intro and on the Data page. |
| Drawer | Opens from the left, over the panel's left side. Panel-colored head with the mark's name, an Expand button (nearly the full screen, then Shrink), and a Close button. Its right edge has a grip that drags it wider or narrower, or moves with the arrow keys, and the width is kept for the next visit. Esc closes it. On phones it is full width with no grip. Drawers name records by unit and date, never by record ID. |
| Table | 1.5px Ink rules above and below, a 1px Ink rule under the header, Row lines between rows |
| Staff bar | A 130px Track bar with a Blue fill, scaled to the largest value, and the value in bold |
| Spectrum | "Soft" and "Hard" at either end of an Ink arrow, with the three groups as white boxes. Unit chips of units that test before release are bold and blue. The chips are marks. Each opens the evidence on where that unit's powers sit, and a step fades the chips it doesn't name, and any group left with none. On phones the spectrum tightens, with "Soft" and "Hard" beside the arrow. |
| Cover | One brushstroke per unit, made of pixel dabs, one dab per counted activity record, placed by date on the unit's line. A thin Row line runs from the unit's establishment to the data cutoff. Dabs are Blue 3 at varying strength, records of a test before release are Blue, and the one from a secondary source only is outlined in Blue. The dabs paint in from left to right (none with reduced motion). Each dab has a tooltip and opens its record, but no tab stop. There is no caption. The tooltip says which dabs are tests before release and which one comes from a secondary source only. |
| Block quotation | A muted lead-in line, then the exact quote in Newsreader behind a 2px Row bar, ending with an author-year citation link |
| Evidence line | One line at the end of a section, "Evidence" in bold, then short underlined links. Each opens its quotes or tables in the drawer, so nothing expands inside the story. |
| Highlight | In drawer quotes, words that say when a model was tested and the developers and models a record lists get a Blue 3 fill behind them (`<mark>`). The words are unchanged. A note in the drawer says the highlighting is the site's. |
| More | Inside the drawer, a plain blue underlined link that opens the rest of a long list |

## Story and figures (from the poster)

| Poster section | Anchor | Heading | Figure and steps |
|---|---|---|---|
| Intro | | The poster's title | The first screen, set out like a paper's opening page. The title and author, the cover under them, then the question and the short answer on the left and the argument on the right as six numbered steps. Each step is a bold label linking to its section, then one or two sentences that say what it checks and what the data shows, so the argument reads on its own. One muted line just above Start says to scroll and click marks. The claims are scoped to the records and the cutoff date, and judgments say so. The text is under `[intro]` in `status.toml`. Then a "Start reading" arrow, which lands where the UK timeline pins. |
| Head | `#start` | | The UK timeline as a pinned figure, the five events as numbered dots above a row of ticks for every counted UK record of a test before release. One step per event lights up its dot and the records it cites, while a pale blue halo slides along the axis to that event and a blue line fills the axis up to it. The last step is the benchmark sentence, a plain step like the others, where the line fills to October 31, 2026 and the halo fades. Then the methods panel, which lights each arrow in turn. |
| 1. Mandates | `#mandates` | 1. Later units share most of the UK's mandate, except testing before release | Unit by function grid in the poster's column order. Steps highlight Evaluate, the matched pairs, the crosses and squares, and the ring. |
| 2. Staff | `#staff` | 2. The UK has the most staff per function among units that report staff | The table with staff bars as a pinned panel, secondary figures marked with an asterisk. Steps show every row, the UK, the units with a sixth or less of its staff per function, then the UK again. Each row opens its staff figure. Budgets are behind an Evidence link with the "not comparable" note. |
| 3. Access | `#access`, `#agreements` | 3. Only the UK and US have documented access to models before release | (a) Access lanes, one per unit. Steps highlight the UK, before release, public models, and the secondary source. (b) The agreement grid. Steps highlight 2026 pairs, rings, and units with agreements but no primary test. |
| 4. Why | `#why`, `#hypotheses` | 4. Why don't units outside the UK and US test before release? | Two pinned panels, like section 3. First a grid of the ten units against the UK's three conditions (founded early, developer agreements, Five Eyes) and a primary record of a test before release. Steps show the UK, then light the units that share each condition, then the test column. Each cell opens the announcement, the agreements, the Five Eyes source, or the test records. Then the announcement timeline, headed by its name, "When each unit was announced, beside summits and Network meetings". Its steps are Hypothesis 1 (incomplete transfer), the reading guide, the six units announced near an event, one step per event, and Hypothesis 2 (other goals). Both are labeled as hypotheses. |
| 5. Legal powers | `#powers` | 5. The UK and US test before release without legal powers of their own | The soft to hard spectrum as a pinned panel. Steps show every unit, then the one unit with powers, then the UK and US. |
| 6. What it means | `#what-it-means` | 6. Sharing the UK's mandate has not brought access before release | A pinned summary, one row of unit dots each for a mandate to evaluate, a primary record of a test before release (an outlined dot for a secondary source only), and powers over developers of the unit's own. Steps light each row in turn, with the finding, "What this prevents", and "What could change it", which links the EU AI Act passage. Each dot opens the same quotes as in the earlier sections. |
| Closing | | Back to the question | A screen of its own that fades in. The question and answer again in other words on the left. On the right, "What the figures showed", a numbered list with one item per section. Each item is the point in bold, then the numbers behind it in plain text, then a small link back to its figure. The whole block fades in once its heading is a third of the way up the screen. Text under `[closing]` in `status.toml`, where `**words**` is bold and `==words==` is highlighted. |
| Limitations | | Limitations | A screen of its own on the page background, the limitations in Newsreader. It fades in. |
| References | | References, Explore the dataset | A screen of its own. A one-column list of the records cited in the timeline and sources outside the data, with a note that it is not the full bibliography. Beside it, white bordered buttons to Records, Download the data, Methods, and Codebook, which fill with Ink on hover. Then the footer. |

Step text lives in `status.toml` under `[story]`. Each step has a `focus` that names the marks it highlights, e.g. `col:EVAL`, `state:before`, `year:2026`, `ring`. `build.py` turns it into a CSS selector over the marks' data attributes.

Every number is computed from `data/`, never copied from the poster. If a number on the site differs from the poster, the data wins, and the difference should be reported to Lenz rather than matched.

## Phones and tablets

- Every figure is drawn twice, a wide drawing and a narrow one, with the same marks, quotes, and drawers. Below 1000px the narrow one shows. It has short unit names (UK, EU), column labels written upward as on the poster, years only on time axes, and type that stays at least 10px on a phone.
- Panels pin the same way on phones, with the narrow drawing. A panel still taller than the screen pins by its bottom edge, so the figure stays in view and the heading scrolls off. On short phones (under 700px tall) the method steps tighten so all five fit on one screen.
- The Soft to Hard spectrum runs down the page. The staff table uses short unit names.

## Data colors

| Meaning | Mark |
|---|---|
| Mandated, activity found | Blue filled circle |
| Mandated, no activity found | Brown cross |
| Activity only | Blue outlined square |
| Neither | Small Gray dot |
| Mandated to test before release, or tested before release | A 1.5px Ink ring with a Panel-colored gap |
| Access lanes | None Track, Shared methods Gray, Public models Public blue, Before release Blue, before release from a secondary source a Blue outline. An Ink dot marks establishment. |
| Year of first agreement | Blue 3 (2024), Blue 2 (2025), Blue (2026) |
| Unit announced / summit or meeting | Blue dot / Brown square |

Every figure has a legend. Marks a step doesn't name fade to 14% opacity. Tables use words, not colored dots.

## Rules

- Decoration stops at the poster's own. No gradients, no extra colors, no icons, no stat tiles.
- Every mark leads to its exact quote and source. Never shorten a quote.
- Figure headings state an observation the data supports, never intent. Hypotheses are labeled as hypotheses.
- The site's own text uses no em dashes and no colons in prose.
