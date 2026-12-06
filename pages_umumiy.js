/* Barcha rollar uchun: metodika va arxitektura (III bob rasmlari), SUS so‘rovnomasi. */
"use strict";

PAGES.metodika = async c => {
  const m = ST.meta;
  const tab = location.hash.split("?t=")[1] || "formula";
  const T = [["formula", t("REI formulalari")], ["arx", t("Arxitektura (1–8)")], ["qatlam", t("4 qatlamli model")], ["modul", t("Modullar")], ["algoritm", t("Algoritm")], ["taqqos", t("T1–T8 taqqoslash")]];
  let body = "";
  if (tab === "formula") body = `<div class="grid g2"><div class="card"><h3>${t("REI hisoblash algoritmi")}</h3><p class="sub">${t("Dissertatsiya III bob, 3.2-band; kompozit indekslar metodikasi (OECD/JRC)")}</p>
    <div>${t("1) Indikatorni me’yorlash:")}</div><div class="formula">x′ = (x − x<sub>min</sub>) / (x<sub>max</sub> − x<sub>min</sub>);  ${t("teskari indikator uchun")} x′ = 1 − x′ &nbsp;&nbsp;(3.1)</div>
    <div>${t("2) k-tamoyil bo‘yicha qisman indeks:")}</div><div class="formula">I<sub>k</sub> = (1 / m<sub>k</sub>) · Σ<sub>j</sub> x′<sub>kj</sub>,  k = 1…5 &nbsp;&nbsp;(3.2)</div>
    <div>${t("3) Integral indeks:")}</div><div class="formula">REI = Σ<sub>k</sub> w<sub>k</sub> · I<sub>k</sub>,  Σ w<sub>k</sub> = 1 &nbsp;&nbsp;(3.3)</div>
    <p>${t("Joriy vaznlar")}: ${m.weights.map((w, i) => `<span class="chip">w${i + 1} = ${fx(w, 3)}</span>`).join("")}</p>
    <div class="tbl-wrap"><table class="t"><tr><th>${t("Daraja")}</th><th>${t("Oraliq")}</th><th>${t("Tavsif (2.5-jadval)")}</th></tr>
      <tr><td>${badge("yuqori")}</td><td>REI ≥ ${fx(.75)}</td><td>${LVD().yuqori}</td></tr><tr><td>${badge("orta")}</td><td>${fx(.5)} ≤ REI &lt; ${fx(.75)}</td><td>${LVD().orta}</td></tr><tr><td>${badge("past")}</td><td>REI &lt; ${fx(.5)}</td><td>${LVD().past}</td></tr></table></div>
    <p class="muted">${t("Agar talabada biror indikator bo‘lmasa, m<sub>k</sub> mavjud indikatorlar soniga teng olinadi; tamoyil bo‘yicha birorta indikator bo‘lmasa, vaznlar mavjud tamoyillar orasida qayta me’yorlanadi (kamida 3 ta tamoyil talab etiladi).")}</p></div>
    <div class="card"><h3>${t("Platformaning etik cheklovlari")}</h3><p class="sub">${t("3.6-jadval: platformaning o‘zi raqamli etika talablariga javob beradi")}</p>
    <div class="tbl-wrap"><table class="t"><tr><th>№</th><th>${t("Cheklov")}</th><th>${t("Platformada amalga oshirilishi")}</th></tr>${m.constraints.map(x => `<tr><td><b>${x.code}</b></td><td>${esc(x.name)}</td><td>${esc(x.impl)}</td></tr>`).join("")}</table></div></div></div>
    <div class="card mt"><h3>${t("Indikatorlar tizimi (3.4-jadval)")}</h3><p class="sub">${t("B – bilim testi, S – o‘zini o‘zi baholash so‘rovnomasi, X – LMS ko‘rsatkichlari. Forum va chat yozishmalari matni tahlil qilinmaydi (T3).")}</p>
    <div class="tbl-wrap"><table class="t"><tr><th>${t("Tamoyil")}</th><th>${t("Kod")}</th><th>${t("Indikator")}</th><th>${t("Manba")}</th><th class="num">${t("Oraliq")}</th><th>${t("Maqsadi (T1)")}</th></tr>
    ${m.indicators.map(i => `<tr><td><span class="dot" style="background:${Charts.PC[i.k - 1]}"></span>${esc(pshort(i.k))}</td><td><code class="k">${esc(i.code)}</code></td><td>${esc(i.title)}${i.reverse ? ` <span class="chip">${t("teskari")}</span>` : ""}</td><td>${esc(i.source)}</td><td class="num">${i.vmin}–${i.vmax}</td><td class="muted">${esc(i.purpose)}</td></tr>`).join("")}</table></div></div>`;
  else if (tab === "arx") body = `<div class="card"><h3>${t("Platformaning umumiy arxitekturasi")}</h3><p class="sub">${t("Ma’lumotlar oqimi 1–8 bosqichda (3.3-jadval); dasturda har bir bosqich alohida modul sifatida ishlaydi")}</p>${Dg.arch()}</div>`;
  else if (tab === "qatlam") body = `<div class="card"><h3>${t("Platformaning 4 qatlamli modeli va etik cheklovlar")}</h3><p class="sub">${t("Har bir qatlamga T1–T8 cheklovlari ta’sir qiladi")}</p>${Dg.layers()}</div>`;
  else if (tab === "modul") body = `<div class="card"><h3>${t("Platforma yadrosi modullari")}</h3><p class="sub">${t("Ma’lumot qabul qilish → etik filtr → tahlil → hisobot; pastda – dastur kodidagi fayl")}</p>${Dg.modules()}</div>`;
  else if (tab === "algoritm") body = `<div class="card"><h3>${t("REI hisoblash algoritmi blok-sxemasi")}</h3><p class="sub">${["rahbariyat", "admin", "oqituvchi"].includes(ST.me.role) ? `<a href="#/jarayon">${t("Joriy ma’lumotlar bilan ko‘rish →")}</a>` : t("Har bir talaba yozuvi shu bosqichlardan o‘tadi")}</p>${Dg.flow(null, m.min_group_n)}</div>`;
  else body = `<div class="card"><h3>${t("T1–T8 cheklovlarining xalqaro yondashuvlarda aks etishi")}</h3><p class="sub">${t("I bobdagi qiyosiy tahlil: to‘liq / qisman / aks etmagan")}</p>${Dg.matrix()}</div>`;
  c.innerHTML = `<div class="tabs" role="tablist">${T.map(([k, l]) => `<button role="tab" class="${k === tab ? "on" : ""}" data-tab="${k}">${l}</button>`).join("")}</div>${body}`;
  c.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { history.replaceState(null, "", "#/metodika?t=" + b.dataset.tab); PAGES.metodika(c); });
};

