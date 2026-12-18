"""Loading and derived tables for the AISI browser.

Everything shown on the site is computed here from the files in data/.
To update the site, replace the files in data/ (same columns), edit
status.toml, and run build.py. Nothing else needs to change.

The cached functions return shared objects, so callers copy a table
before changing it.
"""

from __future__ import annotations

import functools
import io
import tomllib
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent
DATA = ROOT / "data"

# In the poster's column order: Evaluate, Research, Cooperate, Support gov., Standards,
# Monitor, Innovation, Oversight.
FUNCTIONS = ["EVAL", "RES", "INT", "GOV", "STD", "MON", "ECO", "ENF"]

# Plain-language labels for coded values. Values not listed fall back to
# the code with underscores replaced, so new codes never break the app.
LABELS = {
    "policy_document": "Policy document",
    "executive_instrument": "Executive instrument",
    "statute": "Statute",
    "not_applicable": "Not applicable",
    "hard_law": "Hard law",
    "soft_law": "Soft law",
    "other": "Other",
    "new_dedicated_unit": "New dedicated unit",
    "designated_existing_body": "Existing body designated",
    "coordinator_of_existing_bodies": "Coordinator of existing bodies",
    "network_seat_only": "Network seat only",
    "instrument": "Founding act",
    "resources_and_activity": "Budget, staff, and activity",
    "reported": "Reported",
    "not_found": "Not found",
    "none_dedicated": "No dedicated posts",
    "unreleased_model": "Unreleased models",
    "released_model": "Released models",
    "methods_only": "Methods only",
    "none": "None",
    "unclear": "Unclear",
    "evaluation_report": "Evaluation report",
    "research_output": "Research output",
    "agreement": "Agreement",
    "guidance": "Guidance",
    "joint_testing": "Joint testing",
    "convening": "Convening",
    "international_role": "International role",
    "grant_or_program": "Grant or program",
    "government_support": "Government support",
    "enforcement_action": "Enforcement action",
    "government": "Government",
    "developer": "Developer",
    "secondary": "Secondary",
    "machine": "Machine translation",
    "claude": "Claude",
    "official": "Official translation",
    "full_source": "Checked against full source",
    "stated": "Stated",
    "implied": "Implied",
    "budget": "Budget",
    "unit": "Covers the unit",
    "host_body": "Covers the whole host body",
    "predecessor_body": "Covers the predecessor body",
    "exact": "Exact count",
    "minimum": "Minimum count",
    "approximate": "Approximate count",
    "all_staff": "All staff",
    "technical_staff": "Technical staff",
    "safety_sub_unit": "Safety sub-unit",
    "all_staff_including_concurrent": "All staff, including concurrent posts",
    "dedicated_posts": "Dedicated posts",
    "matches_passage": "Matches the mandate passage",
    "staff": "Staff",
}


def label(value: str) -> str:
    if value in LABELS:
        return LABELS[value]
    return value.replace("_", " ").capitalize() if value else ""


def fmt_date(value: str, precision: str = "day") -> str:
    """YYYY-MM-DD to 'Month D, YYYY', respecting the precision column."""
    if not value:
        return ""
    try:
        d = date.fromisoformat(value)
    except ValueError:
        return value
    if precision == "none":
        return ""
    if precision in ("month", "day_or_month"):
        # day_or_month marks a first-of-month date that may be known only to the month
        return d.strftime("%B %Y")
    if precision == "year":
        return str(d.year)
    text = f"{d.strftime('%B')} {d.day}, {d.year}"
    if precision == "on_or_before":
        return f"On or before {text}"
    return text


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / name, keep_default_na=False, dtype=str)


@functools.cache
def load() -> dict[str, pd.DataFrame]:
    names = [
        "units", "mandates", "activities", "lists", "codes", "events",
        "milestones", "unit_figures", "network_roles", "reporting_influence",
        "establishment", "unit_evidence", "candidates",
    ]
    d = {n: _read(f"{n}.csv") for n in names}

    u = d["units"]
    u = u[u.in_scope == "true"].copy()
    u = u.sort_values(["established_date", "unit_id"]).reset_index(drop=True)
    d["units_in"] = u

    m = d["mandates"]
    d["passages"] = m[m.passage_id != ""].copy()
    d["counted_passages"] = d["passages"][d["passages"].counted == "true"].copy()

    a = d["activities"]
    d["counted_activities"] = a[a.counted == "true"].copy()

    fn = d["codes"]
    d["function_labels"] = dict(
        zip(fn[fn.dimension == "function"].code, fn[fn.dimension == "function"].label)
    )
    return d


