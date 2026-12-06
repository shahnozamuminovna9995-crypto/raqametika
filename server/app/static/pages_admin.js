/* Administrator sahifalari: holat, import (ma’lumot qabul qilish moduli), davrlar, foydalanuvchilar,
   guruhlar, sozlamalar va AHP, API kalitlari, harakatlar jurnali (T8). */
"use strict";

PAGES.admin = async c => {
  const d = await api("/api/admin/summary");
  c.innerHTML = synth() + `<div class="grid g4">${kpi(t("Talabalar (psevdonim)"), d.students)}${kpi(t("Guruhlar / fakultetlar"), d.groups + " / " + d.faculties)}${kpi(t("Indikator qiymatlari"), d.measurements.toLocaleString("ru-RU"), t("{0} ta o‘lchov davri", d.periods))}${kpi(t("Foydalanuvchilar"), d.users, t("{0} ta ochiq signal", d.signals_open))}</div>
  <div class="grid g2 mt"><div class="card"><h3>${t("Ishni boshlash tartibi")}</h3><ol class="tip-list">
    <li>${d.demo ? t("<b>Demo ma’lumotlarni tozalang</b> (pastdagi tugma) – sintetik ma’lumotlar o‘chiriladi.") : t("Demo ma’lumotlar tozalangan.")}</li>
    <li>${t("<a href=\"#/sozlamalar\">Sozlamalar</a>: muassasa nomi, vaznlar (yoki AHP), anonimlik chegarasi.")}</li>
    <li>${t("<a href=\"#/davrlar\">O‘lchov davri</a> yarating (masalan, «1-semestr boshi», turi – boshlang‘ich).")}</li>
    <li>${t("<a href=\"#/import\">Ma’lumot importi</a>: LMS (Moodle/HEMIS) eksporti yoki shablon CSV/XLSX.")}</li>
    <li>${t("<a href=\"#/foydalanuvchilar\">Foydalanuvchilar</a>: o‘qituvchilarni guruhlarga biriktiring, talabalar hisobini yarating.")}</li>
    <li>${t("<a href=\"#/guruhlar-a\">Guruhlar</a>: tajriba-sinov uchun tajriba/nazorat guruhlarini belgilang.")}</li></ol></div>
    <div class="card"><h3>${t("Demo ma’lumotlar")}</h3><p class="sub">${t("Sintetik ma’lumotlar faqat namoyish uchun. Tozalashda barcha talabalar, o‘lchovlar va admin bo‘lmagan foydalanuvchilar o‘chiriladi.")}</p>
    <div class="row">${d.demo ? `<button class="btn danger" id="dc">${t("Demo ma’lumotlarni tozalash")}</button>` : `<button class="btn ghost" id="dl">${t("Demo ma’lumotlarni yuklash")}</button>`}</div>
    <h3 class="mt">${t("Oxirgi importlar")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Fayl")}</th><th class="num">${t("Qatorlar")}</th><th class="num">${t("Xato")}</th><th>${t("Sana")}</th></tr>${d.imports.map(i => `<tr><td>${esc(i.filename)}</td><td class="num">${i.rows_ok}</td><td class="num">${i.rows_err}</td><td>${esc(fdate(i.created_at))}</td></tr>`).join("") || `<tr><td colspan="4" class="muted">${t("Hali import qilinmagan")}</td></tr>`}</table></div></div></div>`;
  if ($("#dc")) $("#dc").onclick = () => confirmBox(t("Demo ma’lumotlarni tozalash"), t("Barcha talabalar, o‘lchovlar, guruhlar va admin bo‘lmagan foydalanuvchilar o‘chiriladi. Davom etasizmi?"), t("Tozalash"), async () => { await api("/api/admin/demo/clear", { method: "POST" }); ST.meta = await api("/api/meta"); toast(t("Tozalandi")); route(); });
  if ($("#dl")) $("#dl").onclick = async () => { try { await api("/api/admin/demo/load", { method: "POST" }); ST.meta = await api("/api/meta"); toast(t("Demo ma’lumotlar yuklandi")); route(); } catch (e) { toast(e.message, "bad"); } };
};