PAGES.sus = async c => {
  const d = await api("/api/sus/items");
  c.innerHTML = `<div class="card" style="max-width:880px"><h3>${t("Platformadan foydalanish qulayligini baholang (SUS)")}</h3><p class="sub">${t("10 ta fikr; javobingiz anonim tarzda o‘rtacha ballga qo‘shiladi.")}</p>
    ${d.items.map((q, i) => `<fieldset class="q"><legend class="qt">${i + 1}. ${esc(q)}</legend><div class="likert">${d.likert.map((l, j) => `<label><input type="radio" name="u${i}" value="${j + 1}">${j + 1}<br>${esc(l)}</label>`).join("")}</div></fieldset>`).join("")}
    <div class="err" id="ue" role="alert"></div><button class="btn" id="us">${t("Yuborish")}</button></div>`;
  $("#us").onclick = async () => {
    const a = []; for (let i = 0; i < 10; i++) { const x = c.querySelector(`input[name="u${i}"]:checked`); if (!x) { $("#ue").textContent = t("Barcha fikrlarga javob bering"); return; } a.push(+x.value); }
    try {
      const r = await api("/api/sus", { method: "POST", body: { answers: a } });
      const l = r.score >= 80.3 ? t("A’lo (A)") : r.score >= 68 ? t("Yaxshi (o‘rtachadan yuqori)") : r.score >= 51 ? t("Qoniqarli") : t("Past");
      c.innerHTML = `<div class="okbox">${t("Rahmat! Sizning SUS balingiz: <b>{0}</b> / 100.", fx(r.score, 1))} ${l}. ${t("68 – o‘rtacha chegara, 80,3 dan yuqori – a’lo")}</div>`;
    } catch (e) { $("#ue").textContent = e.message; }
  };
};