def unit_order(d) -> list[str]:
    return d["units_in"].unit_id.tolist()


def unit_names(d) -> dict[str, str]:
    u = d["units"]
    return dict(zip(u.unit_id, u.jurisdiction))


def list_values(d, record_type: str, list_type: str) -> pd.DataFrame:
    L = d["lists"]
    return L[(L.record_type == record_type) & (L.list_type == list_type)]


@functools.cache
def status_text() -> dict:
    with open(ROOT / "status.toml", "rb") as f:
        return tomllib.load(f)


# ---------------------------------------------------------------- RQ1


def powers_text(row) -> str:
    if row.statutory_powers_over_developers == "true":
        return "Held by the unit"
    if row.parent_powers_over_developers == "yes":
        return f"Held by a body above the unit ({row.parent_powers_holder})"
    return label(row.parent_powers_over_developers) or "None found"


def units_table(d) -> pd.DataFrame:
    u = d["units_in"]
    parents = list_values(d, "unit", "parent_body")
    placed = parents.groupby("record_id").value.apply(" and ".join)
    rows = []
    for r in u.itertuples():
        rows.append({
            "Unit": f"{r.jurisdiction}, {r.unit_name}",
            "Announced": fmt_date(r.announced_date),
            "Established": fmt_date(r.established_date),
            "Established by": label(r.established_route),
            "Legal basis": label(r.legal_basis_type),
            "Powers over developers": powers_text(r),
            "Placed in or under": placed.get(r.unit_id, ""),
            "Build": label(r.build_type),
            "Five Eyes": "Yes" if r.five_eyes == "true" else "No",
        })
    return pd.DataFrame(rows)


def function_counts(d) -> pd.DataFrame:
    """Counted mandate passages per unit and function (long form)."""
    p = d["counted_passages"]
    names = unit_names(d)
    rows = []
    for un in unit_order(d):
        in_unit = p[f"unit_{un}"] == "true"
        for f in FUNCTIONS:
            n = int((in_unit & (p[f"function_{f}"] == "true")).sum())
            rows.append({
                "unit_id": un, "Unit": names[un], "code": f,
                "Function": d["function_labels"].get(f, f), "Passages": n,
            })
    return pd.DataFrame(rows)


def legal_status_table(d) -> pd.DataFrame:
    p = d["counted_passages"]
    names = unit_names(d)
    rows = []
    for un in unit_order(d):
        sub = p[p[f"unit_{un}"] == "true"]
        vc = sub.doc_legislative_status.value_counts()
        rows.append({
            "Unit": names[un],
            "Counted passages": len(sub),
            "Hard law": int(vc.get("hard_law", 0)),
            "Soft law": int(vc.get("soft_law", 0)),
            "Other": int(vc.get("other", 0)),
            "Documents": ", ".join(sorted(sub.doc_id.unique())),
        })
    return pd.DataFrame(rows)


ACCESS_READINGS = [
    "testing_before_release", "model_access_and_testing_before_release",
    "model_access", "release_timing_unclear",
]


def access_passages(d) -> pd.DataFrame:
    p = d["passages"]
    return p[p.access_reading.isin(ACCESS_READINGS)].copy()


def passage_units(row, d) -> list[str]:
    get = row.get if isinstance(row, dict) else (lambda k: getattr(row, k, ""))
    return [u for u in d["units"].unit_id if get(f"unit_{u}") == "true"]


# ---------------------------------------------------------------- RQ3

ACCESS_RANK = ["unreleased_model", "released_model", "methods_only", "unclear", "none"]
ACCESS_GROUP = {
    "unreleased_model": "Unreleased models",
    "released_model": "Released models",
    "methods_only": "Methods only",
    "unclear": "No model access or unclear",
    "none": "No model access or unclear",
}


def highest_access(d) -> pd.DataFrame:
    a = d["counted_activities"]
    names = unit_names(d)
    rows = []
    for un in unit_order(d):
        sub = a[a.unit_id == un]
        best = "none documented"
        n = 0
        for level in ACCESS_RANK[:3]:
            hit = sub[sub.access_level == level]
            if len(hit):
                best, n = level, len(hit)
                break
        src = ""
        if best == "unreleased_model":
            types = sub[sub.access_level == best].source_type.value_counts()
            src = ", ".join(f"{v} {label(k).lower()}" for k, v in types.items())
        rows.append({
            "Unit": names[un],
            "Highest documented access": label(best) if best != "none documented" else "None documented",
            "Records at that level": n if n else "",
            "Sources of those records": src,
        })
    return pd.DataFrame(rows)


