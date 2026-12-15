/* Kontrakt moduli: talaba – o‘z kontrakti (chegirma, to‘langan, qarz, penya, muddatlar);
   rahbariyat/buxgalteriya – umumiy holat, qarzdorlar, fayl yuklash, qoidalar va narxlar; o‘qituvchi – guruhlaridagi qarzdorlar soni.
   Administratorga to‘lov ma’lumotlari ko‘rsatilmaydi. */
"use strict";
(function () {
  const K = "kontrakt";
  const prev = window.ISHSTOL_ADD || (x => x);
  window.ISHSTOL_ADD = M => {
    M = prev(M);
    for (const r of ["talaba", "oqituvchi", "rahbariyat"]) {
      if (!M[r]) continue;
      const g = M[r][0][1];
      if (!g.some(x => x[0] === K)) g.splice(Math.min(g.length, 2), 0, [K, "💳", r === "talaba" ? t("Mening kontraktim") : t("Kontrakt")]);
    }
    return M;
  };

  const CSS = `
.kt-hero{border-radius:22px;padding:22px 26px;color:#fff;background:linear-gradient(125deg,#0f766e 0%,#059669 50%,#34d399 100%);margin-bottom:16px;position:relative;overflow:hidden}
.kt-hero.bad{background:linear-gradient(125deg,#9f1239 0%,#e11d48 55%,#fb7185 100%)}
.kt-hero.staff{background:linear-gradient(125deg,#1e3a8a 0%,#2563eb 55%,#60a5fa 100%)}
.kt-hero h2{margin:0 0 4px;font-size:15px;font-weight:600;opacity:.92}
.kt-hero .big{font-size:38px;font-weight:800;letter-spacing:-.5px;line-height:1.15}
.kt-hero .sub{opacity:.95;margin-top:6px}
.kt-hero:after{content:"💳";position:absolute;right:20px;top:4px;font-size:96px;opacity:.16}
.kt-chip{display:inline-block;border-radius:99px;padding:3px 11px;font-size:12px;font-weight:700;background:rgba(255,255,255,.22);margin-right:6px}
.kt-bar{height:10px;border-radius:99px;background:rgba(255,255,255,.28);margin-top:12px;overflow:hidden}.kt-bar i{display:block;height:100%;background:#fff;border-radius:99px}
.kt-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin-bottom:14px}
.kt-k{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:12px 14px}
.kt-k .l{font-size:12px;color:var(--ink2)}.kt-k .v{font-size:19px;font-weight:700;margin-top:3px}.kt-k .d{font-size:12px;color:var(--ink2);margin-top:2px}
.kt-k.red .v{color:#e11d48}.kt-k.green .v{color:#059669}.kt-k.blue .v{color:#2563eb}
.kt-tbl{width:100%;border-collapse:collapse;font-size:14px}.kt-tbl td,.kt-tbl th{padding:8px 6px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}
.kt-tbl th{font-size:12px;color:var(--ink2);font-weight:600}.kt-tbl td.n,.kt-tbl th.n{text-align:right;white-space:nowrap}
.kt-tbl tr.click{cursor:pointer}.kt-tbl tr.click:hover{background:rgba(37,99,235,.06)}
.kt-st{display:inline-block;border-radius:99px;padding:2px 9px;font-size:12px;font-weight:600;white-space:nowrap}
.kt-st.tolandi,.kt-st.toladi{background:#dcfce7;color:#166534}.kt-st.kech_tolandi{background:#fef9c3;color:#854d0e}
.kt-st.kechikdi,.kt-st.qarzdor{background:#ffe4e6;color:#9f1239}.kt-st.qisman,.kt-st.kutilmoqda,.kt-st.muddatida{background:#e0f2fe;color:#075985}
.kt-warn{background:#fff7ed;border:1px solid #fdba74;color:#9a3412;border-radius:14px;padding:10px 14px;margin-bottom:12px}
.kt-next{display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.kt-days{font-size:34px;font-weight:800;color:#2563eb;line-height:1}.kt-days small{display:block;font-size:12px;color:var(--ink2);font-weight:500}
.kt-var{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}
.kt-var>div{border:1px solid var(--line);border-radius:16px;padding:12px 14px;background:var(--surface)}
.kt-var>div.best{border:2px solid #059669;box-shadow:0 6px 18px rgba(5,150,105,.12)}
.kt-var b{display:block;font-size:20px;margin:4px 0}.kt-var .sv{color:#059669;font-weight:700}
.kt-tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px}.kt-tabs button{border:1px solid var(--line);background:var(--surface);border-radius:99px;padding:7px 14px;cursor:pointer;font:inherit}
.kt-tabs button.on{background:#2563eb;color:#fff;border-color:#2563eb}
.kt-hbar{display:flex;align-items:flex-end;gap:8px;height:150px;padding-top:10px}.kt-hbar div{flex:1;background:#93c5fd;border-radius:8px 8px 0 0;position:relative;min-width:24px}
.kt-hbar span{position:absolute;bottom:-20px;left:0;right:0;text-align:center;font-size:11px;color:var(--ink2)}
.kt-hbar em{position:absolute;top:-18px;left:0;right:0;text-align:center;font-size:11px;font-style:normal}
.kt-form{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}
.kt-form input,.kt-form select,.kt-form textarea{width:100%}
.kt-mini{font-size:12px;color:var(--ink2)}
@media(max-width:640px){.kt-hero .big{font-size:30px}.kt-tbl{font-size:13px}}`;
  const addCss = () => { if (!document.getElementById("kt-css")) { const s = document.createElement("style"); s.id = "kt-css"; s.textContent = CSS; document.head.appendChild(s); } };
  const som = v => (Math.round(v || 0)).toLocaleString("ru-RU").replace(/[  ,]/g, " ") + " " + t("so‘m");
  const dd = s => s ? String(s).slice(0, 10).split("-").reverse().join(".") : "—";
  const ST_N = () => ({ tolandi: t("To‘landi"), kech_tolandi: t("Kechikib to‘landi"), kechikdi: t("Kechikdi"), qisman: t("Qisman"), kutilmoqda: t("Kutilmoqda"),
    toladi: t("To‘liq to‘lagan"), qarzdor: t("Qarzdor"), muddatida: t("Muddati kelmagan") });
  const st = k => `<span class="kt-st ${k}">${esc(ST_N()[k] || k)}</span>`;
  const REJA = () => ({ toliq: t("To‘liq (bir yo‘la)"), "2": t("Ikkiga bo‘lib"), "4": t("To‘rtga bo‘lib") });
  const kk = (l, v, d, cls) => `<div class="kt-k ${cls || ""}"><div class="l">${l}</div><div class="v">${v}</div>${d ? `<div class="d">${d}</div>` : ""}</div>`;
  const dlBlob = (blob, name) => { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); };
  const daysTo = s => Math.round((new Date(s + "T00:00:00") - new Date(new Date().toDateString())) / 864e5);

  function penyaText(q) {
    const p = q.penya;
    if (!p.yoqilgan) return t("Penya hisoblanmaydi.");
    return t("Penya = muddati o‘tgan qoldiq × {0}% × kechikkan kunlar soni (to‘lov kuni ham hisobga olinadi). Bir bosqich uchun penya shu bosqich summasining {1}% idan oshmaydi.", p.kunlik_foiz, p.max_foiz)
      + (p.imtiyozli_kun ? " " + t("Muddatdan keyingi {0} kun penyasiz.", p.imtiyozli_kun) : "");
  }
  const grafikTbl = g => `<div style="overflow-x:auto"><table class="kt-tbl"><thead><tr><th>№</th><th>${t("Muddat")}</th><th class="n">${t("Summa")}</th><th class="n">${t("To‘landi")}</th><th class="n">${t("Qoldiq")}</th><th>${t("Holat")}</th><th class="n">${t("Kechikish")}</th><th class="n">${t("Penya")}</th></tr></thead><tbody>
    ${g.map(p => `<tr><td>${p.n}</td><td>${dd(p.muddat)}</td><td class="n">${som(p.summa)}</td><td class="n">${som(p.tolandi)}</td><td class="n">${som(p.qoldiq)}</td><td>${st(p.holat)}</td>
      <td class="n">${p.kechikkan_kun ? p.kechikkan_kun + " " + t("kun") : p.yopildi && p.yopildi > p.muddat ? Math.round((new Date(p.yopildi) - new Date(p.muddat)) / 864e5) + " " + t("kun") : "—"}</td><td class="n">${p.penya ? som(p.penya) : "—"}</td></tr>`).join("")}</tbody></table></div>`;
  const variantsHtml = (vs, title) => vs && vs.length ? `<div class="card"><h3>💡 ${title || t("Tejash maslahatchisi: to‘lov usullari solishtiruvi")}</h3>
    <div class="kt-var">${vs.map((v, i) => `<div class="${i === 0 && v.tejash ? "best" : ""}"><span class="kt-mini">${esc(t(v.nomi))}${v.foiz ? " · " + v.foiz + "%" : ""}</span><b>${som(v.jami)}</b>
      ${v.tejash ? `<span class="sv">−${som(v.tejash)} ${t("tejaysiz")}</span>` : `<span class="kt-mini">${t("chegirmasiz")}</span>`}<div class="kt-mini">${t("muddat")}: ${dd(v.muddat)}</div></div>`).join("")}</div></div>` : "";

  /* ------------------------------------------------------------ talaba */
  async function student(c) {
    const d = await api("/api/kontrakt/me");
    const q = d.qoidalar;
    const warn = !q.namuna_tasdiq ? `<div class="kt-warn">⚠ ${t("Penya va to‘lov muddatlari shartnoma namunasi asosida hali tasdiqlanmagan: hozirgi raqamlar taxminiy.")}</div>` : "";
    if (!d.bor) {
      c.innerHTML = `<div class="kt-hero staff"><h2>${t("Mening kontraktim")} · ${esc(q.yil)}</h2><div class="big">${t("Ma’lumot hali yuklanmagan")}</div>
        <div class="sub">${t("Buxgalteriya kontrakt ma’lumotlarini muntazam (har 2 kunda) yangilaydi. Ma’lumotingiz shu yerda paydo bo‘ladi.")}</div></div>
        ${variantsHtml(d.variantlar, t("Sizning yo‘nalishingiz bo‘yicha to‘lov variantlari"))}
        <div class="card"><h3>🧮 ${t("Kontrakt kalkulyatori")}</h3><div class="kt-form" id="kcal"></div><div id="kcalr"></div></div>
        ${d.rekvizit ? `<div class="card"><h3>🏦 ${t("To‘lov rekvizitlari")}</h3><pre style="white-space:pre-wrap;font:inherit">${esc(d.rekvizit)}</pre></div>` : ""}`;
      calculator(c);
      return;
    }
    const h = d.hisob, s = d.shartnoma;
    const bad = h.holat === "qarzdor";
    const nx = h.keyingi;
    c.innerHTML = `${warn}<div class="kt-hero ${bad ? "bad" : ""}"><h2>${t("Jami to‘lanadigan summa")} · ${esc(q.yil)}</h2><div class="big">${som(h.jami)}</div>
      <div class="sub"><span class="kt-chip">${esc(ST_N()[h.holat])}</span>${h.chegirma_foiz ? `<span class="kt-chip">−${h.chegirma_foiz}% ${t("chegirma")}</span>` : ""}<span class="kt-chip">${esc(REJA()[h.reja] || "")}</span></div>
      <div class="kt-bar"><i style="width:${Math.round(h.foiz_tolangan * 100)}%"></i></div>
      <div class="sub">${t("To‘langan")}: ${Math.round(h.foiz_tolangan * 100)}% · ${t("Ma’lumot yangilangan")}: ${esc(fdate(d.yangilangan) || "—")}</div></div>
      <div class="kt-grid">
        ${kk(t("Kontrakt summasi"), som(h.summa), [s.yonalish, s.shakl, s.kurs ? s.kurs + "-" + t("kurs") : ""].filter(Boolean).join(" · "))}
        ${kk(t("Chegirma"), h.chegirma_foiz ? `−${som(h.chegirma_summa)}` : "—", h.chegirma_foiz ? `${h.chegirma_foiz}% · ${esc(t(h.chegirma_nomi || ""))}` : (h.chegirma_mumkin ? t("Chegirma qo‘llanmagan") : t("Bu ta’lim shakli uchun chegirma yo‘q")), "green")}
        ${h.imtiyoz ? kk(t("Imtiyoz"), `−${som(h.imtiyoz)}`, "", "green") : ""}
        ${kk(t("To‘lanishi kerak"), som(h.tolanishi_kerak), t("chegirma va imtiyozdan keyin"), "blue")}
        ${kk(t("To‘langan"), som(h.tolangan), d.tolovlar.length + " " + t("ta to‘lov"), "green")}
        ${kk(t("Qoldiq"), som(h.qoldiq), "")}
        ${kk(t("Muddati o‘tgan qarz"), som(h.muddati_otgan), h.kechikkan_kun ? t("{0} kun kechikdi", h.kechikkan_kun) : t("kechikish yo‘q"), h.muddati_otgan ? "red" : "")}
        ${kk(t("Penya"), som(h.penya_qoldiq), h.penya_tolangan ? t("to‘langan penya: {0}", som(h.penya_tolangan)) : "", h.penya_qoldiq ? "red" : "")}
      </div>
      ${nx ? `<div class="card"><div class="kt-next"><div class="kt-days">${Math.max(0, daysTo(nx.muddat))}<small>${t("kun qoldi")}</small></div>
        <div><b>${t("Keyingi to‘lov")}: ${som(nx.qoldiq)}</b><div class="kt-mini">${t("muddat")}: ${dd(nx.muddat)} · ${nx.n}-${t("bosqich")}</div>
        <div class="kt-mini">${t("Muddatida to‘lasangiz penya hisoblanmaydi.")}</div></div></div></div>` : ""}
      <div class="card"><h3>📅 ${t("To‘lov grafigi")}</h3>${grafikTbl(h.grafik)}</div>
      <div class="card"><h3>⚖ ${t("Penya qanday hisoblanadi")}</h3><p>${esc(penyaText(q))}</p>
        ${h.penya ? `<p class="kt-mini">${t("Hisoblangan penya")}: <b>${som(h.penya)}</b>${h.penya_tolangan ? " · " + t("to‘langan") + ": " + som(h.penya_tolangan) : ""}</p>` : ""}</div>
      <div class="card"><h3>🧾 ${t("To‘lovlar tarixi")}</h3>${d.tolovlar.length ? `<table class="kt-tbl"><thead><tr><th>${t("Sana")}</th><th class="n">${t("Summa")}</th><th>${t("Hujjat")}</th></tr></thead><tbody>
        ${d.tolovlar.map(p => `<tr><td>${dd(p.sana)}</td><td class="n">${som(p.summa)}</td><td>${esc(p.hujjat || (p.manba === "yuklash-jami" ? t("buxgalteriya ma’lumoti") : ""))}</td></tr>`).join("")}</tbody></table>` : `<p class="muted">${t("Hali to‘lov qayd etilmagan.")}</p>`}</div>
      ${variantsHtml(d.variantlar)}
      <div class="card"><h3>📜 ${t("Shartnoma shartlari")}</h3>
        <p>${t("Shartnoma")}: <b>${esc(s.shartnoma_no || "—")}</b>${s.sana ? " · " + dd(s.sana) : ""} · ${t("To‘lov turi")}: <b>${esc(REJA()[h.reja])}</b></p>
        <ul>${q.chegirmalar.map(x => `<li>${esc(t(x.nomi))}: <b>${x.foiz}%</b> ${t("chegirma")} (${dd(x.muddat)} ${t("gacha")})</li>`).join("")}<li>${t("To‘rtga bo‘lib to‘lashda chegirma yo‘q")}</li></ul>
        ${q.shartlar ? `<pre style="white-space:pre-wrap;font:inherit">${esc(q.shartlar)}</pre>` : ""}</div>
      ${d.rekvizit ? `<div class="card"><h3>🏦 ${t("To‘lov rekvizitlari")}</h3><pre style="white-space:pre-wrap;font:inherit">${esc(d.rekvizit)}</pre></div>` : ""}
      <div class="row"><a class="btn ghost" href="#/murojaat">✉ ${t("Kontrakt bo‘yicha savol berish")}</a></div>`;
  }

  async function calculator(c) {
    const box = c.querySelector("#kcal"); if (!box) return;
    const n = await api("/api/kontrakt/narxlar");
    box.innerHTML = `<select id="kcy">${n.jadval.map(r => `<option>${esc(r.yonalish)}</option>`).join("")}</select>
      <select id="kcs">${n.shakllar.map(s => `<option value="${s}">${esc(t(s))}</option>`).join("")}</select>`;
    const go = async () => {
      try { const r = await api(`/api/kontrakt/hisobla?yonalish=${encodeURIComponent(box.querySelector("#kcy").value)}&shakl=${encodeURIComponent(box.querySelector("#kcs").value)}`);
        c.querySelector("#kcalr").innerHTML = `<p>${t("Kontrakt summasi")}: <b>${som(r.summa)}</b></p>` + variantsHtml(r.variantlar, t("To‘lov variantlari"));
      } catch (e) { c.querySelector("#kcalr").innerHTML = `<p class="muted">${esc(e.message)}</p>`; }
    };
    box.querySelector("#kcy").onchange = go; box.querySelector("#kcs").onchange = go; go();
  }

  /* ------------------------------------------------------------ o‘qituvchi */
  async function teacher(c) {
    const g = await api("/api/kontrakt/guruhlarim");
    c.innerHTML = `<div class="kt-hero staff"><h2>${t("Kontrakt")}</h2><div class="big">${g.reduce((a, x) => a + x.qarzdorlar, 0)} ${t("qarzdor")}</div>
      <div class="sub">${t("Kurator sifatida guruhlaringizdagi qarzdorlar soni. Summalar faqat buxgalteriya va rahbariyatga ko‘rinadi.")}</div></div>
      <div class="card"><table class="kt-tbl"><thead><tr><th>${t("Guruh")}</th><th class="n">${t("Kontrakt bo‘yicha talabalar")}</th><th class="n">${t("Qarzdorlar")}</th></tr></thead><tbody>
      ${g.map(x => `<tr><td>${esc(x.guruh)}</td><td class="n">${x.talabalar}</td><td class="n">${x.qarzdorlar ? `<span class="kt-st qarzdor">${x.qarzdorlar}</span>` : "0"}</td></tr>`).join("") || `<tr><td colspan="3" class="muted">${t("Guruh biriktirilmagan")}</td></tr>`}</tbody></table></div>`;
  }

  /* ------------------------------------------------------------ rahbariyat / buxgalteriya */
  let TAB = "umumiy", FIL = { q: "", holat: "", fakultet: "", kurs: "" };
  async function staff(c) {
    const tabs = [["umumiy", "📊 " + t("Umumiy holat")], ["talabalar", "👥 " + t("Talabalar")], ["yuklash", "⇪ " + t("Buxgalteriya yuklashi")], ["sozlama", "⚙ " + t("Qoidalar va penya")], ["narx", "🏷 " + t("Narxlar")]];
    c.innerHTML = `<div class="kt-tabs">${tabs.map(([k, l]) => `<button data-tab="${k}" class="${TAB === k ? "on" : ""}">${l}</button>`).join("")}</div><div id="ktb"></div>`;
    c.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { TAB = b.dataset.tab; staff(c); });
    const box = c.querySelector("#ktb");
    box.innerHTML = `<p class="muted">${t("Yuklanmoqda…")}</p>`;
    try { await ({ umumiy: overview, talabalar: list, yuklash: upload, sozlama: settings, narx: prices })[TAB](box, c); }
    catch (e) { box.innerHTML = `<p class="err">${esc(e.message)}</p>`; }
  }

  async function overview(box) {
    const d = await api("/api/kontrakt/royxat");
    const j = d.svod.jami;
    const mx = Math.max(1, ...d.prognoz.map(x => x.summa));
    const brk = (key, title) => `<div class="card"><h3>${title}</h3><div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${title}</th><th class="n">${t("Talaba")}</th><th class="n">${t("To‘lanishi kerak")}</th><th class="n">${t("To‘langan")}</th><th class="n">%</th><th class="n">${t("Muddati o‘tgan")}</th><th class="n">${t("Penya")}</th><th class="n">${t("Qarzdorlar")}</th></tr></thead><tbody>
      ${d.svod[key].map(r => `<tr><td>${esc(r.nomi)}</td><td class="n">${r.soni}</td><td class="n">${som(r.tolanishi_kerak)}</td><td class="n">${som(r.tolangan)}</td><td class="n">${Math.round(r.yigish_foizi * 100)}%</td><td class="n">${som(r.muddati_otgan)}</td><td class="n">${som(r.penya)}</td><td class="n">${r.qarzdorlar}</td></tr>`).join("")}</tbody></table></div></div>`;
    box.innerHTML = `${!d.namuna_tasdiq ? `<div class="kt-warn">⚠ ${t("Penya qoidalari shartnoma namunasi asosida hali tasdiqlanmagan. «Qoidalar va penya» bo‘limida sozlang.")}</div>` : ""}
      <div class="kt-hero staff"><h2>${t("Kontrakt to‘lovlari")} · ${esc(d.yil)}</h2><div class="big">${Math.round(j.yigish_foizi * 100)}% ${t("yig‘ildi")}</div>
        <div class="sub">${som(j.tolangan)} / ${som(j.tolanishi_kerak)} · ${t("Ma’lumot yangilangan")}: ${esc(fdate(d.yangilangan) || "—")}</div>
        <div class="kt-bar"><i style="width:${Math.round(j.yigish_foizi * 100)}%"></i></div></div>
      <div class="kt-grid">${kk(t("Talabalar"), j.soni, t("{0} to‘liq to‘lagan", j.toladi))}${kk(t("Kontrakt summasi"), som(j.kontrakt))}${kk(t("Berilgan chegirmalar"), som(j.chegirma), "", "green")}
        ${kk(t("Qoldiq"), som(j.qoldiq), "", "blue")}${kk(t("Muddati o‘tgan qarz"), som(j.muddati_otgan), t("{0} qarzdor", j.qarzdorlar), "red")}${kk(t("Penya"), som(j.penya), "", "red")}</div>
      ${d.prognoz.length ? `<div class="card"><h3>📈 ${t("Kutilayotgan tushum (to‘lov grafigi bo‘yicha)")}</h3><div class="kt-hbar" style="margin-bottom:24px">${d.prognoz.map(p => `<div style="height:${Math.max(4, p.summa / mx * 100)}%${p.oy[0] === "m" ? ";background:#fda4af" : ""}"><em>${(p.summa / 1e6).toFixed(1)}M</em><span>${esc(p.oy[0] === "m" ? t("Muddati o‘tgan") : p.oy)}</span></div>`).join("")}</div></div>` : ""}
      ${brk("fakultet", t("Fakultet"))}${brk("yonalish", t("Yo‘nalish"))}${brk("kurs", t("Kurs"))}${brk("shakl", t("Ta’lim shakli"))}`;
  }

  async function list(box, c) {
    const qs = new URLSearchParams(Object.entries(FIL).filter(([, v]) => v)).toString();
    const d = await api("/api/kontrakt/royxat" + (qs ? "?" + qs : ""));
    const opts = (arr, cur) => arr.map(x => `<option ${x.nomi === cur ? "selected" : ""}>${esc(x.nomi)}</option>`).join("");
    box.innerHTML = `<div class="card"><div class="kt-form">
        <input id="kfq" placeholder="${t("F.I.Sh., guruh yoki shartnoma raqami")}" value="${esc(FIL.q)}">
        <select id="kfh"><option value="">${t("Barcha holatlar")}</option>${["qarzdor", "muddatida", "toladi"].map(k => `<option value="${k}" ${FIL.holat === k ? "selected" : ""}>${esc(ST_N()[k])}</option>`).join("")}</select>
        <select id="kff"><option value="">${t("Barcha fakultetlar")}</option>${opts(d.svod.fakultet, FIL.fakultet)}</select>
        <select id="kfk"><option value="">${t("Barcha kurslar")}</option>${opts(d.svod.kurs, FIL.kurs)}</select>
        <button class="btn ghost" id="kexp">⇩ Excel</button></div></div>
      <div class="card"><p class="kt-mini">${t("Topildi")}: ${d.jami_soni}</p><div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${t("F.I.Sh.")}</th><th>${t("Guruh")}</th><th class="n">${t("To‘lanishi kerak")}</th><th class="n">${t("To‘langan")}</th><th class="n">${t("Muddati o‘tgan")}</th><th class="n">${t("Kun")}</th><th class="n">${t("Penya")}</th><th class="n">${t("Jami")}</th><th>${t("Holat")}</th></tr></thead><tbody>
      ${d.rows.map(r => `<tr class="click" data-sid="${r.sid}"><td>${esc(r.fio || "—")}<div class="kt-mini">${esc(r.shartnoma_no || "")}</div></td><td>${esc(r.guruh || "—")}</td><td class="n">${som(r.tolanishi_kerak)}</td><td class="n">${som(r.tolangan)}</td>
        <td class="n">${r.muddati_otgan ? som(r.muddati_otgan) : "—"}</td><td class="n">${r.kechikkan_kun || "—"}</td><td class="n">${r.penya_qoldiq ? som(r.penya_qoldiq) : "—"}</td><td class="n"><b>${som(r.jami)}</b></td><td>${st(r.holat)}</td></tr>`).join("") || `<tr><td colspan="9" class="muted">${t("Ma’lumot yo‘q. «Buxgalteriya yuklashi» bo‘limidan fayl yuklang.")}</td></tr>`}</tbody></table></div></div>`;
    let tm;
    box.querySelector("#kfq").oninput = e => { clearTimeout(tm); tm = setTimeout(() => { FIL.q = e.target.value; list(box, c).then(() => { const i = box.querySelector("#kfq"); i.focus(); i.setSelectionRange(i.value.length, i.value.length); }); }, 350); };
    box.querySelector("#kfh").onchange = e => { FIL.holat = e.target.value; list(box, c); };
    box.querySelector("#kff").onchange = e => { FIL.fakultet = e.target.value; list(box, c); };
    box.querySelector("#kfk").onchange = e => { FIL.kurs = e.target.value; list(box, c); };
    box.querySelector("#kexp").onclick = async () => { try { dlBlob(await api("/api/kontrakt/eksport"), "kontrakt_holati.xlsx"); } catch (e) { toast(e.message, "bad"); } };
    box.querySelectorAll("[data-sid]").forEach(tr => tr.onclick = () => detail(+tr.dataset.sid, () => list(box, c)));
  }

  async function detail(sid, after) {
    const d = await api("/api/kontrakt/talaba/" + sid);
    const h = d.hisob, s = d.shartnoma;
    modal(`<h3>${esc(d.talaba.full_name || s.fio || "")}</h3><p class="kt-mini">${esc([d.talaba.grp || s.guruh, s.yonalish, s.shakl, s.shartnoma_no].filter(Boolean).join(" · "))}</p>
      <div class="kt-grid">${kk(t("To‘lanishi kerak"), som(h.tolanishi_kerak), h.chegirma_foiz ? `−${h.chegirma_foiz}%` : "")}${kk(t("To‘langan"), som(h.tolangan), "", "green")}${kk(t("Penya"), som(h.penya_qoldiq), "", "red")}${kk(t("Jami"), som(h.jami), "", "blue")}</div>
      ${grafikTbl(h.grafik)}
      <h4>${t("To‘lovlar")}</h4><table class="kt-tbl"><tbody>${d.tolovlar.map(p => `<tr><td>${dd(p.sana)}</td><td class="n">${som(p.summa)}</td><td>${esc(p.hujjat || p.manba)}</td><td><button class="btn ghost small" data-del="${p.id}">✕</button></td></tr>`).join("") || `<tr><td class="muted">—</td></tr>`}</tbody></table>
      <h4>${t("To‘lov qo‘shish")}</h4><div class="kt-form"><input type="date" id="kps"><input type="number" id="kpa" placeholder="${t("Summa")}"><input id="kph" placeholder="${t("Hujjat raqami")}"><button class="btn" id="kpadd">${t("Qo‘shish")}</button></div>
      <h4>${t("Shartnomani tahrirlash")}</h4><div class="kt-form">
        <label>${t("Kontrakt summasi")}<input type="number" id="kes" value="${s.summa || ""}"></label>
        <label>${t("To‘lov turi")}<select id="ker"><option value="">${t("avtomatik")}</option>${Object.entries(REJA()).map(([k, v]) => `<option value="${k}" ${s.reja === k ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></label>
        <label>${t("Chegirma %")} <span class="kt-mini">(${t("bo‘sh = avtomatik")})</span><input type="number" id="kec" value="${s.chegirma_foiz ?? ""}"></label>
        <label>${t("Imtiyoz summa")}<input type="number" id="kei" value="${s.imtiyoz || 0}"></label></div>
      <div class="err" id="kerr"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button><button class="btn" id="kesave">${t("Saqlash")}</button></div>`, bg => {
      const err = m => bg.querySelector("#kerr").textContent = m;
      const reload = () => { bg.remove(); after && after(); detail(sid, after); };
      bg.querySelector("#kpadd").onclick = async () => { try { await api(`/api/kontrakt/talaba/${sid}/tolov`, { method: "POST", body: { sana: bg.querySelector("#kps").value, summa: +bg.querySelector("#kpa").value, hujjat: bg.querySelector("#kph").value } }); toast(t("Saqlandi"), "ok"); reload(); } catch (e) { err(e.message); } };
      bg.querySelectorAll("[data-del]").forEach(b => b.onclick = async () => { if (!window.confirm(t("To‘lov o‘chirilsinmi?"))) return; try { await api("/api/kontrakt/tolov/" + b.dataset.del, { method: "DELETE" }); reload(); } catch (e) { err(e.message); } });
      bg.querySelector("#kesave").onclick = async () => {
        const cv = bg.querySelector("#kec").value;
        const body = { summa: +bg.querySelector("#kes").value || null, reja: bg.querySelector("#ker").value || null, imtiyoz: +bg.querySelector("#kei").value || 0 };
        if (cv === "") body.chegirma_auto = true; else body.chegirma_foiz = +cv;
        try { await api("/api/kontrakt/talaba/" + sid, { method: "PATCH", body }); toast(t("Saqlandi"), "ok"); reload(); } catch (e) { err(e.message); }
      };
    });
  }

  async function upload(box) {
    const ys = await api("/api/kontrakt/yuklashlar");
    box.innerHTML = `<div class="card"><h3>⇪ ${t("Buxgalteriya ma’lumotini yuklash")}</h3>
      <p>${t("Har 2 kunda Excel (.xlsx) yoki CSV fayl yuklang. Talabalar «Talaba ID» bo‘yicha topiladi. Takrorlangan to‘lovlar qayta qo‘shilmaydi.")}</p>
      <ul class="kt-mini"><li>${t("Kontraktlar fayli: Talaba ID, F.I.Sh., Yo‘nalish, Ta’lim shakli, Kurs, Shartnoma raqami, Shartnoma summasi, To‘lov turi, Chegirma %, Imtiyoz, To‘langan (jami), Oxirgi to‘lov sanasi")}</li>
        <li>${t("To‘lovlar fayli (penya aniq bo‘lishi uchun tavsiya): Talaba ID, To‘lov sanasi, To‘lov summasi, Hujjat raqami")}</li></ul>
      <div class="kt-form"><select id="kut"><option value="auto">${t("Fayl turini o‘zi aniqlasin")}</option><option value="shartnoma">${t("Kontraktlar fayli")}</option><option value="tolov">${t("To‘lovlar fayli")}</option></select>
        <input type="file" id="kuf" accept=".xlsx,.xlsm,.csv,.txt"><button class="btn ghost" id="kush">⇩ ${t("Shablonni yuklab olish")}</button></div><div id="kur"></div></div>
      <div class="card"><h3>🕘 ${t("Yuklashlar tarixi")}</h3><table class="kt-tbl"><thead><tr><th>${t("Vaqt")}</th><th>${t("Kim")}</th><th>${t("Fayl")}</th><th class="n">${t("Qator")}</th><th class="n">${t("Topildi")}</th><th class="n">${t("Yangi")}</th><th class="n">${t("To‘lovlar")}</th><th class="n">${t("Topilmadi")}</th></tr></thead><tbody>
      ${ys.map(y => `<tr><td>${esc(fdate(y.at))}</td><td>${esc(y.by_name || "")}</td><td>${esc(y.fname || "")} <span class="kt-mini">${esc(y.turi)}</span></td><td class="n">${y.qator}</td><td class="n">${y.topildi}</td><td class="n">${y.yangi}</td><td class="n">${y.tolovlar}</td><td class="n">${y.topilmadi.length}</td></tr>`).join("") || `<tr><td colspan="8" class="muted">${t("Hali yuklanmagan")}</td></tr>`}</tbody></table></div>`;
    box.querySelector("#kush").onclick = async () => { try { dlBlob(await api("/api/kontrakt/shablon"), "kontrakt_shablon.xlsx"); } catch (e) { toast(e.message, "bad"); } };
    box.querySelector("#kuf").onchange = async e => {
      const f = e.target.files[0]; if (!f) return;
      const fd = new FormData(); fd.append("file", f);
      const out = box.querySelector("#kur"); out.innerHTML = `<p class="muted">${t("Yuklanmoqda…")}</p>`;
      try {
        const r = await api("/api/kontrakt/yuklash?turi=" + box.querySelector("#kut").value, { method: "POST", body: fd });
        out.innerHTML = `<div class="kt-grid">${kk(t("Qatorlar"), r.qator)}${kk(t("Topildi"), r.topildi, "", "green")}${kk(t("Yangi kontrakt"), r.yangi, "", "blue")}${kk(t("Yangilandi"), r.yangilandi)}${kk(t("To‘lovlar"), r.tolovlar, "", "green")}${kk(t("Topilmadi"), r.topilmadi_soni, "", r.topilmadi_soni ? "red" : "")}</div>
          <p class="kt-mini">${t("Ishlatilgan ustunlar")}: ${esc(r.ustunlar.join(", "))}</p>
          ${r.topilmadi.length ? `<details><summary>${t("Topilmagan qatorlar")}</summary><ul>${r.topilmadi.map(x => `<li>${x.qator}: ${esc(x.fio)} (${esc(x.id)})</li>`).join("")}</ul></details>` : ""}`;
        toast(t("Yuklandi"), "ok");
      } catch (er) { out.innerHTML = `<p class="err">${esc(er.message)}</p>`; }
    };
  }

  async function settings(box) {
    const d = await api("/api/kontrakt/qoidalar");
    const q = d.qoidalar, p = q.penya;
    const plan = k => q.rejalar[k].map((x, i) => `<input type="date" data-plan="${k}" data-i="${i}" value="${esc(x.muddat)}"> <span class="kt-mini">${x.ulush}%</span>`).join(" ");
    box.innerHTML = `<div class="card"><h3>⚖ ${t("Penya qoidalari")}</h3>
      <p class="kt-mini">${t("Shartnoma namunasidagi bandlarga moslang. Tasdiqlanmaguncha talabalarga «taxminiy» belgisi ko‘rinadi.")}</p>
      <div class="kt-form"><label><input type="checkbox" id="kpy" ${p.yoqilgan ? "checked" : ""}> ${t("Penya hisoblansin")}</label>
        <label>${t("Kunlik foiz (%)")}<input type="number" step="0.01" id="kpk" value="${p.kunlik_foiz}"></label>
        <label>${t("Eng ko‘p (bosqich summasidan, %)")}<input type="number" step="0.1" id="kpm" value="${p.max_foiz}"></label>
        <label>${t("Imtiyozli kunlar")}<input type="number" id="kpi" value="${p.imtiyozli_kun}"></label>
        <label><input type="checkbox" id="kpt" ${q.namuna_tasdiq ? "checked" : ""}> ${t("Shartnoma namunasi bilan tasdiqlangan")}</label></div></div>
      <div class="card"><h3>📅 ${t("To‘lov muddatlari")}</h3>
        <p>${t("To‘liq")}: ${plan("toliq")}</p><p>${t("Ikkiga bo‘lib")}: ${plan("2")}</p><p>${t("To‘rtga bo‘lib")}: ${plan("4")}</p></div>
      <div class="card"><h3>🏷 ${t("Chegirmalar")}</h3>${q.chegirmalar.map((c, i) => `<div class="kt-form"><input data-cn="${i}" value="${esc(c.nomi)}"><input type="number" data-cf="${i}" value="${c.foiz}"><input type="date" data-cm="${i}" value="${esc(c.muddat)}"></div>`).join("")}
        <p class="kt-mini">${t("Chegirma qo‘llanadigan ta’lim shakllari")}: ${["kunduzgi", "kechki", "sirtqi", "part-time"].map(s => `<label><input type="checkbox" data-cs="${s}" ${q.chegirma_shakllar.includes(s) ? "checked" : ""}> ${esc(t(s))}</label>`).join(" ")}</p></div>
      <div class="card"><h3>📜 ${t("Shartnoma shartlari (talabaga ko‘rinadi)")}</h3><textarea id="ksh" rows="6" style="width:100%">${esc(q.shartlar || "")}</textarea>
        <h3>🏦 ${t("To‘lov rekvizitlari")}</h3><textarea id="krk" rows="4" style="width:100%">${esc(d.rekvizit || "")}</textarea></div>
      <div class="err" id="kse"></div><div class="row"><button class="btn" id="ksave">${t("Saqlash")}</button></div>`;
    box.querySelector("#ksave").onclick = async () => {
      const $$ = s => box.querySelectorAll(s);
      q.penya = { ...p, yoqilgan: box.querySelector("#kpy").checked, kunlik_foiz: +box.querySelector("#kpk").value, max_foiz: +box.querySelector("#kpm").value, imtiyozli_kun: +box.querySelector("#kpi").value };
      q.namuna_tasdiq = box.querySelector("#kpt").checked;
      $$("[data-plan]").forEach(i => q.rejalar[i.dataset.plan][+i.dataset.i].muddat = i.value);
      q.chegirmalar.forEach((c, i) => { c.nomi = box.querySelector(`[data-cn="${i}"]`).value; c.foiz = +box.querySelector(`[data-cf="${i}"]`).value; c.muddat = box.querySelector(`[data-cm="${i}"]`).value; });
      q.chegirma_shakllar = [...$$("[data-cs]")].filter(x => x.checked).map(x => x.dataset.cs);
      q.shartlar = box.querySelector("#ksh").value;
      try { await api("/api/kontrakt/qoidalar", { method: "PUT", body: { qoidalar: { ...q, rekvizit: box.querySelector("#krk").value } } }); toast(t("Saqlandi"), "ok"); }
      catch (e) { box.querySelector("#kse").textContent = e.message; }
    };
  }

  async function prices(box) {
    const d = await api("/api/kontrakt/narxlar");
    box.innerHTML = `<div class="card"><h3>🏷 ${t("Kontrakt narxlari")} · ${esc(d.yil)} <span class="kt-mini">(${t("chegirmasiz")})</span></h3><div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${t("Yo‘nalish")}</th>${d.shakllar.map(s => `<th class="n">${esc(t(s))}</th>`).join("")}</tr></thead><tbody>
      ${d.jadval.map(r => `<tr><td>${esc(r.yonalish)}</td>${d.shakllar.map(s => `<td class="n"><input type="number" style="width:120px;text-align:right" data-y="${esc(r.yonalish)}" data-s="${s}" value="${r[s] || ""}" placeholder="—"></td>`).join("")}</tr>`).join("")}</tbody></table></div>
      <p class="kt-mini">${t("Bo‘sh katak = bu shaklda yo‘nalish mavjud emas. O‘zgartirish darhol saqlanadi.")}</p>
      <div class="kt-form"><input id="kny" placeholder="${t("Yangi yo‘nalish")}"><select id="kns">${d.shakllar.map(s => `<option value="${s}">${esc(t(s))}</option>`).join("")}</select><input type="number" id="kna" placeholder="${t("Summa")}"><button class="btn ghost" id="knadd">${t("Qo‘shish")}</button></div></div>`;
    box.querySelectorAll("[data-y]").forEach(i => i.onchange = async () => {
      try { await api("/api/kontrakt/narxlar", { method: "PUT", body: { yil: d.yil, yonalish: i.dataset.y, shakl: i.dataset.s, summa: +i.value || null } }); toast(t("Saqlandi"), "ok"); } catch (e) { toast(e.message, "bad"); }
    });
    box.querySelector("#knadd").onclick = async () => {
      try { await api("/api/kontrakt/narxlar", { method: "PUT", body: { yil: d.yil, yonalish: box.querySelector("#kny").value, shakl: box.querySelector("#kns").value, summa: +box.querySelector("#kna").value } }); prices(box); } catch (e) { toast(e.message, "bad"); }
    };
  }

  PAGES[K] = async c => {
    addCss();
    const r = ST.me.role;
    if (r === "talaba") return student(c);
    if (r === "oqituvchi") return teacher(c);
    if (r === "rahbariyat") return staff(c);
    c.innerHTML = `<div class="card"><p>${t("Kontrakt ma’lumotlari faqat buxgalteriya va rahbariyatga ko‘rinadi.")}</p></div>`;
  };
})();
