/* Fan testlari: rahbariyat savollar bankini yuklaydi (Excel/CSV/Word/TXT yoki qo‘lda), har bir talabaga
   bankdan tasodifiy savollar beriladi, platforma javoblarni avtomatik tekshiradi va baholaydi. */
"use strict";

const ftParam = k => new URLSearchParams(location.hash.split("?")[1] || "").get(k);
const ftGo = q => { location.hash = "#/fantest" + (q ? "?" + q : ""); };
const ftMark = m => `<span class="lvl ${m >= 4 ? "yuqori" : m === 3 ? "orta" : "past"}">${m}</span>`;
const ftScore = v => v == null ? "—" : fmtNum(v, 1) + "%";

function ftMarksBar(marks, n) {
  if (!n) return "";
  const col = { 5: "var(--good)", 4: "#3b82f6", 3: "var(--warn)", 2: "var(--crit)" };
  return `<div class="ft-bar" role="img" aria-label="${t("Baholar taqsimoti")}">${[5, 4, 3, 2].map(m => marks[m] ? `<span style="flex:${marks[m]};background:${col[m]}" title="${m}: ${marks[m]}">${marks[m]}</span>` : "").join("")}</div>
    <div class="ft-legend">${[5, 4, 3, 2].map(m => `<span><i style="background:${col[m]}"></i>«${m}» – ${marks[m] || 0}</span>`).join("")}</div>`;
}

function ftResultsHtml(d, teacher) {
  const s = d.total;
  if (!s.n) return `<div class="card mt"><h3>${t("Natijalar")}</h3><p class="muted">${t("Hali hech kim testni yakunlamagan.")}</p></div>`;
  return `<div class="grid g4 mt">
    ${kpi(t("Topshirganlar"), s.n, "")}
    ${kpi(t("O‘rtacha natija"), ftScore(s.avg), t("eng past {0}, eng yuqori {1}", ftScore(s.min), ftScore(s.max)))}
    ${kpi(t("O‘tganlar"), pct(s.passed / s.n), t("o‘tish chegarasi {0}%", d.bank.pass_pct))}
    <div class="card kpi"><div class="l">${t("Baholar taqsimoti")}</div>${ftMarksBar(s.marks, s.n)}</div></div>
    <div class="grid g2 mt"><div class="card"><h3>${t("Guruhlar kesimida")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Guruh")}</th><th class="num">n</th><th class="num">${t("O‘rtacha")}</th><th class="num">${t("O‘tganlar")}</th><th>${t("Baholar")}</th></tr>
      ${d.groups.map(g => `<tr><td><b>${esc(g.name)}</b></td><td class="num">${g.n}</td><td class="num">${ftScore(g.avg)}</td><td class="num">${pct(g.passed / g.n)}</td><td style="min-width:140px">${ftMarksBar(g.marks, g.n)}</td></tr>`).join("")}</table></div></div>
    <div class="card"><h3>${t("Savollar tahlili")}</h3><p class="sub">${t("Qiyinlik indeksi p – savolga to‘g‘ri javob berganlar ulushi. p < 0,3 – juda qiyin yoki xato tuzilgan savol, p > 0,9 – juda oson.")}</p>
      <div class="tbl-wrap"><table class="t"><tr><th>${t("Savol")}</th><th class="num">${t("Berildi")}</th><th class="num">p</th></tr>
      ${d.items.map(q => `<tr><td>${esc(q.text)}</td><td class="num">${q.shown}</td><td class="num" style="${q.p < .3 ? "color:var(--crit-ink);font-weight:700" : q.p > .9 ? "color:var(--good-ink)" : ""}">${fmtNum(q.p, 2)}</td></tr>`).join("")}</table></div></div></div>
    <div class="card mt"><div class="row" style="flex-wrap:wrap;gap:8px"><h3 style="margin:0">${t("Talabalar natijalari")} (${d.students.length})</h3><span class="spacer"></span>
      <select id="ftgf" aria-label="${t("Guruh")}"><option value="">${t("Barcha guruhlar")}</option>${[...new Set(d.students.map(r => r.group || "—"))].sort().map(g => `<option>${esc(g)}</option>`).join("")}</select>
      <input id="ftsf" placeholder="${t("F.I.Sh. bo‘yicha qidirish")}" style="max-width:200px">
      <a class="btn small" href="#/fantest?b=${d.bank.id}&qd=1">🗎 ${t("Qaydnoma")}</a><button class="btn ghost small" id="ftxl">⇩ Excel</button><button class="btn ghost small" id="ftcsv">⇩ CSV</button></div>
      <div class="tbl-wrap mt"><table class="t" id="ftst"></table></div>
      <p class="muted">${t("Natijalarni yuklab olish harakatlar jurnaliga yoziladi (T8).")}${teacher ? " " + t("Siz faqat o‘z guruhlaringiz talabalarini ko‘rasiz.") : ""}</p></div>`;
}

