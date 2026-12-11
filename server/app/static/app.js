/* RaqamEtika – veb-interfeys yadrosi: API, sessiya, menyu, marshrutlash, umumiy yordamchilar.
   Sahifalar: pages_talaba.js, pages_oqituvchi.js, pages_rahbariyat.js, pages_admin.js, pages_umumiy.js */
"use strict";
const { esc } = Charts;
const $ = s => document.querySelector(s);
const ST = { me: null, meta: null, period: null };
const PAGES = {};

/* ---------------------------------------------------------------- darajalar va formatlash */
const LVI = { yuqori: "▲", orta: "●", past: "▼", na: "–" };
const LVN = () => ({ yuqori: t("Yuqori"), orta: t("O‘rta"), past: t("Past"), na: t("Yetarli emas") });
/* II bob, 2.2.3-jadval: darajalar tavsifi */
const LVD = () => ({
  yuqori: t("Raqamli etika tamoyillarini yaxshi biladi va amalda qo‘llaydi"),
  orta: t("Asosiy qoidalarni biladi, ammo ayrim kamchiliklarga ega"),
  past: t("Raqamli etika bo‘yicha bilim va ko‘nikmalari yetarli emas"),
  na: t("Hisoblash uchun ma’lumot yetarli emas"),
});
const ROLE = () => ({ talaba: t("Talaba"), oqituvchi: t("O‘qituvchi"), rahbariyat: t("Rahbariyat"), admin: t("Administrator") });
const SIG = () => ({ yangi: t("Yangi"), korib_chiqilmoqda: t("Ko‘rib chiqilmoqda"), yopildi: t("Yopildi") });
const lvl = v => v == null ? "na" : v >= .75 ? "yuqori" : v >= .5 ? "orta" : "past";
const badge = v => { const l = typeof v === "string" ? v : lvl(v); return `<span class="lvl ${l}">${LVI[l]} ${LVN()[l]}</span>`; };
const pshort = k => `I${k}. ${ST.meta.principles[k - 1].short}`;
const pct = v => v == null ? "—" : Math.round(v * 100) + "%";
const fx = (v, d = 2) => fmtNum(v, d);
const fp = p => p == null ? "—" : p < .001 ? "< " + fmtNum(.001, 3) : fmtNum(p, 3);
const fpe = p => p == null ? "= —" : p < .001 ? "< " + fmtNum(.001, 3) : "= " + fmtNum(p, 3);
const info = s => `<span class="info" tabindex="0" data-tip="${esc(s)}">?</span>`;
const kpi = (l, v, d, tip) => `<div class="card kpi"><div class="l">${l}${tip ? info(tip) : ""}</div><div class="v">${v}</div><div class="d">${d || ""}</div></div>`;
const shortP = s => s.replace(/ o‘quv yili,?/, "");
const fdate = s => {  // server vaqti (UTC) foydalanuvchining mahalliy vaqtiga o‘giriladi
  if (!s) return "";
  if (/(Z|[+-]\d\d:\d\d)$/.test(s)) { const d = new Date(s); if (!isNaN(d)) { const p = n => String(n).padStart(2, "0"); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`; } }
  return s.replace("T", " ").slice(0, 16);
};
const pnames = () => ST.meta.principles.map(p => p.code + ". " + p.short);

/* ---------------------------------------------------------------- API */
async function api(path, opts = {}) {
  const o = { method: opts.method || "GET", headers: { "X-RE": "1", "X-Lang": LANG }, credentials: "same-origin" };
  if (opts.body instanceof FormData) o.body = opts.body;
  else if (opts.body !== undefined) { o.body = JSON.stringify(opts.body); o.headers["Content-Type"] = "application/json"; }
  let r;
  try { r = await fetch(path, o); } catch { throw new Error(t("Server bilan aloqa yo‘q. Dastur ishga tushirilganini tekshiring.")); }
  if (r.status === 401 && !path.includes("/auth/")) { ST.me = null; renderLogin(); throw new Error(t("Sessiya tugadi, qayta kiring")); }
  const ct = r.headers.get("content-type") || "";
  const data = ct.includes("json") ? await r.json() : await r.blob();
  if (!r.ok) {
    const d = data && data.detail;
    throw new Error(typeof d === "string" ? d : Array.isArray(d) ? d.map(x => x.msg).join("; ") : r.statusText);
  }
  return data;
}
function toast(msg, kind) {
  const el = document.createElement("div"); el.className = "toast" + (kind ? " " + kind : ""); el.setAttribute("role", "status");
  el.textContent = msg; document.body.appendChild(el); setTimeout(() => el.remove(), 3600);
}
function modal(html, onMount) {
  const bg = document.createElement("div"); bg.className = "modal-bg";
  bg.innerHTML = `<div class="modal" role="dialog" aria-modal="true">${html}</div>`;
  bg.addEventListener("click", e => { if (e.target === bg || e.target.closest("[data-close]")) bg.remove(); });
  document.addEventListener("keydown", function k(e) { if (e.key === "Escape") { bg.remove(); document.removeEventListener("keydown", k); } });
  document.body.appendChild(bg); onMount && onMount(bg);
  const f = bg.querySelector("input,textarea,select"); f && f.focus();
  return bg;
}
function confirmBox(title, text, okLabel, onOk, danger = true) {
  modal(`<h3>${esc(title)}</h3><p>${esc(text)}</p><div class="err" id="cbe"></div><div class="row"><span class="spacer"></span>
    <button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn ${danger ? "danger" : ""}" id="cbok">${esc(okLabel)}</button></div>`, bg => {
    bg.querySelector("#cbok").onclick = async () => { try { await onOk(); bg.remove(); } catch (e) { bg.querySelector("#cbe").textContent = e.message; } };
  });
}
/* bloklash / o‘chirish: sabab so‘raladi, o‘chirishda qaytarib bo‘lmasligi aytiladi */
function peopleAct(url, ids, action, after, kind = "talaba") {
  if (!ids.length) { toast(t("Hech kim tanlanmagan"), "bad"); return; }
  if (action === "unblock") { api(url, { method: "POST", body: { ids, action } }).then(r => { toast(t("Cheklov olindi: {0} ta", r.done)); after(); }).catch(e => toast(e.message, "bad")); return; }
  const del = action === "delete";
  const title = del ? t("Tizimdan o‘chirish ({0} ta)", ids.length) : kind === "xodim" ? t("Bloklash ({0} ta)", ids.length) : t("Faollikni cheklash ({0} ta)", ids.length);
  const note = del ? (kind === "xodim" ? t("Xodimning hisobi va ro‘yxatdagi yozuvi o‘chiriladi. U qayta ro‘yxatdan o‘ta olmaydi va keyingi HEMIS yuklashda ham olinmaydi. Kerak bo‘lsa, «O‘chirilganlar» ro‘yxatidan qaytarish mumkin, lekin hisobi qayta tiklanmaydi.")
      : t("Talabaning hisobi, test natijalari va ro‘yxatdagi yozuvi o‘chiriladi. Bu amalni ortga qaytarib bo‘lmaydi. Anonim tahliliy ma’lumotlar saqlanadi. Vaqtincha to‘xtatish uchun «Faollikni cheklash»dan foydalaning."))
    : t("Hisobga kirish yopiladi, ochiq seanslar tugatiladi. Ma’lumotlari saqlanadi va istalgan vaqtda cheklovni olish mumkin.");
  modal(`<h3>${esc(title)}</h3><p class="${del ? "explain crit" : "muted"}">${esc(note)}</p>
    <div class="field"><label for="par">${t("Sabab")}</label><input id="par" maxlength="300" value="${kind === "xodim" ? esc(t("HEMIS’da faol emas (ishdan ketgan)")) : ""}" placeholder="${t("Masalan: akademik ta’tilda, chetlatilgan")}"></div>
    <div class="err" id="pae"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button>
    <button class="btn ${del ? "danger" : ""}" id="pao">${del ? t("O‘chirish") : kind === "xodim" ? t("Bloklash") : t("Cheklash")}</button></div>`, bg => {
    bg.querySelector("#pao").onclick = async () => {
      bg.querySelector("#pao").disabled = true;
      try { const r = await api(url, { method: "POST", body: { ids, action, reason: bg.querySelector("#par").value.trim() } }); bg.remove();
        toast(del ? t("{0} ta o‘chirildi", r.done) : t("{0} ta cheklandi, {1} ta hisob yopildi", r.done, r.accounts)); after(); }
      catch (e) { bg.querySelector("#pae").textContent = e.message; bg.querySelector("#pao").disabled = false; }
    };
  });
}
async function removedList(kind, after) {
  const rows = await api("/api/removed?kind=" + kind);
  modal(`<h3>${t("O‘chirilganlar")} (${rows.length})</h3><p class="muted">${t("Bu shaxslar qayta ro‘yxatdan o‘ta olmaydi va HEMIS faylidan olinmaydi. «Qaytarish» bossangiz, keyingi yuklashda yana ro‘yxatga olinadi.")}</p>
    <div class="tbl-wrap" style="max-height:60vh"><table class="t"><tr><th>${t("F.I.Sh.")}</th><th>${t("Ma’lumot")}</th><th>${t("Sabab")}</th><th>${t("Kim, qachon")}</th><th></th></tr>
    ${rows.map(r => `<tr><td><b>${esc(r.full_name || "")}</b></td><td>${esc(r.info || "")}</td><td>${esc(r.reason || "")}</td><td class="muted">${esc(r.by_name || "")}<br>${fdate(r.at)}</td><td><button class="btn ghost small" data-rr="${r.id}">${t("Qaytarish")}</button></td></tr>`).join("") || `<tr><td colspan="5" class="muted">${t("Hech kim yo‘q")}</td></tr>`}</table></div>
    <div class="row mt"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button></div>`, bg => {
    bg.querySelectorAll("[data-rr]").forEach(b => b.onclick = async () => { try { await api(`/api/removed/${b.dataset.rr}/restore`, { method: "POST", body: {} }); toast(t("Qaytarildi")); bg.remove(); after(); } catch (e) { toast(e.message, "bad"); } });
  });
}
async function download(path, fname) {
  try {
    const b = await api(path + (path.includes("?") ? "&" : "?") + "lang=" + LANG + "&base=" + encodeURIComponent(location.origin + location.pathname));
    if (window.RE_SAVE) { await window.RE_SAVE(b, fname); return; }
    const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = fname; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  } catch (e) { toast(e.message, "bad"); }
}
const synth = () => ST.meta && ST.meta.demo ? `<div class="synth"><span>⚠</span><div><b>${t("SINTETIK (DEMO) MA’LUMOTLAR.")}</b> ${t("Ushbu sahifadagi barcha raqamlar platforma imkoniyatlarini namoyish qilish uchun tasodifiy yaratilgan va tadqiqot natijasi emas. Haqiqiy ishga o‘tish uchun administrator demo ma’lumotlarni tozalab, o‘z ma’lumotlarini import qiladi.")}</div></div>` : "";