PAGES.import = async c => {
  const periods = await api("/api/admin/periods");
  c.innerHTML = `<div class="card"><h3>${t("1. Faylni tanlang")}</h3><p class="sub">${t("CSV (vergul, nuqta-vergul yoki tab bilan) yoki Excel (XLSX). Moodle baholar jurnali, HEMIS yoki antiplagiat tizimi eksporti bo‘lishi mumkin – ustunlar keyingi qadamda moslashtiriladi. Ism-familiya kabi ortiqcha ustunlar bazaga yozilmaydi (T3), talaba raqami psevdonimga aylantiriladi (T4).")}</p>
    <div class="row"><input type="file" id="f" accept=".csv,.xlsx,.txt" aria-label="${t("Fayl")}"><button class="btn" id="up">${t("Yuklash va ko‘rib chiqish")}</button><span class="spacer"></span><button class="btn ghost small" id="tpl">⇩ ${t("Shablon CSV")}</button></div>
    ${periods.length ? "" : `<div class="warnbox mt">${t("Avval <a href=\"#/davrlar\">o‘lchov davri</a> yarating.")}</div>`}</div><div id="step2"></div>`;
  $("#tpl").onclick = () => download("/api/admin/import/template", "RaqamEtika_shablon.csv");
  $("#up").onclick = async () => {
    const f = $("#f").files[0]; if (!f) return toast(t("Fayl tanlang"), "bad");
    const fd = new FormData(); fd.append("file", f);
    let p; try { p = await api("/api/admin/import/preview", { method: "POST", body: fd }); } catch (e) { return toast(e.message, "bad"); }
    const opt = sel => `<option value="">— ${t("tanlanmagan")} —</option>` + p.headers.map(h => `<option ${h === sel ? "selected" : ""}>${esc(h)}</option>`).join("");
    const label = k => ({ id: t("Talaba ID (majburiy)"), guruh: t("Guruh"), fakultet: t("Fakultet"), kurs: t("Kurs"), yonalish: t("Yo‘nalish"), rozilik: t("Rozilik (1/0)") }[k] || (ST.meta.indicators.find(i => i.code === k) || {}).title || k);
    $("#step2").innerHTML = `<div class="card mt"><h3>${t("2. Ustunlarni moslashtirish")}</h3><p class="sub">${t("«{0}»: {1} qator. Avtomatik aniqlangan moslikni tekshirib chiqing.", esc(p.filename), p.rows)}</p>
      <div class="field" style="max-width:420px"><label for="pp">${t("O‘lchov davri")}</label><select id="pp">${periods.map(x => `<option value="${x.id}">${esc(x.name)}</option>`).join("")}</select></div>
      <div class="mapgrid">${p.fields.map(k => `<div class="field"><label>${esc(label(k))} <code class="k">${esc(k)}</code></label><select data-m="${k}">${opt(p.mapping[k])}</select></div>`).join("")}</div>
      <h3 style="margin-top:22px">${t("Fayl ko‘rinishi (birinchi 5 qator)")}</h3><div class="tbl-wrap"><table class="t"><tr>${p.headers.map(h => `<th>${esc(h)}</th>`).join("")}</tr>${p.preview.map(r => `<tr>${r.map(x => `<td>${esc(x)}</td>`).join("")}</tr>`).join("")}</table></div>
      <div class="row mt"><button class="btn ghost" id="dry">${t("Tekshirish (yozmasdan)")}</button><button class="btn" id="go">${t("Import qilish")}</button></div><div id="res" class="mt"></div></div>`;
    const body = dry => { const m = {}; c.querySelectorAll("[data-m]").forEach(s => m[s.dataset.m] = s.value || null); return { token: p.token, period_id: +$("#pp").value, mapping: m, dry_run: dry }; };
    const show = (r, dry) => {
      $("#res").innerHTML = `<div class="${r.rows_err ? "warnbox" : "okbox"}">${dry ? `<b>${t("Tekshiruv natijasi (bazaga yozilmadi).")}</b><br>` : ""}${t("Qatorlar: {0}; muvaffaqiyatli: <b>{1}</b>; xato: <b>{2}</b>; qiymatlar: {3}", r.rows_total, r.rows_ok, r.rows_err, r.values)}${r.signals_created != null ? "; " + t("yangi signallar: {0}", r.signals_created) : ""}.
      ${r.ignored_columns && r.ignored_columns.length ? `<br>${t("E’tiborsiz qoldirilgan ustunlar (bazaga yozilmaydi, T3):")} ${r.ignored_columns.map(x => `<span class="chip">${esc(x)}</span>`).join("")}` : ""}
      ${r.errors.length ? `<ul class="tip-list">${r.errors.slice(0, 20).map(e => `<li>${t("{0}-qator", e.row)}: ${esc(e.error)}</li>`).join("")}</ul>` : ""}</div>`;
    };
    $("#dry").onclick = async () => { try { show(await api("/api/admin/import/commit", { method: "POST", body: body(true) }), true); } catch (e) { toast(e.message, "bad"); } };
    $("#go").onclick = async () => { try { show(await api("/api/admin/import/commit", { method: "POST", body: body(false) }), false); ST.meta = await api("/api/meta"); toast(t("Import yakunlandi")); } catch (e) { toast(e.message, "bad"); } };
  };
};

