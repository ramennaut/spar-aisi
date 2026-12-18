"""Build the site into _site/ as plain HTML, CSS, and JavaScript.

    python build.py
    python -m http.server -d _site 8000     # then open http://localhost:8000

The home page is the demo-day poster as one scrolling story. Each figure stays pinned
while short steps scroll past and highlight parts of it, and clicking a mark opens the
quotes behind it. The records page searches every passage and record, and the data
page has the methods, the download, and a link to the codebook.

Every number and table comes from lib.py, which reads data/ and status.toml. The story's
text is in status.toml too. web/site.js runs the steps and the quotes drawer, and
web/records.js filters the records page. To update the site, replace the files in data/,
edit status.toml if needed, and run this script again.
"""

from __future__ import annotations

import html
import json
import re
import zlib
from urllib.parse import urlparse
import shutil

import markdown
import pandas as pd

import lib

ROOT = lib.ROOT
OUT = ROOT / "_site"
WEB = ROOT / "web"

D = lib.load()
S = lib.status_text()
NAMES = lib.unit_names(D)
# The poster's order: the units with a primary record of a test before release (bold on
# the figures), then the rest in the order they were established.
LEAD_UNITS = [u for u in lib.unit_order(D)
              if u in set(lib.prerelease_records(D).query("source_type != 'secondary'").unit_id)]
UNITS = LEAD_UNITS + [u for u in lib.unit_order(D) if u not in LEAD_UNITS]
FINDINGS = {f["n"]: f for f in S["findings"]}
TRANSLATED_BY = {"machine": "Machine translation", "claude": "Translation by Claude",
                 "official": "Official translation"}

# The poster's colors (design/mockups/Poster.html)
BG, PANEL, WHITE = "#FAF9F7", "#F1EEE8", "#FFFFFF"
INK, MUTED, ROWLINE = "#333333", "#6B6B6B", "#DCD6CC"
TRACK, GRAY, BROWN = "#D6D0C4", "#A39C8F", "#AF6D4C"
BLUE, BLUE2, BLUE3, BLUE_PUBLIC = "#4C5EAF", "#7783C6", "#A9B2DC", "#95A0D6"

# The nav: (folder, label). The poster is the site's root.
NAV = [("", "Home"), ("records", "Records"), ("data", "Data")]

# The relative path from the page being built to the site's root ("" or "../")
_root = ""


# ----------------------------------------------------------------- text


def e(text) -> str:
    return html.escape(str(text), quote=True)


def lines(text: str) -> str:
    """Escape a quote and keep its line breaks."""
    return e(text).replace("\n", "<br>")


def href(target: str) -> str:
    """A link to a page of the site ('data#download', '#mandates', '') or to the web."""
    if target.startswith(("http://", "https://", "mailto:")):
        return target
    path, _, frag = target.partition("#")
    path = path.strip("/")
    url = _root + (path + "/" if path else "") + "index.html"
    return url + ("#" + frag if frag else "")


def inline(text: str) -> str:
    """Escape text, turn [label](page) into a link, **words** into bold, and ==words== into a highlight."""
    out = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{e(href(m[2]))}">{m[1]}</a>',
                 html.escape(text, quote=False))
    out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
    return re.sub(r"==(.+?)==", r"<mark>\1</mark>", out)


def fill(text: str) -> str:
    """Fill {braces} from the data and capitalize each sentence that starts with one."""
    return re.sub(r"(^|[.?!]\s+)((?:==|\*\*)?)([a-z])", lambda m: m[1] + m[2] + m[3].upper(), lib.fill(text))


def to_json(obj) -> str:
    """JSON that is safe inside a script element."""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


# ----------------------------------------------------------------- components


def prose(*paragraphs: str) -> str:
    return "".join(f"<p>{inline(p)}</p>" for p in paragraphs)


def heading(text: str, anchor: str | None = None, level: int = 3) -> str:
    ident = f' id="{e(anchor)}"' if anchor else ""
    return f"<h{level}{ident}>{e(text)}</h{level}>"


def note(text: str) -> str:
    return f'<p class="note">{inline(text)}</p>'


def source(text: str) -> str:
    return f'<p class="source">Data source: {inline(text)}</p>'


def table(df: pd.DataFrame, label: str = "", raw: tuple[str, ...] = ()) -> str:
    """A plain table. The first column names each row. Columns of whole numbers align right.
    Columns named in raw hold HTML made here, not text from the data."""
    df = df.astype(str)
    num = [bool(len(df)) and df[c].str.fullmatch(r"\d+").all() for c in df.columns]
    cls = lambda j: ' class="num"' if num[j] else ""
    val = lambda c, v: v if c in raw else e(v)
    head = "".join(f'<th scope="col"{cls(j)}>{e(c)}</th>' for j, c in enumerate(df.columns))
    body = ""
    for row in df.itertuples(index=False):
        cells = "".join((f'<th scope="row"{cls(j)}>{val(c, v)}</th>' if j == 0 else f"<td{cls(j)}>{val(c, v)}</td>")
                        for j, (c, v) in enumerate(zip(df.columns, row)))
        body += f"<tr>{cells}</tr>"
    aria = f' aria-label="{e(label)}"' if label else ""
    return f'<div class="table-wrap"><table{aria}><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def more(summary: str, inner: str) -> str:
    """A plain link that opens the rest."""
    return f'<details class="more"><summary>{e(summary)}</summary><div class="more-body">{inner}</div></details>'


HL_TERMS = lib.highlight_terms(D)


def marked(text: str, terms: list[str] | None) -> str:
    """Escape a quote, keep its line breaks, and mark the words that say when a model was
    tested and the developers and models its record names. The words themselves are unchanged."""
    if terms is None:
        return lines(text)
    parts = [lib.RELEASE_TIMING.pattern] + [re.escape(t) for t in sorted(set(terms), key=len, reverse=True)]
    pattern = re.compile("|".join(f"(?:{p})" for p in parts), re.I)
    out, last = "", 0
    for m in pattern.finditer(text):
        out += lines(text[last:m.start()]) + f"<mark>{lines(m.group())}</mark>"
        last = m.end()
    return out + lines(text[last:])


def quote_html(text: str, cite: str, url: str, *, lead: str = "",
               translation: str = "", translated_by: str = "", terms: list[str] | None = None) -> str:
    """A lead-in, the exact quote as a block quotation, and its author-year citation.
    With terms (even an empty list), timing words and those terms are highlighted."""
    out = '<div class="quote">'
    if lead:
        out += f'<p class="lead-in">{e(lead)}</p>'
    c = f'<a href="{e(url)}">{e(cite)}</a>' if url else e(cite)
    out += f"<blockquote>{marked(text, terms)} ({c})</blockquote>"
    if translation:
        who = TRANSLATED_BY.get(translated_by, "Translation")
        out += f'<p class="translation">{e(who)}. {marked(translation, terms)}</p>'
    return out + "</div>"


def activity_lead(r) -> str:
    return f"{NAMES[r.unit_id]}, {lib.fmt_date(r.date, r.date_precision)}."


def activity_quote(r) -> str:
    cite, url = lib.citation(D, "activities", r.activity_id)
    return quote_html(r.evidence_quote, cite, url, lead=activity_lead(r),
                      translation=r.quote_translation_en, translated_by=r.quote_translation_source,
                      terms=HL_TERMS.get(r.activity_id, []))


def passage_lead(r) -> str:
    units = lib.join_and([NAMES[u] for u in lib.passage_units(r, D)])
    where = f", {r.location}" if r.location else ""
    counted = "" if r.counted == "true" else " Not counted, since it gives the task to another body."
    return f"{units}. {r.doc_title}{where}.{counted}"


def passage_quote(r) -> str:
    cite, url = lib.citation(D, "passages", r.passage_id)
    return quote_html(r.passage_text, cite, url, lead=passage_lead(r),
                      translation=r.passage_translation_en, translated_by=r.passage_translation_source, terms=[])


def figure_quote(r) -> str:
    cite, url = lib.citation(D, "unit_figures", r.figure_id)
    return quote_html(r.evidence_quote, cite, url, lead=f"{NAMES[r.unit_id]}.",
                      translation=r.quote_translation_en, translated_by=r.quote_translation_source)


def quotes_with_more(items: list[str], summary: str, first: int = 1) -> str:
    """The first quotes, and the rest behind a plain link that names what it opens."""
    out = "".join(items[:first])
    if len(items) > first:
        out += more(summary.format(n=len(items) - first), "".join(items[first:]))
    return out


def margin_head(title: str, text: str = "") -> str:
    out = f'<h2 class="margin-title">{inline(title)}</h2>'
    return out + (f'<p class="margin-text">{inline(text)}</p>' if text else "")


# ----------------------------------------------------------------- figures
# Each figure is an SVG drawn here. A clickable mark is <g class="mark" data-key=...>, and
# its other data- attributes say what it is, so a story step can highlight marks with a CSS
# selector. web/site.js opens the quotes for a clicked mark in a drawer. The quotes go into
# the page once, in the Quotes registry, and each mark's drawer refers to them by id.


class Quotes(dict):
    """Quote HTML by id, written into the page as JSON for web/site.js."""

    def activity(self, r) -> str:
        key = "a:" + r.activity_id
        if key not in self:
            self[key] = activity_quote(r)
        return key

    def passage(self, r) -> str:
        key = "p:" + r.passage_id
        if key not in self:
            self[key] = passage_quote(r)
        return key

    def other(self, key: str, html_text: str) -> str:
        self.setdefault(key, html_text)
        return key


def svg_text(x, y, text, cls="label", anchor="start", extra="") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" dy="0.35em" text-anchor="{anchor}" class="{cls}"{extra}>'
            f"{e(text)}</text>")


def attrs(**data) -> str:
    """data- attributes for a mark. True gives a bare attribute, False or "" leaves it out."""
    out = ""
    for k, v in data.items():
        if v is True:
            out += f" data-{k}"
        elif v not in (False, None, ""):
            out += f' data-{k}="{e(v)}"'
    return out


def mark(key: str, tip: list[tuple[str, str]], aria: str, inner: str, focus: bool = True, **data) -> str:
    """A clickable mark. Marks with nothing to read get no tab stop, so keyboard users skip them."""
    a11y = (f' tabindex="0" role="button" aria-label="{e(aria)}"' if focus else ' aria-hidden="true"')
    return (f'<g class="mark" data-key="{e(key)}" data-title="{e(aria)}" '
            f'data-tip="{e(json.dumps(tip, ensure_ascii=False))}"{attrs(**data)}{a11y}>{inner}</g>')


def svg(width: int, height: float, label: str, body: str, narrow: bool = False) -> str:
    """A figure's SVG. Each figure is drawn twice, wide and narrow, and the stylesheet shows
    the one that fits the screen. Both carry the same marks, quotes, and drawers."""
    return (f'<svg class="plot {"plot-narrow" if narrow else "plot-wide"}" viewBox="0 0 {width} {height:.0f}" width="{width}" height="{height:.0f}" preserveAspectRatio="xMinYMid meet" '
            f'role="group" aria-label="{e(label)}">{body}</svg>')


