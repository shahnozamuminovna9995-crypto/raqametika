/* Talaba sahifalari: natija (T5), diagnostika (B va S), tavsiyalar, rozilik (T2) va ma’lumotlar. */
"use strict";

PAGES.natija = async c => {
  const run = async () => {
    const d = await api("/api/student/overview");
    if (d.consent_required) return consentGate(c, run);
    if (!d.periods.length) {
      c.innerHTML = synth() + `<div class="card"><h3>${t("Hali natija yo‘q")}</h3><p class="sub">${t("Diagnostika (bilim testi va o‘zini baholash) topshiring yoki LMS ma’lumotlari import qilinishini kuting.")}</p><a class="btn" href="#/diagnostika">${t("Diagnostikani boshlash")}</a></div>`;
      return;
    }
    const L = d.periods[d.periods.length - 1], P = d.periods.length > 1 ? d.periods[d.periods.length - 2] : null;
    const delta = P && L.REI != null && P.REI != null ? L.REI - P.REI : null;
    const labels = ST.meta.principles.map(p => p.short);
    const missing = L.detail.filter(x => x.raw == null).length;
    c.innerHTML = synth() + `
    <div class="grid g32">
      <div class="card"><div class="hero"><div style="width:230px;flex:none">${Charts.gauge(L.REI)}</div><div style="flex:1;min-width:220px">
        <div class="muted">${t("Raqamli etika indeksi (REI)")} · ${esc(L.period)}${info(t("REI – besh tamoyil bo‘yicha qisman indekslarning vaznli yig‘indisi, (3.3) formula. 0 – eng past, 1 – eng yuqori."))}</div>
        <div class="big">${fx(L.REI)}</div>${badge(L.level)} ${delta != null ? `<span class="muted" style="margin-left:8px">${delta >= 0 ? "▲ +" : "▼ "}${fx(delta)} ${t("oldingi davrga nisbatan")}</span>` : ""}
        <div class="mt">${levelExplain(L.REI, "talaba")}</div>
        <p class="muted" style="margin-top:10px">${t("Guruh")}: <b>${esc(d.group || "—")}</b> · ${t("Psevdonim")}: <code class="k">${esc(d.pseudonym)}</code><br>${t("Ismingiz hisobotlarda ko‘rsatilmaydi (T4).")}</p></div></div></div>
      <div class="card"><h3>${t("Tamoyillar profili")}</h3><p class="sub">${L.group ? t("Sizning natijangiz va guruh o‘rtachasi (n = {0})", L.group.n) : t("Sizning natijangiz")}</p>
        ${Charts.radar(labels, [{ name: t("Mening natijam"), color: Charts.PC[0], values: L.I }].concat(L.group ? [{ name: t("Guruh o‘rtachasi"), color: "var(--ink)", values: L.group.I, fill: 0, dash: true }] : []))}</div>
    </div>
    <div class="grid g2 mt">
      <div class="card"><h3>${t("Tamoyillar bo‘yicha qisman indekslar I<sub>k</sub>")}</h3><p class="sub">${L.group ? t("Qora chiziq – guruh o‘rtachasi") : t("Guruhda n < {0}, guruh o‘rtachasi ko‘rsatilmaydi (T4)", ST.meta.min_group_n)}</p>
        ${Charts.hbars(L.I, pnames(), { compare: L.group && L.group.I, compareLabel: t("Guruh o‘rtachasi") })}
        <div class="explain mt"><h4>${t("Natijangiz nimani anglatadi")}</h4>${principleNotes(L.I, L.group && L.group.I)}<div style="margin-top:6px"><a href="#/tavsiyalar">${t("Shaxsiy tavsiyalarni ko‘rish →")}</a></div></div></div>
      <div class="card"><h3>${t("Davrlar bo‘yicha o‘zgarish")}</h3><p class="sub">${t("REI va tamoyillar dinamikasi")}</p>${Charts.line(d.periods.map(p => shortP(p.period)), [{ name: "REI", color: "var(--ink)", values: d.periods.map(p => p.REI), width: 3 }].concat(ST.meta.principles.map((p, k) => ({ name: p.code, color: Charts.PC[k], values: d.periods.map(x => x.I[k]) }))))}
        ${delta != null ? `<div class="explain ${delta >= .02 ? "good" : delta <= -.02 ? "crit" : ""} mt">${delta >= .02 ? t("Natijangiz oldingi davrga nisbatan yaxshilangan (+{0}).", fx(delta)) : delta <= -.02 ? t("Natijangiz oldingi davrga nisbatan pasaygan ({0}). Tavsiyalarga e’tibor bering.", fx(delta)) : t("Natijangiz oldingi davr bilan deyarli bir xil.")}</div>` : ""}</div>
    </div>
    <div class="card mt"><h3>${t("Natijangiz qanday hisoblandi (shaffoflik, T5)")}</h3><p class="sub">${t("Har bir indikator (3.1) formula bo‘yicha [0; 1] oralig‘iga me’yorlanadi, tamoyil indeksi (3.2) – o‘rtacha, REI (3.3) – vaznli yig‘indi.")} ${t("Vaznlar")}: ${d.weights.map((w, i) => "w" + (i + 1) + " = " + fx(w)).join(", ")}.</p>
      ${missing ? `<div class="note mb">${t("{0} ta indikator bo‘yicha ma’lumot yo‘q – tamoyil indeksi mavjud indikatorlar o‘rtachasi sifatida hisoblandi (m<sub>k</sub> = mavjudlar soni).", missing)}</div>` : ""}
      <div class="tbl-wrap"><table class="t"><tr><th>${t("Tamoyil")}</th><th>${t("Indikator")}</th><th>${t("Manba")}</th><th class="num">${t("Qiymat")}</th><th class="num">${t("Oraliq")}</th><th class="num">x′</th><th>${t("Nima uchun yig‘iladi (T1)")}</th></tr>
      ${L.detail.map(x => `<tr><td><span class="dot" style="background:${Charts.PC[x.k - 1]}"></span>I${x.k}</td><td>${esc(x.title)}${x.reverse ? ` <span class="chip">${t("teskari")}</span>` : ""}</td><td>${esc(ST.meta.sources[x.source] || x.source)}</td><td class="num">${x.raw == null ? "—" : fx(x.raw, x.max > 5 ? 0 : 2)}</td><td class="num">${x.min}–${x.max}</td><td class="num">${fx(x.norm)}</td><td class="muted">${esc(x.purpose)}</td></tr>`).join("")}
      </table></div></div>`;
  };
  await run();
};

