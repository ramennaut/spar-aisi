// Do New AISIs Follow the UK Model? Runs the poster's scrolling steps and the quotes drawer.
//
// build.py writes each figure as an SVG whose marks are <g class="mark" data-key=...>,
// with data- attributes that say what each mark is. Each story step has data-focus, a CSS
// selector. Each panel's heading and figure pin while one box beside them (under them on a
// phone) morphs from step to step as the reader scrolls, and marks the active step does not
// name fade.
//
// build.py also writes two kinds of JSON into the page: "quotes" (record id to quote HTML)
// and "drawers-NAME" (mark key to what the drawer shows). Clicking a mark opens the drawer
// with the quotes behind it. The quote HTML is escaped at build time, so it is inserted as
// is. An open drawer is kept in the URL, e.g. #cells=SGP.GOV, so it can be linked to.

(function () {
  "use strict";

  const quotes = readJSON("quotes") || {};

  function readJSON(id) {
    const el = document.getElementById(id);
    return el ? JSON.parse(el.textContent) : null;
  }

  // Drawer blocks: {html: html} as is, {p: html} a paragraph, {h: text} a small heading,
  // {q: [ids], first: n, more: "Read the other {n} records"} quotes with the rest folded.
  function renderBlocks(blocks) {
    let out = "";
    for (const b of blocks) {
      if (b.html !== undefined) out += b.html;
      else if (b.p !== undefined) out += "<p>" + b.p + "</p>";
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

  // The URL fragment holds either an anchor (#powers) or an open drawer (#lanes=GBR.before).
  function readState() {
    const h = location.hash.slice(1);
    return h.includes("=") ? new URLSearchParams(h) : null;
  }

  function writeState(name, key) {
    const url = location.pathname + location.search;
    history.replaceState(null, "", key ? "#" + new URLSearchParams([[name, key]]).toString() : url);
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

  // ---------------------------------------------------------------- drawer
  // The drawer opens for a clicked mark in a figure, or for an evidence link
  // (<button data-drawer="evidence">). Either way, the trigger gets focus back on close.
  const drawer = document.getElementById("drawer");
  const drawerTitle = document.getElementById("drawer-title");
  const drawerBody = document.getElementById("drawer-body");
  let openFig = null, openTrigger = null, noteShown = false;

  const HL_NOTE = '<p class="hl-note"><mark>Highlighted</mark> words say when a model was tested, ' +
    "or name a developer or model that the record lists. The highlighting is this site's, not the source's.</p>";

  function closeDrawer(restoreFocus) {
    if (!drawer || drawer.hidden) return;
    drawer.hidden = true;
    document.body.classList.remove("drawer-open");
    if (openFig) {
      openFig.classList.remove("has-sel");
      for (const m of openFig.querySelectorAll(".mark.is-sel")) {
        m.classList.remove("is-sel");
        m.setAttribute("aria-pressed", "false");
      }
    }
    if (openTrigger && openTrigger.tagName === "BUTTON") openTrigger.setAttribute("aria-expanded", "false");
    if (restoreFocus && openTrigger) openTrigger.focus({ preventScroll: true });
    openFig = openTrigger = null;
    writeState("", "");
  }

  function openDrawer(o) {
    if (!drawer) return;
    closeDrawer(false);
    openFig = o.fig || null;
    openTrigger = o.trigger;
    if (openFig) {
      openFig.classList.add("has-sel");
      for (const m of openFig.querySelectorAll(".mark")) {
        const on = m.dataset.key === o.trigger.dataset.key;
        m.classList.toggle("is-sel", on);
        if (m.hasAttribute("role")) m.setAttribute("aria-pressed", on ? "true" : "false");
      }
    } else {
      o.trigger.setAttribute("aria-expanded", "true");
    }
    drawerTitle.textContent = o.trigger.dataset.title || "";
    const html = renderBlocks(o.blocks);
    // The note on highlighting shows the first time highlighted quotes open, then not again.
    const note = html.includes("<mark>") && !noteShown;
    if (note) noteShown = true;
    drawerBody.innerHTML = (note ? HL_NOTE : "") + html;
    drawerBody.scrollTop = 0;
    drawer.hidden = false;
    document.body.classList.add("drawer-open");
    writeState(o.name, o.trigger.dataset.key);
  }

  // The drawer's width can be dragged by its right edge, set with the arrow keys on that edge,
  // or switched to nearly the full screen with Expand. The width is kept for the next visit.
  function setDrawerWidth(w, keep) {
    const max = window.innerWidth - 24;
    w = Math.max(320, Math.min(max, Math.round(w)));
    drawer.style.setProperty("--drawer-w", w + "px");
    const wide = w >= max - 40;
    const btn = drawer.querySelector(".drawer-size");
    btn.textContent = wide ? "Shrink" : "Expand";
    btn.setAttribute("aria-pressed", wide ? "true" : "false");
    if (keep) try { localStorage.setItem("drawer-w", String(w)); } catch (e) { /* storage off */ }
  }

  if (drawer) {
    let lastW = 460;
    try { lastW = +localStorage.getItem("drawer-w") || 460; } catch (e) { /* storage off */ }
    setDrawerWidth(lastW, false);
    const width = () => drawer.getBoundingClientRect().width;
    drawer.querySelector(".drawer-size").addEventListener("click", () => {
      const max = window.innerWidth - 24;
      if (width() >= max - 40) setDrawerWidth(lastW < max - 40 ? lastW : 460, true);
      else { lastW = width(); setDrawerWidth(max, true); }
    });
    const grip = drawer.querySelector(".drawer-grip");
    grip.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      grip.setPointerCapture(e.pointerId);
      drawer.classList.add("is-dragging");
    });
    grip.addEventListener("pointermove", (e) => {
      if (drawer.classList.contains("is-dragging")) setDrawerWidth(e.clientX, false);
    });
    const stop = () => {
      if (!drawer.classList.contains("is-dragging")) return;
      drawer.classList.remove("is-dragging");
      lastW = width();
      setDrawerWidth(lastW, true);
    };
    grip.addEventListener("pointerup", stop);
    grip.addEventListener("pointercancel", stop);
    grip.addEventListener("keydown", (e) => {
      const d = e.key === "ArrowRight" ? 40 : e.key === "ArrowLeft" ? -40 : 0;
      if (d) { e.preventDefault(); lastW = width() + d; setDrawerWidth(lastW, true); }
    });
    drawer.querySelector(".drawer-close").addEventListener("click", () => closeDrawer(true));
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDrawer(true); });
  }

  // ---------------------------------------------------------------- figures
  const figures = {};
  for (const fig of document.querySelectorAll(".figure[data-chart]")) {
    const name = fig.dataset.chart;
    const drawers = readJSON("drawers-" + name) || {};
    const marks = Array.from(fig.querySelectorAll(".mark"));
    figures[name] = { fig, drawers, marks };

    // Clicking the open mark again closes the drawer.
    function toggle(m) {
      hideTip();
      if (openTrigger === m) { closeDrawer(false); return; }
      if (drawers[m.dataset.key]) openDrawer({ fig, trigger: m, name, blocks: drawers[m.dataset.key] });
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
  }

  // ---------------------------------------------------------------- evidence links
  const evidence = readJSON("drawers-evidence") || {};
  const evButtons = Array.from(document.querySelectorAll("button[data-drawer]"));
  for (const btn of evButtons) {
    btn.setAttribute("aria-expanded", "false");
    btn.addEventListener("click", () => {
      if (openTrigger === btn) { closeDrawer(false); return; }
      if (evidence[btn.dataset.key]) openDrawer({ trigger: btn, name: "evidence", blocks: evidence[btn.dataset.key] });
    });
  }

  // A linked drawer opens on load, with what opened it scrolled into view.
  const state = readState();
  if (state) {
    for (const [name, key] of state) {
      if (name === "evidence") {
        const btn = evButtons.find((x) => x.dataset.key === key);
        if (btn && evidence[key]) {
          openDrawer({ trigger: btn, name, blocks: evidence[key] });
          btn.scrollIntoView({ block: "center" });
        }
      } else {
        const f = figures[name];
        // The figure has a wide and a narrow drawing. Use the one on screen.
        const m = f && (f.marks.find((x) => x.dataset.key === key && x.getClientRects().length) ||
                        f.marks.find((x) => x.dataset.key === key));
        if (m && f.drawers[key]) {
          openDrawer({ fig: f.fig, trigger: m, name, blocks: f.drawers[key] });
          (f.fig.closest(".scrolly") || f.fig).scrollIntoView({ block: "start" });
        }
      }
      break;
    }
  }

  // The header is sticky, so pinned figures sit below its actual height.
  const header = document.querySelector(".site-header");
  function setHeader() { document.documentElement.style.setProperty("--header", header.offsetHeight + "px"); }
  if (header) { setHeader(); window.addEventListener("resize", setHeader); }

  // ---------------------------------------------------------------- scrolling steps
  // A panel stays on screen over a stretch of scrolling that is split evenly among its steps,
  // and the step for the current share is active. In a story panel that stretch is the steps
  // column, whose box holds still; in the methods panel it is the runway under the pinned
  // arrows. The active step's focus selector picks the marks that stay at full strength. An
  // empty focus shows every mark.
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  function activate(scrolly, step, first) {
    const steps = Array.from(scrolly.querySelectorAll(".step"));
    const k = steps.indexOf(step);
    // The box eases from the old step's height to the new one's while the text crossfades
    const box = scrolly.querySelector(".side .box");
    const h0 = box ? box.offsetHeight : 0;
    steps.forEach((s, i) => s.classList.toggle("is-active", i === k));
    if (box) {
      box.style.height = "";
      const h1 = box.offsetHeight;
      if (!first && !reduceMotion.matches && h0 && h0 !== h1) {
        box.style.height = h0 + "px";
        void box.offsetHeight;
        box.style.height = h1 + "px";
      }
    }
    scrolly.querySelectorAll(".dot").forEach((d, i) => {
      if (i === k) d.setAttribute("aria-current", "step"); else d.removeAttribute("aria-current");
    });
    const f = figures[scrolly.dataset.for];
    if (!f) return;
    const sel = step.dataset.focus || "";
    f.fig.classList.toggle("has-focus", !!sel);
    for (const m of f.marks) m.classList.toggle("is-off", !!sel && !m.matches(sel));
    // A figure with a cursor (the UK timeline) slides it to the step's event and fills the
    // axis up to there. A step with no event fills the axis to the end and hides the cursor.
    for (const plot of f.fig.querySelectorAll("svg.plot")) {
      const cur = plot.querySelector(".cursor"), bar = plot.querySelector(".progress");
      if (!cur) continue;
      const x0 = +cur.dataset.x0, x1 = +cur.dataset.x1;
      const ev = sel && Array.from(plot.querySelectorAll(".mark[data-cx]")).find((m) => m.matches(sel));
      const x = ev ? +ev.dataset.cx : x1;
      cur.style.transform = "translate(" + (x - x0) + "px, 0)";
      cur.style.opacity = ev ? "1" : "0";
      bar.style.transform = "scaleX(" + (x - x0) / (x1 - x0) + ")";
    }
  }

  const scrollies = Array.from(document.querySelectorAll(".scrolly"));
  const headerHeight = () => (header ? header.offsetHeight : 0);

  const phone = window.matchMedia("(max-width: 820px)");

  // Where the panel pins. On a phone a story panel's heading scrolls off and its figure pins
  // under the header, with the step box held in the space below. A panel taller than the
  // screen pins by its bottom edge instead, so the figure stays in view and the heading scrolls off.
  function fit() {
    for (const sc of scrollies) {
      const pin = sc.querySelector(".pin");
      const rail = sc.querySelector(".rail");
      pin.style.height = pin.style.top = "";
      if (rail) rail.style.height = rail.style.top = "";
      const fig = pin.querySelector(".figure");
      if (phone.matches && rail && fig) {
        pin.style.top = (headerHeight() - fig.offsetTop + 8) + "px";
        const below = stickTop(sc) + pin.offsetHeight;
        rail.style.top = below + "px";
        rail.style.height = Math.max(160, window.innerHeight - below) + "px";
      } else if (pin.scrollHeight > pin.clientHeight + 1) {
        pin.style.height = "auto";
        pin.style.top = (window.innerHeight - pin.offsetHeight) + "px";
      }
    }
  }
  const stickTop = (sc) => parseFloat(getComputedStyle(sc.querySelector(".pin")).top) || headerHeight();

  // The stretch of scrolling a panel's steps share: where it starts on the page, and how long it is
  function track(sc) {
    const rail = sc.querySelector(".rail");
    if (rail) {
      const steps = sc.querySelector(".steps");
      const top = parseFloat(getComputedStyle(rail).top) || headerHeight();
      return { start: window.scrollY + steps.getBoundingClientRect().top - top,
               run: Math.max(1, steps.offsetHeight - rail.offsetHeight) };
    }
    return { start: window.scrollY + sc.getBoundingClientRect().top - stickTop(sc),
             run: sc.querySelector(".runway").offsetHeight || 1 };
  }

  function stepIndex(sc, n) {
    const t = track(sc);
    const p = (window.scrollY - t.start) / t.run;
    return Math.max(0, Math.min(n - 1, Math.floor(p * n)));
  }

  let ticking = false;
  function update() {
    ticking = false;
    const vh = window.innerHeight;
    for (const sc of scrollies) {
      const box = sc.getBoundingClientRect();
      if (box.bottom < 0 || box.top > vh) continue;
      // The UK timeline fades in once its panel has pinned and fills the screen
      if (sc.closest(".uk-story")) sc.classList.toggle("is-in", box.top - stickTop(sc) < 2);
      const steps = sc.querySelectorAll(".step");
      const active = steps[stepIndex(sc, steps.length)];
      if (active && active !== sc.activeStep) { sc.activeStep = active; activate(sc, active); }
    }
  }

  if (scrollies.length) {
    document.body.classList.add("js-steps");
    for (const sc of scrollies) {
      const steps = sc.querySelectorAll(".step");
      if (steps.length) { sc.activeStep = steps[0]; activate(sc, steps[0], true); }
      // A dot scrolls to the middle of its step's share
      sc.querySelectorAll(".dot").forEach((d, i) => d.addEventListener("click", () => {
        const t = track(sc);
        window.scrollTo({ top: t.start + (i + 0.5) * t.run / steps.length });
      }));
    }
    fit();
    if (document.fonts) document.fonts.ready.then(() => { fit(); update(); });
    const onScroll = () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } };
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", () => { fit(); onScroll(); });
    update();
  }

  // The closing, the limitations, and the references fade in as one block once their text
  // has scrolled a third of the way up the screen, so the reader sees it happen.
  const reveals = document.querySelectorAll(".reveal");
  if (reveals.length && "IntersectionObserver" in window) {
    document.body.classList.add("js-reveal");
    const io = new IntersectionObserver((entries) => {
      for (const en of entries) {
        if (!en.isIntersecting) continue;
        const r = en.target.closest(".reveal");
        r.classList.add("is-in");
        r.querySelectorAll(":scope > *").forEach((c) => io.unobserve(c));
      }
    }, { rootMargin: "0px 0px -33% 0px" });
    reveals.forEach((r) => r.querySelectorAll(":scope > *").forEach((c) => io.observe(c)));
  }

  window.addEventListener("scroll", hideTip, { passive: true });
})();
