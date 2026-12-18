// Do New AISIs Follow the UK Model? The records page: filter every mandate passage and activity record.
//
// build.py writes all records into the page as JSON (id "records"). Quotes are shown in
// full, never shortened. The filters are kept in the URL's query, so a search can be linked to.

(function () {
  "use strict";

  const data = JSON.parse(document.getElementById("records").textContent);
  const form = document.getElementById("filters");
  const list = document.getElementById("results");
  const count = document.getElementById("count");
  const PAGE = 50;
  let shown = PAGE;

  function esc(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  const lines = (s) => esc(s).replace(/\n/g, "<br>");

  function quoteHTML(r) {
    const cite = r.url ? '<a href="' + esc(r.url) + '">' + esc(r.c) + "</a>" : esc(r.c);
    let out = '<div class="quote"><p class="lead-in">' + esc(r.lead) + "</p>" +
      "<blockquote>" + lines(r.q) + " (" + cite + ")</blockquote>";
    if (r.tr) out += '<p class="translation">' + esc(r.tb) + ". " + lines(r.tr) + "</p>";
    if (r.meta) out += '<p class="quote-meta">' + esc(r.meta) + "</p>";
    return out + "</div>";
  }

  function state() {
    return {
      passage: form.elements.passage.checked,
      activity: form.elements.activity.checked,
      unit: form.elements.unit.value,
      fn: form.elements.fn.value,
      q: form.elements.q.value.trim(),
      counted: form.elements.counted.checked,
    };
  }

  function matches(r, s) {
    if (r.k === "passage" && !s.passage) return false;
    if (r.k === "activity" && !s.activity) return false;
    if (s.counted && !r.n) return false;
    if (s.unit && !r.u.includes(s.unit)) return false;
    if (s.fn && !r.f.includes(s.fn)) return false;
    if (s.q) {
      const q = s.q.toLowerCase();
      if (!(r.q.toLowerCase().includes(q) || (r.tr || "").toLowerCase().includes(q) || r.id.toLowerCase() === q)) return false;
    }
    return true;
  }

  function render(resetPage) {
    if (resetPage) shown = PAGE;
    const s = state();
    const hits = data.records.filter((r) => matches(r, s));
    count.textContent = hits.length === 0 ? "No records match these filters."
      : hits.length === 1 ? "1 record." : hits.length + " records, oldest first.";
    list.innerHTML = hits.slice(0, shown).map(quoteHTML).join("");
    if (hits.length > shown) {
      const more = document.createElement("button");
      more.type = "button";
      more.className = "show-more";
      more.textContent = "Show " + Math.min(PAGE, hits.length - shown) + " more of the " + (hits.length - shown) + " left";
      more.addEventListener("click", () => { shown += PAGE; render(false); });
      list.appendChild(more);
    }
    const params = new URLSearchParams();
    if (!s.passage) params.set("passages", "no");
    if (!s.activity) params.set("activities", "no");
    if (s.unit) params.set("unit", s.unit);
    if (s.fn) params.set("function", s.fn);
    if (s.q) params.set("q", s.q);
    if (!s.counted) params.set("counted", "all");
    const qs = params.toString();
    history.replaceState(null, "", qs ? "?" + qs : location.pathname);
  }

  // Start from the URL's query, if any
  const p = new URLSearchParams(location.search);
  form.elements.passage.checked = p.get("passages") !== "no";
  form.elements.activity.checked = p.get("activities") !== "no";
  form.elements.unit.value = p.get("unit") || "";
  form.elements.fn.value = p.get("function") || "";
  form.elements.q.value = p.get("q") || "";
  form.elements.counted.checked = p.get("counted") !== "all";

  let timer;
  form.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => render(true), 150); });
  form.addEventListener("submit", (e) => e.preventDefault());
  render(true);
})();
