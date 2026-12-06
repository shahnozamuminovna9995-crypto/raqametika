/* O‘qituvchi sahifalari: guruh agregatlari (3.5-jadval), signallar va inson qarori (T6), hisobot. */
"use strict";

function miniHist(h) {
  if (!h) return ""; const m = Math.max(1, ...h);
  return `<svg viewBox="0 0 100 24" style="width:100%;height:24px" role="img" aria-label="${t("REI taqsimoti")}">${h.map((c, i) => { const hh = 22 * c / m; return `<rect x="${i * 10 + .5}" y="${23 - hh}" width="9" height="${hh}" rx="1.5" fill="${i >= 7.5 ? Charts.LV.yuqori : i >= 5 ? Charts.LV.orta : Charts.LV.past}" data-tip="REI ${fmtNum(i / 10, 1)}–${fmtNum((i + 1) / 10, 1)}: ${t("{0} nafar", c)}"/>`; }).join("")}</svg>`;
}
function groupExplain(groups) {
  const shown = groups.filter(g => !g.hidden);
  if (!shown.length) return "";
  const thr = ST.meta.signal_threshold, li = [];
  shown.forEach(g => {
    const low = g.I.map((v, k) => [v, k]).filter(x => x[0] != null && x[0] < thr);
    const share = g.levels ? (g.levels.past || 0) / g.n : 0;
    let s = `<b>${esc(g.name)}</b>: REI ${fx(g.REI)} (${LVN()[g.level]})`;
    if (low.length) s += " – " + t("signal: {0}", low.map(x => `I${x[1] + 1} = ${fx(x[0])}`).join(", "));
    else s += " – " + t("signal yo‘q");
    if (share >= .2) s += "; " + t("talabalarning {0} qismi past darajada", pct(share));
    li.push(s);
  });
  const hid = groups.length - shown.length;
  return `<div class="explain mt"><h4>${t("Guruhlar bo‘yicha xulosa")}</h4><ul>${li.map(x => `<li>${x}</li>`).join("")}</ul>${hid ? `<div class="muted">${t("{0} ta guruh n < {1} sababli ko‘rsatilmadi (T4).", hid, ST.meta.min_group_n)}</div>` : ""}</div>`;
}

