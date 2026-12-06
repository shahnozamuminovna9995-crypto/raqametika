/* So‘rovnomalar (konstruktor, yuborish, natija, SWOT), murojaatlar, talaba kabineti, dars jadvali, test izohlari */
"use strict";
const svParam = k => new URLSearchParams(location.hash.split("?")[1] || "").get(k);
const SVT = () => ({ single: t("Bitta javob"), multi: t("Bir nechta javob"), scale: t("Shkala (1–5)"), yesno: t("Ha / Yo‘q"), text: t("Ochiq javob (matn)") });
const SWT = () => ({ "": "—", ichki: t("Ichki omil (S/W)"), tashqi: t("Tashqi omil (O/T)"), S: t("Kuchli tomon (S)"), W: t("Zaif tomon (W)"), O: t("Imkoniyat (O)"), T: t("Xavf (T)") });
const SVS = () => ({ draft: t("qoralama"), open: t("yuborilgan"), closed: t("yopilgan") });
const svPct = v => v == null ? "—" : fmtNum(v, 1) + "%";
const svLvl = l => `<span class="lvl ${l}">${LVI[l] || "–"} ${(LVN()[l] || "")}</span>`;
const svBars = (opts, counts, pcts) => `<div class="sv-bars">${opts.map((o, i) => `<div class="sv-bar"><span class="sv-bl">${esc(o)}</span><span class="sv-bt"><i style="width:${Math.max(pcts[i] || 0, 0.5)}%"></i></span><span class="sv-bv">${counts[i] || 0} · ${fmtNum(pcts[i] || 0, 1)}%</span></div>`).join("")}</div>`;
const APC = () => ({ oquv: t("O‘quv jarayoni"), dars_jadvali: t("Dars jadvali"), baholash: t("Baholash"), oqituvchi: t("O‘qituvchi bilan bog‘liq"), moliya: t("To‘lov-kontrakt"), yotoqxona: t("Yotoqxona"), texnik: t("Texnik muammo (HEMIS, LMS)"), kamsitish: t("Kamsitish, bosim, odob"), boshqa: t("Boshqa") });
const APS = () => ({ yangi: t("Yangi"), korilmoqda: t("Ko‘rib chiqilmoqda"), hal_qilindi: t("Hal qilindi"), rad_etildi: t("Rad etildi") });
const APSC = { yangi: "orta", korilmoqda: "orta", hal_qilindi: "yuqori", rad_etildi: "past" };
const REACT = ["👍", "❤️", "🙏", "😊", "😐", "👎"];

/* ------------------------------------------------------------ so‘rovnomalar: muharrir */
PAGES.sorovnoma = async c => {
  const id = svParam("s");
  if (id) return svEditor(c, +id, svParam("tab") || "q");
  const [list, ov] = await Promise.all([api("/api/surveys"), ["rahbariyat", "admin"].includes(ST.me.role) ? api("/api/surveys-overview") : null]);
  const meta = await api("/api/surveys/meta");
  const tot = ov ? ov.surveys.reduce((a, s) => a + s.responses, 0) : 0;
  c.innerHTML = `<div class="sub mb">${ST.me.role === "oqituvchi" ? t("Siz o‘z guruhlaringiz talabalariga so‘rovnoma yubora olasiz. Natijalarni rahbariyat va administrator ham ko‘radi.") : t("So‘rovnoma tuzing yoki tayyor savollar ro‘yxatini yuklang, so‘ng uni alohida talaba, o‘qituvchi, guruh, yo‘nalish, kurs, kafedra yoki dekanatga yuboring. Natijalar shu yerda darhol ko‘rinadi.")}</div>
    ${ov ? `<div class="grid g3 mb">${kpi(t("So‘rovnomalar"), ov.surveys.length, t("yuborilgan va yopilgan"))}${kpi(t("Javoblar"), fmtNum(tot, 0), t("barcha so‘rovnomalar bo‘yicha"))}${kpi(t("O‘rtacha indeks"), svPct(ov.surveys.filter(s => s.index != null).length ? ov.surveys.filter(s => s.index != null).reduce((a, s) => a + s.index, 0) / ov.surveys.filter(s => s.index != null).length : null), t("0–100, shkala savollari bo‘yicha"))}</div>` : ""}
    <div class="row mb"><span class="spacer"></span><button class="btn" id="svnew">+ ${t("Yangi so‘rovnoma")}</button></div>
    <div class="card"><div class="tbl-wrap"><table class="t"><tr><th>${t("So‘rovnoma")}</th><th>${t("Muallif")}</th><th>${t("Holat")}</th><th class="num">${t("Savollar")}</th><th class="num">${t("Javoblar")}</th>${ov ? `<th class="num">${t("Qamrov")}</th><th class="num">${t("Indeks")}</th>` : ""}<th></th></tr>
    ${list.map(s => { const o = ov && ov.surveys.find(x => x.id === s.id); return `<tr><td><a href="#/sorovnoma?s=${s.id}"><b>${esc(s.title)}</b></a>${s.anonymous ? ` <span class="chip">${t("anonim")}</span>` : ""}${s.deleted_at ? ` <span class="chip">${t("o‘chirilgan")}</span>` : ""}<div class="muted">${fdate(s.created_at)}</div></td><td>${esc(s.created_by_name || "")}</td>
      <td><span class="lvl ${s.status === "open" ? "yuqori" : s.status === "closed" ? "na" : "orta"}">${SVS()[s.status]}</span></td><td class="num">${s.questions}</td><td class="num">${s.responses}</td>
      ${ov ? `<td class="num">${o && o.rate != null ? svPct(o.rate) : "—"}</td><td class="num">${o ? svPct(o.index) : "—"}</td>` : ""}
      <td><div class="row" style="flex-wrap:nowrap;gap:6px"><a class="btn ghost small" href="#/sorovnoma?s=${s.id}">${t("Ochish")}</a><a class="btn ghost small" href="#/sorovnoma?s=${s.id}&tab=r">${t("Natijalar")}</a></div></td></tr>`; }).join("") || `<tr><td colspan="8" class="muted">${t("Hali so‘rovnoma yo‘q")}</td></tr>`}</table></div></div>`;
  $("#svnew").onclick = () => modal(`<h3>${t("Yangi so‘rovnoma")}</h3>
    <div class="field"><label>${t("Nomi")}</label><input id="sn_t" maxlength="200"></div>
    <div class="field"><label>${t("Izoh (respondentga ko‘rinadi)")}</label><textarea id="sn_d" rows="2" maxlength="2000"></textarea></div>
    <div class="field"><label>${t("Boshlash")}</label><select id="sn_tpl"><option value="">${t("Bo‘sh shakl (savollarni o‘zim qo‘shaman yoki fayldan yuklayman)")}</option>${meta.templates.map(x => `<option value="${x.key}">${t("Shablon")}: ${esc(x.title)} (${x.questions})</option>`).join("")}</select></div>
    <label class="row" style="gap:8px;margin:6px 0"><input type="checkbox" id="sn_a"> ${t("Anonim so‘rovnoma (ism saqlanmaydi, faqat guruh/fakultet kesimi)")}</label>
    <div class="err" id="sn_e"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="sn_ok">${t("Yaratish")}</button></div>`, bg => {
    bg.querySelector("#sn_tpl").onchange = e => { const x = meta.templates.find(y => y.key === e.target.value); if (x && !bg.querySelector("#sn_t").value) { bg.querySelector("#sn_t").value = x.title; bg.querySelector("#sn_d").value = x.description; } };
    bg.querySelector("#sn_ok").onclick = async () => {
      try { const r = await api("/api/surveys", { method: "POST", body: { title: bg.querySelector("#sn_t").value.trim(), description: bg.querySelector("#sn_d").value.trim() || null, anonymous: bg.querySelector("#sn_a").checked, template: bg.querySelector("#sn_tpl").value || null } }); bg.remove(); location.hash = `#/sorovnoma?s=${r.id}`; }
      catch (e) { bg.querySelector("#sn_e").textContent = e.message; }
    };
  });
};