/* ---------------------------------------------------------------- video qo'llanma (har bir rolga o'z videosi) */
const VQ_GH = "https://shahnozamuminovna9995-crypto.github.io/raqametika/video/";
const VQ_BASE = () => { const s = document.querySelector('script[src*="app.js"]'); return s && /\/static\//.test(s.src) ? "/static/video/" : "video/"; };
const VQ_LIST = () => [["talaba", t("Talaba")], ["oqituvchi", t("O‘qituvchi")], ["rahbariyat", t("Rahbariyat")], ["admin", t("Administrator")], ["toliq", t("To‘liq qo‘llanma (barcha bo‘limlar)")]];
const VQ_INFO = () => ({
  talaba: t("Kirish, mening sahifam, fan testlari va imtihon, natija va e’tiroz, so‘rovnomalar, murojaatlar, raqamli etika natijasi."),
  oqituvchi: t("Guruhlarim va signallar, test yaratish va sozlash, natijalar va qaydnoma, so‘rovnoma yaratish va tahlili."),
  rahbariyat: t("Umumiy panel, fan testlari va imtihonlar, so‘rovnomalar va SWOT, murojaatlar, talabalar va xodimlar ro‘yxati, ilmiy-tadqiqot."),
  admin: t("Rollar, foydalanuvchilarni tasdiqlash, import, ro‘yxatlar, murojaatlar, umumiy panel, etik kafolatlar va ishga tushirish."),
  toliq: t("Platformaning barcha bo‘limlari bitta videoda."),
});
PAGES.qollanma = async c => {
  const role = ST.me.role, all = VQ_LIST();
  const tabs = role === "admin" ? all : all.filter(([k]) => k === role);
  let cur = (new URLSearchParams(location.hash.split("?")[1] || "").get("v")) || role;
  if (!tabs.some(x => x[0] === cur)) cur = role;
  const b = VQ_BASE();
  c.innerHTML = `${tabs.length > 1 ? `<div class="tabs" role="tablist">${tabs.map(([k, n]) => `<button role="tab" class="${k === cur ? "on" : ""}" data-v="${k}">${esc(n)}</button>`).join("")}</div>` : ""}
   <div class="card"><h3>▶ ${esc(tabs.find(x => x[0] === cur)[1])} – ${t("video qo‘llanma")}</h3><p class="muted">${esc(VQ_INFO()[cur])}</p>
   <video controls preload="metadata" playsinline style="width:100%;max-height:72vh;border-radius:12px;background:#0f1b4d" poster="${b}${cur}.jpg">
     <source src="${b}${cur}.mp4" type="video/mp4"><source src="${VQ_GH}${cur}.mp4" type="video/mp4">
     <track kind="subtitles" srclang="uz" label="O‘zbekcha" src="${b}${cur}.vtt" default></video>
   <p class="muted mt">${t("Videodagi barcha ma’lumotlar sintetik (demo). Subtitrni video pastidagi CC tugmasi bilan yoqish yoki o‘chirish mumkin.")}</p>
   <div class="row mt"><a class="btn ghost small" href="${b === "video/" ? b : VQ_GH}${cur}.mp4" download>⇩ ${t("Videoni yuklab olish")}</a></div></div>`;
  c.querySelectorAll("[data-v]").forEach(x => x.onclick = () => { location.hash = "#/qollanma?v=" + x.dataset.v; });
};

/* ---------------------------------------------------------------- bosh sahifa (rahbariyat, o‘qituvchi): bajariladigan ishlar */
function homeEthics(ds, lead) {
  if (!ds) return "";
  const last = (ds.surveys.find(x => x.n > 0 && x.kind === "talaba") || ds.surveys.find(x => x.n > 0)), L = { yuqori: t("Yuqori"), orta: t("O‘rta"), past: t("Past") };
  return `<div class="card kab-ethics mt"><div class="ke-head"><div><div class="hh-eb">🎓 ${t("Raqamli etika – dissertatsiya tadqiqoti")}</div>
      <h3 style="margin:2px 0">${last ? esc(last.title) : t("Talabalardan raqamli etika bo‘yicha so‘rovnoma oling")}</h3>
      <p class="muted" style="margin:0">${last ? t("{0} ta javob · besh tamoyil bo‘yicha kompetensiya (K_i) va REI₀", last.n) : t("Dissertatsiya instrumenti (A–F bloklar, I1–I5) bir bosishda yuboriladi; natijalar II bob jadvallari ko‘rinishida hisoblanadi.")}</p></div>
      ${last && last.rei0 != null ? `<div class="ke-rei"><b>${last.rei0}</b>${last.level ? `<span class="lvl ${last.level}">${L[last.level]}</span>` : ""}<span class="muted">REI₀</span></div>` : ""}</div>
    ${last ? `<div class="ke-pr">${last.principles.map(x => `<div><span>${x.code} · ${esc(t(x.name))}</span><div class="bar"><i style="width:${x.K == null ? 0 : Math.round(x.K * 100)}%"></i></div><b>${x.K == null ? "—" : Number(x.K).toFixed(2)}</b></div>`).join("")}</div>` : ""}
    <div class="row mt" style="gap:8px;flex-wrap:wrap"><a class="btn" href="#/tadqiqot">🎓 ${last ? t("Tadqiqot natijalari") : t("So‘rovnomani yuborish")}</a>${lead ? `<a class="btn ghost" href="#/panel">▦ ${t("Umumiy panel (REI)")}</a>` : `<a class="btn ghost" href="#/signallar">⚑ ${t("Signallar")}</a>`}</div></div>`;
}
PAGES.bosh = async c => {
  const [d, ds] = await Promise.all([api("/api/home"), api("/api/diss/summary").catch(() => null)]), lead = d.role === "rahbariyat";
  const att = [];
  if (lead && d.payments_new) att.push(["crit", "🧾", t("{0} ta 3-qaydnoma to‘lov cheki tasdiq kutmoqda", d.payments_new), "#/tolovlar", t("Tekshirish")]);
  if (lead && d.appeals_new) att.push(["crit", "✉", t("{0} ta yangi murojaat javob kutmoqda", d.appeals_new), "#/murojaat", t("Javob berish")]);
  if (d.test_appeals_new) att.push(["warn", "✎", t("{0} ta test e’tirozi javob kutmoqda", d.test_appeals_new), "#/testizoh", t("Ko‘rish")]);
  if (d.surveys_for_me) att.push(["info", "☑", t("{0} ta so‘rovnoma sizdan javob kutmoqda", d.surveys_for_me), "#/sorovlar", t("To‘ldirish")]);
  if (lead && !d.roster) att.push(["warn", "☷", t("Talabalar ro‘yxati yuklanmagan"), "#/talabalar", t("Yuklash")]);
  if (!d.tests_total) att.push(["info", "✍", t("Hali test yaratilmagan"), "#/fantest", t("Test yaratish")]);
  const tiles = lead ? [
    ["tadqiqot", "🎓", t("Dissertatsiya tadqiqoti"), t("Raqamli etika so‘rovnomalari, REI₀"), "blue"],
    ["panel", "▦", t("Raqamli etika tahlili"), t("REI, kesimlar, signallar"), "teal"],
    ["fantest", "✍", t("Fan testlari"), t("{0} ta ochiq / {1} ta jami", d.tests_active, d.tests_total), "orange"],
    ["tolovlar", "🧾", t("To‘lovlar (3-qaydnoma)"), t("{0} ta chek kutilmoqda", d.payments_new), "pink"],
    ["sorovnoma", "☑", t("So‘rovnomalar"), t("{0} ta ochiq", d.surveys_open), "green"],
    ["murojaat", "✉", t("Murojaatlar"), t("{0} ta ochiq", d.appeals_open), "blue"],
    ["talabalar", "☷", t("Talabalar ro‘yxati"), t("{0} ta talaba, {1} ta guruh", d.roster, d.groups), "teal"],
    ["xodimlar", "☺", t("Xodimlar ro‘yxati"), t("{0} ta xodim", d.staff), "violet"],
    ["jadval", "▤", t("Dars jadvali"), t("Guruhlar jadvalini yuklash"), "slate"]]
    : [["tadqiqot", "🎓", t("Dissertatsiya tadqiqoti"), t("Raqamli etika so‘rovnomasini guruhlarimga yuborish"), "blue"],
    ["signallar", "⚑", t("Signallar"), t("Guruhlarim bo‘yicha xavf belgilari"), "slate"],
    ["guruhlar", "▦", t("Guruhlarim"), t("{0} ta guruh", d.groups), "teal"],
    ["fantest", "✍", t("Fan testlari"), t("{0} ta ochiq / {1} ta jami", d.tests_active, d.tests_total), "orange"],
    ["testizoh", "✎", t("Test izohlari"), t("{0} ta yangi e’tiroz", d.test_appeals_new), "pink"],
    ["sorovnoma", "☑", t("So‘rovnomalar"), t("{0} ta ochiq", d.surveys_open), "green"],
    ["sorovlar", "✓", t("Menga yuborilgan so‘rovnomalar"), t("{0} ta kutilmoqda", d.surveys_for_me), "violet"],
    ["murojaat", "✉", t("Murojaatlarim"), t("{0} ta ochiq", d.appeals_open), "blue"],
    ["qollanma", "▶", t("Video qo‘llanma"), t("O‘qituvchi uchun qo‘llanma"), "blue"]];
  c.innerHTML = `<section class="home-hero"><div><div class="hh-eb">${esc(d.institution)} · ${homeDate()}</div>
      <h2>${homeGreet()}, ${esc(d.name)}!</h2><p>${lead ? t("Dekanat, registrator ofisi va rahbariyat uchun bugungi ishlar.") : t("Guruhlaringiz, testlaringiz va so‘rovnomalaringiz bo‘yicha bugungi ishlar.")}</p></div>
    <div class="hh-stats"><div><b>${d.attempts_today}</b><span>${t("bugun test urinishlari")}</span></div>
      ${lead ? `<div><b>${d.payments_new}</b><span>${t("tekshiriladigan chek")}</span></div><div><b>${d.appeals_new}</b><span>${t("yangi murojaat")}</span></div>`
        : `<div><b>${d.test_appeals_new}</b><span>${t("yangi e’tiroz")}</span></div><div><b>${d.groups}</b><span>${t("guruhim")}</span></div>`}</div></section>
   ${homeEthics(ds, lead)}
   <div class="grid g32 mt" style="align-items:start">
     <div class="card"><h3>⚡ ${t("Diqqat talab qiladi")}</h3>${att.length ? `<div class="att-list">${att.map(([k, ic, tx, href, btn]) => `<a class="att k-${k}" href="${href}"><span class="att-ic">${ic}</span><span class="att-tx">${tx}</span><span class="att-go">${btn} →</span></a>`).join("")}</div>`
       : `<div class="okbox">✓ ${t("Hammasi joyida: kutilayotgan ish yo‘q.")}</div>`}</div>
     <div class="card"><h3>📊 ${t("Imtihon natijalari")}</h3><div class="mini-kpis"><div><b>${d.exam_done}</b><span>${t("topshirilgan")}</span></div>
       <div><b>${d.exam_avg == null ? "—" : fmtNum(d.exam_avg, 1) + "%"}</b><span>${t("o‘rtacha natija")}</span></div>
       <div><b>${d.exam_pass == null ? "—" : Math.round(d.exam_pass * 100) + "%"}</b><span>${t("o‘tganlar ulushi")}</span></div></div>
       <h4 style="margin:10px 0 6px">📅 ${t("Yaqin imtihonlar")}</h4>${d.upcoming.length ? `<ul class="feed">${d.upcoming.map(x => `<li><span class="feed-dot"></span><div><b>${esc(x.title)}</b>${x.window === "open" ? ` <span class="lvl yuqori">${t("ochiq")}</span>` : ""}<div class="muted">${esc(x.opens || "")}${x.room ? " · " + esc(x.room) : ""}</div></div></li>`).join("")}</ul>` : `<p class="muted">${t("Rejalashtirilgan imtihon yo‘q")}</p>`}</div></div>
   <h3 class="home-h">${t("Tezkor amallar")}</h3>
   <div class="tiles">${tiles.map(([k, ic, tt, sub, col]) => `<a class="tile ${col}" href="#/${k}"><span class="tile-ic">${ic}</span><span class="tile-t">${tt}</span><span class="tile-s">${sub}</span></a>`).join("")}</div>`;
};
