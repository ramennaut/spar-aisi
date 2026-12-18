"""Build the AI Safety Institutes site into _site/ as plain HTML, CSS, and JavaScript.

    python build.py
    python -m http.server -d _site 8000     # then open http://localhost:8000

Every number and table comes from lib.py, which reads data/ and status.toml.
The pages need no server code: web/site.js makes the figures clickable and
web/records.js filters the records page. To update the site, replace the files
in data/, edit status.toml if needed, and run this script again.
"""

from __future__ import annotations

import html
import json
import re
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
UNITS = lib.unit_order(D)
FINDINGS = {f["n"]: f for f in S["findings"]}
TRANSLATED_BY = {"machine": "Machine translation", "claude": "Translation by Claude",
                 "official": "Official translation"}

# Design tokens (design/DESIGN.md, "Tokens" and "Data colors")
PAPER, INK, BODY, MUTED = "#FFFDF2", "#1C1B19", "#3D3A34", "#5F5B52"
RULE, ROW, QUIET = "#E6E0CC", "#EFE9D6", "#E4DFD2"
BLUE, BLUE2, BLUE3 = "#4C5EAF", "#7783C6", "#A9B2DC"

# The nav, in the poster's order: (folder, label). The overview is the site's root.
NAV = [("", "Overview"), ("mandates", "Mandates"), ("staff", "Staff"), ("access", "Access"),
       ("why", "Why"), ("records", "Records"), ("data", "Data")]

# The relative path from the page being built to the site's root ("" or "../")
_root = ""


# ----------------------------------------------------------------- text


def e(text) -> str:
    return html.escape(str(text), quote=True)


def lines(text: str) -> str:
    """Escape a quote and keep its line breaks."""
    return e(text).replace("\n", "<br>")


def href(target: str) -> str:
    """A link to a page of the site ('mandates#powers', 'data', '') or to the web."""
    if target.startswith(("http://", "https://", "mailto:")):
        return target
    path, _, frag = target.partition("#")
    path = path.strip("/")
    url = _root + (path + "/" if path else "") + "index.html"
    return url + ("#" + frag if frag else "")


def inline(text: str) -> str:
    """Escape text and turn [label](page) into a link."""
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{e(href(m[2]))}">{m[1]}</a>',
                  html.escape(text, quote=False))


def fill(text: str) -> str:
    """Fill {braces} from the data and capitalize each sentence that starts with one."""
    return re.sub(r"(^|[.?!]\s+)([a-z])", lambda m: m[1] + m[2].upper(), lib.fill(text))


def to_json(obj) -> str:
    """JSON that is safe inside a script element."""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


# ----------------------------------------------------------------- components
# The few building blocks every page uses (DESIGN.md, "Components").


def prose(*paragraphs: str) -> str:
    return "".join(f"<p>{inline(p)}</p>" for p in paragraphs)


def question(key: str, hypothesis: bool = True) -> str:
    """The italic line under a page heading that names the paper's research question."""
    rq, n = S[key], key[-1]
    text = f"Question {n}. {rq['question']}"
    if hypothesis:
        text += f" Hypothesis {n}. " + re.sub(r"^H\d\.\s*", "", rq["hypothesis"])
    return f'<p class="question">{e(text)}</p>'


def answer(key: str) -> str:
    rq = S[key]
    paras = [f"{rq['verdict']}. {fill(rq['status'])}"]
    if rq.get("open"):
        paras.append(f"Still open. {rq['open']}")
    return prose(*paras)


def heading(text: str, anchor: str | None = None, level: int = 3) -> str:
    """h2 for the poster's numbered findings, h3 for figure titles, h4 for minor parts."""
    ident = f' id="{e(anchor)}"' if anchor else ""
    return f"<h{level}{ident}>{e(text)}</h{level}>"


def note(text: str) -> str:
    return f'<p class="note">{inline(text)}</p>'


def source(text: str) -> str:
    return f'<p class="source">Data source: {inline(text)}</p>'


def table(df: pd.DataFrame, label: str = "") -> str:
    """A plain table. The first column names each row. Columns of whole numbers align right."""
    df = df.astype(str)
    num = [bool(len(df)) and df[c].str.fullmatch(r"\d+").all() for c in df.columns]
    cls = lambda j: ' class="num"' if num[j] else ""
    head = "".join(f'<th scope="col"{cls(j)}>{e(c)}</th>' for j, c in enumerate(df.columns))
    body = ""
    for row in df.itertuples(index=False):
        cells = "".join((f'<th scope="row"{cls(j)}>{e(v)}</th>' if j == 0 else f"<td{cls(j)}>{e(v)}</td>")
                        for j, v in enumerate(row))
        body += f"<tr>{cells}</tr>"
    aria = f' aria-label="{e(label)}"' if label else ""
    return f'<div class="table-wrap"><table{aria}><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def more(summary: str, inner: str) -> str:
    """A plain link that opens the rest."""
    return f'<details class="more"><summary>{e(summary)}</summary>{inner}</details>'


def quote_html(text: str, cite: str, url: str, *, lead: str = "",
               translation: str = "", translated_by: str = "") -> str:
    """A lead-in, the exact quote as a block quotation, and its author-year citation."""
    out = '<div class="quote">'
    if lead:
        out += f'<p class="lead-in">{e(lead)}</p>'
    c = f'<a href="{e(url)}">{e(cite)}</a>' if url else e(cite)
    out += f"<blockquote>{lines(text)} ({c})</blockquote>"
    if translation:
        who = TRANSLATED_BY.get(translated_by, "Translation")
        out += f'<p class="translation">{e(who)}. {lines(translation)}</p>'
    return out + "</div>"


