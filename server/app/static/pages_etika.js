"use strict";
/* Raqamli etika: dissertatsiya modellari (II–III bob) – asoslar, 5×3 diagnostika, kompetensiya statistikasi, tahlil */

const CMP = { B: "#1f6feb", N: "#c2410c", M: "#0f766e" };
const CMPN = () => ({ B: t("Bilim (B)"), N: t("Ko‘nikma (N)"), M: t("Munosabat (M)") });
const PN = k => (ST.meta && ST.meta.principles ? `I${k}. ${ST.meta.principles[k - 1].short}` : `I${k}`);
const kcells = (per, lv = true) => [1, 2, 3, 4, 5].map(k => { const p = per[String(k)]; return `<tr><td><span class="dot" style="background:${Charts.PC[k - 1]}"></span>${esc(PN(k))}</td><td class="num">${fx(p.B)}</td><td class="num">${fx(p.N)}</td><td class="num">${fx(p.M)}</td><td class="num"><b>${fx(p.K)}</b></td>${lv ? `<td>${badge(p.level || p.K)}</td>` : ""}</tr>`; }).join("");
const compBars = per => Charts.grouped([1, 2, 3, 4, 5].map(k => "I" + k), ["B", "N", "M"].map(c => ({ name: CMPN()[c], color: CMP[c], values: [1, 2, 3, 4, 5].map(k => per[String(k)][c]) })), { label: t("Komponentlar bo‘yicha") });
const heat5x3 = per => Charts.heat([1, 2, 3, 4, 5].map(PN), ["B", "N", "M", "K"], [1, 2, 3, 4, 5].map(k => ["B", "N", "M", "K"].map(c => per[String(k)][c])), { label: t("5 × 3 kompetensiya xaritasi") });