async function svEditor(c, id, tab) {
  const [s, meta] = await Promise.all([api(`/api/surveys/${id}`), api("/api/surveys/meta")]);
  const locked = s.responses > 0;
  c.innerHTML = `<div class="row mb"><a class="btn ghost small" href="#/sorovnoma">← ${t("So‘rovnomalar")}</a><span class="spacer"></span>
      <button class="btn ghost small" id="svcp">${t("Nusxa olish")}</button><button class="btn ghost small" id="svdel">${t("O‘chirish")}</button></div>
    <div class="card"><div class="row"><div><h3 style="margin:0">${esc(s.title)}</h3><div class="muted">${esc(s.description || "")}</div></div><span class="spacer"></span>
      ${s.anonymous ? `<span class="chip">${t("anonim")}</span>` : `<span class="chip">${t("ismli (F.I.Sh., guruh avtomatik)")}</span>`}
      <span class="lvl ${s.status === "open" ? "yuqori" : s.status === "closed" ? "na" : "orta"}">${SVS()[s.status]}</span></div>
      <div class="grid g3 mt">${kpi(t("Savollar"), s.questions)}${kpi(t("Auditoriya"), s.audience, t("tanlangan foydalanuvchilar"))}${kpi(t("Javoblar"), s.responses, s.audience ? svPct(100 * s.responses / s.audience) : "")}</div></div>
    <div class="tabs mt" role="tablist">${[["q", t("Savollar")], ["s", t("Yuborish")], ["r", t("Natijalar")], ["w", "SWOT"]].map(([k, l]) => `<button data-tab="${k}" class="${k === tab ? "on" : ""}">${l}</button>`).join("")}</div>
    <div id="svbody"></div>`;
  c.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { location.hash = `#/sorovnoma?s=${id}&tab=${b.dataset.tab}`; });
  $("#svcp").onclick = async () => { const r = await api(`/api/surveys/${id}/copy`, { method: "POST" }); toast(t("Nusxa yaratildi")); location.hash = `#/sorovnoma?s=${r.id}`; };
  $("#svdel").onclick = () => confirmBox(t("So‘rovnomani o‘chirish"), t("So‘rovnoma yopiladi va ro‘yxatdan olinadi. Natijalar administrator uchun saqlanadi."), t("O‘chirish"), async () => { await api(`/api/surveys/${id}`, { method: "DELETE" }); location.hash = "#/sorovnoma"; });
  const body = $("#svbody");
  if (tab === "q") return svQuestions(body, s, locked);
  if (tab === "s") return svSend(body, s, meta);
  return svResults(body, s, tab === "w");
}

function svQForm(q) {
  q = q || { type: "scale", options: [], required: 1, swot: "", section: "" };
  return `<div class="field"><label>${t("Savol matni")}</label><textarea id="q_t" rows="2" maxlength="1000">${esc(q.text || "")}</textarea></div>
    <div class="grid g2" style="gap:10px"><div class="field"><label>${t("Turi")}</label><select id="q_y">${Object.entries(SVT()).map(([k, v]) => `<option value="${k}" ${q.type === k ? "selected" : ""}>${v}</option>`).join("")}</select></div>
    <div class="field"><label>${t("SWOT tahlilida")}</label><select id="q_w">${Object.entries(SWT()).map(([k, v]) => `<option value="${k}" ${(q.swot || "") === k ? "selected" : ""}>${v}</option>`).join("")}</select></div></div>
    <div class="field" id="q_ow"><label>${t("Variantlar (har biri yangi qatorda)")}</label><textarea id="q_o" rows="4">${esc((q.options || []).join("\n"))}</textarea></div>
    <div class="grid g2" style="gap:10px"><div class="field"><label>${t("Bo‘lim (ixtiyoriy)")}</label><input id="q_s" maxlength="120" value="${esc(q.section || "")}"></div>
    <label class="row" style="gap:8px;margin-top:22px"><input type="checkbox" id="q_r" ${q.required ? "checked" : ""}> ${t("Majburiy savol")}</label></div>`;
}
function svQRead(bg) {
  return { text: bg.querySelector("#q_t").value.trim(), type: bg.querySelector("#q_y").value, swot: bg.querySelector("#q_w").value || null,
    options: bg.querySelector("#q_o").value.split("\n").map(x => x.trim()).filter(Boolean), section: bg.querySelector("#q_s").value.trim() || null, required: bg.querySelector("#q_r").checked };
}
function svQBind(bg) {
  const f = () => { const ty = bg.querySelector("#q_y").value; bg.querySelector("#q_ow").hidden = !["single", "multi", "scale"].includes(ty); };
  bg.querySelector("#q_y").onchange = f; f();
}

function svQuestions(body, s, locked) {
  const items = s.items;
  let sec = null;
  body.innerHTML = `${locked ? `<div class="warnbox mb">${t("Javoblar kelgan, shuning uchun savollarni o‘zgartirib bo‘lmaydi. O‘zgartirish uchun nusxa oling.")}</div>` : `<div class="grid g2">
      <div class="card"><h3>${t("Tayyor savollar ro‘yxatini yuklash")}</h3>
        <p class="sub">${t("Excel/CSV: Savol | Turi | Variantlar (| bilan ajratilgan) | Majburiy | SWOT | Bo‘lim. Word/TXT: «1. Savol [shkala] [ichki]» va variantlar «a) …» ko‘rinishida.")}</p>
        <div class="row" style="gap:8px"><button class="btn ghost small" data-smp="txt">⇩ ${t("Namuna (Word/TXT)")}</button><button class="btn ghost small" data-smp="csv">⇩ ${t("Namuna (Excel/CSV)")}</button></div>
        <div class="field mt"><label for="svf">${t("Fayl")}</label><input type="file" id="svf" accept=".xlsx,.xlsm,.csv,.docx,.txt"></div>
        <label class="row" style="gap:8px;margin:6px 0"><input type="checkbox" id="svrep"> ${t("Mavjud savollarni almashtirish")}</label>
        <div class="err" id="svie"></div><button class="btn" id="svup">${t("Yuklash")}</button></div>
      <div class="card"><h3>${t("Savol qo‘shish")}</h3>${svQForm()}<div class="err" id="q_e"></div><button class="btn" id="q_add">${t("Qo‘shish")}</button></div></div>`}
    <div class="card mt"><h3>${t("Savollar")} (${items.length})</h3>
    ${items.map((q, i) => { const h = q.section && q.section !== sec ? `<div class="sv-sec">${esc(q.section)}</div>` : ""; sec = q.section; return `${h}<div class="sv-q"><div class="row" style="align-items:flex-start"><b>${i + 1}.</b><div style="flex:1"><div>${esc(q.text)}${q.required ? ' <span class="err">*</span>' : ""}</div>
      <div class="muted">${SVT()[q.type]}${q.swot ? " · SWOT: " + SWT()[q.swot] : ""}</div>${q.options.length ? `<div class="mt" style="margin-top:6px">${q.options.map(o => `<span class="chip">${esc(o)}</span>`).join("")}</div>` : ""}</div>
      ${locked ? "" : `<div class="row" style="gap:4px;flex-wrap:nowrap"><button class="btn ghost small" data-up="${i}" ${i ? "" : "disabled"} aria-label="${t("Yuqoriga")}">↑</button><button class="btn ghost small" data-dn="${i}" ${i < items.length - 1 ? "" : "disabled"} aria-label="${t("Pastga")}">↓</button><button class="btn ghost small" data-ed="${q.id}">${t("Tahrirlash")}</button><button class="btn ghost small" data-dq="${q.id}" aria-label="${t("O‘chirish")}">✕</button></div>`}</div></div>`; }).join("") || `<p class="muted">${t("Hali savol yo‘q")}</p>`}</div>`;
  const re = () => svEditor($("#c"), s.id, "q");
  if (locked) return;
  svQBind(body);
  body.querySelectorAll("[data-smp]").forEach(b => b.onclick = () => download(`/api/surveys-sample/${b.dataset.smp}`, `sorovnoma_namuna.${b.dataset.smp}`));
  $("#svup").onclick = async () => {
    const f = $("#svf").files[0]; if (!f) { $("#svie").textContent = t("Faylni tanlang"); return; }
    const fd = new FormData(); fd.append("file", f);
    try { const r = await api(`/api/surveys/${s.id}/import?replace=${$("#svrep").checked}`, { method: "POST", body: fd }); toast(t("{0} ta savol qo‘shildi", r.added) + (r.errors.length ? " · " + t("{0} ta xato", r.errors.length) : "")); re(); }
    catch (e) { $("#svie").textContent = e.message; }
  };
  $("#q_add").onclick = async () => { try { await api(`/api/surveys/${s.id}/questions`, { method: "POST", body: svQRead(body) }); toast(t("Savol qo‘shildi")); re(); } catch (e) { $("#q_e").textContent = e.message; } };
  body.querySelectorAll("[data-dq]").forEach(b => b.onclick = async () => { await api(`/api/surveys/${s.id}/questions/${b.dataset.dq}`, { method: "DELETE" }); re(); });
  const move = async (i, d) => { const ids = items.map(q => q.id); [ids[i], ids[i + d]] = [ids[i + d], ids[i]]; await api(`/api/surveys/${s.id}/order`, { method: "POST", body: { order: ids } }); re(); };
  body.querySelectorAll("[data-up]").forEach(b => b.onclick = () => move(+b.dataset.up, -1));
  body.querySelectorAll("[data-dn]").forEach(b => b.onclick = () => move(+b.dataset.dn, 1));
  body.querySelectorAll("[data-ed]").forEach(b => b.onclick = () => {
    const q = items.find(x => x.id === +b.dataset.ed);
    modal(`<h3>${t("Savolni tahrirlash")}</h3>${svQForm(q)}<div class="err" id="q_e2"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="q_sv">${t("Saqlash")}</button></div>`, bg => {
      svQBind(bg);
      bg.querySelector("#q_sv").onclick = async () => { try { await api(`/api/surveys/${s.id}/questions/${q.id}`, { method: "PUT", body: svQRead(bg) }); bg.remove(); re(); } catch (e) { bg.querySelector("#q_e2").textContent = e.message; } };
    });
  });
}

