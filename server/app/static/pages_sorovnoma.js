/* So‘rovnomalar (konstruktor, yuborish, natija, SWOT), murojaatlar, talaba kabineti, dars jadvali, test izohlari */
"use strict";
const svParam = k => new URLSearchParams(location.hash.split("?")[1] || "").get(k);
const SVT = () => ({ single: t("Bitta javob"), multi: t("Belgilash (bir nechta javob)"), scale: t("Shkala (1–5)"), yesno: t("Ha / Yo‘q"), text: t("Yozma javob (izoh)"),
  rating: t("Reyting (1–5 yulduz)"), reaction: t("Reaksiya (emoji)"), vote: t("Ovoz berish"), quiz: t("Test (to‘g‘ri javobli)"), matrix: t("Jadvalli savol"),
  file: t("Fayl (Word, PDF, rasm)"), number: t("Son") });
const SVT_HINT = () => ({ single: t("Respondent bitta variantni tanlaydi. Masalan: ta’lim shakli."), multi: t("Bir nechta variantni belgilash mumkin. Masalan: qaysi xizmatlardan foydalanasiz?"),
  scale: t("Fikrga qo‘shilish darajasi (1 – mutlaqo qo‘shilmayman … 5 – to‘liq qo‘shilaman). Indeksga kiradi."), yesno: t("Ikki javobli savol. «Ha» ulushi indeksga kiradi."),
  text: t("Erkin fikr, izoh yoki taklif. Natijada ko‘p takrorlangan so‘zlar ko‘rsatiladi."), rating: t("1 dan 5 gacha yulduz bilan baholash. Indeksga kiradi."),
  reaction: t("Kayfiyat yoki taassurotni emoji bilan bildirish (😡 … 😍). Indeksga kiradi."), vote: t("Variantlar orasidan ovoz berish; natijada g‘olib aniqlanadi, respondent umumiy natijani ko‘radi."),
  quiz: t("Bilimni tekshirish: to‘g‘ri javobni belgilang. Respondent yuborgach o‘z natijasini ko‘radi."), matrix: t("Bir nechta qatorni bitta shkala bo‘yicha baholash (jadval ko‘rinishida)."),
  file: t("Respondent Word, PDF yoki rasm (foto) yuklaydi – masalan, ish namunasi yoki hujjat."), number: t("Raqamli javob: yosh, soat, ball va h.k. O‘rtacha, mediana hisoblanadi.") });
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
  c.innerHTML = `<div class="sub mb">${ST.me.role === "oqituvchi" ? t("Siz o‘z guruhlaringiz talabalariga so‘rovnoma yubora olasiz. Natijalarni siz, rahbariyat va super admin ko‘radi.") : ST.me.role === "admin" ? t("Super admin barcha so‘rovnomalarni ko‘radi. Siz yaratgan so‘rovnoma natijalari faqat super adminga ko‘rinadi.") : t("Rahbariyat yaratgan so‘rovnoma natijalarini rahbariyat va super admin ko‘radi; o‘qituvchilar so‘rovnomalari ham shu yerda.")}</div>
    ${ov ? `<div class="grid g3 mb">${kpi(t("So‘rovnomalar"), ov.surveys.length, t("yuborilgan va yopilgan"))}${kpi(t("Javoblar"), fmtNum(tot, 0), t("barcha so‘rovnomalar bo‘yicha"))}${kpi(t("O‘rtacha indeks"), svPct(ov.surveys.filter(s => s.index != null).length ? ov.surveys.filter(s => s.index != null).reduce((a, s) => a + s.index, 0) / ov.surveys.filter(s => s.index != null).length : null), t("0–100, shkala savollari bo‘yicha"))}</div>` : ""}
    <div class="row mb"><span class="spacer"></span><button class="btn" id="svnew">+ ${t("Yangi so‘rovnoma")}</button></div>
    <div class="card"><h3>${ov ? t("Statistik jadval: barcha so‘rovnomalar") : t("Mening so‘rovnomalarim")}</h3><div class="tbl-wrap"><table class="t sv-ovt"><tr><th>${t("So‘rovnoma va maqsadi")}</th><th>${t("Muallif")}</th><th>${t("Holat")}</th><th class="num">${t("Savollar")}</th><th class="num">${t("Ishtirokchilar")}</th>${ov ? `<th class="num">${t("Qamrov")}</th><th class="num">${t("Natija (indeks)")}</th><th class="num">${t("Foydalilik")}</th><th>${t("Asosiy xulosa va tavsiya")}</th>` : ""}<th></th></tr>
    ${list.map(s => { const o = ov && ov.surveys.find(x => x.id === s.id); return `<tr><td style="min-width:220px"><a href="#/sorovnoma?s=${s.id}"><b>${esc(s.title)}</b></a>${s.anonymous ? ` <span class="chip">${t("anonim")}</span>` : ""}${s.deleted_at ? ` <span class="chip">${t("o‘chirilgan")}</span>` : ""}${s.goal ? `<div class="muted">🎯 ${esc(s.goal)}</div>` : ""}<div class="muted">${fdate(s.created_at)}</div></td><td>${esc(s.created_by_name || "")}<div class="muted">${ROLE()[s.creator_role] || ""}</div></td>
      <td><span class="lvl ${s.status === "open" ? "yuqori" : s.status === "closed" ? "na" : "orta"}">${SVS()[s.status]}</span></td><td class="num">${s.questions}</td><td class="num">${s.responses}${o && o.audience ? `<div class="muted">/ ${o.audience}</div>` : ""}</td>
      ${ov ? `<td class="num">${o && o.rate != null ? svPct(o.rate) : "—"}</td><td class="num">${o && o.index != null ? svLvl(o.level) + "<br>" + svPct(o.index) : "—"}</td><td class="num">${o && o.usefulness != null ? svPct(o.usefulness) : "—"}</td><td style="min-width:240px;font-size:12.5px">${o && o.conclusion ? esc(t(o.conclusion)) : "—"}${o && o.recommendation ? `<div class="muted">➜ ${esc(t(o.recommendation))}</div>` : ""}</td>` : ""}
      <td><div class="row" style="flex-wrap:nowrap;gap:6px"><a class="btn ghost small" href="#/sorovnoma?s=${s.id}&tab=r">${t("Natijalar")}</a><a class="btn ghost small" href="#/sorovnoma?s=${s.id}&tab=h">📄 ${t("Hisobot")}</a></div></td></tr>`; }).join("") || `<tr><td colspan="10" class="muted">${t("Hali so‘rovnoma yo‘q")}</td></tr>`}</table></div></div>`;
  $("#svnew").onclick = () => modal(`<h3>${t("Yangi so‘rovnoma")}</h3>
    <div class="sv-tips"><b>💡 ${t("Sifatli so‘rovnoma uchun")}</b><ol>
      <li>${t("Maqsadni aniq yozing: natija qanday qarorga xizmat qiladi.")}</li>
      <li>${t("Auditoriyani tanlang: kimlar javob beradi (guruh, kurs, rol).")}</li>
      <li>${t("10–15 ta savol yetarli: respondent 5–7 daqiqada to‘ldiradi.")}</li>
      <li>${t("Shaxsiy yoki nozik mavzularda anonim rejimni tanlang.")}</li>
      <li>${t("Turli savol turlarini aralashtiring: shkala, test, ovoz berish, yozma izoh.")}</li></ol></div>
    <div class="field"><label>${t("Nomi")}</label><input id="sn_t" maxlength="200"></div>
    <div class="field"><label>${t("Maqsadi (natija qanday qarorga xizmat qiladi)")} <span class="err">*</span></label><textarea id="sn_g" rows="2" maxlength="1000" placeholder="${t("Masalan: 1-kurs talabalarining raqamli etika bo‘yicha bilimini aniqlash va kurator soatlari mavzusini tanlash")}"></textarea></div>
    <div class="field"><label>${t("Izoh (respondentga ko‘rinadi)")}</label><textarea id="sn_d" rows="2" maxlength="2000"></textarea></div>
    <div class="field"><label>${t("Boshlash")}</label><select id="sn_tpl"><option value="">${t("Bo‘sh shakl (savollarni o‘zim qo‘shaman yoki fayldan yuklayman)")}</option>${meta.templates.map(x => `<option value="${x.key}">${x.diss ? "🎓 " : t("Shablon") + ": "}${esc(x.title)} (${x.questions})</option>`).join("")}</select></div>
    <label class="row" style="gap:8px;margin:6px 0"><input type="checkbox" id="sn_a"> ${t("Anonim so‘rovnoma (ism saqlanmaydi, faqat guruh/fakultet kesimi)")}</label>
    <label class="row" style="gap:8px;margin:6px 0"><input type="checkbox" id="sn_dm" checked> ${t("Jins va yoshni so‘rash (ro‘yxatda bo‘lmasa) – kesimlar uchun")}</label>
    <div class="err" id="sn_e"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="sn_ok">${t("Yaratish")}</button></div>`, bg => {
    bg.querySelector("#sn_tpl").onchange = e => { const x = meta.templates.find(y => y.key === e.target.value); if (x && !bg.querySelector("#sn_t").value) { bg.querySelector("#sn_t").value = x.title; bg.querySelector("#sn_d").value = x.description; }
      if (x && x.goal && bg.querySelector("#sn_g") && !bg.querySelector("#sn_g").value) bg.querySelector("#sn_g").value = x.goal;
      if (x && x.anonymous) bg.querySelector("#sn_a").checked = true; };
    bg.querySelector("#sn_ok").onclick = async () => {
      const goal = bg.querySelector("#sn_g").value.trim();
      if (goal.length < 10) { bg.querySelector("#sn_e").textContent = t("So‘rovnoma maqsadini aniq yozing (kamida 10 belgi)."); return; }
      try { const r = await api("/api/surveys", { method: "POST", body: { title: bg.querySelector("#sn_t").value.trim(), goal, description: bg.querySelector("#sn_d").value.trim() || null, anonymous: bg.querySelector("#sn_a").checked, ask_demo: bg.querySelector("#sn_dm").checked, template: bg.querySelector("#sn_tpl").value || null } }); bg.remove(); location.hash = `#/sorovnoma?s=${r.id}`; }
      catch (e) { bg.querySelector("#sn_e").textContent = e.message; }
    };
  });
};

