/* Rahbariyat sahifalari: umumiy panel, kesimlar, algoritm izi va T1–T8, tajriba-sinov (3.12-jadval),
   xolislik auditi (T7), sifat (Kronbax α, SUS), chop etiladigan hisobot. */
"use strict";

function aggTable(items, title, mn, nameFn) {
  const nm = nameFn || (x => x);
  return `<div class="tbl-wrap"><table class="t"><tr><th>${title}</th><th class="num">n</th>${ST.meta.principles.map(p => `<th class="num">${p.code}</th>`).join("")}<th class="num">REI</th><th>${t("Daraja")}</th></tr>
  ${items.map(g => g.hidden ? `<tr class="hid"><td>${esc(nm(g.name))}</td><td colspan="8">${t("n < {0}: maxfiylik uchun ko‘rsatilmaydi (T4)", mn)}</td></tr>`
    : `<tr><td><b>${esc(nm(g.name))}</b></td><td class="num">${g.n}</td>${g.I.map(v => `<td class="num" style="${v < ST.meta.signal_threshold ? "color:var(--crit-ink);font-weight:700" : ""}">${fx(v)}</td>`).join("")}<td class="num"><b>${fx(g.REI)}</b></td><td>${badge(g.level)}</td></tr>`).join("")}</table></div>`;
}
const courseName = x => t("{0}-kurs", x);

function leaderExplain(s, d) {
  const li = [], lv = s.levels || {}, n = s.n || 1;
  li.push(t("Talabalarning {0} qismi yuqori, {1} qismi o‘rta, {2} qismi past darajada.", pct((lv.yuqori || 0) / n), pct((lv.orta || 0) / n), pct((lv.past || 0) / n)));
  const fac = d.by_faculty.filter(f => !f.hidden).sort((a, b) => a.REI - b.REI);
  if (fac.length > 1) li.push(t("Eng past natija: <b>{0}</b> (REI {1}); eng yuqori: <b>{2}</b> (REI {3}).", esc(fac[0].name), fx(fac[0].REI), esc(fac[fac.length - 1].name), fx(fac[fac.length - 1].REI)));
  if (d.ethics.excluded_no_consent) li.push(t("{0} talaba rozilik bermagani uchun tahlilga kiritilmadi (T2).", d.ethics.excluded_no_consent));
  if (d.ethics.hidden_groups) li.push(t("{0} ta guruh n < {1} sababli yashirildi (T4).", d.ethics.hidden_groups, d.min_n));
  return `<div class="explain"><h4>${t("Tahliliy xulosa")}</h4>${principleNotes(s.I)}<ul>${li.map(x => `<li>${x}</li>`).join("")}</ul><div class="muted">${t("Platforma tavsiya beradi, qarorni inson qabul qiladi (T6).")}</div></div>`;
}