def column_label(cx: float, bottom: float, text: str) -> str:
    """A column label above a grid, on two lines if it has two words."""
    words = text.split(" ")
    if len(words) == 1:
        return svg_text(cx, bottom - 12, text, "col", "middle")
    first, rest = words[0], " ".join(words[1:])
    return svg_text(cx, bottom - 26, first, "col", "middle") + svg_text(cx, bottom - 11, rest, "col", "middle")


def column_label_up(cx: float, bottom: float, text: str) -> str:
    """A column label written upward, for narrow grids, as on the poster."""
    return (f'<text transform="translate({cx + 4:.1f},{bottom - 8:.1f}) rotate(-90)" class="col">{e(text)}</text>')


def unit_label(uid: str, narrow: bool) -> str:
    """The unit's name, or its short name ("UK", "EU") on narrow figures."""
    return lib.short_name(D, uid) if narrow else NAMES[uid]


def unit_labels(top: float, rh: float, head_y: float | None = None) -> str:
    """Short unit names, left-aligned under a "Unit" header, as on the poster."""
    out = svg_text(2, head_y, "Unit", "label colhead") if head_y is not None else ""
    for i, u in enumerate(UNITS):
        out += svg_text(2, top + rh * (i + 0.5), lib.short_name(D, u), "label lead" if u in LEAD_UNITS else "label")
    return out


def both(chart, quotes: "Quotes", drawers: dict) -> str:
    """A figure drawn wide and narrow."""
    return chart(quotes, drawers) + chart(quotes, drawers, narrow=True)


def ring(cx: float, cy: float, r: float) -> str:
    """The poster's ring: a gap in the panel's color, then a dark ring."""
    return (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r - 2:.1f}" fill="none" stroke="{PANEL}" stroke-width="2"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" stroke="{INK}" stroke-width="1.5"/>')


# Legend keys, drawn like the chart's marks
def key_bar(fill: str, stroke: str = "", width: float = 0) -> str:
    stroke = stroke or fill
    return (f'<svg width="20" height="10" aria-hidden="true"><rect x="0.75" y="0.75" width="18.5" height="8.5" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{width or 0}"/></svg>')


def key_dot(fill: str, stroke: str = "none", width: float = 0, r: float = 6) -> str:
    return (f'<svg width="16" height="16" aria-hidden="true"><circle cx="8" cy="8" r="{r}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{width}"/></svg>')


def key_ring(fill: str = BLUE) -> str:
    return (f'<svg width="20" height="20" aria-hidden="true"><circle cx="10" cy="10" r="5.5" fill="{fill}"/>'
            f'<circle cx="10" cy="10" r="8" fill="none" stroke="{INK}" stroke-width="1.5"/></svg>')


def key_square(fill: str, stroke: str, width: float) -> str:
    return (f'<svg width="14" height="14" aria-hidden="true"><rect x="2" y="2" width="10" height="10" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"/></svg>')


def key_cross() -> str:
    return (f'<svg width="14" height="14" aria-hidden="true"><path d="M2.5 2.5 L11.5 11.5 M11.5 2.5 L2.5 11.5" '
            f'stroke="{BROWN}" stroke-width="2.2"/></svg>')


def legend(items: list[tuple[str, str]]) -> str:
    return '<div class="legend">' + "".join(f"<span>{k}{e(text)}</span>" for k, text in items) + "</div>"


def mandate_grid(quotes: Quotes, drawers: dict, narrow: bool = False) -> str:
    """Unit by function grid, in the poster's encoding (poster section 1)."""
    mat = lib.mandate_activity_matrix(D)
    S0, S1, S2, S3 = lib.MATRIX_STATES   # mandate and activity, mandate only, activity only, neither
    slug = {S0: "both", S1: "gap", S2: "act", S3: "none"}
    W, gut, head, rh = (340, 74, 84, 26) if narrow else (640, 110, 46, 32)
    k = 0.85 if narrow else 1      # marks a little smaller on the narrow figure
    cw = (W - gut) / len(lib.FUNCTIONS)
    H = head + rh * len(UNITS) + 4
    col = column_label_up if narrow else column_label
    body = "".join(col(gut + cw * (j + 0.5), head, lib.FUNCTION_SHORT[f]) for j, f in enumerate(lib.FUNCTIONS))
    body += unit_labels(head, rh, head - 10)
    p, a = D["counted_passages"], D["counted_activities"]
    for r in mat.to_dict("records"):
        i, j = UNITS.index(r["unit_id"]), lib.FUNCTIONS.index(r["code"])
        x0, y0 = gut + cw * j, head + rh * i
        cx, cy = x0 + cw / 2, y0 + rh / 2
        inner = f'<rect class="hit" x="{x0:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{rh}"/>'
        state = r["State"]
        if state == S0:
            inner += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{7 * k:.1f}" fill="{BLUE}"/>'
        elif state == S1:
            c = 4.5 * k
            inner += (f'<path d="M{cx - c:.1f} {cy - c:.1f} L{cx + c:.1f} {cy + c:.1f} M{cx + c:.1f} {cy - c:.1f} '
                      f'L{cx - c:.1f} {cy + c:.1f}" stroke="{BROWN}" stroke-width="2.2"/>')
        elif state == S2:
            c = 5 * k
            inner += f'<rect x="{cx - c:.1f}" y="{cy - c:.1f}" width="{2 * c:.1f}" height="{2 * c:.1f}" fill="none" stroke="{BLUE}" stroke-width="2"/>'
        else:
            inner += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.2" fill="{GRAY}"/>'
        has_ring = r["Before release passages"] > 0
        if has_ring:
            inner += ring(cx, cy, 11.5 * k)
        unit, func = NAMES[r["unit_id"]], r["Function"]
        n_p, n_a = r["Mandate passages"], r["Activity records"]
        key = f"{r['unit_id']}.{r['code']}"
        body += mark(key, [("Unit", unit), ("Function", func), ("State", state),
                           ("Mandate passages", str(n_p)), ("Activity records", str(n_a))],
                     f"{unit}, {func.lower()}", inner, focus=state != S3,
                     row=r["unit_id"], col=r["code"], state=slug[state], ring=has_ring)

        ps = p[(p[f"unit_{r['unit_id']}"] == "true") & (p[f"function_{r['code']}"] == "true")]
        acts = a[(a.unit_id == r["unit_id"]) & (a[f"function_{r['code']}"] == "true")].sort_values("date")
        blocks = [{"p": e(f"{state}. {plural(n_p, 'counted mandate passage', 'counted mandate passages')} "
                          f"and {plural(n_a, 'counted activity record', 'counted activity records')}.")}]
        if len(ps):
            blocks += [{"h": "Mandate passages"},
                       {"q": [quotes.passage(x) for x in ps.itertuples()], "first": 3, "more": "Read the other {n} passages"}]
        if len(acts):
            blocks += [{"h": "Activity records"},
                       {"q": [quotes.activity(x) for x in acts.itertuples()], "first": 3, "more": "Read the other {n} records"}]
        drawers[key] = blocks
    return svg(W, H, "Mandated functions and documented activity, by unit and function", body, narrow)


LANE_SLUG = {"None": "none", "Shared methods": "methods", "Public models": "public",
             "Before release, secondary source": "before2", "Before release": "before"}


def lanes_chart(quotes: Quotes, drawers: dict, narrow: bool = False) -> str:
    """One lane per unit, stepping up as records show more access to models (poster section 3)."""
    lanes = lib.access_lanes(D)
    W, gut, top, rh = (340, 74, 26, 26) if narrow else (640, 110, 28, 30)
    x1 = W - 8
    tmin, tmax = lanes.start.min() - pd.Timedelta(days=20), lib.data_cutoff()
    X = lambda t: gut + (t - tmin) / (tmax - tmin) * (x1 - gut)
    bottom = top + rh * len(UNITS)
    H = bottom + 30
    body = ""
    t = pd.Timestamp(year=tmin.year, month=1, day=1)      # labels on January 1 and July 1
    while t < tmin:
        t += pd.DateOffset(months=6)
    while t <= tmax:
        body += f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{bottom}" y2="{bottom + 4}" stroke="{INK}"/>'
        if not narrow or t.month == 1:      # the narrow figure labels years only
            body += svg_text(X(t), bottom + 17, t.strftime("%Y" if narrow else "%b %Y"), "axis", "middle")
        t += pd.DateOffset(months=6)
    body += f'<line x1="{gut}" x2="{x1}" y1="{bottom}" y2="{bottom}" stroke="{INK}"/>'
    body += unit_labels(top, rh, top - 12)

    fills = {"None": TRACK, "Shared methods": GRAY, "Public models": BLUE_PUBLIC,
             "Before release, secondary source": PANEL, "Before release": BLUE}
    a = D["counted_activities"]
    dots = ""
    for uid, segs in lanes.groupby("unit_id", sort=False):
        i = UNITS.index(uid)
        cy = top + rh * (i + 0.5)
        segs = segs.reset_index(drop=True)
        unit = NAMES[uid]
        for k, s in segs.iterrows():
            last = k == len(segs) - 1
            xa, xb = X(s.start), max(X(s.end), X(s.start) + 2)
            inner = f'<rect class="hit" x="{xa:.1f}" y="{cy - rh / 2:.1f}" width="{max(xb - xa, 6):.1f}" height="{rh}"/>'
            outline = s.Access == "Before release, secondary source"
            inner += (f'<rect x="{xa + (0.75 if outline else 0):.1f}" y="{cy - 4:.1f}" width="{max(xb - xa - (1.5 if outline else 0), 1):.1f}" '
                      f'height="8" fill="{fills[s.Access]}"' + (f' stroke="{BLUE}" stroke-width="1.5"' if outline else "") + "/>")
            tip = [("Unit", unit), ("Access", s.Access), ("From", s.From),
                   ("To", "the cutoff" if last else s.end.strftime("%B %Y")),
                   ("First record", s.record_id or "None")]
            if k == 0:
                tip.append(("Established", lib.fmt_date(s.start.strftime("%Y-%m-%d"))))
            key = f"{uid}.{LANE_SLUG[s.Access]}"
            body += mark(key, tip, f"{unit}, {s.Access.lower()}, from {s.From}", inner,
                         row=uid, state=LANE_SLUG[s.Access])

            sub = a[a.unit_id == uid].sort_values("date")
            want = {"Shared methods": sub.access_level == "methods_only",
                    "Public models": sub.access_level == "released_model",
                    "Before release": (sub.access_level == "unreleased_model") & (sub.source_type != "secondary"),
                    "Before release, secondary source": (sub.access_level == "unreleased_model") & (sub.source_type == "secondary"),
                    }.get(s.Access)
            recs = sub[want] if want is not None else sub.iloc[0:0]
            if recs.empty:
                drawers[key] = [{"p": e(f"{unit} has no counted record of access to models in this period.")}]
            else:
                head = "1 counted record." if len(recs) == 1 else f"{len(recs)} counted records, oldest first."
                drawers[key] = [{"p": e(head)}, {"q": [quotes.activity(x) for x in recs.itertuples()], "first": 3,
                                                 "more": "Read the other {n} records"}]
        dots += f'<circle cx="{X(segs.start.iloc[0]):.1f}" cy="{cy:.1f}" r="4" fill="{INK}" pointer-events="none"/>'
    return svg(W, H, "Access to models by unit, from establishment to the data cutoff", body + dots, narrow)