PAGES.davrlar = async c => {
  const ps = await api("/api/admin/periods");
  const K = { boshlangich: t("Boshlang‘ich"), oraliq: t("Oraliq davr"), yakuniy: t("Yakuniy") };
  c.innerHTML = `<div class="grid g23"><div class="card"><h3>${t("Yangi o‘lchov davri")}</h3><p class="sub">${t("Tajriba-sinov uchun bitta «boshlang‘ich» va bitta «yakuniy» davr kerak.")}</p>
    <div class="field"><label for="pn">${t("Nomi")}</label><input id="pn" placeholder="2026-27, 2-semestr"></div>
    <div class="field"><label for="pk">${t("Turi")}</label><select id="pk">${Object.entries(K).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select></div>
    <div class="field"><label for="pd">${t("Boshlanish sanasi (saqlash muddati uchun)")}</label><input id="pd" type="date"></div><div class="err" id="pe"></div><button class="btn" id="pa">${t("Qo‘shish")}</button></div>
    <div class="card"><h3>${t("Davrlar")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Nomi")}</th><th>${t("Turi")}</th><th>${t("Sana")}</th><th class="num">${t("Talabalar")}</th><th></th></tr>${ps.map(p => `<tr><td><b>${esc(p.name)}</b></td><td>${K[p.kind]}</td><td>${esc(p.start_date || "")}</td><td class="num">${p.students}</td><td><button class="btn ghost small" data-d="${p.id}">${t("O‘chirish")}</button></td></tr>`).join("")}</table></div></div></div>`;
  $("#pa").onclick = async () => { try { await api("/api/admin/periods", { method: "POST", body: { name: $("#pn").value, kind: $("#pk").value, start_date: $("#pd").value || null } }); ST.meta = await api("/api/meta"); toast(t("Davr qo‘shildi")); PAGES.davrlar(c); } catch (e) { $("#pe").textContent = e.message; } };
  c.querySelectorAll("[data-d]").forEach(b => b.onclick = () => confirmBox(t("Davrni o‘chirish"), t("Davrga tegishli barcha o‘lchovlar va signallar ham o‘chiriladi."), t("O‘chirish"), async () => { await api("/api/admin/periods/" + b.dataset.d, { method: "DELETE" }); ST.meta = await api("/api/meta"); PAGES.davrlar(c); }));
};