def timeline_records(d) -> pd.DataFrame:
    a = d["counted_activities"].copy()
    names = unit_names(d)
    a["Unit"] = a.unit_id.map(names)
    a["Access"] = a.access_level.map(ACCESS_GROUP)
    a["Type"] = a.activity_type.map(label)
    a["Date"] = pd.to_datetime(a.date, errors="coerce")
    return a.dropna(subset=["Date"])


def prerelease_by_quarter(d) -> pd.DataFrame:
    a = d["counted_activities"]
    pr = a[a.access_level == "unreleased_model"]
    dev = list_values(d, "activity", "developer")
    x = pr.merge(dev[["record_id", "value"]], left_on="activity_id", right_on="record_id", how="left")
    x["Developer"] = x["value"].fillna("").replace("", "Not named")
    dt = pd.to_datetime(x.date)
    x["Quarter"] = dt.dt.year.astype(str) + " Q" + dt.dt.quarter.astype(str)
    x["Unit"] = x.unit_id.map(unit_names(d))
    return x


def agreement_pairs(d) -> pd.DataFrame:
    a = d["counted_activities"]
    ag = a[(a.activity_type == "agreement") & (a.agreement_form == "bilateral")]
    dev = list_values(d, "activity", "developer")
    x = dev.merge(ag[["activity_id", "unit_id", "date", "source_url", "source_title"]],
                  left_on="record_id", right_on="activity_id")
    x = x.sort_values("date")
    first = x.groupby(["unit_id", "value"], as_index=False).first()
    first["Unit"] = first.unit_id.map(unit_names(d))
    first["First year"] = first.date.str[:4]
    return first.rename(columns={"value": "Developer"})


MATRIX_STATES = ["Mandate and activity", "Mandate only", "Activity only", "Neither"]


# The poster's column names for the mandate grid (DESIGN.md, "Story and figures").
FUNCTION_SHORT = {"EVAL": "Evaluate", "RES": "Research", "INT": "Cooperate", "GOV": "Support gov.",
                  "STD": "Standards", "MON": "Monitor", "ECO": "Innovation", "ENF": "Oversight"}

BEFORE_RELEASE_READS = ["testing_before_release", "model_access_and_testing_before_release"]