def agreement_grid(quotes: Quotes, drawers: dict, narrow: bool = False) -> str:
    """Unit by developer grid of bilateral agreements, shaded by the year of the first (poster section 3)."""
    g = lib.agreement_grid(D)
    devs = list(dict.fromkeys(g.Developer))
    no_primary = set(lib.agreement_no_primary_ids(D))
    W, gut, head, rh = (340, 74, 108, 26) if narrow else (640, 110, 46, 32)
    k = 0.85 if narrow else 1
    cw = (W - gut) / len(devs)
    H = head + rh * len(UNITS) + 4
    col = column_label_up if narrow else column_label
    body = "".join(col(gut + cw * (j + 0.5), head, d) for j, d in enumerate(devs))
    body += unit_labels(head, rh, head - 10)
    ramp = {"2024": BLUE3, "2025": BLUE2, "2026": BLUE}
    a = D["counted_activities"].set_index("activity_id")
    devl = lib.list_values(D, "activity", "developer")
    for r in g.to_dict("records"):
        i, j = UNITS.index(r["unit_id"]), devs.index(r["Developer"])
        x0, y0 = gut + cw * j, head + rh * i
        cx, cy = x0 + cw / 2, y0 + rh / 2
        year, tested = r["First signed"], r["Tested before release"]
        inner = f'<rect class="hit" x="{x0:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{rh}"/>'
        if year:
            inner += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{8 * k:.1f}" fill="{ramp.get(year, BLUE)}"/>'
        else:
            inner += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.2" fill="{GRAY}"/>'
        if tested:
            inner += ring(cx, cy, 12.5 * k)
        unit, dev = NAMES[r["unit_id"]], r["Developer"]
        key = f"{r['unit_id']}.{dev}"
        body += mark(key, [("Unit", unit), ("Developer", dev), ("First signed", year or "None"),
                           ("Tested before release", "Yes" if tested else "No")],
                     f"{unit} and {dev}", inner, focus=bool(year),
                     row=r["unit_id"], dev=dev, year=year, tested=tested,
                     noprimary=bool(year) and r["unit_id"] in no_primary)
        ids = [x for x in devl[devl.value == dev].record_id
               if x in a.index and a.loc[x, "unit_id"] == r["unit_id"]
               and a.loc[x, "activity_type"] == "agreement" and a.loc[x, "agreement_form"] == "bilateral"]
        recs = a.loc[ids].reset_index().sort_values("date")
        head_text = ("No counted agreement." if recs.empty else "1 counted agreement."
                     if len(recs) == 1 else f"{len(recs)} counted agreements, oldest first.")
        drawers[key] = [{"p": e(head_text)}] + ([{"q": [quotes.activity(x) for x in recs.itertuples()]}] if len(recs) else [])
    return svg(W, H, "Bilateral agreements by unit and developer", body, narrow)


def announcement_chart(quotes: Quotes, drawers: dict, narrow: bool = False) -> str:
    """Unit announcements against summits and Network meetings, on one vertical time line (poster section 4)."""
    W, H, top, pad = (370, 470, 12, 12) if narrow else (640, 560, 12, 12)
    start, end = pd.Timestamp("2023-10-01"), lib.data_cutoff()
    Y = lambda t: top + (t - start) / (end - start) * (H - top - pad)
    gap = round(16 * (end - start).days / (H - top - pad))    # 16px between labels on one side, in days
    t = lib.announcement_timeline(D, gap)
    near_event = {u: g["event_id"] for g in lib.near_event_groups(D) for u in g["units"]}
    spine, axis_x = (114, 30) if narrow else (330, 56)
    body = f'<line x1="{spine}" x2="{spine}" y1="{top}" y2="{H - pad}" stroke="{INK}" stroke-width="1.5"/>'
    m = pd.Timestamp("2024-01-01")
    while m <= end:
        y = Y(m)
        body += f'<line x1="{spine - 4}" x2="{spine + 4}" y1="{y:.1f}" y2="{y:.1f}" stroke="{INK}"/>'
        if not narrow or m.month == 1:      # the narrow figure labels years only
            body += svg_text(axis_x, y, m.strftime("%Y") if m.month == 1 else m.strftime("%b"),
                             "axis year" if m.month == 1 else "axis", "end")
        m += pd.DateOffset(months=3)
    evs = D["events"].set_index("event_id")
    ms_all = D["milestones"].set_index("milestone_id")
    half = gap / 2
    for r in t.itertuples():
        side = -1 if r.kind == "unit" else 1
        y, ly = Y(r.date), Y(r.label_date)
        xm, xl, xt = spine + side * 9, spine + side * 26, spine + side * 30
        band = Y(r.label_date + pd.Timedelta(days=half)) - Y(r.label_date - pd.Timedelta(days=half))
        hx = spine if side == 1 else axis_x + 12
        width = (W - spine) if side == 1 else (spine - hx)
        inner = f'<rect class="hit" x="{hx:.1f}" y="{ly - band / 2:.1f}" width="{width:.1f}" height="{band:.1f}"/>'
        inner += f'<line x1="{xm:.1f}" x2="{xl:.1f}" y1="{y:.1f}" y2="{ly:.1f}" stroke="{MUTED}"/>'
        if r.kind == "unit":
            inner += f'<circle cx="{xm:.1f}" cy="{y:.1f}" r="4.5" fill="{BLUE}"/>'
            detail = f"Nearest event {r.Nearest}, {r.Gap} away"
            ev_key = near_event.get(r.unit_id, "")
        else:
            inner += f'<rect x="{xm - 4:.1f}" y="{y - 4:.1f}" width="8" height="8" fill="{BROWN}"/>'
            detail = "Summit or Network meeting"
            ev_key = r.id
        shown = unit_label(r.unit_id, narrow) if r.kind == "unit" else r.Label
        inner += svg_text(xt, ly, shown, "label", "end" if side == -1 else "start")
        body += mark(r.id, [("Name", r.Label), ("Date", r.When), ("", detail)], f"{r.Label}, {r.When}", inner,
                     kind=r.kind, near=bool(r.near), event=ev_key)

        if r.kind == "unit":
            ms = ms_all.loc[r.id]
            cite, url = lib.citation(D, "milestones", r.id)
            mq = quotes.other("m:" + r.id, quote_html(ms.evidence_quote, cite, url, lead=f"{r.Label}, {r.When}.",
                                                      translation=ms.quote_translation_en,
                                                      translated_by=ms.quote_translation_source))
            said = f"Announced on {r.When}." if ms.date_precision == "day" else f"Announced in {r.When}."
            e_id = evs.index[evs.event_name == r.Nearest][0]
            blocks = [{"p": e(said)}, {"q": [mq]},
                      {"p": e(f"The nearest summit or Network meeting is {r.Nearest}, {r.Gap} away.")}]
        else:
            e_id = r.id
            blocks = []
        ev = evs.loc[e_id]
        cite, url = lib.citation(D, "events", e_id)
        eq = quotes.other("e:" + e_id, quote_html(ev.evidence_quote, cite, url,
                                                  lead=f"{ev.event_name}, {lib.fmt_date(ev.start_date, ev.date_precision)}."))
        drawers[r.id] = blocks + [{"q": [eq]}]
    return svg(W, H, "Unit announcements and summits or Network meetings over time", body, narrow)


def uk_timeline(quotes: Quotes, drawers: dict, narrow: bool = False) -> str:
    """The poster's five UK events on a time axis, numbered, above a row of ticks for every
    counted UK record of a test before release. Each step lights up its event and the records
    it cites."""
    entries = lib.timeline(D, S["timeline"])
    recs = lib.prerelease_records(D)
    recs = recs[(recs.unit_id == "GBR") & (recs.source_type != "secondary")].sort_values("date")
    cited = {rid: n for n, t in enumerate(entries, 1) for rid in t["records"]}
    W, x0, x1 = (340, 12, 328) if narrow else (640, 16, 620)
    axis_y, tick_y = 112, 140
    start, end = pd.Timestamp("2023-10-01"), lib.data_cutoff()
    X = lambda t: x0 + (t - start) / (end - start) * (x1 - x0)
    H = tick_y + 46
    body = f'<line x1="{x0}" x2="{x1}" y1="{axis_y}" y2="{axis_y}" stroke="{INK}" stroke-width="1.5"/>'
    # A blue line fills the axis up to the current step, and a halo slides to its event.
    # web/site.js moves both. Without JavaScript they stay hidden.
    body += (f'<rect class="progress" x="{x0}" y="{axis_y - 1.5}" width="{x1 - x0}" height="3" fill="{BLUE}"/>'
             f'<circle class="cursor" data-x0="{x0}" data-x1="{x1}" cx="{x0}" cy="{axis_y}" r="15" fill="{BLUE}" fill-opacity="0.22"/>')
    for year in (2024, 2025, 2026):
        x = X(pd.Timestamp(f"{year}-01-01"))
        body += f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{axis_y - 4}" y2="{axis_y + 4}" stroke="{INK}"/>'
        body += svg_text(x, axis_y + 14, str(year), "axis", "middle")
    # Labels sit on three rows above the axis so close events do not collide. Events late
    # in the axis read leftward from their dot.
    rows = [24, 50, 76]
    late = [n for n, t in enumerate(entries, 1) if X(t["date"]) > (x0 + x1) / 2]
    for n, t in enumerate(entries, 1):
        x = X(t["date"])
        row = rows[len(late) - 1 - late.index(n)] if n in late else rows[-1 - (n - 1) % 2]
        anchor = "end" if n in late else "start"
        month = pd.to_datetime(t["month"], format="%B %Y").strftime("%b %Y") if narrow else t["month"]
        label_x = x + (4 if anchor == "start" else 4)
        inner = f'<rect class="hit" x="{x - 9:.1f}" y="{row - 12}" width="18" height="{axis_y - row + 22}"/>'
        inner += f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{row + 8}" y2="{axis_y - 8}" stroke="{MUTED}"/>'
        inner += f'<circle cx="{x:.1f}" cy="{axis_y}" r="8" fill="{BLUE}"/>'
        inner += svg_text(x, axis_y, str(n), "num", "middle")
        inner += svg_text(label_x if anchor == "start" else x + 4, row, month, "label", anchor,
                          extra="" if anchor == "start" else "")
        key = f"t{n}"
        body += mark(key, [("Event", str(n)), ("When", t["month"])], f"{n}. {t['month']}", inner, tl=str(n), cx=f"{x:.1f}")
        blocks = [{"p": inline(t["text"]) + f" ({cite_html(t['cites'])})"}]
        a = D["activities"].set_index("activity_id")
        for rid in t["records"]:
            if rid in a.index:
                blocks.append({"q": [quotes.activity(a.loc[[rid]].reset_index().iloc[0])]})
            else:
                p = D["passages"].set_index("passage_id").loc[[rid]].reset_index().iloc[0]
                blocks.append({"q": [quotes.passage(p)]})
        outside = [c["label"] for c in t["cites"] if not c["url"]]
        if outside:
            blocks.append({"p": e(f"{lib.join_and(outside)} is cited here but is not a record in the data.")})
        drawers[key] = blocks
    for r in recs.itertuples():
        x = X(pd.Timestamp(r.date))
        n = cited.get(r.activity_id, "")
        inner = f'<rect class="hit" x="{x - 4:.1f}" y="{tick_y - 4}" width="8" height="26"/>'
        inner += f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{tick_y}" y2="{tick_y + 18}" stroke="{BLUE}" stroke-width="2"/>'
        when = lib.fmt_date(r.date, r.date_precision)
        body += mark(r.activity_id, [("Test before release", when)],
                     f"UK test before release, {when}", inner, tl=str(n) if n else "", rec=True)
        drawers[r.activity_id] = [{"q": [quotes.activity(r)]}]
    body += svg_text(x0, tick_y + 32, f"UK records of a test before release ({len(recs)})", "axis", "start")
    return svg(W, H, "The UK's access to models before release, five events and the UK's records over time", body, narrow)