function ftStudentsTable(d) {
  const g = $("#ftgf").value, q = $("#ftsf").value.trim().toLowerCase();
  const rows = d.students.filter(r => (!g || (r.group || "—") === g) && (!q || r.name.toLowerCase().includes(q)));
  $("#ftst").innerHTML = `<tr><th>№</th><th>${t("F.I.Sh.")}</th><th>${t("Fakultet")}</th><th>${t("Yo‘nalish")}</th><th class="num">${t("Kurs")}</th><th>${t("Guruh")}</th><th class="num">${t("To‘g‘ri")}</th><th class="num">${t("Ball")}</th><th class="num">${t("Foiz")}</th><th class="num">${t("Baho")}</th><th>${t("Holat")}</th><th>${t("Boshlandi")}</th><th class="num">${t("Vaqt")}</th><th>IP</th></tr>
    ${rows.map((r, i) => `<tr><td class="num">${i + 1}</td><td><b>${esc(r.name)}</b></td><td>${esc(r.faculty || "—")}</td><td>${esc(r.direction || "—")}</td><td class="num">${r.course ?? "—"}</td><td>${esc(r.group || "—")}</td>
      <td class="num">${r.correct}/${r.total}</td><td class="num">${fmtNum(r.ball, 1)}</td><td class="num">${ftScore(r.score)}</td><td class="num">${ftMark(r.mark)}</td><td>${r.passed ? `<span style="color:var(--good-ink)">${t("o‘tdi")}</span>` : `<span style="color:var(--crit-ink)">${t("o‘tmadi")}</span>`}</td>
      <td class="muted">${esc(r.started)}</td><td class="num muted">${r.minutes ? t("{0} daq.", r.minutes) : ""}</td><td class="muted">${esc(r.ip)}</td></tr>`).join("") || `<tr><td colspan="14" class="muted">${t("Topilmadi")}</td></tr>`}`;
}
function ftBindResults(d) {
  if (!$("#ftst")) return;
  ftStudentsTable(d);
  $("#ftgf").onchange = () => ftStudentsTable(d); $("#ftsf").oninput = () => ftStudentsTable(d);
  const fn = ext => `${d.bank.title}_natijalar.${ext}`.replace(/[\\/:*?"<>|]/g, "_");
  $("#ftxl").onclick = () => download(`/api/tests/banks/${d.bank.id}/export?fmt=xlsx`, fn("xlsx"));
  $("#ftcsv").onclick = () => download(`/api/tests/banks/${d.bank.id}/export?fmt=csv`, fn("csv"));
}

const FT_SAMPLE_TXT = "Axborot xavfsizligining asosiy tamoyillari qaysilar?\n====\n#Maxfiylik, yaxlitlik, foydalanish imkoniyati\n====\nTezlik, hajm, narx\n====\nDizayn, rang, shrift\n====\nFaqat parol\n++++\nIkki bosqichli autentifikatsiya nima uchun kerak?\n====\nInternet tezligini oshirish uchun\n====\n#Hisobni parol o‘g‘irlansa ham himoyalash uchun\n====\nFayllarni siqish uchun\n====\nReklamani o‘chirish uchun\n++++\n";
const FT_SAMPLE_CSV = "﻿Savol;A;B;C;D;Javob\r\nAxborot xavfsizligining asosiy tamoyillari qaysilar?;Maxfiylik, yaxlitlik, foydalanish imkoniyati;Tezlik, hajm, narx;Dizayn, rang, shrift;Faqat parol;A\r\nIkki bosqichli autentifikatsiya nima uchun kerak?;Internet tezligini oshirish uchun;Hisobni parol o‘g‘irlansa ham himoyalash uchun;Fayllarni siqish uchun;Reklamani o‘chirish uchun;B\r\n";
function ftSaveText(text, fn, type) {
  const b = new Blob([text], { type });
  if (window.RE_SAVE) return window.RE_SAVE(b, fn);
  const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = fn; document.body.appendChild(a); a.click(); a.remove();
}

/* ------------------------------------------------------------ rahbariyat / admin */
function ftBankForm(b, groups) {
  b = b || { per_attempt: 25, time_min: 30, pass_pct: 56, max_attempts: 1, show_answers: 1, max_ball: 50 };
  const sel = new Set(b.group_ids || []);
  return `<div class="field"><label for="fb_t">${t("Test nomi")}</label><input id="fb_t" maxlength="200" value="${esc(b.title || "")}"></div>
    <div class="field"><label for="fb_s">${t("Fan")}</label><input id="fb_s" maxlength="200" value="${esc(b.subject || "")}"></div>
    <div class="grid g2" style="gap:10px"><div class="field"><label for="fb_n">${t("Har bir talabaga savollar soni")}</label><input id="fb_n" type="number" min="1" max="500" value="${b.per_attempt}"></div>
    <div class="field"><label for="fb_m">${t("Vaqt (daqiqa, 0 – cheklanmagan)")}</label><input id="fb_m" type="number" min="0" max="600" value="${b.time_min}"></div>
    <div class="field"><label for="fb_p">${t("O‘tish chegarasi, %")}</label><input id="fb_p" type="number" min="0" max="100" value="${b.pass_pct}"></div>
    <div class="field"><label for="fb_a">${t("Urinishlar soni")}</label><input id="fb_a" type="number" min="1" max="20" value="${b.max_attempts}"></div>
    <div class="field"><label for="fb_b">${t("Maksimal ball (qaydnoma uchun)")}</label><input id="fb_b" type="number" min="1" max="1000" step="any" value="${b.max_ball ?? 50}"></div></div>
    <div class="grid g2" style="gap:10px"><div class="field"><label for="fb_e">${t("Test oluvchi (F.I.Sh.)")}</label><input id="fb_e" maxlength="200" value="${esc(b.examiner || "")}"></div>
    <div class="field"><label for="fb_te">${t("Fan o‘qituvchisi (F.I.Sh.)")}</label><input id="fb_te" maxlength="200" value="${esc(b.teacher_name || "")}"></div></div>
    <label class="row" style="gap:8px;margin:6px 0"><input type="checkbox" id="fb_sa" ${b.show_answers ? "checked" : ""}> ${t("Yakunlagach talabaga to‘g‘ri javoblarni ko‘rsatish")}</label>
    <div class="field"><label for="fb_g">${t("Qaysi guruhlar uchun (hech biri tanlanmasa – barcha talabalar)")}</label><select id="fb_g" multiple size="${Math.min(6, Math.max(3, groups.length))}">${groups.map(g => `<option value="${g.id}" ${sel.has(g.id) ? "selected" : ""}>${esc(g.name)}</option>`).join("")}</select></div>`;
}
const ftReadForm = bg => ({
  title: bg.querySelector("#fb_t").value.trim(), subject: bg.querySelector("#fb_s").value.trim() || null,
  per_attempt: +bg.querySelector("#fb_n").value, time_min: +bg.querySelector("#fb_m").value, pass_pct: +bg.querySelector("#fb_p").value,
  max_attempts: +bg.querySelector("#fb_a").value, show_answers: bg.querySelector("#fb_sa").checked, max_ball: +bg.querySelector("#fb_b").value,
  examiner: bg.querySelector("#fb_e").value.trim(), teacher_name: bg.querySelector("#fb_te").value.trim(),
  group_ids: [...bg.querySelector("#fb_g").selectedOptions].map(o => +o.value),
});

async function ftEditorList(c) {
  const d = await api("/api/tests/banks");
  const scope = ST.me.role === "oqituvchi" ? t("Siz faqat o‘zingiz yuklagan testlar va ularning natijalarini ko‘rasiz.") : ST.me.role === "admin" ? t("Siz barcha testlar va natijalarni ko‘rasiz. O‘chirilgan testlar «Statistika» bo‘limida saqlanib qoladi.") : t("Siz barcha o‘qituvchilar yuklagan testlar va natijalarni ko‘rasiz.");
  c.innerHTML = `<div class="note mb">${scope} ${t("Savollar bankini yuklang (masalan, 250 ta savol), har bir talabaga undan tasodifiy savollar (masalan, 25 ta) beriladi, variantlar tartibi ham aralashtiriladi. Platforma javoblarni avtomatik tekshiradi va 5 ballik baho qo‘yadi.")}</div>
    <div class="row mb"><span class="spacer"></span><button class="btn" id="ftnew">＋ ${t("Yangi test")}</button></div>
    ${d.banks.length ? `<div class="card"><div class="tbl-wrap"><table class="t"><tr><th>${t("Test")}</th><th>${t("Fan")}</th><th>${t("Muallif")}</th><th class="num">${t("Bankda")}</th><th class="num">${t("Talabaga")}</th><th class="num">${t("Vaqt")}</th><th>${t("Holat")}</th><th class="num">${t("Topshirganlar")}</th><th class="num">${t("O‘rtacha")}</th><th></th></tr>
      ${d.banks.map(b => `<tr><td><a href="#/fantest?b=${b.id}"><b>${esc(b.title)}</b></a></td><td>${esc(b.subject || "")}</td><td class="muted">${esc(b.created_by_name || "—")}</td><td class="num">${b.questions}</td><td class="num">${b.per_attempt}</td><td class="num">${b.time_min ? b.time_min + " " + t("daq.") : "∞"}</td>
        <td>${b.active ? `<span class="lvl yuqori">${t("ochiq")}</span>` : `<span class="lvl na">${t("yopiq")}</span>`}</td><td class="num">${b.attempts}</td><td class="num">${ftScore(b.avg)}</td><td><div class="row" style="flex-wrap:nowrap;gap:6px"><a class="btn ghost small" href="#/fantest?b=${b.id}">${t("Ochish")}</a><a class="btn ghost small" href="#/fantest?b=${b.id}&tab=r">${t("Natijalar")}</a></div></td></tr>`).join("")}</table></div></div>`
      : `<div class="card"><h3>${t("Hali test yo‘q")}</h3><p class="sub">${t("«Yangi test» tugmasini bosing, keyin savollar faylini yuklang.")}</p></div>`}`;
  $("#ftnew").onclick = () => modal(`<h3>${t("Yangi test")}</h3>${ftBankForm(null, d.groups)}<div class="err" id="fbe"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="fbok">${t("Yaratish")}</button></div>`, bg => {
    bg.querySelector("#fbok").onclick = async () => {
      try { const r = await api("/api/tests/banks", { method: "POST", body: ftReadForm(bg) }); bg.remove(); toast(t("Test yaratildi. Endi savollarni yuklang.")); ftGo("b=" + r.id); }
      catch (e) { bg.querySelector("#fbe").textContent = e.message; }
    };
  });
}

async function ftEditorBank(c, bid) {
  const [d, all, res] = await Promise.all([api(`/api/tests/banks/${bid}/questions`), api("/api/tests/banks"), api(`/api/tests/banks/${bid}/results`)]);
  const b = d.bank, PAGE = 30;
  let shown = PAGE, filter = "";
  const L = "ABCDEFGH";
  const qList = () => {
    const f = filter.toLowerCase(), qs = d.questions.filter(q => !f || q.text.toLowerCase().includes(f) || q.options.some(o => o.toLowerCase().includes(f)));
    return `${qs.slice(0, shown).map((q, i) => `<div class="ft-q"><div class="row" style="align-items:flex-start"><b style="flex:1">${i + 1}. ${esc(q.text)}</b><button class="btn ghost small" data-dq="${q.id}" aria-label="${t("O‘chirish")}">✕</button></div>
      <ol class="ft-opts">${q.options.map((o, k) => `<li class="${k === q.correct ? "ok" : ""}"><span>${L[k]})</span> ${esc(o)}${k === q.correct ? " ✓" : ""}</li>`).join("")}</ol></div>`).join("")}
      ${qs.length > shown ? `<button class="btn ghost block" id="ftmore">${t("Yana ko‘rsatish")} (${qs.length - shown})</button>` : ""}${!qs.length ? `<p class="muted">${t("Savollar yo‘q")}</p>` : ""}`;
  };
  c.innerHTML = `<div class="row mb"><a href="#/fantest" class="btn ghost small">← ${t("Testlar ro‘yxati")}</a><span class="spacer"></span>
      <button class="btn ghost small" id="ftset">⚙ ${t("Sozlamalar")}</button>
      <button class="btn ${b.active ? "ghost" : ""} small" id="ftact">${b.active ? t("Testni yopish") : t("Talabalarga ochish")}</button>
      <button class="btn ghost small" id="ftdel">${t("O‘chirish")}</button></div>
    <div class="grid g4">${kpi(t("Bankdagi savollar"), b.questions, esc(b.subject || ""))}${kpi(t("Har bir talabaga"), Math.min(b.per_attempt, b.questions), t("tasodifiy savollar"))}
      ${kpi(t("Vaqt"), b.time_min ? b.time_min + " " + t("daq.") : "∞", t("urinishlar: {0}", b.max_attempts))}${kpi(t("Holat"), b.active ? t("ochiq") : t("yopiq"), b.group_ids ? t("{0} ta guruh uchun", b.group_ids.length) : t("barcha talabalar uchun"))}</div>
    ${b.deleted_at ? `<div class="warnbox mt">${t("Bu test o‘chirilgan. U faqat administrator uchun saqlanib qolgan.")}</div>` : ""}
    ${b.per_attempt > b.questions && b.questions ? `<div class="warnbox mt">${t("Bankdagi savollar talabaga beriladigan sondan kam – hamma savollar beriladi.")}</div>` : ""}
    <div class="tabs mt" role="tablist"><button class="on" data-tab="q">${t("Savollar")}</button><button data-tab="r">${t("Natijalar")}</button></div>
    <div id="ft_q"><div class="grid g2"><div class="card"><h3>${t("Fayldan yuklash")}</h3>
        <p class="sub">${t("Excel (.xlsx), CSV, Word (.docx) yoki matn (.txt). Word/TXT uchun HEMIS formati: savollar «++++» bilan, variantlar «====» bilan ajratiladi, to‘g‘ri javob oldiga «#» qo‘yiladi. Excel/CSV: Savol | A | B | C | D | Javob (harf).")}</p>
        <div class="row" style="gap:8px;flex-wrap:wrap"><button class="btn ghost small" id="smt">⇩ ${t("Namuna (Word/TXT)")}</button><button class="btn ghost small" id="smc">⇩ ${t("Namuna (Excel/CSV)")}</button></div>
        <div class="field mt"><label for="ftf">${t("Fayl")}</label><input type="file" id="ftf" accept=".xlsx,.xlsm,.csv,.docx,.txt"></div>
        <label class="row" style="gap:8px;margin:6px 0"><input type="checkbox" id="ftrep"> ${t("Mavjud savollarni almashtirish")}</label>
        <div class="err" id="ftie"></div><div id="ftir"></div><button class="btn" id="ftup">${t("Yuklash")}</button></div>
      <div class="card"><h3>${t("Savolni qo‘lda qo‘shish")}</h3>
        <div class="field"><label for="mq">${t("Savol")}</label><textarea id="mq" rows="3" maxlength="4000"></textarea></div>
        <div id="mopts">${[0, 1, 2, 3].map(k => `<div class="row ft-mo" style="gap:8px;margin-bottom:6px"><input type="radio" name="mc" value="${k}" ${k === 0 ? "checked" : ""} aria-label="${t("To‘g‘ri javob")}"><b>${L[k]})</b><input class="mo" style="flex:1" maxlength="1000"></div>`).join("")}</div>
        <p class="muted" style="margin:0 0 8px">${t("To‘g‘ri javobni chapdagi doiracha bilan belgilang.")}</p>
        <div class="err" id="mqe"></div><button class="btn" id="mqa">${t("Qo‘shish")}</button></div></div>
      <div class="card mt"><div class="row"><h3>${t("Bankdagi savollar")} (${d.questions.length})</h3><span class="spacer"></span><input id="ftfind" placeholder="${t("Qidirish…")}" style="max-width:240px"></div><div id="ftql">${qList()}</div></div></div>
    <div id="ft_r" hidden>${ftResultsHtml(res, false)}</div>`;
  ftBindResults(res);
  const bindList = () => {
    c.querySelectorAll("[data-dq]").forEach(x => x.onclick = async () => { await api("/api/tests/questions/" + x.dataset.dq, { method: "DELETE" }); toast(t("Savol o‘chirildi")); ftEditorBank(c, bid); });
    const m = $("#ftmore"); if (m) m.onclick = () => { shown += PAGE * 3; $("#ftql").innerHTML = qList(); bindList(); };
  };
  bindList();
  $("#ftfind").oninput = e => { filter = e.target.value; shown = PAGE; $("#ftql").innerHTML = qList(); bindList(); };
  c.querySelectorAll("[data-tab]").forEach(x => x.onclick = () => {
    c.querySelectorAll("[data-tab]").forEach(y => y.classList.toggle("on", y === x));
    $("#ft_q").hidden = x.dataset.tab !== "q"; $("#ft_r").hidden = x.dataset.tab !== "r";
  });
  if (ftParam("tab") === "r") c.querySelector('[data-tab="r"]').click();
  $("#smt").onclick = () => ftSaveText(FT_SAMPLE_TXT, "test_namuna.txt", "text/plain");
  $("#smc").onclick = () => ftSaveText(FT_SAMPLE_CSV, "test_namuna.csv", "text/csv");
  $("#ftup").onclick = async () => {
    const f = $("#ftf").files[0]; if (!f) { $("#ftie").textContent = t("Faylni tanlang"); return; }
    const fd = new FormData(); fd.append("file", f);
    $("#ftup").disabled = true;
    try {
      const r = await api(`/api/tests/banks/${bid}/import?replace=${$("#ftrep").checked}`, { method: "POST", body: fd });
      toast(t("{0} ta savol yuklandi", r.added));
      if (r.errors_total) { await ftEditorBank(c, bid); $("#ftir").innerHTML = `<div class="warnbox mt">${t("{0} ta savol o‘tkazib yuborildi:", r.errors_total)}<ul>${r.errors.map(e => `<li>${esc(e)}</li>`).join("")}</ul></div>`; }
      else ftEditorBank(c, bid);
    } catch (e) { $("#ftie").textContent = e.message; $("#ftup").disabled = false; }
  };
  $("#mqa").onclick = async () => {
    const opts = [...c.querySelectorAll(".mo")].map(x => x.value);
    const ck = +c.querySelector("input[name=mc]:checked").value;
    const filled = opts.map((o, k) => [o.trim(), k]).filter(x => x[0]);
    const correct = filled.findIndex(x => x[1] === ck);
    if (correct < 0) { $("#mqe").textContent = t("To‘g‘ri javob varianti bo‘sh"); return; }
    try { await api(`/api/tests/banks/${bid}/questions`, { method: "POST", body: { text: $("#mq").value, options: filled.map(x => x[0]), correct } }); toast(t("Savol qo‘shildi")); ftEditorBank(c, bid); }
    catch (e) { $("#mqe").textContent = e.message; }
  };
  $("#ftact").onclick = async () => { try { await api(`/api/tests/banks/${bid}`, { method: "PATCH", body: { active: !b.active } }); toast(b.active ? t("Test yopildi") : t("Test talabalarga ochildi")); ftEditorBank(c, bid); } catch (e) { toast(e.message, "bad"); } };
  $("#ftdel").onclick = () => confirmBox(t("Testni o‘chirish"), t("Test ro‘yxatdan olib tashlanadi va talabalarga yopiladi. Natijalari administrator statistikasida saqlanib qoladi."), t("O‘chirish"), async () => { await api(`/api/tests/banks/${bid}`, { method: "DELETE" }); ftGo(""); });
  $("#ftset").onclick = () => modal(`<h3>${t("Sozlamalar")}</h3>${ftBankForm(b, all.groups)}<div class="err" id="fbe"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="fbok">${t("Saqlash")}</button></div>`, bg => {
    bg.querySelector("#fbok").onclick = async () => {
      const f = ftReadForm(bg); f.all_groups = !f.group_ids.length; if (!f.group_ids.length) delete f.group_ids;
      try { await api(`/api/tests/banks/${bid}`, { method: "PATCH", body: f }); bg.remove(); toast(t("Saqlandi")); ftEditorBank(c, bid); } catch (e) { bg.querySelector("#fbe").textContent = e.message; }
    };
  });
}

/* ------------------------------------------------------------ qaydnoma (vedomost) */
async function ftQaydnoma(c, bid, editor) {
  const g = ftParam("g") || "";
  const q = await api(`/api/tests/banks/${bid}/qaydnoma?group=${encodeURIComponent(g)}`);
  const b = q.bank;
  if (!g && q.groups.length === 1) { ftGo(`b=${bid}&qd=1&g=${encodeURIComponent(q.groups[0])}`); return; }
  const rows = q.students.map(x => [x.name, x.group || "", `${x.correct}/${x.total}`, fmtNum(x.ball, 1), ftScore(x.score), x.mark])
    .concat(q.absent.map(x => [x.name, x.group, t("kelmadi"), "", "", ""]));
  const m = { 5: 0, 4: 0, 3: 0, 2: 0 }; q.students.forEach(x => m[x.mark]++);
  const sig = (role, name) => `<div class="qd-sig"><b>${role}:</b><span class="qd-line"></span><span class="qd-name">${esc(name || "")}</span><small class="qd-l1">${t("(imzo)")}</small><small class="qd-l2">${t("(F.I.Sh.)")}</small></div>`;
  c.innerHTML = `<div class="row no-print mb" style="flex-wrap:wrap;gap:8px"><a class="btn ghost small" href="#/fantest?b=${bid}&tab=r">← ${t("Orqaga")}</a>
      <select id="qdg" aria-label="${t("Guruh")}"><option value="">${t("Barcha guruhlar")}</option>${q.groups.map(x => `<option ${x === g ? "selected" : ""}>${esc(x)}</option>`).join("")}</select>
      <input id="qde" placeholder="${t("Test oluvchi (F.I.Sh.)")}" value="${esc(b.examiner || "")}" style="max-width:220px">
      <input id="qdt" placeholder="${t("Fan o‘qituvchisi (F.I.Sh.)")}" value="${esc(b.teacher_name || "")}" style="max-width:220px">
      <span class="spacer"></span><button class="btn small" id="qdp">⎙ ${t("Chop etish / PDF")}</button><button class="btn ghost small" id="qdx">⇩ Excel</button></div>
    <div class="qd">
      <div class="qd-c"><b>${esc(q.institution || "")}</b></div>
      <h2 class="qd-c">${t("TEST SINOVI QAYDNOMASI")}</h2>
      <p>${t("Fan")}: <b>${esc(b.subject || "")}</b> &nbsp; ${t("Imtihon")}: <b>${esc(b.title)}</b></p>
      <p>${t("Fakultet")}: <b>${esc(q.faculty || "________")}</b> &nbsp; ${t("Yo‘nalish")}: <b>${esc(q.direction || "________")}</b></p>
      <p>${t("Kurs")}: <b>${q.course ?? "___"}</b> &nbsp; ${t("Guruh")}: <b>${esc(g || t("barcha guruhlar"))}</b> &nbsp; ${t("Sana")}: <b>${esc(q.dates.join(", ") || "____________")}</b></p>
      <table class="qd-t"><tr><th>№</th><th>${t("Talabaning familiyasi, ismi, otasining ismi")}</th><th>${t("Guruh")}</th><th>${t("To‘g‘ri javoblar")}</th><th>${t("Ball")}</th><th>${t("Foiz")}</th><th>${t("Baho")}</th><th>${t("Talaba imzosi")}</th></tr>
        ${rows.map((r, i) => `<tr><td>${i + 1}</td><td class="l">${esc(r[0])}</td><td>${esc(r[1])}</td><td>${esc(r[2])}</td><td>${r[3]}</td><td>${r[4]}</td><td>${r[5]}</td><td></td></tr>`).join("") || `<tr><td colspan="8">${t("Topilmadi")}</td></tr>`}</table>
      <p>${t("Ro‘yxatdagi talabalar")}: <b>${rows.length}</b>. ${t("Test topshirdi")}: <b>${q.students.length}</b>. ${t("O‘tdi")}: <b>${q.students.filter(x => x.passed).length}</b>. ${t("Baholar")}: «5» – ${m[5]}, «4» – ${m[4]}, «3» – ${m[3]}, «2» – ${m[2]}.</p>
      <div id="qdsig">${sig(t("Test oluvchi"), b.examiner)}${sig(t("Fan o‘qituvchisi"), b.teacher_name)}${sig(t("Kafedra mudiri"), "")}</div>
    </div>`;
  $("#qdg").onchange = e => ftGo(`b=${bid}&qd=1&g=${encodeURIComponent(e.target.value)}`);
  const names = async () => {
    b.examiner = $("#qde").value.trim(); b.teacher_name = $("#qdt").value.trim();
    $("#qdsig").innerHTML = sig(t("Test oluvchi"), b.examiner) + sig(t("Fan o‘qituvchisi"), b.teacher_name) + sig(t("Kafedra mudiri"), "");
    if (editor) { try { await api(`/api/tests/banks/${bid}`, { method: "PATCH", body: { examiner: b.examiner, teacher_name: b.teacher_name } }); } catch (e) { toast(e.message, "bad"); } }
  };
  $("#qde").onchange = names; $("#qdt").onchange = names;
  $("#qdp").onclick = () => window.print();
  $("#qdx").onclick = () => download(`/api/tests/banks/${bid}/qaydnoma?fmt=xlsx&group=${encodeURIComponent(g)}`, `qaydnoma_${(g || "barcha").replace(/[\\/:*?"<>|]/g, "_")}.xlsx`);
}

/* ------------------------------------------------------------ o‘qituvchi */
async function ftTeacher(c, bid) {
  if (bid) {
    const d = await api(`/api/tests/banks/${bid}/results`);
    c.innerHTML = `<div class="row mb"><a href="#/fantest" class="btn ghost small">← ${t("Testlar ro‘yxati")}</a></div><h2 style="margin:0 0 4px">${esc(d.bank.title)}</h2><p class="muted">${esc(d.bank.subject || "")} · ${t("faqat sizning guruhlaringiz")}</p>${ftResultsHtml(d, true)}`;
    ftBindResults(d);
    return;
  }
  const d = await api("/api/tests/teacher");
  c.innerHTML = d.banks.length ? `<div class="card"><div class="tbl-wrap"><table class="t"><tr><th>${t("Test")}</th><th>${t("Fan")}</th><th class="num">${t("Talabaga")}</th><th>${t("Holat")}</th><th></th></tr>
    ${d.banks.map(b => `<tr><td><b>${esc(b.title)}</b></td><td>${esc(b.subject || "")}</td><td class="num">${b.per_attempt}</td><td>${b.active ? t("ochiq") : t("yopiq")}</td><td><a class="btn ghost small" href="#/fantest?b=${b.id}">${t("Natijalar")}</a></td></tr>`).join("")}</table></div></div>`
    : `<div class="card"><h3>${t("Hali test yo‘q")}</h3><p class="sub">${t("Testlarni rahbariyat yuklaydi. Yuklangach guruhlaringiz natijalari shu yerda ko‘rinadi.")}</p></div>`;
}

/* ------------------------------------------------------------ talaba */
let ftTimer = null;
async function ftStudentList(c) {
  const d = await api("/api/tests/student");
  c.innerHTML = d.tests.length ? `<div class="grid g2">${d.tests.map(x => {
    const left = x.max_attempts - x.used, best = x.attempts.reduce((m, a) => a.score > (m ? m.score : -1) ? a : m, null);
    return `<div class="card"><h3>${esc(x.title)}</h3><p class="sub">${esc(x.subject || "")}</p>
      <p>${t("{0} ta savol", x.questions)} · ${x.time_min ? t("{0} daqiqa", x.time_min) : t("vaqt cheklanmagan")} · ${t("o‘tish chegarasi {0}%", x.pass_pct)}</p>
      ${best ? `<p>${t("Eng yaxshi natija")}: <b>${ftScore(best.score)}</b> (${best.correct}/${best.total}) ${ftMark(best.mark)}</p>` : ""}
      ${x.attempts.map(a => `<a class="chip" href="#/fantest?a=${a.id}">${fdate(a.finished_at)} · ${ftScore(a.score)}</a>`).join("")}
      <div class="row mt">${x.open_attempt ? `<a class="btn" href="#/fantest?a=${x.open_attempt}">${t("Davom ettirish")}</a>` : left > 0 ? `<button class="btn" data-start="${x.id}">${t("Testni boshlash")}</button>` : `<span class="muted">${t("Urinishlar soni tugagan")}</span>`}
      <span class="spacer"></span><span class="muted">${t("urinishlar: {0}/{1}", x.used, x.max_attempts)}</span></div></div>`;
  }).join("")}</div>` : `<div class="card"><h3>${t("Hozircha ochiq test yo‘q")}</h3><p class="sub">${t("Test ochilganda shu yerda ko‘rinadi.")}</p></div>`;
  c.querySelectorAll("[data-start]").forEach(b => b.onclick = () => {
    const x = d.tests.find(y => y.id === +b.dataset.start);
    confirmBox(t("Testni boshlash"), (x.time_min ? t("Sizda {0} daqiqa bo‘ladi. Vaqt tugaganda test avtomatik yakunlanadi.", x.time_min) + " " : "") + t("Javoblaringiz avtomatik saqlanadi, sahifa yopilsa ham davom ettirish mumkin."), t("Boshlash"), async () => {
      const v = await api(`/api/tests/${x.id}/start`, { method: "POST" }); ftGo("a=" + v.id);
    }, false);
  });
}

async function ftAttempt(c, aid) {
  let v = await api("/api/tests/attempts/" + aid);
  const L = "ABCDEFGH";
  if (v.finished) return ftReview(c, v);
  const skew = Date.parse(v.server_time) - Date.now();
  const ans = v.answers.slice();
  let saveT = null, done = false;
  const save = async final => {
    clearTimeout(saveT);
    const r = await api(`/api/tests/attempts/${aid}/answers`, { method: "POST", body: { answers: ans, final } });
    if (r.finished) { done = true; clearInterval(ftTimer); ftReview(c, r); }
  };
  c.innerHTML = `<div class="ft-top"><b>${esc(v.bank.title)}</b><span class="spacer"></span><span id="ftprog"></span><span id="fttime" class="ft-time"></span></div>
    ${v.questions.map((q, i) => `<div class="card ft-q mt" id="q${i}"><div class="ft-n">${i + 1}/${v.questions.length}</div><b>${esc(q.text)}</b>
      <div class="ft-choices">${q.options.map((o, k) => `<label class="ft-ch"><input type="radio" name="q${i}" value="${k}" ${ans[i] === k ? "checked" : ""}><span>${L[k]})</span> ${esc(o)}</label>`).join("")}</div></div>`).join("")}
    <div class="card mt"><div class="row"><span class="muted" id="ftleft"></span><span class="spacer"></span><button class="btn" id="ftfin">${t("Testni yakunlash")}</button></div></div>`;
  const prog = () => { const n = ans.filter(x => x != null).length; $("#ftprog").textContent = t("javob berildi: {0}/{1}", n, ans.length); $("#ftleft").textContent = n < ans.length ? t("{0} ta savolga javob berilmagan", ans.length - n) : t("Barcha savollarga javob berildi"); };
  prog();
  c.querySelectorAll(".ft-ch input").forEach(r => r.onchange = () => {
    ans[+r.name.slice(1)] = +r.value; prog();
    clearTimeout(saveT); saveT = setTimeout(() => save(false).catch(() => {}), 800);
  });
  $("#ftfin").onclick = () => {
    const miss = ans.filter(x => x == null).length;
    confirmBox(t("Testni yakunlash"), (miss ? t("{0} ta savolga javob berilmagan.", miss) + " " : "") + t("Yakunlangandan keyin javoblarni o‘zgartirib bo‘lmaydi."), t("Yakunlash"), () => save(true), false);
  };
  clearInterval(ftTimer);
  if (v.deadline) {
    const end = Date.parse(v.deadline);
    const tick = () => {
      if (!document.body.contains($("#fttime"))) { clearInterval(ftTimer); return; }
      const s = Math.max(0, Math.round((end - Date.now() - skew) / 1000));
      $("#fttime").textContent = "⏱ " + Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
      $("#fttime").classList.toggle("low", s < 60);
      if (s <= 0 && !done) { done = true; clearInterval(ftTimer); toast(t("Vaqt tugadi – test yakunlandi")); save(true).catch(e => toast(e.message, "bad")); }
    };
    tick(); ftTimer = setInterval(tick, 1000);
  }
}

function ftReview(c, v) {
  const L = "ABCDEFGH";
  window.scrollTo(0, 0); document.querySelectorAll(".content,.main").forEach(e => { e.scrollTop = 0; });
  c.innerHTML = `<div class="row mb"><a href="#/fantest" class="btn ghost small">← ${t("Testlar ro‘yxati")}</a><span class="spacer"></span><button class="btn ghost small" id="ftizoh">✎ ${t("Natijaga izoh / e’tiroz yozish")}</button></div>
    <div class="card"><div class="hero" style="gap:24px;flex-wrap:wrap"><div><div class="muted">${esc(v.bank.title)}</div><div class="big">${ftScore(v.score)}</div>
      <div>${t("To‘g‘ri javoblar")}: <b>${v.correct}/${v.total}</b> · ${t("Baho")}: ${ftMark(v.mark)}</div>
      <div class="explain ${v.passed ? "good" : "crit"} mt">${v.passed ? t("Tabriklaymiz! Siz testdan o‘tdingiz.") : t("Afsuski, o‘tish chegarasiga ({0}%) yetmadi.", v.bank.pass_pct)}</div></div></div></div>
    ${v.show_answers ? `<h3 class="mt">${t("Javoblar tahlili")}</h3>${v.questions.map((q, i) => {
      const a = v.answers[i], ok = a === q.correct;
      return `<div class="card ft-q mt ${ok ? "ok" : "bad"}"><div class="ft-n">${i + 1}. ${ok ? "✓ " + t("to‘g‘ri") : a == null ? "– " + t("javob berilmagan") : "✕ " + t("noto‘g‘ri")}</div><b>${esc(q.text)}</b>
        <ol class="ft-opts">${q.options.map((o, k) => `<li class="${k === q.correct ? "ok" : k === a ? "bad" : ""}"><span>${L[k]})</span> ${esc(o)}${k === q.correct ? " ✓" : k === a ? " ✕" : ""}</li>`).join("")}</ol>
        <button class="btn ghost small" data-qiz="${i + 1}">✎ ${t("Shu savol bo‘yicha e’tiroz")}</button></div>`;
    }).join("")}` : `<p class="muted mt">${t("To‘g‘ri javoblar ko‘rsatilmaydi (o‘qituvchi sozlamasi).")}</p>`}`;
  if (window.testAppealModal) {
    $("#ftizoh").onclick = () => testAppealModal(v.id);
    c.querySelectorAll("[data-qiz]").forEach(b => b.onclick = () => testAppealModal(v.id, +b.dataset.qiz));
  } else $("#ftizoh").hidden = true;
}