def activity_lead(r) -> str:
    return f"{NAMES[r.unit_id]}, {lib.fmt_date(r.date, r.date_precision)}. Record {r.activity_id}."


def activity_quote(r) -> str:
    cite, url = lib.citation(D, "activities", r.activity_id)
    return quote_html(r.evidence_quote, cite, url, lead=activity_lead(r),
                      translation=r.quote_translation_en, translated_by=r.quote_translation_source)


def passage_lead(r) -> str:
    units = lib.join_and([NAMES[u] for u in lib.passage_units(r, D)])
    where = f", {r.location}" if r.location else ""
    counted = "" if r.counted == "true" else " Not counted, since it gives the task to another body."
    return f"{units}. {r.doc_title}{where}. Passage {r.passage_id}.{counted}"


def passage_quote(r) -> str:
    cite, url = lib.citation(D, "passages", r.passage_id)
    return quote_html(r.passage_text, cite, url, lead=passage_lead(r),
                      translation=r.passage_translation_en, translated_by=r.passage_translation_source)


def figure_quote(r) -> str:
    cite, url = lib.citation(D, "unit_figures", r.figure_id)
    return quote_html(r.evidence_quote, cite, url, lead=f"{NAMES[r.unit_id]}. Figure {r.figure_id}.",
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
# Each figure is an SVG drawn here. A clickable mark is <g class="mark" data-key=...>;
# web/site.js shows the panel for its key under the figure. The quotes the panels need
# go into the page once, in the Quotes registry, and panels refer to them by id.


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


def blocks_html(blocks: list[dict], quotes: Quotes) -> str:
    """The same rendering as renderBlocks in web/site.js, for panels shown before any click."""
    out = ""
    for b in blocks:
        if "p" in b:
            out += f"<p>{b['p']}</p>"
        elif "h" in b:
            out += f"<h4>{e(b['h'])}</h4>"
        elif "q" in b:
            items = [quotes[k] for k in b["q"]]
            out += quotes_with_more(items, b.get("more", ""), first=b.get("first") or len(items))
    return out


def svg_text(x, y, text, cls="label", anchor="start", extra="") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" dy="0.35em" text-anchor="{anchor}" class="{cls}"{extra}>'
            f"{e(text)}</text>")


def mark(key: str, tip: list[tuple[str, str]], aria: str, inner: str, focus: bool = True) -> str:
    """A clickable mark. Marks with nothing to read get no tab stop, so keyboard users skip them."""
    attrs = (f' tabindex="0" role="button" aria-pressed="false" aria-label="{e(aria)}"' if focus
             else ' aria-hidden="true"')
    return (f'<g class="mark" data-key="{e(key)}" data-tip="{e(json.dumps(tip, ensure_ascii=False))}"{attrs}>'
            f"{inner}</g>")


def svg(width: int, height: float, label: str, body: str) -> str:
    return (f'<svg class="plot" viewBox="0 0 {width} {height:.0f}" width="{width}" height="{height:.0f}" '
            f'role="group" aria-label="{e(label)}">{body}</svg>')


def column_label(cx: float, bottom: float, text: str) -> str:
    """A column label above a grid, on two lines if it has two words."""
    words = text.split(" ")
    if len(words) == 1:
        return svg_text(cx, bottom - 12, text, "col", "middle")
    first, rest = words[0], " ".join(words[1:])
    return svg_text(cx, bottom - 26, first, "col", "middle") + svg_text(cx, bottom - 11, rest, "col", "middle")


# Legend keys, drawn like the chart's marks
def key_bar(fill: str, stroke: str = "", width: float = 1.5) -> str:
    stroke = stroke or fill
    return (f'<svg width="22" height="12" aria-hidden="true"><rect x="0.75" y="0.75" width="20.5" height="10.5" '
            f'rx="2" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/></svg>')


def key_thin(fill: str) -> str:
    return f'<svg width="22" height="12" aria-hidden="true"><rect x="0" y="4" width="22" height="4" rx="2" fill="{fill}"/></svg>'


def key_dot(fill: str, stroke: str = "none", width: float = 0, r: float = 6) -> str:
    return (f'<svg width="16" height="16" aria-hidden="true"><circle cx="8" cy="8" r="{r}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{width}"/></svg>')


def key_ring() -> str:
    return (f'<svg width="18" height="18" aria-hidden="true"><circle cx="9" cy="9" r="7.5" fill="none" '
            f'stroke="{INK}" stroke-width="1.5"/></svg>')


def key_square(fill: str, stroke: str, width: float) -> str:
    return (f'<svg width="14" height="14" aria-hidden="true"><rect x="2" y="2" width="10" height="10" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"/></svg>')


def key_cross() -> str:
    return (f'<svg width="14" height="14" aria-hidden="true"><path d="M2.5 2.5 L11.5 11.5 M11.5 2.5 L2.5 11.5" '
            f'stroke="{INK}" stroke-width="2"/></svg>')


def legend(items: list[tuple[str, str]]) -> str:
    return '<div class="legend">' + "".join(f"<span>{k}{e(text)}</span>" for k, text in items) + "</div>"


def figure(name: str, plot: str, legend_html: str, src: str, panel_default: str = "") -> str:
    return (f'<div class="figure" data-chart="{name}"><div class="plot-wrap">{plot}</div>{legend_html}'
            f'{source(src)}<div class="panel" id="panel-{name}" aria-live="polite">{panel_default}</div></div>')