const svLocalInput = iso => { if (!iso) return ""; const d = new Date(iso); if (isNaN(d)) return ""; const p = n => String(n).padStart(2, "0"); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`; };

function svPicker(id, label, items, sel, render) {
  return `<div class="field sv-pick"><label>${label} <span class="muted" id="${id}_n"></span></label>${items.length > 8 ? `<input class="sv-find" data-for="${id}" placeholder="${t("Qidirish…")}">` : ""}
    <div class="sv-list" id="${id}">${items.map(x => { const [v, txt] = render(x); return `<label class="sv-opt"><input type="checkbox" value="${esc(String(v))}" ${sel.includes(v) ? "checked" : ""}> <span>${txt}</span></label>`; }).join("") || `<span class="muted">${t("Ma’lumot yo‘q")}</span>`}</div></div>`;
}

function svSend(body, s, meta) {
  const tg = s.targets || {};
  const teacher = meta.teacher;
  const roles = [["talaba", t("Talabalar")], ["oqituvchi", t("O‘qituvchilar")], ["rahbariyat", t("Rahbariyat")]];
  body.innerHTML = `<div class="card"><h3>${t("Kimga yuboriladi")}</h3>
    <p class="sub">${teacher ? t("O‘qituvchi faqat o‘z guruhlariga yoki shu guruhlarning alohida talabalariga yubora oladi.") : t("Rol tanlansa – faqat shu roldagilar. Guruh, yo‘nalish, kurs, dekanat, kafedra yoki lavozim tanlansa – ularning birortasiga mos keladiganlar. Alohida foydalanuvchilar har doim qo‘shiladi.")}</p>
    ${teacher ? "" : `<div class="field"><label>${t("Rol")}</label><div class="row">${roles.map(([k, l]) => `<label class="row" style="gap:6px"><input type="checkbox" class="tg_role" value="${k}" ${(tg.roles || []).includes(k) ? "checked" : ""}> ${l}</label>`).join("")}</div></div>`}
    <div class="grid g3" style="gap:12px">
      ${svPicker("tg_g", t("Guruhlar"), meta.groups, tg.groups || [], g => [g.id, `${esc(g.name)} <span class="muted">${esc(g.direction || "")}${g.course ? " · " + g.course + "-kurs" : ""}</span>`])}
      ${teacher ? "" : svPicker("tg_d", t("Yo‘nalishlar"), meta.directions, tg.directions || [], d => [d, esc(d)])}
      ${teacher ? "" : svPicker("tg_c", t("Kurslar"), meta.courses, tg.courses || [], c => [c, c + "-kurs"])}
      ${teacher ? "" : svPicker("tg_f", t("Dekanatlar (fakultetlar)"), meta.faculties, tg.faculties || [], f => [f.id, esc(f.name)])}
      ${teacher ? "" : svPicker("tg_k", t("Kafedralar va bo‘limlar"), meta.kafedras, tg.kafedras || [], k => [k, esc(k)])}
      ${teacher ? "" : svPicker("tg_p", t("Lavozimlar"), meta.positions || [], tg.positions || [], k => [k, esc(k)])}
      ${svPicker("tg_u", t("Alohida foydalanuvchilar"), meta.users, tg.users || [], u => [u.id, `${esc(u.full_name || u.login)} <span class="muted">${ROLE()[u.role]}${u.grp ? " · " + esc(u.grp) : ""}${u.kafedra ? " · " + esc(u.kafedra) : ""}</span>`])}
    </div>
    <div class="grid g3 mt" style="gap:12px"><div class="field"><label>${t("Boshlanish (ixtiyoriy)")}</label><input type="datetime-local" id="tg_o" value="${svLocalInput(s.opens_at)}"></div>
      <div class="field"><label>${t("Tugash (ixtiyoriy)")}</label><input type="datetime-local" id="tg_z" value="${svLocalInput(s.closes_at)}"></div>
      <label class="row" style="gap:8px;margin-top:22px"><input type="checkbox" id="tg_an" ${s.anonymous ? "checked" : ""} ${s.responses ? "disabled" : ""}> ${t("Anonim")}</label></div>
    <div class="err" id="tg_e"></div>
    <div class="row mt"><span class="muted" id="tg_aud">${t("Auditoriya: {0} ta foydalanuvchi", s.audience)}</span><span class="spacer"></span>
      <button class="btn ghost" id="tg_save">${t("Saqlash")}</button>
      ${s.status === "open" ? `<button class="btn danger" id="tg_close">${t("Yopish")}</button>` : `<button class="btn" id="tg_send">${t("Saqlash va yuborish")}</button>`}</div></div>`;
  body.querySelectorAll(".sv-find").forEach(inp => inp.oninput = () => { const q = inp.value.toLowerCase(); body.querySelectorAll(`#${inp.dataset.for} .sv-opt`).forEach(l => { l.hidden = q && !l.textContent.toLowerCase().includes(q); }); });
  const cnt = () => body.querySelectorAll(".sv-list").forEach(l => { const n = l.querySelectorAll("input:checked").length; const e = $("#" + l.id + "_n"); if (e) e.textContent = n ? `(${n})` : ""; });
  body.addEventListener("change", cnt); cnt();
  const vals = id => [...body.querySelectorAll(`#${id} input:checked`)].map(x => x.value);
  const read = () => ({
    targets: { roles: [...body.querySelectorAll(".tg_role:checked")].map(x => x.value), groups: vals("tg_g").map(Number), directions: teacher ? [] : vals("tg_d"), courses: teacher ? [] : vals("tg_c").map(Number),
      faculties: teacher ? [] : vals("tg_f").map(Number), kafedras: teacher ? [] : vals("tg_k"), positions: teacher ? [] : vals("tg_p"), users: vals("tg_u").map(Number) },
    opens_at: $("#tg_o").value || "", closes_at: $("#tg_z").value || "", ...(s.responses ? {} : { anonymous: $("#tg_an").checked }) });
  const save = async extra => { try { const r = await api(`/api/surveys/${s.id}`, { method: "PATCH", body: { ...read(), ...extra } }); toast(extra && extra.status === "open" ? t("So‘rovnoma {0} ta foydalanuvchiga yuborildi", r.audience) : t("Saqlandi")); svEditor($("#c"), s.id, "s"); } catch (e) { $("#tg_e").textContent = e.message; } };
  $("#tg_save").onclick = () => save();
  if ($("#tg_send")) $("#tg_send").onclick = () => save({ status: "open" });
  if ($("#tg_close")) $("#tg_close").onclick = () => save({ status: "closed" });
}

