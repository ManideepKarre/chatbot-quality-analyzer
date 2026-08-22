/* Small, dependency-free SVG chart helpers.
 * Deliberately hand-rolled (no chart library) so the project has zero
 * external runtime dependencies - everything renders from plain SVG. */

const tooltipEl = document.getElementById("tooltip");

function showTooltip(evt, html) {
  tooltipEl.innerHTML = html;
  tooltipEl.style.left = evt.clientX + "px";
  tooltipEl.style.top = (evt.clientY - 12) + "px";
  tooltipEl.classList.add("visible");
}
function hideTooltip() {
  tooltipEl.classList.remove("visible");
}

const SVG_NS = "http://www.w3.org/2000/svg";
function el(tag, attrs = {}) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  return node;
}

/**
 * Horizontal bar chart. One series, categorical or status colors per bar.
 * data: [{ label, value, color }]
 */
function renderBarChart(container, data, { formatValue = (v) => v.toLocaleString() } = {}) {
  container.innerHTML = "";
  if (!data.length) {
    container.innerHTML = '<p class="empty-state">No data.</p>';
    return;
  }

  const rowHeight = 34;
  const width = 420;
  const height = data.length * rowHeight + 10;
  const labelWidth = 128;
  const valueGutter = 46;
  const plotWidth = width - labelWidth - valueGutter;
  const maxVal = Math.max(...data.map((d) => d.value), 1);

  const svg = el("svg", { class: "chart", viewBox: `0 0 ${width} ${height}` });

  data.forEach((d, i) => {
    const y = i * rowHeight;
    const barH = 18;
    const barY = y + (rowHeight - barH) / 2;
    const barW = Math.max((d.value / maxVal) * plotWidth, 2);

    const label = el("text", {
      x: labelWidth - 10, y: y + rowHeight / 2 + 4, "text-anchor": "end", class: "bar-label",
    });
    label.textContent = d.label;
    svg.appendChild(label);

    const track = el("rect", {
      x: labelWidth, y: barY, width: plotWidth, height: barH, rx: 4,
      fill: "var(--gridline)", opacity: 0.5,
    });
    svg.appendChild(track);

    const bar = el("rect", {
      class: "mark",
      x: labelWidth, y: barY, width: barW, height: barH, rx: 4,
      fill: d.color,
    });
    bar.addEventListener("pointermove", (evt) =>
      showTooltip(evt, `<strong>${formatValue(d.value)}</strong> &middot; ${escapeHtml(d.label)}`)
    );
    bar.addEventListener("pointerleave", hideTooltip);
    svg.appendChild(bar);

    const value = el("text", {
      x: labelWidth + barW + 8, y: y + rowHeight / 2 + 4, class: "bar-value",
    });
    value.textContent = formatValue(d.value);
    svg.appendChild(value);
  });

  container.appendChild(svg);
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

/**
 * Single-series line chart with area wash + crosshair tooltip.
 * data: [{ x: "2026-08-01", y: 1.4, meta: {...} }]
 */
function renderLineChart(container, data, { yMin = 0, yMax = 2, formatY = (v) => v.toFixed(2), yTicks = [0, 1, 2] } = {}) {
  container.innerHTML = "";
  if (!data.length) {
    container.innerHTML = '<p class="empty-state">No data.</p>';
    return;
  }

  const width = 900;
  const height = 220;
  const padding = { top: 16, right: 16, bottom: 28, left: 40 };
  const plotW = width - padding.left - padding.right;
  const plotH = height - padding.top - padding.bottom;

  const xFor = (i) => padding.left + (i / Math.max(data.length - 1, 1)) * plotW;
  const yFor = (v) => padding.top + plotH - ((v - yMin) / (yMax - yMin)) * plotH;

  const svg = el("svg", { class: "chart", viewBox: `0 0 ${width} ${height}` });

  // gridlines + y ticks
  yTicks.forEach((t) => {
    const y = yFor(t);
    svg.appendChild(el("line", {
      x1: padding.left, x2: width - padding.right, y1: y, y2: y,
      stroke: "var(--gridline)", "stroke-width": 1,
    }));
    const label = el("text", { x: padding.left - 8, y: y + 3, "text-anchor": "end", class: "axis-label" });
    label.textContent = formatY(t);
    svg.appendChild(label);
  });

  // area fill
  let areaPath = `M ${xFor(0)} ${yFor(data[0].y)}`;
  data.forEach((d, i) => { areaPath += ` L ${xFor(i)} ${yFor(d.y)}`; });
  areaPath += ` L ${xFor(data.length - 1)} ${yFor(yMin)} L ${xFor(0)} ${yFor(yMin)} Z`;
  svg.appendChild(el("path", { d: areaPath, fill: "var(--series-1)", opacity: 0.10, stroke: "none" }));

  // line
  let linePath = `M ${xFor(0)} ${yFor(data[0].y)}`;
  data.forEach((d, i) => { if (i > 0) linePath += ` L ${xFor(i)} ${yFor(d.y)}`; });
  svg.appendChild(el("path", {
    d: linePath, fill: "none", stroke: "var(--series-1)", "stroke-width": 2,
    "stroke-linejoin": "round", "stroke-linecap": "round",
  }));

  // end marker + label
  const lastIdx = data.length - 1;
  svg.appendChild(el("circle", {
    cx: xFor(lastIdx), cy: yFor(data[lastIdx].y), r: 4,
    fill: "var(--series-1)", stroke: "var(--surface-1)", "stroke-width": 2,
  }));

  // x-axis labels: first, mid, last
  [0, Math.floor(lastIdx / 2), lastIdx].forEach((i) => {
    if (i < 0 || i >= data.length) return;
    const label = el("text", { x: xFor(i), y: height - 8, "text-anchor": "middle", class: "axis-label" });
    label.textContent = data[i].x.slice(5); // MM-DD
    svg.appendChild(label);
  });

  // crosshair + hover hit area
  const crosshair = el("line", {
    x1: 0, x2: 0, y1: padding.top, y2: padding.top + plotH,
    stroke: "var(--baseline)", "stroke-width": 1, opacity: 0,
  });
  svg.appendChild(crosshair);

  const hit = el("rect", {
    x: padding.left, y: padding.top, width: plotW, height: plotH, fill: "transparent",
  });
  hit.addEventListener("pointermove", (evt) => {
    const rect = hit.getBoundingClientRect();
    const relX = evt.clientX - rect.left;
    const idx = Math.round((relX / rect.width) * (data.length - 1));
    const clamped = Math.max(0, Math.min(data.length - 1, idx));
    const d = data[clamped];
    crosshair.setAttribute("x1", xFor(clamped));
    crosshair.setAttribute("x2", xFor(clamped));
    crosshair.setAttribute("opacity", 1);
    showTooltip(evt, `<strong>${formatY(d.y)}</strong> avg quality &middot; ${escapeHtml(d.x)} &middot; ${d.meta.conversations} conv.`);
  });
  hit.addEventListener("pointerleave", () => { crosshair.setAttribute("opacity", 0); hideTooltip(); });
  svg.appendChild(hit);

  container.appendChild(svg);
}