function consentGate(c, after) {
  c.innerHTML = synth() + `<div class="card" style="max-width:860px"><h3>${t("Ma’lumotlarni qayta ishlashga rozilik (T2)")}</h3>
    <p class="sub">${t("Natijalaringiz faqat roziligingiz bilan hisoblanadi. Rozilik bermasangiz, ma’lumotlaringiz tahlildan chiqariladi va hech qanday salbiy oqibat bo‘lmaydi.")}</p>
    <div class="note">${esc(ST.meta.consent_text)}</div>
    <h3 class="mt">${t("Qaysi ma’lumotlar va nima uchun yig‘iladi (T1)")}</h3>
    <div class="tbl-wrap"><table class="t"><tr><th>${t("Indikator")}</th><th>${t("Manba")}</th><th>${t("Maqsadi")}</th></tr>${ST.meta.indicators.map(i => `<tr><td>${esc(i.title)}</td><td>${esc(ST.meta.sources[i.source])}</td><td class="muted">${esc(i.purpose)}</td></tr>`).join("")}</table></div>
    <div class="row mt"><button class="btn" id="cy">${t("Roziman")}</button><button class="btn ghost" id="cn">${t("Rozi emasman")}</button><span class="muted">${t("Versiya")} ${esc(ST.meta.consent_version)}</span></div></div>`;
  $("#cy").onclick = async () => { await api("/api/student/consent", { method: "POST", body: { given: true } }); toast(t("Rozilik qayd etildi")); after(); };
  $("#cn").onclick = async () => { await api("/api/student/consent", { method: "POST", body: { given: false } }); toast(t("Qaroringiz qayd etildi. Ma’lumotlaringiz tahlil qilinmaydi.")); };
}