PAGES.foydalanuvchilar = async c => {
  const [us, gr, ri] = await Promise.all([api("/api/admin/users"), api("/api/admin/groups"), api("/api/auth/register-info")]);
  const R = ROLE();
  const pend = us.filter(u => !u.active && u.self_reg);
  c.innerHTML = `<div class="card"><div class="row"><div><h3 style="margin:0">${t("Ro‘yxatdan o‘tish")}</h3><div class="sub">${ri.open ? t("Ochiq: talaba va o‘qituvchilar o‘zi ro‘yxatdan o‘tadi, hisob administrator tasdig‘idan keyin faollashadi.") : t("Yopiq: yangi hisoblarni faqat administrator yaratadi.")}</div></div><span class="spacer"></span>
    <button class="btn ${ri.open ? "ghost" : ""} small" id="rgt">${ri.open ? t("Yopish") : t("Ochish")}</button></div>
    ${pend.length ? `<div class="tbl-wrap mt"><table class="t"><tr><th>${t("Login")}</th><th>${t("Rol")}</th><th>${t("F.I.Sh.")}</th><th>${t("Bog‘lanish")}</th><th>${t("Izoh")}</th><th></th></tr>
    ${pend.map(u => `<tr><td><b>${esc(u.login)}</b></td><td>${R[u.role]}</td><td>${esc(u.full_name || "")}</td><td class="muted">${esc(u.pseudonym || "")}</td><td class="muted">${esc(u.reg_note || "")}</td>
    <td><div class="row" style="flex-wrap:nowrap"><button class="btn small" data-ok="${u.id}">${t("Tasdiqlash")}</button><button class="btn ghost small" data-no="${u.id}">${t("Rad etish")}</button></div></td></tr>`).join("")}</table></div>`
    : `<p class="muted mt">${t("Tasdiq kutayotgan arizalar yo‘q.")}</p>`}</div>
  <div class="grid g23 mt"><div class="card"><h3>${t("Yangi foydalanuvchi")}</h3>
    <div class="field"><label for="ur">${t("Rol")}</label><select id="ur">${Object.entries(R).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select></div>
    <div class="field"><label for="ul">${t("Login")}</label><input id="ul"></div><div class="field"><label for="un">${t("F.I.Sh.")}</label><input id="un"></div>
    <div class="field"><label for="up">${t("Boshlang‘ich parol (kamida 8 belgi, harf va raqam)")}</label><input id="up"></div>
    <div id="ux"></div><div class="err" id="ue"></div><button class="btn" id="ua">${t("Yaratish")}</button></div>
    <div class="card"><h3>${t("Foydalanuvchilar")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Login")}</th><th>${t("Rol")}</th><th>${t("F.I.Sh.")}</th><th>${t("Bog‘lanish")}</th><th>${t("Holat")}</th><th></th></tr>
    ${us.map(u => `<tr><td><b>${esc(u.login)}</b></td><td>${R[u.role]}</td><td>${esc(u.full_name || "")}</td><td class="muted">${esc(u.pseudonym || u.groups || "")}</td><td>${u.active ? t("faol") : u.self_reg ? `<span style="color:var(--warn-ink)">${t("tasdiq kutilmoqda")}</span>` : t("bloklangan")}</td>
      <td><div class="row" style="flex-wrap:nowrap"><button class="btn ghost small" data-t="${u.id}" data-a="${u.active ? 0 : 1}">${u.active ? t("Bloklash") : t("Faollashtirish")}</button><button class="btn ghost small" data-p="${u.id}">${t("Parol")}</button>${u.role === "oqituvchi" ? `<button class="btn ghost small" data-g="${u.id}">${t("Guruhlar")}</button>` : ""}</div></td></tr>`).join("")}</table></div></div></div>`;
  const extra = () => {
    const r = $("#ur").value;
    $("#ux").innerHTML = r === "talaba" ? `<div class="field"><label for="usn">${t("Talaba raqami (ID) – psevdonimga aylantiriladi, saqlanmaydi")}</label><input id="usn"></div><div class="field"><label for="ug">${t("Guruh")}</label><select id="ug"><option value="">—</option>${gr.groups.map(g => `<option>${esc(g.name)}</option>`).join("")}</select></div>`
      : r === "oqituvchi" ? `<div class="field"><label for="ugs">${t("Biriktiriladigan guruhlar")}</label><select id="ugs" multiple size="6">${gr.groups.map(g => `<option value="${g.id}">${esc(g.name)}</option>`).join("")}</select></div>` : "";
  };
  $("#ur").onchange = extra; extra();
  $("#ua").onclick = async () => {
    const b = { role: $("#ur").value, login: $("#ul").value.trim(), full_name: $("#un").value, password: $("#up").value };
    if ($("#usn")) { b.student_number = $("#usn").value.trim(); b.group = $("#ug").value || null; }
    if ($("#ugs")) b.group_ids = [...$("#ugs").selectedOptions].map(o => +o.value);
    try { await api("/api/admin/users", { method: "POST", body: b }); toast(t("Foydalanuvchi yaratildi")); PAGES.foydalanuvchilar(c); } catch (e) { $("#ue").textContent = e.message; }
  };
  $("#rgt").onclick = async () => { try { await api("/api/admin/registration", { method: "POST", body: { open: !ri.open } }); toast(t("Saqlandi")); PAGES.foydalanuvchilar(c); } catch (e) { toast(e.message, "bad"); } };
  c.querySelectorAll("[data-ok]").forEach(b => b.onclick = async () => { try { await api("/api/admin/users/" + b.dataset.ok, { method: "PATCH", body: { active: true } }); toast(t("Hisob tasdiqlandi")); PAGES.foydalanuvchilar(c); } catch (e) { toast(e.message, "bad"); } });
  c.querySelectorAll("[data-no]").forEach(b => b.onclick = () => confirmBox(t("Arizani rad etish"), t("Ariza o‘chiriladi. Bu amalni qaytarib bo‘lmaydi."), t("Rad etish"), async () => { await api("/api/admin/users/" + b.dataset.no, { method: "DELETE" }); toast(t("Ariza rad etildi")); PAGES.foydalanuvchilar(c); }));
  c.querySelectorAll("[data-t]").forEach(b => b.onclick = async () => { try { await api("/api/admin/users/" + b.dataset.t, { method: "PATCH", body: { active: b.dataset.a === "1" } }); PAGES.foydalanuvchilar(c); } catch (e) { toast(e.message, "bad"); } });
  c.querySelectorAll("[data-p]").forEach(b => b.onclick = () => modal(`<h3>${t("Parolni tiklash")}</h3><div class="field"><label for="np">${t("Yangi parol")}</label><input id="np"></div><div class="err" id="ne"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="ok">${t("Saqlash")}</button></div>`, bg => {
    bg.querySelector("#ok").onclick = async () => { try { await api("/api/admin/users/" + b.dataset.p, { method: "PATCH", body: { password: bg.querySelector("#np").value } }); bg.remove(); toast(t("Parol yangilandi")); } catch (e) { bg.querySelector("#ne").textContent = e.message; } };
  }));
  c.querySelectorAll("[data-g]").forEach(b => b.onclick = () => modal(`<h3>${t("O‘qituvchi guruhlari")}</h3><select id="gs" multiple size="10" style="width:100%">${gr.groups.map(g => `<option value="${g.id}">${esc(g.name)} – ${esc(g.fname || "")}</option>`).join("")}</select><div class="row mt"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="ok">${t("Saqlash")}</button></div>`, bg => {
    bg.querySelector("#ok").onclick = async () => { await api("/api/admin/users/" + b.dataset.g, { method: "PATCH", body: { group_ids: [...bg.querySelector("#gs").selectedOptions].map(o => +o.value) } }); bg.remove(); toast(t("Saqlandi")); PAGES.foydalanuvchilar(c); };
  }));
};