/* ------------------------------------------------------------ Raqamli etika asoslari */
PAGES.etika = async c => {
  const m = await api("/api/etika/model");
  const lvl3 = v => v === 3 ? `<span class="lvl past">${t("Yuqori")}</span>` : v === 2 ? `<span class="lvl orta">${t("O‘rta")}</span>` : `<span class="lvl yuqori">${t("Past")}</span>`;
  const fac = Object.fromEntries(m.factors.map(f => [f.id, f]));
  // Ekologik model (2.1-rasm): markazda shaxsiy omillar
  const rings = [["ijtimoiy", 150, "#e8eefc"], ["institutsional", 118, "#dbe6fb"], ["pedagogik", 86, "#c9dafa"], ["shaxsiy", 50, "#1f6feb"]];
  const eco = `<svg class="chart" viewBox="0 0 560 330" role="img" aria-label="${t("Omillarning ekologik modeli")}" style="max-width:640px">
    ${rings.map(([id, r, col]) => `<circle cx="170" cy="165" r="${r}" fill="${col}" stroke="#fff" stroke-width="3"/>`).join("")}
    <text x="170" y="161" font-size="13" font-weight="700" fill="#fff" text-anchor="middle">${t("Shaxsiy")}</text><text x="170" y="177" font-size="10.5" fill="#fff" text-anchor="middle">${t("bilim, munosabat")}</text>
    <text x="170" y="96" font-size="11.5" font-weight="600" text-anchor="middle" fill="#0b2a63">${t("Pedagogik · Texnologik")}</text>
    <text x="170" y="64" font-size="11.5" font-weight="600" text-anchor="middle" fill="#0b2a63">${t("Institutsional")}</text>
    <text x="170" y="31" font-size="11.5" font-weight="600" text-anchor="middle" fill="#0b2a63">${t("Ijtimoiy-madaniy, me’yoriy-huquqiy")}</text>
    <g font-size="12" fill="currentColor">${m.factor_order.map((id, i) => `<rect x="345" y="${40 + i * 52}" width="12" height="12" rx="3" fill="${["#1f6feb", "#7aa7f2", "#a9c4f7", "#7aa7f2", "#c9dafa"][i]}"/><text x="364" y="${50 + i * 52}" font-weight="600">${esc(t(fac[id].name))}</text><text x="364" y="${66 + i * 52}" font-size="10.5" opacity=".75">${esc(t(fac[id].measure))}</text>`).join("")}</g></svg>`;
  c.innerHTML = `<div class="hero-ethics card"><div class="kicker">${t("Dissertatsiya modellari · II–III bob")}</div><h2 style="margin:4px 0">${t("Raqamli etika asoslari")}</h2>
    <p class="sub">${t("Platformaning barcha o‘lchovlari shu modellarga tayanadi: besh tamoyil, 5 × 3 kompetensiya modeli, omillarning ekologik modeli, REI algoritmi va T1–T8 etik cheklovlar.")}</p>
    <div class="row">${m.formulas.map(f => `<span class="chip">${esc(f)}</span>`).join("")}</div></div>
  <div class="card mt"><h3>${t("Besh tamoyil va ular bo‘yicha muammolar")}</h3><p class="sub">${t("2.1-jadval: tamoyillar bo‘yicha muammolar tasnifi va oqibatlari")}</p>
    <div class="grid g2">${m.principles.map(p => `<div class="pcard" style="border-left:5px solid ${Charts.PC[p.k - 1]}"><b>${p.code}. ${esc(t(p.name))}</b><p class="sub" style="margin:4px 0 6px">${esc(t(p.def))}</p>
      <ul class="tight">${p.problems.map(x => `<li>${esc(t(x))}</li>`).join("")}</ul><div class="muted small">${t("Oqibatlari")}: ${esc(t(p.outcomes))}</div></div>`).join("")}</div></div>
  <div class="grid g2 mt"><div class="card"><h3>${t("Omillarning ekologik modeli")}</h3><p class="sub">${t("2.1-rasm: U. Bronfenbrenner va I. Ayzen yondashuvlari asosida")}</p>${eco}</div>
    <div class="card"><h3>${t("Omil × muammo ta’sir matritsasi")}</h3><p class="sub">${t("2.3-jadval: adabiyotlar tahlili asosida; 2.3-paragrafda so‘rovnoma bilan tekshiriladi")}</p>
    <div class="tbl-wrap"><table class="t"><tr><th>${t("Tamoyil")}</th>${m.factor_order.map(id => `<th>${esc(t(fac[id].name.split(" ")[0]))}</th>`).join("")}</tr>
    ${m.principles.map(p => `<tr><td>${p.code}</td>${m.matrix[p.k].map(v => `<td>${lvl3(v)}</td>`).join("")}</tr>`).join("")}</table></div>
    <p class="muted small">${t("Shaxsiy va texnologik omillar deyarli barcha muammolarga kuchli ta’sir qiladi; akademik halollik va SI muammolari institutsional darajadagi yechimni talab qiladi.")}</p></div></div>
  <div class="card mt"><h3>${t("Xavf va himoya omillari")}</h3><p class="sub">${t("2.2-jadval")}</p><div class="tbl-wrap"><table class="t"><tr><th>${t("Omillar guruhi")}</th><th>${t("Xavf omillari")}</th><th>${t("Himoya omillari")}</th><th>${t("O‘lchash ko‘rsatkichi")}</th></tr>
    ${m.factors.map(f => `<tr><td><b>${esc(t(f.name))}</b></td><td>${f.risk.map(x => esc(t(x))).join("; ")}</td><td>${f.protect.map(x => esc(t(x))).join("; ")}</td><td class="muted">${esc(t(f.measure))}</td></tr>`).join("")}</table></div></div>
  <div class="card mt"><h3>${t("Raqamli etik kompetensiyaning 5 × 3 modeli")}</h3><p class="sub">${t("2.2-rasm va 2.4-jadval: har bir tamoyil bilim, ko‘nikma va munosabat komponentlari bo‘yicha o‘lchanadi")}</p>
    <div class="tbl-wrap"><table class="t m53"><tr><th>${t("Tamoyil")}</th>${["B", "N", "M"].map(x => `<th style="border-bottom:3px solid ${CMP[x]}">${esc(t(m.components[x]))}</th>`).join("")}</tr>
    ${m.principles.map(p => `<tr><td><span class="dot" style="background:${Charts.PC[p.k - 1]}"></span><b>${p.code}</b> ${esc(t(p.name))}</td>${["B", "N", "M"].map(x => `<td>${esc(t(p.ind[x]))}</td>`).join("")}</tr>`).join("")}</table></div>
    <div class="grid g3 mt">${m.levels.map(l => `<div class="pcard"><span class="lvl ${l.id}">${esc(t(l.name))}</span> <b>K = ${esc(l.range)}</b><p class="sub" style="margin:6px 0 0">${esc(t(l.desc))}</p></div>`).join("")}</div>
    <p class="muted small mt">${t("Diagnostika banki: {0} ta vaziyatli test, {1} ta amaliy topshiriq, {2} ta xulq-atvor va {3} ta munosabat bandi. Har urinishda tamoyil bo‘yicha {4} ta vaziyat va {5} ta topshiriq tasodifiy tanlanadi.", m.bank.B, m.bank.T, m.bank.C, m.bank.D, m.bank.per_attempt.B, m.bank.per_attempt.T)}</p></div>
  <div class="grid g2 mt"><div class="card"><h3>${t("Tadqiqot gipotezalari")}</h3><div class="tbl-wrap"><table class="t">${m.hypotheses.map(h => `<tr><td><b>${h.id}</b></td><td>${esc(t(h.text))}</td><td class="muted">${esc(t(h.test))}</td></tr>`).join("")}</table></div></div>
    <div class="card"><h3>${t("Platformaning etik cheklovlari (T1–T8)")}</h3><div class="tbl-wrap"><table class="t">${m.constraints.map(x => `<tr><td><b>${x.id}</b></td><td>${esc(t(x.name))}</td><td class="muted">${esc(t(x.how))}</td></tr>`).join("")}</table></div></div></div>
  <div class="card mt"><h3>${t("Signallarga mos pedagogik choralar")}</h3><p class="sub">${t("3.10-jadval: platforma faqat tavsiya beradi, qarorni inson qabul qiladi (T6)")}</p>
    <div class="tbl-wrap"><table class="t"><tr><th>${t("Past ko‘rsatkichli tamoyil")}</th><th>${t("Tavsiya etiladigan chora")}</th><th>${t("Mas’ul")}</th></tr>${m.principles.map(p => `<tr><td>${p.code}. ${esc(t(p.name))}</td><td>${esc(t(p.measure))}</td><td class="muted">${esc(t(p.who))}</td></tr>`).join("")}</table></div></div>`;
};