def mandate_activity_matrix(d) -> pd.DataFrame:
    """One row per unit and function: counted mandate passages, counted activity records, the
    cell's state, and how many of the passages mention testing before release."""
    p = d["counted_passages"]
    a = d["counted_activities"]
    br = p.access_reading.isin(BEFORE_RELEASE_READS)
    names = unit_names(d)
    rows = []
    for un in unit_order(d):
        for f in FUNCTIONS:
            hit = (p[f"unit_{un}"] == "true") & (p[f"function_{f}"] == "true")
            mand = int(hit.sum())
            mand_br = int((hit & br).sum())
            act = int(((a.unit_id == un) & (a[f"function_{f}"] == "true")).sum())
            state = (
                MATRIX_STATES[0] if mand and act else
                MATRIX_STATES[1] if mand else
                MATRIX_STATES[2] if act else MATRIX_STATES[3]
            )
            rows.append({
                "unit_id": un, "Unit": names[un], "code": f,
                "Function": d["function_labels"].get(f, f), "Column": FUNCTION_SHORT[f],
                "Mandate passages": mand, "Activity records": act, "State": state,
                "Before release passages": mand_br,
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- prose helpers

# Short forms used in running text. Units not listed use their jurisdiction name.
SHORT_NAMES = {"United Kingdom": "UK", "United States": "US", "European Union": "EU"}
_NEEDS_ARTICLE = set(SHORT_NAMES.values())
_WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()


def word(n: int) -> str:
    """Spell out small numbers, as in running text."""
    return _WORDS[n] if 0 <= n < len(_WORDS) else str(n)


def join_and(items: list[str], conj: str = "and") -> str:
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    if len(items) == 2:
        return f"{items[0]} {conj} {items[1]}"
    return ", ".join(items[:-1]) + f", {conj} {items[-1]}"


def short_name(d, unit_id: str) -> str:
    name = unit_names(d)[unit_id]
    return SHORT_NAMES.get(name, name)


def units_prose(d, unit_ids) -> str:
    """'the UK and US', 'Japan, Korea, and Australia', in establishment order."""
    order = {u: i for i, u in enumerate(unit_order(d))}
    names = [short_name(d, u) for u in sorted(unit_ids, key=lambda u: order.get(u, 99))]
    out = []
    for i, n in enumerate(names):
        prev_has = i > 0 and names[i - 1] in _NEEDS_ARTICLE
        out.append(f"the {n}" if n in _NEEDS_ARTICLE and not prev_has else n)
    return join_and(out)


def month_year(value: str) -> str:
    try:
        return date.fromisoformat(value).strftime("%B %Y")
    except ValueError:
        return value


# ---------------------------------------------------------------- overview and staff

# What a unit's records show about access to models, from most to least.
ACCESS_SUMMARY = {
    "before_release": "Before release",
    "before_release_secondary": "Before release, secondary source",
    "released": "Public models",
    "methods": "Methods only",
    "none": "None yet",
}


def access_summary(d) -> dict[str, str]:
    """Each unit's furthest documented access, as a key of ACCESS_SUMMARY."""
    a = d["counted_activities"]
    out = {}
    for un in unit_order(d):
        sub = a[a.unit_id == un]
        pre = sub[sub.access_level == "unreleased_model"]
        if (pre.source_type != "secondary").any():
            out[un] = "before_release"
        elif len(pre):
            out[un] = "before_release_secondary"
        elif (sub.access_level == "released_model").any():
            out[un] = "released"
        elif (sub.access_level == "methods_only").any():
            out[un] = "methods"
        else:
            out[un] = "none"
    return out


def units_margin_table(d) -> pd.DataFrame:
    """The ten units in the order they were established, for the overview's margin."""
    acc = access_summary(d)
    return pd.DataFrame([
        {"Unit": r.jurisdiction, "Established": month_year(r.established_date),
         "Models tested": ACCESS_SUMMARY[acc[r.unit_id]]}
        for r in d["units_in"].itertuples()
    ])


def secondary_only_notes(d) -> list[str]:
    """One sentence per unit whose only records of a test before release are secondary."""
    a = d["counted_activities"]
    pubs = list_values(d, "activity", "publisher")
    out = []
    for un, key in access_summary(d).items():
        if key != "before_release_secondary":
            continue
        pre = a[(a.unit_id == un) & (a.access_level == "unreleased_model")]
        who = sorted(set(pubs[pubs.record_id.isin(pre.activity_id)].value))
        n = len(pre)
        rec = "record" if n == 1 else "records"
        src = f"a secondary source, {join_and(who)}" if who else "a secondary source"
        out.append(f"{short_name(d, un)}'s {word(n)} {rec} of a test before release "
                   f"{'comes' if n == 1 else 'come'} from {src}.")
    return out


STAFF_SCOPES = ["all_staff", "all_staff_including_concurrent"]


def staff_table(d) -> pd.DataFrame:
    """Units that report a whole-unit staff count, with staff per mandated function.

    Uses each unit's most recent figure whose scope is the whole unit. Mandated
    functions are those carried by at least one counted mandate passage.
    """
    f = d["unit_figures"]
    s = f[(f.figure_type == "staff") & f.staff_scope.isin(STAFF_SCOPES) & (f.value != "")]
    mat = mandate_activity_matrix(d)
    mandated = mat[mat["Mandate passages"] > 0]
    acc = access_summary(d)
    rows = []
    for un in unit_order(d):
        fig = s[s.unit_id == un].sort_values("date")
        if fig.empty:
            continue
        x = fig.iloc[-1]
        m = mandated[mandated.unit_id == un]
        n_m = len(m)
        staff = int(float(x.value))
        rows.append({
            "unit_id": un, "Unit": unit_names(d)[un], "figure_id": x.figure_id,
            "staff": staff, "count_type": x.count_type, "source_type": x.source_type,
            "mandated": n_m, "acted_on": int((m["Activity records"] > 0).sum()),
            "per_function": staff / n_m if n_m else float("nan"),
            "access": acc[un],
        })
    return pd.DataFrame(rows)


def record_ref(d, record_id: str) -> tuple[str, str]:
    """(url, date) of a mandate passage or activity record, for citations."""
    p = d["passages"]
    hit = p[p.passage_id == record_id]
    if len(hit):
        return hit.doc_url.iloc[0], hit.doc_date.iloc[0]
    a = d["activities"]
    hit = a[a.activity_id == record_id]
    if len(hit):
        return hit.source_url.iloc[0], hit.date.iloc[0]
    raise KeyError(f"status.toml cites {record_id}, which is not in data/")


def timeline(d, entries: list[dict]) -> list[dict]:
    """The overview's timeline from status.toml. An entry's month comes from its first
    cited record; only entries that cite no record give their own month."""
    out = []
    for e in entries:
        cites, when = [], e.get("month", "")
        for c in e["cites"]:
            url = c.get("url", "")
            if c.get("record"):
                url, dt = record_ref(d, c["record"])
                when = when or month_year(dt)
            cites.append({"label": c["label"], "url": url})
        out.append({"month": when, "text": e["text"], "cites": cites})
    return out


# ---------------------------------------------------------------- citations


def citation(d, table: str, record_id: str) -> tuple[str, str]:
    """('Publisher, YYYY', url) for a record, from the names as written in data/.

    Activities cite their publishers, mandate passages their document's issuer,
    developer statements their developer. A record without a name cites its title.
    """
    def names(record_type, rid):
        v = list_values(d, record_type, "publisher" if record_type == "activity" else "issuer")
        got = v[v.record_id == rid].value.tolist()
        return got[0] if len(got) == 1 else (join_and(got) if len(got) == 2 else
                                               f"{got[0]} and others" if got else "")

    if table == "activities":
        r = d["activities"].set_index("activity_id").loc[record_id]
        who, year, url = names("activity", record_id) or r.source_title, r.date[:4], r.source_url
    elif table == "passages":
        r = d["passages"].set_index("passage_id").loc[record_id]
        who, year, url = names("document", r.doc_id) or r.doc_title, r.doc_date[:4], r.doc_url
    elif table == "reporting_influence":
        r = d["reporting_influence"].set_index("influence_id").loc[record_id]
        linked = d["activities"].set_index("activity_id").date.get(r.record_id, "")
        who, year, url = r.developer, linked[:4], r.source_url
    elif table == "unit_figures":
        r = d["unit_figures"].set_index("figure_id").loc[record_id]
        if r.passage_id:
            return citation(d, "passages", r.passage_id)
        from urllib.parse import urlparse
        who = urlparse(r.source_url).netloc.removeprefix("www.")
        year, url = r.date[:4], r.source_url
    elif table in ("milestones", "events"):
        key = "milestone_id" if table == "milestones" else "event_id"
        r = d[table].set_index(key).loc[record_id]
        if table == "milestones" and r.passage_id:
            return citation(d, "passages", r.passage_id)
        from urllib.parse import urlparse
        who = urlparse(r.source_url).netloc.removeprefix("www.")
        year, url = (r.date if table == "milestones" else r.start_date)[:4], r.source_url
    else:
        raise ValueError(table)
    return f"{who}, {year or 'no date'}", url


# ---------------------------------------------------------------- mandates page


def unmatched_pairs(d) -> pd.DataFrame:
    """Mandated unit and function pairs with no counted activity record."""
    mat = mandate_activity_matrix(d)
    return mat[(mat["Mandate passages"] > 0) & (mat["Activity records"] == 0)]


POWER_GROUPS = [
    ("soft", "Soft unit", "No powers over developers found"),
    ("soft_hard_parent", "Soft unit, hard parent", "Powers sit with a body above the unit"),
    ("hard", "Hard unit", "The unit holds powers"),
]


def power_group(row) -> str:
    if row.statutory_powers_over_developers == "true":
        return "hard"
    if row.parent_powers_over_developers == "yes":
        return "soft_hard_parent"
    return "soft"


def power_groups(d) -> pd.DataFrame:
    """The poster's three groups by where legal powers over developers sit."""
    acc = access_summary(d)
    u = d["units_in"].assign(group=lambda x: [power_group(r) for r in x.itertuples()])
    rows = []
    for key, name, desc in POWER_GROUPS:
        g = u[u.group == key]
        test = [r.unit_id for r in g.itertuples() if acc[r.unit_id] == "before_release"]
        rows.append({"key": key, "Group": name, "Where powers sit": desc,
                     "Units": join_and([r.jurisdiction for r in g.itertuples()]),
                     "n_units": len(g), "n_test": len(test), "test_units": test})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- staff page


def budget_table(d) -> pd.DataFrame:
    f = d["unit_figures"]
    b = f[f.figure_type == "budget"]
    order = {u: i for i, u in enumerate(unit_order(d))}
    b = b.assign(_o=b.unit_id.map(order)).sort_values(["_o", "date", "figure_id"])
    rows = []
    for r in b.itertuples():
        period = (f"{r.period_start} to {r.period_end}" if r.period_start and r.period_end != r.period_start
                  else r.period_start)
        rows.append({
            "figure_id": r.figure_id, "unit_id": r.unit_id, "Unit": unit_names(d)[r.unit_id],
            "Amount": f"{r.currency} {int(float(r.value)):,}" if r.value else "",
            "Kind": label(r.budget_kind), "Scope": label(r.budget_scope),
            "Period": period, "Date": fmt_date(r.date, r.date_precision),
            "Source": label(r.source_type),
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- access page


def prerelease_records(d) -> pd.DataFrame:
    a = d["counted_activities"]
    return a[a.access_level == "unreleased_model"].sort_values(["date", "activity_id"])


def prerelease_by_developer(d) -> pd.DataFrame:
    """Records of a test before release, by unit and named developer."""
    pr = prerelease_records(d)
    dev = list_values(d, "activity", "developer")
    devs = sorted(set(dev[dev.record_id.isin(pr.activity_id)].value))
    rows = []
    for un in unit_order(d):
        sub = pr[pr.unit_id == un]
        if sub.empty:
            continue
        row = {"Unit": unit_names(d)[un]}
        for dv in devs:
            row[dv] = int(dev[(dev.value == dv) & dev.record_id.isin(sub.activity_id)].record_id.nunique())
        row["Total"] = len(sub)
        rows.append(row)
    return pd.DataFrame(rows)


# The access timeline's states, lowest first, as on the poster.
LANE_STATES = ["None", "Shared methods", "Public models", "Before release, secondary source", "Before release"]


def data_cutoff() -> pd.Timestamp:
    from datetime import datetime
    return pd.Timestamp(datetime.strptime(status_text()["site"]["data_as_of"], "%B %d, %Y"))


def access_lanes(d) -> pd.DataFrame:
    """One lane per unit from its establishment to the data cutoff, split into segments.

    A segment starts where a counted record first shows a more advanced access to models
    than any earlier record of that unit, so each lane only steps up. Records dated before
    the unit was established count from its establishment.
    """
    a = d["counted_activities"].copy()
    level = {"methods_only": 1, "released_model": 2}
    a["rank"] = a.access_level.map(level)
    a.loc[a.access_level == "unreleased_model", "rank"] = [
        4 if s != "secondary" else 3 for s in a[a.access_level == "unreleased_model"].source_type]
    a = a.dropna(subset=["rank"]).sort_values(["date", "activity_id"])
    end = data_cutoff()
    rows = []
    for r in d["units_in"].itertuples():
        start = pd.Timestamp(r.established_date)
        cur, since, rec = 0, start, ""
        for x in a[a.unit_id == r.unit_id].itertuples():
            if x.rank <= cur:
                continue
            t = max(pd.Timestamp(x.date), start)
            if t > since:
                rows.append((r.unit_id, r.jurisdiction, LANE_STATES[cur], since, t, rec))
            cur, since, rec = int(x.rank), t, x.activity_id
        rows.append((r.unit_id, r.jurisdiction, LANE_STATES[cur], since, end, rec))
    out = pd.DataFrame(rows, columns=["unit_id", "Unit", "Access", "start", "end", "record_id"])
    out["From"] = out.start.dt.strftime("%B %Y")
    return out


def agreement_grid(d) -> pd.DataFrame:
    """Every unit and developer, with the year of their first bilateral agreement (or '')
    and whether that unit has a primary record of testing that developer's model before release."""
    pairs = agreement_pairs(d)
    pr = prerelease_records(d)
    pr = pr[pr.source_type != "secondary"]
    dev = list_values(d, "activity", "developer")
    tested = set(zip(pr.merge(dev, left_on="activity_id", right_on="record_id").unit_id,
                     pr.merge(dev, left_on="activity_id", right_on="record_id").value))
    devs = pairs.groupby("Developer").size().sort_values(ascending=False, kind="stable")
    devs = sorted(devs.index, key=lambda x: (-devs[x], x))
    first = {(r.unit_id, r.Developer): r.for_year for r in pairs.assign(for_year=pairs["First year"]).itertuples()}
    rows = []
    for un in unit_order(d):
        for dv in devs:
            rows.append({"unit_id": un, "Unit": unit_names(d)[un], "Developer": dv,
                         "First signed": first.get((un, dv), ""),
                         "Tested before release": (un, dv) in tested})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- why page

NEAR_EVENT_DAYS = 10


def announcement_proximity(d) -> pd.DataFrame:
    """Days from each unit's announcement to the nearest summit or Network meeting
    (0 when it falls within the event's dates)."""
    ev = d["events"].copy()
    ev["s"] = pd.to_datetime(ev.start_date)
    ev["e"] = pd.to_datetime(ev.end_date.replace("", None)).fillna(ev["s"])
    m = d["milestones"]
    m = m[m.milestone_type == "announced"].sort_values("date").drop_duplicates("entity_id")
    prec = dict(zip(m.entity_id, m.date_precision))
    rows = []
    for r in d["units_in"].itertuples():
        a = pd.Timestamp(r.announced_date)
        days = ev.apply(lambda x: 0 if x.s <= a <= x.e else min(abs((a - x.s).days), abs((a - x.e).days)), axis=1)
        i = days.idxmin()
        # A date known only to the month is stored as its first day, so the gap is a minimum.
        rough = ev.date_precision[i] != "day" or prec.get(r.unit_id, "day") != "day"
        rows.append({"unit_id": r.unit_id, "Unit": r.jurisdiction,
                     "Announced": fmt_date(r.announced_date, prec.get(r.unit_id, "day")),
                     "Nearest summit or meeting": ev.event_name[i],
                     "Event date": fmt_date(ev.start_date[i], ev.date_precision[i]),
                     "Days apart": int(days[i]), "At least": rough})
    return pd.DataFrame(rows)


def announcement_timeline(d, gap_days: float) -> pd.DataFrame:
    """Unit announcements and summits or Network meetings on one time line.

    Each row has its date and a label date. Label dates are pushed later where two labels on
    the same side would sit closer than gap_days, so labels do not overlap. A unit is 'near'
    when it was announced within NEAR_EVENT_DAYS of an event, as in announcement_proximity.
    """
    prox = announcement_proximity(d).set_index("unit_id")
    m = d["milestones"]
    m = m[m.milestone_type == "announced"].set_index("entity_id")
    rows = []
    for r in d["units_in"].itertuples():
        ms = m.loc[r.unit_id]
        rows.append({"id": ms.milestone_id, "kind": "unit", "unit_id": r.unit_id, "Label": r.jurisdiction,
                     "date": pd.Timestamp(r.announced_date), "When": fmt_date(ms.date, ms.date_precision),
                     "near": int(prox.loc[r.unit_id, "Days apart"]) <= NEAR_EVENT_DAYS,
                     "Nearest": prox.loc[r.unit_id, "Nearest summit or meeting"],
                     "Days apart": int(prox.loc[r.unit_id, "Days apart"]),
                     "Gap": ("at least " if prox.loc[r.unit_id, "At least"] else "")
                            + f"{int(prox.loc[r.unit_id, 'Days apart'])} days"})
    for e in d["events"].itertuples():
        rows.append({"id": e.event_id, "kind": "event", "unit_id": "", "Label": e.event_name,
                     "date": pd.Timestamp(e.start_date), "When": fmt_date(e.start_date, e.date_precision),
                     "near": False, "Nearest": "", "Days apart": None, "Gap": ""})
    out = pd.DataFrame(rows).sort_values(["kind", "date", "Label"]).reset_index(drop=True)
    out["label_date"] = out.date
    for kind in ("unit", "event"):
        last = None
        for i in out.index[out.kind == kind]:
            t = out.at[i, "date"]
            if last is not None and (t - last).days < gap_days:
                t = last + pd.Timedelta(days=round(gap_days))
            out.at[i, "label_date"] = last = t
    return out


def condition_test(d) -> pd.DataFrame:
    """The UK's three conditions, the other units that share each, and which of those
    test before release. 'Founded early' means announced within three months of the UK."""
    u = d["units_in"].set_index("unit_id")
    acc = access_summary(d)
    uk = pd.Timestamp(u.loc["GBR", "announced_date"])
    others = [x for x in unit_order(d) if x != "GBR"]
    pairs = agreement_pairs(d)
    share = {
        "Founded early": [x for x in others if pd.Timestamp(u.loc[x, "announced_date"]) <= uk + pd.DateOffset(months=3)],
        "Signed developer agreements": [x for x in others if x in set(pairs.unit_id)],
        "Five Eyes member": [x for x in others if u.loc[x, "five_eyes"] == "true"],
    }
    rows = []
    for cond, units in share.items():
        test = [x for x in units if acc[x] == "before_release"]
        cap = lambda t: t[:1].upper() + t[1:]
        rows.append({"Condition": cond, "Other units with it": cap(units_prose(d, units)),
                     "Of those, test before release": cap(units_prose(d, test)) or "None",
                     "n_units": len(units), "n_test": len(test)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- numbers


@functools.cache
def metrics() -> dict:
    """Numbers that status.toml can quote as {name}. Recomputed from data/."""
    d = load()
    a = d["counted_activities"]
    pr = a[a.access_level == "unreleased_model"]
    mat = mandate_activity_matrix(d)
    mandated = mat[mat["Mandate passages"] > 0]
    pairs = agreement_pairs(d)
    no_own_powers = int((d["units_in"].statutory_powers_over_developers != "true").sum())

    # who made each English translation, across every table that carries one
    sources = []
    for name, col in [
        ("activities", "quote_translation_source"),
        ("mandates", "passage_translation_source"),
        ("unit_figures", "quote_translation_source"),
        ("milestones", "quote_translation_source"),
        ("unit_evidence", "quote_translation_source"),
        ("candidates", "quote_translation_source"),
    ]:
        if col in d[name].columns:
            sources.extend(d[name][col].tolist())
    tr = pd.Series(sources).value_counts()

    # overview and findings
    units = d["units_in"]
    p = d["counted_passages"]
    n_units = len(units)
    eval_units = [u for u in unit_order(d) if ((p[f"unit_{u}"] == "true") & (p.function_EVAL == "true")).any()]
    br = p[p.access_reading.isin(BEFORE_RELEASE_READS)]
    br_units = [u for u in unit_order(d) if (br[f"unit_{u}"] == "true").any()]
    primary_units = sorted(set(pr[pr.source_type != "secondary"].unit_id))
    devs = list_values(d, "activity", "developer")
    pr_devs = sorted(set(devs[devs.record_id.isin(pr.activity_id)].value))
    st_tab = staff_table(d)
    uk = st_tab[st_tab.unit_id == "GBR"]
    low_staff = []
    if len(uk):
        cut = uk.per_function.iloc[0] / 6
        low_staff = st_tab[(st_tab.unit_id != "GBR") & (st_tab.per_function <= cut)].unit_id.tolist()
    powers = units[units.statutory_powers_over_developers == "true"].unit_id.tolist()
    enf = a[a.unit_id.isin(powers) & (a.activity_type == "enforcement_action")].sort_values("date")
    members = units[units.network_member == "true"].unit_id.tolist()
    non_members = units[units.network_member != "true"].unit_id.tolist()
    return {
        "n_units_word": word(n_units),
        "eval_units_phrase": f"all {word(n_units)}" if len(eval_units) == n_units
        else f"{word(len(eval_units))} of {word(n_units)}",
        "n_counted_documents": p.doc_id.nunique(),
        "prerelease_primary_units": units_prose(d, primary_units),
        "prerelease_developers": join_and(pr_devs),
        "before_release_mandate_units": units_prose(d, br_units),
        "agreement_no_primary_units": units_prose(d, [u for u in unit_order(d)
                                                      if u in set(pairs.unit_id) and u not in primary_units]),
        "low_staff_units": units_prose(d, low_staff),
        "powers_units": units_prose(d, powers),
        "first_enforcement_month": month_year(enf.date.iloc[0]) if len(enf) else "",
        "n_network_members_word": word(len(members)),
        "non_member_units": units_prose(d, non_members),
        "data_as_of": status_text()["site"]["data_as_of"],
        "n_functions": len(FUNCTIONS),
        "n_near_event_word": word(int((announcement_proximity(d)["Days apart"] <= NEAR_EVENT_DAYS).sum())),
        "near_event_days_word": word(NEAR_EVENT_DAYS),
        "n_influence": len(d["reporting_influence"]),
        "n_influence_docs": d["reporting_influence"].source_url.nunique(),
        "influence_developers": join_and(sorted(set(d["reporting_influence"].developer))),
        "n_unmatched_pairs": len(mandated) - int((mandated["Activity records"] > 0).sum()),
        "n_translations_machine": int(tr.get("machine", 0)),
        "n_translations_claude": int(tr.get("claude", 0)),
        "n_translations_official": int(tr.get("official", 0)),
        "n_units": len(d["units_in"]),
        "n_documents": d["passages"].doc_id.nunique(),
        "n_passages": len(d["passages"]),
        "n_counted_passages": len(d["counted_passages"]),
        "n_activities": len(d["activities"]),
        "n_counted_activities": len(a),
        "n_prerelease_records": len(pr),
        "n_prerelease_primary": int((pr.source_type != "secondary").sum()),
        "n_pairs": len(mandated),
        "n_pairs_active": int((mandated["Activity records"] > 0).sum()),
        "n_budget_units": int((d["units_in"].budget_status == "reported").sum()),
        "n_staff_units": int((d["units_in"].staff_status == "reported").sum()),
        "n_no_own_powers": no_own_powers,
        "n_agreement_pairs": len(pairs),
        "n_agreement_pairs_2026": int((pairs["First year"] == "2026").sum()),
    }


class _Safe(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def fill(text: str) -> str:
    return text.format_map(_Safe(metrics()))


def data_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(DATA.glob("*.csv")):
            z.write(f, f"data/{f.name}")
        z.write(ROOT / "docs" / "codebook.md", "codebook.md")
    return buf.getvalue()