PAGES["guruhlar-a"] = async c => {
  const d = await api("/api/admin/groups");
  c.innerHTML = `<div class="card"><h3>${t("Guruhlar")}</h3><p class="sub">${t("Tajriba-sinov uchun guruh turini belgilang. «Rozilik» – rozilik bergan talabalar soni; {0} dan kam bo‘lsa guruh natijalari ko‘rsatilmaydi.", ST.meta.min_group_n)}</p>
  <div class="tbl-wrap"><table class="t"><tr><th>${t("Guruh")}</th><th>${t("Fakultet")}</th><th>${t("Yo‘nalish")}</th><th class="num">${t("Kurs")}</th><th class="num">${t("Talabalar")}</th><th class="num">${t("Rozilik")}</th><th>${t("Tajriba-sinov")}</th></tr>
  ${d.groups.map(g => `<tr><td><b>${esc(g.name)}</b></td><td>${esc(g.fname || "")}</td><td>${esc(g.direction || "")}</td><td class="num">${g.course ?? ""}</td><td class="num">${g.n}</td><td class="num" style="${g.consented < ST.meta.min_group_n ? "color:var(--crit-ink)" : ""}">${g.consented}</td>
  <td><select data-g="${g.id}" aria-label="${t("Tajriba-sinov")}"><option value="" ${!g.cohort ? "selected" : ""}>—</option><option value="tajriba" ${g.cohort === "tajriba" ? "selected" : ""}>${t("Tajriba")}</option><option value="nazorat" ${g.cohort === "nazorat" ? "selected" : ""}>${t("Nazorat")}</option></select></td></tr>`).join("")}</table></div></div>`;
  c.querySelectorAll("[data-g]").forEach(s => s.onchange = async () => { await api("/api/admin/groups/" + s.dataset.g, { method: "PATCH", body: { cohort: s.value } }); toast(t("Saqlandi")); });
};