/* ---------------------------------------------------------------- izohlar (baholash ↔ xabar) */
function levelExplain(v, who) {
  const l = lvl(v), cls = { yuqori: "good", orta: "warn", past: "crit", na: "" }[l];
  const range = { yuqori: "REI ≥ " + fx(.75), orta: fx(.5) + " ≤ REI < " + fx(.75), past: "REI < " + fx(.5), na: "" }[l];
  const msg = {
    yuqori: who === "talaba" ? t("Natijangiz yuqori. Bilimlaringizni boshqalar bilan bo‘lishing va shu darajani saqlang.") : t("Yuqori daraja: qo‘llab-quvvatlovchi tadbirlar yetarli, ijobiy tajribani tarqatish tavsiya etiladi."),
    orta: who === "talaba" ? t("Natijangiz o‘rta. Quyidagi eng past tamoyillar bo‘yicha tavsiyalarni bajaring – yuqori darajaga yetish mumkin.") : t("O‘rta daraja: eng past tamoyillar bo‘yicha maqsadli ta’limiy tadbirlar tavsiya etiladi."),
    past: who === "talaba" ? t("Natijangiz past. Bu jazo yoki baho emas – tavsiyalar bo‘limidagi qisqa mashg‘ulotlardan boshlang.") : t("Past daraja: o‘quv tadbiri (trening, seminar) va kuratorlik yordami tavsiya etiladi. Qarorni mas’ul xodim qabul qiladi (T6)."),
    na: t("Natija hisoblanmadi: kamida 3 ta tamoyil bo‘yicha ma’lumot kerak."),
  }[l];
  return `<div class="explain ${cls}"><h4>${badge(l)} ${range ? `<span class="muted" style="font-weight:600">${range}</span>` : ""}</h4><div>${LVD()[l]}.</div><div style="margin-top:6px">${msg}</div></div>`;
}
function principleNotes(I, cmp) {
  const items = I.map((v, k) => [v, k]).filter(x => x[0] != null).sort((a, b) => a[0] - b[0]);
  if (!items.length) return "";
  const lo = items[0], hi = items[items.length - 1];
  const li = [];
  li.push(t("Eng kuchli tamoyil: <b>{0}</b> ({1}).", esc(pshort(hi[1] + 1)), fx(hi[0])));
  li.push(t("Eng zaif tamoyil: <b>{0}</b> ({1}) – birinchi navbatda shu yo‘nalishda ishlash tavsiya etiladi.", esc(pshort(lo[1] + 1)), fx(lo[0])));
  const below = items.filter(x => x[0] < ST.meta.signal_threshold);
  if (below.length) li.push(t("Signal chegarasidan ({0}) past: {1}.", fx(ST.meta.signal_threshold), below.map(x => "I" + (x[1] + 1)).join(", ")));
  if (cmp) {
    const diffs = I.map((v, k) => v != null && cmp[k] != null ? v - cmp[k] : null);
    const better = diffs.map((d, k) => [d, k]).filter(x => x[0] != null && x[0] > .05).map(x => "I" + (x[1] + 1));
    const worse = diffs.map((d, k) => [d, k]).filter(x => x[0] != null && x[0] < -.05).map(x => "I" + (x[1] + 1));
    if (better.length) li.push(t("Guruh o‘rtachasidan yuqori: {0}.", better.join(", ")));
    if (worse.length) li.push(t("Guruh o‘rtachasidan past: {0}.", worse.join(", ")));
  }
  return `<ul>${li.map(x => `<li>${x}</li>`).join("")}</ul>`;
}