async function svEditor(c, id, tab) {
  const [s, meta] = await Promise.all([api(`/api/surveys/${id}`), api("/api/surveys/meta")]);
  const locked = s.responses > 0;
  c.innerHTML = `<div class="row mb"><a class="btn ghost small" href="#/sorovnoma">← ${t("So‘rovnomalar")}</a><span class="spacer"></span>
      <button class="btn ghost small" id="svcp">${t("Nusxa olish")}</button><button class="btn ghost small" id="svdel">${t("O‘chirish")}</button></div>
    <div class="card"><div class="row"><div><h3 style="margin:0">${esc(s.title)}</h3><div class="muted">${esc(s.description || "")}</div>
      <div class="sv-goal">🎯 <b>${t("Maqsad")}:</b> <span id="svgoal">${esc(s.goal || t("kiritilmagan"))}</span> <button class="btn ghost small" id="svgoe">✎</button></div>
      <div class="muted">${t("Muallif")}: ${esc(s.created_by_name || "")} · ${ROLE()[s.creator_role] || ""} · ${t("Natijalarni ko‘radi")}: ${s.creator_role === "admin" ? t("faqat super admin") : s.creator_role === "rahbariyat" ? t("rahbariyat va super admin") : t("muallif, rahbariyat va super admin")}</div></div><span class="spacer"></span>
      ${s.anonymous ? `<span class="chip">${t("anonim")}</span>` : `<span class="chip">${t("ismli (F.I.Sh., guruh avtomatik)")}</span>`}
      <span class="lvl ${s.status === "open" ? "yuqori" : s.status === "closed" ? "na" : "orta"}">${SVS()[s.status]}</span></div>
      <div class="grid g3 mt">${kpi(t("Savollar"), s.questions)}${kpi(t("Auditoriya"), s.audience, t("tanlangan foydalanuvchilar"))}${kpi(t("Javoblar"), s.responses, s.audience ? svPct(100 * s.responses / s.audience) : "")}</div></div>
    <div class="tabs mt" role="tablist">${[["q", t("Savollar")], ["s", t("Yuborish")], ["r", t("Natijalar")], ["h", "📄 " + t("Hisobot (PDF)")], ["w", "SWOT"]].map(([k, l]) => `<button data-tab="${k}" class="${k === tab ? "on" : ""}">${l}</button>`).join("")}</div>
    <div id="svbody"></div>`;
  c.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { location.hash = `#/sorovnoma?s=${id}&tab=${b.dataset.tab}`; });
  $("#svcp").onclick = async () => { const r = await api(`/api/surveys/${id}/copy`, { method: "POST" }); toast(t("Nusxa yaratildi")); location.hash = `#/sorovnoma?s=${r.id}`; };
  $("#svdel").onclick = () => confirmBox(t("So‘rovnomani o‘chirish"), t("So‘rovnoma yopiladi va ro‘yxatdan olinadi. Natijalar administrator uchun saqlanadi."), t("O‘chirish"), async () => { await api(`/api/surveys/${id}`, { method: "DELETE" }); location.hash = "#/sorovnoma"; });
  $("#svgoe").onclick = () => modal(`<h3>${t("So‘rovnoma maqsadi")}</h3><div class="field"><textarea id="g_t" rows="3" maxlength="1000">${esc(s.goal || "")}</textarea></div>
    <label class="row" style="gap:8px;margin:6px 0"><input type="checkbox" id="g_dm" ${s.ask_demo ? "checked" : ""}> ${t("Jins va yoshni so‘rash (ro‘yxatda bo‘lmasa) – kesimlar uchun")}</label>
    <label class="row" style="gap:8px;margin:6px 0"><input type="checkbox" id="g_sv" ${s.show_votes ? "checked" : ""}> ${t("Ovoz berish natijasini respondentga ko‘rsatish")}</label>
    <div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="g_ok">${t("Saqlash")}</button></div>`, bg => {
    bg.querySelector("#g_ok").onclick = async () => { await api(`/api/surveys/${id}`, { method: "PATCH", body: { goal: bg.querySelector("#g_t").value.trim(), ask_demo: bg.querySelector("#g_dm").checked, show_votes: bg.querySelector("#g_sv").checked } }); bg.remove(); svEditor(c, id, tab); };
  });
  const body = $("#svbody");
  if (tab === "h") return svReport(body, s);
  if (tab === "q") return svQuestions(body, s, locked);
  if (tab === "s") return svSend(body, s, meta);
  return svResults(body, s, tab === "w");
}

function svQForm(q) {
  q = q || { type: "scale", options: [], required: 1, swot: "", section: "", extra: {} };
  const ex = q.extra || {};
  return `<div class="field"><label>${t("Savol matni")}</label><textarea id="q_t" rows="2" maxlength="1000">${esc(q.text || "")}</textarea></div>
    <div class="grid g2" style="gap:10px"><div class="field"><label>${t("Turi")}</label><select id="q_y">${Object.entries(SVT()).map(([k, v]) => `<option value="${k}" ${q.type === k ? "selected" : ""}>${v}</option>`).join("")}</select></div>
    <div class="field"><label>${t("SWOT tahlilida")}</label><select id="q_w">${Object.entries(SWT()).map(([k, v]) => `<option value="${k}" ${(q.swot || "") === k ? "selected" : ""}>${v}</option>`).join("")}</select></div></div>
    <div class="sv-hint" id="q_h"></div>
    <div class="field" id="q_ow"><label id="q_ol">${t("Variantlar (har biri yangi qatorda)")}</label><textarea id="q_o" rows="4">${esc((q.options || []).join("\n"))}</textarea></div>
    <div class="field" id="q_cw"><label>${t("To‘g‘ri javob (variant raqami)")}</label><input type="number" id="q_c" min="1" max="20" value="${ex.correct != null ? ex.correct + 1 : ""}"></div>
    <div class="field" id="q_rw"><label>${t("Jadval qatorlari (har biri yangi qatorda)")}</label><textarea id="q_rows" rows="4">${esc((ex.rows || []).join("\n"))}</textarea></div>
    <div class="field" id="q_aw"><label>${t("Qabul qilinadigan fayl")}</label><select id="q_a">${[["any", t("Har qanday (Word, PDF, rasm)")], ["doc", t("Word hujjat")], ["pdf", "PDF"], ["image", t("Rasm (foto)")]].map(([k, l]) => `<option value="${k}" ${ex.accept === k ? "selected" : ""}>${l}</option>`).join("")}</select></div>
    <div class="grid g2" style="gap:10px" id="q_nw"><div class="field"><label>${t("Eng kichik qiymat")}</label><input type="number" id="q_mn" value="${ex.min ?? ""}"></div><div class="field"><label>${t("Eng katta qiymat")}</label><input type="number" id="q_mx" value="${ex.max ?? ""}"></div></div>
    <div class="field"><label>${t("Rasm (ixtiyoriy, 1,5 MB gacha) – rasmli so‘rovnoma uchun")}</label><input type="file" id="q_i" accept="image/*">
      <div id="q_ip" class="sv-imgp">${ex.image ? `<img src="${ex.image}" alt=""><button type="button" class="btn ghost small" id="q_ix">✕ ${t("Rasmni olib tashlash")}</button>` : ""}</div></div>
    <div class="grid g2" style="gap:10px"><div class="field"><label>${t("Bo‘lim (ixtiyoriy)")}</label><input id="q_s" maxlength="120" value="${esc(q.section || "")}"></div>
    <label class="row" style="gap:8px;margin-top:22px"><input type="checkbox" id="q_r" ${q.required ? "checked" : ""}> ${t("Majburiy savol")}</label></div>`;
}
function svQRead(bg) {
  const ty = bg.querySelector("#q_y").value, img = bg.querySelector("#q_ip img");
  const extra = { image: img ? img.getAttribute("src") : undefined };
  if (ty === "quiz") extra.correct = (+bg.querySelector("#q_c").value || 0) - 1;
  if (ty === "matrix") extra.rows = bg.querySelector("#q_rows").value.split("\n").map(x => x.trim()).filter(Boolean);
  if (ty === "file") extra.accept = bg.querySelector("#q_a").value;
  if (ty === "number") { extra.min = bg.querySelector("#q_mn").value; extra.max = bg.querySelector("#q_mx").value; }
  return { text: bg.querySelector("#q_t").value.trim(), type: ty, swot: bg.querySelector("#q_w").value || null, extra,
    options: bg.querySelector("#q_o").value.split("\n").map(x => x.trim()).filter(Boolean), section: bg.querySelector("#q_s").value.trim() || null, required: bg.querySelector("#q_r").checked };
}
function svQBind(bg) {
  const f = () => {
    const ty = bg.querySelector("#q_y").value;
    bg.querySelector("#q_ow").hidden = !["single", "multi", "scale", "vote", "quiz", "matrix"].includes(ty);
    bg.querySelector("#q_ol").textContent = ty === "matrix" ? t("Ustunlar – baholash shkalasi (bo‘sh qoldirilsa 5 balli)") : ty === "scale" ? t("Shkala variantlari (bo‘sh qoldirilsa 5 balli)") : t("Variantlar (har biri yangi qatorda)");
    bg.querySelector("#q_cw").hidden = ty !== "quiz"; bg.querySelector("#q_rw").hidden = ty !== "matrix";
    bg.querySelector("#q_aw").hidden = ty !== "file"; bg.querySelector("#q_nw").hidden = ty !== "number";
    bg.querySelector("#q_h").textContent = SVT_HINT()[ty] || "";
  };
  bg.querySelector("#q_y").onchange = f; f();
  const bindX = () => { const x = bg.querySelector("#q_ix"); if (x) x.onclick = () => { bg.querySelector("#q_ip").innerHTML = ""; }; };
  bindX();
  bg.querySelector("#q_i").onchange = e => {
    const fl = e.target.files[0]; if (!fl) return;
    if (fl.size > 1.5 * 1024 * 1024) { toast(t("Rasm hajmi 1,5 MB dan oshmasligi kerak"), "bad"); e.target.value = ""; return; }
    const rd = new FileReader(); rd.onload = () => { bg.querySelector("#q_ip").innerHTML = `<img src="${rd.result}" alt=""><button type="button" class="btn ghost small" id="q_ix">✕ ${t("Rasmni olib tashlash")}</button>`; bindX(); }; rd.readAsDataURL(fl);
  };
}