PAGES.panel = async c => {
  const run = async () => {
    const d = await api("/api/leader/overview?period_id=" + ST.period);
    const s = d.summary, e = d.ethics;
    const sigOpen = d.signals.filter(x => x.status !== "yopildi").reduce((a, x) => a + x.c, 0);
    const weak = s.I ? s.I.map((v, k) => [v, k]).filter(x => x[0] != null).sort((a, b) => a[0] - b[0])[0] : null;
    const shownG = d.by_group.filter(g => !g.hidden).length;
    const tr = d.trends.filter(x => !x.hidden);
    c.innerHTML = synth() + `<div class="grid g4">
      ${kpi(t("Integral indeks (REI)"), s.hidden ? "—" : fx(s.REI), s.hidden ? "" : badge(s.level) + ` <span class="muted">SD = ${fx(s.sd)}</span>`, t("REI = Σ w_k·I_k (3.3). Darajalar: ≥ 0,75 yuqori; 0,50–0,75 o‘rta; < 0,50 past."))}
      ${kpi(t("Rozilik bergan talabalar"), e.consented, t("jami yozuvlar: {0}, rozilik yo‘q: {1}", e.students, e.students - e.consented), t("Faqat ongli rozilik bergan talabalar tahlilga kiradi (T2)."))}
      ${kpi(t("Ko‘rsatilgan guruhlar"), shownG, t("yashirilgan (n < {0}): {1}", d.min_n, e.hidden_groups), t("Rozilik bergan talabalar soni {0} dan kam guruhlar ko‘rsatilmaydi (T4).", d.min_n))}
      ${kpi(t("Eng zaif tamoyil"), weak ? `<span style="font-size:18px;line-height:1.25;display:block">I${weak[1] + 1} · ${esc(ST.meta.principles[weak[1]].short)}</span>` : "—", weak ? `I${weak[1] + 1} = ${fx(weak[0])} · ${t("tavsiya: o‘quv tadbiri")}` : "")}</div>
    ${s.hidden ? "" : `<div class="grid g2 mt"><div>${levelExplain(s.REI, "rahbariyat")}</div><div>${leaderExplain(s, d)}</div></div>`}
    <div class="grid g32 mt"><div class="card"><h3>${t("Tamoyillar bo‘yicha indekslar (I₁–I₅)")}</h3><p class="sub">${t("Muassasa bo‘yicha o‘rtacha")}, ${esc(d.period.name)}</p>${s.I ? Charts.hbars(s.I, pnames()) : ""}</div>
      <div class="card"><h3>${t("REI darajalari bo‘yicha taqsimot")}</h3><p class="sub">${t("Talabalar soni va ulushi")}</p>${s.levels ? Charts.donut(s.levels) : ""}</div></div>
    <div class="card mt"><div class="row"><h3>${t("Guruhlar kesimida (anonim, agregat)")}</h3><span class="spacer"></span><button class="btn small" id="csv">⇩ ${t("Hisobotni CSV ga eksport qilish")}</button></div>
      ${aggTable(d.by_group, t("Guruh"), d.min_n)}
      <p class="muted">${t("T4: rozilik bergan talabalar soni {0} dan kam guruhlar ko‘rsatilmaydi. T6: platforma faqat tavsiya beradi, qarorni inson qabul qiladi.", d.min_n)} <span class="chip">${t("Ochiq signallar")}: ${sigOpen}</span></p></div>
    <div class="grid g2 mt"><div class="card"><h3>${t("Fakultetlar × tamoyillar")}</h3><p class="sub">${t("Anonim agregatlar; ▼ – signal chegarasidan past")}</p>${Charts.heat(d.by_faculty.map(f => f.name), ST.meta.principles.map(p => p.code), d.by_faculty.map(f => f.hidden ? [null, null, null, null, null] : f.I))}</div>
      <div class="card"><h3>${t("Dinamika")}</h3><p class="sub">${t("O‘lchov davrlari bo‘yicha REI va tamoyillar")}</p>${tr.length ? Charts.line(tr.map(x => shortP(x.period)), [{ name: "REI", color: "var(--ink)", values: tr.map(x => x.REI), width: 3 }].concat(ST.meta.principles.map((p, k) => ({ name: p.code, color: Charts.PC[k], values: tr.map(x => x.I[k]) }))), { min: .3 }) : ""}</div></div>
    <div class="grid g2 mt"><div class="card"><h3>${t("REI taqsimoti")}</h3><p class="sub">${t("Talabalar soni REI intervallari bo‘yicha")}</p>${s.hist ? Charts.hist(s.hist) : ""}</div>
      <div class="card"><h3>${t("Fakultetlar bo‘yicha REI")}</h3><p class="sub">${t("O‘rtacha qiymat va darajasi")}</p>${aggTable(d.by_faculty, t("Fakultet"), d.min_n)}</div></div>`;
    $("#csv").onclick = () => download(`/api/reports/csv?period_id=${ST.period}`, `RaqamEtika_hisobot_${ST.period}.csv`);
  };
  periodPicker(run); await run();
};