def mandate_grid(quotes: Quotes, panels: dict) -> str:
    """Unit by function grid, in the poster's encoding (DESIGN.md, poster section 1)."""
    mat = lib.mandate_activity_matrix(D)
    S0, S1, S2, S3 = lib.MATRIX_STATES   # mandate and activity, mandate only, activity only, neither
    W, gut, head, rh = 640, 128, 46, 32
    cw = (W - gut) / len(lib.FUNCTIONS)
    H = head + rh * len(UNITS) + 4
    body = "".join(column_label(gut + cw * (j + 0.5), head, lib.FUNCTION_SHORT[f]) for j, f in enumerate(lib.FUNCTIONS))
    body += "".join(svg_text(gut - 14, head + rh * (i + 0.5), NAMES[u], "label", "end") for i, u in enumerate(UNITS))
    p, a = D["counted_passages"], D["counted_activities"]
    for r in mat.to_dict("records"):
        i, j = UNITS.index(r["unit_id"]), lib.FUNCTIONS.index(r["code"])
        x0, y0 = gut + cw * j, head + rh * i
        cx, cy = x0 + cw / 2, y0 + rh / 2
        inner = f'<rect class="hit" x="{x0:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{rh}"/>'
        state = r["State"]
        if state == S0:
            inner += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" fill="{BLUE}"/>'
        elif state == S1:
            inner += (f'<path d="M{cx - 4.5:.1f} {cy - 4.5:.1f} L{cx + 4.5:.1f} {cy + 4.5:.1f} M{cx + 4.5:.1f} {cy - 4.5:.1f} '
                      f'L{cx - 4.5:.1f} {cy + 4.5:.1f}" stroke="{INK}" stroke-width="2"/>')
        elif state == S2:
            inner += f'<rect x="{cx - 5:.1f}" y="{cy - 5:.1f}" width="10" height="10" fill="none" stroke="{BLUE}" stroke-width="2"/>'
        else:
            inner += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.9" fill="{PAPER}" stroke="{RULE}" stroke-width="1.2"/>'
        if r["Before release passages"] > 0:
            inner += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="11.5" fill="none" stroke="{INK}" stroke-width="1.5"/>'
        unit, func = NAMES[r["unit_id"]], r["Function"]
        n_p, n_a = r["Mandate passages"], r["Activity records"]
        key = f"{r['unit_id']}.{r['code']}"
        body += mark(key, [("Unit", unit), ("Function", func), ("State", state),
                           ("Mandate passages", str(n_p)), ("Activity records", str(n_a))],
                     f"{unit}, {func}. {state}.", inner, focus=state != S3)

        ps = p[(p[f"unit_{r['unit_id']}"] == "true") & (p[f"function_{r['code']}"] == "true")]
        acts = a[(a.unit_id == r["unit_id"]) & (a[f"function_{r['code']}"] == "true")].sort_values("date")
        blocks = [{"p": e(f"{unit}, {func.lower()}. {plural(n_p, 'counted mandate passage', 'counted mandate passages')} "
                          f"and {plural(n_a, 'counted activity record', 'counted activity records')}.")}]
        if len(ps):
            blocks += [{"h": "Mandate passages"},
                       {"q": [quotes.passage(x) for x in ps.itertuples()], "first": 3, "more": "Read the other {n} passages"}]
        if len(acts):
            blocks += [{"h": "Activity records"},
                       {"q": [quotes.activity(x) for x in acts.itertuples()], "first": 3, "more": "Read the other {n} records"}]
        panels[key] = blocks
    return svg(W, H, "Mandated functions and documented activity, by unit and function", body)


def lanes_chart(quotes: Quotes, panels: dict) -> str:
    """One lane per unit, stepping up as records show more access to models (poster section 3a)."""
    lanes = lib.access_lanes(D)
    W, gut, top, rh = 640, 128, 6, 30
    x1 = W - 8
    tmin, tmax = lanes.start.min() - pd.Timedelta(days=20), lib.data_cutoff()
    X = lambda t: gut + (t - tmin) / (tmax - tmin) * (x1 - gut)
    bottom = top + rh * len(UNITS)
    H = bottom + 30
    body = ""
    t = pd.Timestamp(year=tmin.year, month=1, day=1)      # ticks on January 1 and July 1
    while t < tmin:
        t += pd.DateOffset(months=6)
    while t <= tmax:
        x = X(t)
        body += f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{bottom}" stroke="{ROW}"/>'
        body += svg_text(x, bottom + 16, t.strftime("%b %Y"), "axis", "middle")
        t += pd.DateOffset(months=6)
    body += "".join(svg_text(gut - 14, top + rh * (i + 0.5), NAMES[u], "label", "end") for i, u in enumerate(UNITS))

    fills = dict(zip(lib.LANE_STATES, [QUIET, PAPER, INK, PAPER, BLUE]))
    strokes = dict(zip(lib.LANE_STATES, [QUIET, INK, INK, BLUE, BLUE]))
    a = D["counted_activities"]
    dots = ""
    for uid, segs in lanes.groupby("unit_id", sort=False):
        i = UNITS.index(uid)
        cy = top + rh * (i + 0.5)
        segs = segs.reset_index(drop=True)
        unit = NAMES[uid]
        for k, s in segs.iterrows():
            last = k == len(segs) - 1
            end = s.end if last else s.end - pd.Timedelta(days=4)     # a small gap between steps
            xa, xb = X(s.start), max(X(end), X(s.start) + 2)
            inner = f'<rect class="hit" x="{xa:.1f}" y="{cy - rh / 2:.1f}" width="{max(X(s.end) - xa, 6):.1f}" height="{rh}"/>'
            if s.Access == "None":
                inner += f'<rect x="{xa:.1f}" y="{cy - 2:.1f}" width="{xb - xa:.1f}" height="4" rx="2" fill="{QUIET}"/>'
            else:
                inner += (f'<rect x="{xa + 0.75:.1f}" y="{cy - 5.25:.1f}" width="{max(xb - xa - 1.5, 1):.1f}" height="10.5" '
                          f'rx="2" fill="{fills[s.Access]}" stroke="{strokes[s.Access]}" stroke-width="1.5"/>')
            tip = [("Unit", unit), ("Access", s.Access), ("From", s.From),
                   ("To", "the cutoff" if last else s.end.strftime("%B %Y")),
                   ("First record", s.record_id or "None")]
            if k == 0:
                tip.append(("Established", lib.fmt_date(s.start.strftime("%Y-%m-%d"))))
            key = f"{uid}.{s.Access}"
            body += mark(key, tip, f"{unit}, {s.Access.lower()}, from {s.From}.", inner)

            sub = a[a.unit_id == uid].sort_values("date")
            want = {"Shared methods": sub.access_level == "methods_only",
                    "Public models": sub.access_level == "released_model",
                    "Before release": (sub.access_level == "unreleased_model") & (sub.source_type != "secondary"),
                    "Before release, secondary source": (sub.access_level == "unreleased_model") & (sub.source_type == "secondary"),
                    }.get(s.Access)
            recs = sub[want] if want is not None else sub.iloc[0:0]
            if recs.empty:
                panels[key] = [{"p": e(f"{unit} has no counted record of access to models in this period.")}]
            else:
                head = (f"{unit}, {s.Access.lower()}. "
                        + ("1 counted record." if len(recs) == 1 else f"{len(recs)} counted records, oldest first."))
                panels[key] = [{"p": e(head)}, {"q": [quotes.activity(x) for x in recs.itertuples()], "first": 3,
                                                "more": "Read the other {n} records"}]
        dots += f'<circle cx="{X(segs.start.iloc[0]):.1f}" cy="{cy:.1f}" r="3.5" fill="{INK}" pointer-events="none"/>'
    return svg(W, H, "Access to models by unit, from establishment to the data cutoff", body + dots)