PAGES.fantest = async c => {
  clearInterval(ftTimer);
  const r = ST.me.role, b = ftParam("b"), a = ftParam("a");
  if (r === "talaba") return a ? ftAttempt(c, +a) : ftStudentList(c);
  if (b && ftParam("qd")) return ftQaydnoma(c, +b, true);
  return b ? ftEditorBank(c, +b) : ftEditorList(c);
};

/* ------------------------------------------------------------ administrator: statistika */
PAGES.statistika = async c => {
  const d = await api("/api/admin/test-stats"), T = d.total, RL = ROLE();
  const stc = { open: `<span class="lvl yuqori">${t("ochiq")}</span>`, closed: `<span class="lvl na">${t("yopiq")}</span>`, deleted: `<span class="lvl past">${t("o‘chirilgan")}</span>` };
  c.innerHTML = `<div class="row mb"><p class="muted" style="margin:0">${t("Barcha fan testlari natijalari va o‘qituvchilar faolligi. O‘qituvchi testni o‘chirsa ham natijalari shu yerda saqlanib qoladi.")}</p><span class="spacer"></span><button class="btn small" id="stx">⇩ Excel</button></div>
    <div class="grid g4">${kpi(t("Testlar (jami)"), T.banks, t("ochiq: {0}, o‘chirilgan: {1}", T.active, T.deleted))}${kpi(t("Test topshirgan talabalar"), T.students, t("urinishlar: {0}", T.attempts))}
      ${kpi(t("O‘rtacha natija"), ftScore(T.avg), t("o‘tganlar: {0}", T.pass == null ? "—" : fmtNum(T.pass, 1) + "%"))}${kpi(t("Faol o‘qituvchilar (30 kun)"), T.teachers, t("savollar bankida: {0}", T.questions))}</div>
    <div class="card mt"><h3>${t("O‘qituvchilar faolligi")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("F.I.Sh.")}</th><th>${t("Rol")}</th><th>${t("Oxirgi kirish")}</th><th class="num">${t("Kirishlar (30 kun)")}</th><th class="num">${t("Testlar")}</th><th class="num">${t("Savollar")}</th><th class="num">${t("Talabalar")}</th><th class="num">${t("O‘rtacha")}</th><th>${t("Oxirgi faollik")}</th></tr>
      ${d.teachers.map(x => `<tr><td><b>${esc(x.name)}</b><div class="muted">${esc(x.login)}</div></td><td>${RL[x.role]}</td><td class="muted">${esc(x.last_login || "—")}</td><td class="num">${x.logins30}</td><td class="num">${x.tests}</td><td class="num">${x.questions}</td><td class="num">${x.students}</td><td class="num">${ftScore(x.avg)}</td><td class="muted">${esc(x.last_activity || "—")}</td></tr>`).join("") || `<tr><td colspan="9" class="muted">${t("Topilmadi")}</td></tr>`}</table></div></div>
    <div class="grid g32 mt"><div class="card"><h3>${t("Barcha testlar")}</h3><div class="tbl-wrap"><table class="t"><tr><th>${t("Test")}</th><th>${t("Muallif")}</th><th>${t("Holat")}</th><th class="num">${t("Savollar")}</th><th class="num">${t("Talabalar")}</th><th class="num">${t("O‘rtacha")}</th><th></th></tr>
      ${d.banks.map(b => `<tr><td><b>${esc(b.title)}</b><div class="muted">${esc(b.subject || "")} · ${esc(b.created_at)}</div></td><td>${esc(b.author)}</td><td>${stc[b.status]}</td><td class="num">${b.questions}</td><td class="num">${b.students}</td><td class="num">${ftScore(b.avg)}</td><td><a class="btn ghost small" href="#/fantest?b=${b.id}&tab=r">${t("Natijalar")}</a></td></tr>`).join("") || `<tr><td colspan="7" class="muted">${t("Hali test yo‘q")}</td></tr>`}</table></div></div>
      <div class="card"><h3>${t("Oylar bo‘yicha")}</h3>
        <div class="tbl-wrap"><table class="t"><tr><th>${t("Oy")}</th><th class="num">${t("Urinishlar")}</th><th class="num">${t("O‘rtacha")}</th></tr>${d.months.map(m => `<tr><td>${esc(m.month)}</td><td class="num">${m.attempts}</td><td class="num">${ftScore(m.avg)}</td></tr>`).join("")}</table></div></div></div>`;
  $("#stx").onclick = () => download("/api/admin/test-stats?fmt=xlsx", "RaqamEtika_statistika.xlsx");
};

