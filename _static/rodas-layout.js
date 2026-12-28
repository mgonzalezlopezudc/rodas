document.addEventListener("DOMContentLoaded", () => {
  const root = document.documentElement;
  const sidebar = document.querySelector(".sidebar-drawer");
  const toggle = document.getElementById("rodas-sidebar-toggle");
  const handle = document.getElementById("rodas-sidebar-resizer");
  if (!sidebar || !toggle || !handle) return;

  const read = (key) => {
    try { return localStorage.getItem(key); } catch { return null; }
  };
  const save = (key, value) => {
    try { localStorage.setItem(key, value); } catch { /* Storage is optional. */ }
  };
  const desktop = window.matchMedia("(min-width: 63.001em)");
  const updateToggle = () => {
    const expanded = !root.classList.contains("rodas-sidebar-hidden");
    toggle.setAttribute("aria-expanded", String(expanded));
    toggle.setAttribute("aria-label", expanded ? "Hide navigation" : "Show navigation");
  };
  sidebar.id = "rodas-navigation";
  toggle.setAttribute("aria-controls", sidebar.id);
  root.classList.toggle("rodas-sidebar-hidden", read("rodas-sidebar") === "hidden");
  updateToggle();
  toggle.addEventListener("click", () => {
    const hidden = root.classList.toggle("rodas-sidebar-hidden");
    save("rodas-sidebar", hidden ? "hidden" : "visible");
    updateToggle();
  });

  const setWidth = (width) => {
    const maximum = Math.max(200, Math.min(460, Math.floor(window.innerWidth * 0.45)));
    const value = Math.round(Math.max(200, Math.min(maximum, width)));
    root.style.setProperty("--rodas-sidebar-width", `${value}px`);
    handle.setAttribute("aria-valuemax", String(maximum));
    handle.setAttribute("aria-valuenow", String(value));
    save("rodas-sidebar-width", String(value));
  };
  const savedWidth = Number(read("rodas-sidebar-width"));
  if (Number.isFinite(savedWidth) && savedWidth >= 200 && savedWidth <= 460) setWidth(savedWidth);
  handle.addEventListener("pointerdown", (event) => {
    if (event.button !== 0) return;
    handle.setPointerCapture(event.pointerId);
    setWidth(event.clientX);
  });
  handle.addEventListener("pointermove", (event) => {
    if (handle.hasPointerCapture(event.pointerId)) setWidth(event.clientX);
  });
  handle.addEventListener("dblclick", () => setWidth(300));
  handle.addEventListener("keydown", (event) => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    setWidth(sidebar.getBoundingClientRect().width + (event.key === "ArrowLeft" ? -10 : 10));
  });
  window.addEventListener("resize", () => {
    if (desktop.matches && root.style.getPropertyValue("--rodas-sidebar-width"))
      setWidth(sidebar.getBoundingClientRect().width || Number(handle.getAttribute("aria-valuenow")));
  });
});

// Keep a short comparison side by side. If the columns do not fit, repeat
// their headings beside each value so the reader can follow one row at a time.
document.addEventListener("DOMContentLoaded", () => {
  for (const table of document.querySelectorAll("article .table-wrapper table")) {
    if (table.tHead?.rows.length !== 1 || table.querySelector("[rowspan], [colspan]")) continue;
    const headers = Array.from(table.tHead.rows[0].cells, cell => cell.textContent.trim());
    const wrapper = table.closest(".table-wrapper");
    let lastWidth = 0;
    const fitRows = () => {
      if (wrapper.clientWidth === lastWidth) return;
      lastWidth = wrapper.clientWidth;
      table.classList.remove("read-by-row");
      if (table.offsetWidth <= lastWidth) return;
      for (const row of table.querySelectorAll("tbody tr")) {
        Array.from(row.cells).forEach((cell, index) => {
          cell.dataset.column = headers[index];
        });
      }
      table.classList.add("read-by-row");
    };
    new ResizeObserver(fitRows).observe(wrapper);
  }
});