# ----------------------------------------------------------------- scrolling steps

FOCUS_ATTR = {"col": "col", "row": "row", "state": "state", "year": "year", "event": "event", "tl": "tl"}


def focus_selector(spec: str) -> str:
    """Turn a step's focus from status.toml ('col:EVAL', 'ring, tested') into a CSS selector."""
    parts = []
    for tok in (t.strip() for t in spec.split(",")):
        if not tok:
            continue
        if ":" in tok:
            k, v = tok.split(":", 1)
            parts.append(f'[data-{FOCUS_ATTR[k.strip()]}="{v.strip()}"]')
        else:
            parts.append(f"[data-{tok}]")
    return ", ".join(parts)


class Evidence:
    """Links that open their quotes or tables in the drawer, so the story stays short.
    Each one becomes a drawer under the name "evidence", kept in the URL like a mark's."""

    def __init__(self):
        self.drawer: dict[str, list] = {}

    def link(self, key: str, label: str, title: str, inner: str) -> str:
        self.drawer[key] = [{"html": inner}]
        return (f'<button type="button" class="ev" data-drawer="evidence" data-key="{e(key)}" '
                f'data-title="{e(title)}" aria-controls="drawer">{e(label)}</button>')


def ev_line(links: list[str]) -> str:
    """The one line of evidence at the end of a section."""
    return '<p class="evidence"><span class="ev-label">Evidence</span>' + "".join(links) + "</p>"


FIGURE_TITLES = {"conditions": "Section 4, the UK's conditions by unit", "powers": "Section 5, where legal powers sit", "staff": "Section 2, staff per function", "recap": "Section 6, mandates, tests, and powers by unit", "timeline": "The UK's timeline", "cells": "Section 1, mandates and activity by unit and function",
                 "lanes": "Section 3, access to models by unit", "pairs": "Section 3, agreements by unit and developer",
                 "moments": "Section 4, announcements and summits"}
FIGURE_FILES: list[tuple[str, str]] = []    # (figure, files) for the data page, filled as the story is built


def scrolly(name: str, steps: list[dict], plot: str, legend_html: str, src: str, evidence: dict | None = None,
            head: str = "") -> str:
    """A poster panel whose heading and figure pin while one box beside them steps through the text.
    Scrolling morphs the box from one step to the next, and each step's focus highlights the marks
    it names. On a phone the box sits under the figure. Without scripts every step shows."""
    caps = ""
    for s in steps:
        text = s["html"] if "html" in s else f"<p>{inline(fill(s['text']))}</p>"
        extra = (evidence or {}).get(s.get("evidence", ""), "")
        extra = f'<p class="step-ev">{extra}</p>' if extra else ""
        caps += f'<div class="step" data-focus="{e(focus_selector(s.get("focus", "")))}">{text}{extra}</div>'
    FIGURE_FILES.append((FIGURE_TITLES[name], src))
    return (f'<div class="scrolly side" data-for="{name}" style="--n:{len(steps)}">'
            f'<div class="pin">{head}<figure class="figure" data-chart="{name}">{plot}{legend_html}</figure></div>'
            f'<div class="steps"><div class="rail"><div class="box">{caps}{dots(len(steps))}</div></div></div></div>')


def dots(n: int) -> str:
    """Small step dots. Each one scrolls to its step."""
    return ('<div class="dots">' + "".join(
        f'<button type="button" class="dot" aria-label="Step {i} of {n}"></button>' for i in range(1, n + 1)) + "</div>")


def pinned(name: str, n: int, inner: str, cls: str = "") -> str:
    """A panel that stays on screen for n steps of scrolling. The runway under it gives the scroll distance."""
    return (f'<div class="scrolly{" " + cls if cls else ""}" data-for="{name}" style="--n:{n}">'
            f'<div class="pin">{inner}</div><div class="runway" aria-hidden="true"></div></div>')


# ----------------------------------------------------------------- page frame


def site_header(current: str) -> str:
    links = "".join(
        f'<a href="{e(href(slug))}"' + (' aria-current="page"' if slug == current else "") + f">{e(label)}</a>"
        for slug, label in NAV)
    return (f'<header class="site-header"><div class="inner"><a class="site-title" href="{e(href(""))}">'
            f'{e(S["site"]["name"])}</a><nav class="site-nav" aria-label="Main">{links}</nav></div></header>')


def site_footer() -> str:
    site = S["site"]
    return (f'<footer class="site-footer"><div class="inner"><div>'
            f"<p>{e(site['name'])} {e(site['version'])}, last updated {e(site['data_as_of'])}.</p>"
            f'<p>By <a href="https://lenz.wiki/">Jan Llenzl A. Dagohoy</a> for SPAR Fall 2026.</p></div>'
            f'<nav aria-label="Footer"><a href="{e(href("data#download"))}">Download the data</a>'
            f'<a href="{e(href("data#methods"))}">Methods</a><a href="{e(href("codebook"))}">Codebook</a></nav>'
            f"</div></footer>")


DRAWER = ('<aside class="drawer" id="drawer" hidden aria-labelledby="drawer-title">'
          '<div class="drawer-head"><p class="drawer-title" id="drawer-title"></p>'
          '<div class="drawer-buttons"><button type="button" class="drawer-size" aria-pressed="false">Expand</button>'
          '<button type="button" class="drawer-close">Close</button></div></div>'
          '<div class="drawer-body" id="drawer-body"></div>'
          '<div class="drawer-grip" role="separator" aria-orientation="vertical" aria-label="Drawer width" tabindex="0"></div></aside>')


def write_page(slug: str, body: str, *, nav: str | None = None, tab: str = "",
               quotes: Quotes | None = None, drawers: dict | None = None,
               data_json: str = "", scripts: tuple[str, ...] = ("site.js",), cls: str = "") -> None:
    """Write one page with the shared header and footer around its body."""
    global _root
    _root = "../" if slug else ""
    name = S["site"]["name"]
    head_title = name if not tab else f"{tab}, {name}"
    blobs = ""
    if quotes is not None:
        blobs += f'<script type="application/json" id="quotes">{to_json(quotes)}</script>'
    for name, p in (drawers or {}).items():
        blobs += f'<script type="application/json" id="drawers-{name}">{to_json(p)}</script>'
    blobs += data_json
    js = "".join(f'<script src="{_root}assets/{s}" defer></script>' for s in scripts)
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(head_title)}</title>
<meta name="description" content="{e(S['story']['title'])} A website version of a SPAR demo-day poster, with the AI Safety Institute Mandates and Activities Dataset behind every figure.">
<link rel="icon" href="data:,">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700&amp;family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;0,6..72,700;1,6..72,400&amp;display=swap">
<link rel="stylesheet" href="{_root}assets/style.css">
{js}
</head>
<body class="{cls}">
<a class="skip" href="#content">Skip to the content</a>
{site_header(slug if nav is None else nav)}
<main id="content">
{body}
</main>
{site_footer()}
{DRAWER if drawers else ""}
{blobs}
</body>
</html>
"""
    path = OUT / slug / "index.html" if slug else OUT / "index.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")


def two_columns(title: str, main: str, margin: str = "", wide: bool = False) -> str:
    """The layout of the records, data, and codebook pages: a title, a reading column, and a margin."""
    cols = f'<div class="reading{" wide" if wide else ""}">{main}</div>'
    if margin:
        cols += f'<aside class="margin">{margin}</aside>'
    return f'<div class="page"><h1 class="page-title">{e(title)}</h1><div class="columns">{cols}</div></div>'


# ----------------------------------------------------------------- the poster


def cite_html(cites: list[dict]) -> str:
    """'Anthropic, 2024, 2025' with each part linked to its record's source, if any."""
    parts = [f'<a href="{e(c["url"])}">{e(c["label"])}</a>' if c["url"] else e(c["label"]) for c in cites]
    out = parts[0]
    for c, part in zip(cites[1:], parts[1:]):
        out += (", " if c["label"].isdigit() else "; ") + part
    return out


def sec_head(n: int, anchor: str) -> str:
    """A panel's number and heading."""
    return (f'<span class="badge" aria-hidden="true">{n}</span>'
            f'<h2 id="{anchor}-title"><span class="visually-hidden">{n}. </span>{inline(FINDINGS[n]["title"])}</h2>')


def section(n: int, anchor: str, inner: str, head: bool = True) -> str:
    """A numbered panel of the poster. With head=False the heading is already in inner, pinned with its figure."""
    return (f'<section class="sec{"" if head else " head-pinned"}" id="{anchor}" aria-labelledby="{anchor}-title">'
            f'{sec_head(n, anchor) if head else ""}{inner}</section>')


def apa_date(when: str) -> str:
    """'June 20, 2024' as '2024, June 20', the poster's reference style."""
    m = re.fullmatch(r"(?:On or before )?([A-Z][a-z]+)(?: (\d+))?,? (\d{4})", when)
    if not m:
        return when
    return f"{m[3]}, {m[1]}" + (f" {m[2]}" if m[2] else "")