PAGES.kesimlar = async c => {
  const run = async () => {
    const d = await api("/api/leader/overview?period_id=" + ST.period);
    const sh = a => a.filter(x => !x.hidden);
    c.innerHTML = synth() + `<div class="note mb">${t("Rahbariyat faqat anonim agregatlarni ko‘radi: guruh, fakultet, yo‘nalish va kurs kesimida, har birida kamida {0} nafar rozilik bergan talaba (3.5-jadval, T4).", d.min_n)}</div>
      <div class="card"><h3>${t("Yo‘nalishlar kesimida")}</h3>
      ${Charts.grouped(sh(d.by_direction).map(x => x.name), [{ name: "REI", color: Charts.PC[0], values: sh(d.by_direction).map(x => x.REI) }], { h: 240 })}${aggTable(d.by_direction, t("Yo‘nalish"), d.min_n)}</div>
      <div class="grid g2 mt"><div class="card"><h3>${t("Kurslar kesimida")}</h3>${aggTable(d.by_course, t("Kurs"), d.min_n, courseName)}</div>
      <div class="card"><h3>${t("Fakultetlar kesimida")}</h3>${aggTable(d.by_faculty, t("Fakultet"), d.min_n)}</div></div>
      <div class="card mt"><h3>${t("Guruhlar kesimida")}</h3>${Charts.grouped(pnames(), sh(d.by_group).map((g, i) => ({ name: g.name, color: Charts.PC[i % 5], values: g.I })), { h: 260 })}${aggTable(d.by_group, t("Guruh"), d.min_n)}</div>`;
  };
  periodPicker(run); await run();
};

PAGES.jarayon = async c => {
  const run = async () => {
    const d = await api("/api/leader/pipeline?period_id=" + ST.period);
    const s = d.steps, C = d.compliance;
    const ev = x => {
      const v = x.detail;
      return {
        T1: t("{0} ta indikator, har birining maqsadi talabaga ko‘rsatiladi", v.indicators),
        T2: t("{0} talaba rozilik bergan; {1} talaba hisobdan chiqarilgan", v.consented, v.excluded),
        T3: t("Bazada ism, e-pochta va talaba raqami saqlanmaydi; importda ortiqcha ustunlar tashlab yuboriladi"),
        T4: t("{0} ta psevdonim (HMAC); {1} ta guruh n < {2} sababli yashirilgan", v.pseudonyms, v.hidden, v.min_n),
        T5: t("(3.1)–(3.3) formulalar, vaznlar va har bir indikator hissasi foydalanuvchiga ochiq"),
        T6: t("{0} ochiq, {1} yopilgan signal; qarorsiz yopilgan: {2}", v.open, v.closed, v.closed_without_decision),
        T7: t("{0} kesim ANOVA bilan tekshirildi; tekshirish tavsiya etilgan: {1}", v.dimensions, v.flags),
        T8: t("Jurnalda {0} ta yozuv ({1} xil harakat); parollar PBKDF2, sessiya HttpOnly", v.entries, v.kinds),
      }[x.code];
    };
    const links = { T4: "#/kesimlar", T6: "#/signallar", T7: "#/xolislik", T8: ST.me.role === "admin" ? "#/jurnal" : null, T5: "#/metodika", T1: "#/metodika" };
    c.innerHTML = synth() + `<div class="note mb">${t("Bu sahifa dissertatsiyadagi REI hisoblash algoritmi blok-sxemasini joriy davr ma’lumotlari bilan ko‘rsatadi: har bir bosqichdan nechta yozuv o‘tgani va qaysi etik cheklov qayerda ishlagani.")}</div>
    <div class="grid g2"><div class="card"><h3>${t("REI hisoblash algoritmi (jonli)")}</h3><p class="sub">${esc(d.period.name)}</p>${Dg.flow(s, d.min_n)}</div>
    <div>${C ? `<div class="card"><h3>${t("Etik cheklovlar T1–T8: amaldagi dalillar")}</h3><p class="sub">${t("Har bir cheklov platformaning qaysi qismida va qanday bajarilayotgani")}</p>
      <div class="cmp">${C.map(x => { const k = ST.meta.constraints.find(z => z.code === x.code) || {}; return `<div class="cmp-i ${x.ok ? "ok" : "bad"}"><div class="row"><b>${x.code}</b> ${esc(k.name || "")}<span class="spacer"></span><span class="lvl ${x.ok ? "yuqori" : "past"}">${x.ok ? "✓ " + t("bajarilmoqda") : "✕ " + t("tekshirish kerak")}</span></div>
        <div class="muted" style="margin-top:4px">${esc(k.impl || "")}</div><div style="margin-top:4px">${ev(x)}${links[x.code] ? ` · <a href="${links[x.code]}">${t("ko‘rish →")}</a>` : ""}</div></div>`; }).join("")}</div></div>` : ""}
      <div class="card ${C ? "mt" : ""}"><h3>${t("Bosqichlar bo‘yicha xulosa")}</h3><div class="explain"><ul>
        <li>${t("Yuklangan: {0} talaba, {1} ta indikator qiymati.", s.loaded, s.values)}</li>
        <li>${t("Rozilik filtri (T2): {0} talaba o‘tdi, {1} talaba chiqarildi.", s.consent_yes, s.consent_no)}</li>
        <li>${t("REI hisoblandi: {0} talaba; ma’lumoti yetarli bo‘lmagani (3 tamoyildan kam): {1}.", s.rei_computed, s.incomplete)}</li>
        <li>${t("Agregatsiya: {0} guruh, shundan {1} tasi ko‘rsatildi, {2} tasi yashirildi (T4).", s.groups, s.groups_shown, s.groups_hidden)}</li>
        <li>${t("Inson nazorati (T6): {0} signal, {1} tasi ochiq, {2} tasi yozma qaror bilan yopilgan.", s.signals_total, s.signals_open, s.signals_closed)}</li></ul></div></div></div></div>`;
  };
  periodPicker(run); await run();
};

