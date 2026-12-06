/* RaqamEtika – SVG grafiklar (tashqi kutubxonasiz, oflayn ishlaydi).
   Har bir belgi (mark) data-tip atributiga ega: sichqoncha bilan ko‘rsatilganda izoh chiqadi. */
const Charts = (() => {
  // Tamoyillar ranglari (I1–I5): yorug‘ va qorong‘i rejim uchun alohida tanlangan qadamlar
  const PCL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"], PCD = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b"];
  const PC = PCL.slice();
  const LV = { yuqori: "#0aac23", orta: "#fbb315", past: "#dc3c3d" };
  const INK = "var(--ink)", INK2 = "var(--ink2)", GRID = "var(--grid)", GRID2 = "var(--grid2)";
  const MOB = () => window.innerWidth < 600;
  const clip = (s, n) => (s = String(s), s.length > n ? s.slice(0, n - 1) + "…" : s);
  const T = (s, ...a) => (window.t ? window.t(s, ...a) : s);
  function setTheme(dark) { (dark ? PCD : PCL).forEach((c, i) => PC[i] = c); }
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const f2 = v => v == null ? "—" : (window.fmtNum ? window.fmtNum(v, 2) : Number(v).toFixed(2));
  const svg = (w, h, body, label) => `<svg class="chart" viewBox="0 0 ${w} ${h}" style="max-width:${Math.round(w * 1.3)}px" role="img" aria-label="${esc(label || "")}">${body}</svg>`;
  // ustun: yuqori uchlari 4px yumaloq, asosga yopishgan
  function barPath(x, y, w, h, horiz) {
    const r = Math.min(4, (horiz ? h : w) / 2, horiz ? w : h);
    if (h <= 0 || w <= 0) return "";
    if (horiz) return `M${x},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h - r}Q${x + w},${y + h} ${x + w - r},${y + h}H${x}Z`;
    return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
  }

  /* Gorizontal ustunlar: I1..I5 (0..1), 0,50 va 0,75 chegaralari bilan */
  function hbars(values, labels, opts = {}) {
    const m = MOB(), W = m ? 400 : 640, rowH = 38, padL = opts.padL || (m ? 168 : 230), padR = 56, top = 22, H = top + rowH * values.length + 26;
    const sx = v => padL + (W - padL - padR) * v;
    let b = "";
    [0, .25, .5, .75, 1].forEach(t => {
      b += `<line x1="${sx(t)}" x2="${sx(t)}" y1="${top - 6}" y2="${H - 22}" stroke="${t === .5 || t === .75 ? GRID2 : GRID}" ${t === .5 || t === .75 ? 'stroke-dasharray="4 3"' : ""}/>`;
      b += `<text x="${sx(t)}" y="${H - 6}" font-size="11" fill="${INK2}" text-anchor="middle">${f2(t)}</text>`;
    });
    if (!m) b += `<text x="${sx(.5)}" y="${top - 10}" font-size="10" fill="${INK2}" text-anchor="middle">${T("past | o‘rta")}</text>`;
    if (!m) b += `<text x="${sx(.75)}" y="${top - 10}" font-size="10" fill="${INK2}" text-anchor="middle">${T("o‘rta | yuqori")}</text>`;
    values.forEach((v, i) => {
      const y = top + i * rowH + 8, h = rowH - 16, col = (opts.colors || PC)[i % 5];
      b += `<text x="${padL - 10}" y="${y + h / 2 + 4}" font-size="12.5" fill="${INK}" text-anchor="end">${esc(m ? clip(labels[i], 19) : labels[i])}</text>`;
      if (v == null) { b += `<text x="${padL + 6}" y="${y + h / 2 + 4}" font-size="12" fill="${INK2}">${T("ma’lumot yo‘q")}</text>`; return; }
      b += `<path class="hit" d="${barPath(padL, y, Math.max(0, sx(v) - padL), h, true)}" fill="${col}" data-tip="<b>${esc(labels[i])}</b><br>I = ${f2(v)}"/>`;
      if (opts.compare && opts.compare[i] != null) {
        const cx = sx(opts.compare[i]);
        b += `<line x1="${cx}" x2="${cx}" y1="${y - 4}" y2="${y + h + 4}" stroke="${INK}" stroke-width="2.5" data-tip="${esc(opts.compareLabel || "Taqqoslash")}: ${f2(opts.compare[i])}" class="hit"/>`;
      }
      b += `<text x="${sx(v) + 6}" y="${y + h / 2 + 4}" font-size="12" font-weight="600" fill="${INK}">${f2(v)}</text>`;
    });
    return svg(W, H, b, opts.label || T("Tamoyillar bo‘yicha indekslar"));
  }

  /* Guruhlangan vertikal ustunlar */
  function grouped(categories, series, opts = {}) {
    const W = MOB() ? Math.min(opts.w || 680, 420) : opts.w || 680, H = opts.h || 280, padL = 40, padB = 46, top = 14, padR = 10;
    const gw = (W - padL - padR) / categories.length, n = series.length;
    const bw = Math.min(26, (gw - 14) / n - 2);
    const max = opts.max || 1, sy = v => top + (H - padB - top) * (1 - v / max);
    let b = "";
    for (let t = 0; t <= 4; t++) {
      const v = max * t / 4;
      b += `<line x1="${padL}" x2="${W - padR}" y1="${sy(v)}" y2="${sy(v)}" stroke="${GRID}"/>`;
      b += `<text x="${padL - 6}" y="${sy(v) + 4}" font-size="11" fill="${INK2}" text-anchor="end">${opts.pct ? Math.round(v * 100) + "%" : f2(v)}</text>`;
    }
    categories.forEach((c, i) => {
      const x0 = padL + i * gw + (gw - (bw + 2) * n) / 2;
      series.forEach((s, j) => {
        const v = s.values[i]; if (v == null) return;
        const x = x0 + j * (bw + 2);
        b += `<path class="hit" d="${barPath(x, sy(v), bw, sy(0) - sy(v))}" fill="${s.color}" data-tip="<b>${esc(c)}</b><br>${esc(s.name)}: ${opts.pct ? Math.round(v * 100) + "%" : f2(v)}"/>`;
      });
      const lab = String(c);
      b += `<text x="${padL + i * gw + gw / 2}" y="${H - padB + 16}" font-size="11.5" fill="${INK}" text-anchor="middle">${esc(lab.length > Math.max(6, gw / 7) ? lab.slice(0, Math.max(5, gw / 7 - 1)) + "…" : lab)}</text>`;
    });
    b += `<line x1="${padL}" x2="${W - padR}" y1="${sy(0)}" y2="${sy(0)}" stroke=GRID2/>`;
    return svg(W, H, b, opts.label) + legend(series);
  }

  function legend(series) {
    if (series.length < 2) return "";
    return `<div class="legend">${series.map(s => `<span><i style="background:${s.color}"></i>${esc(s.name)}</span>`).join("")}</div>`;
  }

  /* Radar (5 o‘q) */
  function radar(labels, series, opts = {}) {
    const W = 560, H = 330, cx = W / 2, cy = 168, R = 112, n = labels.length;
    const pt = (i, v) => { const a = -Math.PI / 2 + i * 2 * Math.PI / n; return [cx + R * v * Math.cos(a), cy + R * v * Math.sin(a)]; };
    let b = "";
    [.25, .5, .75, 1].forEach(t => {
      b += `<polygon points="${labels.map((_, i) => pt(i, t).join(",")).join(" ")}" fill="none" stroke="${t === .5 || t === .75 ? GRID2 : GRID}" ${t === .5 || t === .75 ? 'stroke-dasharray="4 3"' : ""}/>`;
    });
    labels.forEach((l, i) => {
      const [x, y] = pt(i, 1); b += `<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="${GRID}"/>`;
      const [lx, ly] = pt(i, 1.17);
      b += `<text x="${lx}" y="${ly + 4}" font-size="11.5" fill="${INK}" text-anchor="${Math.abs(lx - cx) < 10 ? "middle" : lx > cx ? "start" : "end"}">${esc(l)}</text>`;
    });
    series.forEach(s => {
      const pts = s.values.map((v, i) => pt(i, v ?? 0));
      b += `<polygon points="${pts.map(p => p.join(",")).join(" ")}" fill="${s.color}" fill-opacity="${s.fill ?? .18}" stroke="${s.color}" stroke-width="2" ${s.dash ? 'stroke-dasharray="5 4"' : ""}/>`;
      pts.forEach((p, i) => { b += `<circle class="hit" cx="${p[0]}" cy="${p[1]}" r="5" fill="${s.color}" stroke="#fff" stroke-width="2" data-tip="<b>${esc(labels[i])}</b><br>${esc(s.name)}: ${f2(s.values[i])}"/>`; });
    });
    return svg(W, H, b, opts.label || "Radar") + legend(series);
  }

  /* Halqa: darajalar taqsimoti */
  function donut(levels, opts = {}) {
    const W = 400, H = 230, cx = 115, cy = 115, R = 92, r = 60;
    const items = [["yuqori", T("Yuqori (≥0,75)")], ["orta", T("O‘rta (0,50–0,75)")], ["past", T("Past (<0,50)")]];
    const total = items.reduce((t, [k]) => t + (levels[k] || 0), 0) || 1;
    let a = -Math.PI / 2, b = "";
    items.forEach(([k, name]) => {
      const v = levels[k] || 0; if (!v) return;
      const gap = 0.02, a1 = a + gap / 2, a2 = a + 2 * Math.PI * v / total - gap / 2; a += 2 * Math.PI * v / total;
      const large = a2 - a1 > Math.PI ? 1 : 0, P = (rr, t) => [cx + rr * Math.cos(t), cy + rr * Math.sin(t)];
      const [x1, y1] = P(R, a1), [x2, y2] = P(R, a2), [x3, y3] = P(r, a2), [x4, y4] = P(r, a1);
      b += `<path class="hit" d="M${x1},${y1}A${R},${R} 0 ${large} 1 ${x2},${y2}L${x3},${y3}A${r},${r} 0 ${large} 0 ${x4},${y4}Z" fill="${LV[k]}" data-tip="<b>${name}</b><br>${T("{0} nafar", v)} (${Math.round(100 * v / total)}%)"/>`;
    });
    b += `<text x="${cx}" y="${cy - 2}" font-size="26" font-weight="800" text-anchor="middle" fill="${INK}">${total}</text><text x="${cx}" y="${cy + 18}" font-size="11.5" text-anchor="middle" fill="${INK2}">${T("talaba")}</text>`;
    items.forEach(([k, name], i) => {
      const v = levels[k] || 0, y = 70 + i * 34;
      b += `<rect x="230" y="${y - 10}" width="12" height="12" rx="3" fill="${LV[k]}"/><text x="250" y="${y}" font-size="12" fill="${INK}">${name}</text>`;
      b += `<text x="250" y="${y + 15}" font-size="12" fill="${INK2}">${v} · ${Math.round(100 * v / total)}%</text>`;
    });
    return svg(W, H, b, T("REI darajalari bo‘yicha taqsimot"));
  }

  /* Gistogramma: REI taqsimoti (10 interval) */
  function hist(counts, opts = {}) {
    const W = MOB() ? 400 : 640, H = 220, padL = 34, padB = 30, top = 12, padR = 8, max = Math.max(1, ...counts);
    const bw = (W - padL - padR) / counts.length, sy = v => top + (H - padB - top) * (1 - v / max);
    let b = "";
    for (let t = 0; t <= 3; t++) { const v = Math.round(max * t / 3); b += `<line x1="${padL}" x2="${W - padR}" y1="${sy(v)}" y2="${sy(v)}" stroke="${GRID}"/><text x="${padL - 6}" y="${sy(v) + 4}" font-size="11" fill="${INK2}" text-anchor="end">${v}</text>`; }
    counts.forEach((c, i) => {
      const lo = i / counts.length, col = lo >= .75 ? LV.yuqori : lo >= .5 ? LV.orta : LV.past;
      b += `<path class="hit" d="${barPath(padL + i * bw + 1, sy(c), bw - 2, sy(0) - sy(c))}" fill="${col}" data-tip="REI ${lo.toFixed(1)}–${(lo + .1).toFixed(1)}: <b>${T("{0} nafar", c)}</b>"/>`;
      b += `<text x="${padL + i * bw}" y="${H - 10}" font-size="11" fill="${INK2}" text-anchor="middle">${(window.fmtNum ? window.fmtNum(lo, 1) : lo.toFixed(1))}</text>`;
    });
    b += `<text x="${W - padR}" y="${H - 10}" font-size="11" fill="${INK2}" text-anchor="end">${window.fmtNum ? window.fmtNum(1, 1) : "1.0"}</text>`;
    return svg(W, H, b, T("REI taqsimoti"));
  }

  /* Issiqlik xaritasi: qatorlar × tamoyillar (ketma-ket ko‘k shkala) */
  function heat(rows, cols, matrix, opts = {}) {
    const cw = 74, rh = 34, padL = 170, top = 34, W = padL + cw * cols.length + 8, H = top + rh * rows.length + 8;
    const ramp = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"];
    const col = v => ramp[Math.min(ramp.length - 1, Math.max(0, Math.floor((v - .3) / .6 * ramp.length)))];
    let b = "";
    cols.forEach((c, j) => { b += `<text x="${padL + j * cw + cw / 2}" y="${top - 12}" font-size="11.5" fill="${INK}" text-anchor="middle">${esc(c)}</text>`; });
    rows.forEach((r, i) => {
      b += `<text x="${padL - 10}" y="${top + i * rh + rh / 2 + 4}" font-size="12" fill="${INK}" text-anchor="end">${esc(r)}</text>`;
      cols.forEach((c, j) => {
        const v = matrix[i][j], x = padL + j * cw + 1, y = top + i * rh + 1;
        if (v == null) { b += `<rect x="${x}" y="${y}" width="${cw - 2}" height="${rh - 2}" rx="4" fill="#f0f1f3"/><text x="${x + cw / 2}" y="${y + rh / 2 + 3}" font-size="11" fill="${INK2}" text-anchor="middle">n&lt;min</text>`; return; }
        const dark = v >= .3 + .6 * 3 / 7;
        b += `<rect class="hit" x="${x}" y="${y}" width="${cw - 2}" height="${rh - 2}" rx="4" fill="${col(v)}" data-tip="<b>${esc(r)}</b> · ${esc(c)}<br>${f2(v)}"/>`;
        b += `<text x="${x + cw / 2 - 1}" y="${y + rh / 2 + 3}" font-size="12" font-weight="600" fill="${dark ? "#fff" : "#0b0b0b"}" text-anchor="middle">${f2(v)}${v < .5 ? " ▼" : ""}</text>`;
      });
    });
    return svg(W, H, b, opts.label || T("Issiqlik xaritasi")) + `<div class="legend"><span>${T("Past")}</span>${ramp.map(c => `<i style="background:${c};margin:0"></i>`).join("")}<span>${T("Yuqori")}</span><span>· ▼ – ${T("signal chegarasidan past")} (&lt;${f2(.5)})</span></div>`;
  }

  /* Chiziqli grafik: davrlar bo‘yicha */
  function line(xlabels, series, opts = {}) {
    const W = MOB() ? 420 : 680, H = 250, padL = 44, padB = 34, top = 14, padR = 30, max = 1;
    const sx = i => padL + (xlabels.length === 1 ? (W - padL - padR) / 2 : i * (W - padL - padR) / (xlabels.length - 1));
    const lo = opts.min ?? 0, sy = v => top + (H - padB - top) * (1 - (v - lo) / (max - lo));
    let b = "";
    for (let t = 0; t <= 4; t++) { const v = lo + (max - lo) * t / 4; b += `<line x1="${padL}" x2="${W - padR}" y1="${sy(v)}" y2="${sy(v)}" stroke="${GRID}"/><text x="${padL - 6}" y="${sy(v) + 4}" font-size="11" fill="${INK2}" text-anchor="end">${f2(v)}</text>`; }
    xlabels.forEach((l, i) => { const an = xlabels.length > 1 && i === 0 ? "start" : xlabels.length > 1 && i === xlabels.length - 1 ? "end" : "middle"; b += `<text x="${sx(i) + (an === "start" ? -6 : an === "end" ? 6 : 0)}" y="${H - 10}" font-size="11" fill="${INK2}" text-anchor="${an}">${esc(l)}</text>`; });
    series.forEach(s => {
      const pts = s.values.map((v, i) => v == null ? null : [sx(i), sy(v)]).filter(Boolean);
      if (pts.length > 1) b += `<polyline points="${pts.map(p => p.join(",")).join(" ")}" fill="none" stroke="${s.color}" stroke-width="${s.width || 2}" ${s.dash ? 'stroke-dasharray="5 4"' : ""}/>`;
      s.values.forEach((v, i) => { if (v != null) b += `<circle class="hit" cx="${sx(i)}" cy="${sy(v)}" r="5" fill="${s.color}" stroke="#fff" stroke-width="2" data-tip="<b>${esc(xlabels[i])}</b><br>${esc(s.name)}: ${f2(v)}"/>`; });
    });
    return svg(W, H, b, opts.label) + legend(series);
  }

  /* Yarim doira ko‘rsatkich (REI) */
  function gauge(v) {
    const W = 220, H = 128, cx = 110, cy = 112, R = 92, P = t => [cx + R * Math.cos(Math.PI * (1 - t)), cy - R * Math.sin(Math.PI * (1 - t))];
    const arc = (a, b2, c) => { const [x1, y1] = P(a), [x2, y2] = P(b2); return `<path d="M${x1},${y1}A${R},${R} 0 0 1 ${x2},${y2}" stroke="${c}" stroke-width="16" fill="none"/>`; };
    let b = arc(0, .495, "#f6c7c7") + arc(.505, .745, "#fde6a8") + arc(.755, 1, "#bfe9c6");
    if (v != null) { const [x, y] = P(Math.max(0, Math.min(1, v))); b += `<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="${INK}" stroke-width="3" stroke-linecap="round"/><circle cx="${cx}" cy="${cy}" r="6" fill="${INK}"/>`; }
    b += `<text x="${cx - R}" y="${cy + 14}" font-size="10" fill="${INK2}" text-anchor="middle">0</text><text x="${cx + R}" y="${cy + 14}" font-size="10" fill="${INK2}" text-anchor="middle">1</text>`;
    return svg(W, H + 6, b, "REI");
  }

  // Global izoh (tooltip)
  const tip = document.createElement("div"); tip.id = "tip"; document.addEventListener("DOMContentLoaded", () => document.body.appendChild(tip));
  document.addEventListener("mousemove", e => {
    const t = e.target.closest && e.target.closest("[data-tip]");
    if (!t) { tip.style.opacity = 0; return; }
    tip.innerHTML = t.getAttribute("data-tip"); tip.style.opacity = 1;
    const x = Math.min(window.innerWidth - tip.offsetWidth - 12, e.clientX + 14);
    tip.style.left = x + "px"; tip.style.top = (e.clientY + 14) + "px";
  });
  return { hbars, grouped, radar, donut, hist, heat, line, gauge, PC, LV, esc, f2, setTheme };
})();