/* ------------------------------------------------------------ talabalar ro‘yxati (HEMIS) */
PAGES.talabalar = async c => {
  const g = ftParam("g") || "", q = ftParam("q") || "";
  const d = await api(`/api/roster?group=${encodeURIComponent(g)}&q=${encodeURIComponent(q)}`);
  c.innerHTML = `<div class="grid g23"><div class="card"><h3>${t("HEMIS’dan yuklash")}</h3>
      <p class="sub">${t("HEMIS → Talabalar → Excel’ga eksport qilingan faylni yuklang. Fayldan faqat Talaba ID, ism, kurs, fakultet, guruh, mutaxassislik, ta’lim shakli va tili olinadi. Pasport, tug‘ilgan sana, millat, manzil kabi ma’lumotlar saqlanmaydi (T3). Talaba ID psevdonimga aylantiriladi (T2).")}</p>
      <div class="field"><label for="rsf">${t("Fayl")}</label><input type="file" id="rsf" accept=".xlsx,.xlsm,.csv"></div>
      <div class="field"><label for="rso">${t("Faqat shu hududdagi talabalar (viloyat, fakultet yoki guruh nomidagi so‘z; bo‘sh – hammasi)")}</label><input id="rso" value="" maxlength="60"></div>
      <div class="err" id="rse"></div><div id="rsr"></div><button class="btn" id="rsu">${t("Yuklash")}</button>
      <h3 style="margin-top:24px;padding-top:18px;border-top:1px solid var(--line,#e5e7eb)">${t("Google Sheets’dan olish")}</h3>
      <p class="sub">${t("Jadval faqat o‘qiladi, unga hech narsa yozilmaydi. Asosiy jadvaldagi «Ro‘yxat havolasi» ustunidagi koordinator jadvallari ham o‘qiladi. Faqat Talaba ID, F.I.Sh. va guruh olinadi; telefon raqamlari olinmaydi. Jadval «Havolaga ega har kim – ko‘ruvchi» qilib ulashilgan bo‘lishi kerak.")}</p>
      <div class="field"><label for="rgu">${t("Google Sheets havolasi")}</label><input id="rgu" value="${esc(d.gsheet || "")}" maxlength="500" placeholder="https://docs.google.com/spreadsheets/d/…"></div>
      <div class="field"><label for="rgp">${t("Faqat Talaba ID shu raqam bilan boshlanganlar (Navoiy filiali – 508; HEMIS ro‘yxatidagilar har doim olinadi)")}</label><input id="rgp" value="${esc(d.gsheet ? d.gsheet_prefix : "508")}" maxlength="60"></div>
      <div class="err" id="rge"></div><div class="row" style="gap:8px"><button class="btn" id="rgb">${t("Jadvaldan o‘qish")}</button>${d.gsheet ? `<button class="btn ghost" id="rgr">${t("Yangilash")}</button>` : ""}</div></div>
    <div class="card"><h3>${t("Umumiy")}</h3>
      <div class="grid g2" style="gap:10px">${kpi(t("Talabalar"), fmtNum(d.total, 0), d.updated ? t("yangilangan: {0}", fdate(d.updated)) : t("ro‘yxat yuklanmagan"))}${kpi(t("Guruhlar"), d.groups.length, t("ro‘yxatdan o‘tganlar: {0}", d.groups.reduce((a, x) => a + x.registered, 0)))}</div>
      <div class="tbl-wrap mt"><table class="t"><tr><th>${t("Fakultet")}</th><th class="num">${t("Talabalar")}</th></tr>${d.faculties.map(f => `<tr><td>${esc(f.name || "—")}</td><td class="num">${f.n}</td></tr>`).join("")}</table></div>
      <p class="muted">${t("Ro‘yxat yuklangach, talaba ro‘yxatdan o‘tishda o‘z Talaba ID’sini kiritadi: ismi va guruhi avtomatik qo‘yiladi, ro‘yxatda yo‘q ID qabul qilinmaydi.")}</p></div></div>
    <div class="card mt"><div class="row" style="flex-wrap:wrap;gap:8px"><h3 style="margin:0">${t("Talabalar")}</h3><span class="spacer"></span>
      <select id="rsg" aria-label="${t("Guruh")}"><option value="">${t("Barcha guruhlar")}</option>${d.groups.map(x => `<option ${x.name === g ? "selected" : ""} value="${esc(x.name)}">${esc(x.name)} (${x.n})</option>`).join("")}</select>
      <input id="rsq" placeholder="${t("F.I.Sh. bo‘yicha qidirish")}" value="${esc(q)}" style="max-width:220px"></div>
      <div class="tbl-wrap mt"><table class="t"><tr><th>№</th><th>${t("F.I.Sh.")}</th><th>${t("Fakultet")}</th><th>${t("Mutaxassislik")}</th><th class="num">${t("Kurs")}</th><th>${t("Guruh")}</th><th>${t("Ta’lim shakli")}</th><th>${t("Ta’lim tili")}</th><th>${t("Platformada")}</th></tr>
      ${d.rows.map((r, i) => `<tr><td class="num">${i + 1}</td><td><b>${esc(r.full_name)}</b></td><td>${esc(r.faculty || "")}</td><td>${esc(r.direction || "")}</td><td class="num">${r.course ?? ""}</td><td>${esc(r.grp || "")}</td><td>${esc(r.edu_form || "")}</td><td>${esc(r.edu_lang || "")}</td><td>${r.registered ? "✓" : ""}</td></tr>`).join("") || `<tr><td colspan="9" class="muted">${t("Topilmadi")}</td></tr>`}</table></div>
      ${d.rows.length >= 300 ? `<p class="muted">${t("Birinchi 300 ta ko‘rsatildi – guruh yoki ism bo‘yicha saralang.")}</p>` : ""}</div>`;
  const go = () => { location.hash = `#/talabalar?g=${encodeURIComponent($("#rsg").value)}&q=${encodeURIComponent($("#rsq").value.trim())}`; };
  $("#rsg").onchange = go; $("#rsq").onchange = go;
  $("#rsu").onclick = async () => {
    const f = $("#rsf").files[0]; if (!f) { $("#rse").textContent = t("Faylni tanlang"); return; }
    const fd = new FormData(); fd.append("file", f); $("#rsu").disabled = true; $("#rse").textContent = ""; $("#rsr").innerHTML = `<p class="muted">${t("Yuklanmoqda…")}</p>`;
    try { const r = await api("/api/roster/import?only=" + encodeURIComponent($("#rso").value.trim()), { method: "POST", body: fd }); toast(t("Ro‘yxat saqlandi: {0} ta yangi, {1} ta yangilandi", r.added, r.updated) + (r.filtered ? " · " + t("{0} ta boshqa hudud talabasi olinmadi", r.filtered) : "")); PAGES.talabalar(c); }
    catch (e) { $("#rse").textContent = e.message; $("#rsr").innerHTML = ""; $("#rsu").disabled = false; }
  };
  const gs = async body => {
    $("#rge").textContent = ""; $("#rgb").disabled = true; $("#rge").innerHTML = `<span class="muted">${t("Google jadval o‘qilmoqda…")}</span>`;
    try {
      const r = await api("/api/roster/gsheet", { method: "POST", body });
      toast(t("Ro‘yxat saqlandi: {0} ta yangi, {1} ta yangilandi", r.added, r.updated) + " · " + t("{0} ta jadval o‘qildi", r.files) + (r.filtered ? " · " + t("{0} ta boshqa filial talabasi olinmadi", r.filtered) : ""));
      PAGES.talabalar(c);
    } catch (e) { $("#rge").textContent = e.message; $("#rgb").disabled = false; }
  };
  $("#rgb").onclick = () => { const url = $("#rgu").value.trim(); if (!url) { $("#rge").textContent = t("Google Sheets havolasini kiriting"); return; } gs({ url, id_prefix: $("#rgp").value.trim() }); };
  if ($("#rgr")) $("#rgr").onclick = () => gs({});
};