const cohenTxt = d => { const a = Math.abs(d); return a >= .8 ? t("katta") : a >= .5 ? t("o‘rta") : a >= .2 ? t("kichik") : t("ahamiyatsiz"); };

PAGES.tajriba = async c => {
  const d = await api("/api/leader/experiment");
  if (!d.ready) { c.innerHTML = synth() + `<div class="card"><h3>${t("Tajriba-sinov")}</h3><p class="sub">${esc(d.message || t("Tajriba va nazorat guruhlarida yetarli ma’lumot yo‘q (har birida n ≥ {0}).", ST.meta.min_group_n))}</p><p class="muted">${t("Administrator «Guruhlar» bo‘limida guruhlarni tajriba/nazorat deb belgilaydi va boshlang‘ich hamda yakuniy davrlar ma’lumotini import qiladi.")}</p></div>`; return; }
  const [T, N] = d.rows, pc = d.post_compare, pe = d.pre_equivalence, gc = d.gain_compare;
  const title = r => r.cohort === "tajriba" ? t("Tajriba guruhi") : t("Nazorat guruhi");
  const concl = [];
  concl.push(pe.p >= .05 ? t("Tajriba boshida guruhlar statistik jihatdan teng (p {0}) – taqqoslash to‘g‘ri.", fpe(pe.p)) : t("Guruhlar boshidanoq farq qiladi (p {0}) – natijani talqin qilishda hisobga oling.", fpe(pe.p)));
  concl.push(t("Tajriba guruhida REI {0} ga, nazorat guruhida {1} ga o‘zgardi.", (T.diff >= 0 ? "+" : "") + fx(T.diff, 3), (N.diff >= 0 ? "+" : "") + fx(N.diff, 3)));
  concl.push(pc.p < .05 ? t("Yakuniy farq statistik ahamiyatli (p {0}), ta’sir kuchi {1} (d = {2}). Platformaga asoslangan tadbirlar samarali deb baholanadi.", fpe(pc.p), cohenTxt(pc.d), fx(pc.d)) : t("Yakuniy farq statistik ahamiyatli emas (p {0}); samaradorlik tasdiqlanmadi.", fpe(pc.p)));
  c.innerHTML = synth() + `<div class="card"><h3>${t("Tajriba va nazorat guruhlarida REI natijalari")}</h3><p class="sub">${t("Dissertatsiya 3.12-jadvali shakli")} · ${esc(d.pre_period)} → ${esc(d.post_period)}</p>
    <div class="tbl-wrap"><table class="t"><tr><th>${t("Guruh")}</th><th class="num">n</th><th class="num">${t("REI (tajriba boshida)")}</th><th class="num">${t("REI (tajriba oxirida)")}</th><th class="num">${t("Farq")}</th><th class="num">${t("t-mezon (juftlangan)")}</th><th class="num">p</th></tr>
    ${d.rows.map(r => `<tr><td><b>${esc(title(r))}</b></td><td class="num">${r.n}</td><td class="num">${fx(r.pre, 3)} ± ${fx(r.pre_sd, 3)}</td><td class="num">${fx(r.post, 3)} ± ${fx(r.post_sd, 3)}</td><td class="num"><b>${r.diff >= 0 ? "+" : ""}${fx(r.diff, 3)}</b></td><td class="num">${fx(r.paired?.t)}</td><td class="num">${fp(r.paired?.p)}</td></tr>`).join("")}</table></div>
    <div class="grid g3 mt">
      <div class="${pe.p >= .05 ? "okbox" : "warnbox"}"><b>${t("Boshlang‘ich tenglik")}</b><br>${t("Uelch")} t = ${fx(pe.t)}, df = ${fx(pe.df, 1)}, p ${fpe(pe.p)}</div>
      <div class="${pc.p < .05 ? "okbox" : "note"}"><b>${t("Yakuniy natijalar: tajriba vs nazorat")}</b><br>${t("Uelch")} t = ${fx(pc.t)}, df = ${fx(pc.df, 1)}, p ${fpe(pc.p)}, ${t("Koen")} d = ${fx(pc.d)}</div>
      <div class="note"><b>${t("O‘sishlar farqi")}</b><br>${t("Uelch")} t = ${fx(gc.t)}, p ${fpe(gc.p)}, ${t("Koen")} d = ${fx(gc.d)}</div></div>
    <div class="explain ${pc.p < .05 ? "good" : "warn"} mt"><h4>${t("Xulosa")}</h4><ul>${concl.map(x => `<li>${x}</li>`).join("")}</ul></div></div>
  <div class="grid g2 mt"><div class="card"><h3>${t("REI: boshida va oxirida")}</h3>${Charts.grouped([t("Tajriba boshida"), t("Tajriba oxirida")], [{ name: t("Tajriba guruhi"), color: Charts.PC[0], values: [T.pre, T.post] }, { name: t("Nazorat guruhi"), color: Charts.PC[1], values: [N.pre, N.post] }], { h: 250, w: 520 })}</div>
    <div class="card"><h3>${t("Tamoyillar bo‘yicha o‘sish (oxiri − boshi)")}</h3>${Charts.grouped(ST.meta.principles.map(p => p.code), [{ name: t("Tajriba guruhi"), color: Charts.PC[0], values: T.I_post.map((v, k) => Math.max(0, v - T.I_pre[k])) }, { name: t("Nazorat guruhi"), color: Charts.PC[1], values: N.I_post.map((v, k) => Math.max(0, v - N.I_pre[k])) }], { h: 250, w: 520, max: Math.max(.05, ...T.I_post.map((v, k) => v - T.I_pre[k]), ...N.I_post.map((v, k) => v - N.I_pre[k])) * 1.15 })}</div></div>
  <p class="muted mt">${t("Statistik mezonlar: juftlangan Styudent t-mezoni (guruh ichidagi o‘zgarish), Uelch t-mezoni (guruhlararo farq), Koen d (ta’sir kuchi: 0,2 kichik, 0,5 o‘rta, 0,8 katta). Faqat ikkala davrda ham rozilik bergan va ma’lumoti bor talabalar hisobga olinadi.")}</p>`;
};