def references() -> str:
    """The poster's references, from the records the story cites and the sources outside the data."""
    refs = {}
    for t in S["timeline"]:
        for c in t["cites"]:
            rid = c.get("record", "")
            if not rid:
                continue
            if rid in set(D["activities"].activity_id):
                r = D["activities"].set_index("activity_id").loc[rid]
                cite, url = lib.citation(D, "activities", rid)
                when, title = lib.fmt_date(r.date, r.date_precision), r.source_title
            else:
                r = D["passages"].set_index("passage_id").loc[rid]
                cite, url = lib.citation(D, "passages", rid)
                when, title = lib.fmt_date(r.doc_date, r.doc_date_precision), r.doc_title
            who = cite.rsplit(", ", 1)[0]
            refs[f"{who} {when}"] = f'{e(who)}. ({e(apa_date(when))}). <a href="{e(url)}">{e(title)}</a>.'
    for s in S["why"]["outside_sources"]:
        refs[s] = e(s)
    return "".join(f"<li>{refs[k]}</li>" for k in sorted(refs, key=str.lower))


def evidence_blocks(uid: str, field: str, quotes: "Quotes", none: str, shown: set | None = None) -> list[dict]:
    """The drawer blocks for one of a unit's fields in unit_evidence.csv: the passage it rests on,
    or the source's quote, or a line saying there is none. shown holds passages already in the drawer."""
    ue = D["unit_evidence"]
    ue = ue[ue.unit_id == uid].set_index("field")
    if field not in ue.index:
        return []
    r = ue.loc[field]
    if r.record_table == "passages" and r.record_id:
        if shown is not None and r.record_id in shown:
            return [{"p": e("The same passage as above.")}]
        if shown is not None:
            shown.add(r.record_id)
        p = D["passages"].set_index("passage_id")
        return [{"q": [quotes.passage(p.loc[[r.record_id]].reset_index().iloc[0])]}]
    if r.evidence_quote:
        host = re.sub(r"^www[.]", "", urlparse(r.source_url).netloc)
        return [{"html": quote_html(r.evidence_quote, host, r.source_url, lead=f"{NAMES[uid]}. Source, not a record.",
                                    translation=r.quote_translation_en, translated_by=r.quote_translation_source)}]
    return [{"p": e(none)}]


def power_blocks(uid: str, quotes: "Quotes", tested) -> list[dict]:
    """The drawer for a unit's chip on the powers spectrum: the evidence on its own powers over
    developers, on its parent body's, and its primary records of a test before release."""
    ue = D["unit_evidence"]
    ue = ue[ue.unit_id == uid].set_index("field")
    out, shown = [], set()

    def evidence(field: str, none: str) -> None:
        out.extend(evidence_blocks(uid, field, quotes, none, shown))

    out.append({"h": "The unit's own powers"})
    evidence("statutory_powers_over_developers", "No passage or source in the data gives the unit powers over developers.")
    parents = ue.loc[["parent_body"]].value.tolist() if "parent_body" in ue.index else []
    out.append({"h": "Its parent body" + (f", {lib.join_and(parents)}" if parents else "")})
    evidence("parent_powers_over_developers", "No passage or source in the data gives the parent body powers over developers.")
    if len(tested):
        out.append({"h": f"Primary records of a test before release ({len(tested)})"})
        out.append({"q": [quotes.activity(r) for r in tested.itertuples()], "first": 2, "more": "Read the other {n} records"})
    return out


def cover(quotes: "Quotes", drawers: dict, narrow: bool = False) -> str:
    """The cover. Each unit is one brushstroke of pixel dabs, one dab per counted activity record,
    placed by date on its unit's line. Records of a test before release are Blue, the one from a
    secondary source only is outlined. Each dab names its record and opens its quote."""
    a = D["counted_activities"].assign(t=lambda x: pd.to_datetime(x.date)).sort_values(["t", "activity_id"])
    pr = lib.prerelease_records(D).set_index("activity_id").source_type
    est = D["units_in"].set_index("unit_id").established_date.map(pd.Timestamp)
    t0 = min(a.t.min(), est[UNITS].min()) - pd.Timedelta(days=12)
    t1 = lib.data_cutoff()
    W, gut, cell, band, top = (360, 52, 4, 30, 4) if narrow else (1200, 72, 4, 21, 4)
    ncol = int((W - gut - 8) / cell)
    col = lambda t: int(round((t - t0) / (t1 - t0) * (ncol - 1)))
    levels = [0, -1, 1, -2, 2, -3, 3] if narrow else [0, -1, 1, -2, 2]
    H = top + band * len(UNITS) + 22
    body = ""
    for i, u in enumerate(UNITS):
        yc = top + band * (i + 0.5)
        body += svg_text(0, yc, lib.short_name(D, u), "label cover-unit" + (" lead" if u in LEAD_UNITS else ""))
        x0 = gut + col(est[u]) * cell
        body += f'<line x1="{x0:.1f}" x2="{gut + ncol * cell:.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ROWLINE}" stroke-width="1"/>'
        taken = set()
        for r in a[a.unit_id == u].itertuples():
            h = zlib.crc32(r.activity_id.encode())
            span = 2 if r.activity_id in pr.index else 1 + h % (3 if narrow else 4)
            c = col(r.t)
            while True:
                # A crowded stretch may use two more levels rather than push dabs far past their date
                near = levels if c - col(r.t) < 4 else levels + [-len(levels) // 2 - 1, len(levels) // 2 + 1]
                lv = next((l for l in near if all((c + k, l) not in taken for k in range(span))), None)
                if lv is not None:
                    break
                c += 1
            taken.update((c + k, lv) for k in range(span))
            x, y = gut + c * cell, yc + lv * cell - cell / 2
            if r.activity_id in pr.index and pr[r.activity_id] == "secondary":
                paint = f'fill="{PANEL}" stroke="{BLUE}" stroke-width="1"'
            elif r.activity_id in pr.index:
                paint = f'fill="{BLUE}"'
            else:
                paint = f'fill="{BLUE3}" fill-opacity="{0.6 + (h >> 8) % 41 / 100:.2f}"'
            when = lib.fmt_date(r.date, r.date_precision)
            drawers[r.activity_id] = [{"q": [quotes.activity(r)]}]
            tip = [("Unit", NAMES[u]), ("Date", when), ("Kind", lib.label(r.activity_type))]
            if r.activity_id in pr.index:
                tip.append(("Test before release", "Yes, secondary source only" if pr[r.activity_id] == "secondary" else "Yes"))
            body += mark(r.activity_id, tip,
                         f"{NAMES[u]}, {when}",
                         f'<rect class="dab" x="{x:.1f}" y="{y:.1f}" width="{span * cell - 0.8:.1f}" height="{cell - 0.8:.1f}" '
                         f'{paint} style="--d:{c * (14 if narrow else 8)}ms"/>', focus=False)
    t = pd.Timestamp(year=t0.year + 1, month=1, day=1)
    while t <= t1:
        body += svg_text(gut + col(t) * cell, H - 8, str(t.year), "axis", "middle")
        t = pd.Timestamp(year=t.year + 1, month=1, day=1)
    return svg(W, H, "Every counted activity record by unit and date", body, narrow)


RECAP_ROWS = [("eval", "Mandated to evaluate", "Evaluate"), ("test", "Tested before release", "Tested"),
              ("powers", "Holds powers over developers", "Powers")]


def recap_chart(quotes: "Quotes", drawers: dict, all_drawers: dict, narrow: bool = False) -> str:
    """Section 6. For each unit, three facts the story has shown: a counted mandate to evaluate,
    a counted record of a test before release, and powers over developers of its own."""
    W, gut, head, rh = (340, 74, 58, 34) if narrow else (640, 200, 66, 38)
    cw = (W - gut) / len(UNITS)
    H = head + rh * len(RECAP_ROWS) + 4
    pr = lib.prerelease_records(D)
    mat = lib.mandate_activity_matrix(D)
    S0, S1 = lib.MATRIX_STATES[:2]
    evalu = set(mat[(mat.code == "EVAL") & mat.State.isin([S0, S1])].unit_id)
    own = {r.unit_id for r in D["units_in"].itertuples() if lib.power_group(r) == "hard"}
    body = "".join(column_label_up(gut + cw * (j + 0.5), head, lib.short_name(D, u)) for j, u in enumerate(UNITS))
    for i, (key, label, short) in enumerate(RECAP_ROWS):
        y = head + rh * (i + 0.5)
        body += svg_text(2, y, short if narrow else label, "label")
        body += f'<line x1="{gut}" x2="{W}" y1="{y:.1f}" y2="{y:.1f}" stroke="{ROWLINE}"/>'
        for j, u in enumerate(UNITS):
            x, name = gut + cw * (j + 0.5), NAMES[u]
            prim = pr[(pr.unit_id == u) & (pr.source_type != "secondary")]
            sec = pr[(pr.unit_id == u) & (pr.source_type == "secondary")]
            if key == "eval":
                yes, state = u in evalu, ("Yes" if u in evalu else "No")
                blocks = all_drawers["cells"].get(f"{u}.EVAL") or [{"p": e(f"No counted mandate passage gives {name} evaluation.")}]
            elif key == "test":
                state, blocks = test_state(u, quotes)
                yes = state == "Yes"
            else:
                yes, state = u in own, ("Yes" if u in own else "No")
                blocks = all_drawers["powers"][u]
            r = (6 if narrow else 7)
            if yes:
                inner = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{BLUE}"/>'
            elif state == "Secondary source only":
                inner = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r - 1}" fill="{PANEL}" stroke="{BLUE}" stroke-width="1.5"/>'
            else:
                inner = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{GRAY}"/>'
            inner += f'<rect class="hit" x="{x - cw / 2:.1f}" y="{y - rh / 2:.1f}" width="{cw:.1f}" height="{rh}"/>'
            k = f"{key}.{u}"
            drawers[k] = blocks
            body += mark(k, [("Unit", name), (label, state)], f"{name}, {label.lower()}, {state.lower()}", inner,
                         state=key, row=u)
    return svg(W, H, "Mandate to evaluate, tests before release, and powers over developers, by unit", body, narrow)


def test_state(uid: str, quotes: "Quotes") -> tuple[str, list[dict]]:
    """Whether a unit has a counted record of a test before release ("Yes", "Secondary source
    only", or "No"), and the drawer with those records."""
    pr = lib.prerelease_records(D)
    prim = pr[(pr.unit_id == uid) & (pr.source_type != "secondary")]
    sec = pr[(pr.unit_id == uid) & (pr.source_type == "secondary")]
    state = "Yes" if len(prim) else "Secondary source only" if len(sec) else "No"
    recs = prim if len(prim) else sec
    blocks = ([{"q": [quotes.activity(r) for r in recs.itertuples()], "first": 2, "more": "Read the other {n} records"}]
              if len(recs) else [{"p": e(f"The data has no record of {NAMES[uid]} testing a model before release.")}])
    return state, blocks


