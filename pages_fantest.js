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
    ${teacher && d.students ? `<div class="card mt"><div class="row"><h3>${t("Talabalar natijalari")}</h3><span class="spacer"></span><button class="btn ghost small" id="ftcsv">⇩ CSV</button></div>
      <div class="tbl-wrap"><table class="t"><tr><th>${t("F.I.Sh.")}</th><th>${t("Guruh")}</th><th class="num">${t("To‘g‘ri")}</th><th class="num">${t("Natija")}</th><th class="num">${t("Baho")}</th><th>${t("Sana")}</th></tr>
      ${d.students.map(r => `<tr><td>${esc(r.name)}</td><td>${esc(r.group || "—")}</td><td class="num">${r.correct}/${r.total}</td><td class="num">${ftScore(r.score)}</td><td class="num">${ftMark(r.mark)}</td><td class="muted">${fdate(r.finished_at)}</td></tr>`).join("")}</table></div></div>` : ""}
    ${!teacher ? `<p class="muted mt">${t("Rahbariyat faqat guruhlar bo‘yicha umumlashgan natijalarni ko‘radi (T4). Talabalar ro‘yxati faqat o‘z guruhi o‘qituvchisiga ko‘rinadi.")}</p>` : ""}`;
}

function ftCsv(d) {
  const rows = [[t("F.I.Sh."), t("Guruh"), t("To‘g‘ri"), t("Savollar"), t("Natija"), t("Baho"), t("Sana")]]
    .concat(d.students.map(r => [r.name, r.group || "", r.correct, r.total, r.score, r.mark, fdate(r.finished_at)]));
  const csv = "﻿" + rows.map(r => r.map(x => `"${String(x).replace(/"/g, '""')}"`).join(";")).join("\r\n");
  const b = new Blob([csv], { type: "text/csv" }), fn = `${d.bank.title}_natijalar.csv`.replace(/[\\/:*?"<>|]/g, "_");
  if (window.RE_SAVE) return window.RE_SAVE(b, fn);
  const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = fn; document.body.appendChild(a); a.click(); a.remove();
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
  b = b || { per_attempt: 25, time_min: 30, pass_pct: 56, max_attempts: 1, show_answers: 1 };
  const sel = new Set(b.group_ids || []);
  return `<div class="field"><label for="fb_t">${t("Test nomi")}</label><input id="fb_t" maxlength="200" value="${esc(b.title || "")}"></div>
    <div class="field"><label for="fb_s">${t("Fan")}</label><input id="fb_s" maxlength="200" value="${esc(b.subject || "")}"></div>
    <div class="grid g2" style="gap:10px"><div class="field"><label for="fb_n">${t("Har bir talabaga savollar soni")}</label><input id="fb_n" type="number" min="1" max="500" value="${b.per_attempt}"></div>
    <div class="field"><label for="fb_m">${t("Vaqt (daqiqa, 0 – cheklanmagan)")}</label><input id="fb_m" type="number" min="0" max="600" value="${b.time_min}"></div>
    <div class="field"><label for="fb_p">${t("O‘tish chegarasi, %")}</label><input id="fb_p" type="number" min="0" max="100" value="${b.pass_pct}"></div>
    <div class="field"><label for="fb_a">${t("Urinishlar soni")}</label><input id="fb_a" type="number" min="1" max="20" value="${b.max_attempts}"></div></div>
    <label class="row" style="gap:8px;margin:6px 0"><input type="checkbox" id="fb_sa" ${b.show_answers ? "checked" : ""}> ${t("Yakunlagach talabaga to‘g‘ri javoblarni ko‘rsatish")}</label>
    <div class="field"><label for="fb_g">${t("Qaysi guruhlar uchun (hech biri tanlanmasa – barcha talabalar)")}</label><select id="fb_g" multiple size="${Math.min(6, Math.max(3, groups.length))}">${groups.map(g => `<option value="${g.id}" ${sel.has(g.id) ? "selected" : ""}>${esc(g.name)}</option>`).join("")}</select></div>`;
}
const ftReadForm = bg => ({
  title: bg.querySelector("#fb_t").value.trim(), subject: bg.querySelector("#fb_s").value.trim() || null,
  per_attempt: +bg.querySelector("#fb_n").value, time_min: +bg.querySelector("#fb_m").value, pass_pct: +bg.querySelector("#fb_p").value,
  max_attempts: +bg.querySelector("#fb_a").value, show_answers: bg.querySelector("#fb_sa").checked,
  group_ids: [...bg.querySelector("#fb_g").selectedOptions].map(o => +o.value),
});

async function ftEditorList(c) {
  const d = await api("/api/tests/banks");
  c.innerHTML = `<div class="note mb">${t("Savollar bankini yuklang (masalan, 250 ta savol), har bir talabaga undan tasodifiy savollar (masalan, 25 ta) beriladi, variantlar tartibi ham aralashtiriladi. Platforma javoblarni avtomatik tekshiradi va 5 ballik baho qo‘yadi.")}</div>
    <div class="row mb"><span class="spacer"></span><button class="btn" id="ftnew">＋ ${t("Yangi test")}</button></div>
    ${d.banks.length ? `<div class="card"><div class="tbl-wrap"><table class="t"><tr><th>${t("Test")}</th><th>${t("Fan")}</th><th class="num">${t("Bankda")}</th><th class="num">${t("Talabaga")}</th><th class="num">${t("Vaqt")}</th><th>${t("Holat")}</th><th class="num">${t("Topshirganlar")}</th><th class="num">${t("O‘rtacha")}</th><th></th></tr>
      ${d.banks.map(b => `<tr><td><a href="#/fantest?b=${b.id}"><b>${esc(b.title)}</b></a></td><td>${esc(b.subject || "")}</td><td class="num">${b.questions}</td><td class="num">${b.per_attempt}</td><td class="num">${b.time_min ? b.time_min + " " + t("daq.") : "∞"}</td>
        <td>${b.active ? `<span class="lvl yuqori">${t("ochiq")}</span>` : `<span class="lvl na">${t("yopiq")}</span>`}</td><td class="num">${b.attempts}</td><td class="num">${ftScore(b.avg)}</td><td><a class="btn ghost small" href="#/fantest?b=${b.id}">${t("Ochish")}</a></td></tr>`).join("")}</table></div></div>`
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
  $("#ftdel").onclick = () => confirmBox(t("Testni o‘chirish"), t("Test, uning barcha savollari va talabalar natijalari o‘chiriladi. Bu amalni qaytarib bo‘lmaydi."), t("O‘chirish"), async () => { await api(`/api/tests/banks/${bid}`, { method: "DELETE" }); ftGo(""); });
  $("#ftset").onclick = () => modal(`<h3>${t("Sozlamalar")}</h3>${ftBankForm(b, all.groups)}<div class="err" id="fbe"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="fbok">${t("Saqlash")}</button></div>`, bg => {
    bg.querySelector("#fbok").onclick = async () => {
      const f = ftReadForm(bg); f.all_groups = !f.group_ids.length; if (!f.group_ids.length) delete f.group_ids;
      try { await api(`/api/tests/banks/${bid}`, { method: "PATCH", body: f }); bg.remove(); toast(t("Saqlandi")); ftEditorBank(c, bid); } catch (e) { bg.querySelector("#fbe").textContent = e.message; }
    };
  });
}

/* ------------------------------------------------------------ o‘qituvchi */
async function ftTeacher(c, bid) {
  if (bid) {
    const d = await api(`/api/tests/banks/${bid}/results`);
    c.innerHTML = `<div class="row mb"><a href="#/fantest" class="btn ghost small">← ${t("Testlar ro‘yxati")}</a></div><h2 style="margin:0 0 4px">${esc(d.bank.title)}</h2><p class="muted">${esc(d.bank.subject || "")} · ${t("faqat sizning guruhlaringiz")}</p>${ftResultsHtml(d, true)}`;
    const b = $("#ftcsv"); if (b) b.onclick = () => ftCsv(d);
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
  c.innerHTML = `<div class="row mb"><a href="#/fantest" class="btn ghost small">← ${t("Testlar ro‘yxati")}</a></div>
    <div class="card"><div class="hero" style="gap:24px;flex-wrap:wrap"><div><div class="muted">${esc(v.bank.title)}</div><div class="big">${ftScore(v.score)}</div>
      <div>${t("To‘g‘ri javoblar")}: <b>${v.correct}/${v.total}</b> · ${t("Baho")}: ${ftMark(v.mark)}</div>
      <div class="explain ${v.passed ? "good" : "crit"} mt">${v.passed ? t("Tabriklaymiz! Siz testdan o‘tdingiz.") : t("Afsuski, o‘tish chegarasiga ({0}%) yetmadi.", v.bank.pass_pct)}</div></div></div></div>
    ${v.show_answers ? `<h3 class="mt">${t("Javoblar tahlili")}</h3>${v.questions.map((q, i) => {
      const a = v.answers[i], ok = a === q.correct;
      return `<div class="card ft-q mt ${ok ? "ok" : "bad"}"><div class="ft-n">${i + 1}. ${ok ? "✓ " + t("to‘g‘ri") : a == null ? "– " + t("javob berilmagan") : "✕ " + t("noto‘g‘ri")}</div><b>${esc(q.text)}</b>
        <ol class="ft-opts">${q.options.map((o, k) => `<li class="${k === q.correct ? "ok" : k === a ? "bad" : ""}"><span>${L[k]})</span> ${esc(o)}${k === q.correct ? " ✓" : k === a ? " ✕" : ""}</li>`).join("")}</ol></div>`;
    }).join("")}` : `<p class="muted mt">${t("To‘g‘ri javoblar ko‘rsatilmaydi (o‘qituvchi sozlamasi).")}</p>`}`;
}

PAGES.fantest = async c => {
  clearInterval(ftTimer);
  const r = ST.me.role, b = ftParam("b"), a = ftParam("a");
  if (r === "talaba") return a ? ftAttempt(c, +a) : ftStudentList(c);
  if (r === "oqituvchi") return ftTeacher(c, b && +b);
  return b ? ftEditorBank(c, +b) : ftEditorList(c);
};