/* ------------------------------------------------------------ Diagnostika (5 × 3) */
const _oldDiag = PAGES.diagnostika;
PAGES.diagnostika = async c => {
  const ov = await api("/api/student/overview");
  if (ov.consent_required) return consentGate(c, () => PAGES.diagnostika(c));
  let my = null;
  try { my = await api("/api/diag/my"); } catch (e) { return _oldDiag(c); }  // eski bundle
  const intro = () => {
    const n = my.attempts.length, last = my.attempts[n - 1];
    c.innerHTML = synth() + `<div class="card hero-ethics"><div class="kicker">${t("II bob, 2.2-paragraf · diagnostika vositasi")}</div><h2 style="margin:4px 0">${t("Raqamli etik kompetensiya diagnostikasi")}</h2>
      <p class="sub">${t("Diagnostika besh tamoyil bo‘yicha uch komponentni o‘lchaydi: bilim – vaziyatli test, ko‘nikma – amaliy topshiriq va xulq-atvor chastotasi, munosabat – Likert shkalasi. Har urinishda savollar bankdan tasodifiy tanlanadi.")}</p>
      <div class="grid g4 mt">${[["B", t("Vaziyatli test"), "4 × 5"], ["N", t("Amaliy topshiriq"), "2 × 5"], ["N", t("Xulq-atvor chastotasi"), "3 × 5"], ["M", t("Munosabat (Likert)"), "3 × 5"]].map(([x, a, b]) => `<div class="pcard" style="border-top:4px solid ${CMP[x]}"><b>${a}</b><div class="muted small">${CMPN()[x]} · ${b}</div></div>`).join("")}</div>
      <div class="row mt"><button class="btn" id="dgo">${n ? t("Yangi diagnostika boshlash") : t("Diagnostikani boshlash")}</button>${n ? `<a class="btn ghost" href="#/kompetensiya">${t("Mening kompetensiyam")}</a>` : ""}<span class="muted">${t("≈ 15–20 daqiqa · 60 savol")}</span></div>
      ${last ? `<p class="muted small mt">${t("Oxirgi natija")}: K = <b>${fx(last.K)}</b> ${badge(last.level)} · ${esc(last.period || "")}</p>` : ""}</div>`;
    $("#dgo").onclick = start;
  };
  const start = async () => {
    let d; try { d = await api("/api/diag/start", { method: "POST", body: {} }); } catch (e) { toast(e.message, "err"); return; }
    const A = {}; [1, 2, 3, 4, 5].forEach(k => A[k] = { B: [], T: [], C: [], D: [] });
    const steps = []; [1, 2, 3, 4, 5].forEach(k => { steps.push([k, "BT"]); steps.push([k, "CD"]); });
    let s = 0;
    const radio = (name, opts, cur) => opts.map((o, j) => `<label><input type="radio" name="${name}" value="${j}" ${cur === j ? "checked" : ""}> ${esc(o)}</label>`).join("");
    const scale = (name, labs, cur) => `<div class="likert">${labs.map((l, j) => `<label><input type="radio" name="${name}" value="${j + 1}" ${cur === j + 1 ? "checked" : ""}>${j + 1}<br>${esc(t(l))}</label>`).join("")}</div>`;
    const draw = () => {
      const [k, part] = steps[s], it = d.items[k], a = A[k];
      let body = `<div class="row"><span class="dot" style="background:${Charts.PC[k - 1]}"></span><b>${esc(PN(k))}</b></div>`;
      if (part === "BT") {
        body += `<h3 style="border-left:4px solid ${CMP.B};padding-left:8px">${t("Bilim: vaziyatli test")}</h3><p class="sub">${t("Vaziyatni o‘qib, eng to‘g‘ri yo‘lni tanlang.")}</p>` +
          it.B.map((q, i) => `<fieldset class="q"><legend class="qt">${i + 1}. ${esc(t(q.q))} <span class="chip">${esc(t(q.bl))}</span></legend>${radio(`b${i}`, q.o.map(t), a.B[i])}</fieldset>`).join("") +
          `<h3 style="border-left:4px solid ${CMP.N};padding-left:8px">${t("Ko‘nikma: amaliy topshiriq")}</h3>` +
          it.T.map((q, i) => `<fieldset class="q"><legend class="qt">${i + 1}. ${esc(t(q.q))}</legend>${radio(`t${i}`, q.o.map(t), a.T[i])}</fieldset>`).join("");
      } else {
        body += `<h3 style="border-left:4px solid ${CMP.N};padding-left:8px">${t("Ko‘nikma: xulq-atvor chastotasi")}</h3><p class="sub">${t("Quyidagilarni qanchalik tez-tez qilasiz?")}</p>` +
          it.C.map((q, i) => `<fieldset class="q"><legend class="qt">${i + 1}. ${esc(t(q))}</legend>${scale(`c${i}`, d.freq, a.C[i])}</fieldset>`).join("") +
          `<h3 style="border-left:4px solid ${CMP.M};padding-left:8px">${t("Munosabat")}</h3><p class="sub">${t("Har bir fikrga qanchalik qo‘shilasiz?")}</p>` +
          it.D.map((q, i) => `<fieldset class="q"><legend class="qt">${i + 1}. ${esc(t(q))}</legend>${scale(`d${i}`, d.likert, a.D[i])}</fieldset>`).join("");
      }
      const last = s === steps.length - 1;
      c.innerHTML = synth() + `<div class="card" style="max-width:900px"><div class="row" style="margin-bottom:8px"><b>${t("Qadam {0} / {1}", s + 1, steps.length)}</b><span class="muted">· ${esc(d.period ? d.period.name : "")}</span></div>
        <div class="steps">${steps.map((_, i) => `<span class="${i <= s ? "on" : ""}"></span>`).join("")}</div>${body}
        <div class="err" id="de" role="alert"></div><div class="row"><button class="btn ghost" id="pv" ${s === 0 ? "disabled" : ""}>${t("Orqaga")}</button><span class="spacer"></span><button class="btn" id="nx">${last ? t("Yakunlash va natijani ko‘rish") : t("Keyingi")}</button></div></div>`;
      $("#pv").onclick = () => { s--; draw(); window.scrollTo(0, 0); };
      $("#nx").onclick = async () => {
        const grab = (pre, n) => { const out = []; for (let i = 0; i < n; i++) { const x = c.querySelector(`input[name="${pre}${i}"]:checked`); if (!x) return null; out.push(+x.value); } return out; };
        if (part === "BT") { const b = grab("b", it.B.length), tt = grab("t", it.T.length); if (!b || !tt) { $("#de").textContent = t("Barcha savollarga javob bering"); return; } a.B = b; a.T = tt; }
        else { const cc = grab("c", it.C.length), dd = grab("d", it.D.length); if (!cc || !dd) { $("#de").textContent = t("Barcha savollarga javob bering"); return; } a.C = cc; a.D = dd; }
        if (!last) { s++; draw(); window.scrollTo(0, 0); return; }
        if (!confirm(t("Javoblarni yuborasizmi? Yuborilgach o‘zgartirib bo‘lmaydi."))) return;
        try {
          const r = await api(`/api/diag/${d.id}/submit`, { method: "POST", body: { answers: A } });
          toast(t("Natijalar saqlandi"), "ok"); diagResult(c, r.result, r, true);
        } catch (e) { $("#de").textContent = e.message; }
      };
    };
    draw();
  };
  intro();
};