COND_COLS = [("early", "Founded early", "Early", "founded early"),
             ("agree", "Developer agreements", "Agreements", "developer agreements"),
             ("five", "Five Eyes", "Five Eyes", "Five Eyes"), ("test", "Tests before release", "Tests", "tests before release")]


def conditions_chart(quotes: "Quotes", drawers: dict, all_drawers: dict, narrow: bool = False) -> str:
    """Section 4. Each unit against the UK's three conditions and a counted record of a test
    before release. Each mark carries the conditions its unit has, so a step can light the units
    that share one. Cells open the same evidence as elsewhere: the announcement, the agreements,
    the Five Eyes source, and the records of a test."""
    W, gut, head, rh = (340, 84, 92, 30) if narrow else (640, 170, 60, 34)
    cw = (W - gut) / len(COND_COLS)
    H = head + rh * len(UNITS) + 4
    cond = lib.unit_conditions(D)
    ann = lib.announcement_timeline(D, 30)
    ann = dict(zip(ann[ann.kind == "unit"].unit_id, ann[ann.kind == "unit"].id))
    body = unit_labels(head, rh, None if narrow else head - 12)
    for j, (key, label, short, _) in enumerate(COND_COLS):
        cx = gut + cw * (j + 0.5)
        body += column_label_up(cx, head, short) if narrow else column_label(cx, head, label)
    for i, u in enumerate(UNITS):
        y, name = head + rh * (i + 0.5), NAMES[u]
        body += f'<line x1="{gut}" x2="{W}" y1="{y:.1f}" y2="{y:.1f}" stroke="{ROWLINE}"/>'
        for j, (key, label, short, phrase) in enumerate(COND_COLS):
            x = gut + cw * (j + 0.5)
            if key == "test":
                state, blocks = test_state(u, quotes)
            else:
                state = "Yes" if cond[u][key] else "No"
                if key == "early":
                    blocks = ([{"p": e("Founded early means announced within three months of the UK's unit.")}]
                              + all_drawers["moments"].get(ann.get(u, ""), []))
                elif key == "agree":
                    pair_keys = [k for k, v in all_drawers["pairs"].items()
                                 if k.startswith(u + ".") and any("q" in x for x in v)]
                    blocks = ([b for k in pair_keys for b in [{"h": k.split(".", 1)[1]}] + all_drawers["pairs"][k]]
                              or [{"p": e(f"The data has no counted bilateral agreement between {name} and a developer.")}])
                else:
                    blocks = evidence_blocks(u, "five_eyes", quotes, f"No source in the data on {name} and Five Eyes.")
            r = 6 if narrow else 7
            if state == "Yes":
                inner = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{BLUE}"/>'
            elif state == "Secondary source only":
                inner = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r - 1}" fill="{PANEL}" stroke="{BLUE}" stroke-width="1.5"/>'
            else:
                inner = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{GRAY}"/>'
            inner += f'<rect class="hit" x="{x - cw / 2:.1f}" y="{y - rh / 2:.1f}" width="{cw:.1f}" height="{rh}"/>'
            k = f"{key}.{u}"
            drawers[k] = blocks
            body += mark(k, [("Unit", name), (label, state)], f"{name}, {phrase}, {state.lower()}", inner,
                         state=key, row=u, **{c: cond[u][c] for c, _ in lib.CONDITIONS})
    return svg(W, H, "The UK's three conditions and tests before release, by unit", body, narrow)