PAGES.xolislik = async c => {
  const run = async () => {
    const d = await api("/api/leader/bias?period_id=" + ST.period);
    const nm = x => g => x.dimension_key === "Kurs" ? courseName(g) : g;
    c.innerHTML = synth() + `<div class="note mb"><b>${t("Xolislik auditi (T7).")}</b> ${t("REI qiymatlarining fakultet, kurs va yo‘nalish kesimida tizimli farq qilishi bir omilli dispersion tahlil (ANOVA) bilan tekshiriladi. p < 0,05 va η² ≥ 0,06 (o‘rta ta’sir) bo‘lsa, farq sabablarini inson tekshirishi tavsiya etiladi.")}</div>
    <div class="grid g3">${d.dimensions.map(x => `<div class="card"><div class="row"><h3>${esc(x.dimension)}</h3><span class="spacer"></span>${x.flag ? `<span class="lvl past">⚠ ${t("Tekshirish kerak")}</span>` : `<span class="lvl yuqori">✓ ${t("Me’yorda")}</span>`}</div>
      <p class="sub">${x.anova ? `F(${x.anova.df1}; ${x.anova.df2}) = ${fx(x.anova.F)}, p ${fpe(x.anova.p)}, η² = ${fx(x.anova.eta2, 3)}` : t("Taqqoslash uchun yetarli guruh yo‘q")}${x.hidden_groups ? " · " + t("{0} ta kichik guruh chiqarilgan", x.hidden_groups) : ""}</p>
      ${x.groups.length ? Charts.grouped(x.groups.map(g => nm(x)(g.name)), [{ name: "REI", color: Charts.PC[0], values: x.groups.map(g => g.REI) }], { h: 220, w: 380 }) : ""}
      <table class="t">${x.groups.map(g => `<tr><td>${esc(nm(x)(g.name))}</td><td class="num">n = ${g.n}</td><td class="num"><b>${fx(g.REI)}</b> ± ${fx(g.sd)}</td></tr>`).join("")}</table>
      <div class="explain ${x.flag ? "warn" : "good"} mt">${esc(x.note)}</div></div>`).join("")}</div>
    <div class="card mt"><h3>${t("Ma’lumot qamrovi va rozilik ulushi")}</h3><p class="sub">${t("Rozilik va LMS ma’lumotlari ulushidagi katta farqlar tanlanma siljishiga olib kelishi mumkin")}</p>
      ${Charts.grouped(d.coverage.filter(x => !x.hidden).map(x => x.name), [{ name: t("Rozilik ulushi"), color: Charts.PC[0], values: d.coverage.filter(x => !x.hidden).map(x => x.consent_rate) }, { name: t("LMS ma’lumoti bor"), color: Charts.PC[2], values: d.coverage.filter(x => !x.hidden).map(x => x.lms_coverage) }], { h: 220, w: 560, pct: true })}
      <div class="tbl-wrap"><table class="t mt"><tr><th>${t("Fakultet")}</th><th class="num">${t("Talabalar")}</th><th class="num">${t("Rozilik ulushi")}</th><th class="num">${t("LMS qamrovi")}</th></tr>${d.coverage.map(x => x.hidden ? `<tr class="hid"><td>${esc(x.name)}</td><td colspan="3">n &lt; min</td></tr>` : `<tr><td>${esc(x.name)}</td><td class="num">${x.n}</td><td class="num">${pct(x.consent_rate)}</td><td class="num">${pct(x.lms_coverage)}</td></tr>`).join("")}</table></div></div>`;
  };
  periodPicker(run); await run();
};