function diagResult(c, r, pub, fresh) {
  const per = r.per;
  const lvTxt = { yuqori: t("Tamoyillarni biladi, murakkab vaziyatlarda ham to‘g‘ri qaror qabul qiladi"), orta: t("Asosiy qoidalarni biladi, lekin har doim amalda qo‘llamaydi"), past: t("Tamoyillar haqida tasavvuri yuzaki") };
  c.innerHTML = synth() + (fresh ? `<div class="okbox mb">${t("Javoblaringiz saqlandi. Natija (2.1) formula bo‘yicha hisoblandi: Kᵢ = (Bᵢ + Nᵢ + Mᵢ) / 3.")}</div>` : "") +
    `<div class="grid g2"><div class="card"><div class="hero"><div style="width:220px;flex:none">${Charts.gauge(r.K)}</div><div style="flex:1;min-width:200px">
      <div class="kicker">${t("Raqamli etik kompetensiya")}</div><div class="big">K = ${fx(r.K)}</div>${badge(r.level)}<p class="sub">${esc(lvTxt[r.level])}</p>
      <div class="row">${["B", "N", "M"].map(x => `<span class="chip" style="border-color:${CMP[x]}">${CMPN()[x]}: <b>${fx(r.comp[x])}</b></span>`).join("")}</div></div></div></div>
    <div class="card"><h3>${t("Tamoyillar profili")}</h3>${Charts.radar([1, 2, 3, 4, 5].map(k => "I" + k), ["B", "N", "M"].map(x => ({ name: CMPN()[x], color: CMP[x], values: [1, 2, 3, 4, 5].map(k => per[k][x]), fill: x === "B" ? 1 : 0 })))}</div></div>
    <div class="grid g2 mt"><div class="card"><h3>${t("5 × 3 kompetensiya xaritasi")}</h3><p class="sub">${t("2.6-jadval shaklida: normallashtirilgan qiymatlar (0–1)")}</p>
      <div class="tbl-wrap"><table class="t"><tr><th>${t("Tamoyil")}</th><th class="num">B</th><th class="num">N</th><th class="num">M</th><th class="num">Kᵢ</th><th>${t("Daraja")}</th></tr>${kcells(per)}
      <tr class="tot"><td><b>${t("Umumiy (K)")}</b></td><td class="num">${fx(r.comp.B)}</td><td class="num">${fx(r.comp.N)}</td><td class="num">${fx(r.comp.M)}</td><td class="num"><b>${fx(r.K)}</b></td><td>${badge(r.level)}</td></tr></table></div></div>
      <div class="card"><h3>${t("Komponentlar bo‘yicha")}</h3>${compBars(per)}</div></div>
    <div class="card mt"><h3>${t("Natija tahlili")}</h3><ul>
      <li>${t("Eng past tamoyil")}: <b>${esc(PN(r.weakest))}</b> (Kᵢ = ${fx(per[r.weakest].K)}) – ${t("birinchi navbatdagi yo‘nalish")}.</li>
      <li>${t("Eng yuqori tamoyil")}: <b>${esc(PN(r.strongest))}</b> (Kᵢ = ${fx(per[r.strongest].K)}).</li>
      ${per[r.gap_k].gap > 0 ? `<li>${t("Bilim va ko‘nikma o‘rtasidagi eng katta tafovut")}: <b>${esc(PN(r.gap_k))}</b> (B − N = ${fx(per[r.gap_k].gap)}).</li>` : ""}</ul>
      <div class="grid g2">${[1, 2, 3, 4, 5].map(k => `<div class="pcard" style="border-left:4px solid ${Charts.PC[k - 1]}"><b>${esc(PN(k))}</b> ${badge(per[k].level)}<div class="sub">${esc(t(per[k].izoh))}</div></div>`).join("")}</div></div>
    ${r.measures.length ? `<div class="card mt"><h3>${t("Tavsiya etiladigan choralar")}</h3><p class="sub">${t("3.10-jadval asosida; bu faqat tavsiya, baho yoki jazo emas (T6)")}</p>
      <div class="tbl-wrap"><table class="t"><tr><th>${t("Tamoyil")}</th><th class="num">Kᵢ</th><th>${t("Chora")}</th><th>${t("Mas’ul")}</th></tr>${r.measures.map(x => `<tr><td>${esc(PN(x.k))}</td><td class="num">${fx(x.K)} ${badge(x.level)}</td><td>${esc(t(x.measure))}</td><td class="muted">${esc(t(x.who))}</td></tr>`).join("")}</table></div>
      <div class="row mt"><a class="btn ghost" href="#/tavsiyalar">${t("Mikro-modullar")}</a><a class="btn ghost" href="#/kompetensiya">${t("Mening kompetensiyam (tarix)")}</a><a class="btn ghost" href="#/natija">${t("Umumiy natijam (REI)")}</a></div></div>` : ""}
    ${pub && pub.items ? `<div class="card mt"><h3>${t("Savollar tahlili")}</h3><p class="sub">${t("Xato javoblar ostida to‘g‘ri javob va izoh – bu o‘rganish uchun.")}</p>
      ${[1, 2, 3, 4, 5].map(k => { const it = pub.items[k], rv = r.review[k]; const all = it.B.map(q => ["B", q]).concat(it.T.map(q => ["T", q])); return `<h4 style="margin:16px 0 6px">${esc(PN(k))}</h4>` + all.map(([kind, q], i) => { const v = rv[i]; return `<div class="q ${v.correct ? "ok" : "bad"}"><div class="qt">${v.correct ? "✓" : "✕"} ${kind === "T" ? "🛠 " : ""}${esc(t(q.q))}</div>
        <div class="ans">${t("Sizning javobingiz")}: <b>${esc(t(q.o[v.answer]))}</b>${v.correct ? "" : `<br>${t("To‘g‘ri javob")}: <b>${esc(t(q.o[v.right]))}</b>`}${v.x ? `<br><span class="muted">${esc(t(v.x))}</span>` : ""}</div></div>`; }).join(""); }).join("")}</div>` : ""}`;
  window.scrollTo(0, 0);
}