def agreement_grid(quotes: Quotes, panels: dict) -> str:
    """Unit by developer grid of bilateral agreements, shaded by the year of the first (poster section 3b)."""
    g = lib.agreement_grid(D)
    devs = list(dict.fromkeys(g.Developer))
    W, gut, head, rh = 640, 128, 46, 32
    cw = (W - gut) / len(devs)
    H = head + rh * len(UNITS) + 4
    body = "".join(column_label(gut + cw * (j + 0.5), head, d) for j, d in enumerate(devs))
    body += "".join(svg_text(gut - 14, head + rh * (i + 0.5), NAMES[u], "label", "end") for i, u in enumerate(UNITS))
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
            inner += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="8.7" fill="{ramp.get(year, BLUE)}" stroke="{PAPER}" stroke-width="2"/>'
        else:
            inner += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.9" fill="{PAPER}" stroke="{RULE}" stroke-width="1.2"/>'
        if tested:
            inner += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="13.4" fill="none" stroke="{INK}" stroke-width="1.5"/>'
        unit, dev = NAMES[r["unit_id"]], r["Developer"]
        key = f"{r['unit_id']}.{dev}"
        body += mark(key, [("Unit", unit), ("Developer", dev), ("First signed", year or "None"),
                           ("Tested before release", "Yes" if tested else "No")],
                     f"{unit} and {dev}. " + (f"First signed {year}." if year else "No agreement."), inner, focus=bool(year))
        ids = [x for x in devl[devl.value == dev].record_id
               if x in a.index and a.loc[x, "unit_id"] == r["unit_id"]
               and a.loc[x, "activity_type"] == "agreement" and a.loc[x, "agreement_form"] == "bilateral"]
        recs = a.loc[ids].reset_index().sort_values("date")
        head_text = f"{unit} and {dev}. " + ("No counted agreement." if recs.empty else "1 counted agreement."
                                             if len(recs) == 1 else f"{len(recs)} counted agreements, oldest first.")
        panels[key] = [{"p": e(head_text)}] + ([{"q": [quotes.activity(x) for x in recs.itertuples()]}] if len(recs) else [])
    return svg(W, H, "Bilateral agreements by unit and developer", body)