function svQuestions(body, s, locked) {
  const items = s.items;
  let sec = null;
  body.innerHTML = `${locked ? `<div class="warnbox mb">${t("Javoblar kelgan, shuning uchun savollarni o‘zgartirib bo‘lmaydi. O‘zgartirish uchun nusxa oling.")}</div>` : `<div class="grid g2">
      <div class="card"><h3>${t("Tayyor savollar ro‘yxatini yuklash")}</h3>
        <p class="sub">${t("Excel/CSV: Savol | Turi | Variantlar (| bilan ajratilgan) | Majburiy | SWOT | Bo‘lim. Word/TXT: «1. Savol [shkala] [ichki]» va variantlar «a) …» ko‘rinishida.")}</p>
        <p class="sub">${t("Turlar: [bitta] [ko‘p] [shkala] [ha/yo‘q] [matn] [reyting] [reaksiya] [ovoz] [test] [jadval] [fayl] [son]. Test savolida to‘g‘ri variant oxiriga [+] qo‘yiladi; jadval qatorlari «qator: …» deb yoziladi.")}</p>
        <div class="row" style="gap:8px"><button class="btn ghost small" data-smp="txt">⇩ ${t("Namuna (Word/TXT)")}</button><button class="btn ghost small" data-smp="csv">⇩ ${t("Namuna (Excel/CSV)")}</button></div>
        <div class="field mt"><label for="svf">${t("Fayl")}</label><input type="file" id="svf" accept=".xlsx,.xlsm,.csv,.docx,.txt"></div>
        <label class="row" style="gap:8px;margin:6px 0"><input type="checkbox" id="svrep"> ${t("Mavjud savollarni almashtirish")}</label>
        <div class="err" id="svie"></div><button class="btn" id="svup">${t("Yuklash")}</button></div>
      <div class="card"><h3>${t("Savol qo‘shish")}</h3>${svQForm()}<div class="err" id="q_e"></div><button class="btn" id="q_add">${t("Qo‘shish")}</button></div></div>`}
    <div class="card mt"><h3>${t("Savollar")} (${items.length})</h3>
    ${items.map((q, i) => { const h = q.section && q.section !== sec ? `<div class="sv-sec">${esc(q.section)}</div>` : ""; sec = q.section; return `${h}<div class="sv-q"><div class="row" style="align-items:flex-start"><b>${i + 1}.</b><div style="flex:1"><div>${esc(q.text)}${q.required ? ' <span class="err">*</span>' : ""}</div>
      <div class="muted">${SVT()[q.type] || q.type}${q.swot ? " · SWOT: " + SWT()[q.swot] : ""}${q.type === "file" ? " · " + esc(q.extra.accept || "any") : ""}</div>
      ${q.extra && q.extra.image ? `<img class="sv-thumb" src="${q.extra.image}" alt="">` : ""}
      ${q.type === "matrix" ? `<div class="muted" style="margin-top:4px">${t("Qatorlar")}: ${(q.extra.rows || []).map(esc).join(" · ")}</div>` : ""}
      ${q.options.length ? `<div class="mt" style="margin-top:6px">${q.options.map((o, k) => `<span class="chip ${q.type === "quiz" && q.extra.correct === k ? "ok" : ""}">${q.type === "quiz" && q.extra.correct === k ? "✓ " : ""}${esc(o)}</span>`).join("")}</div>` : ""}</div>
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
  const BYL = { faculty: t("Fakultet"), direction: t("Yo‘nalish"), course: t("Kurs"), group: t("Guruh"), gender: t("Jins"), age: t("Yosh"), role: t("Rol"), kafedra: t("Kafedra") };
  body.innerHTML = `<div class="grid g3">${kpi(t("Javoblar"), a.n, t("auditoriya: {0}", d.audience))}${kpi(t("Qamrov"), d.audience ? svPct(100 * d.done / d.audience) : "—", t("{0} ta topshirdi", d.done))}${kpi(t("Umumiy indeks"), svPct(a.index), a.index != null ? LVN()[a.level] : t("shkala savollari yo‘q"), t("Shkala va Ha/Yo‘q savollari bahosi 0–100 ga keltirilib o‘rtacha olinadi: ≥75 yuqori, 50–75 o‘rta, <50 past."))}</div>
    <div class="row mt"><button class="btn ghost small" id="rx">⇩ ${t("Natijani Excel’da yuklab olish")}</button><a class="btn small" href="#/sorovnoma?s=${s.id}&tab=h">📄 ${t("To‘liq hisobot (PDF, QR bilan)")}</a><span class="spacer"></span>
      <label class="btn ghost small" style="cursor:pointer">⇪ ${t("Tashqi natijalarni yuklash (Google Forms va h.k.)")}<input type="file" id="rimp" accept=".xlsx,.csv" hidden></label></div>
    <div class="card mt"><h3>${t("Savollar bo‘yicha natija")}</h3>
      ${a.questions.map((q, i) => `<div class="sv-q"><div class="row"><b>${i + 1}. ${esc(q.text)}</b><span class="spacer"></span>${q.score != null ? `${svLvl(q.level)} <b>${svPct(q.score)}</b>` : ""}</div>
        ${svQRes(q, s.id)}</div>`).join("")}</div>
    <div class="card mt"><div class="row"><h3 style="margin:0">${t("Kesim bo‘yicha")}</h3><span class="spacer"></span><select id="rby">${Object.entries(BYL).map(([k, l]) => `<option value="${k}" ${k === by ? "selected" : ""}>${l}</option>`).join("")}</select></div>
      <div class="tbl-wrap mt"><table class="t"><tr><th>${BYL[by]}</th><th class="num">${t("Javoblar")}</th><th class="num">${t("Indeks")}</th><th>${t("Daraja")}</th></tr>
      ${(a.breakdown || []).map(b => `<tr><td>${esc(String(b.name))}</td><td class="num">${b.n}</td>${b.hidden ? `<td colspan="2" class="muted">${t("yashirilgan: n < {0} (anonimlik)", d.min_n)}</td>` : `<td class="num">${svPct(b.index)}</td><td>${svLvl(b.level)}</td>`}</tr>`).join("") || `<tr><td colspan="4" class="muted">${t("Hali javob yo‘q")}</td></tr>`}</table></div></div>
    <div class="card mt"><h3>${t("Qamrov: kim topshirdi, kim topshirmadi")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Guruh / toifa")}</th><th class="num">${t("Jami")}</th><th class="num">${t("Topshirdi")}</th><th class="num">%</th><th>${t("Topshirmaganlar")}</th></tr>
      ${d.coverage.map(x => `<tr><td>${esc(x.name)}</td><td class="num">${x.total}</td><td class="num">${x.done}</td><td class="num">${svPct(x.total ? 100 * x.done / x.total : null)}</td><td class="muted" style="max-width:420px">${esc(x.missing.slice(0, 12).join(", "))}${x.missing.length > 12 ? ` … (+${x.missing.length - 12})` : ""}</td></tr>`).join("") || `<tr><td colspan="5" class="muted">${t("Auditoriya tanlanmagan")}</td></tr>`}</table></div></div>
    ${d.people.length ? `<div class="card mt"><div class="row"><h3 style="margin:0">${t("Respondentlar")}</h3><span class="spacer"></span><input id="rq" placeholder="${t("F.I.Sh. yoki guruh bo‘yicha qidirish")}" style="max-width:240px"></div><div class="tbl-wrap mt"><table class="t" id="rpt"><tr><th>№</th><th>${t("F.I.Sh.")}</th><th>${t("Rol")}</th><th>${t("Guruh")}</th><th>${t("Yo‘nalish")}</th><th class="num">${t("Kurs")}</th><th>${t("Fakultet")}</th><th class="num">${t("Shaxsiy indeks")}</th><th>${t("Vaqt")}</th></tr>
      ${d.people.map((p, i) => `<tr><td class="num">${i + 1}</td><td><b>${esc(p.name || "—")}</b></td><td>${ROLE()[p.role] || ""}</td><td>${esc(p.group || "")}</td><td>${esc(p.direction || "")}</td><td class="num">${p.course ?? ""}</td><td>${esc(p.faculty || "")}</td><td class="num">${svPct(p.score)}</td><td>${esc(p.at)}</td></tr>`).join("")}</table></div></div>` : s.anonymous ? `<div class="okbox mt">${t("Anonim so‘rovnoma: respondentlar ismi saqlanmaydi, natija faqat umumlashgan holda ko‘rsatiladi.")}</div>` : ""}
    ${a.n ? `<div class="card mt"><h3>${t("SWOT tahlil")}</h3>${swHtml}</div>` : ""}`;
  $("#rx").onclick = () => download(`/api/surveys/${s.id}/export?by=${by}`, `sorovnoma_${s.id}.xlsx`);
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

const SV_ACCEPT = { any: ".doc,.docx,.pdf,image/*", doc: ".doc,.docx", pdf: ".pdf", image: "image/*" };
function svInput(q) {
  const nm = `q${q.id}`, ex = q.extra || {};
  const radios = (cls, lab) => `<div class="${cls} mt">${q.options.map((o, k) => `<label class="sv-ch"><input type="radio" name="${nm}" value="${k}"> <span>${lab(o, k)}</span></label>`).join("")}</div>`;
  switch (q.type) {
    case "text": return `<textarea name="${nm}" rows="3" maxlength="2000" class="mt" style="width:100%" placeholder="${t("Fikringizni yozing…")}"></textarea>`;
    case "number": return `<input type="number" name="${nm}" class="mt" style="max-width:220px" ${ex.min != null ? `min="${ex.min}"` : ""} ${ex.max != null ? `max="${ex.max}"` : ""} step="any">`;
    case "multi": return `<div class="sv-opts mt">${q.options.map((o, k) => `<label class="sv-ch"><input type="checkbox" name="${nm}" value="${k}"> <span>${esc(o)}</span></label>`).join("")}</div>`;
    case "scale": return radios("sv-scale", (o, k) => `<b>${k + 1}</b> ${esc(o)}`);
    case "rating": return `<div class="sv-stars mt" role="radiogroup">${[5, 4, 3, 2, 1].map(k => `<input type="radio" name="${nm}" id="${nm}_${k}" value="${k - 1}"><label for="${nm}_${k}" title="${k}">★</label>`).join("")}</div>`;
    case "reaction": return `<div class="sv-react mt">${q.options.map((o, k) => { const [e, ...w] = o.split(" "); return `<label class="sv-rc"><input type="radio" name="${nm}" value="${k}"><span class="e">${e}</span><span class="w">${esc(w.join(" "))}</span></label>`; }).join("")}</div>`;
    case "vote": return radios("sv-opts sv-vote", o => `🗳 ${esc(o)}`);
    case "quiz": return radios("sv-opts", (o, k) => `<b>${"ABCDEFGHIJ"[k]})</b> ${esc(o)}`);
    case "matrix": return `<div class="tbl-wrap mt"><table class="t sv-mx"><tr><th></th>${q.options.map(o => `<th>${esc(o)}</th>`).join("")}</tr>${(ex.rows || []).map((r, ri) => `<tr><td>${esc(r)}</td>${q.options.map((o, k) => `<td><input type="radio" name="${nm}_${ri}" value="${k}" aria-label="${esc(r)}: ${esc(o)}"></td>`).join("")}</tr>`).join("")}</table></div>`;
    case "file": return `<div class="mt"><input type="file" data-file="${q.id}" accept="${SV_ACCEPT[ex.accept || "any"]}"><div class="muted" data-fst="${q.id}">${t("Word, PDF yoki rasm, 5 MB gacha")}</div></div>`;
    default: return radios("sv-opts", o => esc(o));
  }
}
function svRead(q, f) {
  const els = [...f.querySelectorAll(`[name="q${q.id}"]`)];
  if (q.type === "text") { const v = els[0].value.trim(); return v || undefined; }
  if (q.type === "number") { const v = els[0].value; return v === "" ? undefined : +v; }
  if (q.type === "multi") { const v = els.filter(x => x.checked).map(x => +x.value); return v.length ? v : undefined; }
  if (q.type === "matrix") { const v = (q.extra.rows || []).map((r, ri) => { const x = f.querySelector(`[name="q${q.id}_${ri}"]:checked`); return x ? +x.value : null; }); return v.some(x => x !== null) ? v : undefined; }
  if (q.type === "file") { const x = f.querySelector(`[data-file="${q.id}"]`); return x.dataset.fid ? +x.dataset.fid : undefined; }
  const x = els.find(y => y.checked); return x ? +x.value : undefined;
}
async function svFill(c, id) {
  const s = await api(`/api/my/surveys/${id}`);
  let sec = null;
  const needDemo = s.ask_demo && (!s.demo.gender || !s.demo.age);
  c.innerHTML = `<div class="row mb"><a class="btn ghost small" href="#/sorovlar">← ${t("So‘rovnomalar")}</a></div>
    <div class="card sv-head"><h3>${esc(s.title)}</h3>${s.goal ? `<div class="sv-goal">🎯 ${esc(s.goal)}</div>` : ""}<p class="sub">${esc(s.description || "")}</p>
      <div class="sv-me">${s.anonymous ? `<span>🔒 ${t("Anonim: javobingiz ismingiz bilan saqlanmaydi, faqat guruh/fakultet kesimida hisoblanadi.")}</span>` : `<span>👤 <b>${esc(s.me.name || "")}</b></span>${s.me.group ? `<span>${t("Guruh")}: <b>${esc(s.me.group)}</b></span>` : ""}${s.me.course ? `<span>${t("Kurs")}: <b>${s.me.course}</b></span>` : ""}${s.me.direction ? `<span>${t("Yo‘nalish")}: <b>${esc(s.me.direction)}</b></span>` : ""}${s.me.faculty ? `<span>${t("Fakultet")}: <b>${esc(s.me.faculty)}</b></span>` : ""}${s.me.kafedra ? `<span>${t("Kafedra")}: <b>${esc(s.me.kafedra)}</b></span>` : ""}`}</div>
      ${!s.done && s.open ? `<div class="sv-prog"><i id="svpb"></i></div><div class="muted" id="svpt"></div>` : ""}</div>
    ${s.done ? `<div class="okbox mt">${t("Siz bu so‘rovnomadan o‘tgansiz. Rahmat!")}</div>` : !s.open ? `<div class="warnbox mt">${t("So‘rovnoma yopiq")}</div>` : `<form id="svform">
      ${needDemo ? `<div class="card mt sv-fq"><b>${t("Siz haqingizda (kesimlar uchun)")}</b><div class="grid g2 mt" style="gap:10px">
        <div class="field"><label>${t("Jinsingiz")}</label><div class="row">${[["erkak", t("O‘g‘il (erkak)")], ["ayol", t("Qiz (ayol)")]].map(([k, l]) => `<label class="sv-ch"><input type="radio" name="dm_g" value="${k}" ${s.demo.gender === k ? "checked" : ""}> <span>${l}</span></label>`).join("")}</div></div>
        <div class="field"><label>${t("Yoshingiz")}</label><input type="number" id="dm_a" min="14" max="90" value="${s.demo.age || ""}" style="max-width:120px"></div></div></div>` : ""}
      ${s.items.map((q, i) => { const h = q.section && q.section !== sec ? `<h3 class="mt">${esc(q.section)}</h3>` : ""; sec = q.section; return `${h}<div class="card mt sv-fq" data-q="${q.id}"><div><b>${i + 1}. ${esc(q.text)}</b>${q.required ? ' <span class="err">*</span>' : ""} <span class="chip">${SVT()[q.type] || ""}</span></div>
        ${q.extra && q.extra.image ? `<img class="ft-img" src="${q.extra.image}" alt="${t("Savol rasmi")}">` : ""}${svInput(q)}</div>`; }).join("")}
      <div class="err mt" id="sve"></div><button class="btn mt" type="submit">${t("Yuborish")}</button></form>`}`;
  const f = $("#svform"); if (!f) return;
  const prog = () => { const n = s.items.filter(q => svRead(q, f) !== undefined).length; $("#svpb").style.width = (100 * n / Math.max(1, s.items.length)) + "%"; $("#svpt").textContent = t("{0} / {1} ta savolga javob berildi", n, s.items.length); };
  f.addEventListener("change", prog); f.addEventListener("input", prog); prog();
  f.querySelectorAll("[data-file]").forEach(inp => inp.onchange = () => {
    const fl = inp.files[0], st = f.querySelector(`[data-fst="${inp.dataset.file}"]`); delete inp.dataset.fid;
    if (!fl) return;
    if (fl.size > 5 * 1024 * 1024) { st.textContent = t("Fayl hajmi 5 MB dan oshmasligi kerak"); inp.value = ""; return; }
    st.textContent = t("Yuklanmoqda…");
    const rd = new FileReader();
    rd.onload = async () => { try { const r = await api(`/api/my/surveys/${id}/file?q=${inp.dataset.file}`, { method: "POST", body: { file: rd.result, fname: fl.name } }); inp.dataset.fid = r.id; st.textContent = "✓ " + fl.name; prog(); } catch (e) { st.textContent = e.message; inp.value = ""; } };
    rd.readAsDataURL(fl);
  });
  f.onsubmit = async e => {
    e.preventDefault();
    const ans = {};
    s.items.forEach(q => { const v = svRead(q, f); if (v !== undefined) ans[q.id] = v; });
    const miss = s.items.find(q => q.required && (ans[q.id] === undefined || (q.type === "matrix" && ans[q.id].includes(null))));
    f.querySelectorAll(".sv-fq").forEach(x => x.classList.toggle("sv-miss", !!miss && +x.dataset.q === miss.id));
    if (miss) { $("#sve").textContent = t("Majburiy savolga javob bering: «{0}»", miss.text.slice(0, 60)); f.querySelector(`[data-q="${miss.id}"]`).scrollIntoView({ behavior: "smooth", block: "center" }); return; }
    const body = { answers: ans };
    if (needDemo) {
      const g = f.querySelector('[name="dm_g"]:checked'), a = +$("#dm_a").value;
      if (!g || !a) { $("#sve").textContent = t("Jinsingiz va yoshingizni belgilang"); return; }
      body.gender = g.value; body.age = a;
    }
    try {
      const r = await api(`/api/my/surveys/${id}`, { method: "POST", body }); toast(t("Javobingiz qabul qilindi. Rahmat!"));
      if (r && ((r.feedback && r.feedback.blocks && r.feedback.blocks.length) || r.quiz || r.votes)) svFeedback(c, s, r.feedback || { blocks: [] }, r); else location.hash = "#/sorovlar";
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
function svFeedback(c, s, fb, r) {
  window.scrollTo(0, 0);
  r = r || {};
  const weak = fb.blocks.filter(b => b.level !== "yuqori").length;
  const extra = `${r.quiz ? `<div class="card mt tv-b tv-${r.quiz.score >= 75 ? "yuqori" : r.quiz.score >= 50 ? "orta" : "past"}"><div class="row"><h3 style="margin:0">✅ ${t("Test savollari natijasi")}</h3><span class="spacer"></span><span class="lvl ${r.quiz.score >= 75 ? "yuqori" : r.quiz.score >= 50 ? "orta" : "past"}">${fmtNum(r.quiz.score, 0)}%</span></div>
      <ol class="tv-steps">${r.quiz.items.map(x => `<li>${esc(x.text)} – ${x.ok ? `<b class="ok">✓ ${t("to‘g‘ri")}</b>` : `<b class="err">✕</b> ${t("Sizning javobingiz")}: ${esc(x.your || "—")}; ${t("To‘g‘ri javob")}: <b>${esc(x.correct)}</b>`}</li>`).join("")}</ol></div>` : ""}
    ${r.votes ? r.votes.map(v => `<div class="card mt"><h3>🗳 ${esc(v.text)}</h3><p class="muted">${t("Ovoz berganlar")}: ${v.n}</p>${svBars(v.options, v.counts, v.pct)}</div>`).join("") : ""}`;
  c.innerHTML = `<div class="row mb"><a class="btn ghost small" href="#/sorovlar">← ${t("So‘rovnomalar")}</a><span class="spacer"></span><button class="btn ghost small" id="fbpr">⎙ ${t("Chop etish")}</button></div>
    <div class="card home-hero tv-hero"><div><div class="hh-eb">${esc(s.title)}</div><h2 style="margin:4px 0">${t("Sizning natijangiz va shaxsiy tavsiyalar")}</h2>
      <p class="sub" style="margin:0">${!fb.blocks.length ? t("Javobingiz qabul qilindi. Quyida natijalar.") : weak ? t("{0} ta yo‘nalishda o‘sish imkoniyati bor. Eng muhimidan boshlab tartiblandi.", weak) : t("Barcha yo‘nalishlarda natijangiz yuqori. Shu darajani saqlang!")}</p></div>
      ${fb.index != null ? `<div class="tv-idx"><div class="big">${fmtNum(fb.index, 0)}%</div><span class="lvl ${fb.level}">${TV_LVL()[fb.level]}</span></div>` : ""}</div>
    ${extra}${fb.blocks.length ? `<div class="grid g2 mt">${fb.blocks.map(tvBlock).join("")}</div>` : ""}
    <p class="muted mt">${t("Tavsiyalar faqat sizga ko‘rsatiladi. Natijalar dissertatsiyadagi 0–49 / 50–74 / 75–100 shkalasi bo‘yicha baholanadi.")}</p>`;
  $("#fbpr").onclick = () => window.print();
}

/* ------------------------------------------------------------ savol natijasi (barcha turlar) */
function svQRes(q, sid) {
  const meta = `<div class="muted">${SVT()[q.type] || q.type} · ${t("javoblar")}: ${q.n}${q.mean != null && q.type !== "number" ? ` · ${t("o‘rtacha")}: ${fmtNum(q.mean, 2)} / ${q.options.length} · SD ${fmtNum(q.sd, 2)}` : ""}</div>`;
  let body = "";
  if (q.type === "matrix") body = `<div class="tbl-wrap"><table class="t sv-mxr"><tr><th>${t("Qator")}</th><th class="num">n</th><th class="num">${t("O‘rtacha")}</th><th>${t("Baho")}</th><th></th></tr>${(q.rows || []).map(r => `<tr><td>${esc(r.text)}</td><td class="num">${r.n}</td><td class="num">${r.mean != null ? fmtNum(r.mean, 2) : "—"}</td><td><div class="tv-bar" style="margin:0;min-width:120px"><i style="width:${r.score || 0}%;background:var(--s1)"></i></div></td><td>${r.score != null ? svLvl(r.level) + " " + svPct(r.score) : ""}</td></tr>`).join("")}</table></div>`;
  else if (q.type === "number") body = q.mean != null ? `<div class="mini-kpis">${[[t("O‘rtacha"), q.mean], [t("Mediana"), q.median], [t("Eng kichik"), q.min], [t("Eng katta"), q.max]].map(([l, v]) => `<div><b>${fmtNum(v, 2)}</b><span>${l}</span></div>`).join("")}</div>` : `<span class="muted">${t("Javob yo‘q")}</span>`;
  else if (q.type === "file") body = `<div class="sv-files">${(q.files || []).map((fid, i) => `<button class="btn ghost small" data-sf="${fid}">📎 ${t("Fayl")} ${i + 1}</button>`).join("") || `<span class="muted">${t("Fayl yuklanmagan")}</span>`}</div>`;
  else if (q.counts) {
    const opts = q.type === "quiz" ? q.options.map((o, k) => (q.extra && q.extra.correct === k ? "✓ " : "") + o) : q.options;
    body = svBars(opts, q.counts, q.pct) + (q.type === "vote" && q.winner ? `<div class="sv-win">🏆 ${t("G‘olib")}: <b>${q.winner.map(esc).join(", ")}</b></div>` : "") + (q.type === "quiz" && q.score != null ? `<div class="sv-win">✅ ${t("To‘g‘ri javob berganlar")}: <b>${svPct(q.score)}</b></div>` : "");
  } else body = `<div class="sv-texts">${(q.texts || []).slice(0, 50).map(x => `<div>«${esc(x)}»</div>`).join("") || `<span class="muted">${t("Javob yo‘q")}</span>`}${(q.texts || []).length > 50 ? `<div class="muted">… ${t("to‘liq ro‘yxat Excel faylida")}</div>` : ""}</div>`;
  return meta + (q.image ? `<img class="sv-thumb" src="${q.image}" alt="">` : "") + body;
}
document.addEventListener("click", async e => {
  const b = e.target.closest("[data-sf]"); if (!b) return;
  const sid = svParam("s"); if (!sid) return;
  try { const f = await api(`/api/surveys/${sid}/files/${b.dataset.sf}`); const bin = Uint8Array.from(atob(f.data), ch => ch.charCodeAt(0)); const blob = new Blob([bin], { type: f.mime });
    if (window.RE_SAVE) return window.RE_SAVE(blob, f.fname || "fayl");
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = f.fname || "fayl"; document.body.appendChild(a); a.click(); a.remove(); } catch (er) { toast(er.message, "bad"); }
});

/* ------------------------------------------------------------ to‘liq hisobot (PDF uchun) */
/* dissertatsiya instrumenti: tamoyillar bo‘yicha K_i, REI₀, ishonchlilik, kesimlar, omillar (II bob) */
function dissHtml(d) {
  const L = { yuqori: t("Yuqori"), orta: t("O‘rta"), past: t("Past") }, f = v => v == null ? "—" : Number(v).toFixed(2);
  return `<div class="rp-sec diss"><h3>🎓 ${t("Dissertatsiya tahlili (II bob)")}</h3>
    <div class="diss-top"><div class="diss-rei"><b>${d.rei0 ?? "—"}</b><span>REI₀</span>${d.rei0_level ? svLvl(d.rei0_level) : ""}</div>
      <div class="muted" style="flex:1">${esc(d.formula)}<br>${t("Javoblar")}: <b>${d.n}</b>. ${t("Darajalar: K ≥ 0,75 yuqori; 0,50–0,74 o‘rta; < 0,50 past.")}</div></div>
    <div class="tbl-wrap mt"><table class="t"><tr><th>${t("Tamoyil")}</th><th class="num">B</th><th class="num">N</th><th class="num">M</th><th class="num">K<sub>i</sub></th><th>${t("Daraja")}</th><th style="width:30%"></th></tr>
    ${d.principles.map(x => `<tr><td><b>${x.code}</b> ${esc(t(x.name))}</td><td class="num">${f(x.B)}</td><td class="num">${f(x.N)}</td><td class="num">${f(x.M)}</td><td class="num"><b>${f(x.K)}</b></td><td>${x.level ? `<span class="lvl ${x.level}">${L[x.level]}</span>` : "—"}</td><td><div class="bar"><i style="width:${x.K == null ? 0 : Math.round(x.K * 100)}%"></i></div></td></tr>`).join("")}</table></div>
    <div class="grid g2 mt" style="gap:14px"><div><h4>${t("Ishonchlilik (Kronbax α)")}</h4><div class="tbl-wrap"><table class="t"><tr><th>${t("Shkala")}</th><th class="num">${t("Bandlar")}</th><th class="num">α</th><th>${t("Baho")}</th></tr>
      ${d.reliability.map(x => `<tr><td>${esc(x.scale)}</td><td class="num">${x.items}</td><td class="num">${f(x.alpha)}</td><td>${esc(x.verdict ? t(x.verdict) : t("n yetarli emas"))}</td></tr>`).join("")}</table></div></div>
      <div><h4>${t("Omillar (E blok)")}</h4><div class="tbl-wrap"><table class="t"><tr><th>${t("Omil")}</th><th class="num">${t("O‘rtacha (1–5)")}</th><th class="num">r (K)</th></tr>
      ${d.factors.map(x => `<tr><td>${esc(t(x.factor))}</td><td class="num">${f(x.mean)}</td><td class="num">${f(x.r_K)}</td></tr>`).join("") || `<tr><td colspan="3" class="muted">—</td></tr>`}</table></div></div></div>
    ${d.groups.length ? `<h4 class="mt">${t("Kesimlar bo‘yicha kompetensiya (K, 0–100)")}</h4><div class="grid g2" style="gap:14px">${d.groups.map(g => `<div class="tbl-wrap"><table class="t"><tr><th>${esc(g.question)}</th><th class="num">n</th><th class="num">K</th><th class="num">SD</th></tr>
      ${g.rows.map(x => `<tr><td>${esc(x.label)}</td><td class="num">${x.n}</td><td class="num">${x.hidden ? `<span class="muted" title="${t("anonimlik: n < {0}", d.min_n)}">🔒</span>` : x.mean ?? "—"}</td><td class="num">${x.sd ?? ""}</td></tr>`).join("")}</table></div>`).join("")}</div>` : ""}
    <p class="muted">${t("Statistik ahamiyatlilik (t-test, ANOVA, regressiya) Excel’dagi «Javoblar» varag‘i asosida SPSS yoki JASP’da tekshiriladi. Excel faylida «II bob» varaqlari tayyor jadval sifatida beriladi.")}</p></div>`;
}
async function svReport(body, s) {
  const r = await api(`/api/surveys/${s.id}/report`), a = r.analysis, S = r.survey;
  const pctOr = v => v == null ? "—" : fmtNum(v, 1) + "%";
  const tile = (l, v, sub, cls) => `<div class="rp-kpi ${cls || ""}"><b>${v}</b><span>${l}</span>${sub ? `<small>${sub}</small>` : ""}</div>`;
  const dimHtml = d => { const mx = Math.max(1, ...d.rows.map(x => x.n)); return `<div class="rp-dim"><h4>${esc(t(d.title))}${d.gap != null ? ` <span class="muted">· ${t("farq")} ${fmtNum(d.gap, 1)}</span>` : ""}</h4>
    <table class="t">${d.rows.map(x => `<tr><td>${esc(x.label)}</td><td style="width:40%"><div class="tv-bar" style="margin:0"><i style="width:${100 * x.n / mx}%;background:var(--s1)"></i></div></td><td class="num">${x.n}</td><td class="num">${x.hidden ? `<span class="muted">n&lt;${r.min_n}</span>` : pctOr(x.index)}</td></tr>`).join("")}</table></div>`; };
  body.innerHTML = `<div class="row no-print mb"><button class="btn" id="rppdf">⇩ ${t("PDF yuklab olish (QR bilan)")}</button><button class="btn ghost" id="rpx">⇩ ${t("Excel (QR bilan)")}</button><span class="muted">${t("PDF: ochilgan oynada «PDF sifatida saqlash»ni tanlang.")}</span></div>
  <div class="report" id="rp">
    <div class="rp-hero"><div class="rp-eb">${esc(r.institution || "")} · ${t("So‘rovnoma tahliliy hisoboti")}</div><h2>${esc(S.title)}</h2>
      <div class="rp-goal">🎯 <b>${t("Maqsad")}:</b> ${esc(S.goal || "—")}</div>
      <div class="rp-meta"><span>${t("Muallif")}: <b>${esc(S.created_by_name || "—")}</b> (${ROLE()[S.creator_role] || ""})</span><span>${t("Tuzilgan")}: <b>${esc(S.created_at || "")}</b></span><span>${S.anonymous ? "🔒 " + t("anonim") : "👤 " + t("ismli")}</span><span>${t("Holat")}: <b>${SVS()[S.status]}</b></span><span>${t("Hisobot sanasi")}: <b>${fdate(new Date().toISOString())}</b></span></div></div>
    <div class="rp-kpis">${tile(t("Javoblar"), r.n)}${tile(t("Auditoriya"), r.audience)}${tile(t("Qamrov"), pctOr(r.coverage), `${r.done} / ${r.audience}`, "c2")}${tile(t("Umumiy indeks"), pctOr(a.index), a.index != null ? LVN()[a.level] : "", "c3")}${tile(t("Foydalilik"), pctOr(r.usefulness), r.useful_level && LVN()[r.useful_level] || "", "c4")}${tile(t("To‘liqlik"), pctOr(r.completeness), "", "c5")}</div>
    <div class="rp-sec"><h3>📌 ${t("Asosiy xulosalar")}</h3><ul class="rp-list">${r.conclusions.map(x => `<li>${esc(t(x))}</li>`).join("")}</ul></div>
    ${r.diss ? dissHtml(r.diss) : ""}
    <div class="rp-sec"><h3>👥 ${t("Ishtirokchilar tarkibi")}</h3>${r.dims.length ? `<div class="rp-dims">${r.dims.map(dimHtml).join("")}</div>` : `<p class="muted">${t("Hali javob yo‘q")}</p>`}</div>
    ${r.best.length ? `<div class="rp-sec rp-two"><div><h3>💪 ${t("Kuchli jihatlar")}</h3><ol>${r.best.map(x => `<li>${esc(x.text)} – <b>${pctOr(x.score)}</b></li>`).join("")}</ol></div><div><h3>⚠️ ${t("E’tibor talab qiladi")}</h3><ol>${r.worst.map(x => `<li>${esc(x.text)} – <b>${pctOr(x.score)}</b></li>`).join("")}</ol></div></div>` : ""}
    <div class="rp-sec"><h3>📊 ${t("Savollar bo‘yicha natijalar")}</h3>${a.questions.map((q, i) => `<div class="rp-q"><div class="row"><b>${i + 1}. ${esc(q.text)}</b><span class="spacer"></span>${q.score != null ? `${svLvl(q.level)} <b>${svPct(q.score)}</b>` : ""}</div>${svQRes(q, s.id)}</div>`).join("")}</div>
    ${r.words.length ? `<div class="rp-sec"><h3>💬 ${t("Yozma javoblarda ko‘p takrorlangan so‘zlar")}</h3><div class="rp-words">${r.words.map(w => `<span style="font-size:${12 + Math.min(14, w.n * 2)}px">${esc(w.word)} <small>${w.n}</small></span>`).join("")}</div></div>` : ""}
    <div class="rp-sec"><h3>🛠 ${t("Tavsiyalar (chora-tadbirlar)")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Yo‘nalish")}</th><th>${t("Ko‘rsatkich")}</th><th class="num">${t("Baho")}</th><th>${t("Mas’ul")}</th><th>${t("Chora")}</th></tr>${r.recommendations.map(x => `<tr><td><b>${esc(t(x.area))}</b></td><td>${esc(x.item)}</td><td class="num">${pctOr(x.score)}</td><td>${esc(t(x.who))}</td><td>${esc(t(x.action))}</td></tr>`).join("") || `<tr><td colspan="5" class="muted">—</td></tr>`}</table></div>
      <p class="muted">${esc(t(r.formula))}. ${t("Shkala: 0–49 past, 50–74 o‘rta, 75–100 yuqori.")}</p></div>
    ${r.people.length ? `<div class="rp-sec"><h3>🧾 ${t("Ishtirokchilar ro‘yxati")} (${r.people.length})</h3><div class="tbl-wrap"><table class="t"><tr><th>№</th><th>${t("F.I.Sh.")}</th><th>${t("Guruh")}</th><th class="num">${t("Kurs")}</th><th>${t("Jins")}</th><th class="num">${t("Yosh")}</th><th class="num">${t("Shaxsiy indeks")}</th><th>${t("Vaqt")}</th></tr>${r.people.map((p, i) => `<tr><td class="num">${i + 1}</td><td>${esc(p.name || "—")}</td><td>${esc(p.group || "")}</td><td class="num">${p.course ?? ""}</td><td>${p.gender === "ayol" ? t("Qiz (ayol)") : p.gender === "erkak" ? t("O‘g‘il (erkak)") : ""}</td><td class="num">${p.age ?? ""}</td><td class="num">${svPct(p.score)}</td><td>${esc(p.at || "")}</td></tr>`).join("")}</table></div></div>` : ""}
    <div id="rpqr" class="rp-sec"><div class="qr-block muted">▦ ${t("QR kod PDF yuklab olinganda shu yerga qo‘shiladi: u hujjat haqiqiyligini va sanasini tasdiqlaydi.")}</div></div>
  </div>`;
  $("#rppdf").onclick = async () => {
    try { const q = await issueQR("survey", s.id); $("#rpqr").innerHTML = qrBlock(q); setTimeout(() => window.print(), 300); } catch (e) { toast(e.message, "bad"); }
  };
  $("#rpx").onclick = () => download(`/api/surveys/${s.id}/export`, `sorovnoma_${s.id}_hisobot.xlsx`);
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
  const [d, ov] = await Promise.all([api("/api/student/cabinet"), api("/api/student/overview").catch(() => null)]);
  const me = d.me, todays = d.schedule.filter(x => x.weekday === d.today);
  c.innerHTML = `<section class="home-hero mb"><div><div class="hh-eb">${esc(ST.meta.institution || "")} · ${homeDate()}</div>
      <h2>${homeGreet()}, ${esc((w => w[1] && /^[A-ZА-ЯЁЎҚҒҲ]/.test(w[1]) ? w[1] : w[0] || "")((me.name || "").split(" ")))}!</h2><p>${todays.length ? t("Bugun {0} ta darsingiz bor.", todays.length) : t("Bugun dars yo‘q.")} ${d.tests_open ? t("Sizga {0} ta test ochiq.", d.tests_open) : ""}${d.tests_pay ? ` <a href="#/fantest" style="color:inherit;text-decoration:underline">${t("{0} ta test uchun 3-qaydnoma to‘lov cheki kerak.", d.tests_pay)}</a>` : ""}</p></div>
    <div class="hh-stats"><a href="#/fantest"><b>${d.tests_open}</b><span>${t("ochiq test")}</span></a><a href="#/sorovlar"><b>${d.surveys_pending}</b><span>${t("so‘rovnoma kutmoqda")}</span></a>
      <a href="#/murojaat"><b>${d.appeals.answered}</b><span>${t("yangi javob")}</span></a></div></section>
    ${kabEthics(ov, d)}
    <div class="card kab-hero"><div class="avatar big">${esc((me.name || "?")[0])}</div><div><h2 style="margin:0">${esc(me.name || "")}</h2>
      <div class="kab-info">${[[t("Guruh"), me.group], [t("Kurs"), me.course ? me.course + "-kurs" : null], [t("Yo‘nalish"), me.direction], [t("Fakultet"), me.faculty], [t("Ta’lim shakli"), me.edu_form], [t("Ta’lim tili"), me.edu_lang], [t("Login"), me.login]].filter(x => x[1]).map(([l, v]) => `<span>${l}: <b>${esc(String(v))}</b></span>`).join("")}</div></div></div>
    <div class="grid g2 mt"><div class="card"><h3>${t("Bugungi darslar")} · ${esc(d.today_name)}</h3>${todays.length ? schedTable(todays, d.today) : `<p class="muted">${d.schedule.length ? t("Bugun dars yo‘q") : t("Dars jadvali hali yuklanmagan")}</p>`}</div>
      <div class="card"><h3>${t("Fanlarim")}</h3>${d.subjects.length ? `<div class="tbl-wrap"><table class="t"><tr><th>${t("Fan")}</th><th>${t("O‘qituvchi")}</th><th class="num">${t("Haftada, soat")}</th></tr>${d.subjects.map(s => `<tr><td><b>${esc(s.name)}</b></td><td>${esc(s.teachers.join(", "))}</td><td class="num">${s.hours || "—"}</td></tr>`).join("")}</table></div>` : `<p class="muted">${t("Fanlar dars jadvali yuklangach ko‘rinadi")}</p>`}</div></div>
    <div class="card mt"><h3>${t("Test natijalarim")}</h3>${d.results.length ? `<div class="tbl-wrap"><table class="t"><tr><th>${t("Test")}</th><th>${t("Fan")}</th><th class="num">${t("To‘g‘ri")}</th><th class="num">${t("Foiz")}</th><th>${t("Baho")}</th><th></th></tr>
      ${d.results.map(r => `<tr><td>${esc(r.test)}</td><td>${esc(r.subject || "")}</td><td class="num">${r.correct}/${r.total}</td><td class="num">${svPct(r.score)}</td><td>${ftMark(r.mark)}</td><td><div class="row" style="flex-wrap:nowrap;gap:6px"><a class="btn ghost small" href="#/fantest?a=${r.id}">${t("Ko‘rish")}</a><button class="btn ghost small" data-izoh="${r.id}">${t("Izoh / e’tiroz")}</button></div></td></tr>`).join("")}</table></div>` : `<p class="muted">${t("Hali test topshirilmagan")}</p>`}</div>
    <div class="card mt"><h3>${t("Haftalik dars jadvali")}</h3>${schedTable(d.schedule, d.today)}</div>`;
  c.querySelectorAll("[data-izoh]").forEach(b => b.onclick = () => testAppealModal(+b.dataset.izoh));
};

/* talaba bosh sahifasining markazi – raqamli etika: REI, tamoyillar, diagnostika va dissertatsiya so‘rovnomasi */
function kabEthics(ov, d) {
  const L = ov && ov.periods && ov.periods.length ? ov.periods[ov.periods.length - 1] : null;
  const pr = ST.meta.principles || [];
  return `<div class="card kab-ethics mb"><div class="ke-head"><div><div class="hh-eb">🛡 ${t("Raqamli etika")}</div>
      <h3 style="margin:2px 0">${L && L.REI != null ? t("Raqamli etika indeksingiz (REI)") : t("Raqamli etika darajangizni aniqlang")}</h3>
      <p class="muted" style="margin:0">${t("Besh tamoyil: maxfiylik, akademik halollik, sun’iy intellektdan mas’uliyatli foydalanish, raqamli muloqot va raqamli farovonlik.")}</p></div>
      ${L && L.REI != null ? `<div class="ke-rei"><b>${fx(L.REI)}</b>${badge(L.level)}</div>` : ""}</div>
    ${L ? `<div class="ke-pr">${(L.I || []).map((v, i) => `<div><span>${esc((pr[i] || {}).short || "I" + (i + 1))}</span><div class="bar"><i style="width:${v == null ? 0 : Math.round(v * 100)}%"></i></div><b>${v == null ? "—" : fx(v)}</b></div>`).join("")}</div>` : ""}
    <div class="row mt" style="gap:8px;flex-wrap:wrap"><a class="btn" href="#/diagnostika">✎ ${L ? t("Diagnostikani qayta topshirish") : t("Diagnostikadan o‘tish")}</a>
      ${L ? `<a class="btn ghost" href="#/natija">◎ ${t("Batafsil natija")}</a><a class="btn ghost" href="#/tavsiyalar">★ ${t("Tavsiyalarim")}</a>` : ""}
      ${d.surveys_pending ? `<a class="btn ghost" href="#/sorovlar">☑ ${t("{0} ta so‘rovnoma kutmoqda", d.surveys_pending)}</a>` : ""}</div></div>`;
}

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
PAGES["mening-jadval"] = async c => {
  const d = await api("/api/schedule/mine");
  c.innerHTML = `<div class="card"><h3>${t("Dars jadvalim")}</h3><p class="sub">${t("HEMIS dars jadvali bo‘yicha siz dars beradigan guruhlar va fanlar. Kartada fan nomi ostida guruh ko‘rsatilgan.")}</p>
    <div class="mt">${d.items.length ? schedTable(d.items, d.today) : `<p class="muted">${t("Jadvalda sizning darslaringiz topilmadi. Dars jadvali yuklanganini tekshiring.")}</p>`}</div></div>`;
};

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
  const k = svParam("k") || "", p = svParam("p") || "", q = svParam("q") || "", st = svParam("s") || "";
  const adm = ST.me.role === "admin";
  const [d, cl] = await Promise.all([api(`/api/staff?kafedra=${encodeURIComponent(k)}&position=${encodeURIComponent(p)}&q=${encodeURIComponent(q)}&status=${st}`),
    adm ? api("/api/staff/cleanup").catch(() => null) : null]);
  const again = () => PAGES.xodimlar(c);
  c.innerHTML = `<div class="grid g23"><div class="card"><h3>${t("HEMIS’dan yuklash")}</h3>
      <p class="sub">${t("HEMIS → Xodimlar → Excel faylini yuklang (o‘qituvchilar va boshqa xodimlar alohida fayl bo‘lsa, ikkalasini ham yuklang). Faqat F.I.Sh., fakultet, kafedra/bo‘lim, lavozim, ilmiy daraja va unvon, mehnat shakli, stavka olinadi. Pasport, JSHSHIR, tug‘ilgan sana, telefon, e-pochta va manzil saqlanmaydi (T3). Xodim ID psevdonimga aylantiriladi.")}</p>
      <div class="field"><label for="xf">${t("Fayl")}</label><input type="file" id="xf" accept=".xlsx,.xlsm,.csv"></div><div class="err" id="xe"></div><button class="btn" id="xu">${t("Yuklash")}</button>
      <p class="muted mt">${t("Ro‘yxat yuklangach, o‘qituvchi va rahbariyat xodimi ro‘yxatdan o‘tishda o‘z Xodim ID’sini kiritadi: F.I.Sh., kafedra va lavozim avtomatik qo‘yiladi. Keyin Xodim ID yoki login bilan kira oladi.")}</p></div>
    <div class="card"><h3>${t("Umumiy")}</h3><div class="grid g3" style="gap:10px">${kpi(t("Xodimlar"), d.total, d.updated ? t("yangilangan: {0}", fdate(d.updated)) : t("ro‘yxat yuklanmagan"))}${kpi(t("Professor-o‘qituvchilar"), d.teachers)}${kpi(t("Platformada"), d.registered, t("ro‘yxatdan o‘tganlar"))}</div>
      <div class="grid g2 mt" style="gap:10px"><div><h4>${t("Lavozimlar")}</h4>${svBars(d.positions.map(x => x.name || "—"), d.positions.map(x => x.n), d.positions.map(x => d.total ? 100 * x.n / d.total : 0))}</div>
      <div><h4>${t("Ilmiy daraja (o‘qituvchilar)")}</h4>${svBars(d.degrees.map(x => x.name), d.degrees.map(x => x.n), d.degrees.map(x => d.teachers ? 100 * x.n / d.teachers : 0))}</div></div></div></div>
    ${adm && cl ? `<div class="card mt" id="xcl"><h3>🧹 ${t("Keraksiz xodimlarni tozalash (super admin)")}</h3>
      <p class="sub">${t("HEMIS’da ishdan ketgan xodimda faqat «Foydalanuvchi» roli qoladi yoki hech qanday rol bo‘lmaydi. HEMIS’dan xodimlar rollari ko‘rsatilgan ro‘yxatni (ustunlar: Xodim ID yoki F.I.Sh. va «Rollar») Excel qilib yuklang – dastur shunday xodimlarni topadi. Keyin ularni bloklang yoki tizimdan o‘chiring.")}</p>
      <div class="row" style="flex-wrap:wrap;gap:8px;align-items:flex-end"><div class="field" style="margin:0"><label for="xrf">${t("Rollar fayli")}</label><input type="file" id="xrf" accept=".xlsx,.xlsm,.csv"></div>
        <label class="row" style="gap:6px"><input type="checkbox" id="xra"> ${t("Faylda umuman yo‘q xodimlarni ham «rolsiz» deb hisoblash")}</label>
        <button class="btn" id="xru">${t("Rollarni yuklash")}</button></div><div class="err" id="xre"></div>
      <p class="muted">${t("Rollari ma’lum xodimlar: {0} / {1}", cl.known_roles, cl.total)}${d.removed ? ` · <a href="#" id="xrm">${t("O‘chirilganlar")}: ${d.removed}</a>` : ""}</p>
      ${cl.rows.length ? `<div class="explain warn">${t("{0} ta keraksiz xodim topildi", cl.rows.length)}</div>
      <div class="tbl-wrap mt" style="max-height:420px"><table class="t"><tr><th><input type="checkbox" id="xca" checked aria-label="${t("Hammasi")}"></th><th>${t("F.I.Sh.")}</th><th>${t("Kafedra / bo‘lim")}</th><th>${t("Lavozim")}</th><th>${t("HEMIS rollari")}</th><th>${t("Sabab")}</th><th>${t("Hisobi")}</th></tr>
      ${cl.rows.map(r => `<tr><td><input type="checkbox" class="xcb" value="${r.id}" checked></td><td><b>${esc(r.full_name)}</b></td><td>${esc(r.kafedra || "")}</td><td>${esc(r.position || "")}</td><td>${esc(r.roles || "—")}</td><td>${esc(t(r.reason))}</td><td>${r.accounts ? "✓" : ""}</td></tr>`).join("")}</table></div>
      <div class="row mt" style="gap:8px"><span class="spacer"></span><button class="btn" id="xcbk">⛔ ${t("Tanlanganlarni bloklash")}</button><button class="btn danger" id="xcdl">🗑 ${t("Tanlanganlarni tizimdan o‘chirish")}</button></div>`
      : cl.known_roles ? `<p class="explain good">✓ ${t("Keraksiz xodim topilmadi")}</p>` : ""}</div>` : ""}
    <div class="card mt"><h3>${t("Kafedra va bo‘limlar")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Fakultet")}</th><th>${t("Kafedra / bo‘lim")}</th><th class="num">${t("Xodimlar")}</th><th class="num">${t("Platformada")}</th></tr>
      ${d.kafedras.map(x => `<tr><td>${esc(x.faculty)}</td><td><a href="#/xodimlar?k=${encodeURIComponent(x.name || "")}">${esc(x.name || "—")}</a></td><td class="num">${x.n}</td><td class="num">${x.registered}</td></tr>`).join("") || `<tr><td colspan="4" class="muted">${t("Ro‘yxat yuklanmagan")}</td></tr>`}</table></div></div>
    <div class="card mt"><div class="row" style="gap:8px"><h3 style="margin:0">${t("Xodimlar")}</h3><span class="spacer"></span>
      <select id="xk"><option value="">${t("Barcha kafedra va bo‘limlar")}</option>${d.kafedras.map(x => `<option ${x.name === k ? "selected" : ""}>${esc(x.name || "")}</option>`).join("")}</select>
      <select id="xp"><option value="">${t("Barcha lavozimlar")}</option>${d.positions.map(x => `<option ${x.name === p ? "selected" : ""}>${esc(x.name || "")}</option>`).join("")}</select>
      <select id="xs"><option value="">${t("Hammasi")}</option><option value="active" ${st === "active" ? "selected" : ""}>${t("Faol")}</option><option value="blocked" ${st === "blocked" ? "selected" : ""}>${t("Bloklangan")} (${d.blocked})</option></select>
      <input id="xq" value="${esc(q)}" placeholder="${t("F.I.Sh. bo‘yicha qidirish")}" style="max-width:200px"></div>
      <div class="tbl-wrap mt"><table class="t"><tr><th>№</th><th>${t("F.I.Sh.")}</th><th>${t("Fakultet")}</th><th>${t("Kafedra / bo‘lim")}</th><th>${t("Lavozim")}</th><th>${t("Ilmiy daraja")}</th><th>${t("Mehnat shakli")}</th><th>${t("Stavka")}</th><th>${t("Platformada")}</th>${adm ? `<th>${t("HEMIS rollari")}</th><th></th>` : ""}</tr>
      ${d.rows.map((r, i) => `<tr><td class="num">${i + 1}</td><td><b>${esc(r.full_name)}</b></td><td>${esc(r.faculty || "")}</td><td>${esc(r.kafedra || "")}</td><td>${esc(r.positions || r.position || "")}</td><td>${esc([r.degree, r.title].filter(Boolean).join(", "))}</td><td>${esc(r.work_form || "")}</td><td>${esc(r.rate || "")}</td><td>${r.blocked ? `<span class="chip bad" title="${esc(r.block_reason || "")}">⛔ ${t("Bloklangan")}</span>` : r.registered ? "✓" : ""}</td>${adm ? `<td>${esc(r.hemis_roles ?? "")}</td><td style="white-space:nowrap">${r.blocked ? `<button class="btn ghost small" data-xa="unblock" data-id="${r.id}" title="${t("Blokdan chiqarish")}">✓</button>` : `<button class="btn ghost small" data-xa="block" data-id="${r.id}" title="${t("Bloklash")}">⛔</button>`} <button class="btn ghost small" data-xa="delete" data-id="${r.id}" title="${t("Tizimdan o‘chirish")}">🗑</button></td>` : ""}</tr>`).join("") || `<tr><td colspan="11" class="muted">${t("Topilmadi")}</td></tr>`}</table></div></div>`;
  const go = () => { location.hash = `#/xodimlar?k=${encodeURIComponent($("#xk").value)}&p=${encodeURIComponent($("#xp").value)}&q=${encodeURIComponent($("#xq").value.trim())}&s=${$("#xs").value}`; };
  $("#xk").onchange = go; $("#xp").onchange = go; $("#xq").onchange = go; $("#xs").onchange = go;
  c.querySelectorAll("[data-xa]").forEach(b => b.onclick = () => peopleAct("/api/staff/action", [+b.dataset.id], b.dataset.xa, again, "xodim"));
  if (adm) {
    const sel = () => [...c.querySelectorAll(".xcb:checked")].map(x => +x.value);
    if ($("#xca")) $("#xca").onchange = e => c.querySelectorAll(".xcb").forEach(x => x.checked = e.target.checked);
    if ($("#xcbk")) $("#xcbk").onclick = () => peopleAct("/api/staff/action", sel(), "block", again, "xodim");
    if ($("#xcdl")) $("#xcdl").onclick = () => peopleAct("/api/staff/action", sel(), "delete", again, "xodim");
    if ($("#xrm")) $("#xrm").onclick = e => { e.preventDefault(); removedList("xodim", again); };
    if ($("#xru")) $("#xru").onclick = async () => {
      const f = $("#xrf").files[0]; if (!f) { $("#xre").textContent = t("Faylni tanlang"); return; }
      const fd = new FormData(); fd.append("file", f); $("#xru").disabled = true;
      try { const r = await api("/api/staff/roles-import?absent=" + ($("#xra").checked ? 1 : 0), { method: "POST", body: fd });
        toast(t("Rollar yuklandi: {0} ta xodim mos keldi, {1} ta keraksiz topildi", r.matched, r.unneeded)); again(); }
      catch (e) { $("#xre").textContent = e.message; $("#xru").disabled = false; }
    };
  }
  $("#xu").onclick = async () => {
    const f = $("#xf").files[0]; if (!f) { $("#xe").textContent = t("Faylni tanlang"); return; }
    const fd = new FormData(); fd.append("file", f); $("#xu").disabled = true;
    try { const r = await api("/api/staff/import", { method: "POST", body: fd }); toast(t("Xodimlar saqlandi: {0} ta yangi, {1} ta yangilandi", r.added, r.updated) + (r.removed ? " · " + t("{0} ta o‘chirilgan xodim olinmadi", r.removed) : "") + (r.unneeded ? " · " + t("{0} ta keraksiz xodim topildi", r.unneeded) : "")); PAGES.xodimlar(c); } catch (e) { $("#xe").textContent = e.message; $("#xu").disabled = false; }
  };
};

/* ------------------------------------------------------------ dissertatsiya tadqiqoti: raqamli etika so‘rovnomalari */
PAGES.tadqiqot = async c => {
  const [d, meta] = await Promise.all([api("/api/diss/summary"), api("/api/surveys/meta")]);
  const lead = ST.me.role !== "oqituvchi", f = v => v == null ? "—" : Number(v).toFixed(2);
  const L = { yuqori: t("Yuqori"), orta: t("O‘rta"), past: t("Past") };
  const last = (d.surveys.find(x => x.n > 0 && x.kind === "talaba") || d.surveys.find(x => x.n > 0));
  c.innerHTML = `<section class="home-hero mb"><div><div class="hh-eb">🎓 ${t("Dissertatsiya tadqiqoti")} · ${esc(ST.meta.institution || "")}</div>
      <h2>${t("O‘quv jarayonida raqamli etika")}</h2>
      <p>${t("Talabalar va o‘qituvchilardan dissertatsiya instrumenti (2.3-paragraf) bo‘yicha so‘rovnoma oling. Natijalar besh tamoyil (I1–I5) bo‘yicha K_i, REI₀ va Kronbax α ko‘rinishida avtomatik hisoblanadi; Excel’da II bob uchun tayyor jadvallar beriladi.")}</p></div>
      <div class="hh-stats"><a href="#/tadqiqot"><b>${last && last.rei0 != null ? last.rei0 : "—"}</b><span>REI₀</span></a><a href="#/tadqiqot"><b>${d.surveys.reduce((a, x) => a + x.n, 0)}</b><span>${t("javob")}</span></a><a href="#/tadqiqot"><b>${d.surveys.length}</b><span>${t("so‘rovnoma")}</span></a></div></section>
    <div class="grid g2"><div class="card"><h3>👩‍🎓 ${t("Talabalar so‘rovnomasi")}</h3>
      <p class="sub">${t("A – demografiya, B – bilim (vaziyatli test), C – xulq-atvor, D – munosabat, E – omillar, F – ochiq savollar. 45 savol, anonim, 10–12 daqiqa.")}</p>
      <button class="btn" data-ds="diss_talaba">🚀 ${lead ? t("Barcha talabalarga yuborish") : t("Guruhlarimga yuborish")}</button></div>
      ${lead ? `<div class="card"><h3>👩‍🏫 ${t("O‘qituvchilar so‘rovnomasi")}</h3>
      <p class="sub">${t("Raqamli etikani o‘qitish amaliyoti (C), munosabat (D), institutsional omillar (E) va metodik ehtiyojlar. 25 savol, anonim.")}</p>
      <button class="btn" data-ds="diss_oqituvchi">🚀 ${t("Barcha o‘qituvchilarga yuborish")}</button></div>` : ""}</div>
    <div class="card mt"><h3>${t("Tadqiqot natijalari")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("So‘rovnoma")}</th><th>${t("Holat")}</th><th class="num">n</th><th class="num">REI₀</th>
      ${["I1", "I2", "I3", "I4", "I5"].map(p => `<th class="num">K·${p}</th>`).join("")}<th class="num">α C</th><th class="num">α D</th><th></th></tr>
      ${d.surveys.map(s => `<tr><td><b>${esc(s.title)}</b><div class="muted">${esc(s.created_at || "")}</div></td><td>${SVS()[s.status] || s.status}</td><td class="num">${s.n}</td>
        <td class="num">${s.rei0 != null ? `<b>${s.rei0}</b> ${s.level ? `<span class="lvl ${s.level}">${L[s.level]}</span>` : ""}` : "—"}</td>
        ${["I1", "I2", "I3", "I4", "I5"].map(p => { const x = s.principles.find(y => y.code === p); return `<td class="num">${x ? f(x.K) : "—"}</td>`; }).join("")}
        <td class="num">${f(s.alpha.C)}</td><td class="num">${f(s.alpha.D)}</td>
        <td><div class="row" style="flex-wrap:nowrap;gap:6px"><a class="btn ghost small" href="#/sorovnoma?s=${s.id}&tab=h">📄 ${t("Hisobot")}</a><button class="btn ghost small" data-dx="${s.id}">⇩ Excel</button><a class="btn ghost small" href="#/sorovnoma?s=${s.id}&tab=s">${t("Yuborish")}</a></div></td></tr>`).join("") || `<tr><td colspan="12" class="muted">${t("Hali dissertatsiya so‘rovnomasi yuborilmagan – yuqoridagi tugmani bosing.")}</td></tr>`}</table></div>
      <p class="muted">${t("K_i = (B + N + M) / 3 – bilim, ko‘nikma (xulq-atvor) va munosabat komponentlari; REI₀ = Σ 0,20·K_i·100. Darajalar: ≥ 0,75 yuqori, 0,50–0,74 o‘rta, < 0,50 past. Kichik guruhlar (n < {0}) anonimlik uchun ko‘rsatilmaydi.", ST.meta.min_group_n)}</p></div>
    <div class="grid g3 mt">${[["panel", "panel", "▦", t("Umumiy panel (REI)"), t("Talabalar diagnostikasi natijalari: tamoyillar, guruhlar, dinamika")], ["signallar", "signallar", "⚑", t("Signallar"), t("Xavf belgilari va qarorlar (T6)")], ["kesimlar", "kesimlar", "☰", t("Kesimlar"), t("Guruh, kurs, fakultet bo‘yicha REI")]]
      .filter(x => lead || x[0] === "signallar").map(x => `<a class="card tile" href="#/${x[1]}"><b>${x[2]} ${x[3]}</b><div class="muted">${x[4]}</div></a>`).join("")}</div>`;
  c.querySelectorAll("[data-dx]").forEach(b => b.onclick = () => download(`/api/surveys/${b.dataset.dx}/export`, `dissertatsiya_sorovnoma_${b.dataset.dx}.xlsx`));
  c.querySelectorAll("[data-ds]").forEach(b => b.onclick = () => {
    const tp = d.templates.find(x => x.key === b.dataset.ds), stud = b.dataset.ds === "diss_talaba";
    const targets = stud ? (lead ? { roles: ["talaba"] } : { groups: meta.groups.map(g => g.id) }) : { roles: ["oqituvchi"] };
    confirmBox(tp.title, t("So‘rovnoma ({0} savol, anonim) yaratiladi va darhol {1} yuboriladi. Keyin «Yuborish» bo‘limida auditoriya va muddatni o‘zgartirish mumkin.", tp.questions,
      stud ? (lead ? t("barcha talabalarga") : t("guruhlaringiz talabalariga")) : t("barcha o‘qituvchilarga")), t("Yuborish"), async () => {
      const r = await api("/api/surveys", { method: "POST", body: { title: tp.title, template: tp.key, anonymous: true } });
      await api(`/api/surveys/${r.id}`, { method: "PATCH", body: { targets, status: "open" } });
      toast(t("So‘rovnoma yuborildi")); PAGES.tadqiqot(c);
    }, false);
  });
};