PAGES.sozlamalar = async c => {
  const s = await api("/api/admin/settings");
  c.innerHTML = `<div class="grid g2"><div class="card"><h3>${t("Asosiy sozlamalar")}</h3>
    <div class="field"><label for="si">${t("Muassasa nomi")}</label><input id="si" value="${esc(s.institution || "")}"></div>
    <div class="field"><label>${t("Tamoyil vaznlari w<sub>1</sub>…w<sub>5</sub> (Σ = 1)")}</label><div class="row">${s.weights.map((w, i) => `<input style="width:84px" type="number" step="0.01" min="0" max="1" data-w="${i}" value="${w}" aria-label="w${i + 1}">`).join("")}</div><div class="muted" id="ws"></div></div>
    <div class="grid g2"><div class="field"><label for="sn">${t("Anonimlik chegarasi n (T4, ≥ 5)")}</label><input id="sn" type="number" min="5" value="${esc(s.min_group_n)}"></div>
    <div class="field"><label for="st">${t("Signal chegarasi (I<sub>k</sub> &lt;)")}</label><input id="st" type="number" step="0.05" value="${esc(s.signal_threshold)}"></div>
    <div class="field"><label for="sr">${t("Saqlash muddati, kun (T8)")}</label><input id="sr" type="number" value="${esc(s.retention_days)}"></div>
    <div class="field"><label for="sv">${t("Rozilik matni versiyasi")}</label><input id="sv" value="${esc(s.consent_version)}"></div></div>
    <div class="err" id="se"></div><div class="row"><button class="btn" id="ss">${t("Saqlash")}</button><button class="btn ghost" id="sp">${t("Muddati o‘tgan ma’lumotlarni tozalash")}</button></div></div>
    <div class="card"><h3>${t("Vaznlarni AHP usulida aniqlash")}</h3><p class="sub">${t("Iyerarxiyalar tahlili usuli (T. Saati): tamoyillarni juftlab solishtiring. 1 – teng ahamiyatli, 3 – biroz muhimroq, 5 – ancha muhimroq, 7 – juda muhimroq, 9 – mutlaqo muhimroq; teskari holatda 1/3, 1/5…")}</p>
    <div class="tbl-wrap"><table class="t" id="ahp"></table></div><div id="ar" class="mt"></div><div class="row mt"><button class="btn ghost" id="ac">${t("Hisoblash")}</button><button class="btn" id="aa">${t("Vaznlarni qo‘llash")}</button></div></div></div>`;
  const sum = () => { const w = [...c.querySelectorAll("[data-w]")].map(x => +x.value); const tt = w.reduce((a, b) => a + b, 0); $("#ws").innerHTML = `Σ = <b style="color:${Math.abs(tt - 1) < 1e-6 ? "var(--good-ink)" : "var(--crit-ink)"}">${fmtNum(tt, 3)}</b>`; return w; };
  c.querySelectorAll("[data-w]").forEach(x => x.oninput = sum); sum();
  $("#ss").onclick = async () => { try { await api("/api/admin/settings", { method: "PUT", body: { weights: sum(), min_group_n: +$("#sn").value, signal_threshold: +$("#st").value, retention_days: +$("#sr").value, institution: $("#si").value, consent_version: $("#sv").value } }); ST.meta = await api("/api/meta"); toast(t("Saqlandi")); $("#se").textContent = ""; } catch (e) { $("#se").textContent = e.message; } };
  $("#sp").onclick = () => confirmBox(t("Muddati o‘tgan ma’lumotlarni tozalash"), t("Saqlash muddatidan eski davrlar va jurnal yozuvlari o‘chiriladi."), t("Tozalash"), async () => { const r = await api("/api/admin/retention/purge", { method: "POST" }); toast(t("Tozalandi: {0} davr, {1} jurnal yozuvi ({2} gacha)", r.periods_deleted, r.audit_deleted, r.cutoff)); });
  const vals = ["1/9", "1/7", "1/5", "1/3", "1", "3", "5", "7", "9"], ev = v => v.includes("/") ? 1 / +v.split("/")[1] : +v;
  const P = ST.meta.principles;
  $("#ahp").innerHTML = `<tr><th></th>${P.map(p => `<th>${p.code}</th>`).join("")}</tr>` + P.map((p, i) => `<tr><td><b>${p.code}</b> <span class="muted">${esc(p.short)}</span></td>${P.map((q, j) => j > i ? `<td><select data-a="${i}-${j}" aria-label="${p.code}/${q.code}">${vals.map(v => `<option ${v === "1" ? "selected" : ""}>${v}</option>`).join("")}</select></td>` : j === i ? `<td class="num">1</td>` : `<td class="num muted" data-r="${i}-${j}">1</td>`).join("")}</tr>`).join("");
  const matrix = () => { const mm = P.map(() => P.map(() => 1)); c.querySelectorAll("[data-a]").forEach(s => { const [i, j] = s.dataset.a.split("-").map(Number); mm[i][j] = ev(s.value); mm[j][i] = 1 / mm[i][j]; const r = c.querySelector(`[data-r="${j}-${i}"]`); if (r) r.textContent = mm[j][i] >= 1 ? mm[j][i].toFixed(0) : "1/" + Math.round(1 / mm[j][i]); }); return mm; };
  c.querySelectorAll("[data-a]").forEach(s => s.onchange = matrix);
  const ahp = async apply => {
    try {
      const r = await api("/api/admin/ahp", { method: "POST", body: { matrix: matrix(), apply } });
      $("#ar").innerHTML = `${Charts.hbars(r.weights, pnames(), { label: t("AHP vaznlari") })}<div class="${r.consistent ? "okbox" : "warnbox"}">λ<sub>max</sub> = ${fx(r.lambda_max, 3)}, CI = ${fx(r.CI, 3)}, CR = <b>${fx(r.CR, 3)}</b> – ${r.consistent ? t("baholar muvofiq (CR < 0,10)") : t("baholar nomuvofiq, qayta ko‘rib chiqing")}</div>`;
      if (apply) { toast(t("AHP vaznlari qo‘llandi")); ST.meta = await api("/api/meta"); PAGES.sozlamalar(c); }
    } catch (e) { toast(e.message, "bad"); }
  };
  $("#ac").onclick = () => ahp(false); $("#aa").onclick = () => ahp(true);
};