def announcement_chart(quotes: Quotes, panels: dict) -> str:
    """Unit announcements against summits and Network meetings, on one vertical time line (poster section 4)."""
    W, H, top, pad = 640, 640, 12, 12
    start, end = pd.Timestamp("2023-10-01"), lib.data_cutoff()
    Y = lambda t: top + (t - start) / (end - start) * (H - top - pad)
    gap = round(17 * (end - start).days / (H - top - pad))    # 17px between labels on one side, in days
    t = lib.announcement_timeline(D, gap)
    spine, axis_x = 340, 64
    body = ""
    m = pd.Timestamp("2024-01-01")
    while m <= end:
        y = Y(m)
        body += f'<line x1="{axis_x + 12}" x2="{W}" y1="{y:.1f}" y2="{y:.1f}" stroke="{ROW}"/>'
        body += svg_text(axis_x, y, m.strftime("%b %Y"), "axis", "end")
        m += pd.DateOffset(months=6)
    body += f'<line x1="{spine}" x2="{spine}" y1="{top}" y2="{H - pad}" stroke="{INK}" stroke-width="1.5"/>'
    evs = D["events"].set_index("event_id")
    ms_all = D["milestones"].set_index("milestone_id")
    half = gap / 2
    for r in t.itertuples():
        side = -1 if r.kind == "unit" else 1
        y, ly = Y(r.date), Y(r.label_date)
        xm, xl, xt = spine + side * 9, spine + side * 30, spine + side * 34
        band = Y(r.label_date + pd.Timedelta(days=half)) - Y(r.label_date - pd.Timedelta(days=half))
        hx = spine if side == 1 else axis_x + 12
        inner = f'<rect class="hit" x="{hx:.1f}" y="{ly - band / 2:.1f}" width="{(W - spine) if side == 1 else (spine - hx):.1f}" height="{band:.1f}"/>'
        inner += f'<line x1="{xm:.1f}" x2="{xl:.1f}" y1="{y:.1f}" y2="{ly:.1f}" stroke="{MUTED}"/>'
        if r.kind == "unit":
            inner += (f'<circle cx="{xm:.1f}" cy="{y:.1f}" r="4.7" fill="{BLUE if r.near else PAPER}" '
                      f'stroke="{BLUE}" stroke-width="1.5"/>')
            detail = f"Nearest event {r.Nearest}, {r.Gap} away"
        else:
            inner += f'<rect x="{xm - 3.7:.1f}" y="{y - 3.7:.1f}" width="7.4" height="7.4" fill="{INK}"/>'
            detail = "Summit or Network meeting"
        inner += svg_text(xt, ly, r.Label, "label", "end" if side == -1 else "start")
        body += mark(r.id, [("Name", r.Label), ("Date", r.When), ("", detail)], f"{r.Label}, {r.When}.", inner)

        if r.kind == "unit":
            ms = ms_all.loc[r.id]
            cite, url = lib.citation(D, "milestones", r.id)
            mq = quotes.other("m:" + r.id, quote_html(ms.evidence_quote, cite, url, lead=f"{r.Label}, {r.When}. Milestone {r.id}.",
                                                      translation=ms.quote_translation_en,
                                                      translated_by=ms.quote_translation_source))
            said = f"{r.Label} announced its unit on {r.When}." if ms.date_precision == "day" else \
                f"{r.Label} announced its unit in {r.When}."
            e_id = evs.index[evs.event_name == r.Nearest][0]
            blocks = [{"p": e(said)}, {"q": [mq]},
                      {"p": e(f"The nearest summit or Network meeting is {r.Nearest}, {r.Gap} away.")}]
        else:
            e_id = r.id
            blocks = [{"p": e(f"{r.Label}, {r.When}.")}]
        ev = evs.loc[e_id]
        cite, url = lib.citation(D, "events", e_id)
        eq = quotes.other("e:" + e_id, quote_html(ev.evidence_quote, cite, url,
                                                  lead=f"{ev.event_name}, {lib.fmt_date(ev.start_date, ev.date_precision)}. Event {e_id}."))
        panels[r.id] = blocks + [{"q": [eq]}]
    return svg(W, H, "Unit announcements and summits or Network meetings over time", body)


# ----------------------------------------------------------------- page frame


def site_header(current: str) -> str:
    links = "".join(
        f'<a href="{e(href(slug))}"' + (' aria-current="page"' if slug == current else "") + f">{e(label)}</a>"
        for slug, label in NAV)
    return (f'<header class="site-header"><div class="inner"><a class="site-title" href="{e(href(""))}">'
            f'AI Safety Institutes</a><nav class="site-nav" aria-label="Main">{links}</nav></div></header>')


def site_footer() -> str:
    site = S["site"]
    return (f'<footer class="site-footer"><div class="inner"><div>'
            f"<p>AI Safety Institutes, {e(site['version'].lower())}. Data as of {e(site['data_as_of'])}.</p>"
            f'<p>By <a href="https://lenz.wiki/">Jan Llenzl A. Dagohoy</a> for SPAR 2026.</p></div>'
            f'<nav aria-label="Footer"><a href="{e(href("data#download"))}">Download the data</a>'
            f'<a href="{e(href("data#methods"))}">Methods</a><a href="{e(href("codebook"))}">Codebook</a></nav>'
            f"</div></footer>")


def write_page(slug: str, title: str, main: str, margin: str = "", *, nav: str | None = None,
               tab: str = "", quotes: Quotes | None = None, panels: dict | None = None,
               data_json: str = "", scripts: tuple[str, ...] = ("site.js",), wide: bool = False) -> None:
    """Write one page with the shared header, title, two columns, and footer."""
    global _root
    _root = "../" if slug else ""
    head_title = "AI Safety Institutes" if not tab else f"{tab}, AI Safety Institutes"
    columns = f'<div class="reading{" wide" if wide else ""}">{main}</div>'
    if margin:
        columns += f'<aside class="margin">{margin}</aside>'
    blobs = ""
    if quotes is not None:
        blobs += f'<script type="application/json" id="quotes">{to_json(quotes)}</script>'
    for name, p in (panels or {}).items():
        blobs += f'<script type="application/json" id="panels-{name}">{to_json(p)}</script>'
    if data_json:
        blobs += data_json
    js = "".join(f'<script src="{_root}assets/{s}" defer></script>' for s in scripts)
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(head_title)}</title>
<meta name="description" content="{e(S['overview']['title'])} A browser of the AI Safety Institute Mandates and Activities Dataset, organized by research question.">
<link rel="icon" href="data:,">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Spectral:ital,wght@0,400;0,600;1,400&amp;family=Inter:wght@400;500;600&amp;display=swap">
<link rel="stylesheet" href="{_root}assets/style.css">
{js}
</head>
<body>
{site_header(slug if nav is None else nav)}
<main class="page">
<h1 class="page-title">{e(title)}</h1>
<div class="columns">{columns}</div>
</main>
{site_footer()}
{blobs}
</body>
</html>
"""
    path = OUT / slug / "index.html" if slug else OUT / "index.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")


# ----------------------------------------------------------------- pages


def cite_html(cites: list[dict]) -> str:
    """'Anthropic, 2024, 2025' with each part linked to its record's source, if any."""
    parts = [f'<a href="{e(c["url"])}">{e(c["label"])}</a>' if c["url"] else e(c["label"]) for c in cites]
    out = parts[0]
    for c, part in zip(cites[1:], parts[1:]):
        out += (", " if c["label"].isdigit() else "; ") + part
    return out