PAGES.sifat = async c => {
  const run = async () => {
    const d = await api("/api/leader/quality?period_id=" + ST.period);
    const sus = d.sus;
    const susL = sus.mean == null ? "" : sus.mean >= 80.3 ? t("A’lo (A)") : sus.mean >= 68 ? t("Yaxshi (o‘rtachadan yuqori)") : sus.mean >= 51 ? t("Qoniqarli") : t("Past");
    const aTxt = a => a == null ? "—" : a >= .8 ? t("yaxshi") : a >= .7 ? t("qabul qilinadi") : a >= .6 ? t("shubhali (bandlarni ko‘rib chiqing)") : t("past");
    c.innerHTML = synth() + `<div class="grid g2"><div class="card"><h3>${t("So‘rovnoma shkalalarining ishonchliligi")}</h3><p class="sub">${t("Kronbax alfasi, har bir tamoyil bo‘yicha 3 ta band (II bob 2.3)")}</p>
      <div class="tbl-wrap"><table class="t"><tr><th>${t("Tamoyil")}</th><th class="num">n</th><th class="num">α</th><th>${t("Baho")}</th></tr>${d.reliability.map(r => `<tr><td><span class="dot" style="background:${Charts.PC[r.k - 1]}"></span>${esc(pshort(r.k))}</td><td class="num">${r.n}</td><td class="num"><b>${fx(r.alpha, 3)}</b></td><td>${aTxt(r.alpha)}</td></tr>`).join("")}</table></div>
      <p class="muted">${t("Mezon: α ≥ 0,70 – qabul qilinadigan ichki muvofiqlik. Bandlar soni kam (3) bo‘lganda α pastroq chiqishi tabiiy.")}</p></div>
      <div class="card"><h3>${t("Foydalanish qulayligi (SUS)")}</h3><p class="sub">${t("System Usability Scale, 0–100 (III bob 3.11-jadval)")}</p>
      <div class="hero"><div class="big">${sus.mean == null ? "—" : fx(sus.mean, 1)}</div><div><div><b>${esc(susL)}</b></div><div class="muted">n = ${sus.n}, SD = ${fx(sus.sd, 1)}<br>${t("68 – o‘rtacha chegara, 80,3 dan yuqori – a’lo")}</div></div></div>
      <a class="btn ghost mt" href="#/sus">${t("SUS so‘rovnomasini to‘ldirish")}</a></div></div>`;
  };
  periodPicker(run); await run();
};