async function svResults(body, s, swotOnly) {
  const by = svParam("by") || "faculty";
  const d = await api(`/api/surveys/${s.id}/results?by=${by}`);
  const a = d.analysis, sw = d.swot;
  const swHtml = `<div class="sv-swot">${[["S", t("Kuchli tomonlar"), "s"], ["W", t("Zaif tomonlar"), "w"], ["O", t("Imkoniyatlar"), "o"], ["T", t("Xavflar"), "t"]].map(([k, l, cl]) => `<div class="sv-sw ${cl}"><h4>${k} · ${l} ${sw.avg[k] != null ? `<span class="muted">(${svPct(sw.avg[k])})</span>` : ""}</h4>
      <ol>${sw.matrix[k].map(x => `<li>${esc(x.text)}${x.score != null ? ` <b>${svPct(x.score)}</b>` : ` <span class="muted">${t("fikr")}</span>`}</li>`).join("") || `<li class="muted">${t("Omil yo‘q")}</li>`}</ol></div>`).join("")}</div>
    <p class="muted">${t("Ichki omillar bahosi ≥ {0}% bo‘lsa – kuchli tomon, aks holda zaif tomon; tashqi omillar – imkoniyat yoki xavf. Ochiq savollar javoblari teg bo‘yicha qo‘shiladi.", sw.threshold)}</p>
    ${sw.strategies.length ? `<h4 class="mt">${t("Strategik yo‘nalishlar")}</h4><div class="tbl-wrap"><table class="t"><tr><th>${t("Strategiya")}</th><th>${t("Mazmuni")}</th><th>${t("Asosiy juftlik")}</th></tr>${sw.strategies.map(x => `<tr><td><b>${x.code}</b></td><td>${esc(t(x.text))}</td><td class="muted">${esc(x.pair.join(" + "))}</td></tr>`).join("")}</table></div>` : ""}`;
  if (swotOnly) {
    body.innerHTML = `<div class="card"><div class="row"><h3 style="margin:0">${t("SWOT tahlil")}</h3><span class="spacer"></span><button class="btn ghost small" id="swpr">⎙ ${t("Chop etish / PDF")}</button><button class="btn ghost small" id="swx">⇩ Excel</button></div>
      <p class="sub">${esc(s.title)} · ${t("javoblar")}: ${a.n}</p>${a.n ? swHtml : `<p class="muted">${t("Hali javob yo‘q")}</p>`}</div>`;
    $("#swpr").onclick = () => window.print();
    $("#swx").onclick = () => download(`/api/surveys/${s.id}/export?by=${by}`, `sorovnoma_${s.id}.xlsx`);
    return;
  }
  const BYL = { faculty: t("Fakultet"), direction: t("Yo‘nalish"), course: t("Kurs"), group: t("Guruh"), role: t("Rol"), kafedra: t("Kafedra") };
  body.innerHTML = `<div class="grid g3">${kpi(t("Javoblar"), a.n, t("auditoriya: {0}", d.audience))}${kpi(t("Qamrov"), d.audience ? svPct(100 * d.done / d.audience) : "—", t("{0} ta topshirdi", d.done))}${kpi(t("Umumiy indeks"), svPct(a.index), a.index != null ? LVN()[a.level] : t("shkala savollari yo‘q"), t("Shkala va Ha/Yo‘q savollari bahosi 0–100 ga keltirilib o‘rtacha olinadi: ≥75 yuqori, 50–75 o‘rta, <50 past."))}</div>
    <div class="row mt"><button class="btn ghost small" id="rx">⇩ ${t("Natijani Excel’da yuklab olish")}</button><button class="btn ghost small" id="rpr">⎙ ${t("Chop etish / PDF")}</button><span class="spacer"></span>
      <label class="btn ghost small" style="cursor:pointer">⇪ ${t("Tashqi natijalarni yuklash (Google Forms va h.k.)")}<input type="file" id="rimp" accept=".xlsx,.csv" hidden></label></div>
    <div class="card mt"><h3>${t("Savollar bo‘yicha natija")}</h3>
      ${a.questions.map((q, i) => `<div class="sv-q"><div class="row"><b>${i + 1}. ${esc(q.text)}</b><span class="spacer"></span>${q.score != null ? `${svLvl(q.level)} <b>${svPct(q.score)}</b>` : ""}</div>
        <div class="muted">${SVT()[q.type]} · ${t("javoblar")}: ${q.n}${q.mean != null ? ` · ${t("o‘rtacha")}: ${fmtNum(q.mean, 2)} / ${q.options.length} · SD ${fmtNum(q.sd, 2)}` : ""}</div>
        ${q.counts ? svBars(q.options, q.counts, q.pct) : `<div class="sv-texts">${(q.texts || []).slice(0, 50).map(x => `<div>«${esc(x)}»</div>`).join("") || `<span class="muted">${t("Javob yo‘q")}</span>`}${(q.texts || []).length > 50 ? `<div class="muted">… ${t("to‘liq ro‘yxat Excel faylida")}</div>` : ""}</div>`}</div>`).join("")}</div>
    <div class="card mt"><div class="row"><h3 style="margin:0">${t("Kesim bo‘yicha")}</h3><span class="spacer"></span><select id="rby">${Object.entries(BYL).map(([k, l]) => `<option value="${k}" ${k === by ? "selected" : ""}>${l}</option>`).join("")}</select></div>
      <div class="tbl-wrap mt"><table class="t"><tr><th>${BYL[by]}</th><th class="num">${t("Javoblar")}</th><th class="num">${t("Indeks")}</th><th>${t("Daraja")}</th></tr>
      ${(a.breakdown || []).map(b => `<tr><td>${esc(String(b.name))}</td><td class="num">${b.n}</td>${b.hidden ? `<td colspan="2" class="muted">${t("yashirilgan: n < {0} (anonimlik)", d.min_n)}</td>` : `<td class="num">${svPct(b.index)}</td><td>${svLvl(b.level)}</td>`}</tr>`).join("") || `<tr><td colspan="4" class="muted">${t("Hali javob yo‘q")}</td></tr>`}</table></div></div>
    <div class="card mt"><h3>${t("Qamrov: kim topshirdi, kim topshirmadi")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Guruh / toifa")}</th><th class="num">${t("Jami")}</th><th class="num">${t("Topshirdi")}</th><th class="num">%</th><th>${t("Topshirmaganlar")}</th></tr>
      ${d.coverage.map(x => `<tr><td>${esc(x.name)}</td><td class="num">${x.total}</td><td class="num">${x.done}</td><td class="num">${svPct(x.total ? 100 * x.done / x.total : null)}</td><td class="muted" style="max-width:420px">${esc(x.missing.slice(0, 12).join(", "))}${x.missing.length > 12 ? ` … (+${x.missing.length - 12})` : ""}</td></tr>`).join("") || `<tr><td colspan="5" class="muted">${t("Auditoriya tanlanmagan")}</td></tr>`}</table></div></div>
    ${d.people.length ? `<div class="card mt"><div class="row"><h3 style="margin:0">${t("Respondentlar")}</h3><span class="spacer"></span><input id="rq" placeholder="${t("F.I.Sh. yoki guruh bo‘yicha qidirish")}" style="max-width:240px"></div><div class="tbl-wrap mt"><table class="t" id="rpt"><tr><th>№</th><th>${t("F.I.Sh.")}</th><th>${t("Rol")}</th><th>${t("Guruh")}</th><th>${t("Yo‘nalish")}</th><th class="num">${t("Kurs")}</th><th>${t("Fakultet")}</th><th class="num">${t("Shaxsiy indeks")}</th><th>${t("Vaqt")}</th></tr>
      ${d.people.map((p, i) => `<tr><td class="num">${i + 1}</td><td><b>${esc(p.name || "—")}</b></td><td>${ROLE()[p.role] || ""}</td><td>${esc(p.group || "")}</td><td>${esc(p.direction || "")}</td><td class="num">${p.course ?? ""}</td><td>${esc(p.faculty || "")}</td><td class="num">${svPct(p.score)}</td><td>${esc(p.at)}</td></tr>`).join("")}</table></div></div>` : s.anonymous ? `<div class="okbox mt">${t("Anonim so‘rovnoma: respondentlar ismi saqlanmaydi, natija faqat umumlashgan holda ko‘rsatiladi.")}</div>` : ""}
    ${a.n ? `<div class="card mt"><h3>${t("SWOT tahlil")}</h3>${swHtml}</div>` : ""}`;
  $("#rx").onclick = () => download(`/api/surveys/${s.id}/export?by=${by}`, `sorovnoma_${s.id}.xlsx`);
  $("#rpr").onclick = () => window.print();
  $("#rby").onchange = e => { location.hash = `#/sorovnoma?s=${s.id}&tab=r&by=${e.target.value}`; };
  if ($("#rq")) $("#rq").oninput = e => { const q = e.target.value.toLowerCase(); document.querySelectorAll("#rpt tr").forEach((r, i) => { if (i) r.hidden = q && !r.textContent.toLowerCase().includes(q); }); };
  $("#rimp").onchange = async e => {
    const f = e.target.files[0]; if (!f) return; const fd = new FormData(); fd.append("file", f);
    try { const r = await api(`/api/surveys/${s.id}/responses/import`, { method: "POST", body: fd }); toast(t("{0} ta javob yuklandi", r.added) + (r.errors.length ? " · " + t("{0} ta xato", r.errors.length) : "")); svEditor($("#c"), s.id, "r"); }
    catch (er) { toast(er.message, "bad"); }
  };
}

/* ------------------------------------------------------------ respondent: menga yuborilgan so‘rovnomalar */
PAGES.sorovlar = async c => {
  const id = svParam("s");
  if (id) return svFill(c, +id);
  if (svParam("fb")) { const f = await api(`/api/my/surveys/${+svParam("fb")}/feedback`); return svFeedback(c, { title: f.title }, f.feedback); }
  const d = await api("/api/my/surveys");
  c.innerHTML = `<div class="sub mb">${t("Sizga yuborilgan so‘rovnomalar. Ismingiz, guruhingiz va kursingiz hisobingizdan avtomatik olinadi – qayta kiritish shart emas.")}</div>
    <div class="grid g2">${d.items.map(s => `<div class="card"><div class="row"><h3 style="margin:0">${esc(s.title)}</h3><span class="spacer"></span>${s.done ? `<span class="lvl yuqori">✓ ${t("topshirildi")}</span>` : s.open ? `<span class="lvl orta">${t("kutilmoqda")}</span>` : `<span class="lvl na">${t("yopiq")}</span>`}</div>
      <p class="sub">${esc(s.description || "")}</p><div class="muted">${t("{0} ta savol", s.questions)}${s.anonymous ? " · " + t("anonim") : ""}${s.closes_at ? " · " + t("muddat: {0}", s.closes_at) : ""}${s.done_at ? " · " + s.done_at : ""}</div>
      ${!s.done && s.open ? `<a class="btn mt" href="#/sorovlar?s=${s.id}">${t("So‘rovnomadan o‘tish")}</a>` : ""}${s.done && !s.anonymous ? `<a class="btn ghost mt" href="#/sorovlar?fb=${s.id}">💡 ${t("Natija va tavsiyalarim")}</a>` : ""}</div>`).join("") || `<div class="card muted">${t("Hozircha sizga so‘rovnoma yuborilmagan")}</div>`}</div>`;
};