def story() -> None:
    global _root
    _root = ""
    st, o, w = S["story"], S["overview"], S["why"]
    quotes, drawers = Quotes(), {"cells": {}, "lanes": {}, "pairs": {}, "moments": {}}

    # The head of the poster: title, author, lead, the UK's timeline, the benchmark, the methods
    drawers["timeline"] = {}
    uk_steps = [{"html": f'<p><b>{e(t["month"])}.</b> {inline(t["text"])} ({cite_html(t["cites"])})</p>',
                 "focus": f"tl:{n}"} for n, t in enumerate(lib.timeline(D, S["timeline"]), 1)]
    uk_steps.append({"html": f'<p class="benchmark">{inline(fill(o["benchmark"]))}</p>', "focus": ""})
    uk = scrolly("timeline", uk_steps, both(uk_timeline, quotes, drawers["timeline"]), legend([
        (key_dot(BLUE, r=6), "Event, numbered as in the steps"),
        ('<svg width="10" height="16" aria-hidden="true"><line x1="5" x2="5" y1="1" y2="15" stroke="#4C5EAF" stroke-width="2"/></svg>',
         "UK record of a test before release")]),
        "activities.csv, counted primary records, and the sources each step cites")
    ms = S["data"]["methods"]
    methods = pinned("methods", len(ms),
                     '<h2 id="methods-title">Methods</h2><ol class="chevrons">'
                     + "".join(f'<li class="step"><span class="n">{i}</span><span>{inline(fill(m))}</span></li>'
                               for i, m in enumerate(ms, 1))
                     + f"</ol>{dots(len(ms))}", "methods-panel")
    it = S["intro"]
    drawers["cover"] = {}
    cover_fig = f'<figure class="figure cover" data-chart="cover">{both(cover, quotes, drawers["cover"])}</figure>'
    argument = "".join(f'<li><a href="#{e(x["anchor"])}">{e(fill(x["title"]))}</a> {inline(fill(x["text"]))}</li>'
                       for x in it["steps"])
    body = f"""<div class="poster">
<section class="intro" aria-labelledby="title">
<header class="poster-head">
<h1 id="title">{e(st["title"])}</h1>
<div class="author"><p class="name"><a href="https://lenz.wiki/">Jan Llenzl A. Dagohoy</a></p><p>{e(st["mentor"])}</p></div>
</header>
{cover_fig}
<div class="intro-body">
<div class="answer-col">
<h2 class="kicker">The question</h2><p class="question">{inline(fill(it["question"]))}</p>
<h2 class="kicker">Short answer</h2><p class="answer"><b>{e(it["answer_lead"])}</b> {inline(fill(it["answer"]))}</p>
</div>
<div><h2 class="kicker">The argument</h2><ol class="argument">{argument}</ol></div>
</div>
<p class="how">{inline(fill(it["how"]))}</p>
<a class="start" href="#start">Start reading <svg width="14" height="18" viewBox="0 0 14 18" aria-hidden="true"><path d="M7 1 V16 M1.5 10.5 L7 16 L12.5 10.5" fill="none" stroke="currentColor" stroke-width="2"/></svg></a>
</section>
<section class="uk-story" aria-labelledby="uk-title">
<h2 class="visually-hidden" id="uk-title">How the UK's access began and narrowed</h2>
<div id="start"></div>{uk}
</section>
<section class="methods-row" aria-labelledby="methods-title">
{methods}
</section>
"""

    # 1. Mandates. The steps carry the finding, so the section is its heading, the figure, and the evidence.
    ev = Evidence()
    ap = lib.access_passages(D)
    before = ap.access_reading.isin(lib.BEFORE_RELEASE_READS)
    lead = ap[before & (ap.counted == "true")]
    rest = pd.concat([ap[before & (ap.counted != "true")], ap[~before]])
    step_ev = {"before_release_passages": ev.link(
        "uk-before-release", "Read the passage" if len(lead) == 1 else f"Read the {len(lead)} passages",
        "Mandate passages that mention testing before release",
        "".join(passage_quote(r) for r in lead.itertuples()))}
    plot = both(mandate_grid, quotes, drawers["cells"])
    inner = scrolly("cells", st["mandates"], plot, legend([
        (key_dot(BLUE, r=5.5), "Mandated, activity found"), (key_cross(), "Mandated, no activity found"),
        (key_square("none", BLUE, 2), "Activity only"), (key_dot(GRAY, r=2.5), "Neither"),
        (key_ring(), "Mandated to test before model release")]),
        "mandates.csv and activities.csv, counted passages and records", step_ev, head=sec_head(1, "mandates"))
    un = lib.unmatched_pairs(D)
    gaps = "".join(f"<li>{e(u)}, {e(', '.join(g.Function.str.lower()))}</li>" for u, g in un.groupby("Unit", sort=False))
    inner += ev_line([
        ev.link("access-passages", f"{len(ap)} passages on access to models",
                f"The {len(ap)} mandate passages on access to models",
                note("Every passage that matches the search for access and release timing was read.")
                + "".join(passage_quote(r) for r in lead.itertuples())
                + "".join(passage_quote(r) for r in rest.itertuples())),
        ev.link("no-activity", fill("{n_unmatched_pairs} mandated functions with no activity"),
                fill("The {n_unmatched_pairs} mandated functions with no documented activity"),
                f'<ul class="plain-list">{gaps}</ul>'),
    ])
    body += section(1, "mandates", inner, head=False)

    # 2. Staff
    st_tab = lib.staff_table(D).sort_values("per_function", ascending=False)
    top = st_tab.per_function.max()
    shown = pd.DataFrame({
        "Unit": [f'<span class="long">{e(r.Unit)}</span><span class="short">{e(lib.short_name(D, r.unit_id))}</span>'
                 for r in st_tab.itertuples()],
        "Staff": [(f"{r.staff}+" if r.count_type == "minimum" else f"~{r.staff}" if r.count_type == "approximate"
                   else str(r.staff)) + ("*" if r.source_type == "secondary" else "") for r in st_tab.itertuples()],
        "Per function": [f'<span class="bar"><span class="trk"><span style="width:{100 * x / top:.1f}%"></span></span>'
                               f"<b>{round(x)}</b></span>" for x in st_tab.per_function],
        "Functions acted on": [f"{r.acted_on} of {r.mandated}" for r in st_tab.itertuples()],
        "Models tested": [lib.ACCESS_SUMMARY[x] for x in st_tab.access],
    })
    # The table is the figure. Each row is a mark that opens the unit's staff figure.
    low = set(lib.low_staff_ids(D))
    uf = D["unit_figures"].set_index("figure_id")
    drawers["staff"] = {}
    tab = table(shown, "Staff, staff per mandated function, functions acted on, and models tested, by unit",
                raw=("Unit", "Per function"))
    head_part, body_part = tab.split("<tbody>", 1)
    rows = body_part.split("<tr>")
    for k, r in enumerate(st_tab.itertuples(), 1):
        drawers["staff"][r.unit_id] = [{"html": figure_quote(uf.loc[[r.figure_id]].reset_index().iloc[0])}]
        rows[k] = (f'<tr class="mark"' + attrs(key=r.unit_id, title=f"{NAMES[r.unit_id]}, staff figure",
                                              row=r.unit_id, low=r.unit_id in low) + ">" + rows[k])
    plot = head_part + "<tbody>" + "<tr>".join(rows)
    if (st_tab.source_type == "secondary").any():
        plot += note("* Only secondary sources.")
    inner = scrolly("staff", st["staff"], f'<div class="staff-fig">{plot}</div>', "",
                    "unit_figures.csv, mandates.csv, and activities.csv", head=sec_head(2, "staff"))
    figs = D["unit_figures"]
    staff_figs = figs[figs.figure_type == "staff"]
    u = D["units_in"]
    missing = u[~u.unit_id.isin(st_tab.unit_id)]
    bt = lib.budget_table(D)
    budget_figs = figs[figs.figure_type == "budget"].set_index("figure_id").loc[bt.figure_id].reset_index()
    inner += ev_line([
        ev.link("staff-counted", "How staff is counted", "How staff is counted",
                prose("Staff is each unit's most recent count of all its staff. Staff per function divides it by the "
                      "number of functions the unit's counted mandate passages give it. Functions acted on are "
                      "those with at least one counted activity record.")
                + source("unit_figures.csv, mandates.csv, and activities.csv.")),
        ev.link("staff-sources", f"{len(staff_figs)} staff figures", f"The sources of all {len(staff_figs)} staff figures",
                "".join(figure_quote(r) for r in staff_figs.itertuples())
                + heading("Units without a staff count", level=4)
                + table(pd.DataFrame({"Unit": missing.jurisdiction, "Staff figure": missing.staff_status.map(lib.label)}))),
        ev.link("budgets", f"Budgets for {lib.word(bt.unit_id.nunique())} units, not comparable",
                f"Budget figures for {lib.word(bt.unit_id.nunique())} units",
                note("They differ in kind, in the period they cover, and in whether they cover the unit, "
                     "its predecessor, or its host body. Amounts are as written in the source.")
                + table(bt[["Unit", "Amount", "Kind", "Scope", "Period", "Date"]].assign(
                    Unit=lambda x: x.Unit.where(~x.Unit.duplicated(), "")))
                + "".join(figure_quote(r) for r in budget_figs.itertuples())),
    ])
    body += section(2, "staff", inner, head=False)

    # 3. Access and agreements. The steps carry the finding.
    pr = lib.prerelease_records(D)
    first = pr[pr.source_type != "secondary"].iloc[0]
    step_ev = {"first_prerelease": ev.link("first-prerelease", "Read the record",
                                           "The first record of a test before release",
                                           activity_quote(first))}
    inner = scrolly("lanes", st["lanes"], both(lanes_chart, quotes, drawers["lanes"]), legend([
        (key_bar(TRACK), "None"), (key_bar(GRAY), "Shared methods"), (key_bar(BLUE_PUBLIC), "Public models"),
        (key_bar(BLUE), "Before release"), (key_bar(PANEL, BLUE, 1.5), "Before release, secondary source only"),
        (key_dot(INK, r=4), "Established")]),
        "activities.csv and units.csv, counted records", step_ev, head=sec_head(3, "access"))
    inner += scrolly("pairs", st["pairs"], both(agreement_grid, quotes, drawers["pairs"]), legend([
        (key_dot(BLUE3, r=5.5), "First signed 2024"), (key_dot(BLUE2, r=5.5), "2025"), (key_dot(BLUE, r=5.5), "2026"),
        (key_dot(GRAY, r=2.5), "None"), (key_ring(GRAY), "Tested before release")]),
        "activities.csv and lists.csv, counted bilateral agreements",
        head=heading(fill("{n_agreement_pairs_2026} of {n_agreement_pairs} unit-developer agreements were first signed in 2026"),
                     anchor="agreements"))
    a = D["counted_activities"].set_index("activity_id")
    firsts = lib.agreement_pairs(D).sort_values("date").activity_id.drop_duplicates()
    items = []
    for r in D["reporting_influence"].itertuples():
        cite, url = lib.citation(D, "reporting_influence", r.influence_id)
        items.append(quote_html(r.evidence_quote, cite, url,
                                lead=f"{r.developer}, on findings of the {lib.short_name(D, r.unit_id)}'s unit. "
                                     + ("The statement names the unit." if r.link == "stated"
                                        else "The link to the unit is implied.")))
    inner += ev_line([
        ev.link("prerelease", f"{len(pr)} tests before release", f"All {len(pr)} records of a test before release",
                "".join(activity_quote(r) for r in pr.itertuples())),
        ev.link("agreements", f"{len(firsts)} agreement records", f"The {len(firsts)} agreement records behind the pairs",
                "".join(activity_quote(a.loc[[i]].reset_index().iloc[0]) for i in firsts)),
        ev.link("statements", fill("{n_influence} developer statements"),
                fill("{n_influence} developer statements on changing safeguards after UK and US findings"),
                "".join(items) + source("reporting_influence.csv.")),
    ])
    body += section(3, "access", inner, head=False)

    # 4. Why. Two panels: the UK's conditions by unit, then the announcements behind hypothesis 1.
    ct = lib.condition_test(D)
    cond = lib.unit_conditions(D)
    cond_steps = [{"text": w["conditions_lead"], "focus": "row:GBR"}]
    for key, label in lib.CONDITIONS:
        others = [x for x in UNITS if x != "GBR" and cond[x][key]]
        test = [x for x in others if lib.access_summary(D)[x] == "before_release"]
        has = (f"Of those, only {lib.units_prose(D, test)} {'has' if len(test) == 1 else 'have'} primary records of testing before release."
               if test else "None of those has a primary record of testing before release.")
        cond_steps.append({"html": f"<p><b>{e(label)}.</b> {e(lib.units_prose(D, others)[:1].upper() + lib.units_prose(D, others)[1:])} "
                                   f"{'shares' if len(others) == 1 else 'share'} this with the UK. {e(has)}</p>", "focus": key})
    cond_steps.append({"text": w["conditions_end"], "focus": "state:test"})
    drawers["conditions"] = {}
    moments_steps = [{"html": f'<p>{inline(w["hypotheses"])} <b>{e(w["hypothesis_a_title"])}.</b> {inline(fill(w["hypothesis_a_idea"]))}</p>', "focus": ""}]
    moments_steps += list(st["moments"])
    moments_steps.append({"text": w["hypothesis_a_data"], "focus": "near"})
    for g in lib.near_event_groups(D):
        n = len(g["units"])
        when = "during" if g["max_days"] == 0 else f"within {plural(g['max_days'], 'day', 'days')} of"
        moments_steps.append({"text": f"{lib.units_prose(D, g['units'])} announced {'its unit' if n == 1 else 'their units'} "
                                      f"{when} the {g['event']}.", "focus": f"event:{g['event_id']}"})
    moments_steps.append({"html": f'<p><b>{e(w["hypothesis_b_title"])}.</b> {inline(fill(w["hypothesis_b"]))}</p>', "focus": ""})
    moments = scrolly("moments", moments_steps, both(announcement_chart, quotes, drawers["moments"]), legend([
        (key_dot(BLUE, r=4.5), "Unit announced"), (key_square(BROWN, BROWN, 0), "Summit or meeting")]),
        "units.csv, milestones.csv, and events.csv", head=heading(w["moments_title"], anchor="hypotheses"))
    inner = scrolly("conditions", cond_steps,
                    both(lambda q, d, narrow=False: conditions_chart(q, d, drawers, narrow), quotes, drawers["conditions"]),
                    legend([(key_dot(BLUE, r=5.5), "Yes"), (key_dot(GRAY, r=2.5), "No"),
                            (key_dot(PANEL, BLUE, 1.5, r=4.5), "Tested, from a secondary source only")])
                    + f'<p class="legend-note">{e(w["conditions_note"])}</p>',
                    "units.csv, unit_evidence.csv, milestones.csv, and activities.csv", head=sec_head(4, "why"))
    inner += moments
    FIGURE_FILES[-2:] = FIGURE_FILES[-2:][::-1]     # the conditions figure comes first on the page
    prox = lib.announcement_proximity(D).copy()
    prox["Days apart"] = [f"{n}+" if r else str(n) for n, r in zip(prox["Days apart"], prox["At least"])]
    inner += ev_line([
        ev.link("conditions", "Units that share each condition", "Units that share each of the UK's conditions",
                table(ct[["Condition", "Other units with it", "Of those, test before release"]])
                + note(w["conditions_note"]) + source("units.csv and activities.csv.")),
        ev.link("days-apart", "Days from each announcement to the nearest event",
                "Days from each announcement to the nearest summit or meeting",
                table(prox[["Unit", "Announced", "Nearest summit or meeting", "Days apart"]])
                + note(f"Zero means during the event. {lib.NEAR_EVENT_DAYS} days or fewer counts as near. Where a "
                       f"date is known only to the month, the count starts from the month's first day, so it is a "
                       f"minimum and is marked with a plus sign.")
                + source("units.csv and events.csv.")),
    ])
    body += section(4, "why", inner, head=False)

    # 5. Legal powers. The spectrum pins, and each unit's chip opens the evidence on where its powers sit.
    groups = lib.power_groups(D)
    pr_primary = lib.prerelease_records(D).query("source_type != 'secondary'")
    tests = set(pr_primary.unit_id)
    group_of = {r.unit_id: lib.power_group(r) for r in D["units_in"].itertuples()}
    drawers["powers"] = {}
    rows = ""
    for g in groups.itertuples():
        ids = [x for x in UNITS if group_of.get(x) == g.key]
        chips = ""
        for x in ids:
            drawers["powers"][x] = power_blocks(x, quotes, pr_primary[pr_primary.unit_id == x])
            chips += (f'<li class="chip mark{" on" if x in tests else ""}" tabindex="0" role="button" aria-pressed="false" '
                      f'aria-label="{e(NAMES[x])}. Open the evidence on where its powers sit." '
                      + attrs(key=x, title=f"{NAMES[x]}, where powers over developers sit", state=g.key, tested=x in tests)
                      + f">{e(lib.short_name(D, x))}</li>")
        how = st.get("powers_how", {})
        who = "; ".join(lib.short_name(D, x).removeprefix("the ") + (f", {how[x]}" if x in how else "") for x in g.test_units)
        count = f"{g.n_test} of {g.n_units} test before release" + (f" ({who})" if who else "")
        rows += (f'<div class="group"><p class="group-name"><b>{e(g.Group)}</b> <span>{e(groups.loc[g.Index, "Where powers sit"])}</span></p>'
                 f'<ul class="chips">{chips}</ul><p class="group-count">{e(count)}</p></div>')
    spectrum = f'<div class="spectrum"><p class="end soft">Soft</p><div class="groups">{rows}</div><p class="end hard">Hard</p></div>'
    enf = D["counted_activities"][D["counted_activities"].activity_type == "enforcement_action"].sort_values("date")
    links = []
    if len(enf):
        links.append(ev.link("eu-requests", f"The EU AI Office's {len(enf)} requests for information",
                             f"The EU AI Office's {len(enf)} requests for information since " + fill("{first_enforcement_month}"),
                             "".join(activity_quote(r) for r in enf.itertuples())))
    links.append(ev.link("powers", "Where powers sit, unit by unit", "Where powers sit, unit by unit",
                         table(lib.units_table(D)[["Unit", "Legal basis", "Powers over developers", "Placed in or under"]])
                         + source("units.csv, unit_evidence.csv, lists.csv, and activities.csv.")
                         + heading("Legal status of every mandate document", level=4) + table(lib.legal_status_table(D).drop(columns=["Documents"]))))
    step_ev = {"eu_requests": links[0]} if len(enf) else {}
    inner = scrolly("powers", st["powers"], spectrum, legend([
        ('<span class="chip on key">UK</span>', "A counted primary record of a test before release"),
        ('<span class="chip key">EU</span>', "None found")]),
        "units.csv, unit_evidence.csv, and activities.csv", step_ev, head=sec_head(5, "powers"))
    inner += ev_line(links[1:] if len(enf) else links)
    body += section(5, "powers", inner, head=False)

    # 6. What it means
    p = D["passages"].set_index("passage_id")
    step_ev = {"eu_access": ev.link("eu-access", "The EU AI Act on access to models", "The EU AI Act on access to models",
                                    passage_quote(p.loc[["EU-02-P072"]].reset_index().iloc[0]))}
    texts = {"finding": FINDINGS[6]["text"], "prevents": w["prevents"], "change": w["change"]}
    steps = []
    for x in st["recap"]:
        text = inline(fill(texts[x["from"]] if "from" in x else x["text"]))
        lead = f"<b>{e(x['lead'])}</b> " if "lead" in x else ""
        steps.append({**x, "html": f"<p>{lead}{text}</p>"})
    drawers["recap"] = {}
    recap_drawers = drawers["recap"]
    inner = scrolly("recap", steps, both(lambda q, d, narrow=False: recap_chart(q, d, drawers, narrow), quotes, recap_drawers),
                    legend([(key_dot(BLUE, r=5.5), "Yes"), (key_dot(GRAY, r=2.5), "No"),
                            (key_dot(PANEL, BLUE, 1.5, r=4.5), "Tested, from a secondary source only")]),
                    "mandates.csv, activities.csv, units.csv, and unit_evidence.csv", step_ev,
                    head=sec_head(6, "what-it-means"))
    body += section(6, "what-it-means", inner, head=False)
    drawers["evidence"] = ev.drawer

    cl = S["closing"]
    body += f"""<section class="closing reveal" aria-labelledby="closing-title">
<h2 id="closing-title">{e(cl["title"])}</h2>
<div class="intro-body"><div class="answer-col">
<h3 class="kicker">The question</h3><p class="question">{inline(fill(cl["question"]))}</p>
<h3 class="kicker">The answer</h3><p class="answer"><b>{e(cl["answer_lead"])}</b> {inline(fill(cl["answer"]))}</p></div>
<div><h3 class="kicker">What the figures showed</h3><ol class="showed">{"".join(
    f'<li><b>{inline(fill(x["point"]))}</b> {inline(fill(x["detail"]))} <a class="see" href="#{e(x["anchor"])}">{e(x["see"])}</a></li>'
    for x in cl["argument"])}</ol></div></div>
</section>"""

    # The limitations on a screen of their own, then the references and the ways into the data
    body += f"""</div>
<section class="limits reveal" aria-labelledby="limits-title"><div class="inner">
<h2 id="limits-title">Limitations</h2><p>{inline(fill(S["data"]["limitations"]))}</p>
</div></section>"""
    explore = [("records", "Records", "Search every mandate passage and activity record, with its exact quote and source."),
               ("data#download", "Download the data", "Every table of the dataset as CSV files, with the codebook, in one zip file."),
               ("data#methods", "Methods", "How the passages and records were found and coded, and how AI was used."),
               ("codebook", "Codebook", "What every column and code in the tables means.")]
    body += (f'<section class="refs reveal" aria-labelledby="refs-title"><div class="inner">'
             f'<div><h2 id="refs-title">References</h2><ul>{references()}</ul>'
             f'<p class="note">This is not the full bibliography. The sources for the dataset are not all listed here.</p></div>'
             f'<div><h2 id="explore-title">Explore the dataset</h2><nav class="explore" aria-labelledby="explore-title">'
             + "".join(f'<a href="{e(href(t))}"><b>{e(label)}</b><span>{e(text)}</span></a>' for t, label, text in explore)
             + "</nav></div></div></section>")
    write_page("", body, tab="", quotes=quotes, drawers=drawers, cls="story")