def overview() -> None:
    global _root
    _root = ""
    o = S["overview"]
    events = "".join(f'<li><span class="when">{e(t["month"])}</span>'
                     f'<span class="what">{inline(t["text"])} ({cite_html(t["cites"])})</span></li>'
                     for t in lib.timeline(D, S["timeline"]))
    main = (f'<p>{inline(fill(o["lead"]))}</p><p>{inline(fill(o["benchmark"]))}</p>'
            f'<ol class="timeline" aria-label="How the UK\'s access began and narrowed">{events}</ol>')
    for f in S["findings"]:
        main += (f'<section class="finding"><h2>{f["n"]}. {inline(f["title"])}</h2>'
                 f'<p>{inline(fill(f["text"]))} <a href="{e(href(f["page"]))}">{e(f["link"])}</a>.</p></section>')
    main += f'<p class="aside-note">{inline(fill(o["evidence"]))}</p>'
    margin = margin_head(fill(o["units_heading"]), fill(o["units_text"]))
    margin += table(lib.units_margin_table(D), "The ten units")
    notes = " ".join(lib.secondary_only_notes(D))
    margin += f'<p class="source">{e(notes)} Source: units.csv and activities.csv.</p>'
    write_page("", o["title"], main, margin)


def mandates() -> None:
    global _root
    _root = "../"
    f1, f5 = FINDINGS[1], FINDINGS[5]
    quotes, panels = Quotes(), {}
    main = question("rq1") + answer("rq1")
    main += heading(fill("Every unit is mandated to evaluate models, and documented activity matches "
                         "{n_pairs_active} of the {n_pairs} mandated unit and function pairs"))
    main += note("Each cell is one unit and one function. A filled circle means counted mandate passages give the "
                 "unit that function and counted activity records show it. A ring marks a mandate that mentions "
                 "testing before release. Click a cell to read its passages and records.")
    panels["cells"] = {}
    grid = mandate_grid(quotes, panels["cells"])
    main += figure("cells", grid, legend([
        (key_dot(BLUE, r=7), "Mandated, activity found"), (key_cross(), "Mandated, no activity found"),
        (key_square("none", BLUE, 2), "Activity only"), (key_dot(PAPER, RULE, 1.2, r=3), "Neither"),
        (key_ring(), "Mandate mentions testing before release")]),
        "mandates.csv and activities.csv, counted passages and records.")

    ap = lib.access_passages(D)
    before = ap.access_reading.isin(lib.BEFORE_RELEASE_READS)
    lead = ap[before & (ap.counted == "true")]
    rest = pd.concat([ap[before & (ap.counted != "true")], ap[~before]])
    main += heading(fill("Among counted mandate passages, only those for {before_release_mandate_units} "
                         "mention testing before release"))
    main += note(f"Every passage that matches the search for access and release timing was read. "
                 f"{len(ap)} mention access to models or when testing happens.")
    main += "".join(passage_quote(r) for r in lead.itertuples())
    if len(rest):
        main += more(f"Read the other {len(rest)} passages on access to models",
                     "".join(passage_quote(r) for r in rest.itertuples()))

    main += heading(f"5. {f5['title']}", anchor="powers", level=2)
    main += prose(fill(f5["text"]))
    groups = lib.power_groups(D).copy()
    groups["Test before release"] = [
        f"{r.n_test} of {r.n_units}" + (f", {lib.units_prose(D, r.test_units)}" if r.test_units else "")
        for r in groups.itertuples()]
    main += table(groups[["Group", "Where powers sit", "Units", "Test before release"]])
    main += note("Testing before release means a counted record from a primary source.")
    main += source("units.csv, unit_evidence.csv, and activities.csv.")

    a = D["counted_activities"]
    enf = a[a.activity_type == "enforcement_action"].sort_values("date")
    if len(enf):
        main += heading(fill("The EU's AI Office has sent developers requests for information since {first_enforcement_month}"))
        main += quotes_with_more([activity_quote(r) for r in enf.itertuples()], "Read the other {n} enforcement records")

    main += heading("Where powers sit, unit by unit")
    main += table(lib.units_table(D)[["Unit", "Legal basis", "Powers over developers", "Placed in or under"]])
    main += source("units.csv and lists.csv.")
    main += more("Read the legal status of every mandate document", table(lib.legal_status_table(D)))

    un = lib.unmatched_pairs(D)
    margin = margin_head("Mandated functions with no documented activity",
                         fill("{n_unmatched_pairs} of the {n_pairs} pairs of a unit and a function it was given"))
    items = "".join(f"<li>{e(u)}, {e(', '.join(g.Function.str.lower()))}</li>" for u, g in un.groupby("Unit", sort=False))
    margin += f'<ul class="margin-list">{items}</ul>' + source("mandates.csv and activities.csv.")
    write_page("mandates", f"1. {f1['title']}", main, margin, tab="Mandates", quotes=quotes, panels=panels)