async function svFill(c, id) {
  const s = await api(`/api/my/surveys/${id}`);
  let sec = null;
  c.innerHTML = `<div class="row mb"><a class="btn ghost small" href="#/sorovlar">← ${t("So‘rovnomalar")}</a></div>
    <div class="card"><h3>${esc(s.title)}</h3><p class="sub">${esc(s.description || "")}</p>
      <div class="sv-me">${s.anonymous ? `<span>🔒 ${t("Anonim: javobingiz ismingiz bilan saqlanmaydi, faqat guruh/fakultet kesimida hisoblanadi.")}</span>` : `<span>👤 <b>${esc(s.me.name || "")}</b></span>${s.me.group ? `<span>${t("Guruh")}: <b>${esc(s.me.group)}</b></span>` : ""}${s.me.course ? `<span>${t("Kurs")}: <b>${s.me.course}</b></span>` : ""}${s.me.direction ? `<span>${t("Yo‘nalish")}: <b>${esc(s.me.direction)}</b></span>` : ""}${s.me.faculty ? `<span>${t("Fakultet")}: <b>${esc(s.me.faculty)}</b></span>` : ""}${s.me.kafedra ? `<span>${t("Kafedra")}: <b>${esc(s.me.kafedra)}</b></span>` : ""}`}</div></div>
    ${s.done ? `<div class="okbox mt">${t("Siz bu so‘rovnomadan o‘tgansiz. Rahmat!")}</div>` : !s.open ? `<div class="warnbox mt">${t("So‘rovnoma yopiq")}</div>` : `<form id="svform">${s.items.map((q, i) => { const h = q.section && q.section !== sec ? `<h3 class="mt">${esc(q.section)}</h3>` : ""; sec = q.section; return `${h}<div class="card mt sv-fq" data-q="${q.id}"><div><b>${i + 1}. ${esc(q.text)}</b>${q.required ? ' <span class="err">*</span>' : ""}</div>
      ${q.type === "text" ? `<textarea name="q${q.id}" rows="3" maxlength="2000" class="mt" style="width:100%"></textarea>`
        : `<div class="${q.type === "scale" ? "sv-scale" : "sv-opts"} mt">${q.options.map((o, k) => `<label class="sv-ch"><input type="${q.type === "multi" ? "checkbox" : "radio"}" name="q${q.id}" value="${k}"> <span>${q.type === "scale" ? `<b>${k + 1}</b> ` : ""}${esc(o)}</span></label>`).join("")}</div>`}</div>`; }).join("")}
      <div class="err mt" id="sve"></div><button class="btn mt" type="submit">${t("Yuborish")}</button></form>`}`;
  const f = $("#svform"); if (!f) return;
  f.onsubmit = async e => {
    e.preventDefault();
    const ans = {};
    s.items.forEach(q => {
      const els = [...f.querySelectorAll(`[name="q${q.id}"]`)];
      if (q.type === "text") { const v = els[0].value.trim(); if (v) ans[q.id] = v; }
      else if (q.type === "multi") { const v = els.filter(x => x.checked).map(x => +x.value); if (v.length) ans[q.id] = v; }
      else { const x = els.find(y => y.checked); if (x) ans[q.id] = +x.value; }
    });
    const miss = s.items.find(q => q.required && ans[q.id] === undefined);
    f.querySelectorAll(".sv-fq").forEach(x => x.classList.toggle("sv-miss", !!miss && +x.dataset.q === miss.id));
    if (miss) { $("#sve").textContent = t("Majburiy savolga javob bering: «{0}»", miss.text.slice(0, 60)); f.querySelector(`[data-q="${miss.id}"]`).scrollIntoView({ behavior: "smooth", block: "center" }); return; }
    try {
      const r = await api(`/api/my/surveys/${id}`, { method: "POST", body: { answers: ans } }); toast(t("Javobingiz qabul qilindi. Rahmat!"));
      if (r && r.feedback && r.feedback.blocks && r.feedback.blocks.length) svFeedback(c, s, r.feedback); else location.hash = "#/sorovlar";
    }
    catch (er) { $("#sve").textContent = er.message; }
  };
}

/* ------------------------------------------------------------ shaxsiy tavsiyalar (natija shkalasi bo‘yicha) */
const TV_LVL = () => ({ yuqori: t("Yuqori"), orta: t("O‘rta"), past: t("Past") });
function tvBlock(b) {
  const prob = (b.problems || []).map(p => `<li><div>${esc(t(p.question))}</div><div class="muted">${esc(t(p.how))}</div>
    <a class="btn ghost small" href="#/murojaat?cat=${encodeURIComponent(p.category)}&subj=${encodeURIComponent(p.question.slice(0, 180))}">✉ ${t("Murojaat yuborish")}</a></li>`).join("");
  return `<div class="card tv-b tv-${b.level}"><div class="row"><h3 style="margin:0">${esc(t(b.title))}</h3><span class="spacer"></span><span class="lvl ${b.level}">${TV_LVL()[b.level]} · ${fmtNum(b.pct, 0)}%</span></div>
    <div class="tv-bar"><i style="width:${Math.max(3, Math.min(100, b.pct))}%"></i></div>
    ${b.steps && b.steps.length ? `<h4>${b.level === "yuqori" ? t("Davom ettiring") : t("Nima qilish kerak")}</h4><ol class="tv-steps">${b.steps.map(x => `<li>${esc(t(x))}</li>`).join("")}</ol>` : ""}
    ${b.task ? `<div class="tv-task">🎯 <b>${t("Haftalik vazifa")}:</b> ${esc(t(b.task))}</div>` : ""}
    ${b.low && b.low.length ? `<details class="mt"><summary>${t("Past baholangan bandlar ({0})", b.low.length)}</summary><ul>${b.low.map(x => `<li>${esc(t(x))}</li>`).join("")}</ul></details>` : ""}
    ${prob ? `<h4>${t("Muammolar va ularni hal qilish yo‘li")}</h4><ul class="tv-prob">${prob}</ul>` : ""}</div>`;
}
function svFeedback(c, s, fb) {
  window.scrollTo(0, 0);
  const weak = fb.blocks.filter(b => b.level !== "yuqori").length;
  c.innerHTML = `<div class="row mb"><a class="btn ghost small" href="#/sorovlar">← ${t("So‘rovnomalar")}</a><span class="spacer"></span><button class="btn ghost small" onclick="window.print()">⎙ ${t("Chop etish")}</button></div>
    <div class="card home-hero tv-hero"><div><div class="hh-eb">${esc(s.title)}</div><h2 style="margin:4px 0">${t("Sizning natijangiz va shaxsiy tavsiyalar")}</h2>
      <p class="sub" style="margin:0">${weak ? t("{0} ta yo‘nalishda o‘sish imkoniyati bor. Eng muhimidan boshlab tartiblandi.", weak) : t("Barcha yo‘nalishlarda natijangiz yuqori. Shu darajani saqlang!")}</p></div>
      ${fb.index != null ? `<div class="tv-idx"><div class="big">${fmtNum(fb.index, 0)}%</div><span class="lvl ${fb.level}">${TV_LVL()[fb.level]}</span></div>` : ""}</div>
    <div class="grid g2 mt">${fb.blocks.map(tvBlock).join("")}</div>
    <p class="muted mt">${t("Tavsiyalar faqat sizga ko‘rsatiladi. Natijalar dissertatsiyadagi 0–49 / 50–74 / 75–100 shkalasi bo‘yicha baholanadi.")}</p>`;
}

/* ------------------------------------------------------------ murojaatlar */
function apThread(a, mine) {
  return `<div class="ap-th">${[{ author: a.name || t("anonim"), staff: false, text: a.text, at: a.created }].concat(a.msgs).map(m => `<div class="ap-m ${m.staff ? "staff" : ""}"><div class="muted">${esc(m.staff ? (m.author || t("Ma’muriyat")) : (m.author || t("Murojaatchi")))} · ${esc(m.at)}</div><div>${esc(m.text)}</div>
    ${m.staff && m.id ? (mine ? `<div class="ap-react">${REACT.map(r => `<button class="${m.reaction === r ? "on" : ""}" data-react="${a.id}|${m.id}|${r}" aria-label="${r}">${r}</button>`).join("")}</div>` : m.reaction ? `<div class="ap-react"><span class="on">${m.reaction}</span> <span class="muted">${t("murojaatchi munosabati")}</span></div>` : "") : ""}</div>`).join("")}</div>`;
}