# ----------------------------------------------------------------- the other pages


def records() -> None:
    global _root
    _root = "../"
    recs = []
    for r in D["passages"].itertuples():
        cite, url = lib.citation(D, "passages", r.passage_id)
        recs.append({
            "k": "passage", "id": r.passage_id, "u": lib.passage_units(r, D), "d": r.doc_date,
            "lead": "Mandate passage. " + passage_lead(r), "q": r.passage_text, "tr": r.passage_translation_en,
            "tb": TRANSLATED_BY.get(r.passage_translation_source, "Translation"), "c": cite, "url": url,
            "n": r.counted == "true", "f": [f for f in lib.FUNCTIONS if getattr(r, f"function_{f}") == "true"],
            "meta": f"{lib.label(r.doc_legislative_status)}. {lib.fmt_date(r.doc_date, r.doc_date_precision)}. "
                    f"{lib.label(r.passage_quote_check)}.",
        })
    for r in D["activities"].itertuples():
        cite, url = lib.citation(D, "activities", r.activity_id)
        recs.append({
            "k": "activity", "id": r.activity_id, "u": [r.unit_id], "d": r.date,
            "lead": "Activity record. " + activity_lead(r), "q": r.evidence_quote, "tr": r.quote_translation_en,
            "tb": TRANSLATED_BY.get(r.quote_translation_source, "Translation"), "c": cite, "url": url,
            "n": r.counted == "true", "f": [f for f in lib.FUNCTIONS if getattr(r, f"function_{f}") == "true"],
            "meta": f"{lib.label(r.activity_type)}. Access to models, {lib.label(r.access_level).lower()}. "
                    f"{lib.label(r.source_type)} source. {lib.label(r.quote_check)}.",
        })
    recs.sort(key=lambda x: (x["d"] == "", x["d"], x["id"]))

    unit_ids = UNITS + [u for u in D["units"].unit_id if u not in UNITS]
    unit_opts = "".join(f'<option value="{e(u)}">{e(NAMES[u])}</option>' for u in unit_ids)
    fn_opts = "".join(f'<option value="{e(f)}">{e(D["function_labels"].get(f, f))}</option>' for f in lib.FUNCTIONS)
    main = prose("Every mandate passage and activity record, with its exact quote and source. "
                 "The filters below change the address of the page, so a search can be shared as a link.")
    main += f"""<form id="filters" class="filters" role="search" aria-label="Filter the records">
<label class="wide">Search quotes and translations<input type="search" name="q" placeholder="For example, pre-deployment"></label>
<label>Unit<select name="unit"><option value="">All units</option>{unit_opts}</select></label>
<label>Function<select name="fn"><option value="">Any function</option>{fn_opts}</select></label>
<div class="checks wide">
<label><input type="checkbox" name="passage" checked> Mandate passages</label>
<label><input type="checkbox" name="activity" checked> Activity records</label>
<label><input type="checkbox" name="counted" checked> Counted only</label>
</div>
</form>
<p class="note" id="count" aria-live="polite"></p>
<div class="results" id="results"></div>
<noscript><p>The search needs JavaScript. The full data is on the <a href="{e(href('data#download'))}">data page</a>.</p></noscript>"""
    data_json = f'<script type="application/json" id="records">{to_json({"records": recs})}</script>'
    write_page("records", two_columns("Search every record", main, wide=True), tab="Records",
               data_json=data_json, scripts=("records.js",))


def data_page() -> None:
    global _root
    _root = "../"
    dp = S["data"]
    files = sorted(lib.DATA.glob("*.csv"))
    main = heading("Methods", anchor="methods", level=2)
    main += '<ol class="methods">' + "".join(f"<li>{inline(fill(s))}</li>" for s in dp["methods"]) + "</ol>"
    main += prose("Limitations. " + fill(dp["limitations"]))
    main += heading("Files behind each figure", anchor="files", level=3)
    rows = sorted(dict(FIGURE_FILES).items(), key=lambda x: x[0].replace("The UK's", "Section 0"))
    main += table(pd.DataFrame({"Figure": [t for t, _ in rows], "Files in the download": [f for _, f in rows]}))
    main += prose("Every figure uses counted passages and records only.")
    main += heading("How AI was used", anchor="ai", level=2)
    main += markdown.markdown(lib.fill(S["disclosure"]["text"]))
    main += heading("What counts", level=2)
    main += markdown.markdown(
        "- A **mandate passage** counts if its document names the unit, it states a task rather than "
        "resources or a completed activity, and it assigns the task to the unit rather than another body.\n"
        "- An **activity record** counts if its source names the unit as actor or co-actor and the evidence "
        "is strong or moderate.\n"
        "- **Testing before release** means a record whose source states the model was tested before release.")
    main += heading("Download the data", anchor="download", level=2)
    zip_bytes = lib.data_zip()
    (OUT / "data").mkdir(parents=True, exist_ok=True)
    (OUT / "data" / "aisi_dataset.zip").write_bytes(zip_bytes)
    main += prose(f"All {len(files)} tables and the codebook, as CSV files in one zip file.")
    main += (f'<p class="button-link"><a href="aisi_dataset.zip" download>Download the data and codebook</a> '
             f'(zip, {len(zip_bytes) / 1e6:.1f} MB)</p>')
    main += heading("Codebook", anchor="codebook", level=2)
    main += prose("The codebook defines every column and code in the tables. [Read the codebook](codebook).")

    margin = margin_head("The tables", "Rows in each file of the download")
    margin += table(pd.DataFrame({"File": [f.name for f in files],
                                  "Rows": [len(pd.read_csv(f, dtype=str, keep_default_na=False)) for f in files]}))
    write_page("data", two_columns(dp["title"], main, margin), tab="Data")


def codebook() -> None:
    global _root
    _root = "../"
    text = (ROOT / "docs" / "codebook.md").read_text(encoding="utf-8")
    main = f'<div class="codebook">{markdown.markdown(text, extensions=["tables"])}</div>'
    write_page("codebook", two_columns("Codebook", main, wide=True), nav="data", tab="Codebook")


def build() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    for f in ("style.css", "site.js", "records.js"):
        shutil.copy(WEB / f, OUT / "assets" / f)
    (OUT / ".nojekyll").write_text("")      # GitHub Pages serves the files as they are
    for make in (story, records, data_page, codebook):
        make()
    pages = sorted(p.relative_to(OUT) for p in OUT.rglob("index.html"))
    print(f"Built {len(pages)} pages into {OUT.relative_to(ROOT)}/: " + ", ".join(str(p.parent) for p in pages))


if __name__ == "__main__":
    build()