PAGES.guruhlar = async c => {
  const run = async () => {
    const d = await api("/api/teacher/overview?period_id=" + ST.period);
    const shown = d.groups.filter(g => !g.hidden), s = d.summary;
    const open = d.signals.filter(x => x.status !== "yopildi").length;
    c.innerHTML = synth() + `<div class="grid g4">
      ${kpi(t("Guruhlarim bo‘yicha REI"), s.n ? fx(s.REI) : "—", s.n ? badge(s.level) : "", t("Faqat ko‘rsatilgan guruhlardagi rozilik bergan talabalar bo‘yicha o‘rtacha REI."))}
      ${kpi(t("Tahlilga kirgan talabalar"), s.n || 0, t("faqat rozilik berganlar (T2)"))}
      ${kpi(t("Ko‘rsatilgan guruhlar"), `${shown.length} / ${d.groups.length}`, t("n < {0} guruhlar yashiriladi (T4)", d.min_n))}
      ${kpi(t("Ochiq signallar"), open, `<a href="#/signallar">${t("Ko‘rib chiqish →")}</a>`, t("Guruhda biror I_k signal chegarasidan past bo‘lsa yaratiladi; yopish uchun yozma qaror kerak (T6)."))}</div>
    ${s.n ? `<div class="mt">${levelExplain(s.REI, "oqituvchi")}</div>` : ""}
    ${shown.length ? `<div class="grid g2 mt"><div class="card"><h3>${t("Guruhlar va tamoyillar")}</h3><p class="sub">${t("Qisman indekslar I<sub>k</sub>; ▼ – 0,50 dan past (signal)")}</p>${Charts.heat(shown.map(g => g.name), ST.meta.principles.map(p => p.code), shown.map(g => g.I))}</div>
      <div class="card"><h3>${t("REI darajalari")}</h3><p class="sub">${t("Barcha ko‘rsatilgan guruhlar bo‘yicha")}</p>${Charts.donut(s.levels || {})}</div></div>
      <div class="card mt"><h3>${t("Guruhlarni solishtirish")}</h3><p class="sub">${t("Tamoyillar bo‘yicha o‘rtacha qiymatlar")}</p>${Charts.grouped(pnames(), shown.map((g, i) => ({ name: g.name, color: Charts.PC[i % 5], values: g.I })))}</div>` : ""}
    <div class="card mt"><h3>${t("Guruhlar jadvali")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Guruh")}</th><th class="num">n</th><th class="num">REI</th><th>${t("Daraja")}</th>${ST.meta.principles.map(p => `<th class="num">${p.code}</th>`).join("")}<th>${t("REI taqsimoti")}</th></tr>
      ${d.groups.map(g => g.hidden ? `<tr class="hid"><td>${esc(g.name)}</td><td colspan="9">${t("Rozilik bergan talabalar soni {0} dan kam – natija anonimlik maqsadida ko‘rsatilmaydi (T4)", d.min_n)}</td></tr>`
        : `<tr><td><b>${esc(g.name)}</b></td><td class="num">${g.n}</td><td class="num"><b>${fx(g.REI)}</b></td><td>${badge(g.level)}</td>${g.I.map(v => `<td class="num" style="${v < ST.meta.signal_threshold ? "color:var(--crit-ink);font-weight:700" : ""}">${v < ST.meta.signal_threshold ? "▼ " : ""}${fx(v)}</td>`).join("")}<td style="width:170px">${miniHist(g.hist)}</td></tr>`).join("")}</table></div>
      ${groupExplain(d.groups)}
      <p class="muted">${t("O‘qituvchi alohida talabaning javoblari va natijalarini ko‘rmaydi – faqat guruh agregatlari (3.5-jadval).")}</p></div>`;
  };
  periodPicker(run); await run();
};