PAGES.diagnostika = async c => {
  const ov = await api("/api/student/overview");
  if (ov.consent_required) return consentGate(c, () => PAGES.diagnostika(c));
  const d = await api("/api/student/instruments");
  const ans = { test: {}, survey: {} };
  let step = 0; // 0..4 – test, 5..9 – so‘rovnoma, 10 – yuborish
  const draw = () => {
    const isTest = step < 5, k = (step % 5) + 1, last = step === 10;
    let body = "";
    if (last) {
      body = `<h3>${t("Javoblarni yuborish")}</h3><p class="sub">${t("Barcha 5 tamoyil bo‘yicha test va so‘rovnoma to‘ldirildi. Natijalar «{0}» davriga yoziladi.", esc(d.period.name))}</p><div class="note">${t("Natijalar faqat sizga va umumlashtirilgan holda (kamida {0} kishilik guruh) o‘qituvchi va rahbariyatga ko‘rinadi. Alohida javoblaringizni hech kim ko‘rmaydi.", ST.meta.min_group_n)}</div>`;
    } else if (isTest) {
      body = `<h3>${t("Bilim testi (B)")} · ${esc(pshort(k))}</h3><p class="sub">${t("Har bir savolga bitta to‘g‘ri javobni tanlang.")}</p>` +
        d.test[k].map((q, i) => `<fieldset class="q"><legend class="qt">${i + 1}. ${esc(q.q)}</legend>${q.o.map((o, j) => `<label><input type="radio" name="t${i}" value="${j}" ${ans.test[k] && ans.test[k][i] === j ? "checked" : ""}> ${esc(o)}</label>`).join("")}</fieldset>`).join("");
    } else {
      body = `<h3>${t("O‘zini o‘zi baholash (S)")} · ${esc(pshort(k))}</h3><p class="sub">${t("Har bir fikrga qanchalik qo‘shilishingizni belgilang.")}</p>` +
        d.survey[k].map((q, i) => `<fieldset class="q"><legend class="qt">${i + 1}. ${esc(q)}</legend><div class="likert">${d.likert.map((l, j) => `<label><input type="radio" name="s${i}" value="${j + 1}" ${ans.survey[k] && ans.survey[k][i] === j + 1 ? "checked" : ""}>${j + 1}<br>${esc(l)}</label>`).join("")}</div></fieldset>`).join("");
    }
    const stepName = last ? t("Yuborish") : (isTest ? t("Test") : t("So‘rovnoma")) + " " + k + "/5";
    c.innerHTML = synth() + `<div class="card" style="max-width:880px"><div class="row" style="margin-bottom:8px"><b>${t("Qadam {0} / 11", step + 1)}</b><span class="muted">· ${stepName}</span></div>
      <div class="steps">${Array.from({ length: 11 }, (_, i) => `<span class="${i <= step ? "on" : ""}"></span>`).join("")}</div>${body}
      <div class="err" id="de" role="alert"></div><div class="row"><button class="btn ghost" id="pv" ${step === 0 ? "disabled" : ""}>${t("Orqaga")}</button><span class="spacer"></span><button class="btn" id="nx">${last ? t("Yuborish") : t("Keyingi")}</button></div></div>`;
    $("#pv").onclick = () => { step--; draw(); };
    $("#nx").onclick = async () => {
      if (last) {
        try { const r = await api("/api/student/diagnostic", { method: "POST", body: { period_id: d.period.id, test: ans.test, survey: ans.survey } }); toast(t("Natijalar saqlandi")); review(r); }
        catch (e) { $("#de").textContent = e.message; } return;
      }
      const n = isTest ? d.test[k].length : d.survey[k].length, arr = [];
      for (let i = 0; i < n; i++) { const x = c.querySelector(`input[name="${isTest ? "t" : "s"}${i}"]:checked`); if (!x) { $("#de").textContent = t("Barcha savollarga javob bering"); return; } arr.push(+x.value); }
      (isTest ? ans.test : ans.survey)[k] = arr; step++; draw(); window.scrollTo(0, 0);
    };
  };
  const review = r => {
    const rows = [1, 2, 3, 4, 5].map(k => `<tr><td><span class="dot" style="background:${Charts.PC[k - 1]}"></span>${esc(pshort(k))}</td><td class="num"><b>${fx(r.test[k], 0)}</b> / 100</td><td>${badge(r.test[k] / 100)}</td><td class="num"><b>${fx(r.survey[k], 2)}</b> / 5</td><td>${badge((r.survey[k] - 1) / 4)}</td></tr>`).join("");
    c.innerHTML = synth() + `<div class="okbox mb">${t("Javoblaringiz saqlandi. Quyida test natijasi va to‘g‘ri javoblar tahlili.")}</div>
      <div class="card"><h3>${t("Diagnostika natijasi")}</h3><p class="sub">${t("B – bilim testi (0–100), S – o‘zini o‘zi baholash (1–5). Daraja me’yorlangan qiymat bo‘yicha (3.1).")}</p>
      <div class="tbl-wrap"><table class="t"><tr><th>${t("Tamoyil")}</th><th class="num">B</th><th>${t("Daraja")}</th><th class="num">S</th><th>${t("Daraja")}</th></tr>${rows}</table></div>
      <div class="row mt"><a class="btn" href="#/natija">${t("Umumiy natijamni ko‘rish (REI)")}</a><a class="btn ghost" href="#/tavsiyalar">${t("Tavsiyalar")}</a></div></div>
      <div class="card mt"><h3>${t("Savollar tahlili")}</h3><p class="sub">${t("Xato javoblar ostida to‘g‘ri javob ko‘rsatilgan – bu o‘rganish uchun.")}</p>
      ${[1, 2, 3, 4, 5].map(k => `<h4 style="margin:16px 0 6px">${esc(pshort(k))}</h4>` + d.test[k].map((q, i) => { const v = r.review[k][i]; return `<div class="q ${v.correct ? "ok" : "bad"}"><div class="qt">${v.correct ? "✓" : "✕"} ${i + 1}. ${esc(q.q)}</div>
        <div class="ans">${t("Sizning javobingiz")}: <b>${esc(q.o[v.answer])}</b>${v.correct ? "" : `<br>${t("To‘g‘ri javob")}: <b>${esc(q.o[v.right])}</b>`}</div></div>`; }).join("")).join("")}</div>`;
    window.scrollTo(0, 0);
  };
  draw();
};