PAGES.apikalit = async c => {
  const ks = await api("/api/admin/apikeys");
  c.innerHTML = `<div class="grid g23"><div class="card"><h3>${t("Yangi API kaliti")}</h3><p class="sub">${t("LMS (Moodle, HEMIS) bilan avtomatik integratsiya uchun. Kalit faqat bir marta ko‘rsatiladi, bazada xesh holida saqlanadi.")}</p>
    <div class="field"><label for="kn">${t("Nomi")}</label><input id="kn" placeholder="Moodle"></div><button class="btn" id="ka">${t("Yaratish")}</button><div id="kr" class="mt"></div></div>
    <div class="card"><h3>${t("Kalitlar")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Nomi")}</th><th>${t("Yaratilgan")}</th><th>${t("Holat")}</th><th></th></tr>${ks.map(k => `<tr><td>${esc(k.name)}</td><td>${esc(fdate(k.created_at))}</td><td>${k.active ? t("faol") : t("bekor qilingan")}</td><td>${k.active ? `<button class="btn ghost small" data-k="${k.id}">${t("Bekor qilish")}</button>` : ""}</td></tr>`).join("")}</table></div>
    <h3 class="mt">${t("Foydalanish namunasi")}</h3><pre class="note" style="white-space:pre-wrap;font-size:12px">POST /api/v1/integratsiya/olchovlar
X-API-Key: re_...
{"period_id": 1, "records": [{"id": "U2024001", "guruh": "AT-24",
  "rozilik": true, "values": {"p1_lms": 1, "p2_lms": 0.9, "p4_qoidabuzarlik": 0}}]}</pre><a href="/docs" target="_blank" rel="noopener">${t("To‘liq API hujjatlari (Swagger) →")}</a></div></div>`;
  $("#ka").onclick = async () => { try { const r = await api("/api/admin/apikeys", { method: "POST", body: { name: $("#kn").value } }); $("#kr").innerHTML = `<div class="okbox"><b>${esc(r.key)}</b><br>${esc(r.note)}</div>`; } catch (e) { toast(e.message, "bad"); } };
  c.querySelectorAll("[data-k]").forEach(b => b.onclick = async () => { await api("/api/admin/apikeys/" + b.dataset.k, { method: "DELETE" }); PAGES.apikalit(c); });
};