/* ------------------------------------------------------------ Talaba: mening kompetensiyam (statistika) */
PAGES.kompetensiya = async c => {
  const ov = await api("/api/student/overview");
  if (ov.consent_required) return consentGate(c, () => PAGES.kompetensiya(c));
  let my; try { my = await api("/api/diag/my"); } catch (e) { c.innerHTML = `<div class="card">${t("Yangilanish yuklanmagan.")}</div>`; return; }
  const A = my.attempts;
  if (!A.length) { c.innerHTML = synth() + `<div class="card empty"><h3>${t("Hali diagnostika topshirilmagan")}</h3><p class="sub">${t("Kompetensiyangiz statistikasi birinchi diagnostikadan keyin paydo bo‘ladi.")}</p><a class="btn" href="#/diagnostika">${t("Diagnostikani boshlash")}</a></div>`; return; }
  const labs = A.map((a, i) => `${i + 1}. ${shortP(a.period || "")}`.slice(0, 22));
  const first = A[0], last = A[A.length - 1], d = last.K - first.K;
  c.innerHTML = synth() + `<div class="grid g4">
      <div class="card stat"><div class="kicker">${t("Urinishlar")}</div><div class="big">${A.length}</div></div>
      <div class="card stat"><div class="kicker">${t("Oxirgi K")}</div><div class="big">${fx(last.K)}</div>${badge(last.level)}</div>
      <div class="card stat"><div class="kicker">${t("O‘zgarish")}</div><div class="big" style="color:${d >= 0 ? "var(--ok,#0aac23)" : "#dc3c3d"}">${d >= 0 ? "▲" : "▼"} ${fx(Math.abs(d))}</div><div class="muted small">${t("birinchi urinishga nisbatan")}</div></div>
      <div class="card stat"><div class="kicker">${t("Eng past tamoyil")}</div><div class="big" style="font-size:20px">${esc(PN(last.weakest))}</div></div></div>
    <div class="grid g2 mt"><div class="card"><h3>${t("Kompetensiya dinamikasi")}</h3><p class="sub">${t("K va komponentlar urinishlar bo‘yicha")}</p>
      ${Charts.line(labs, [{ name: "K", color: "var(--ink)", values: A.map(a => a.K), width: 3 }].concat(["B", "N", "M"].map(x => ({ name: CMPN()[x], color: CMP[x], values: A.map(a => a.comp[x]), dash: true }))))}</div>
      <div class="card"><h3>${t("Tamoyillar dinamikasi")}</h3><p class="sub">Kᵢ</p>${Charts.line(labs, [1, 2, 3, 4, 5].map(k => ({ name: PN(k), color: Charts.PC[k - 1], values: A.map(a => a.I[k - 1]) })))}</div></div>
    <div class="grid g2 mt"><div class="card"><h3>${t("Birinchi va oxirgi urinish")}</h3>${Charts.hbars(last.I, [1, 2, 3, 4, 5].map(PN), { compare: A.length > 1 ? first.I : null, compareLabel: t("Birinchi urinish") })}</div>
      <div class="card"><h3>${t("5 × 3 xarita (oxirgi)")}</h3>${heat5x3(my.last.result.per)}</div></div>
    <div class="card mt"><h3>${t("Urinishlar jadvali")}</h3><div class="tbl-wrap"><table class="t"><tr><th>#</th><th>${t("Davr")}</th><th>${t("Sana")}</th><th class="num">B</th><th class="num">N</th><th class="num">M</th><th class="num">K</th><th>${t("Daraja")}</th><th></th></tr>
      ${A.map((a, i) => `<tr><td>${i + 1}</td><td>${esc(a.period || "")}</td><td class="muted">${esc((a.at || "").slice(0, 10))}</td><td class="num">${fx(a.comp.B)}</td><td class="num">${fx(a.comp.N)}</td><td class="num">${fx(a.comp.M)}</td><td class="num"><b>${fx(a.K)}</b></td><td>${badge(a.level)}</td><td><button class="btn ghost small" data-a="${a.id}">${t("Ko‘rish")}</button></td></tr>`).join("")}</table></div>
      <div class="row mt"><a class="btn" href="#/diagnostika">${t("Yangi diagnostika")}</a></div></div>`;
  c.querySelectorAll("[data-a]").forEach(b => b.onclick = async () => { const r = await api(`/api/diag/result/${b.dataset.a}`); diagResult(c, r.result, r, false); });
};