PAGES.print = async c => {
  const [d, b, x] = await Promise.all([api("/api/leader/overview?period_id=" + ST.period), api("/api/leader/bias?period_id=" + ST.period), api("/api/leader/experiment")]);
  const s = d.summary;
  const loc = { uz: "uz-UZ", ru: "ru-RU", en: "en-GB" }[LANG];
  c.innerHTML = `<div class="row no-print mb"><button class="btn" id="pp">⎙ ${t("Chop etish / PDF")}</button><a class="btn ghost" href="#/hisobot">${t("Orqaga")}</a></div>${synth()}
  <div class="card"><h2 style="margin:0">${t("Raqamli etika holati bo‘yicha tahliliy hisobot")}</h2><p class="muted">${esc(ST.meta.institution || "")} · ${esc(d.period.name)} · ${t("tuzildi")}: ${new Date().toLocaleString(loc)}</p>
  ${s.hidden ? "" : `<p>${t("Integral indeks")}: <b>REI = ${fx(s.REI)}</b> ${badge(s.level)}; ${t("tahlilga kirgan talabalar")}: <b>${s.n}</b> (${t("rozilik bergan")} ${d.ethics.consented} / ${d.ethics.students}). ${t("Anonimlik chegarasi")} n ≥ ${d.min_n}; ${t("vaznlar")}: ${d.weights.map(w => fx(w)).join("; ")}.</p>
  ${Charts.hbars(s.I, pnames())}${leaderExplain(s, d)}`}</div>
  <div class="card mt"><h3>${t("Guruhlar kesimida")}</h3>${aggTable(d.by_group, t("Guruh"), d.min_n)}</div>
  <div class="card mt"><h3>${t("Fakultetlar kesimida")}</h3>${aggTable(d.by_faculty, t("Fakultet"), d.min_n)}</div>
  <div class="card mt"><h3>${t("Yo‘nalishlar kesimida")}</h3>${aggTable(d.by_direction, t("Yo‘nalish"), d.min_n)}</div>
  ${x.ready ? `<div class="card mt"><h3>${t("Tajriba-sinov")}</h3><table class="t"><tr><th>${t("Guruh")}</th><th class="num">n</th><th class="num">${t("Boshida")}</th><th class="num">${t("Oxirida")}</th><th class="num">${t("Farq")}</th></tr>${x.rows.map(r => `<tr><td>${r.cohort === "tajriba" ? t("Tajriba guruhi") : t("Nazorat guruhi")}</td><td class="num">${r.n}</td><td class="num">${fx(r.pre, 3)}</td><td class="num">${fx(r.post, 3)}</td><td class="num">${fx(r.diff, 3)}</td></tr>`).join("")}</table><p class="muted">${t("Yakuniy REI farqi")}: t = ${fx(x.post_compare.t)}, p ${fpe(x.post_compare.p)}, d = ${fx(x.post_compare.d)}</p></div>` : ""}
  <div class="card mt"><h3>${t("Xolislik auditi (T7)")}</h3><ul>${b.dimensions.map(z => `<li><b>${esc(z.dimension)}:</b> ${z.anova ? `F = ${fx(z.anova.F)}, p ${fpe(z.anova.p)}, η² = ${fx(z.anova.eta2, 3)}. ` : ""}${esc(z.note)}</li>`).join("")}</ul></div>
  <p class="muted">${t("Hisobot faqat anonim agregatlarni o‘z ichiga oladi. Platforma tavsiya beradi, qarorlarni mas’ul xodimlar qabul qiladi (T6).")}</p>`;
  c.insertAdjacentHTML("beforeend", `<div id="ppqr" class="card mt"></div>`);
  $("#pp").onclick = async () => { try { const q = await issueQR("report", ST.period); $("#ppqr").innerHTML = qrBlock(q); setTimeout(() => window.print(), 300); } catch (e) { toast(e.message, "bad"); } };
};