/* ---------------------------------------------------------------- mavzu va til */
function setTheme(th) {
  document.documentElement.dataset.theme = th; localStorage.setItem("re_theme", th); Charts.setTheme(th === "dark");
}
setTheme(localStorage.getItem("re_theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
const langSwitch = () => `<div class="switch" role="group" aria-label="${t("Til")}">${Object.keys(LANGS).map(l => `<button data-lang="${l}" class="${l === LANG ? "on" : ""}" title="${LANGS[l]}">${l.toUpperCase()}</button>`).join("")}</div>`;
const themeBtn = () => `<button class="icon-btn" id="thm" title="${t("Kunduzgi / tungi rejim")}" aria-label="${t("Kunduzgi / tungi rejim")}">${document.documentElement.dataset.theme === "dark" ? "☀" : "☾"}</button>`;
function bindTools(rerender) {
  document.querySelectorAll("[data-lang]").forEach(b => b.onclick = async () => {
    setLang(b.dataset.lang); ST.meta = await api("/api/meta"); rerender();
  });
  const th = $("#thm"); if (th) th.onclick = () => { setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"); rerender(); };
}

/* ---------------------------------------------------------------- kirish */
function renderLogin() {
  const m = ST.meta || {};
  document.title = "RaqamEtika – " + t("raqamli etika tahliliy platformasi");
  document.body.innerHTML = `<div class="login-wrap">
   <div class="login-hero"><div>
     <div class="brand" style="padding:0 0 30px"><div class="logo">RE</div><div><b>RaqamEtika</b><small>v${esc(m.version || "")}</small></div></div>
     <h1>${t("Raqamli etika tahliliy platformasi")}</h1>
     <p>${t("O‘quv jarayonida raqamli etika tamoyillariga amal qilinish darajasini Raqamli etika indeksi (REI) orqali o‘lchash, xavflarni erta aniqlash va ma’lumotlarga asoslangan pedagogik qarorlarni qo‘llab-quvvatlash.")}</p>
     <div class="pills">${(m.principles || []).map(p => `<span class="pill">${esc(p.code)} · ${esc(p.short)}</span>`).join("")}</div>
   </div><small>${t("Platformaning o‘zi raqamli etika talablariga javob beradi: ongli rozilik, psevdonimlashtirish, n ≥ {0} anonimlik chegarasi, inson nazorati, harakatlar jurnali (T1–T8).", m.min_group_n || 10)}</small></div>
   <div class="login-form"><div class="login-tools">${langSwitch()}${themeBtn()}</div><form class="login-card" id="lf">
     <h2>${t("Tizimga kirish")}</h2><div class="muted">${esc(m.institution || "")}</div>
     <div class="field"><label for="lg">${t("Login, Talaba ID yoki Xodim ID")}</label><input id="lg" autocomplete="username" required></div>
     <div class="field"><label for="pw">${t("Parol")}</label><input id="pw" type="password" autocomplete="current-password" required></div>
     <div class="err" id="le" role="alert"></div>
     <button class="btn block" type="submit">${t("Kirish")}</button>
     <div class="muted" style="text-align:center;margin-top:12px">${t("Hisobingiz yo‘qmi?")} <a href="#" id="toreg">${t("Ro‘yxatdan o‘tish")}</a></div>
     ${m.demo ? `<div class="demo-accounts"><b>${t("Demo hisoblar (sintetik ma’lumotlar):")}</b><br>
       ${[["admin", "Admin2026", "administrator"], ["rahbar", "Rahbar2026", "rahbariyat"], ["oqituvchi", "Oqituvchi2026", "o‘qituvchi"], ["talaba", "Talaba2026", "talaba"]]
         .map(([l, p, r]) => `<a href="#" data-demo="${l}|${p}"><code>${l}</code> / <code>${p}</code></a> – ${t(r)}`).join("<br>")}</div>` : ""}
   </form></div></div>`;
  bindTools(renderLogin);
  document.querySelectorAll("[data-demo]").forEach(a => a.onclick = e => { e.preventDefault(); const [l, p] = a.dataset.demo.split("|"); $("#lg").value = l; $("#pw").value = p; });
  $("#lf").addEventListener("submit", async e => {
    e.preventDefault();
    try { await api("/api/auth/login", { method: "POST", body: { login: $("#lg").value.trim(), password: $("#pw").value } }); await boot(); }
    catch (err) { $("#le").textContent = err.message; }
  });
  $("#toreg").onclick = e => { e.preventDefault(); renderRegister(); };
}

/* ---------------------------------------------------------------- ro‘yxatdan o‘tish */
async function renderRegister() {
  let info = { open: true, groups: [] };
  try { info = await api("/api/auth/register-info"); } catch (e) { /* tarmoq xatosi: forma baribir ko‘rsatiladi */ }
  const m = ST.meta || {};
  document.body.innerHTML = `<div class="login-wrap">
   <div class="login-hero"><div>
     <div class="brand" style="padding:0 0 30px"><div class="logo">RE</div><div><b>RaqamEtika</b><small>v${esc(m.version || "")}</small></div></div>
     <h1>${t("Ro‘yxatdan o‘tish")}</h1>
     <p>${t("Talaba ID yoki Xodim ID raqamingizni kiriting – ism, guruh va lavozim universitet ro‘yxatidan olinadi, hisob darhol ochiladi.")}</p>
   </div><small>${t("Talaba raqami psevdonimga aylantiriladi va ochiq holda saqlanmaydi (T2). Shaxsiy ma’lumotlar faqat rozilik asosida tahlil qilinadi (T1).")}</small></div>
   <div class="login-form"><div class="login-tools">${langSwitch()}${themeBtn()}</div><form class="login-card" id="rf">
     <h2>${t("Ro‘yxatdan o‘tish")}</h2><div class="muted">${esc(m.institution || "")}</div>
     ${info.open ? `
     <div class="field"><label for="rr">${t("Rol")}</label><select id="rr"><option value="talaba">${ROLE().talaba}</option><option value="oqituvchi">${ROLE().oqituvchi}</option><option value="rahbariyat">${ROLE().rahbariyat}</option></select></div>
     <div class="field"><label for="rn">${t("F.I.Sh.")}</label><input id="rn" required minlength="3" maxlength="120" autocomplete="name"></div>
     <div id="rx"></div>
     <div class="field"><label for="rl">${t("Login (lotin harflari, raqam, _ . -)")}</label><input id="rl" required minlength="3" maxlength="32" pattern="[A-Za-z0-9_.\\-]+" autocomplete="username"></div>
     <div class="field"><label for="rp">${t("Parol (kamida 8 belgi, harf va raqam)")}</label><input id="rp" type="password" required minlength="8" autocomplete="new-password"></div>
     <div class="field"><label for="rp2">${t("Parolni takrorlang")}</label><input id="rp2" type="password" required autocomplete="new-password"></div>
     <div class="field"><label for="rnote">${t("Izoh (ixtiyoriy: fakultet, kafedra)")}</label><input id="rnote" maxlength="200"></div>
     <div class="err" id="re" role="alert"></div>
     <button class="btn block" type="submit">${t("Ro‘yxatdan o‘tish")}</button>` : `<p class="err">${t("Ro‘yxatdan o‘tish hozircha yopiq. Administratorga murojaat qiling.")}</p>`}
     <div class="muted" style="text-align:center;margin-top:12px"><a href="#" id="tolog">${t("Kirish sahifasiga qaytish")}</a></div>
   </form></div></div>`;
  bindTools(renderRegister);
  $("#tolog").onclick = e => { e.preventDefault(); renderLogin(); };
  if (!info.open) return;
  const extra = () => {
    const st = $("#rr").value === "talaba", auto = st ? info.roster : info.staff;
    $("#rn").closest(".field").hidden = !!auto; $("#rn").required = !auto;
    $("#rx").innerHTML = st && info.roster ? `<div class="field"><label for="rsn">${t("Talaba ID (HEMIS)")}</label><input id="rsn" required maxlength="40" inputmode="numeric"></div><p class="muted" style="margin-top:-4px">${t("Ismingiz va guruhingiz universitet ro‘yxatidan avtomatik olinadi.")}</p>`
      : st ? `<div class="field"><label for="rsn">${t("Talaba raqami (ID) – psevdonimga aylantiriladi, saqlanmaydi")}</label><input id="rsn" required maxlength="40"></div>
      <div class="field"><label for="rg">${t("Guruh")}</label>${info.groups.length ? `<select id="rg" required><option value="">—</option>${info.groups.map(g => `<option>${esc(g)}</option>`).join("")}</select>` : `<input id="rg" maxlength="40">`}</div>`
      : info.staff ? `<div class="field"><label for="rxn">${t("Xodim ID (HEMIS)")}</label><input id="rxn" required maxlength="40" inputmode="numeric"></div><p class="muted" style="margin-top:-4px">${t("F.I.Sh., kafedra va lavozimingiz universitet xodimlari ro‘yxatidan avtomatik olinadi.")}</p>`
      : `<div class="field"><label for="rfa">${t("Fakultet (dekanat)")}</label><select id="rfa"><option value="">—</option>${(info.faculties || []).map(f => `<option>${esc(f)}</option>`).join("")}</select></div>
         <div class="field"><label for="rka">${t("Kafedra / bo‘lim")}</label><input id="rka" maxlength="120" list="rkal"><datalist id="rkal">${(info.kafedras || []).map(k => `<option value="${esc(k)}">`).join("")}</datalist></div>`;
  };
  $("#rr").onchange = extra; extra();
  $("#rf").addEventListener("submit", async e => {
    e.preventDefault();
    if ($("#rp").value !== $("#rp2").value) { $("#re").textContent = t("Parollar mos emas"); return; }
    const b = { role: $("#rr").value, full_name: $("#rn").value.trim(), login: $("#rl").value.trim(), password: $("#rp").value, note: $("#rnote").value.trim() || null };
    if ($("#rsn")) { b.student_number = $("#rsn").value.trim(); b.group = $("#rg") ? $("#rg").value || null : null; }
    if ($("#rxn")) b.staff_number = $("#rxn").value.trim();
    if ($("#rfa")) { b.faculty = $("#rfa").value || null; b.kafedra = $("#rka").value.trim() || null; }
    if (!b.full_name) b.full_name = "—roster—";
    try {
      await api("/api/auth/register", { method: "POST", body: b });
      await api("/api/auth/login", { method: "POST", body: { login: b.login, password: b.password } });
      toast(t("Hisobingiz ochildi. Xush kelibsiz!"), "ok"); await boot();
    } catch (err) { $("#re").textContent = err.message; }
  });
}

/* ---------------------------------------------------------------- menyu */
const MENUS = () => {
  const AN = [["kesimlar", "☰", t("Kesimlar")], ["signallar", "⚑", t("Signallar")], ["hisobot", "⇩", t("Hisobotlar")]];
  const RS = [["tajriba", "⚗", t("Tajriba-sinov")], ["xolislik", "⚖", t("Xolislik auditi")], ["sifat", "✓", t("Sifat va ishonchlilik")],
    ["jarayon", "⇢", t("Algoritm va T1–T8")], ["metodika", "∑", t("Metodika va arxitektura")], ["sus", "☆", t("Platformani baholash (SUS)")]];
  const EDU = [["fantest", "✍", t("Fan testlari")], ["testizoh", "✎", t("Test izohlari")], ["sorovnoma", "☑", t("So‘rovnomalar")], ["jadval", "▤", t("Dars jadvali")]];
  const TQ = ["tadqiqot", "🎓", t("Dissertatsiya tadqiqoti")];
  return {
    talaba: [[t("Talaba"), [["kabinet", "⌂", t("Mening sahifam")]]],
      [t("Raqamli etika"), [["etika", "◈", t("Raqamli etika asoslari")], ["diagnostika", "✎", t("Diagnostika")], ["kompetensiya", "▥", t("Mening kompetensiyam")], ["natija", "◎", t("Mening natijam (REI)")], ["tavsiyalar", "★", t("Tavsiyalar")], ["sorovlar", "☑", t("So‘rovnomalar")], ["rozilik", "⛨", t("Rozilik va ma’lumotlarim")], ["sus", "☆", t("Platformani baholash (SUS)")]]],
      [t("O‘quv jarayoni"), [["fantest", "✍", t("Fan testlari")], ["testizoh", "✎", t("Test izohlarim")], ["murojaat", "✉", t("Murojaatlarim")]]]],
    oqituvchi: [[t("O‘qituvchi"), [["bosh", "⌂", t("Bosh sahifa")]]],
      [t("Raqamli etika"), [["etika", "◈", t("Raqamli etika asoslari")], TQ, ["diagtahlil", "▥", t("Diagnostika tahlili")], ["signallar", "⚑", t("Signallar")], ["hisobot", "⇩", t("Hisobot")], ["sorovnoma", "☑", t("So‘rovnomalar")], ["sorovlar", "✓", t("Menga yuborilgan so‘rovnomalar")], ["sus", "☆", t("Platformani baholash (SUS)")]]],
      [t("O‘quv jarayoni"), [["guruhlar", "▦", t("Guruhlarim")], ["mening-jadval", "▤", t("Dars jadvalim")], ["fantest", "✍", t("Fan testlari")], ["testizoh", "✎", t("Test izohlari")], ["murojaat", "✉", t("Murojaatlarim")]]]],
    rahbariyat: [[t("Rahbariyat"), [["bosh", "⌂", t("Bosh sahifa")]]],
      [t("Raqamli etika tahlili"), [["etika", "◈", t("Raqamli etika asoslari")], TQ, ["diagtahlil", "▥", t("Diagnostika tahlili")], ["panel", "▦", t("Umumiy panel")]].concat(AN)], [t("Ilmiy-tadqiqot"), RS],
      [t("Ta’lim jarayoni"), EDU.concat([["murojaat", "✉", t("Murojaatlar")], ["tolovlar", "🧾", t("To‘lovlar (3-qaydnoma)")], ["sorovlar", "✓", t("Menga yuborilgan so‘rovnomalar")]])],
      [t("Ro‘yxatlar"), [["talabalar", "☷", t("Talabalar ro‘yxati")], ["xodimlar", "☺", t("Xodimlar ro‘yxati")]]]],
    admin: [[t("Boshqaruv"), [["admin", "⌂", t("Holat")]]],
      [t("Raqamli etika tahlili"), [["etika", "◈", t("Raqamli etika asoslari")], TQ, ["diagtahlil", "▥", t("Diagnostika tahlili")], ["panel", "▦", t("Umumiy panel")]].concat(AN)], [t("Ilmiy-tadqiqot"), RS.concat([["apikalit", "⚿", t("API kalitlari")]])],
      [t("Ta’lim jarayoni"), EDU.concat([["murojaat", "✉", t("Murojaatlar")]])],
      [t("Tizim"), [["foydalanuvchilar", "☺", t("Foydalanuvchilar")], ["talabalar", "☷", t("Talabalar ro‘yxati")], ["xodimlar", "☺", t("Xodimlar ro‘yxati")],
        ["guruhlar-a", "▤", t("Guruhlar")], ["davrlar", "◷", t("O‘lchov davrlari")], ["import", "⇪", t("Ma’lumot importi")], ["sozlamalar", "⚙", t("Sozlamalar va AHP")], ["statistika", "▥", t("Statistika")], ["jurnal", "≣", t("Harakatlar jurnali")]]]],
  };
};
const COMMON = () => [["qollanma", "▶", t("Video qo‘llanma")]];
const titleOf = k => { for (const [, items] of MENUS()[ST.me.role]) for (const [kk, , tt] of items) if (kk === k) return tt; const c = COMMON().find(x => x[0] === k); return c ? c[2] : t("Hisobot"); };

function shell() {
  const m = MENUS()[ST.me.role];
  const link = ([k, ic, tt]) => `<a href="#/${k}" data-k="${k}"><span class="ic" aria-hidden="true">${ic}</span>${esc(tt)}</a>`;
  const nav = m.map(([h, items]) => `<div class="nav-h">${esc(h)}</div><nav class="nav">${items.map(link).join("")}</nav>`).join("")
    + (COMMON().length ? `<div class="nav-h">${t("Yordam")}</div><nav class="nav">${COMMON().map(link).join("")}</nav>` : "");
  document.body.innerHTML = `<div class="shell"><aside class="side" id="side"><div class="brand"><div class="logo">RE</div><div><b>RaqamEtika</b><small>${t("Raqamli etika tahliliy platformasi")}</small></div></div>${nav}
   <div class="foot">v${esc(ST.meta.version)} · ${esc(ST.meta.institution || "")}</div></aside><div class="side-bg" id="sbg"></div>
   <div class="main">${actBar()}<div class="top"><button class="icon-btn burger" id="brg" aria-label="${t("Menyu")}">☰</button><h1 id="ttl"></h1><span id="per"></span>
   <div class="who">${langSwitch()}${themeBtn()}<div class="avatar">${esc((ST.me.full_name || ST.me.login)[0].toUpperCase())}</div><div class="uname"><div style="font-weight:600">${esc(ST.me.full_name || ST.me.login)}</div><span class="role-tag">${ROLE()[ST.me.role]}</span></div>
   <button class="btn ghost small" id="pwb" title="${t("Parolni o‘zgartirish")}">${t("Parol")}</button><button class="btn ghost small" id="out">${t("Chiqish")}</button></div></div>
   <div class="content" id="c"></div></div></div>`;
  $("#out").onclick = async () => { await api("/api/auth/logout", { method: "POST" }); ST.me = null; renderLogin(); };
  $("#pwb").onclick = pwModal;
  $("#brg").onclick = () => document.body.classList.toggle("nav-open");
  $("#sbg").onclick = () => document.body.classList.remove("nav-open");
  bindTools(() => { shell(); route(); });
  document.querySelectorAll("[data-act]").forEach(b => b.onclick = () => actAs(b.dataset.act));
}
function actBar() {
  if (!ST.me.can_act) return "";
  const R = [["talaba", "🎓", t("Talaba")], ["oqituvchi", "👩‍🏫", t("O‘qituvchi")], ["rahbariyat", "🏛", t("Rahbariyat")]];
  const chips = R.map(([k, ic, l]) => `<button class="act-chip ${ST.me.role === k ? "on" : ""}" data-act="${k}">${ic} ${l}</button>`).join("");
  if (ST.me.acting) return `<div class="actbar on"><span>🔁 ${t("Rol rejimi")}: <b>${ROLE()[ST.me.role]}</b> · ${t("super admin")}: ${esc(ST.me.acting.name)}</span>
    <span class="spacer"></span>${chips}<button class="act-chip back" data-act="admin">⟵ ${t("Super admin")}</button></div>`;
  return `<div class="actbar"><span>🔁 ${t("Rolga o‘tish")}:</span>${chips}<span class="muted act-hint">${t("Har bir rolda to‘liq ishlang: test topshirish, so‘rovnomadan o‘tish, so‘rovnoma yuborish.")}</span></div>`;
}
async function actAs(r) {
  try {
    await api("/api/auth/act-as", { method: "POST", body: { role: r } });
    ST.me = await api("/api/me"); shell();
    if (location.hash && location.hash !== "#/") location.hash = "#/"; else route();
    toast(r === "admin" ? t("Super admin rejimiga qaytdingiz") : t("Rol rejimi: {0}", ROLE()[r]), "ok");
  } catch (e) { toast(e.message, "bad"); }
}
function pwModal() {
  modal(`<h3>${t("Parolni o‘zgartirish")}</h3><div class="field"><label>${t("Joriy parol")}</label><input type="password" id="o1"></div><div class="field"><label>${t("Yangi parol (kamida 8 belgi, harf va raqam)")}</label><input type="password" id="o2"></div><div class="err" id="oe"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="os">${t("Saqlash")}</button></div>`, bg => {
    bg.querySelector("#os").onclick = async () => { try { await api("/api/me/password", { method: "POST", body: { old: bg.querySelector("#o1").value, new: bg.querySelector("#o2").value } }); bg.remove(); toast(t("Parol o‘zgartirildi")); } catch (e) { bg.querySelector("#oe").textContent = e.message; } };
  });
}
function periodPicker(onChange) {
  const ps = ST.meta.periods; if (!ps.length) { $("#per").innerHTML = ""; return; }
  if (!ST.period || !ps.find(p => p.id === ST.period)) ST.period = ps[ps.length - 1].id;
  $("#per").innerHTML = `<select id="psel" aria-label="${t("O‘lchov davri")}">${ps.map(p => `<option value="${p.id}" ${p.id === ST.period ? "selected" : ""}>${esc(p.name)}</option>`).join("")}</select>`;
  $("#psel").onchange = e => { ST.period = +e.target.value; onChange(); };
}

async function route() {
  if (!ST.me) return;
  document.body.classList.remove("nav-open");
  const menus = MENUS()[ST.me.role], def = menus[0][1][0][0];
  let k = (location.hash.replace(/^#\//, "") || def).split("?")[0];
  const allowed = menus.flatMap(([, i]) => i.map(x => x[0])).concat(COMMON().map(x => x[0]), ["rahbariyat", "admin"].includes(ST.me.role) ? ["print"] : []);
  if (!allowed.includes(k)) k = def;
  document.querySelectorAll(".nav a").forEach(a => { a.classList.toggle("on", a.dataset.k === k); a.toggleAttribute("aria-current", a.dataset.k === k); });
  $("#ttl").textContent = titleOf(k);
  document.title = titleOf(k) + " – RaqamEtika";
  $("#per").innerHTML = "";
  const c = $("#c"); c.innerHTML = `<div class="muted">${t("Yuklanmoqda…")}</div>`;
  try { await PAGES[k](c); } catch (e) { c.innerHTML = `<div class="warnbox">${esc(e.message)}</div>`; console.error(e); }
}
window.addEventListener("hashchange", () => { if (/^#\/tekshir/.test(location.hash)) return renderVerify(); if (document.querySelector(".verify-page")) return boot(); route(); });

/* ------------------------------------------------------------ QR tekshiruv (login talab qilinmaydi) */
function qrSvg(m, size = 150) {
  const n = m.length + 8; let d = "";
  m.forEach((row, y) => row.forEach((v, x) => { if (v) d += `M${x + 4} ${y + 4}h1v1h-1z`; }));
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${n} ${n}" width="${size}" height="${size}" shape-rendering="crispEdges" role="img" aria-label="QR"><rect width="${n}" height="${n}" fill="#fff"/><path d="${d}" fill="#000"/></svg>`;
}
const VBASE = () => location.origin + location.pathname;
async function issueQR(kind, ref) {
  return api("/api/verify/issue", { method: "POST", body: { kind, ref: String(ref), base: VBASE() } });
}
function qrBlock(q, note) {
  return `<div class="qr-block"><div class="qr-img">${qrSvg(q.matrix, 150)}</div><div class="qr-tx"><b>${t("Hujjatni tekshirish (QR)")}</b>
    <div>${t("Tekshirish kodi")}: <b class="mono">${esc(q.code)}</b></div><div>${t("Chiqarilgan sana")}: <b>${fdate(q.created_at)}</b></div>${q.issuer ? `<div>${t("Chiqargan")}: ${esc(q.issuer)}</div>` : ""}
    <div class="muted">${note || t("Telefon kamerasi bilan skanerlang: ochilgan sahifada shu hujjatning platformadagi asl ma’lumotlari va sanasi ko‘rinadi. Raqamlar mos kelmasa, hujjat soxta.")}</div>
    <div class="muted mono" style="font-size:10px;word-break:break-all">SHA-256: ${esc(q.hash)}</div></div></div>`;
}
async function renderVerify() {
  const p = new URLSearchParams(location.hash.split("?")[1] || ""), k = p.get("k") || "", d = p.get("d");
  let rec = null, emb = null;
  try { rec = await api(`/api/verify/${encodeURIComponent(k)}`); } catch { rec = null; }
  if (d) { try { emb = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(d.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((d.length + 3) % 4)), c => c.charCodeAt(0)))); } catch { emb = null; } }
  const match = rec && emb ? rec.hash.startsWith(emb.h) : null;
  const sum = rec ? rec.payload.summary : emb ? emb.s : [];
  const status = rec ? (rec.intact && match !== false ? ["ok", "✓", t("Hujjat haqiqiy: platformadagi asl yozuv topildi")] : ["bad", "✕", t("Diqqat: QR dagi ma’lumot platformadagi yozuvga mos emas – hujjat o‘zgartirilgan bo‘lishi mumkin")])
    : emb ? ["warn", "ⓘ", t("Bu qurilmada asl yozuv topilmadi. Quyida QR kod ichidagi ma’lumotlar ko‘rsatilmoqda – hujjatdagi raqamlar bilan solishtiring.")] : ["bad", "✕", t("Hujjat topilmadi: QR kod noto‘g‘ri yoki soxta")];
  const P = rec ? rec.payload : null;
  document.body.innerHTML = `<div class="verify-page"><div class="vp-card"><div class="vp-brand"><div class="logo">RE</div><div><b>RaqamEtika</b><small>${esc(ST.meta ? ST.meta.institution || "" : "")} · ${t("Hujjatni tekshirish")}</small></div><span class="spacer"></span>${langSwitch()}</div>
    <div class="vp-status ${status[0]}"><span>${status[1]}</span><div>${status[2]}</div></div>
    <h2>${esc(rec ? rec.title : emb ? emb.t : "—")}</h2>
    <div class="vp-meta"><div><span>${t("Tekshirish kodi")}</span><b class="mono">${esc(k || "—")}</b></div><div><span>${t("Chiqarilgan sana")}</span><b>${rec ? fdate(rec.created_at) : emb ? esc(emb.a.replace("T", " ")) + " UTC" : "—"}</b></div>
      <div><span>${t("Chiqargan")}</span><b>${esc(rec ? rec.issuer || "—" : emb ? emb.i || "—" : "—")}</b></div><div><span>${t("Hujjat turi")}</span><b>${esc(rec ? rec.kind_name : emb ? emb.k : "—")}</b></div></div>
    ${sum.length ? `<table class="t vp-sum">${sum.map(([a, b]) => `<tr><th>${esc(a)}</th><td>${esc(b == null ? "—" : String(b))}</td></tr>`).join("")}</table>` : ""}
    ${P && P.head ? `<h3>${t("Hujjatdagi ma’lumotlar")} (${P.rows.length})</h3><div class="tbl-wrap"><table class="t"><tr>${P.head.map(h => `<th>${esc(h)}</th>`).join("")}</tr>${P.rows.map(r => `<tr>${r.map(v => `<td>${esc(String(v))}</td>`).join("")}</tr>`).join("")}</table></div>` : ""}
    ${rec ? `<p class="muted mono" style="font-size:11px;word-break:break-all">SHA-256: ${esc(rec.hash)}</p>` : ""}
    <div class="row mt"><a class="btn ghost" href="#/" id="vpback">${ST.me ? t("Platformaga qaytish") : t("Tizimga kirish")}</a></div></div></div>`;
  $("#vpback").onclick = e => { e.preventDefault(); location.hash = "#/"; };
  bindTools(renderVerify);
}

async function boot() {
  try { ST.meta = await api("/api/meta"); } catch (e) { document.body.innerHTML = `<div class="warnbox" style="margin:40px">${esc(e.message)}</div>`; return; }
  try { ST.me = await api("/api/me"); } catch { ST.me = null; }
  if (/^#\/tekshir/.test(location.hash)) return renderVerify();
  if (!ST.me) return renderLogin();
  shell(); route();
}
document.addEventListener("DOMContentLoaded", boot);