PAGES.jurnal = async c => {
  let q = "";
  const run = async () => {
    const rows = await api("/api/admin/audit?limit=300" + (q ? "&q=" + encodeURIComponent(q) : ""));
    $("#jt").innerHTML = `<tr><th>${t("Vaqt (UTC)")}</th><th>${t("Foydalanuvchi")}</th><th>${t("Rol")}</th><th>${t("Harakat")}</th><th>${t("Tafsilot")}</th><th>IP</th></tr>` + rows.map(r => `<tr><td>${esc(r.ts.replace("T", " ").slice(0, 19))}</td><td>${esc(r.login || "—")}</td><td>${esc(r.role ? ROLE()[r.role] : "")}</td><td><code class="k">${esc(r.action)}</code></td><td class="muted">${esc(r.details || "")}</td><td>${esc(r.ip || "")}</td></tr>`).join("");
  };
  c.innerHTML = `<div class="card"><h3>${t("Harakatlar jurnali (T8)")}</h3><p class="sub">${t("Kirish, rozilik, import, eksport va sozlamalar o‘zgarishi kabi barcha muhim harakatlar qayd etiladi.")}</p><div class="row mb"><input id="jq" placeholder="${t("Qidirish: login yoki harakat")}"><button class="btn ghost" id="jb">${t("Qidirish")}</button></div><div class="tbl-wrap"><table class="t" id="jt"></table></div></div>`;
  $("#jb").onclick = () => { q = $("#jq").value; run(); };
  $("#jq").onkeydown = e => { if (e.key === "Enter") { q = $("#jq").value; run(); } };
  await run();
};