PAGES.murojaat = async c => {
  const staff = ["rahbariyat", "admin"].includes(ST.me.role);
  if (staff && svParam("my") !== "1") return apInbox(c);
  const list = await api("/api/appeals/my");
  c.innerHTML = `<div class="grid g23"><div class="card"><h3>${t("Yangi murojaat")}</h3>
      <p class="sub">${t("Muammo, taklif yoki shikoyatingizni yozing. Murojaat rahbariyat va administratorga boradi, javob shu sahifada ko‘rinadi.")}</p>
      <div class="field"><label>${t("Murojaat turi")}</label><select id="apc">${Object.entries(APC()).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select></div>
      <div class="field"><label>${t("Mavzu")}</label><input id="aps" maxlength="200"></div>
      <div class="field"><label>${t("Batafsil")}</label><textarea id="apt" rows="5" maxlength="5000"></textarea></div>
      <label class="row" style="gap:8px;margin:6px 0"><input type="checkbox" id="apa"> ${t("Anonim yuborish (ismim rahbariyatga ko‘rsatilmasin)")}</label>
      <div class="err" id="ape"></div><button class="btn" id="apsend">${t("Yuborish")}</button></div>
    <div class="card"><h3>${t("Mening murojaatlarim")}</h3>
      ${list.map(a => `<div class="ap-card"><div class="row"><b>${esc(a.subject)}</b><span class="spacer"></span><span class="lvl ${APSC[a.status]}">${APS()[a.status]}</span></div>
        <div class="muted">${APC()[a.category] || a.category} · ${esc(a.created)}${a.anonymous ? " · " + t("anonim") : ""}</div>${apThread(a, true)}
        <div class="row mt" style="gap:6px"><input data-more="${a.id}" placeholder="${t("Qo‘shimcha yozish…")}" maxlength="5000" style="flex:1"><button class="btn ghost small" data-send="${a.id}">${t("Yuborish")}</button></div>
        ${["hal_qilindi", "rad_etildi"].includes(a.status) ? `<div class="row mt" style="gap:4px"><span class="muted">${t("Javobdan qoniqdingizmi?")}</span>${[1, 2, 3, 4, 5].map(n => `<button class="ap-star ${a.rating >= n ? "on" : ""}" data-rate="${a.id}|${n}" aria-label="${n}">★</button>`).join("")}</div>` : ""}</div>`).join("") || `<p class="muted">${t("Hali murojaat yo‘q")}</p>`}</div></div>`;
  if (svParam("cat") && APC()[svParam("cat")]) $("#apc").value = svParam("cat");
  if (svParam("subj")) { $("#aps").value = svParam("subj"); $("#apt").focus(); }
  $("#apsend").onclick = async () => {
    try { await api("/api/appeals", { method: "POST", body: { category: $("#apc").value, subject: $("#aps").value.trim(), text: $("#apt").value.trim(), anonymous: $("#apa").checked } }); toast(t("Murojaatingiz yuborildi")); PAGES.murojaat(c); }
    catch (e) { $("#ape").textContent = e.message; }
  };
  c.querySelectorAll("[data-react]").forEach(b => b.onclick = async () => { const [aid, mid, r] = b.dataset.react.split("|"); await api(`/api/appeals/${aid}/react?msg=${mid}`, { method: "POST", body: { reaction: b.classList.contains("on") ? "" : r } }); PAGES.murojaat(c); });
  c.querySelectorAll("[data-rate]").forEach(b => b.onclick = async () => { const [aid, n] = b.dataset.rate.split("|"); await api(`/api/appeals/${aid}/react`, { method: "POST", body: { rating: +n } }); toast(t("Rahmat!")); PAGES.murojaat(c); });
  c.querySelectorAll("[data-send]").forEach(b => b.onclick = async () => { const v = c.querySelector(`[data-more="${b.dataset.send}"]`).value.trim(); if (!v) return; await api(`/api/appeals/${b.dataset.send}/reply`, { method: "POST", body: { text: v } }); PAGES.murojaat(c); });
};