PAGES.tavsiyalar = async c => {
  const d = await api("/api/student/overview");
  if (d.consent_required) return consentGate(c, () => PAGES.tavsiyalar(c));
  c.innerHTML = synth() + `<div class="note mb">${t("Tavsiyalar oxirgi davrdagi qisman indekslaringiz (I<sub>k</sub> &lt; 0,75) asosida, eng past natijadan boshlab tartiblangan. Bu – ta’limiy yordam, baholash yoki jazo emas (T6).")}</div>` +
    (d.recommendations.length ? `<div class="grid g2">${d.recommendations.map((r, i) => `<div class="card"><div class="row"><span class="dot" style="background:${Charts.PC[r.k - 1]}"></span><b>${esc(pshort(r.k))}</b><span class="spacer"></span>${badge(r.level)} <b>${fx(r.value)}</b></div>
      <div class="lvl-desc">${i === 0 ? t("Birinchi navbatdagi yo‘nalish") : t("{0}-navbat", i + 1)} · ${LVD()[r.level]}</div>
      <h3 class="mt">${esc(r.title)}</h3><ul class="tip-list">${r.tips.map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>`).join("")}</div>`
      : d.periods.length ? `<div class="okbox">${t("Barcha tamoyillar bo‘yicha natijangiz yuqori darajada. Shu tarzda davom eting!")}</div>`
        : `<div class="card"><p>${t("Tavsiyalar diagnostikadan keyin paydo bo‘ladi.")}</p><a class="btn" href="#/diagnostika">${t("Diagnostikani boshlash")}</a></div>`);
};

PAGES.rozilik = async c => {
  const d = await api("/api/student/overview");
  const src = s => s === "platforma" ? t("platforma") : s === "import" ? t("import") : s;
  c.innerHTML = synth() + `<div class="grid g2"><div class="card"><h3>${t("Joriy holat")}</h3>
    <p>${d.consent ? `<span class="lvl yuqori">✓ ${t("Rozilik berilgan")}</span>` : `<span class="lvl past">✕ ${t("Rozilik berilmagan")}</span>`}</p>
    <p class="sub">${t("Roziligingizni istalgan vaqtda qaytarib olishingiz mumkin. Shundan so‘ng ma’lumotlaringiz tahlil va hisobotlarga kiritilmaydi.")}</p>
    <div class="row">${d.consent ? `<button class="btn ghost" id="wd">${t("Roziligimni qaytarib olaman")}</button>` : `<button class="btn" id="gv">${t("Rozilik berish")}</button>`}</div>
    <h3 class="mt">${t("Rozilik tarixi")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Sana")}</th><th>${t("Holat")}</th><th>${t("Manba")}</th><th>${t("Versiya")}</th></tr>${d.consent_history.map(h => `<tr><td>${esc(fdate(h.created_at))}</td><td>${h.given ? t("berilgan") : t("qaytarib olingan / yo‘q")}</td><td>${esc(src(h.source))}</td><td>${esc(h.version)}</td></tr>`).join("")}</table></div></div>
    <div class="card"><h3>${t("Mening ma’lumotlarim")}</h3><p class="sub">${t("Platformada saqlanayotgan barcha ma’lumotlaringizni yuklab olishingiz yoki o‘chirishni talab qilishingiz mumkin (“Shaxsga doir ma’lumotlar to‘g‘risida”gi Qonun).")}</p>
    <div class="row"><button class="btn ghost" id="ex">⇩ ${t("Ma’lumotlarimni yuklab olish (JSON)")}</button></div>
    <div class="warnbox mt"><b>${t("Ma’lumotlarimni o‘chirish.")}</b> ${t("Barcha o‘lchov natijalaringiz o‘chiriladi va rozilik qaytarib olinadi. Bu amalni ortga qaytarib bo‘lmaydi.")}<div class="mt"><button class="btn danger small" id="er">${t("Ma’lumotlarimni o‘chirish")}</button></div></div>
    <h3 class="mt">${t("Rozilik matni")}</h3><div class="note">${esc(ST.meta.consent_text)}</div></div></div>`;
  const re = () => PAGES.rozilik(c);
  if ($("#wd")) $("#wd").onclick = () => confirmBox(t("Roziligimni qaytarib olaman"), t("Ma’lumotlaringiz tahlil va hisobotlarga kiritilmaydi. Keyinroq yana rozilik berishingiz mumkin."), t("Tasdiqlash"), async () => { await api("/api/student/consent", { method: "POST", body: { given: false } }); toast(t("Rozilik qaytarib olindi")); re(); }, false);
  if ($("#gv")) $("#gv").onclick = async () => { await api("/api/student/consent", { method: "POST", body: { given: true } }); toast(t("Rozilik qayd etildi")); re(); };
  $("#ex").onclick = () => download("/api/student/export", "mening_malumotlarim.json");
  $("#er").onclick = () => confirmBox(t("Ma’lumotlarni o‘chirishni tasdiqlang"), t("Barcha o‘lchov natijalaringiz o‘chiriladi."), t("O‘chirish"), async () => { await api("/api/student/data", { method: "DELETE" }); toast(t("Ma’lumotlaringiz o‘chirildi")); re(); });
};