PAGES.signallar = async c => {
  const run = async () => {
    const d = ST.me.role === "oqituvchi" ? await api("/api/teacher/overview?period_id=" + ST.period) : await api("/api/leader/signals?period_id=" + ST.period);
    const can = ST.me.role !== "admin", lead = ST.me.role !== "oqituvchi";
    const cnt = st => d.signals.filter(x => x.status === st).length;
    c.innerHTML = synth() + `<div class="note mb"><b>${t("Inson nazorati (T6).")}</b> ${t("Signal guruhda biror tamoyil bo‘yicha qisman indeks {0} dan past bo‘lganda qoidaga asoslangan holda yaratiladi. Platforma faqat tekshirishni tavsiya qiladi: yakuniy xulosani va chorani mas’ul xodim belgilaydi, avtomatik intizomiy chora qo‘llanilmaydi.", fx(ST.meta.signal_threshold))}</div>
    <div class="grid g3 mb">${kpi(t("Yangi"), cnt("yangi"))}${kpi(t("Ko‘rib chiqilmoqda"), cnt("korib_chiqilmoqda"))}${kpi(t("Yopildi (qaror qabul qilingan)"), cnt("yopildi"))}</div>
    <div class="card"><div class="tbl-wrap"><table class="t"><tr><th>${t("Guruh")}</th>${lead ? `<th>${t("Fakultet")}</th>` : ""}<th>${t("Tamoyil")}</th><th class="num">I<sub>k</sub></th><th>${t("Holat")}</th><th>${t("Qaror / chora")}</th><th></th></tr>
    ${d.signals.length ? d.signals.map(s => `<tr><td><b>${esc(s.gname)}</b></td>${lead ? `<td>${esc(s.fname || "")}</td>` : ""}<td><span class="dot" style="background:${Charts.PC[s.k - 1]}"></span>${esc(pshort(s.k))}</td><td class="num" style="color:var(--crit-ink);font-weight:700">▼ ${fx(s.value)}</td>
      <td><span class="st ${s.status}">${SIG()[s.status]}</span></td><td class="muted" style="max-width:340px">${esc(s.decision || "")}</td><td>${can ? `<button class="btn ghost small" data-s="${s.id}">${t("Ko‘rib chiqish")}</button>` : ""}</td></tr>`).join("") : `<tr><td colspan="7" class="muted">${t("Bu davr uchun signal yo‘q.")}</td></tr>`}</table></div></div>`;
    c.querySelectorAll("[data-s]").forEach(b => b.onclick = () => {
      const s = d.signals.find(x => x.id === +b.dataset.s), rec = (d.recommendations || {})[s.k];
      modal(`<h3>${t("Signal")}: ${esc(s.gname)} · ${esc(pshort(s.k))}</h3><p class="sub">${t("Guruh o‘rtachasi I<sub>{0}</sub> = <b>{1}</b> (chegara {2})", s.k, fx(s.value), fx(s.threshold))}</p>
        ${rec ? `<div class="note"><b>${t("Tavsiya etilgan ta’limiy tadbir:")}</b> ${esc(rec.title)}<ul class="tip-list">${rec.tips.map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>` : ""}
        <div class="field mt"><label for="ss">${t("Holat")}</label><select id="ss">${Object.entries(SIG()).map(([k, v]) => `<option value="${k}" ${k === s.status ? "selected" : ""}>${v}</option>`).join("")}</select></div>
        <div class="field"><label for="sd">${t("Qabul qilingan qaror yoki chora (yopish uchun majburiy)")}</label><textarea id="sd" rows="4">${esc(s.decision || "")}</textarea></div>
        <div class="err" id="se"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="sok">${t("Saqlash")}</button></div>`, bg => {
        bg.querySelector("#sok").onclick = async () => { try { await api("/api/signals/" + s.id, { method: "POST", body: { status: bg.querySelector("#ss").value, decision: bg.querySelector("#sd").value } }); bg.remove(); toast(t("Saqlandi")); run(); } catch (e) { bg.querySelector("#se").textContent = e.message; } };
      });
    });
  };
  periodPicker(run); await run();
};

PAGES.hisobot = async c => {
  const run = () => {
    const p = ST.meta.periods.find(x => x.id === ST.period), lead = ST.me.role !== "oqituvchi";
    c.innerHTML = synth() + `<div class="grid g3">
      <div class="card"><h3>${t("Excel hisobot (XLSX)")}</h3><p class="sub">${lead ? t("Natijalar, xolislik auditi, tajriba-sinov va indikatorlar varaqlari. Faqat anonim agregatlar.") : t("Natijalar va indikatorlar varaqlari. Faqat anonim agregatlar.")}</p><button class="btn" id="rx">⇩ ${t("XLSX yuklab olish")}</button></div>
      <div class="card"><h3>${t("CSV jadval")}</h3><p class="sub">${t("Boshqa dasturlarda (SPSS, Excel) tahlil qilish uchun.")}</p><button class="btn ghost" id="rc">⇩ ${t("CSV yuklab olish")}</button></div>
      ${lead ? `<div class="card"><h3>${t("Chop etish / PDF")}</h3><p class="sub">${t("Rahbariyat uchun davriy tahliliy hisobot (brauzerda «PDF sifatida saqlash»).")}</p><a class="btn ghost" href="#/print">⎙ ${t("Hisobotni ochish")}</a></div>` : ""}</div>
      <p class="muted mt">${t("Davr")}: ${esc(p ? p.name : "")}. ${t("Hisobot joriy interfeys tilida tuziladi. Har bir eksport harakatlar jurnaliga yoziladi (T8).")}</p>`;
    $("#rx").onclick = () => download(`/api/reports/xlsx?period_id=${ST.period}`, `RaqamEtika_hisobot_${ST.period}.xlsx`);
    $("#rc").onclick = () => download(`/api/reports/csv?period_id=${ST.period}`, `RaqamEtika_hisobot_${ST.period}.csv`);
  };
  periodPicker(run); run();
};
