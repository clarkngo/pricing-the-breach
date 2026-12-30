// Pricing the Breach — progress bar, reveal-on-scroll, chart tooltips, sortable tables, sector cards.
(() => {
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Reading progress
  const bar = document.querySelector(".progress");
  if (bar) {
    const upd = () => {
      const h = document.documentElement;
      const p = h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight);
      bar.style.transform = `scaleX(${p})`;
    };
    addEventListener("scroll", upd, { passive: true });
    upd();
  }

  // Reveal on scroll
  const els = document.querySelectorAll(".reveal");
  if (reduce || !("IntersectionObserver" in window)) {
    els.forEach((e) => e.classList.add("in"));
  } else {
    const io = new IntersectionObserver(
      (ents) => ents.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }),
      { rootMargin: "0px 0px -8% 0px" }
    );
    els.forEach((e) => io.observe(e));
  }

  // Chart tooltips: any element with data-tip inside .chart.
  // Line charts: hit columns carry data-cx (SVG x) to place the crosshair.
  document.querySelectorAll(".chart").forEach((chart) => {
    const tip = document.createElement("div");
    tip.className = "tip";
    tip.setAttribute("role", "status");
    chart.appendChild(tip);
    const svg = chart.querySelector("svg");
    const xh = chart.querySelector(".xhair");
    let current = null;

    const show = (el, cx, cy) => {
      tip.innerHTML = el.dataset.tip;
      tip.classList.add("on");
      chart.classList.add("hovering");
      if (current && current !== el) current.closest(".row")?.classList.remove("on");
      el.closest(".row")?.classList.add("on");
      current = el;
      if (xh && el.dataset.cx) { xh.setAttribute("x1", el.dataset.cx); xh.setAttribute("x2", el.dataset.cx); }
      const r = chart.getBoundingClientRect();
      let x = cx - r.left + 14, y = cy - r.top + 14;
      const w = tip.offsetWidth, h = tip.offsetHeight;
      if (x + w > r.width) x = cx - r.left - w - 14;
      if (y + h > r.height) y = Math.max(0, cy - r.top - h - 14);
      x = Math.max(4, Math.min(x, r.width - w - 4));
      tip.style.left = `${x}px`;
      tip.style.top = `${y}px`;
    };
    const hide = () => {
      tip.classList.remove("on");
      chart.classList.remove("hovering");
      current?.closest(".row")?.classList.remove("on");
      current = null;
    };
    chart.querySelectorAll("[data-tip]").forEach((el) => {
      el.addEventListener("pointermove", (ev) => show(el, ev.clientX, ev.clientY));
      el.addEventListener("pointerleave", hide);
      el.addEventListener("focus", () => {
        const b = el.getBoundingClientRect();
        show(el, b.left + b.width / 2, b.top + b.height / 2);
      });
      el.addEventListener("blur", hide);
    });
    svg?.addEventListener("pointerleave", hide);
  });

  // Sortable tables (click a header button)
  document.querySelectorAll("table.sortable").forEach((table) => {
    table.querySelectorAll("th").forEach((th, i) => {
      const btn = th.querySelector("button");
      if (!btn) return;
      btn.addEventListener("click", () => {
        const asc = th.getAttribute("aria-sort") !== "ascending";
        table.querySelectorAll("th").forEach((o) => o.removeAttribute("aria-sort"));
        th.setAttribute("aria-sort", asc ? "ascending" : "descending");
        const tb = table.tBodies[0];
        const rows = [...tb.rows];
        rows.sort((a, b) => {
          const x = a.cells[i].dataset.v ?? a.cells[i].innerText;
          const y = b.cells[i].dataset.v ?? b.cells[i].innerText;
          const nx = parseFloat(x), ny = parseFloat(y);
          const r = !isNaN(nx) && !isNaN(ny) ? nx - ny : x.localeCompare(y);
          return asc ? r : -r;
        });
        rows.forEach((r) => tb.appendChild(r));
      });
    });
  });

  // Sector cards: open from hash / in-page links; expand-all / collapse-all
  const openFor = (hash) => {
    const d = hash && document.querySelector(hash);
    if (d && d.tagName === "DETAILS") d.open = true;
  };
  openFor(location.hash);
  document.querySelectorAll('a[href^="#"]').forEach((a) => a.addEventListener("click", () => openFor(a.getAttribute("href"))));
  document.querySelectorAll("[data-expand]").forEach((b) =>
    b.addEventListener("click", () => document.querySelectorAll("details.sector").forEach((d) => (d.open = b.dataset.expand === "1")))
  );
})();