def staff() -> None:
    global _root
    _root = "../"
    f2 = FINDINGS[2]
    st_tab = lib.staff_table(D)
    main = question("rq2") + answer("rq2")
    uk = st_tab[st_tab.unit_id == "GBR"].iloc[0]
    main += heading(fill(f"The UK has {round(uk.per_function)} staff per mandated function, "
                         "and {low_staff_units} have a sixth of that or less"))
    main += prose(fill(f2["text"]))
    main += note("Staff is each unit's most recent count of all its staff. Staff per function divides it by the "
                 "number of functions the unit's counted mandate passages give it. Functions acted on are "
                 "those with at least one counted activity record.")
    shown = pd.DataFrame({
        "Unit": st_tab.Unit,
        "Staff": [(f"{r.staff}+" if r.count_type == "minimum" else f"About {r.staff}" if r.count_type == "approximate"
                   else str(r.staff)) + ("*" if r.source_type == "secondary" else "") for r in st_tab.itertuples()],
        "Staff per function": [str(round(x)) for x in st_tab.per_function],
        "Functions acted on": [f"{r.acted_on} of {r.mandated}" for r in st_tab.itertuples()],
        "Models tested": [lib.ACCESS_SUMMARY[x] for x in st_tab.access],
    })
    main += table(shown)
    if (st_tab.source_type == "secondary").any():
        main += note("* Only secondary sources.")
    main += source("unit_figures.csv, mandates.csv, and activities.csv.")
    figs = D["unit_figures"]
    staff_figs = figs[figs.figure_type == "staff"]
    main += more(f"Read the sources of all {len(staff_figs)} staff figures",
                 "".join(figure_quote(r) for r in staff_figs.itertuples()))

    bt = lib.budget_table(D)
    main += heading(f"Budget figures were found for {lib.word(bt.unit_id.nunique())} units, and they are not comparable")
    main += note("They differ in kind, in the period they cover, and in whether they cover the unit, "
                 "its predecessor, or its host body. Amounts are as written in the source.")
    main += table(bt[["Unit", "Amount", "Kind", "Scope", "Period", "Date"]].assign(
        Unit=lambda x: x.Unit.where(~x.Unit.duplicated(), "")))
    main += source("unit_figures.csv.")
    budget_figs = figs[figs.figure_type == "budget"].set_index("figure_id").loc[bt.figure_id].reset_index()
    main += more(f"Read the sources of all {len(budget_figs)} budget figures",
                 "".join(figure_quote(r) for r in budget_figs.itertuples()))

    u = D["units_in"]
    missing = u[~u.unit_id.isin(st_tab.unit_id)]
    margin = margin_head("Units without a staff count", "No published count of all staff was found for these units.")
    margin += table(pd.DataFrame({"Unit": missing.jurisdiction, "Staff figure": missing.staff_status.map(lib.label)}))
    margin += source("units.csv.")
    write_page("staff", f"2. {f2['title']}", main, margin, tab="Staff")


def access() -> None:
    global _root
    _root = "../"
    f3 = FINDINGS[3]
    quotes, panels = Quotes(), {"lanes": {}, "pairs": {}}
    pr = lib.prerelease_records(D)
    primary = pr[pr.source_type != "secondary"]
    main = question("rq3") + answer("rq3")

    main += heading(fill(f"{{prerelease_primary_units}} tested unreleased models from {lib.month_year(primary.date.min())} on. "
                         "No other unit has a primary record of it"))
    main += note("One lane per unit, from the date it was established to the data cutoff. A lane steps up when a "
                 "counted record first shows more access to models than any earlier one. Click a lane to read its records.")
    plot = lanes_chart(quotes, panels["lanes"])
    first = pr.iloc[0]
    default = [{"p": e(f"The first record of a test before release is from {lib.fmt_date(first.date, first.date_precision)}.")},
               {"q": [quotes.activity(r) for r in pr.itertuples()], "first": 1,
                "more": "Read the other {n} records of a test before release"}]
    main += figure("lanes", plot, legend([
        (key_thin(QUIET), "None"), (key_bar(PAPER, INK), "Shared methods"), (key_bar(INK), "Public models"),
        (key_bar(BLUE), "Before release"), (key_bar(PAPER, BLUE), "Before release, secondary source only"),
        (key_dot(INK, r=3.5), "Established")]),
        "activities.csv and units.csv, counted records.", blocks_html(default, quotes))

    pairs = lib.agreement_pairs(D)
    main += heading(fill("{n_agreement_pairs_2026} of {n_agreement_pairs} unit and developer agreements "
                         "were first signed in 2026"))
    main += note("Each filled circle is a bilateral agreement between one unit and one developer, shaded by the "
                 "year of the first. A ring marks a pair where the unit has a primary record of testing that "
                 "developer's model before release. Click a cell to read the agreements.")
    plot = agreement_grid(quotes, panels["pairs"])
    main += figure("pairs", plot, legend([
        (key_dot(BLUE3, r=6), "First signed in 2024"), (key_dot(BLUE2, r=6), "2025"), (key_dot(BLUE, r=6), "2026"),
        (key_dot(PAPER, RULE, 1.2, r=3), "None"), (key_ring(), "Tested before release")]),
        "activities.csv and lists.csv, counted bilateral agreements.")
    main += prose(fill("{agreement_no_primary_units} each have an agreement but no primary record of a test before release."))
    a = D["counted_activities"].set_index("activity_id")
    firsts = pairs.sort_values("date").activity_id.drop_duplicates()
    main += more(f"Read the {len(firsts)} agreement records behind these pairs",
                 "".join(activity_quote(a.loc[[i]].reset_index().iloc[0]) for i in firsts))

    main += heading("Developers say they changed safeguards after UK and US findings")
    main += note(fill("{n_influence} statements in {n_influence_docs} documents by {influence_developers}. "
                      "Two follow, and the link below opens the rest."))
    items = []
    for r in D["reporting_influence"].itertuples():
        cite, url = lib.citation(D, "reporting_influence", r.influence_id)
        items.append(quote_html(r.evidence_quote, cite, url,
                                lead=f"{r.developer}, on findings of the {lib.short_name(D, r.unit_id)}'s unit. "
                                     + ("The statement names the unit. " if r.link == "stated"
                                        else "The link to the unit is implied. ")
                                     + f"Statement {r.influence_id}."))
    main += quotes_with_more(items, "Read the other {n} statements", first=2)
    main += source("reporting_influence.csv.")

    margin = margin_head("Tests before release", "Counted records, by unit and developer")
    margin += table(lib.prerelease_by_developer(D))
    uk = primary[primary.unit_id == "GBR"]
    notes = [f"The UK's records run from {lib.month_year(uk.date.min())} to {lib.month_year(uk.date.max())}."]
    notes += lib.secondary_only_notes(D)
    margin += f'<p class="source">{e(" ".join(notes))}</p>'
    write_page("access", f"3. {f3['title']}", main, margin, tab="Access", quotes=quotes, panels=panels)


