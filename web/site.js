// AI Safety Institutes. Clicking a mark in a figure shows the quotes behind it.
//
// build.py writes each figure as an SVG whose marks are <g class="mark" data-key=...>,
// and writes two JSON blocks into the page: "quotes" (record id to quote HTML) and
// "panels-NAME" (mark key to what the panel under the figure shows). The quote HTML
// is escaped at build time, so it is inserted as is. A selection is kept in the URL,
// e.g. #cells=SGP.GOV, so it can be linked to.

(function () {
  "use strict";

  const quotes = readJSON("quotes") || {};

  function readJSON(id) {
    const el = document.getElementById(id);
    return el ? JSON.parse(el.textContent) : null;
  }

  // Panel blocks: {p: html} a paragraph, {h: text} a small heading,
  // {q: [ids], first: n, more: "Read the other {n} records"} quotes with the rest folded.
  function renderBlocks(blocks) {
    let out = "";
    for (const b of blocks) {
      if (b.p !== undefined) out += "<p>" + b.p + "</p>";
      else if (b.h !== undefined) out += "<h4>" + escapeHTML(b.h) + "</h4>";
      else if (b.q) {
        const first = b.first || b.q.length;
        out += b.q.slice(0, first).map((id) => quotes[id]).join("");
        const rest = b.q.slice(first);
        if (rest.length) {
          out += '<details class="more"><summary>' + escapeHTML(b.more.replace("{n}", rest.length)) +
            "</summary>" + rest.map((id) => quotes[id]).join("") + "</details>";
        }
      }
    }
    return out;
  }

  function escapeHTML(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  // The URL fragment holds either an anchor (#powers) or selections (#lanes=GBR.Before%20release).
  function readState() {
    const h = location.hash.slice(1);
    return h.includes("=") ? new URLSearchParams(h) : new URLSearchParams();
  }

  function writeState(name, key) {
    const state = readState();
    if (key) state.set(name, key); else state.delete(name);
    const s = state.toString();
    history.replaceState(null, "", s ? "#" + s : location.pathname + location.search);
  }

  // ---------------------------------------------------------------- tooltip
  const tip = document.createElement("div");
  tip.className = "tip";
  tip.hidden = true;
  tip.setAttribute("role", "tooltip");
  document.body.appendChild(tip);

  function showTip(mark, x, y) {
    const rows = JSON.parse(mark.dataset.tip || "[]");
    if (!rows.length) return;
    tip.innerHTML = "<table>" + rows.map(([k, v]) =>
      "<tr><th>" + escapeHTML(k) + "</th><td>" + escapeHTML(v) + "</td></tr>").join("") + "</table>";
    tip.hidden = false;
    const r = tip.getBoundingClientRect();
    const left = Math.min(x + 14, window.innerWidth - r.width - 8);
    const top = y + 14 + r.height > window.innerHeight ? y - r.height - 10 : y + 14;
    tip.style.left = Math.max(8, left) + "px";
    tip.style.top = Math.max(8, top) + "px";
  }

  function hideTip() { tip.hidden = true; }

  // ---------------------------------------------------------------- figures
  for (const fig of document.querySelectorAll(".figure[data-chart]")) {
    const name = fig.dataset.chart;
    const panels = readJSON("panels-" + name) || {};
    const panel = document.getElementById("panel-" + name);
    const initial = panel ? panel.innerHTML : "";
    const marks = Array.from(fig.querySelectorAll(".mark"));
    let current = "";

    function select(key, scroll) {
      if (key && !panels[key]) key = "";
      current = key;
      fig.classList.toggle("has-sel", !!key);
      for (const m of marks) {
        const on = m.dataset.key === key;
        m.classList.toggle("is-sel", on);
        m.setAttribute("aria-pressed", on ? "true" : "false");
      }
      if (panel) {
        panel.innerHTML = key
          ? '<p class="clear"><button type="button">Clear the selection</button></p>' + renderBlocks(panels[key])
          : initial;
        const clear = panel.querySelector(".clear button");
        if (clear) clear.addEventListener("click", () => { select("", false); writeState(name, ""); });
        if (key && scroll) panel.scrollIntoView({ block: "nearest", behavior: "smooth" });
      }
    }

    // Clicking the selected mark again clears the selection.
    function toggle(m) {
      const key = current === m.dataset.key ? "" : m.dataset.key;
      select(key, true);
      writeState(name, key);
    }

    for (const m of marks) {
      m.addEventListener("click", () => toggle(m));
      // SVG elements have no click() method, so the keyboard calls toggle directly.
      m.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(m); }
      });
      m.addEventListener("mousemove", (e) => showTip(m, e.clientX, e.clientY));
      m.addEventListener("mouseleave", hideTip);
      m.addEventListener("focus", () => {
        const r = m.getBoundingClientRect();
        showTip(m, r.right, r.top);
      });
      m.addEventListener("blur", hideTip);
    }

    const start = readState().get(name);
    if (start) select(start, false);
  }

  window.addEventListener("scroll", hideTip, { passive: true });
})();