async function apInbox(c) {
  const st = svParam("st") || "", cat = svParam("cat") || "", q = svParam("q") || "";
  const d = await api(`/api/appeals?status=${st}&category=${cat}&q=${encodeURIComponent(q)}`);
  const S = d.stats;
  c.innerHTML = `<div class="grid g3">${kpi(t("Jami murojaatlar"), S.total, t("yangi: {0} · ko‘rilmoqda: {1}", S.by_status.yangi || 0, S.by_status.korilmoqda || 0))}${kpi(t("Hal qilindi"), S.by_status.hal_qilindi || 0, S.avg_hours != null ? t("o‘rtacha {0} soatda", fmtNum(S.avg_hours, 1)) : "")}${kpi(t("Qoniqish"), S.rating != null ? fmtNum(S.rating, 2) + " / 5" : "—", Object.entries(S.reactions || {}).map(([k, v]) => k + " " + v).join("  ") || t("reaksiya yo‘q"))}</div>
    <div class="grid g2 mt"><div class="card"><h3>${t("Turlari bo‘yicha")}</h3>${svBars(Object.keys(APC()).map(k => APC()[k]), Object.keys(APC()).map(k => S.by_category[k] || 0), Object.keys(APC()).map(k => S.total ? 100 * (S.by_category[k] || 0) / S.total : 0))}</div>
      <div class="card"><h3>${t("Fakultetlar bo‘yicha")}</h3>${svBars(S.by_faculty.map(x => x.name), S.by_faculty.map(x => x.c), S.by_faculty.map(x => S.total ? 100 * x.c / S.total : 0))}</div></div>
    <div class="card mt"><div class="row" style="gap:8px"><select id="fst"><option value="">${t("Barcha holatlar")}</option>${Object.entries(APS()).map(([k, v]) => `<option value="${k}" ${k === st ? "selected" : ""}>${v}</option>`).join("")}</select>
      <select id="fct"><option value="">${t("Barcha turlar")}</option>${Object.entries(APC()).map(([k, v]) => `<option value="${k}" ${k === cat ? "selected" : ""}>${v}</option>`).join("")}</select>
      <input id="fq" value="${esc(q)}" placeholder="${t("Qidirish…")}" style="max-width:220px"><span class="spacer"></span><a class="btn ghost small" href="#/murojaat?my=1">${t("O‘zim murojaat yozish")}</a><button class="btn ghost small" id="apx">⇩ Excel</button></div>
      ${d.items.map(a => `<div class="ap-card mt"><div class="row"><b>${esc(a.subject)}</b>${a.priority === "yuqori" ? ` <span class="lvl past">${t("muhim")}</span>` : ""}<span class="spacer"></span><span class="lvl ${APSC[a.status]}">${APS()[a.status]}</span></div>
        <div class="muted">${APC()[a.category] || a.category} · ${esc(a.created)} · ${a.anonymous ? t("anonim") : esc(a.name || "")} · ${ROLE()[a.role] || ""}${a.group_name ? " · " + esc(a.group_name) : ""}${a.faculty ? " · " + esc(a.faculty) : ""}${a.rating ? " · ★" + a.rating : ""}</div>
        ${apThread(a, false)}
        <div class="row mt" style="gap:6px"><textarea data-rt="${a.id}" rows="2" placeholder="${t("Javob yozing…")}" style="flex:1"></textarea>
          <select data-rs="${a.id}"><option value="">${t("holat o‘zgarmasin")}</option>${Object.entries(APS()).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select>
          <button class="btn small" data-rb="${a.id}">${t("Javob berish")}</button></div></div>`).join("") || `<p class="muted mt">${t("Murojaat yo‘q")}</p>`}</div>`;
  const go = () => { location.hash = `#/murojaat?st=${$("#fst").value}&cat=${$("#fct").value}&q=${encodeURIComponent($("#fq").value.trim())}`; };
  $("#fst").onchange = go; $("#fct").onchange = go; $("#fq").onchange = go;
  $("#apx").onclick = () => download("/api/appeals/export", "murojaatlar.xlsx");
  c.querySelectorAll("[data-rb]").forEach(b => b.onclick = async () => {
    const id = b.dataset.rb, text = c.querySelector(`[data-rt="${id}"]`).value.trim(), status = c.querySelector(`[data-rs="${id}"]`).value;
    if (!text && !status) return;
    try { await api(`/api/appeals/${id}/reply`, { method: "POST", body: { text: text || null, status: status || null } }); toast(t("Javob yuborildi")); apInbox(c); } catch (e) { toast(e.message, "bad"); }
  });
}

/* ------------------------------------------------------------ talaba kabineti */
function schedTable(items, today) {
  if (!items.length) return `<p class="muted">${t("Dars jadvali hali yuklanmagan")}</p>`;
  const days = [...new Set(items.map(x => x.weekday))];
  return `<div class="sched">${days.map(d => `<div class="sched-d ${d === today ? "today" : ""}"><h4>${esc(items.find(x => x.weekday === d).day)}${d === today ? ` <span class="chip">${t("bugun")}</span>` : ""}</h4>
    ${items.filter(x => x.weekday === d).map(x => `<div class="sched-i"><span class="sched-p">${x.pair ? x.pair + "-" + t("para") : ""}<br><span class="muted">${esc(x.time || "")}</span></span><span><b>${esc(x.subject)}</b><div class="muted">${esc(x.kind || "")}${x.teacher ? " · " + esc(x.teacher) : ""}${x.room ? " · " + t("xona") + " " + esc(x.room) : ""}${x.week ? " · " + esc(x.week) : ""}</div></span></div>`).join("")}</div>`).join("")}</div>`;
}

PAGES.kabinet = async c => {
  const d = await api("/api/student/cabinet");
  const me = d.me, todays = d.schedule.filter(x => x.weekday === d.today);
  c.innerHTML = `<section class="home-hero mb"><div><div class="hh-eb">${esc(ST.meta.institution || "")} · ${homeDate()}</div>
      <h2>${homeGreet()}, ${esc((me.name || "").split(" ").slice(1, 2).join("") || me.name || "")}!</h2><p>${todays.length ? t("Bugun {0} ta darsingiz bor.", todays.length) : t("Bugun dars yo‘q.")} ${d.tests_open ? t("Sizga {0} ta test ochiq.", d.tests_open) : ""}${d.tests_pay ? ` <a href="#/fantest" style="color:inherit;text-decoration:underline">${t("{0} ta test uchun 3-qaydnoma to‘lov cheki kerak.", d.tests_pay)}</a>` : ""}</p></div>
    <div class="hh-stats"><a href="#/fantest"><b>${d.tests_open}</b><span>${t("ochiq test")}</span></a><a href="#/sorovlar"><b>${d.surveys_pending}</b><span>${t("so‘rovnoma kutmoqda")}</span></a>
      <a href="#/murojaat"><b>${d.appeals.answered}</b><span>${t("yangi javob")}</span></a></div></section>
    <div class="card kab-hero"><div class="avatar big">${esc((me.name || "?")[0])}</div><div><h2 style="margin:0">${esc(me.name || "")}</h2>
      <div class="kab-info">${[[t("Guruh"), me.group], [t("Kurs"), me.course ? me.course + "-kurs" : null], [t("Yo‘nalish"), me.direction], [t("Fakultet"), me.faculty], [t("Ta’lim shakli"), me.edu_form], [t("Ta’lim tili"), me.edu_lang], [t("Login"), me.login]].filter(x => x[1]).map(([l, v]) => `<span>${l}: <b>${esc(String(v))}</b></span>`).join("")}</div></div></div>
    <div class="grid g2 mt"><div class="card"><h3>${t("Bugungi darslar")} · ${esc(d.today_name)}</h3>${todays.length ? schedTable(todays, d.today) : `<p class="muted">${d.schedule.length ? t("Bugun dars yo‘q") : t("Dars jadvali hali yuklanmagan")}</p>`}</div>
      <div class="card"><h3>${t("Fanlarim")}</h3>${d.subjects.length ? `<div class="tbl-wrap"><table class="t"><tr><th>${t("Fan")}</th><th>${t("O‘qituvchi")}</th><th class="num">${t("Haftada, soat")}</th></tr>${d.subjects.map(s => `<tr><td><b>${esc(s.name)}</b></td><td>${esc(s.teachers.join(", "))}</td><td class="num">${s.hours || "—"}</td></tr>`).join("")}</table></div>` : `<p class="muted">${t("Fanlar dars jadvali yuklangach ko‘rinadi")}</p>`}</div></div>
    <div class="card mt"><h3>${t("Test natijalarim")}</h3>${d.results.length ? `<div class="tbl-wrap"><table class="t"><tr><th>${t("Test")}</th><th>${t("Fan")}</th><th class="num">${t("To‘g‘ri")}</th><th class="num">${t("Foiz")}</th><th>${t("Baho")}</th><th></th></tr>
      ${d.results.map(r => `<tr><td>${esc(r.test)}</td><td>${esc(r.subject || "")}</td><td class="num">${r.correct}/${r.total}</td><td class="num">${svPct(r.score)}</td><td>${ftMark(r.mark)}</td><td><div class="row" style="flex-wrap:nowrap;gap:6px"><a class="btn ghost small" href="#/fantest?a=${r.id}">${t("Ko‘rish")}</a><button class="btn ghost small" data-izoh="${r.id}">${t("Izoh / e’tiroz")}</button></div></td></tr>`).join("")}</table></div>` : `<p class="muted">${t("Hali test topshirilmagan")}</p>`}</div>
    <div class="card mt"><h3>${t("Haftalik dars jadvali")}</h3>${schedTable(d.schedule, d.today)}</div>`;
  c.querySelectorAll("[data-izoh]").forEach(b => b.onclick = () => testAppealModal(+b.dataset.izoh));
};

function testAppealModal(aid, qno) {
  modal(`<h3>${t("Test natijasiga izoh yoki e’tiroz")}</h3><p class="sub">${t("Izohingiz test muallifi (o‘qituvchi) va rahbariyatga boradi. Javob «Test izohlarim» bo‘limida ko‘rinadi.")}</p>
    <div class="field"><label>${t("Savol raqami (ixtiyoriy)")}</label><input id="ta_q" type="number" min="1" value="${qno || ""}"></div>
    <div class="field"><label>${t("Izoh")}</label><textarea id="ta_t" rows="4" maxlength="3000"></textarea></div>
    <div class="err" id="ta_e"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="ta_ok">${t("Yuborish")}</button></div>`, bg => {
    bg.querySelector("#ta_ok").onclick = async () => {
      try { await api(`/api/tests/attempts/${aid}/appeal`, { method: "POST", body: { text: bg.querySelector("#ta_t").value.trim(), question_no: +bg.querySelector("#ta_q").value || null } }); bg.remove(); toast(t("Izohingiz yuborildi")); }
      catch (e) { bg.querySelector("#ta_e").textContent = e.message; }
    };
  });
}

/* ------------------------------------------------------------ test izohlari (e’tirozlar) */
const TAS = () => ({ yangi: t("Yangi"), korildi: t("Ko‘rildi"), qabul_qilindi: t("Qabul qilindi"), rad_etildi: t("Rad etildi") });
PAGES.testizoh = async c => {
  const student = ST.me.role === "talaba";
  const list = await api(student ? "/api/tests/my-appeals" : "/api/tests/appeals");
  c.innerHTML = `<div class="sub mb">${student ? t("Test natijalaringizga yozgan izoh va e’tirozlaringiz hamda ularga berilgan javoblar.") : t("Talabalarning test natijalariga yozgan izoh va e’tirozlari. O‘qituvchi faqat o‘z testlari bo‘yicha izohlarni ko‘radi.")}</div>
    <div class="card"><div class="tbl-wrap"><table class="t"><tr><th>${t("Sana")}</th>${student ? "" : `<th>${t("Talaba")}</th>`}<th>${t("Test")}</th><th class="num">${t("Foiz")}</th><th>${t("Savol")}</th><th>${t("Izoh")}</th><th>${t("Holat")}</th><th>${t("Javob")}</th></tr>
    ${list.map(r => `<tr><td>${esc(r.created)}</td>${student ? "" : `<td>${esc(r.student || "")}</td>`}<td>${esc(r.test)}</td><td class="num">${svPct(r.score)}</td><td>${r.question_no ? r.question_no + "-" + t("savol") : "—"}</td><td style="max-width:320px">${esc(r.text)}</td>
      <td><span class="lvl ${r.status === "qabul_qilindi" ? "yuqori" : r.status === "rad_etildi" ? "past" : "orta"}">${TAS()[r.status] || r.status}</span></td>
      <td style="max-width:320px">${r.reply ? `${esc(r.reply)}<div class="muted">${esc(r.resolved_by || "")} · ${esc(r.resolved || "")}</div>` : student ? `<span class="muted">${t("kutilmoqda")}</span>` : `<div class="row" style="gap:4px"><input data-tr="${r.id}" placeholder="${t("Javob…")}"><select data-ts="${r.id}"><option value="korildi">${TAS().korildi}</option><option value="qabul_qilindi">${TAS().qabul_qilindi}</option><option value="rad_etildi">${TAS().rad_etildi}</option></select><button class="btn small" data-tb="${r.id}">${t("Javob berish")}</button></div>`}</td></tr>`).join("") || `<tr><td colspan="8" class="muted">${t("Izoh yo‘q")}</td></tr>`}</table></div></div>`;
  c.querySelectorAll("[data-tb]").forEach(b => b.onclick = async () => {
    const id = b.dataset.tb, reply = c.querySelector(`[data-tr="${id}"]`).value.trim(); if (!reply) return;
    try { await api(`/api/tests/appeals/${id}`, { method: "POST", body: { reply, status: c.querySelector(`[data-ts="${id}"]`).value } }); toast(t("Javob yuborildi")); PAGES.testizoh(c); } catch (e) { toast(e.message, "bad"); }
  });
};

/* ------------------------------------------------------------ dars jadvali (rahbariyat, admin) */
PAGES.jadval = async c => {
  const g = svParam("g") || "";
  const d = await api(`/api/schedule?group=${encodeURIComponent(g)}`);
  c.innerHTML = `<div class="grid g23"><div class="card"><h3>${t("Dars jadvalini yuklash")}</h3>
      <p class="sub">${t("Excel/CSV ustunlari: Guruh | Kun | Para | Vaqt | Fan | O‘qituvchi | Xona | Turi. Yuklangan guruhlarning eski jadvali almashtiriladi. Talabalar o‘z kabinetida fanlari va jadvalini ko‘radi.")}</p>
      <button class="btn ghost small" id="jsm">⇩ ${t("Namuna (Excel/CSV)")}</button>
      <div class="field mt"><label for="jf">${t("Fayl")}</label><input type="file" id="jf" accept=".xlsx,.xlsm,.csv"></div><div class="err" id="je"></div><button class="btn" id="ju">${t("Yuklash")}</button></div>
    <div class="card"><div class="row"><h3 style="margin:0">${t("Guruh jadvali")}</h3><span class="spacer"></span><select id="jg"><option value="">—</option>${d.groups.map(x => `<option ${x === g ? "selected" : ""}>${esc(x)}</option>`).join("")}</select></div>
      <div class="mt">${g ? schedTable(d.items, 0) : `<p class="muted">${t("Guruhni tanlang")} · ${t("jadvali bor guruhlar: {0}", d.groups.length)}</p>`}</div></div></div>`;
  $("#jsm").onclick = () => download("/api/schedule-sample", "dars_jadvali_namuna.csv");
  $("#jg").onchange = e => { location.hash = `#/jadval?g=${encodeURIComponent(e.target.value)}`; };
  $("#ju").onclick = async () => {
    const f = $("#jf").files[0]; if (!f) { $("#je").textContent = t("Faylni tanlang"); return; }
    const fd = new FormData(); fd.append("file", f);
    try { const r = await api("/api/schedule/import", { method: "POST", body: fd }); toast(t("{0} ta dars, {1} ta guruh yuklandi", r.added, r.groups)); PAGES.jadval(c); } catch (e) { $("#je").textContent = e.message; }
  };
};

/* ------------------------------------------------------------ xodimlar ro‘yxati (rahbariyat, admin) */
PAGES.xodimlar = async c => {
  const k = svParam("k") || "", p = svParam("p") || "", q = svParam("q") || "";
  const d = await api(`/api/staff?kafedra=${encodeURIComponent(k)}&position=${encodeURIComponent(p)}&q=${encodeURIComponent(q)}`);
  c.innerHTML = `<div class="grid g23"><div class="card"><h3>${t("HEMIS’dan yuklash")}</h3>
      <p class="sub">${t("HEMIS → Xodimlar → Excel faylini yuklang (o‘qituvchilar va boshqa xodimlar alohida fayl bo‘lsa, ikkalasini ham yuklang). Faqat F.I.Sh., fakultet, kafedra/bo‘lim, lavozim, ilmiy daraja va unvon, mehnat shakli, stavka olinadi. Pasport, JSHSHIR, tug‘ilgan sana, telefon, e-pochta va manzil saqlanmaydi (T3). Xodim ID psevdonimga aylantiriladi.")}</p>
      <div class="field"><label for="xf">${t("Fayl")}</label><input type="file" id="xf" accept=".xlsx,.xlsm,.csv"></div><div class="err" id="xe"></div><button class="btn" id="xu">${t("Yuklash")}</button>
      <p class="muted mt">${t("Ro‘yxat yuklangach, o‘qituvchi va rahbariyat xodimi ro‘yxatdan o‘tishda o‘z Xodim ID’sini kiritadi: F.I.Sh., kafedra va lavozim avtomatik qo‘yiladi. Keyin Xodim ID yoki login bilan kira oladi.")}</p></div>
    <div class="card"><h3>${t("Umumiy")}</h3><div class="grid g3" style="gap:10px">${kpi(t("Xodimlar"), d.total, d.updated ? t("yangilangan: {0}", fdate(d.updated)) : t("ro‘yxat yuklanmagan"))}${kpi(t("Professor-o‘qituvchilar"), d.teachers)}${kpi(t("Platformada"), d.registered, t("ro‘yxatdan o‘tganlar"))}</div>
      <div class="grid g2 mt" style="gap:10px"><div><h4>${t("Lavozimlar")}</h4>${svBars(d.positions.map(x => x.name || "—"), d.positions.map(x => x.n), d.positions.map(x => d.total ? 100 * x.n / d.total : 0))}</div>
      <div><h4>${t("Ilmiy daraja (o‘qituvchilar)")}</h4>${svBars(d.degrees.map(x => x.name), d.degrees.map(x => x.n), d.degrees.map(x => d.teachers ? 100 * x.n / d.teachers : 0))}</div></div></div></div>
    <div class="card mt"><h3>${t("Kafedra va bo‘limlar")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Fakultet")}</th><th>${t("Kafedra / bo‘lim")}</th><th class="num">${t("Xodimlar")}</th><th class="num">${t("Platformada")}</th></tr>
      ${d.kafedras.map(x => `<tr><td>${esc(x.faculty)}</td><td><a href="#/xodimlar?k=${encodeURIComponent(x.name || "")}">${esc(x.name || "—")}</a></td><td class="num">${x.n}</td><td class="num">${x.registered}</td></tr>`).join("") || `<tr><td colspan="4" class="muted">${t("Ro‘yxat yuklanmagan")}</td></tr>`}</table></div></div>
    <div class="card mt"><div class="row" style="gap:8px"><h3 style="margin:0">${t("Xodimlar")}</h3><span class="spacer"></span>
      <select id="xk"><option value="">${t("Barcha kafedra va bo‘limlar")}</option>${d.kafedras.map(x => `<option ${x.name === k ? "selected" : ""}>${esc(x.name || "")}</option>`).join("")}</select>
      <select id="xp"><option value="">${t("Barcha lavozimlar")}</option>${d.positions.map(x => `<option ${x.name === p ? "selected" : ""}>${esc(x.name || "")}</option>`).join("")}</select>
      <input id="xq" value="${esc(q)}" placeholder="${t("F.I.Sh. bo‘yicha qidirish")}" style="max-width:200px"></div>
      <div class="tbl-wrap mt"><table class="t"><tr><th>№</th><th>${t("F.I.Sh.")}</th><th>${t("Fakultet")}</th><th>${t("Kafedra / bo‘lim")}</th><th>${t("Lavozim")}</th><th>${t("Ilmiy daraja")}</th><th>${t("Mehnat shakli")}</th><th>${t("Stavka")}</th><th>${t("Platformada")}</th></tr>
      ${d.rows.map((r, i) => `<tr><td class="num">${i + 1}</td><td><b>${esc(r.full_name)}</b></td><td>${esc(r.faculty || "")}</td><td>${esc(r.kafedra || "")}</td><td>${esc(r.positions || r.position || "")}</td><td>${esc([r.degree, r.title].filter(Boolean).join(", "))}</td><td>${esc(r.work_form || "")}</td><td>${esc(r.rate || "")}</td><td>${r.registered ? "✓" : ""}</td></tr>`).join("") || `<tr><td colspan="9" class="muted">${t("Topilmadi")}</td></tr>`}</table></div></div>`;
  const go = () => { location.hash = `#/xodimlar?k=${encodeURIComponent($("#xk").value)}&p=${encodeURIComponent($("#xp").value)}&q=${encodeURIComponent($("#xq").value.trim())}`; };
  $("#xk").onchange = go; $("#xp").onchange = go; $("#xq").onchange = go;
  $("#xu").onclick = async () => {
    const f = $("#xf").files[0]; if (!f) { $("#xe").textContent = t("Faylni tanlang"); return; }
    const fd = new FormData(); fd.append("file", f); $("#xu").disabled = true;
    try { const r = await api("/api/staff/import", { method: "POST", body: fd }); toast(t("Xodimlar saqlandi: {0} ta yangi, {1} ta yangilandi", r.added, r.updated)); PAGES.xodimlar(c); } catch (e) { $("#xe").textContent = e.message; $("#xu").disabled = false; }
  };
};