def why() -> None:
    global _root
    _root = "../"
    f4, f6, w = FINDINGS[4], FINDINGS[6], S["why"]
    quotes, panels = Quotes(), {"moments": {}}
    main = question(w["question"], hypothesis=False)

    ct = lib.condition_test(D)
    main += heading("Among units that share one of the UK's conditions, only the US tests before release")
    main += prose(fill(w["conditions"]))
    main += table(ct[["Condition", "Other units with it", "Of those, test before release"]])
    main += note(w["conditions_note"]) + source("units.csv and activities.csv.")

    main += heading("Two hypotheses", anchor="hypotheses")
    main += prose(w["hypotheses"])
    main += heading(w["hypothesis_a_title"], level=4) + prose(fill(w["hypothesis_a"]))
    near = lib.NEAR_EVENT_DAYS
    main += note(f"Time runs down the line. Units are on the left, on the date they were announced. Summits and "
                 f"Network meetings are on the right. A filled circle means the unit was announced within {near} days "
                 f"of one. Click a name to read its source.")
    plot = announcement_chart(quotes, panels["moments"])
    main += figure("moments", plot, legend([
        (key_dot(BLUE, BLUE, 1.5, r=5), f"Unit announced within {near} days of an event"),
        (key_dot(PAPER, BLUE, 1.5, r=5), "Unit announced further away"),
        (key_square(INK, INK, 0), "Summit or Network meeting")]),
        "units.csv, milestones.csv, and events.csv.")
    prox = lib.announcement_proximity(D).copy()
    main += note(f"Days from each unit's announcement to the nearest summit or Network meeting. "
                 f"Zero means during it. {near} days or fewer counts as near. "
                 f"Where a date is known only to the month, the count starts from the month's first day, "
                 f"so it is a minimum and is marked with a plus sign.")
    prox["Days apart"] = [f"{n}+" if r else str(n) for n, r in zip(prox["Days apart"], prox["At least"])]
    main += table(prox[["Unit", "Announced", "Nearest summit or meeting", "Days apart"]])
    main += source("units.csv and events.csv.")
    main += heading(w["hypothesis_b_title"], level=4) + prose(fill(w["hypothesis_b"]))

    main += heading(f"6. {f6['title']}", anchor="what-it-means", level=2) + prose(fill(f6["text"]))
    main += heading("What this prevents", level=4) + prose(fill(w["prevents"]))
    main += heading("What could change it", anchor="what-could-change-it", level=4) + prose(fill(w["change"]))
    p = D["passages"].set_index("passage_id")
    main += passage_quote(p.loc[["EU-02-P072"]].reset_index().iloc[0])

    margin = margin_head("Sources outside the dataset",
                         "These are cited on this site but are not records in the data, so they have no link.")
    margin += '<ul class="margin-list">' + "".join(f"<li>{e(s)}</li>" for s in w["outside_sources"]) + "</ul>"
    write_page("why", f"4. {f4['title']}", main, margin, tab="Why", quotes=quotes, panels=panels)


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
    write_page("records", "Search every record", main, tab="Records", data_json=data_json,
               scripts=("records.js",), wide=True)


def data_page() -> None:
    global _root
    _root = "../"
    dp = S["data"]
    files = sorted(lib.DATA.glob("*.csv"))
    main = heading("Methods", anchor="methods", level=2)
    main += '<ol class="methods">' + "".join(f"<li>{inline(fill(s))}</li>" for s in dp["methods"]) + "</ol>"
    main += prose("Limitations. " + fill(dp["limitations"]))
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
    write_page("data", dp["title"], main, margin, tab="Data")


def codebook() -> None:
    global _root
    _root = "../"
    text = (ROOT / "docs" / "codebook.md").read_text(encoding="utf-8")
    body = markdown.markdown(text, extensions=["tables"])
    main = f'<div class="codebook">{body}</div>'
    write_page("codebook", "Codebook", main, nav="data", tab="Codebook", wide=True)


def build() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    for f in ("style.css", "site.js", "records.js"):
        shutil.copy(WEB / f, OUT / "assets" / f)
    (OUT / ".nojekyll").write_text("")      # GitHub Pages serves the files as they are
    for make in (overview, mandates, staff, access, why, records, data_page, codebook):
        make()
    pages = sorted(p.relative_to(OUT) for p in OUT.rglob("index.html"))
    print(f"Built {len(pages)} pages into {OUT.relative_to(ROOT)}/: " + ", ".join(str(p.parent) for p in pages))


if __name__ == "__main__":
    build()