/* ------------------------------------------------------------ Rahbariyat / o‘qituvchi: diagnostika tahlili */
PAGES.diagtahlil = async (c, q = {}) => {
  const qs = new URLSearchParams(Object.entries(q).filter(([, v]) => v)).toString();
  let d; try { d = await api("/api/diag/stats" + (qs ? "?" + qs : "")); } catch (e) { c.innerHTML = `<div class="card">${esc(e.message)}</div>`; return; }
  const sel = `<div class="row card" style="padding:10px 14px"><label>${t("Davr")} <select id="dp">${d.periods.map(p => `<option value="${p.id}" ${p.id === d.period.id ? "selected" : ""}>${esc(p.name)}</option>`).join("")}</select></label>
    <span class="muted small">${t("Kesimlar n ≥ {0} bo‘lganda ko‘rsatiladi (T4). Faqat rozilik bergan talabalar (T2).", d.min_n)}</span></div>`;
  const bind = () => { const s = $("#dp"); if (s) s.onchange = () => PAGES.diagtahlil(c, { period_id: s.value }); };
  if (d.hidden) { c.innerHTML = synth() + sel + `<div class="card mt empty"><h3>${t("Ma’lumot yetarli emas")}</h3><p class="sub">${t("Bu davrda diagnostika topshirganlar soni {0} ta – kamida {1} ta kerak (T4).", d.n, d.min_n)}</p></div>`; bind(); return; }
  const P = d.per, h1 = d.h1.all, hc = d.h2.course;
  const pv = p => p == null ? "—" : p < 0.001 ? "< 0,001" : fx(p, 3);
  const cut = (rows, title) => { const vis = rows.filter(x => !x.hidden); return `<div class="card"><h3>${title}</h3>${vis.length ? Charts.grouped(vis.map(x => x.name), [{ name: "K", color: "var(--ink)", values: vis.map(x => x.K) }].concat(["B", "N", "M"].map(c2 => ({ name: CMPN()[c2], color: CMP[c2], values: vis.map(x => x.comp[c2]) })))) : ""}
    <div class="tbl-wrap"><table class="t"><tr><th></th><th class="num">n</th><th class="num">B</th><th class="num">N</th><th class="num">M</th><th class="num">K</th><th class="num">${t("Yuqori")}</th><th class="num">${t("Past")}</th></tr>
    ${rows.map(x => x.hidden ? `<tr class="muted"><td>${esc(x.name)}</td><td class="num">&lt;${d.min_n}</td><td colspan="6">${t("yashirilgan (T4)")}</td></tr>` : `<tr><td>${esc(x.name)}</td><td class="num">${x.n}</td><td class="num">${fx(x.comp.B)}</td><td class="num">${fx(x.comp.N)}</td><td class="num">${fx(x.comp.M)}</td><td class="num"><b>${fx(x.K)}</b></td><td class="num">${x.levels_pct.yuqori}%</td><td class="num">${x.levels_pct.past}%</td></tr>`).join("")}</table></div></div>`; };
  const tr = d.trend.filter(x => !x.hidden);
  c.innerHTML = synth() + sel + `<div class="grid g4 mt">
      <div class="card stat"><div class="kicker">${t("Respondentlar")}</div><div class="big">${d.n}</div></div>
      <div class="card stat"><div class="kicker">${t("Umumiy kompetensiya K")}</div><div class="big">${fx(d.K)}</div>${badge(d.level)}</div>
      <div class="card stat"><div class="kicker">${t("Eng past tamoyil")}</div><div class="big" style="font-size:19px">${esc(PN(d.order[0]))}</div><div class="muted small">Kᵢ = ${fx(P[d.order[0]].K)}</div></div>
      <div class="card stat"><div class="kicker">H1: B &gt; N</div><div class="big" style="font-size:22px">${h1 ? (h1.ok ? "✓ " + t("tasdiqlandi") : "✕ " + t("tasdiqlanmadi")) : "—"}</div><div class="muted small">${h1 ? `t = ${fx(h1.t)}, p ${pv(h1.p)}, d = ${fx(h1.d)}` : ""}</div></div></div>
    <div class="card mt"><h3>${t("Xulosalar")}</h3><ul>${d.conclusions.map(x => `<li>${esc(t(x))}</li>`).join("")}</ul></div>
    <div class="grid g2 mt"><div class="card"><h3>${t("Tamoyillar va komponentlar (2.6-jadval)")}</h3><p class="sub">${t("Normallashtirilgan o‘rtacha qiymatlar")}</p>
      <div class="tbl-wrap"><table class="t"><tr><th>${t("Tamoyil")}</th><th class="num">B</th><th class="num">N</th><th class="num">M</th><th class="num">Kᵢ</th><th>${t("Daraja")}</th></tr>${kcells(P)}
      <tr class="tot"><td><b>${t("Umumiy (K)")}</b></td><td class="num">${fx(d.comp.B)}</td><td class="num">${fx(d.comp.N)}</td><td class="num">${fx(d.comp.M)}</td><td class="num"><b>${fx(d.K)}</b></td><td>${badge(d.level)}</td></tr></table></div></div>
      <div class="card"><h3>${t("Komponentlar bo‘yicha")}</h3>${compBars(P)}</div></div>
    <div class="grid g2 mt"><div class="card"><h3>${t("Darajalar bo‘yicha taqsimot (2.7-jadval)")}</h3>${Charts.donut(d.levels)}
      <div class="tbl-wrap"><table class="t"><tr><th>${t("Daraja")}</th><th class="num">${t("Soni")}</th><th class="num">%</th></tr>${["yuqori", "orta", "past"].map(l => `<tr><td>${badge(l)}</td><td class="num">${d.levels[l]}</td><td class="num">${d.levels_pct[l]}</td></tr>`).join("")}<tr class="tot"><td>${t("Jami")}</td><td class="num">${d.n}</td><td class="num">100</td></tr></table></div></div>
      <div class="card"><h3>${t("K taqsimoti")}</h3>${Charts.hist(d.hist)}<h3 class="mt">${t("5 × 3 xarita")}</h3>${heat5x3(P)}</div></div>
    ${tr.length > 1 ? `<div class="grid g2 mt"><div class="card"><h3>${t("Davrlar dinamikasi")}</h3>${Charts.line(tr.map(x => shortP(x.period)), [{ name: "K", color: "var(--ink)", values: tr.map(x => x.K), width: 3 }].concat(["B", "N", "M"].map(x => ({ name: CMPN()[x], color: CMP[x], values: tr.map(y => y.comp[x]), dash: true }))))}</div>
      <div class="card"><h3>${t("Tamoyillar dinamikasi")}</h3>${Charts.line(tr.map(x => shortP(x.period)), [1, 2, 3, 4, 5].map(k => ({ name: PN(k), color: Charts.PC[k - 1], values: tr.map(x => x.I[k - 1]) })))}</div></div>` : ""}
    <div class="card mt"><h3>${t("Gipotezalarni tekshirish (2.10-jadval)")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Gipoteza")}</th><th>${t("Test")}</th><th>${t("Natija")}</th><th class="num">p</th><th>${t("Ta’sir kuchi")}</th><th>${t("Qaror")}</th></tr>
      ${h1 ? `<tr><td>H1: B &gt; N</td><td>${t("Juftlangan t-testi")}</td><td>t = ${fx(h1.t)} (B = ${fx(h1.mean_B)}, N = ${fx(h1.mean_N)})</td><td class="num">${pv(h1.p)}</td><td>d = ${fx(h1.d)}</td><td>${h1.ok ? "✓ " + t("Tasdiqlandi") : "✕ " + t("Rad etildi")}</td></tr>` : ""}
      ${[["course", t("kurslar")], ["direction", t("yo‘nalishlar")], ["faculty", t("fakultetlar")]].map(([k, n]) => { const h = d.h2[k]; return h ? `<tr><td>H2: ${n} ${t("bo‘yicha farq")}</td><td>ANOVA</td><td>F(${h.df1}; ${h.df2}) = ${fx(h.F)}</td><td class="num">${pv(h.p)}</td><td>η² = ${fx(h.eta2, 3)}</td><td>${h.ok ? "✓ " + t("Tasdiqlandi") : "✕ " + t("Rad etildi")}</td></tr>` : ""; }).join("")}</table></div>
      <h4 class="mt">${t("H1 tamoyillar kesimida")}</h4><div class="tbl-wrap"><table class="t"><tr><th>${t("Tamoyil")}</th><th class="num">B</th><th class="num">N</th><th class="num">B − N</th><th class="num">t</th><th class="num">p</th><th class="num">d</th></tr>
      ${[1, 2, 3, 4, 5].map(k => { const h = d.h1.by_k[k]; return h ? `<tr><td>${esc(PN(k))}</td><td class="num">${fx(h.mean_B)}</td><td class="num">${fx(h.mean_N)}</td><td class="num"><b>${fx(h.diff)}</b></td><td class="num">${fx(h.t)}</td><td class="num">${pv(h.p)}</td><td class="num">${fx(h.d)}</td></tr>` : ""; }).join("")}</table></div></div>
    <div class="grid g2 mt">${cut(d.by_course, t("Kurslar kesimi (H2)"))}${cut(d.by_direction, t("Ta’lim yo‘nalishlari kesimi"))}</div>
    <div class="grid g2 mt">${cut(d.by_faculty, t("Fakultetlar kesimi"))}${cut(d.by_group, t("Guruhlar kesimi"))}</div>
    <div class="grid g2 mt"><div class="card"><h3>${t("Shkalalar ishonchliligi (2.9-jadval)")}</h3><p class="sub">${t("Kronbax α ≥ 0,70 – qoniqarli")}</p><div class="tbl-wrap"><table class="t"><tr><th>${t("Shkala")}</th><th class="num">${t("Bandlar")}</th><th class="num">α</th><th>${t("Xulosa")}</th></tr>
      ${d.reliability.map(x => `<tr><td>${esc(t(x.scale))}</td><td class="num">${x.items}</td><td class="num"><b>${fx(x.alpha, 3)}</b></td><td>${x.alpha == null ? "—" : x.ok ? "✓ " + t("qoniqarli") : "✕ " + t("past")}</td></tr>`).join("")}</table></div></div>
      <div class="card"><h3>${t("Savollar qiyinligi")}</h3><p class="sub">${t("p – to‘g‘ri javoblar ulushi; eng qiyin savollar yuqorida. Qiyin savollar mavzusi – o‘qitishda e’tibor talab qiladi.")}</p><div class="tbl-wrap" style="max-height:420px;overflow:auto"><table class="t"><tr><th>${t("Kod")}</th><th>${t("Savol")}</th><th class="num">n</th><th class="num">p</th><th>${t("Qiyinlik")}</th></tr>
      ${d.items.map(x => `<tr><td>${esc(x.item)}</td><td class="small">${esc(t(x.q))}</td><td class="num">${x.n}</td><td class="num">${fx(x.p)}</td><td><span class="lvl ${x.diff === "qiyin" ? "past" : x.diff === "oson" ? "yuqori" : "orta"}">${esc(t(x.diff))}</span></td></tr>`).join("")}</table></div></div></div>
    ${d.measures.length ? `<div class="card mt"><h3>${t("Pedagogik choralar (3.10-jadval)")}</h3><p class="sub">${t("Platforma faqat tavsiya beradi, qarorni mas’ul xodim qabul qiladi (T6)")}</p><div class="tbl-wrap"><table class="t"><tr><th>${t("Tamoyil")}</th><th class="num">Kᵢ</th><th>${t("Talqin")}</th><th>${t("Chora")}</th><th>${t("Mas’ul")}</th></tr>
      ${d.measures.map(x => `<tr><td>${esc(PN(x.k))}</td><td class="num">${fx(x.K)} ${badge(x.level)}</td><td class="small">${esc(t(x.izoh))}</td><td>${esc(t(x.measure))}</td><td class="muted">${esc(t(x.who))}</td></tr>`).join("")}</table></div></div>` : ""}`;
  bind();
};
